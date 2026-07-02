#!/usr/bin/env python3
"""Benchmark multiple VLM models on saved episode frames and write a leaderboard."""

import argparse
import csv
import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from scripts.eval_event_metrics import compute_metrics, load_ground_truth, load_predictions
from scripts.eval_predictions_from_frames import (
    load_episode_sample_periods,
    load_ground_truth as load_gt_episode_map,
    make_detector,
    run_detector_on_frames,
)
from src.utils.hf_client import load_env


def parse_model_specs(items: List[str]) -> List[Dict[str, str]]:
    specs: List[Dict[str, str]] = []
    for item in items:
        if "=" not in item:
            raise ValueError(
                f"Invalid model spec '{item}'. Use label=model_id, for example "
                "gpt41=openai/gpt-4.1"
            )
        label, model_id = item.split("=", 1)
        label = label.strip()
        model_id = model_id.strip()
        if not label or not model_id:
            raise ValueError(f"Invalid model spec '{item}'")
        specs.append({"label": label, "model_id": model_id})
    return specs


def run_single_model(args: argparse.Namespace, label: str, model_id: str) -> Dict[str, Any]:
    gt_episode_map = load_gt_episode_map(Path(args.ground_truth))
    sample_periods = load_episode_sample_periods(Path(args.episodes))
    output_path = Path(args.output_dir) / f"{label}.jsonl"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    args.model_name = model_id
    detector = make_detector(args)

    count = 0
    with output_path.open("w", encoding="utf-8") as f:
        for event in run_detector_on_frames(detector, gt_episode_map, sample_periods, args):
            f.write(json.dumps(event) + "\n")
            count += 1

    ground_truth = load_ground_truth(Path(args.ground_truth))
    predictions = load_predictions(output_path)
    metrics = compute_metrics(ground_truth, predictions)
    metrics.update(
        {
            "label": label,
            "model": model_id,
            "predictions_path": str(output_path),
            "event_count": count,
        }
    )
    return metrics


def write_leaderboard(records: List[Dict[str, Any]], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "label",
        "model",
        "episodes",
        "hazard_total",
        "positive_episode_total",
        "negative_episode_total",
        "event_count",
        "hazard_tp",
        "hazard_fn",
        "prediction_fp",
        "episode_tn",
        "tp",
        "fp",
        "fn",
        "tn",
        "prediction_positive_total",
        "precision",
        "hazard_recall",
        "missed_hazard_rate",
        "false_alarm_per_episode",
        "time_to_detect_mean_s",
        "time_to_detect_p95_s",
        "time_to_detect_all_mean_s",
        "time_to_detect_all_p95_s",
        "latency_mean_ms",
        "latency_p99_ms",
        "predictions_path",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            writer.writerow({key: record.get(key, "") for key in fieldnames})


def main() -> int:
    load_env()

    parser = argparse.ArgumentParser(description="Benchmark multiple VLMs on saved eval frames.")
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--detector", choices=["vlm"], default="vlm")
    parser.add_argument("--episodes", default="configs/eval_episodes.yaml")
    parser.add_argument("--ground-truth", default="logs/eval/eval_ground_truth.csv")
    parser.add_argument("--frames-root", default="data/eval_frames")
    parser.add_argument("--output-dir", default="logs/eval/bench_predictions")
    parser.add_argument("--leaderboard", default="logs/eval/vlm_leaderboard.csv")
    parser.add_argument("--yolo-config", default="configs/yolo_config.yaml")
    parser.add_argument("--vlm-config", default="configs/vlm_config.yaml")
    parser.add_argument("--sensor-config", default="rgbd_front_imu")
    parser.add_argument("--confidence-threshold", type=float, default=0.25)
    parser.add_argument("--sample-period-s", type=float, default=0.5)
    parser.add_argument("--event-cooldown-s", type=float, default=1.0)
    parser.add_argument("--negative-classes", default="person,cart,chair,bed,obstacle")
    parser.add_argument("--strict-frames", action="store_true")
    args = parser.parse_args()

    specs = parse_model_specs(args.models)
    records: List[Dict[str, Any]] = []

    for spec in specs:
        print(f"=== Benchmarking {spec['label']} ({spec['model_id']}) ===", flush=True)
        record = run_single_model(args, spec["label"], spec["model_id"])
        records.append(record)
        print(json.dumps(record, indent=2), flush=True)

    records.sort(
        key=lambda item: (
            item.get("hazard_recall", 0.0),
            -item.get("missed_hazard_rate", 1.0),
            -item.get("false_alarm_per_episode", 1e9),
        ),
        reverse=True,
    )
    write_leaderboard(records, Path(args.leaderboard))
    print(f"Wrote leaderboard to {args.leaderboard}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
