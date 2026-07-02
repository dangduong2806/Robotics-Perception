#!/usr/bin/env python3
"""Run a detector over saved episode frames and emit event-level predictions.

Expected frame layout:

    data/eval_frames/ep_001/frame_0000.png
    data/eval_frames/ep_001/frame_0001.png
    data/eval_frames/ep_002/frame_0000.png

The script uses event-level GT only to know which classes to query per episode.
For negative episodes it queries a small hazard class list so false alarms can
still be measured.
"""

import argparse
import csv
import json
import sys
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Sequence

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))


def parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def parse_float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    return float(value)


def load_yaml(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_episode_sample_periods(episodes_path: Path) -> Dict[str, float]:
    config = load_yaml(episodes_path)
    default_period = float((config.get("defaults") or {}).get("sample_period_s", 0.5))
    periods = {}
    for episode in config.get("episodes") or []:
        periods[episode["episode_id"]] = float(episode.get("sample_period_s", default_period))
    return periods


def load_ground_truth(path: Path) -> Dict[str, Dict[str, Any]]:
    episodes: Dict[str, Dict[str, Any]] = {}
    with path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            episode = episodes.setdefault(
                row["episode_id"],
                {
                    "episode_id": row["episode_id"],
                    "scene_family": row.get("scene_family", ""),
                    "scenario": row.get("scenario", ""),
                    "hazard_types": set(),
                },
            )
            if parse_bool(row.get("hazard_present")):
                hazard_type = str(row.get("hazard_type", "")).strip()
                if hazard_type:
                    episode["hazard_types"].add(hazard_type)
    return episodes


def frame_paths(episode_dir: Path) -> List[Path]:
    suffixes = {".jpg", ".jpeg", ".png", ".bmp"}
    return sorted(path for path in episode_dir.iterdir() if path.suffix.lower() in suffixes)


def make_detector(args: argparse.Namespace):
    if args.detector == "yolo":
        from src.perception import YoloDetector

        return YoloDetector(args.yolo_config)
    if args.detector == "vlm":
        from src.perception import VlmDetector

        return VlmDetector(args.vlm_config)
    raise ValueError(f"Unsupported detector: {args.detector}")


def load_image_rgb(path: Path):
    try:
        import cv2

        image_bgr = cv2.imread(str(path))
        if image_bgr is not None:
            return cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
    except ImportError:
        pass

    from PIL import Image
    import numpy as np

    with Image.open(path) as image:
        return np.asarray(image.convert("RGB"))


def episodes_with_frame_dirs(
    episodes: Mapping[str, Dict[str, Any]],
    frames_root: Path,
) -> Dict[str, Dict[str, Any]]:
    return {
        episode_id: episode
        for episode_id, episode in episodes.items()
        if (frames_root / episode_id).exists()
    }


def query_classes_for_episode(
    episode: Mapping[str, Any],
    negative_classes: Sequence[str],
) -> List[str]:
    hazard_types = sorted(episode.get("hazard_types") or [])
    if hazard_types:
        return hazard_types
    return list(negative_classes)


def emit_detection_event(
    episode: Mapping[str, Any],
    frame_path: Path,
    target_name: str,
    box: List[float],
    confidence: float,
    time_s: float,
    latency_ms: float,
    args: argparse.Namespace,
) -> Dict[str, Any]:
    return {
        "episode_id": episode["episode_id"],
        "time_s": time_s,
        "scene_family": episode.get("scene_family", ""),
        "scenario": episode.get("scenario", ""),
        "sensor_config": args.sensor_config,
        "model": args.model_name or args.detector,
        "pred_hazard_present": True,
        "pred_hazard_type": target_name,
        "pred_confidence": float(confidence),
        "latency_ms": float(latency_ms),
        "box": [float(v) for v in box],
        "frame_path": str(frame_path),
        "source": f"{args.detector}_frames",
    }


def run_detector_on_frames(
    detector,
    episodes: Mapping[str, Dict[str, Any]],
    sample_periods: Mapping[str, float],
    args: argparse.Namespace,
) -> Iterable[Dict[str, Any]]:
    negative_classes = [item.strip() for item in args.negative_classes.split(",") if item.strip()]
    frames_root = Path(args.frames_root)

    for episode_id, episode in sorted(episodes.items()):
        episode_dir = frames_root / episode_id
        if not episode_dir.exists():
            if args.strict_frames:
                raise FileNotFoundError(f"Missing frame directory: {episode_dir}")
            continue

        targets = query_classes_for_episode(episode, negative_classes)
        sample_period = float(sample_periods.get(episode_id, args.sample_period_s))
        last_emit_time_by_target: Dict[str, float] = defaultdict(lambda: -1e9)

        for frame_index, frame_path in enumerate(frame_paths(episode_dir)):
            time_s = frame_index * sample_period
            image_rgb = load_image_rgb(frame_path)
            if image_rgb is None:
                continue

            for target in targets:
                started = time.perf_counter()
                box, confidence = detector.detect(image_rgb, target)
                latency_ms = (time.perf_counter() - started) * 1000.0
                if box is None or confidence < args.confidence_threshold:
                    continue
                if time_s - last_emit_time_by_target[target] < args.event_cooldown_s:
                    continue
                last_emit_time_by_target[target] = time_s
                yield emit_detection_event(
                    episode,
                    frame_path,
                    target,
                    box,
                    confidence,
                    time_s,
                    latency_ms,
                    args,
                )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create eval_predictions.jsonl by running a detector on saved frames."
    )
    parser.add_argument("--detector", choices=["yolo", "vlm"], default="yolo")
    parser.add_argument("--episodes", default="configs/eval_episodes.yaml")
    parser.add_argument("--ground-truth", default="logs/eval/eval_ground_truth.csv")
    parser.add_argument("--frames-root", default="data/eval_frames")
    parser.add_argument("--output", default="logs/eval/eval_predictions.jsonl")
    parser.add_argument("--yolo-config", default="configs/yolo_config.yaml")
    parser.add_argument("--vlm-config", default="configs/vlm_config.yaml")
    parser.add_argument("--model-name", default="")
    parser.add_argument("--sensor-config", default="rgbd_front_imu")
    parser.add_argument("--confidence-threshold", type=float, default=0.25)
    parser.add_argument("--sample-period-s", type=float, default=0.5)
    parser.add_argument("--event-cooldown-s", type=float, default=1.0)
    parser.add_argument(
        "--negative-classes",
        default="person,cart,chair,bed,obstacle",
        help="Comma-separated classes to query in no-hazard episodes.",
    )
    parser.add_argument("--strict-frames", action="store_true")
    args = parser.parse_args()

    episodes = load_ground_truth(Path(args.ground_truth))
    sample_periods = load_episode_sample_periods(Path(args.episodes))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)

    runnable_episodes = episodes_with_frame_dirs(episodes, Path(args.frames_root))
    if not runnable_episodes:
        output.write_text("", encoding="utf-8")
        print(f"No frame directories found under {args.frames_root}; wrote empty {output}")
        return 0

    detector = make_detector(args)

    count = 0
    with output.open("w", encoding="utf-8") as f:
        for event in run_detector_on_frames(detector, runnable_episodes, sample_periods, args):
            f.write(json.dumps(event) + "\n")
            count += 1

    print(f"Wrote {count} detection events to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
