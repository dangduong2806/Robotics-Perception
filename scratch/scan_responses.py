import json

log_path = ".ai-log/archive/2026-06-18.jsonl"
with open(log_path, "r", encoding="utf-8") as f:
    for i, line in enumerate(f):
        try:
            data = json.loads(line)
            # Check if there is output in any of the response fields
            resp = data.get("response_summary", "")
            if resp:
                print(f"[{i}] Response Summary:")
                print(resp[:300])
                print("-" * 50)
        except Exception:
            pass
