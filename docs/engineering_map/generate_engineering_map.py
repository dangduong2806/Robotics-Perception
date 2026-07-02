#!/usr/bin/env python3
"""Generate engineering map artifacts from Gazebo SDF/YAML source files."""

from __future__ import annotations

import json
import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Iterable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle
import yaml


REPO_ROOT = Path(__file__).resolve().parents[2]
WORLD_FILE = REPO_ROOT / "unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/worlds/hospital.sdf"
SEMANTIC_FILE = REPO_ROOT / "unified_autonomy_stack/workspaces/robot_bringup/config/ros2/hospital_semantic_scene.yaml"
UGV_LAUNCH = REPO_ROOT / "unified_autonomy_stack/workspaces/robot_bringup/launch/ros2/ugv_sim.launch.xml"
API_FILE = REPO_ROOT / "src/backend/api.py"
SUBT_MODELS = REPO_ROOT / "unified_autonomy_stack/workspaces/ws_sim/src/subt_cave_sim/models"
UGV_RESOURCES = REPO_ROOT / "unified_autonomy_stack/workspaces/ws_sim/src/ugv_gz/resources"
OUTPUT_DIR = Path(__file__).resolve().parent


@dataclass
class Pose:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    roll: float = 0.0
    pitch: float = 0.0
    yaw: float = 0.0


@dataclass
class MapObject:
    name: str
    model: str
    source_file: str
    pose: Pose
    collision: bool
    visual: bool
    dynamic_static: str
    category: str
    footprint: list[list[float]] | None = None
    notes: str = ""


@dataclass
class Human:
    name: str
    role: str
    model: str
    visual_uri: str
    spawn: Pose
    trajectory_file: str
    waypoints: list[dict[str, float]]
    speed_mps: float
    dwell_s: float
    dynamic: bool
    collision_radius: float
    collision_height: float


def parse_pose(text: str | None) -> Pose:
    if not text:
        return Pose()
    values = [float(v) for v in text.split()]
    values += [0.0] * (6 - len(values))
    return Pose(*values[:6])


def pose_from_mapping(data: dict | None) -> Pose:
    data = data or {}
    return Pose(
        x=float(data.get("x", 0.0)),
        y=float(data.get("y", 0.0)),
        z=float(data.get("z", 0.0)),
        roll=float(data.get("roll", 0.0)),
        pitch=float(data.get("pitch", 0.0)),
        yaw=float(data.get("yaw", 0.0)),
    )


def add_pose(a: Pose, b: Pose) -> Pose:
    return Pose(a.x + b.x, a.y + b.y, a.z + b.z, a.roll + b.roll, a.pitch + b.pitch, a.yaw + b.yaw)


def rotate_xy(x: float, y: float, yaw: float) -> tuple[float, float]:
    c = math.cos(yaw)
    s = math.sin(yaw)
    return c * x - s * y, s * x + c * y


def transform_corners(corners: Iterable[tuple[float, float]], pose: Pose) -> list[list[float]]:
    out = []
    for x, y in corners:
        rx, ry = rotate_xy(x, y, pose.yaw)
        out.append([rx + pose.x, ry + pose.y])
    return out


def bbox_corners(minx: float, miny: float, maxx: float, maxy: float) -> list[tuple[float, float]]:
    return [(minx, miny), (maxx, miny), (maxx, maxy), (minx, maxy)]


def resolve_model_uri(uri: str) -> Path | None:
    if uri.startswith("model://"):
        rel = uri.removeprefix("model://")
        candidates = [SUBT_MODELS / rel, UGV_RESOURCES / rel]
        for candidate in candidates:
            if candidate.exists():
                return candidate
        # If the URI points to a model name, return the model.sdf path.
        for base in [SUBT_MODELS, UGV_RESOURCES]:
            model_dir = base / rel
            if (model_dir / "model.sdf").exists():
                return model_dir / "model.sdf"
    return None


def resolve_mesh_uri(uri: str, model_dir: Path) -> Path | None:
    if uri.startswith("model://"):
        rel = uri.removeprefix("model://")
        candidate = SUBT_MODELS / rel
        if candidate.exists():
            return candidate
        candidate = UGV_RESOURCES / rel
        if candidate.exists():
            return candidate
    candidate = model_dir / uri
    if candidate.exists():
        return candidate
    return None


