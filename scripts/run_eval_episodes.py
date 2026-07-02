#!/usr/bin/env python3
"""Generate event-level evaluation logs from hospital episode specs.

The default mode is a dry run: it converts YAML scenarios into ground-truth
CSV/JSONL files and writes placeholder prediction rows. Replace
`simulate_prediction` with live perception output when the simulator bridge is
ready.
"""

import argparse
import csv
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(PROJECT_ROOT))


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


def write_ground_truth(episodes: List[Dict[str, Any]], path: Path) -> None:
    fields = [
        "episode_id",
        "scene_family",
        "scenario",
        "duration_s",
        "hazard_present",
        "hazard_id",
        "hazard_type",
        "behavior",
        "start_time_s",
        "end_time_s",
        "danger_zone_expected",
        "lighting",
        "occlusion",
        "clutter",
        "corruption",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for episode in episodes:
            hazards = episode.get("hazards") or []
            difficulty = episode.get("difficulty") or {}
            if not hazards:
                writer.writerow(
                    {
                        "episode_id": episode["episode_id"],
                        "scene_family": episode.get("scene_family", ""),
                        "scenario": episode.get("scenario", ""),
                        "duration_s": episode.get("duration_s", ""),
                        "hazard_present": "false",
                        "hazard_id": "",
                        "hazard_type": "none",
                        "behavior": "",
                        "start_time_s": "",
                        "end_time_s": "",
                        "danger_zone_expected": "false",
                        "lighting": difficulty.get("lighting", ""),
                        "occlusion": difficulty.get("occlusion", ""),
                        "clutter": difficulty.get("clutter", ""),
                        "corruption": difficulty.get("corruption", ""),
                    }
                )
                continue

            for hazard in hazards:
                writer.writerow(
                    {
                        "episode_id": episode["episode_id"],
                        "scene_family": episode.get("scene_family", ""),
                        "scenario": episode.get("scenario", ""),
                        "duration_s": episode.get("duration_s", ""),
                        "hazard_present": "true",
                        "hazard_id": hazard.get("object_id", ""),
                        "hazard_type": hazard.get("type", ""),
                        "behavior": hazard.get("behavior", ""),
                        "start_time_s": hazard.get("start_time_s", ""),
                        "end_time_s": hazard.get("end_time_s", ""),
                        "danger_zone_expected": str(
                            bool(hazard.get("danger_zone_expected", False))
                        ).lower(),
                        "lighting": difficulty.get("lighting", ""),
                        "occlusion": difficulty.get("occlusion", ""),
                        "clutter": difficulty.get("clutter", ""),
                        "corruption": difficulty.get("corruption", ""),
                    }
                )


def simulate_prediction(episode: Mapping[str, Any], model: str, sensor_config: str) -> Dict[str, Any]:
    """Deterministic placeholder prediction for plumbing the metric pipeline.

    This is deliberately conservative: it predicts no hazards. When connected to
    live perception, emit one JSON object per detected hazard event with the same
    keys used here.
    """
    return {
        "episode_id": episode["episode_id"],
        "time_s": 0.0,
        "scene_family": episode.get("scene_family", ""),
        "scenario": episode.get("scenario", ""),
        "sensor_config": sensor_config,
        "model": model,
        "pred_hazard_present": False,
        "pred_hazard_type": "none",
        "pred_confidence": 0.0,
        "latency_ms": 0.0,
        "source": "stub_no_detection",
    }


def write_prediction_stub(
    episodes: List[Dict[str, Any]],
    path: Path,
    model: str,
    sensor_config: str,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for episode in episodes:
            f.write(json.dumps(simulate_prediction(episode, model, sensor_config)) + "\n")


def write_episode_manifest(episodes: List[Dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for episode in episodes:
            record = {
                "episode_id": episode["episode_id"],
                "duration_s": episode.get("duration_s"),
                "sample_period_s": episode.get("sample_period_s"),
                "robot_start": episode.get("robot_start"),
                "robot_goal": episode.get("robot_goal"),
                "hazards": episode.get("hazards") or [],
                "difficulty": episode.get("difficulty") or {},
            }
            f.write(json.dumps(record) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Create event-level GT/prediction logs from hospital eval episodes."
    )
    parser.add_argument("--episodes", default="configs/eval_episodes.yaml")
    parser.add_argument("--out-dir", default="logs/eval")
    parser.add_argument("--model", default="stub-vlm")
    parser.add_argument("--sensor-config", default="rgbd_front_imu")
    args = parser.parse_args()

    config = load_yaml(PROJECT_ROOT / args.episodes)
    episodes = list(iter_episodes(config))
    if not episodes:
        raise ValueError(f"No episodes found in {args.episodes}")

    out_dir = PROJECT_ROOT / args.out_dir
    write_ground_truth(episodes, out_dir / "eval_ground_truth.csv")
    write_prediction_stub(
        episodes,
        out_dir / "eval_predictions.jsonl",
        model=args.model,
        sensor_config=args.sensor_config,
    )
    write_episode_manifest(episodes, out_dir / "eval_episode_manifest.jsonl")

    print(f"Wrote {len(episodes)} episodes to {out_dir}")
    print(f"- ground truth: {out_dir / 'eval_ground_truth.csv'}")
    print(f"- predictions:  {out_dir / 'eval_predictions.jsonl'}")
    print(f"- manifest:     {out_dir / 'eval_episode_manifest.jsonl'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
