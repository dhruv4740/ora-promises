"""Closing recall by closure type and by where the closing message is, from committed predictions.

A closure is found when the model predicts the same message, promise and type as the label
(the rule in src/evaluate.py). End to end mode maps each predicted promise to the gold promise
it matched in extraction. "Different source" counts a WhatsApp group to WhatsApp one to one
move; "different app" treats both WhatsApp sources as one app. For moved closures found, the
new deadline is also checked. No model calls. Writes results/closing_breakdown.md.

Usage: python scripts/closing_breakdown.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import run_eval as R  # noqa: E402
from src.evaluate import dues_match, match_promises  # noqa: E402
from src.schema import Closure, Promise  # noqa: E402

BACKENDS = ["ollama", "ollama_fewshot", "gemini", "gemini_noredact"]
APP = {"whatsapp_group": "whatsapp", "whatsapp_dm": "whatsapp", "email": "email", "call": "call"}


def found_closures(pred: list[Closure], gold: list[Closure], pid_map: dict[str, str] | None) -> dict:
    """Return {gold key: predicted closure} for every gold closure the model found."""
    gold_keys = {(c.msg_id, c.pid, c.type) for c in gold}
    found: dict[tuple[str, str, str], Closure] = {}
    for c in pred:
        pid = c.pid if pid_map is None else pid_map.get(c.pid)
        key = (c.msg_id, pid, c.type)
        if pid and key in gold_keys and key not in found:
            found[key] = c
    return found


def main() -> None:
    msgs = R.load_messages(R.DATA_DIR / "messages.jsonl")
    source = {m.id: m.source for m in msgs}
    gold_p, gold_c = R.load_labels(R.DATA_DIR / "labels.json")
    promise_msg = {p.pid: p.msg_id for p in gold_p}

    def where(c: Closure) -> tuple[str, str]:
        a, b = source[c.msg_id], source[promise_msg[c.pid]]
        return a, b

    groups = {
        "kept": [c for c in gold_c if c.type == "kept"],
        "cancelled": [c for c in gold_c if c.type == "cancelled"],
        "moved": [c for c in gold_c if c.type == "moved"],
        "same source": [c for c in gold_c if where(c)[0] == where(c)[1]],
        "different source": [c for c in gold_c if where(c)[0] != where(c)[1]],
        "different app": [c for c in gold_c if APP[where(c)[0]] != APP[where(c)[1]]],
    }
    rows = []
    for b in BACKENDS:
        path = R.RESULTS_DIR / f"predictions_{b}.json"
        if not path.exists():
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        pred_p = [Promise.from_dict(p) for p in data["promises"]]
        matched, _, _ = match_promises(pred_p, gold_p)
        pid_map = {pred.pid: gold.pid for pred, gold, _ in matched}
        for mode, key, mapping in (("oracle", "closures_oracle", None), ("end to end", "closures_e2e", pid_map)):
            pred_c = [Closure.from_dict(c) for c in data[key]]
            found = found_closures(pred_c, gold_c, mapping)
            cells = []
            for members in groups.values():
                hit = sum(1 for c in members if (c.msg_id, c.pid, c.type) in found)
                cells.append(f"{hit} / {len(members)}")
            moved = [(found[(c.msg_id, c.pid, c.type)], c) for c in groups["moved"] if (c.msg_id, c.pid, c.type) in found]
            right = sum(1 for p, g in moved if dues_match(p.new_due, g.new_due))
            cells.append(f"{right} / {len(moved)}")
            rows.append(f"| {b} | {mode} | " + " | ".join(cells) + " |")

    lines = [
        "# Closing recall by type and by source",
        "",
        "Each cell is gold closures found / gold closures in the group. Different source includes",
        "WhatsApp group to WhatsApp one to one; different app counts WhatsApp, email and call as three apps.",
        "",
        "| Backend | Mode | " + " | ".join(groups) + " | moved: new due right |",
        "| --- | --- | " + " | ".join("---" for _ in groups) + " | --- |",
        *rows,
        "",
    ]
    text = "\n".join(lines)
    (R.RESULTS_DIR / "closing_breakdown.md").write_text(text, encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