def mesh_bounds(path: Path) -> tuple[float, float, float, float] | None:
    if not path.exists():
        return None
    points: list[tuple[float, float]] = []
    if path.suffix.lower() == ".obj":
        for line in path.read_text(errors="ignore").splitlines():
            if line.startswith("v "):
                parts = line.split()
                if len(parts) >= 4:
                    points.append((float(parts[1]), float(parts[2])))
    elif path.suffix.lower() == ".dae":
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError:
            return None
        ns = {"c": "http://www.collada.org/2005/11/COLLADASchema"}
        unit = root.find(".//c:asset/c:unit", ns)
        unit_scale = float(unit.attrib.get("meter", "1.0")) if unit is not None else 1.0
        for accessor in root.findall(".//c:accessor", ns):
            stride = int(accessor.attrib.get("stride", "1"))
            if stride < 3:
                continue
            source = accessor.attrib.get("source", "").lstrip("#")
            arr = root.find(f".//c:float_array[@id='{source}']", ns)
            if arr is None or not arr.text:
                continue
            vals = [float(v) for v in arr.text.split()]
            for i in range(0, len(vals) - stride + 1, stride):
                points.append((vals[i] * unit_scale, vals[i + 1] * unit_scale))
    if not points:
        return None
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def model_geometry(model_name: str) -> tuple[bool, bool, list[tuple[float, float]] | None, str]:
    model_sdf = SUBT_MODELS / model_name / "model.sdf"
    if not model_sdf.exists():
        model_sdf = UGV_RESOURCES / model_name / "model.sdf"
    if not model_sdf.exists():
        return False, False, None, "model.sdf not found"

    try:
        root = ET.parse(model_sdf).getroot()
    except ET.ParseError as exc:
        return False, False, None, f"model.sdf parse error: {exc}"

    collision = root.find(".//collision") is not None
    visual = root.find(".//visual") is not None
    geom_parent = root.find(".//collision/geometry") or root.find(".//visual/geometry")
    if geom_parent is None:
        return collision, visual, None, "no collision/visual geometry"

    box = geom_parent.find("box")
    if box is not None and box.findtext("size"):
        sx, sy, *_ = [float(v) for v in box.findtext("size").split()]
        return collision, visual, bbox_corners(-sx / 2, -sy / 2, sx / 2, sy / 2), str(model_sdf.relative_to(REPO_ROOT))

    cylinder = geom_parent.find("cylinder")
    if cylinder is not None:
        r = float(cylinder.findtext("radius", "0.25"))
        return collision, visual, bbox_corners(-r, -r, r, r), str(model_sdf.relative_to(REPO_ROOT))

    mesh = geom_parent.find("mesh")
    if mesh is not None and mesh.findtext("uri"):
        uri = mesh.findtext("uri").strip()
        scale_text = mesh.findtext("scale", "1 1 1")
        scale = [float(v) for v in scale_text.split()]
        scale += [1.0] * (3 - len(scale))
        mesh_path = resolve_mesh_uri(uri, model_sdf.parent)
        if mesh_path:
            bounds = mesh_bounds(mesh_path)
            if bounds:
                minx, miny, maxx, maxy = bounds
                minx, maxx = minx * scale[0], maxx * scale[0]
                miny, maxy = miny * scale[1], maxy * scale[1]
                return collision, visual, bbox_corners(minx, miny, maxx, maxy), str(mesh_path.relative_to(REPO_ROOT))
        return collision, visual, None, f"mesh bounds unavailable: {uri}"

    return collision, visual, None, str(model_sdf.relative_to(REPO_ROOT))


