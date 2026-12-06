"""How often a wrong early closure removed a promise before its real closing message (oracle run).

The closer walks messages sorted by (ts, id); only "kept" and "cancelled" closures remove a
promise from the open list ("moved" does not). No model calls. Writes results/early_closures.md.

Usage: python scripts/early_closures.py [BACKEND ...]
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import run_eval as R  # noqa: E402

REMOVING = {"kept", "cancelled"}


def main() -> None:
    backends = sys.argv[1:] or ["ollama", "ollama_fewshot", "gemini"]
    msgs = R.load_messages(R.DATA_DIR / "messages.jsonl")
    order = {m.id: i for i, m in enumerate(sorted(msgs, key=lambda m: (m.ts, m.id)))}
    text = {m.id: m.text for m in msgs}
    _, gold = R.load_labels(R.DATA_DIR / "labels.json")
    gold_keys = {(c.msg_id, c.pid, c.type) for c in gold}

    rows = [
        "| Backend | Oracle closer calls | Predicted closures | Matching gold | Removed early |",
        "|---|---|---|---|---|",
    ]
    examples: list[str] = []
    for b in backends:
        pred_path = R.RESULTS_DIR / f"predictions_{b}.json"
        cache_path = R.RESULTS_DIR / f"cache_{b}.json"
        if not pred_path.exists():
            print(f"[SKIP] {b}: {pred_path.name} missing")
            continue
        pred = json.loads(pred_path.read_text(encoding="utf-8"))["closures_oracle"]
        calls = 0
        if cache_path.exists():
            calls = len(json.loads(cache_path.read_text(encoding="utf-8")).get("close_oracle", {}))
        matching = sum(1 for c in pred if (c["msg_id"], c["pid"], c["type"]) in gold_keys)
        early = 0
        for g in gold:
            hits = [
                c for c in pred
                if c["pid"] == g.pid and c["type"] in REMOVING and order[c["msg_id"]] < order[g.msg_id]
            ]
            if hits:
                early += 1
                if len([e for e in examples if e.startswith(f"- {b}:")]) < 3:
                    h = min(hits, key=lambda c: order[c["msg_id"]])
                    examples.append(
                        f"- {b}: gold {g.pid}, early {h['msg_id']} ({h['type']}) "
                        f"\"{text[h['msg_id']][:80]}\", real closing {g.msg_id}"
                    )
        rows.append(f"| {b} | {calls} | {len(pred)} | {matching} | {early} / {len(gold)} |")

    out = (
        "# Early closures (oracle closing run)\n\n"
        "A gold closure is removed early when a predicted kept or cancelled closure for the same "
        "promise came at a strictly earlier message than the real closing message.\n\n"
        + "\n".join(rows)
        + "\n\n## Examples\n\n"
        + ("\n".join(examples) if examples else "None.")
        + "\n"
    )
    (R.RESULTS_DIR / "early_closures.md").write_text(out, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(out)


if __name__ == "__main__":
    main()
