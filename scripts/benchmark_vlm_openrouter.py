#!/usr/bin/env python3
"""Benchmark OpenRouter vision models on saved frames using only the Python stdlib."""

import argparse
import base64
import csv
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple


def load_env(env_path: str = ".env") -> None:
    path = Path(env_path)
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip("'").strip('"'))


def parse_model_specs(items: List[str]) -> List[Dict[str, str]]:
    specs: List[Dict[str, str]] = []
    for item in items:
        if "=" not in item:
            raise ValueError(f"Invalid model spec '{item}'. Expected label=model_id.")
        label, model_id = item.split("=", 1)
        specs.append({"label": label.strip(), "model_id": model_id.strip()})
    return specs


def parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def parse_float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    return float(value)


def load_ground_truth_csv(path: Path) -> Dict[str, Dict[str, Any]]:
    episodes: Dict[str, Dict[str, Any]] = {}
    with path.open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            episode = episodes.setdefault(
                row["episode_id"],
                {
                    "episode_id": row["episode_id"],
                    "scene_family": row.get("scene_family", ""),
                    "scenario": row.get("scenario", ""),
                    "hazards": [],
                    "hazard_types": set(),
                },
            )
            if parse_bool(row.get("hazard_present")):
                hazard_type = row.get("hazard_type", "").strip()
                episode["hazard_types"].add(hazard_type)
                episode["hazards"].append(
                    {
                        "type": hazard_type,
                        "start_time_s": parse_float(row.get("start_time_s")),
                        "end_time_s": parse_float(row.get("end_time_s")),
                        "danger_zone_expected": parse_bool(row.get("danger_zone_expected")),
                    }
                )
    return episodes


def frame_paths(episode_dir: Path) -> List[Path]:
    suffixes = {".png", ".jpg", ".jpeg", ".bmp"}
    return sorted(p for p in episode_dir.iterdir() if p.suffix.lower() in suffixes)


def image_dimensions_png(path: Path) -> Tuple[int, int]:
    with path.open("rb") as f:
        header = f.read(24)
    if header[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Unsupported image format for {path}")
    width = int.from_bytes(header[16:20], "big")
    height = int.from_bytes(header[20:24], "big")
    return width, height


def query_classes_for_episode(episode: Mapping[str, Any], negative_classes: Sequence[str]) -> List[str]:
    hazard_types = sorted(episode.get("hazard_types") or [])
    return hazard_types if hazard_types else list(negative_classes)


def build_prompt(target_name: str, width: int, height: int) -> str:
    return (
        f"Identify the object: '{target_name}' in the image.\n"
        f"The image dimensions are: width={width}, height={height}.\n\n"
        "You must respond in this JSON format:\n"
        f'{{"box": [x_min, y_min, x_max, y_max]}} where coordinates are in pixels '
        f"(0 to {width} for x, 0 to {height} for y).\n"
        'If the object is not detected or not present, return: {"box": null}\n\n'
        "Do not write any explanation, markdown, or text other than the raw JSON."
    )


def call_openrouter(
    model_id: str,
    image_path: Path,
    target_name: str,
    timeout_s: int,
    retries: int,
) -> Tuple[Optional[List[float]], float, str]:
    api_key = os.environ.get("OPENROUTER_API_KEY", "")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY is missing")

    width, height = image_dimensions_png(image_path)
    image_b64 = base64.b64encode(image_path.read_bytes()).decode("utf-8")
    prompt = build_prompt(target_name, width, height)
    payload = {
        "model": model_id,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:image/png;base64,{image_b64}"},
                    },
                ],
            }
        ],
        "max_tokens": 150,
        "response_format": {"type": "json_object"},
    }
    data = json.dumps(payload).encode("utf-8")
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }

    request = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=data,
        headers=headers,
        method="POST",
    )

    last_error: Optional[Exception] = None
    for attempt in range(retries + 1):
        try:
            started = time.perf_counter()
            with urllib.request.urlopen(
                request, timeout=timeout_s, context=ssl.create_default_context()
            ) as response:
                latency_ms = (time.perf_counter() - started) * 1000.0
                body = json.loads(response.read().decode("utf-8"))
            content = body["choices"][0]["message"]["content"]
            box = parse_box_response(content, width, height)
            return box, latency_ms, content
        except Exception as exc:
            last_error = exc
            if attempt >= retries:
                break
            time.sleep(min(8.0, 1.5 * (attempt + 1)))

    assert last_error is not None
    raise last_error


def parse_box_response(text: str, width: int, height: int) -> Optional[List[float]]:
    clean_text = text.strip()

    if "```" in clean_text:
        blocks = re.findall(r"```(?:json)?\s*([\s\S]*?)\s*```", clean_text)
        if blocks:
            clean_text = blocks[0].strip()

    if not clean_text.startswith("{") and "{" in clean_text:
        start_idx = clean_text.find("{")
        end_idx = clean_text.rfind("}")
        if start_idx != -1 and end_idx > start_idx:
            clean_text = clean_text[start_idx : end_idx + 1]

    try:
        data = json.loads(clean_text)
        box = data.get("box")
        if box is None:
            return None
        coords = [float(v) for v in box]
    except Exception:
        match = re.search(
            r"\[\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*,\s*(\d+(?:\.\d+)?)\s*\]",
            clean_text,
        )
        if not match:
            return None
        coords = [float(v) for v in match.groups()]

    if all(0.0 <= c <= 1.0 for c in coords):
        coords = [coords[0] * width, coords[1] * height, coords[2] * width, coords[3] * height]

    coords[0] = max(0.0, min(coords[0], float(width)))
    coords[1] = max(0.0, min(coords[1], float(height)))
    coords[2] = max(coords[0], min(coords[2], float(width)))
    coords[3] = max(coords[1], min(coords[3], float(height)))
    return coords