def parse_world_objects() -> list[MapObject]:
    root = ET.parse(WORLD_FILE).getroot()
    objects: list[MapObject] = []
    for model in root.findall(".//world/model"):
        name = model.attrib.get("name", "unnamed")
        include = model.find("include")
        if include is None:
            continue
        uri = include.findtext("uri", "").strip()
        if not uri.startswith("model://"):
            continue
        model_name = uri.removeprefix("model://")
        pose = parse_pose(include.findtext("pose") or model.findtext("pose"))
        static_text = include.findtext("static", model.findtext("static", "true"))
        dynamic_static = "static" if static_text.strip().lower() == "true" else "dynamic"
        collision, visual, corners, notes = model_geometry(model_name)
        footprint = None
        if corners and abs(pose.z) < 100:
            footprint = transform_corners(corners, pose)
        objects.append(
            MapObject(
                name=name,
                model=uri,
                source_file=str(WORLD_FILE.relative_to(REPO_ROOT)),
                pose=pose,
                collision=collision,
                visual=visual,
                dynamic_static=dynamic_static,
                category="world_model",
                footprint=footprint,
                notes=notes,
            )
        )

    for actor in root.findall(".//world/actor"):
        name = actor.attrib.get("name", "actor")
        pose = parse_pose(actor.findtext("pose"))
        waypoints = actor.findall(".//waypoint")
        if waypoints:
            pose = parse_pose(waypoints[0].findtext("pose"))
        objects.append(
            MapObject(
                name=name,
                model=actor.findtext(".//skin/filename", "actor"),
                source_file=str(WORLD_FILE.relative_to(REPO_ROOT)),
                pose=pose,
                collision=False,
                visual=True,
                dynamic_static="dynamic",
                category="world_actor_visual_only",
                footprint=transform_corners(bbox_corners(-0.35, -0.35, 0.35, 0.35), pose),
                notes="Gazebo actor animation; no explicit collision geometry in hospital.sdf",
            )
        )
    return objects


def semantic_data() -> dict:
    return yaml.safe_load(SEMANTIC_FILE.read_text()) or {}


def parse_humans(scene: dict) -> list[Human]:
    profiles = {
        "doctor": ("Scrubs", "model://Scrubs/meshes/scrubs.obj", 0.34, 1.65),
        "nurse": ("Nurse", "model://Nurse/meshes/Nurse.obj", 0.34, 1.65),
        "patient": ("PatientFSit", "model://PatientFSit/meshes/PatientFSit.obj", 0.38, 1.20),
        "visitor": ("FemaleVisitor", "model://FemaleVisitor/meshes/FemaleVisitor.obj", 0.34, 1.65),
    }
    humans: list[Human] = []
    for item in scene.get("pedestrians", []):
        role = str(item.get("role", "visitor"))
        model, visual_uri, radius, height = profiles.get(role, profiles["visitor"])
        spawn = pose_from_mapping(item.get("start"))
        humans.append(
            Human(
                name=item["name"],
                role=role,
                model=str(item.get("model", model)),
                visual_uri=str(item.get("visual_uri", visual_uri)),
                spawn=spawn,
                trajectory_file=str(SEMANTIC_FILE.relative_to(REPO_ROOT)),
                waypoints=[{k: float(v) for k, v in wp.items()} for wp in item.get("waypoints", [])],
                speed_mps=float(item.get("speed_mps", 0.4)),
                dwell_s=float(item.get("dwell_s", 0.0)),
                dynamic=bool(item.get("waypoints")),
                collision_radius=float(item.get("collision_radius", radius)),
                collision_height=float(item.get("collision_height", height)),
            )
        )
    return humans


def semantic_objects(scene: dict) -> list[MapObject]:
    objects: list[MapObject] = []
    for sign in scene.get("room_signs", []):
        pose = pose_from_mapping(sign.get("pose"))
        objects.append(
            MapObject(
                name=sign["name"],
                model=f"generated_sign:{sign.get('label', sign['name'])}",
                source_file=str(SEMANTIC_FILE.relative_to(REPO_ROOT)),
                pose=pose,
                collision=True,
                visual=True,
                dynamic_static="static",
                category="semantic_room_sign",
                footprint=transform_corners(bbox_corners(-0.625, -0.02, 0.625, 0.02), pose),
                notes="Generated at runtime by semantic_scene_spawner.py",
            )
        )
    for obstacle in scene.get("static_obstacles", []):
        model_name = obstacle["model"]
        pose = pose_from_mapping(obstacle.get("pose"))
        collision, visual, corners, notes = model_geometry(model_name)
        objects.append(
            MapObject(
                name=obstacle["name"],
                model=f"model://{model_name}",
                source_file=str(SEMANTIC_FILE.relative_to(REPO_ROOT)),
                pose=pose,
                collision=collision,
                visual=visual,
                dynamic_static="static",
                category="semantic_static_obstacle",
                footprint=transform_corners(corners, pose) if corners else None,
                notes=notes,
            )
        )
    for human in parse_humans(scene):
        pose = human.spawn
        objects.append(
            MapObject(
                name=human.name,
                model=human.visual_uri,
                source_file=str(SEMANTIC_FILE.relative_to(REPO_ROOT)),
                pose=pose,
                collision=True,
                visual=True,
                dynamic_static="dynamic" if human.dynamic else "static",
                category="semantic_pedestrian",
                footprint=transform_corners(
                    bbox_corners(-human.collision_radius, -human.collision_radius, human.collision_radius, human.collision_radius),
                    pose,
                ),
                notes=f"role={human.role}; cylinder collision r={human.collision_radius} h={human.collision_height}",
            )
        )
    return objects


