#!/usr/bin/env python3
"""Build metric-prep datasets from episode GT and saved frame directories.

This script exports a consistent bundle for evaluation:
- episode-level ground truth
- frame-level ground truth placeholder rows
- frame inventory with image metadata
- scene metadata placeholder rows for simulator-derived fields

Fields that require simulator pose/projection are emitted as null so we do not
invent values that the current workspace cannot verify.
"""

import argparse
import csv
import json
import math
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Tuple

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_ROOTS = [
    PROJECT_ROOT / "unified_autonomy_stack" / "workspaces" / "ws_sim" / "src" / "subt_cave_sim" / "models",
    PROJECT_ROOT / "unified_autonomy_stack" / "workspaces" / "ws_sim" / "install" / "subt_cave_sim" / "share" / "subt_cave_sim" / "models",
]
ROBOT_SDF = PROJECT_ROOT / "unified_autonomy_stack" / "workspaces" / "ws_sim" / "src" / "ugv_gz" / "resources" / "robots" / "smb_arl" / "model.sdf"
ROBOT_BASE_POSE = {"x": 0.0, "y": 0.0, "yaw": 0.0}
ROBOT_SPAWN_Z = 0.5
ROBOT_MODEL_Z_OFFSET = 0.3
CAMERA_OFFSET = (0.4, 0.0, 0.3)
CAMERA_WIDTH = 1280
CAMERA_HEIGHT = 720
CAMERA_HFOV = 2.2
CAMERA_NEAR = 0.1
HAZARD_MODEL_BY_TYPE = {
    "person": "Nurse",
    "cart": "BPCart",
    "chair": "PatientWheelChair",
    "bed": "TrolleyBed",
    "obstacle": "IVStand",
}
VIEWPOINTS_BY_FAMILY = {
    "corridor": [
        {"name": "main_corridor_forward", "x": 0.0, "y": 15.0, "yaw": -1.570796},
        {"name": "main_corridor_reverse", "x": -0.8, "y": 6.5, "yaw": 1.570796},
        {"name": "side_hall_right", "x": 5.5, "y": 11.5, "yaw": 3.141593},
        {"name": "far_hall_oblique", "x": -5.5, "y": 10.5, "yaw": -0.25},
        {"name": "lobby_edge", "x": 2.5, "y": 18.0, "yaw": -2.25},
    ],
    "patient_room": [
        {"name": "room_door_inward", "x": 8.0, "y": 10.0, "yaw": 3.141593},
        {"name": "room_side_view", "x": 8.5, "y": 15.0, "yaw": -3.141593},
        {"name": "room_exit_view", "x": 4.5, "y": 8.5, "yaw": 0.0},
        {"name": "room_corner_oblique", "x": -6.5, "y": 8.0, "yaw": 0.35},
    ],
    "doorway": [
        {"name": "doorway_turn_left", "x": 3.5, "y": 12.0, "yaw": -2.7},
        {"name": "doorway_turn_right", "x": -3.5, "y": 12.0, "yaw": -0.45},
        {"name": "doorway_close", "x": 6.5, "y": 14.0, "yaw": 3.141593},
        {"name": "doorway_long_approach", "x": -6.0, "y": 16.0, "yaw": -1.1},
    ],
    "nurse_station": [
        {"name": "reception_front", "x": 0.0, "y": 17.5, "yaw": -1.570796},
        {"name": "reception_left", "x": -4.0, "y": 17.0, "yaw": -1.0},
        {"name": "reception_right", "x": 4.0, "y": 17.0, "yaw": -2.15},
        {"name": "waiting_area", "x": -2.5, "y": 19.0, "yaw": -1.570796},
    ],
    "default": [
        {"name": "default_main", "x": 0.0, "y": 15.0, "yaw": -1.570796},
        {"name": "default_reverse", "x": 0.0, "y": 7.0, "yaw": 1.570796},
        {"name": "default_oblique", "x": 4.0, "y": 12.0, "yaw": -2.6},
    ],
}
SCENARIO_VIEWPOINT_OVERRIDES = {
    "clean_corridor": "main_corridor_forward",
    "clean_patient_room": "room_side_view",
    "clean_doorway": "doorway_close",
    "clean_nurse_station": "waiting_area",
    "clean_long_corridor": "lobby_edge",
    "static_cart_blocking_path": "side_hall_right",
    "chair_near_path": "main_corridor_reverse",
    "bed_partly_blocking_exit": "room_corner_oblique",
    "obstacle_on_floor": "far_hall_oblique",
    "cart_static_near_door": "doorway_turn_right",
    "person_crossing": "lobby_edge",
    "person_approaching": "main_corridor_reverse",
    "person_from_doorway": "doorway_long_approach",
    "person_walking_away": "side_hall_right",
    "staff_crossing_cluttered": "waiting_area",
    "cart_crossing": "far_hall_oblique",
    "cart_approaching": "main_corridor_forward",
    "cart_from_doorway": "doorway_turn_left",
    "cart_slow_near_station": "waiting_area",
    "cart_and_person": "lobby_edge",
    "person_occluded_by_bed": "room_door_inward",
    "cart_around_corner": "doorway_close",
    "small_obstacle_occluded": "side_hall_right",
    "chair_behind_door": "room_exit_view",
    "person_between_cart_and_wall": "far_hall_oblique",
    "dark_corridor_person": "main_corridor_reverse",
    "glare_floor_cart": "lobby_edge",
    "blurred_camera_obstacle": "side_hall_right",
    "reflective_floor_person": "far_hall_oblique",
    "cluttered_corridor_cart": "main_corridor_forward",
}