def prediction_matches_hazard(prediction: Mapping[str, Any], hazard: Mapping[str, Any]) -> bool:
    if not parse_bool(prediction.get("pred_hazard_present")):
        return False
    pred_type = str(prediction.get("pred_hazard_type", "")).strip().lower()
    hazard_type = str(hazard.get("type", "")).strip().lower()
    if pred_type not in {hazard_type, "hazard", "obstacle", "unknown"}:
        return False
    time_s = parse_float(prediction.get("time_s"))
    return parse_float(hazard.get("start_time_s")) <= time_s <= parse_float(hazard.get("end_time_s"))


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


def run_model(
    episodes: Mapping[str, Dict[str, Any]],
    frames_root: Path,
    model_label: str,
    model_id: str,
    sample_period_s: float,
    max_frames_per_episode: int,
    confidence_threshold: float,
    event_cooldown_s: float,
    negative_classes: Sequence[str],
    timeout_s: int,
    retries: int,
    output_path: Path,
) -> Dict[str, Any]:
    predictions_by_episode: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    event_count = 0

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8") as f:
        for episode_id, episode in sorted(episodes.items()):
            episode_dir = frames_root / episode_id
            if not episode_dir.exists():
                continue
            targets = query_classes_for_episode(episode, negative_classes)
            last_emit_time_by_target: Dict[str, float] = defaultdict(lambda: -1e9)

            for frame_index, frame_path in enumerate(frame_paths(episode_dir)):
                if max_frames_per_episode > 0 and frame_index >= max_frames_per_episode:
                    break
                time_s = frame_index * sample_period_s
                for target in targets:
                    box, latency_ms, _content = call_openrouter(
                        model_id=model_id,
                        image_path=frame_path,
                        target_name=target,
                        timeout_s=timeout_s,
                        retries=retries,
                    )
                    if box is None or confidence_threshold > 1.0:
                        continue
                    if time_s - last_emit_time_by_target[target] < event_cooldown_s:
                        continue
                    last_emit_time_by_target[target] = time_s
                    record = {
                        "episode_id": episode_id,
                        "time_s": time_s,
                        "scene_family": episode.get("scene_family", ""),
                        "scenario": episode.get("scenario", ""),
                        "sensor_config": "rgbd_front_imu",
                        "model": model_id,
                        "pred_hazard_present": True,
                        "pred_hazard_type": target,
                        "pred_confidence": 1.0,
                        "latency_ms": latency_ms,
                        "box": box,
                        "frame_path": str(frame_path),
                        "source": f"{model_label}_openrouter",
                    }
                    predictions_by_episode[episode_id].append(record)
                    f.write(json.dumps(record) + "\n")
                    event_count += 1

    metrics = compute_metrics(episodes, predictions_by_episode)
    metrics.update(
        {
            "label": model_label,
            "model": model_id,
            "event_count": event_count,
            "predictions_path": str(output_path),
        }
    )
    return metrics


def write_leaderboard(records: List[Dict[str, Any]], output_path: Path) -> None:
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
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            writer.writerow({field: record.get(field, "") for field in fieldnames})


def main() -> int:
    load_env()

    parser = argparse.ArgumentParser(description="Benchmark OpenRouter VLMs on saved frames.")
    parser.add_argument("--models", nargs="+", required=True)
    parser.add_argument("--ground-truth", default="logs/eval/eval_ground_truth_with_frames.csv")
    parser.add_argument("--frames-root", default="data/eval_frames")
    parser.add_argument("--output-dir", default="logs/eval/bench_predictions")
    parser.add_argument("--leaderboard", default="logs/eval/vlm_leaderboard.csv")
    parser.add_argument("--sample-period-s", type=float, default=0.5)
    parser.add_argument("--max-frames-per-episode", type=int, default=1)
    parser.add_argument("--confidence-threshold", type=float, default=0.25)
    parser.add_argument("--event-cooldown-s", type=float, default=1.0)
    parser.add_argument("--negative-classes", default="person,cart,chair,bed,obstacle")
    parser.add_argument("--timeout-s", type=int, default=120)
    parser.add_argument("--retries", type=int, default=2)
    args = parser.parse_args()

    episodes = load_ground_truth_csv(Path(args.ground_truth))
    specs = parse_model_specs(args.models)
    negative_classes = [item.strip() for item in args.negative_classes.split(",") if item.strip()]
    records: List[Dict[str, Any]] = []

    for spec in specs:
        print(f"=== Benchmarking {spec['label']} ({spec['model_id']}) ===", flush=True)
        metrics = run_model(
            episodes=episodes,
            frames_root=Path(args.frames_root),
            model_label=spec["label"],
            model_id=spec["model_id"],
            sample_period_s=args.sample_period_s,
            max_frames_per_episode=args.max_frames_per_episode,
            confidence_threshold=args.confidence_threshold,
            event_cooldown_s=args.event_cooldown_s,
            negative_classes=negative_classes,
            timeout_s=args.timeout_s,
            retries=args.retries,
            output_path=Path(args.output_dir) / f"{spec['label']}.jsonl",
        )
        records.append(metrics)
        print(json.dumps(metrics, indent=2), flush=True)

    records.sort(
        key=lambda item: (
            item.get("hazard_recall", 0.0),
            -item.get("missed_hazard_rate", 1.0),
            -item.get("false_alarm_per_episode", 1e9),
        ),
        reverse=True,
    )
    write_leaderboard(records, Path(args.leaderboard))
    print(f"Wrote leaderboard to {args.leaderboard}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