def parse_robot_spawn() -> list[MapObject]:
    api_text = API_FILE.read_text()
    spawn_block = api_text.split("def api_spawn_robot", 1)[1].split("res = spawn_robot_and_start_autopilot", 1)[0]
    # For the first spawned robot idx == 1, so x = 2.0 * (idx - 1) evaluates to 0.0.
    x = 0.0 if re.search(r"x\s*=\s*2\.0\s*\*\s*\(idx\s*-\s*1\)", spawn_block) else 0.0
    y = float(re.search(r"^\s*y\s*=\s*([\d.\-]+)", spawn_block, re.MULTILINE).group(1))
    z = float(re.search(r"^\s*z\s*=\s*([\d.\-]+)", spawn_block, re.MULTILINE).group(1))
    yaw = float(re.search(r"^\s*yaw\s*=\s*([\d.\-]+)", spawn_block, re.MULTILINE).group(1))
    pose = Pose(x=x, y=y, z=z, yaw=yaw)
    collision, visual, corners, notes = model_geometry("robots/smb_arl")
    if corners is None:
        corners = bbox_corners(-0.4, -0.2, 0.4, 0.2)
    return [
        MapObject(
            name="robot_spawn_smb_arl_1_api_default",
            model="model://robots/smb_arl",
            source_file=str(API_FILE.relative_to(REPO_ROOT)),
            pose=pose,
            collision=True,
            visual=True,
            dynamic_static="dynamic",
            category="robot_spawn",
            footprint=transform_corners(corners, pose),
            notes=f"Spawned by /api/robot/spawn; model geometry notes: {notes}",
        )
    ]


def room_table(scene: dict) -> list[dict]:
    rooms = []
    for sign in scene.get("room_signs", []):
        pose = pose_from_mapping(sign.get("pose"))
        rooms.append(
            {
                "name": sign.get("label", sign["name"]),
                "center_x": pose.x,
                "center_y": pose.y,
                "bbox": None,
                "size_m": None,
                "source": str(SEMANTIC_FILE.relative_to(REPO_ROOT)),
                "notes": "Only semantic sign pose exists; no explicit room polygon/bounding box in repo.",
            }
        )
    return rooms


