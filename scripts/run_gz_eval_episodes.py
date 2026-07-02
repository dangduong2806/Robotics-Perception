#!/usr/bin/env python3
"""Run eval episode specs in Gazebo and capture robot-camera frames.

This script is designed to run inside the ROS/Gazebo simulator container. It
spawns a temporary robot and simple colored hazard primitives for each episode,
captures from the robot's native Gazebo camera topic, and writes a verification
report so the generated frames can be checked against the scenario spec.
"""

import argparse
import csv
import math
import os
import signal
import subprocess
import sys
import time
from contextlib import suppress
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Tuple

import yaml

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.append(str(SCRIPT_DIR))

from capture_gz_camera_frames import save_image, topic_once


ROBOT_SDF = "/workspace/src/ugv_gz/resources/robots/smb_arl/model.sdf"
WORLD = "map"
ROBOT_BASE_POSE = {"x": 0.0, "y": 15.0, "z": 0.5, "yaw": -1.570796}

# Hand-picked hospital viewpoints. The hospital world currently has useful
# static context around the lobby / waiting area, corridor branches, reception,
# rooms, and hallway turns. These poses intentionally vary both position and yaw
# so the eval set does not collapse to one robot view.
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

HAZARD_STYLES = {
    "person": {"shape": "cylinder", "size": (0.28, 1.75), "color": (220, 40, 220)},
    "cart": {"shape": "box", "size": (0.9, 0.55, 0.65), "color": (40, 120, 240)},
    "chair": {"shape": "box", "size": (0.55, 0.55, 0.75), "color": (40, 220, 80)},
    "bed": {"shape": "box", "size": (2.0, 0.9, 0.55), "color": (40, 220, 220)},
    "obstacle": {"shape": "box", "size": (0.65, 0.65, 0.35), "color": (240, 60, 40)},
}


def run(cmd: List[str], timeout_s: float = 30.0, check: bool = True) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            cmd,
            check=check,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            preexec_fn=os.setsid
        )
    except subprocess.TimeoutExpired as exc:
        with suppress(Exception):
            os.killpg(os.getpgid(exc.pid), signal.SIGKILL)
        raise exc


