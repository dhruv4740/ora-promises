"""Check data/labels.json against data/messages.jsonl and print dataset counts.

Run: python scripts/validate_data.py
"""

import collections
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from src.dates import resolve_due  # noqa: E402

root = pathlib.Path(__file__).resolve().parents[1]
msgs = [json.loads(line) for line in (root / "data/messages.jsonl").open(encoding="utf-8") if line.strip()]
by_id = {m["id"]: m for m in msgs}
labels = json.loads((root / "data/labels.json").read_text(encoding="utf-8"))
promises = {p["pid"]: p for p in labels["promises"]}
problems = []

if len(by_id) != len(msgs):
    problems.append("duplicate message ids")

for p in labels["promises"]:
    m = by_id.get(p["msg_id"])
    if m is None:
        problems.append(f"{p['pid']}: unknown msg_id {p['msg_id']}")
        continue
    if p["source_span"] not in m["text"]:
        problems.append(f"{p['pid']}: span not in text")
    # The code's date resolver should agree with the hand label (within 1 hour).
    if p.get("due_text"):
        got = resolve_due(p["due_text"], m["ts"])
        if (got is None) != (p["due"] is None) or (got and p["due"] and got[:13] != p["due"][:13]):
            problems.append(f"{p['pid']}: due '{p['due_text']}' labelled {p['due']} but resolver gives {got}")
    elif p.get("due"):
        problems.append(f"{p['pid']}: due set but no due_text")

for c in labels["closures"]:
    m, p = by_id.get(c["msg_id"]), promises.get(c["pid"])
    if m is None or p is None:
        problems.append(f"closure {c}: unknown message or pid")
        continue
    if m["ts"] <= by_id[p["msg_id"]]["ts"]:
        problems.append(f"closure {c['msg_id']} -> {c['pid']}: closes before the promise was made")

for n in labels["not_promises"]:
    if n["msg_id"] not in by_id:
        problems.append(f"not_promise {n['msg_id']}: unknown msg_id")

cross = sum(1 for c in labels["closures"] if c["pid"] in promises and by_id[c["msg_id"]]["source"] != by_id[promises[c["pid"]]["msg_id"]]["source"])
call = sorted(m["ts"] for m in msgs if m["source"] == "call")
print("messages", len(msgs), dict(collections.Counter(m["source"] for m in msgs)))
print("call span", call[0][11:19], "to", call[-1][11:19])
print("promises", len(promises), dict(collections.Counter(p["kind"] for p in promises.values())))
print("closures", len(labels["closures"]), dict(collections.Counter(c["type"] for c in labels["closures"])), "cross source", cross)
print("not_promises", len(labels["not_promises"]))
print("messages with no label", sum(1 for m in msgs if m["id"] not in {p["msg_id"] for p in promises.values()} | {c["msg_id"] for c in labels["closures"]} | {n["msg_id"] for n in labels["not_promises"]}))
print("problems", len(problems))
for line in problems:
    print("  ", line)
sys.exit(1 if problems else 0)
