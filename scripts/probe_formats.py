"""Compare Ollama output constraints on the same prompts. Usage: python probe_formats.py <repo> [model]"""
import json
import sys
from pathlib import Path

import requests

repo = Path(sys.argv[1])
model = sys.argv[2] if len(sys.argv) > 2 else "qwen2.5:3b"
sys.path.insert(0, str(repo))
from run_eval import load_labels, load_messages  # noqa: E402
from src.backends import OllamaBackend  # noqa: E402
from src.extractors.llm import EXTRACTION_SCHEMA, LLMExtractor, _parse_json_list  # noqa: E402

messages = sorted(load_messages(repo / "data" / "messages.jsonl"), key=lambda m: (m.ts, m.id))
labels = json.loads((repo / "data" / "labels.json").read_text(encoding="utf-8"))
gold = {}
for p in labels["promises"]:
    gold.setdefault(p["msg_id"], []).append(p["source_span"])
targets = ["wa_g_010", "wa_g_017", "wa_g_018", "wa_g_019", "wa_dm_020", "em_010"]
targets += [n["msg_id"] for n in labels["not_promises"]][:3]
ext = LLMExtractor(OllamaBackend(model=model), cache={})
hist, prompts = {}, {}
for m in messages:
    h = hist.setdefault(m.thread, [])
    if m.id in targets:
        prompts[m.id] = ext._build_prompt(m, h)[0]
    h.append(m)

for label, fmt in (("none", None), ("json", "json"), ("schema", EXTRACTION_SCHEMA)):
    hits = 0
    for mid, prompt in prompts.items():
        payload = {"model": model, "messages": [{"role": "user", "content": prompt}], "stream": False, "options": {"temperature": 0}}
        if fmt is not None:
            payload["format"] = fmt
        out = requests.post("http://localhost:11434/api/chat", json=payload, timeout=180).json()["message"]["content"]
        items = _parse_json_list(out)
        ok = bool(items) == bool(gold.get(mid))
        hits += ok
        print(f"[{label}] {mid} gold={len(gold.get(mid, []))} pred={len(items)} {'OK' if ok else 'XX'} | {out[:90]!r}")
    print(f"== {label}: {hits}/{len(prompts)} correct presence")