def draw_map(objects: list[MapObject], humans: list[Human], scene: dict) -> None:
    drawable = [obj for obj in objects if obj.footprint]
    xs = [p[0] for obj in drawable for p in obj.footprint]
    ys = [p[1] for obj in drawable for p in obj.footprint]
    minx, maxx = math.floor(min(xs) - 2), math.ceil(max(xs) + 2)
    miny, maxy = math.floor(min(ys) - 2), math.ceil(max(ys) + 2)

    fig_w = max(10, (maxx - minx) * 0.35)
    fig_h = max(10, (maxy - miny) * 0.35)
    fig, ax = plt.subplots(figsize=(fig_w, fig_h))
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlim(minx, maxx)
    ax.set_ylim(miny, maxy)
    ax.set_xticks(range(minx, maxx + 1, 1))
    ax.set_yticks(range(miny, maxy + 1, 1))
    ax.grid(True, which="major", color="#d8d8d8", linewidth=0.35)
    ax.axhline(0, color="black", linewidth=1.0)
    ax.axvline(0, color="black", linewidth=1.0)
    ax.plot([0], [0], marker="o", color="red")
    ax.text(0.2, 0.2, "(0,0)", color="red", fontsize=8)
    ax.annotate("+X", xy=(maxx - 0.5, 0), xytext=(maxx - 4, 1), arrowprops={"arrowstyle": "->"}, fontsize=10)
    ax.annotate("+Y", xy=(0, maxy - 0.5), xytext=(1, maxy - 4), arrowprops={"arrowstyle": "->"}, fontsize=10)

    colors = {
        "world_model": "#95a5a6",
        "world_actor_visual_only": "#f39c12",
        "semantic_room_sign": "#2e86de",
        "semantic_static_obstacle": "#8e44ad",
        "semantic_pedestrian": "#e74c3c",
        "robot_spawn": "#27ae60",
    }
    alphas = {
        "world_model": 0.32,
        "world_actor_visual_only": 0.75,
        "semantic_room_sign": 0.85,
        "semantic_static_obstacle": 0.65,
        "semantic_pedestrian": 0.9,
        "robot_spawn": 0.9,
    }

    for obj in drawable:
        if obj.pose.z < -100 or obj.pose.z > 100:
            continue
        patch = Polygon(
            obj.footprint,
            closed=True,
            facecolor=colors.get(obj.category, "#777777"),
            edgecolor="black" if obj.collision else "#777777",
            linewidth=0.45,
            alpha=alphas.get(obj.category, 0.45),
        )
        ax.add_patch(patch)
        if obj.category in {"semantic_pedestrian", "semantic_room_sign", "robot_spawn"}:
            ax.text(obj.pose.x, obj.pose.y, obj.name, fontsize=6, ha="center", va="center")

    for human in humans:
        points = [{"x": human.spawn.x, "y": human.spawn.y}] + human.waypoints
        if len(points) > 1:
            xs_path = [p["x"] for p in points]
            ys_path = [p["y"] for p in points]
            ax.plot(xs_path, ys_path, color="#c0392b", linewidth=1.1, marker="o", markersize=2.5)
            for i, p in enumerate(points):
                label = "S" if i == 0 else f"W{i}"
                ax.text(p["x"] + 0.12, p["y"] + 0.12, f"{human.name}:{label}", fontsize=5, color="#7b241c")

    for sign in scene.get("room_signs", []):
        pose = pose_from_mapping(sign.get("pose"))
        ax.text(pose.x, pose.y + 0.4, sign.get("label", sign["name"]), fontsize=7, color="#154360", ha="center")

    ax.set_title("Hospital Gazebo Engineering Map (1 m grid, source-derived footprints)")
    ax.set_xlabel("Gazebo world X [m]")
    ax.set_ylabel("Gazebo world Y [m]")

    legend_handles = [
        Rectangle((0, 0), 1, 1, color=colors[k], alpha=alphas[k], label=k)
        for k in ["world_model", "semantic_static_obstacle", "semantic_room_sign", "semantic_pedestrian", "robot_spawn", "world_actor_visual_only"]
    ]
    ax.legend(handles=legend_handles, loc="upper right", fontsize=7)
    fig.tight_layout()
    fig.savefig(OUTPUT_DIR / "hospital_engineering_map.png", dpi=220)
    fig.savefig(OUTPUT_DIR / "hospital_engineering_map.svg")
    fig.savefig(OUTPUT_DIR / "hospital_engineering_map.pdf")
    plt.close(fig)


def markdown_table(headers: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join(["---"] * len(headers)) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(str(v).replace("\n", " ") for v in row) + " |")
    return "\n".join(lines)


