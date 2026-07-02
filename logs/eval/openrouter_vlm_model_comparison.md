# OpenRouter VLM Comparison Report

This report combines:

- 3-frame-per-episode benchmark for `qwen/qwen3-vl-8b-instruct` and `qwen/qwen3-vl-32b-instruct`
- 1-frame-per-episode fallback benchmark for `openai/gpt-4o-mini` because the 3-frame run hit API quota

Important: the 3-frame and 1-frame runs are not directly apples-to-apples. They are kept in separate sections below.

## 3-frame benchmark

Source:

- `logs/eval/openrouter_vlm_leaderboard_3f_explicit.csv`

| model | episodes | hazard_total | hazard_tp | hazard_fn | prediction_fp | episode_tn | prediction_positive_total | precision | hazard_recall | missed_hazard_rate | false_alarm_per_episode | ttd_all_mean_s | ttd_all_p95_s | latency_mean_ms | latency_p99_ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| qwen/qwen3-vl-8b-instruct | 30 | 26 | 7 | 19 | 40 | 1 | 47 | 0.1489 | 0.2692 | 0.7308 | 1.3333 | 0.1429 | 1.0000 | 1978.16 | 3251.55 |
| qwen/qwen3-vl-32b-instruct | 30 | 26 | 3 | 23 | 36 | 1 | 39 | 0.0769 | 0.1154 | 0.8846 | 1.2000 | 0.0000 | 0.0000 | 1189.51 | 1263.26 |

Notes:

- `hazard_total` is fixed by ground truth: both models are evaluated on the same 26 hazard instances.
- `prediction_fp` and `prediction_positive_total` differ by model because each model emits a different number of positive detections.
- `ttd_all_mean_s` and `ttd_all_p95_s` are time-to-detect over all matched hazards, including hazards that start at `t=0`.

## 1-frame fallback benchmark

Source:

- `logs/eval/openrouter_vlm_leaderboard.csv`

| model | episodes | event_count | tp | fp | fn | tn | precision | hazard_recall | missed_hazard_rate | false_alarm_per_episode | ttd_mean_s | ttd_p95_s | latency_mean_ms | latency_p99_ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| qwen/qwen3-vl-32b-instruct | 30 | 19 | 3 | 16 | 23 | 2 | 0.1579 | 0.1154 | 0.8846 | 0.5333 | 0.0000 | 0.0000 | 1048.37 | 1081.11 |
| openai/gpt-4o-mini | 30 | 18 | 2 | 16 | 24 | 1 | 0.1111 | 0.0769 | 0.9231 | 0.5333 | 0.0000 | 0.0000 | 2995.64 | 3074.88 |

## Quick read

- Best recall on the 3-frame run: `qwen/qwen3-vl-8b-instruct`
- Best latency on the 3-frame run: `qwen/qwen3-vl-32b-instruct`
- GPT-4o mini is only shown here as a 1-frame fallback baseline, so do not compare its numbers directly against the 3-frame rows.

## Files used

- `logs/eval/openrouter_bench_predictions_3f/qwen3_8b.jsonl`
- `logs/eval/openrouter_bench_predictions_3f/qwen3_32b.jsonl`
- `logs/eval/openrouter_bench_predictions/qwen3.jsonl`
- `logs/eval/openrouter_bench_predictions/gpt4omini.jsonl`
