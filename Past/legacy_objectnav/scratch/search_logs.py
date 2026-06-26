import json

log_path = ".ai-log/archive/2026-06-18.jsonl"
runs = []
with open(log_path, "r", encoding="utf-8") as f:
    for line in f:
        try:
            data = json.loads(line)
            prompt = data.get("prompt", "")
            if "python main.py" in prompt or "Cup" in prompt or "Apple" in prompt or "refrigerator" in prompt:
                runs.append(prompt)
        except Exception:
            pass

print(f"Found {len(runs)} prompts:")
for r in runs[:20]:
    print("-", r[:150])