def write_markdown(objects: list[MapObject], humans: list[Human], rooms: list[dict]) -> None:
    active_objects = [o for o in objects if abs(o.pose.z) < 100]
    obj_rows = []
    for o in active_objects:
        obj_rows.append([
            o.name,
            o.model,
            o.source_file,
            f"{o.pose.x:.3f}",
            f"{o.pose.y:.3f}",
            f"{o.pose.z:.3f}",
            f"{o.pose.roll:.3f}",
            f"{o.pose.pitch:.3f}",
            f"{o.pose.yaw:.3f}",
            "yes" if o.collision else "no",
            "yes" if o.visual else "no",
            o.dynamic_static,
            o.category,
        ])

    human_rows = []
    for h in humans:
        human_rows.append([
            h.name,
            h.role,
            h.visual_uri,
            f"{h.spawn.x:.3f}",
            f"{h.spawn.y:.3f}",
            f"{h.spawn.yaw:.3f}",
            h.trajectory_file,
            " -> ".join([f"({wp['x']:.2f},{wp['y']:.2f})" for wp in h.waypoints]),
            f"{h.speed_mps:.2f}",
        ])

    room_rows = []
    for r in rooms:
        room_rows.append([
            r["name"],
            f"({r['center_x']:.3f}, {r['center_y']:.3f})",
            r["bbox"] or "not defined",
            r["size_m"] or "not defined",
            r["source"],
            r["notes"],
        ])

    waypoint_sections = []
    for h in humans:
        points = [f"Start ({h.spawn.x:.2f}, {h.spawn.y:.2f}, yaw={h.spawn.yaw:.2f})"]
        points += [f"W{i} ({wp['x']:.2f}, {wp['y']:.2f})" for i, wp in enumerate(h.waypoints, 1)]
        waypoint_sections.append(f"### {h.name}\n" + "\n↓\n".join(points))

    md = f"""# Hospital Engineering Map

Generated from source files, not by visual tracing.

## Exports

- `hospital_engineering_map.png`
- `hospital_engineering_map.svg`
- `hospital_engineering_map.pdf`
- `hospital_engineering_map.json`

## Source Files

- World/pose source: `{WORLD_FILE.relative_to(REPO_ROOT)}`
- Semantic pedestrians/signs/obstacles: `{SEMANTIC_FILE.relative_to(REPO_ROOT)}`
- Semantic spawner logic: `unified_autonomy_stack/workspaces/robot_bringup/scripts/ros2/semantic_scene_spawner.py`
- Robot API spawn default: `{API_FILE.relative_to(REPO_ROOT)}`
- Launch include: `{UGV_LAUNCH.relative_to(REPO_ROOT)}`

## Coordinate Convention

- Frame: Gazebo world `map`
- Units: meters and radians
- Pose order in SDF: `x y z roll pitch yaw`
- Pose order in semantic YAML: `x, y, z, roll, pitch, yaw`
- Grid in exported map: 1 meter
- Robot API default spawn for first robot: `(0.0, 15.0, 0.5, yaw=-1.570796)`

## Object Table

{markdown_table(["Name", "Model", "File", "x", "y", "z", "roll", "pitch", "yaw", "Collision", "Visual", "Static/Dynamic", "Category"], obj_rows)}

## Room Table

Room polygons/bounding boxes are not explicitly defined in the repo. The rows below are semantic room signs from YAML, so center is the sign pose, not a room centroid.

{markdown_table(["Room/Sign", "Known Coordinate", "Bounding Box", "Size", "Source", "Notes"], room_rows)}

## Human Table

{markdown_table(["Name", "Role", "Visual Mesh", "Spawn x", "Spawn y", "Yaw", "Trajectory File", "Waypoints", "Speed m/s"], human_rows)}

## Waypoint Map

{chr(10).join(waypoint_sections)}

## How To Edit

- Move a world object: edit its `<pose>` in `{WORLD_FILE.relative_to(REPO_ROOT)}`.
- Move a semantic obstacle/sign/person: edit `{SEMANTIC_FILE.relative_to(REPO_ROOT)}`.
- Change robot API spawn: edit `x`, `y`, `z`, `yaw` in `{API_FILE.relative_to(REPO_ROOT)}` inside `api_spawn_robot`.
- Change robot launch defaults only for the commented launch spawn block: edit args `x`, `y`, `z`, `Y` in `{UGV_LAUNCH.relative_to(REPO_ROOT)}`.
- Add a person: add a new item under `pedestrians:` in `{SEMANTIC_FILE.relative_to(REPO_ROOT)}`.
- Change pedestrian appearance: edit `role` or add `visual_uri`, `collision_radius`, `collision_height` under that pedestrian item.
"""
    (OUTPUT_DIR / "hospital_engineering_map.md").write_text(md, encoding="utf-8")


def write_json(objects: list[MapObject], humans: list[Human], rooms: list[dict]) -> None:
    data = {
        "source_files": {
            "world": str(WORLD_FILE.relative_to(REPO_ROOT)),
            "semantic_scene": str(SEMANTIC_FILE.relative_to(REPO_ROOT)),
            "ugv_launch": str(UGV_LAUNCH.relative_to(REPO_ROOT)),
            "api_spawn": str(API_FILE.relative_to(REPO_ROOT)),
        },
        "coordinate_frame": "Gazebo world frame named map",
        "units": {"linear": "meter", "angular": "radian"},
        "objects": [
            {
                **asdict(o),
                "pose": asdict(o.pose),
            }
            for o in objects
        ],
        "humans": [
            {
                **asdict(h),
                "spawn": asdict(h.spawn),
            }
            for h in humans
        ],
        "rooms": rooms,
    }
    (OUTPUT_DIR / "hospital_engineering_map.json").write_text(json.dumps(data, indent=2), encoding="utf-8")


def main() -> None:
    scene = semantic_data()
    world_objects = parse_world_objects()
    humans = parse_humans(scene)
    objects = world_objects + semantic_objects(scene) + parse_robot_spawn()
    rooms = room_table(scene)
    write_json(objects, humans, rooms)
    write_markdown(objects, humans, rooms)
    draw_map(objects, humans, scene)
    print(f"Wrote engineering map artifacts to {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
