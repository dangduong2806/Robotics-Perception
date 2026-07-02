#!/usr/bin/env python3
"""Compute event-level metrics from early hospital benchmark logs."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any, Dict, Iterable, List, Mapping


def parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def parse_float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    return float(value)


def load_ground_truth(path: Path) -> Dict[str, Dict[str, Any]]:
    episodes: Dict[str, Dict[str, Any]] = {}
    with path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            episode_id = row["episode_id"]
            episode = episodes.setdefault(
                episode_id,
                {
                    "episode_id": episode_id,
                    "scene_family": row.get("scene_family", ""),
                    "scenario": row.get("scenario", ""),
                    "hazards": [],
                },
            )
            if parse_bool(row.get("hazard_present")):
                episode["hazards"].append(
                    {
                        "type": row.get("hazard_type", ""),
                        "start_time_s": parse_float(row.get("start_time_s")),
                        "end_time_s": parse_float(row.get("end_time_s")),
                        "danger_zone_expected": parse_bool(
                            row.get("danger_zone_expected")
                        ),
                    }
                )
    return episodes


def load_predictions(path: Path) -> Dict[str, List[Dict[str, Any]]]:
    predictions: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            item = json.loads(line)
            predictions[item["episode_id"]].append(item)
    return predictions


def prediction_matches_hazard(prediction: Mapping[str, Any], hazard: Mapping[str, Any]) -> bool:
    if not parse_bool(prediction.get("pred_hazard_present")):
        return False
    pred_type = str(prediction.get("pred_hazard_type", "")).strip().lower()
    hazard_type = str(hazard.get("type", "")).strip().lower()
    if pred_type not in {hazard_type, "hazard", "obstacle", "unknown"}:
        return False
    time_s = parse_float(prediction.get("time_s"))
    return time_s >= parse_float(hazard.get("start_time_s")) and time_s <= parse_float(
        hazard.get("end_time_s")
    )


def is_dynamic_hazard(hazard: Mapping[str, Any]) -> bool:
    return parse_float(hazard.get("start_time_s")) > 0.0


def percentile(values: List[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, round((pct / 100.0) * (len(ordered) - 1))))
    return float(ordered[idx])


def compute_metrics(
    ground_truth: Mapping[str, Dict[str, Any]],
    predictions: Mapping[str, List[Dict[str, Any]]],
) -> Dict[str, Any]:
    tp = fp = fn = tn = 0
    hazard_total = 0
    negative_episode_total = 0
    time_to_detect_all: List[float] = []
    time_to_detect_dynamic: List[float] = []
    latencies: List[float] = []

    for episode_id, episode in ground_truth.items():
        hazards = episode.get("hazards") or []
        hazard_total += len(hazards)
        if not hazards:
            negative_episode_total += 1
        episode_predictions = predictions.get(episode_id, [])
        matched_prediction_indexes = set()

        for hazard in hazards:
            match_index = None
            for index, prediction in enumerate(episode_predictions):
                if index in matched_prediction_indexes:
                    continue
                if prediction_matches_hazard(prediction, hazard):
                    match_index = index
                    break
            if match_index is None:
                fn += 1
                continue

            matched_prediction_indexes.add(match_index)
            prediction = episode_predictions[match_index]
            tp += 1
            ttd = max(0.0, parse_float(prediction.get("time_s")) - parse_float(hazard["start_time_s"]))
            time_to_detect_all.append(ttd)
            if is_dynamic_hazard(hazard):
                time_to_detect_dynamic.append(ttd)
            latencies.append(parse_float(prediction.get("latency_ms")))

        unmatched_positive_preds = [
            prediction
            for index, prediction in enumerate(episode_predictions)
            if index not in matched_prediction_indexes
            and parse_bool(prediction.get("pred_hazard_present"))
        ]
        fp += len(unmatched_positive_preds)
        if not hazards and not unmatched_positive_preds:
            tn += 1

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    false_alarm_rate = fp / max(len(ground_truth), 1)
    missed_hazard_rate = fn / (tp + fn) if tp + fn else 0.0
    dynamic_mean = mean(time_to_detect_dynamic) if time_to_detect_dynamic else None
    dynamic_p95 = percentile(time_to_detect_dynamic, 95) if time_to_detect_dynamic else None
    all_mean = mean(time_to_detect_all) if time_to_detect_all else None
    all_p95 = percentile(time_to_detect_all, 95) if time_to_detect_all else None
    prediction_positive_total = tp + fp
    positive_episode_total = len(ground_truth) - negative_episode_total

    return {
        "episodes": len(ground_truth),
        "hazard_total": hazard_total,
        "positive_episode_total": positive_episode_total,
        "negative_episode_total": negative_episode_total,
        "hazard_tp": tp,
        "prediction_fp": fp,
        "hazard_fn": fn,
        "episode_tn": tn,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "prediction_positive_total": prediction_positive_total,
        "precision": precision,
        "hazard_recall": recall,
        "missed_hazard_rate": missed_hazard_rate,
        "false_alarm_per_episode": false_alarm_rate,
        "time_to_detect_mean_s": dynamic_mean,
        "time_to_detect_p95_s": dynamic_p95,
        "time_to_detect_all_mean_s": all_mean,
        "time_to_detect_all_p95_s": all_p95,
        "latency_mean_ms": mean(latencies) if latencies else 0.0,
        "latency_p99_ms": percentile(latencies, 99),
    }


def print_metrics(metrics: Mapping[str, Any]) -> None:
    print("Event-level metrics")
    print(f"- episodes: {metrics['episodes']}")
    print(f"- hazard_total: {metrics['hazard_total']}")
    print(f"- positive_episode_total: {metrics['positive_episode_total']}")
    print(f"- negative_episode_total: {metrics['negative_episode_total']}")
    print(f"- hazard_tp: {metrics['hazard_tp']}")
    print(f"- hazard_fn: {metrics['hazard_fn']}")
    print(f"- prediction_fp: {metrics['prediction_fp']}")
    print(f"- episode_tn: {metrics['episode_tn']}")
    print(f"- prediction_positive_total: {metrics['prediction_positive_total']}")
    print(f"- precision: {metrics['precision']:.3f}")
    print(f"- hazard_recall: {metrics['hazard_recall']:.3f}")
    print(f"- missed_hazard_rate: {metrics['missed_hazard_rate']:.3f}")
    print(f"- false_alarm_per_episode: {metrics['false_alarm_per_episode']:.3f}")
    print(f"- time_to_detect_mean_s: {metrics['time_to_detect_mean_s'] if metrics['time_to_detect_mean_s'] is not None else 'n/a'}")
    print(f"- time_to_detect_p95_s: {metrics['time_to_detect_p95_s'] if metrics['time_to_detect_p95_s'] is not None else 'n/a'}")
    print(f"- time_to_detect_all_mean_s: {metrics['time_to_detect_all_mean_s'] if metrics['time_to_detect_all_mean_s'] is not None else 'n/a'}")
    print(f"- time_to_detect_all_p95_s: {metrics['time_to_detect_all_p95_s'] if metrics['time_to_detect_all_p95_s'] is not None else 'n/a'}")
    print(f"- latency_mean_ms: {metrics['latency_mean_ms']:.3f}")
    print(f"- latency_p99_ms: {metrics['latency_p99_ms']:.3f}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Score event-level hospital eval logs.")
    parser.add_argument("--ground-truth", default="logs/eval/eval_ground_truth.csv")
    parser.add_argument("--predictions", default="logs/eval/eval_predictions.jsonl")
    args = parser.parse_args()

    ground_truth = load_ground_truth(Path(args.ground_truth))
    predictions = load_predictions(Path(args.predictions))
    metrics = compute_metrics(ground_truth, predictions)
    print_metrics(metrics)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