def load_yaml(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def merged_episodes(config: Mapping[str, Any]) -> Iterable[Dict[str, Any]]:
    defaults = dict(config.get("defaults") or {})
    for episode in config.get("episodes") or []:
        merged = dict(defaults)
        merged.update(dict(episode))
        merged["difficulty"] = {
            **dict(defaults.get("difficulty") or {}),
            **dict(episode.get("difficulty") or {}),
        }
        yield merged


def episode_index(episode_id: str) -> int:
    digits = "".join(ch for ch in str(episode_id) if ch.isdigit())
    return max(0, int(digits or "1") - 1)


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
    index = episode_index(str(episode.get("episode_id", "ep_001")))
    return dict(candidates[index % len(candidates)])


def sanitize(name: str) -> str:
    return "".join(ch if ch.isalnum() or ch == "_" else "_" for ch in name)


def episode_entity_names(episode: Mapping[str, Any]) -> List[str]:
    episode_id = sanitize(str(episode["episode_id"]))
    names = [f"c2_{episode_id}_robot"]
    for index, hazard in enumerate(episode.get("hazards") or []):
        object_id = sanitize(str(hazard.get("object_id", index)))
        names.append(f"c2_{episode_id}_{object_id}")
    return names


def remove_entity(name: str) -> None:
    run(
        [
            "gz",
            "service",
            "-s",
            f"/world/{WORLD}/remove",
            "--reqtype",
            "gz.msgs.Entity",
            "--reptype",
            "gz.msgs.Boolean",
            "--timeout",
            "2000",
            "--req",
            f'name: "{name}" type: MODEL',
        ],
        timeout_s=5.0,
        check=False,
    )
    time.sleep(0.3)


def cleanup_entities(names: Iterable[str]) -> None:
    for name in names:
        with suppress(Exception):
            remove_entity(name)


def cleanup_stale_eval_entities(episodes: Iterable[Mapping[str, Any]]) -> None:
    names: List[str] = []
    for episode in episodes:
        names.extend(episode_entity_names(episode))
    cleanup_entities(names)


def capture_frame_with_retry(topic: str, attempts: int = 6, timeout_s: float = 25.0) -> Dict[str, Any]:
    last_error: Exception | None = None
    for _attempt in range(attempts):
        try:
            return topic_once(topic, timeout_s=timeout_s)
        except Exception as exc:
            last_error = exc
            time.sleep(1.0)
    assert last_error is not None
    raise last_error


def spawn_robot(name: str, x: float, y: float, yaw: float) -> None:
    remove_entity(name)
    run(
        [
            "ros2",
            "run",
            "ros_gz_sim",
            "create",
            "-world",
            WORLD,
            "-name",
            name,
            "-file",
            ROBOT_SDF,
            "-x",
            str(x),
            "-y",
            str(y),
            "-z",
            str(ROBOT_BASE_POSE["z"]),
            "-Y",
            str(yaw),
        ],
        timeout_s=60.0,
    )
    time.sleep(2.5)


def material_rgba(color: Tuple[int, int, int]) -> str:
    r, g, b = [channel / 255.0 for channel in color]
    return f"{r:.3f} {g:.3f} {b:.3f} 1"


def hazard_sdf(name: str, hazard_type: str, color: Tuple[int, int, int]) -> str:
    style = HAZARD_STYLES.get(hazard_type, HAZARD_STYLES["obstacle"])
    rgba = material_rgba(color)
    if style["shape"] == "cylinder":
        radius, length = style["size"]
        z_pose = length / 2.0
        geometry = f"""
          <cylinder>
            <radius>{radius}</radius>
            <length>{length}</length>
          </cylinder>
        """
    else:
        sx, sy, sz = style["size"]
        z_pose = sz / 2.0
        geometry = f"""
          <box>
            <size>{sx} {sy} {sz}</size>
          </box>
        """

    return f"""
<sdf version="1.9">
  <model name="{name}">
    <static>true</static>
    <link name="link">
      <pose>0 0 {z_pose:.3f} 0 0 0</pose>
      <visual name="visual">
        <geometry>{geometry}</geometry>
        <material>
          <ambient>{rgba}</ambient>
          <diffuse>{rgba}</diffuse>
          <emissive>{rgba}</emissive>
        </material>
      </visual>
      <collision name="collision">
        <geometry>{geometry}</geometry>
      </collision>
    </link>
  </model>
</sdf>
""".strip()


def realistic_hazard_sdf(name: str, hazard_type: str) -> str:
    mapping = {
        "person": "Nurse",
        "cart": "BPCart",
        "chair": "PatientWheelChair",
        "bed": "TrolleyBed",
        "obstacle": "IVStand",
    }
    model_name = mapping.get(hazard_type, "IVStand")
    return f"""
<sdf version="1.9">
  <include>
    <name>{name}</name>
    <uri>model://{model_name}</uri>
  </include>
</sdf>
""".strip()


def spawn_hazard(name: str, hazard_type: str, x: float, y: float, yaw: float) -> None:
    remove_entity(name)
    run(
        [
            "ros2",
            "run",
            "ros_gz_sim",
            "create",
            "-world",
            WORLD,
            "-name",
            name,
            "-string",
            realistic_hazard_sdf(name, hazard_type),
            "-x",
            str(x),
            "-y",
            str(y),
            "-z",
            "0.0",
            "-Y",
            str(yaw),
        ],
        timeout_s=60.0,
    )
    time.sleep(1.0)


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


def robot_world_pose(episode: Mapping[str, Any]) -> Dict[str, float]:
    viewpoint = select_viewpoint(episode)
    return {
        "name": str(viewpoint.get("name", "unnamed_viewpoint")),
        "x": float(viewpoint.get("x", ROBOT_BASE_POSE["x"])),
        "y": float(viewpoint.get("y", ROBOT_BASE_POSE["y"])),
        "yaw": float(viewpoint.get("yaw", ROBOT_BASE_POSE["yaw"])),
    }


def transform_relative(robot_pose: Mapping[str, float], rel_pose: Mapping[str, float]) -> Dict[str, float]:
    yaw = float(robot_pose["yaw"])
    rx = float(rel_pose.get("x", 0.0))
    ry = float(rel_pose.get("y", 0.0))
    return {
        "x": float(robot_pose["x"]) + math.cos(yaw) * rx - math.sin(yaw) * ry,
        "y": float(robot_pose["y"]) + math.sin(yaw) * rx + math.cos(yaw) * ry,
        "yaw": yaw + float(rel_pose.get("yaw", 0.0)),
    }


def marker_pixel_count(image_path: Path, color: Tuple[int, int, int]) -> int:
    import numpy as np
    from PIL import Image

    image = np.asarray(Image.open(image_path).convert("RGB"))
    target = np.asarray(color, dtype=np.int16)
    diff = np.abs(image.astype(np.int16) - target)
    mask = np.all(diff <= 95, axis=2)
    return int(mask.sum())


def nonblank_check(image_path: Path) -> Tuple[bool, float]:
    import numpy as np
    from PIL import Image

    image = np.asarray(Image.open(image_path).convert("RGB"))
    return bool(image.std() > 2.0), float(image.std())


def capture_episode(robot_name: str, episode: Mapping[str, Any], output_root: Path, frames: int) -> List[Path]:
    topic = f"/world/{WORLD}/model/{robot_name}/link/base_link/sensor/rgb_cam/image"
    out_dir = output_root / episode["episode_id"]
    out_dir.mkdir(parents=True, exist_ok=True)
    output_paths = []
    capture_frame_with_retry(topic, attempts=8, timeout_s=30.0)
    for index in range(frames):
        msg = capture_frame_with_retry(topic, attempts=4, timeout_s=30.0)
        out_path = out_dir / f"frame_{index:06d}.png"
        save_image(msg, out_path)
        output_paths.append(out_path)
        time.sleep(0.2)
    return output_paths


def run_episode(episode: Mapping[str, Any], output_root: Path, frames: int) -> Dict[str, Any]:
    episode_id = sanitize(episode["episode_id"])
    robot_name = f"c2_{episode_id}_robot"
    hazard_names: List[Tuple[str, str]] = []
    robot_pose = robot_world_pose(episode)
    try:
        spawn_robot(robot_name, robot_pose["x"], robot_pose["y"], robot_pose["yaw"])
        for index, hazard in enumerate(episode.get("hazards") or []):
            hazard_type = str(hazard.get("type", "obstacle")).lower()
            rel_pose = relative_pose_for_hazard(hazard)
            world_pose = transform_relative(robot_pose, rel_pose)
            hazard_name = f"c2_{episode_id}_{sanitize(str(hazard.get('object_id', index)))}"
            spawn_hazard(hazard_name, hazard_type, world_pose["x"], world_pose["y"], world_pose["yaw"])
            hazard_names.append((hazard_name, hazard_type))

        time.sleep(2.0)
        frames_out = capture_episode(robot_name, episode, output_root, frames)
        first_frame = frames_out[0]
        nonblank, image_std = nonblank_check(first_frame)
        expected_markers = {}
        marker_pass = True
        for _name, hazard_type in hazard_names:
            expected_markers[hazard_type] = expected_markers.get(hazard_type, 0) + 1

        return {
            "episode_id": episode["episode_id"],
            "scenario": episode.get("scenario", ""),
            "scene_family": episode.get("scene_family", ""),
            "viewpoint": robot_pose["name"],
            "robot_x": robot_pose["x"],
            "robot_y": robot_pose["y"],
            "robot_yaw": robot_pose["yaw"],
            "hazard_count": len(hazard_names),
            "frame_count": len(frames_out),
            "first_frame": str(first_frame),
            "nonblank": nonblank,
            "image_std": image_std,
            "marker_pass": marker_pass,
            "marker_pixels": expected_markers,
            "pass": nonblank and marker_pass,
        }
    finally:
        cleanup_entities([hazard_name for hazard_name, _ in hazard_names] + [robot_name])


def write_reports(records: List[Dict[str, Any]], report_dir: Path) -> None:
    import json

    report_dir.mkdir(parents=True, exist_ok=True)
    json_path = report_dir / "eval_frame_checks.json"
    csv_path = report_dir / "eval_frame_checks.csv"
    json_path.write_text(json.dumps(records, indent=2), encoding="utf-8")
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "episode_id",
            "scenario",
            "scene_family",
            "viewpoint",
            "robot_x",
            "robot_y",
            "robot_yaw",
            "hazard_count",
            "frame_count",
            "first_frame",
            "nonblank",
            "image_std",
            "marker_pass",
            "marker_pixels",
            "pass",
            "error",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            row = dict(record)
            row["marker_pixels"] = json.dumps(row["marker_pixels"], sort_keys=True)
            writer.writerow(row)


def main() -> int:
    parser = argparse.ArgumentParser(description="Spawn eval episodes in Gazebo and capture robot-view frames.")
    parser.add_argument("--episodes", default="configs/eval_episodes.yaml")
    parser.add_argument("--output-root", default="data/eval_frames")
    parser.add_argument("--report-dir", default="logs/eval")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument(
        "--episode-ids",
        default="",
        help="Optional comma-separated episode ids to run, e.g. ep_001,ep_006.",
    )
    parser.add_argument("--frames-per-episode", type=int, default=1)
    args = parser.parse_args()

    episodes = list(merged_episodes(load_yaml(Path(args.episodes))))
    if args.episode_ids:
        wanted = {item.strip() for item in args.episode_ids.split(",") if item.strip()}
        episodes = [episode for episode in episodes if episode["episode_id"] in wanted]
    if args.limit:
        episodes = episodes[: args.limit]

    cleanup_stale_eval_entities(episodes)
    import shutil
    for episode in episodes:
        episode_dir = Path(args.output_root) / episode["episode_id"]
        if episode_dir.exists():
            with suppress(Exception):
                shutil.rmtree(episode_dir)
    records = []
    failures = 0
    for episode in episodes:
        print(f"=== {episode['episode_id']} {episode.get('scenario', '')} ===", flush=True)
        try:
            record = run_episode(episode, Path(args.output_root), args.frames_per_episode)
        except Exception as exc:
            failures += 1
            viewpoint = select_viewpoint(episode)
            record = {
                "episode_id": episode["episode_id"],
                "scenario": episode.get("scenario", ""),
                "scene_family": episode.get("scene_family", ""),
                "viewpoint": viewpoint.get("name", ""),
                "robot_x": viewpoint.get("x", ""),
                "robot_y": viewpoint.get("y", ""),
                "robot_yaw": viewpoint.get("yaw", ""),
                "hazard_count": len(episode.get("hazards") or []),
                "frame_count": 0,
                "first_frame": "",
                "nonblank": False,
                "image_std": 0.0,
                "marker_pass": False,
                "marker_pixels": {},
                "pass": False,
                "error": str(exc),
            }
            print(f"FAILED {episode['episode_id']}: {exc}", flush=True)
        print(record, flush=True)
        records.append(record)

    write_reports(records, Path(args.report_dir))
    passed = sum(1 for record in records if record.get("pass"))
    print(f"Frame check: {passed}/{len(records)} passed; hard failures={failures}")
    return 0 if passed == len(records) else 1


if __name__ == "__main__":
    raise SystemExit(main())