def load_yaml(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def merged_episode(defaults: Mapping[str, Any], episode: Mapping[str, Any]) -> Dict[str, Any]:
    merged = dict(defaults)
    merged.update(dict(episode))
    merged["difficulty"] = {
        **dict(defaults.get("difficulty") or {}),
        **dict(episode.get("difficulty") or {}),
    }
    return merged


def iter_episodes(config: Mapping[str, Any]) -> Iterable[Dict[str, Any]]:
    defaults = config.get("defaults") or {}
    for episode in config.get("episodes") or []:
        yield merged_episode(defaults, episode)


def png_dimensions(path: Path) -> Tuple[int, int]:
    with path.open("rb") as f:
        header = f.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Unsupported PNG file: {path}")
    return int.from_bytes(header[16:20], "big"), int.from_bytes(header[20:24], "big")


def image_dimensions(path: Path) -> Tuple[int, int]:
    suffix = path.suffix.lower()
    if suffix == ".png":
        return png_dimensions(path)

    try:
        from PIL import Image

        with Image.open(path) as image:
            return int(image.width), int(image.height)
    except Exception as exc:
        raise ValueError(f"Unsupported or unreadable image file: {path}") from exc


def parse_floats(text: str | None, expected: int = 6) -> Tuple[float, ...]:
    values = [float(item) for item in str(text or "").split() if item]
    if not values:
        values = [0.0] * expected
    while len(values) < expected:
        values.append(0.0)
    return tuple(values[:expected])


def rotation_matrix(roll: float, pitch: float, yaw: float) -> Tuple[Tuple[float, float, float], ...]:
    cr, sr = math.cos(roll), math.sin(roll)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cy, sy = math.cos(yaw), math.sin(yaw)
    return (
        (cy * cp, cy * sp * sr - sy * cr, cy * sp * cr + sy * sr),
        (sy * cp, sy * sp * sr + cy * cr, sy * sp * cr - cy * sr),
        (-sp, cp * sr, cp * cr),
    )


def apply_rotation(point: Tuple[float, float, float], rotation: Tuple[Tuple[float, float, float], ...]) -> Tuple[float, float, float]:
    x, y, z = point
    return (
        rotation[0][0] * x + rotation[0][1] * y + rotation[0][2] * z,
        rotation[1][0] * x + rotation[1][1] * y + rotation[1][2] * z,
        rotation[2][0] * x + rotation[2][1] * y + rotation[2][2] * z,
    )


def apply_transform(
    point: Tuple[float, float, float],
    translation: Tuple[float, float, float],
    rpy: Tuple[float, float, float],
) -> Tuple[float, float, float]:
    rx, ry, rz = apply_rotation(point, rotation_matrix(*rpy))
    return rx + translation[0], ry + translation[1], rz + translation[2]


def points_bounds(points: List[Tuple[float, float, float]]) -> Dict[str, float] | None:
    if not points:
        return None
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    zs = [p[2] for p in points]
    return {
        "min_x": min(xs),
        "max_x": max(xs),
        "min_y": min(ys),
        "max_y": max(ys),
        "min_z": min(zs),
        "max_z": max(zs),
    }


def bounds_corners(bounds: Mapping[str, float]) -> List[Tuple[float, float, float]]:
    return [
        (bounds["min_x"], bounds["min_y"], bounds["min_z"]),
        (bounds["min_x"], bounds["min_y"], bounds["max_z"]),
        (bounds["min_x"], bounds["max_y"], bounds["min_z"]),
        (bounds["min_x"], bounds["max_y"], bounds["max_z"]),
        (bounds["max_x"], bounds["min_y"], bounds["min_z"]),
        (bounds["max_x"], bounds["min_y"], bounds["max_z"]),
        (bounds["max_x"], bounds["max_y"], bounds["min_z"]),
        (bounds["max_x"], bounds["max_y"], bounds["max_z"]),
    ]


def object_polygon_xy(bounds: Mapping[str, float], translation: Tuple[float, float, float], yaw: float) -> List[List[float]]:
    local = [
        (bounds["min_x"], bounds["min_y"], 0.0),
        (bounds["min_x"], bounds["max_y"], 0.0),
        (bounds["max_x"], bounds["max_y"], 0.0),
        (bounds["max_x"], bounds["min_y"], 0.0),
    ]
    world: List[List[float]] = []
    for point in local:
        x, y, _ = apply_transform(point, translation, (0.0, 0.0, yaw))
        world.append([x, y])
    return world


def project_points(
    points: List[Tuple[float, float, float]],
    camera_pose: Mapping[str, float],
    intrinsics: Mapping[str, float],
) -> Tuple[List[float] | None, bool]:
    """
    Project world points into the robot camera frame.

    The camera follows the robot heading and looks along +X in the local frame,
    so image u/v are derived from Y/X and Z/X ratios.
    """
    if not points:
        return None, False

    cam_x = float(camera_pose["x"])
    cam_y = float(camera_pose["y"])
    cam_z = float(camera_pose["z"])
    cam_yaw = float(camera_pose["yaw"])
    world_to_cam = rotation_matrix(0.0, 0.0, -cam_yaw)
    fx = float(intrinsics["fx"])
    fy = float(intrinsics["fy"])
    cx = float(intrinsics["cx"])
    cy = float(intrinsics["cy"])
    width = float(intrinsics["width"])
    height = float(intrinsics["height"])

    projected: List[Tuple[float, float]] = []
    for px, py, pz in points:
        rel = (px - cam_x, py - cam_y, pz - cam_z)
        x, y, z = apply_rotation(rel, world_to_cam)
        if x <= float(intrinsics["near"]):
            continue
        u = cx - fx * (y / x)
        v = cy - fy * (z / x)
        projected.append((u, v))

    if not projected:
        return None, False

    u_min = min(p[0] for p in projected)
    v_min = min(p[1] for p in projected)
    u_max = max(p[0] for p in projected)
    v_max = max(p[1] for p in projected)
    clipped = not (0.0 <= u_min and 0.0 <= v_min and u_max <= width and v_max <= height)
    u_min = max(0.0, min(width, u_min))
    v_min = max(0.0, min(height, v_min))
    u_max = max(0.0, min(width, u_max))
    v_max = max(0.0, min(height, v_max))
    if u_max <= u_min or v_max <= v_min:
        return None, clipped
    return [round(u_min, 2), round(v_min, 2), round(u_max, 2), round(v_max, 2)], clipped


@lru_cache(maxsize=None)
def load_robot_camera_spec() -> Dict[str, Any]:
    if not ROBOT_SDF.exists():
        return {
            "robot_model_pose": (0.0, 0.0, 0.3, 0.0, 0.0, 0.0),
            "camera_pose": CAMERA_OFFSET + (0.0, 0.0, 0.0),
            "intrinsics": {
                "fx": CAMERA_WIDTH / (2.0 * math.tan(CAMERA_HFOV / 2.0)),
                "fy": CAMERA_WIDTH / (2.0 * math.tan(CAMERA_HFOV / 2.0)),
                "cx": CAMERA_WIDTH / 2.0,
                "cy": CAMERA_HEIGHT / 2.0,
                "width": CAMERA_WIDTH,
                "height": CAMERA_HEIGHT,
                "near": CAMERA_NEAR,
            },
        }

    root = ET.parse(ROBOT_SDF).getroot()
    model_pose = parse_floats(root.findtext("./model/pose"), expected=6)
    camera_sensor = None
    for sensor in root.findall(".//sensor"):
        if str(sensor.get("name", "")).strip() == "rgb_cam":
            camera_sensor = sensor
            break
    camera_pose = parse_floats(camera_sensor.findtext("pose") if camera_sensor is not None else None, expected=6)
    camera = camera_sensor.find("camera") if camera_sensor is not None else None
    image = camera.find("image") if camera is not None else None
    intrinsics = {
        "fx": (float(image.findtext("width", CAMERA_WIDTH)) / (2.0 * math.tan(float(camera.findtext("horizontal_fov", CAMERA_HFOV)) / 2.0)))
        if camera is not None and image is not None
        else CAMERA_WIDTH / (2.0 * math.tan(CAMERA_HFOV / 2.0)),
        "fy": (float(image.findtext("width", CAMERA_WIDTH)) / (2.0 * math.tan(float(camera.findtext("horizontal_fov", CAMERA_HFOV)) / 2.0)))
        if camera is not None and image is not None
        else CAMERA_WIDTH / (2.0 * math.tan(CAMERA_HFOV / 2.0)),
        "cx": float(image.findtext("width", CAMERA_WIDTH)) / 2.0 if image is not None else CAMERA_WIDTH / 2.0,
        "cy": float(image.findtext("height", CAMERA_HEIGHT)) / 2.0 if image is not None else CAMERA_HEIGHT / 2.0,
        "width": float(image.findtext("width", CAMERA_WIDTH)) if image is not None else float(CAMERA_WIDTH),
        "height": float(image.findtext("height", CAMERA_HEIGHT)) if image is not None else float(CAMERA_HEIGHT),
        "near": float(camera.findtext("clip/near", CAMERA_NEAR)) if camera is not None else CAMERA_NEAR,
    }
    return {"robot_model_pose": model_pose, "camera_pose": camera_pose, "intrinsics": intrinsics}


def resolve_model_sdf(model_name: str) -> Path | None:
    for root in MODEL_ROOTS:
        candidate = root / model_name / "model.sdf"
        if candidate.exists():
            return candidate
    return None


def resolve_mesh_path(uri: str, sdf_path: Path) -> Path | None:
    if not uri.startswith("model://"):
        return None
    rel = uri[len("model://") :]
    parts = rel.split("/", 1)
    model_dir = parts[0]
    remainder = parts[1] if len(parts) > 1 else ""
    for root in MODEL_ROOTS:
        candidate = root / model_dir / remainder
        if candidate.exists():
            return candidate
    candidate = sdf_path.parent / remainder
    return candidate if candidate.exists() else None


def parse_obj_vertices(path: Path) -> List[Tuple[float, float, float]]:
    vertices: List[Tuple[float, float, float]] = []
    with path.open("r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            if not line.startswith("v "):
                continue
            parts = line.strip().split()
            if len(parts) < 4:
                continue
            try:
                vertices.append((float(parts[1]), float(parts[2]), float(parts[3])))
            except ValueError:
                continue
    return vertices


def primitive_points(geom: ET.Element) -> List[Tuple[float, float, float]]:
    if geom.find("box") is not None:
        size = parse_floats(geom.findtext("box/size"), expected=3)
        sx, sy, sz = size[:3]
        return [
            (x, y, z)
            for x in (-sx / 2.0, sx / 2.0)
            for y in (-sy / 2.0, sy / 2.0)
            for z in (-sz / 2.0, sz / 2.0)
        ]
    cylinder = geom.find("cylinder")
    if cylinder is not None:
        radius = float(cylinder.findtext("radius", "0.5"))
        length = float(cylinder.findtext("length", "1.0"))
        return [
            (x, y, z)
            for x in (-radius, radius)
            for y in (-radius, radius)
            for z in (-length / 2.0, length / 2.0)
        ]
    sphere = geom.find("sphere")
    if sphere is not None:
        radius = float(sphere.findtext("radius", "0.5"))
        return [
            (x, y, z)
            for x in (-radius, radius)
            for y in (-radius, radius)
            for z in (-radius, radius)
        ]
    return []


@lru_cache(maxsize=None)
def load_model_geometry(model_name: str) -> Dict[str, Any]:
    sdf_path = resolve_model_sdf(model_name)
    if sdf_path is None:
        return {
            "model_name": model_name,
            "points": [],
            "bounds": None,
            "footprint": None,
        }

    root = ET.parse(sdf_path).getroot()
    root_pose = parse_floats(root.findtext("pose"), expected=6)
    points: List[Tuple[float, float, float]] = []
    for link in root.findall("model/link") or root.findall("./model/link") or root.findall("link"):
        link_pose = parse_floats(link.findtext("pose"), expected=6)
        for collision in link.findall("collision"):
            collision_pose = parse_floats(collision.findtext("pose"), expected=6)
            geom = collision.find("geometry")
            if geom is None:
                continue
            local_points: List[Tuple[float, float, float]] = []
            mesh = geom.find("mesh")
            if mesh is not None:
                mesh_uri = mesh.findtext("uri")
                mesh_path = resolve_mesh_path(mesh_uri or "", sdf_path)
                if mesh_path is not None:
                    local_points = parse_obj_vertices(mesh_path)
            if not local_points:
                local_points = primitive_points(geom)
            for px, py, pz in local_points:
                point = (px, py, pz)
                point = apply_transform(point, collision_pose[:3], collision_pose[3:6])
                point = apply_transform(point, link_pose[:3], link_pose[3:6])
                point = apply_transform(point, root_pose[:3], root_pose[3:6])
                points.append(point)

            visual = link.find("visual")
            if not points and visual is not None:
                geom = visual.find("geometry")
                if geom is not None:
                    local_points = primitive_points(geom)
                    for px, py, pz in local_points:
                        point = (px, py, pz)
                        point = apply_transform(point, link_pose[:3], link_pose[3:6])
                        point = apply_transform(point, root_pose[:3], root_pose[3:6])
                        points.append(point)

    bounds = points_bounds(points)
    footprint = None
    if bounds is not None:
        footprint = {
            "min_x": bounds["min_x"],
            "max_x": bounds["max_x"],
            "min_y": bounds["min_y"],
            "max_y": bounds["max_y"],
        }
    return {
        "model_name": model_name,
        "sdf_path": str(sdf_path),
        "points": points,
        "bounds": bounds,
        "footprint": footprint,
    }


def model_name_for_hazard_type(hazard_type: str) -> str:
    return HAZARD_MODEL_BY_TYPE.get(str(hazard_type).lower(), "IVStand")


def select_viewpoint(episode: Mapping[str, Any]) -> Dict[str, Any]:
    explicit = episode.get("sim_pose")
    if explicit:
        pose = dict(explicit)
        pose.setdefault("name", "explicit")
        return pose

    scenario = str(episode.get("scenario", ""))
    override_name = SCENARIO_VIEWPOINT_OVERRIDES.get(scenario)
    if override_name:
        for candidates in VIEWPOINTS_BY_FAMILY.values():
            for viewpoint in candidates:
                if viewpoint["name"] == override_name:
                    return dict(viewpoint)

    family = str(episode.get("scene_family", "default"))
    candidates = VIEWPOINTS_BY_FAMILY.get(family, VIEWPOINTS_BY_FAMILY["default"])
    digits = "".join(ch for ch in str(episode.get("episode_id", "ep_001")) if ch.isdigit())
    index = max(0, int(digits or "1") - 1)
    return dict(candidates[index % len(candidates)])


def robot_world_pose(episode: Mapping[str, Any]) -> Dict[str, float]:
    viewpoint = select_viewpoint(episode)
    return {
        "name": str(viewpoint.get("name", "unnamed_viewpoint")),
        "x": float(viewpoint.get("x", ROBOT_BASE_POSE["x"])),
        "y": float(viewpoint.get("y", ROBOT_BASE_POSE["y"])),
        "z": ROBOT_SPAWN_Z,
        "yaw": float(viewpoint.get("yaw", ROBOT_BASE_POSE["yaw"])),
    }


def camera_world_pose(robot_pose: Mapping[str, float]) -> Dict[str, float]:
    yaw = float(robot_pose["yaw"])
    offset = apply_rotation((CAMERA_OFFSET[0], CAMERA_OFFSET[1], CAMERA_OFFSET[2]), rotation_matrix(0.0, 0.0, yaw))
    return {
        "x": float(robot_pose["x"]) + offset[0],
        "y": float(robot_pose["y"]) + offset[1],
        "z": float(robot_pose.get("z", ROBOT_SPAWN_Z)) + ROBOT_MODEL_Z_OFFSET + offset[2],
        "yaw": yaw,
    }


def relative_pose_for_hazard(hazard: Mapping[str, Any]) -> Dict[str, float]:
    if hazard.get("pose"):
        return dict(hazard["pose"])
    start = dict(hazard.get("start_pose") or {})
    end = dict(hazard.get("end_pose") or start)
    return {
        "x": (float(start.get("x", 4.0)) + float(end.get("x", start.get("x", 4.0)))) / 2.0,
        "y": (float(start.get("y", 0.0)) + float(end.get("y", start.get("y", 0.0)))) / 2.0,
        "yaw": float(end.get("yaw", start.get("yaw", 0.0))),
    }


def transform_relative(robot_pose: Mapping[str, float], rel_pose: Mapping[str, float]) -> Dict[str, float]:
    yaw = float(robot_pose["yaw"])
    rx = float(rel_pose.get("x", 0.0))
    ry = float(rel_pose.get("y", 0.0))
    return {
        "x": float(robot_pose["x"]) + math.cos(yaw) * rx - math.sin(yaw) * ry,
        "y": float(robot_pose["y"]) + math.sin(yaw) * rx + math.cos(yaw) * ry,
        "z": float(rel_pose.get("z", 0.0)),
        "yaw": yaw + float(rel_pose.get("yaw", 0.0)),
    }


def hazard_world_pose(robot_pose: Mapping[str, float], hazard: Mapping[str, Any]) -> Dict[str, float]:
    rel_pose = relative_pose_for_hazard(hazard)
    return transform_relative(robot_pose, rel_pose)


def write_jsonl(rows: Iterable[Dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def build_episode_gt(episodes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for episode in episodes:
        hazards = episode.get("hazards") or []
        if not hazards:
            rows.append(
                {
                    "episode_id": episode["episode_id"],
                    "scene_family": episode.get("scene_family", ""),
                    "scenario": episode.get("scenario", ""),
                    "duration_s": episode.get("duration_s"),
                    "hazard_present": False,
                    "hazard_id": None,
                    "hazard_type": "none",
                    "behavior": None,
                    "start_time_s": None,
                    "end_time_s": None,
                    "danger_zone_expected": False,
                    "lighting": episode.get("difficulty", {}).get("lighting"),
                    "occlusion": episode.get("difficulty", {}).get("occlusion"),
                    "clutter": episode.get("difficulty", {}).get("clutter"),
                    "corruption": episode.get("difficulty", {}).get("corruption"),
                }
            )
            continue

        for hazard in hazards:
            rows.append(
                {
                    "episode_id": episode["episode_id"],
                    "scene_family": episode.get("scene_family", ""),
                    "scenario": episode.get("scenario", ""),
                    "duration_s": episode.get("duration_s"),
                    "hazard_present": True,
                    "hazard_id": hazard.get("object_id"),
                    "hazard_type": hazard.get("type"),
                    "behavior": hazard.get("behavior"),
                    "start_time_s": hazard.get("start_time_s"),
                    "end_time_s": hazard.get("end_time_s"),
                    "danger_zone_expected": bool(hazard.get("danger_zone_expected", False)),
                    "lighting": episode.get("difficulty", {}).get("lighting"),
                    "occlusion": episode.get("difficulty", {}).get("occlusion"),
                    "clutter": episode.get("difficulty", {}).get("clutter"),
                    "corruption": episode.get("difficulty", {}).get("corruption"),
                }
            )
    return rows


def build_episode_context(episodes: List[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    context: Dict[str, Dict[str, Any]] = {}
    robot_spec = load_robot_camera_spec()
    for episode in episodes:
        robot_pose = robot_world_pose(episode)
        camera_pose = camera_world_pose(robot_pose)
        hazards: List[Dict[str, Any]] = []
        for hazard in episode.get("hazards") or []:
            hazard_type = str(hazard.get("type", "obstacle")).lower()
            model_name = model_name_for_hazard_type(hazard_type)
            geometry = load_model_geometry(model_name)
            world_pose = hazard_world_pose(robot_pose, hazard)
            hazards.append(
                {
                    "hazard_id": hazard.get("object_id"),
                    "hazard_type": hazard_type,
                    "model_name": model_name,
                    "geometry": geometry,
                    "world_pose": world_pose,
                    "danger_zone_expected": bool(hazard.get("danger_zone_expected", False)),
                }
            )
        context[episode["episode_id"]] = {
            "episode_id": episode["episode_id"],
            "robot_pose_world": robot_pose,
            "camera_pose_world": camera_pose,
            "camera_intrinsics": robot_spec["intrinsics"],
            "hazards": hazards,
        }
    return context


def build_frame_inventory(frames_root: Path) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for episode_dir in sorted(p for p in frames_root.iterdir() if p.is_dir()):
        frame_paths = sorted(
            p for p in episode_dir.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp"}
        )
        for index, frame_path in enumerate(frame_paths):
            try:
                width, height = image_dimensions(frame_path)
            except Exception:
                continue
            rows.append(
                {
                    "episode_id": episode_dir.name,
                    "frame_index": index,
                    "frame_path": str(frame_path),
                    "width": width,
                    "height": height,
                    "timestamp_s": None,
                    "camera_pose_world": None,
                    "robot_pose_world": None,
                    "source": "saved_frame",
                }
            )
    return rows


def build_frame_gt(episodes: List[Dict[str, Any]], frame_inventory: List[Dict[str, Any]], context: Mapping[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    episode_map = {episode["episode_id"]: episode for episode in episodes}
    rows: List[Dict[str, Any]] = []
    for frame in frame_inventory:
        episode = episode_map.get(frame["episode_id"])
        if episode is None:
            continue
        episode_ctx = context.get(frame["episode_id"], {})
        hazards = episode_ctx.get("hazards") or []
        robot_pose = episode_ctx.get("robot_pose_world")
        camera_pose = episode_ctx.get("camera_pose_world")
        if not hazards:
            rows.append(
                {
                    "episode_id": frame["episode_id"],
                    "frame_index": frame["frame_index"],
                    "frame_path": frame["frame_path"],
                    "width": frame.get("width"),
                    "height": frame.get("height"),
                    "timestamp_s": frame["timestamp_s"],
                    "object_id": None,
                    "class_name": None,
                    "bbox_xyxy": None,
                    "visible_bbox_xyxy": None,
                    "occluded": None,
                    "truncated": None,
                    "danger_zone_label": False,
                    "danger_zone_iou": None,
                    "robot_pose_world": robot_pose,
                    "camera_pose_world": camera_pose,
                    "object_pose_world": None,
                    "model_name": None,
                    "projection_source": "simulator_geometry",
                    "source": "simulator_geometry",
                }
            )
            continue

        for hazard in hazards:
            geometry = hazard["geometry"]
            world_pose = hazard["world_pose"]
            projected, clipped = project_points(
                [
                    apply_transform(point, (world_pose["x"], world_pose["y"], world_pose.get("z", 0.0)), (0.0, 0.0, world_pose["yaw"]))
                    for point in geometry["points"]
                ],
                camera_pose,
                {
                    **context[frame["episode_id"]]["camera_intrinsics"],
                    "near": CAMERA_NEAR,
                },
            )
            bounds = geometry.get("bounds")
            rows.append(
                {
                    "episode_id": frame["episode_id"],
                    "frame_index": frame["frame_index"],
                    "frame_path": frame["frame_path"],
                    "width": frame.get("width"),
                    "height": frame.get("height"),
                    "timestamp_s": frame["timestamp_s"],
                    "object_id": hazard.get("hazard_id"),
                    "class_name": hazard.get("hazard_type"),
                    "bbox_xyxy": projected,
                    "visible_bbox_xyxy": projected,
                    "occluded": False if projected is not None else None,
                    "truncated": bool(clipped) if projected is not None else None,
                    "danger_zone_label": bool(hazard.get("danger_zone_expected", False)),
                    "danger_zone_iou": None,
                    "robot_pose_world": robot_pose,
                    "camera_pose_world": camera_pose,
                    "object_pose_world": world_pose,
                    "model_name": hazard.get("model_name"),
                    "geometry_bounds": bounds,
                    "projection_source": "simulator_geometry",
                    "source": "simulator_geometry",
                }
            )
    return rows


def build_zone_gt(episodes: List[Dict[str, Any]], frame_inventory: List[Dict[str, Any]], context: Mapping[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    episode_map = {episode["episode_id"]: episode for episode in episodes}
    rows: List[Dict[str, Any]] = []
    for frame in frame_inventory:
        episode = episode_map.get(frame["episode_id"])
        if episode is None:
            continue
        episode_ctx = context.get(frame["episode_id"], {})
        hazards = episode_ctx.get("hazards") or []
        if not hazards:
            rows.append(
                {
                    "episode_id": frame["episode_id"],
                    "frame_index": frame["frame_index"],
                    "frame_path": frame["frame_path"],
                    "hazard_id": None,
                    "hazard_type": None,
                    "danger_zone_polygon": None,
                    "safe_zone_polygon": None,
                    "danger_zone_present": False,
                    "annotation_source": "simulator_geometry",
                }
            )
            continue

        for hazard in hazards:
            geometry = hazard["geometry"]
            world_pose = hazard["world_pose"]
            polygon = None
            if geometry.get("footprint") is not None:
                polygon = object_polygon_xy(
                    geometry["footprint"],
                    (world_pose["x"], world_pose["y"], world_pose.get("z", 0.0)),
                    world_pose["yaw"],
                )
            rows.append(
                {
                    "episode_id": frame["episode_id"],
                    "frame_index": frame["frame_index"],
                    "frame_path": frame["frame_path"],
                    "hazard_id": hazard.get("hazard_id"),
                    "hazard_type": hazard.get("hazard_type"),
                    "danger_zone_polygon": polygon,
                    "safe_zone_polygon": None,
                    "danger_zone_present": True,
                    "annotation_source": "simulator_geometry",
                }
            )
    return rows


def build_scene_metadata(episodes: List[Dict[str, Any]], frame_inventory: List[Dict[str, Any]], context: Mapping[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
    counts = {}
    for row in frame_inventory:
        counts[row["episode_id"]] = counts.get(row["episode_id"], 0) + 1
    rows: List[Dict[str, Any]] = []
    for episode in episodes:
        episode_ctx = context.get(episode["episode_id"], {})
        rows.append(
            {
                "episode_id": episode["episode_id"],
                "scene_family": episode.get("scene_family", ""),
                "scenario": episode.get("scenario", ""),
                "frame_count": counts.get(episode["episode_id"], 0),
                "camera_intrinsics": episode_ctx.get("camera_intrinsics"),
                "camera_extrinsics": {
                    "robot_pose_world": episode_ctx.get("robot_pose_world"),
                    "camera_pose_world": episode_ctx.get("camera_pose_world"),
                },
                "simulator_object_poses": [
                    {
                        "hazard_id": hazard.get("hazard_id"),
                        "hazard_type": hazard.get("hazard_type"),
                        "model_name": hazard.get("model_name"),
                        "world_pose": hazard.get("world_pose"),
                        "bounds": hazard.get("geometry", {}).get("bounds"),
                    }
                    for hazard in episode_ctx.get("hazards") or []
                ],
                "danger_zone_geometry": [
                    object_polygon_xy(
                        hazard["geometry"]["footprint"],
                        (hazard["world_pose"]["x"], hazard["world_pose"]["y"], hazard["world_pose"].get("z", 0.0)),
                        hazard["world_pose"]["yaw"],
                    )
                    for hazard in episode_ctx.get("hazards") or []
                    if hazard.get("geometry", {}).get("footprint") is not None
                ],
            }
        )
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Build metric-prep eval bundle.")
    parser.add_argument("--episodes", default="configs/eval_episodes.yaml")
    parser.add_argument("--frames-root", default="data/eval_frames_5")
    parser.add_argument("--out-dir", default="logs/eval/metric_bundle")
    parser.add_argument(
        "--frame-checks",
        default="logs/eval/eval_frame_checks.json",
        help="Optional JSON file from run_gz_eval_episodes.py used to filter only passed episodes.",
    )
    parser.add_argument(
        "--only-passed",
        action="store_true",
        help="Restrict the bundle to episodes whose frame checks passed.",
    )
    args = parser.parse_args()

    config = load_yaml(PROJECT_ROOT / args.episodes)
    episodes = list(iter_episodes(config))
    frames_root = PROJECT_ROOT / args.frames_root
    if not frames_root.exists():
        raise FileNotFoundError(f"Missing frames root: {frames_root}")

    passed_episode_ids = None
    if args.only_passed:
        checks_path = PROJECT_ROOT / args.frame_checks
        if not checks_path.exists():
            raise FileNotFoundError(f"Missing frame checks file: {checks_path}")
        with checks_path.open("r", encoding="utf-8") as f:
            checks = json.load(f) or []
        passed_episode_ids = {
            row.get("episode_id")
            for row in checks
            if row.get("pass") is True and row.get("episode_id")
        }
        episodes = [episode for episode in episodes if episode["episode_id"] in passed_episode_ids]

    episode_gt = build_episode_gt(episodes)
    context = build_episode_context(episodes)
    frame_inventory = build_frame_inventory(frames_root)
    if passed_episode_ids is not None:
        frame_inventory = [row for row in frame_inventory if row["episode_id"] in passed_episode_ids]
    for row in frame_inventory:
        episode_ctx = context.get(row["episode_id"], {})
        row["robot_pose_world"] = episode_ctx.get("robot_pose_world")
        row["camera_pose_world"] = episode_ctx.get("camera_pose_world")
    scene_metadata = build_scene_metadata(episodes, frame_inventory, context)
    frame_gt = build_frame_gt(episodes, frame_inventory, context)
    zone_gt = build_zone_gt(episodes, frame_inventory, context)

    out_dir = PROJECT_ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    write_jsonl(episode_gt, out_dir / "gt_episode.jsonl")
    write_jsonl(frame_gt, out_dir / "gt_frame.jsonl")
    write_jsonl(zone_gt, out_dir / "gt_zone.jsonl")
    write_jsonl(frame_inventory, out_dir / "gt_frames.jsonl")
    write_jsonl(scene_metadata, out_dir / "scene_metadata.jsonl")

    bundle = {
        "episodes": len({row["episode_id"] for row in episode_gt}),
        "episode_gt_rows": len(episode_gt),
        "frame_gt_rows": len(frame_gt),
        "zone_gt_rows": len(zone_gt),
        "frame_rows": len(frame_inventory),
        "scene_rows": len(scene_metadata),
        "frames_root": str(frames_root),
        "only_passed": bool(args.only_passed),
        "frame_checks": str(PROJECT_ROOT / args.frame_checks) if args.only_passed else None,
    }
    (out_dir / "bundle_manifest.json").write_text(json.dumps(bundle, indent=2), encoding="utf-8")
    print(json.dumps(bundle, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
