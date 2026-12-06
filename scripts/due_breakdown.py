"""Break down extraction due accuracy by relative-date phrase family from committed predictions.

Classifies each gold promise into one of nine phrase families using ordered regex rules
(first match wins, case-insensitive, NFC-normalized for Devanagari) and compares matched
predictions against gold due timestamps with src.evaluate.dues_match. No model calls.
Writes results/due_breakdown.md.

Usage: python scripts/due_breakdown.py [backend ...]
"""

import argparse
import collections
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import run_eval as R  # noqa: E402
from src.evaluate import dues_match, match_promises  # noqa: E402
from src.schema import Promise  # noqa: E402

DEFAULT_BACKENDS = ["ollama_fewshot", "ollama_decide", "gemini"]

_NULL_DUE_TEXTS = {"", "none", "null", "n/a", "unknown"}
_WEEKDAY_PAT = (
    r"monday|mon|tuesday|tues?|wednesday|wed|thursday|thu(?:rs?)?|friday|fri|saturday|sat|sunday|sun"
)
# Devanagari vowel signs/anusvara are combining marks, so \b fails around them; check Devanagari block directly.
_DEV_PREV = r"(?<![\u0900-\u097f])"
_DEV_NEXT = r"(?![\u0900-\u097f])"

# Ordered, first-match-wins rules. Specificity order matters:
# - "day after tomorrow" before "tomorrow"
# - "next <weekday>" before bare "<weekday>"
# - "<weekday> EOD" before bare "EOD"
# - "tomorrow EOD" / "end of day tomorrow" before bare "EOD" / "end of day"
FAMILY_RULES: list[tuple[str, re.Pattern[str] | None]] = [
    ("no due date", None),
    (
        "in N minutes or hours",
        re.compile(
            r"\b(?:\d+\s*(?:minutes?|mins?|min|hours?|hrs?|hr)"
            r"|(?:an?|one)\s+(?:minutes?|mins?|min|hours?|hrs?|hr))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "day after tomorrow (parso)",
        re.compile(
            rf"\b(?:day\s+after\s+tomorrow|parson?)\b|{_DEV_PREV}परसों{_DEV_NEXT}",
            re.IGNORECASE,
        ),
    ),
    (
        "next week or next weekday",
        re.compile(rf"\bnext\s+(?:week|{_WEEKDAY_PAT})\b", re.IGNORECASE),
    ),
    (
        "end of week, weekend or month",
        re.compile(
            r"\b(?:eow|eom|weekend|end\s+of\s+(?:the\s+|this\s+)?(?:week|month))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "weekday",
        re.compile(rf"\b(?:{_WEEKDAY_PAT})\b", re.IGNORECASE),
    ),
    (
        "tomorrow (kal, kl, tmrw)",
        re.compile(
            rf"\b(?:tomorrow|tmrw|tomo|kal|kl)\b|{_DEV_PREV}कल{_DEV_NEXT}",
            re.IGNORECASE,
        ),
    ),
    (
        "today or tonight (aaj, EOD)",
        re.compile(
            rf"\b(?:today|tonight|tonite|aaj|aj|eod|end\s+of\s+(?:the\s+)?day)\b|{_DEV_PREV}आज{_DEV_NEXT}",
            re.IGNORECASE,
        ),
    ),
    ("time of day only", re.compile(r".*", re.DOTALL)),
]

FAMILIES = [family for family, _ in FAMILY_RULES]


def classify_due_text(due_text: str | None) -> str:
    """Assign a gold due_text phrase to exactly one phrase family."""
    if due_text is None:
        return "no due date"
    norm = unicodedata.normalize("NFC", due_text).strip()
    if norm.lower() in _NULL_DUE_TEXTS:
        return "no due date"
    for family, pattern in FAMILY_RULES[1:]:
        if pattern is not None and pattern.search(norm):
            return family
    return "time of day only"


def _clean_cell(text: str) -> str:
    return text.replace("\n", " ").replace("|", "/").strip()


def _family_summary(gold_promises: list[Promise]) -> tuple[dict[str, int], dict[str, list[str]], dict[str, collections.Counter[str]]]:
    counts: dict[str, int] = {f: 0 for f in FAMILIES}
    examples: dict[str, list[str]] = {f: [] for f in FAMILIES}
    phrase_counts: dict[str, collections.Counter[str]] = {f: collections.Counter() for f in FAMILIES}

    for p in gold_promises:
        family = classify_due_text(p.due_text)
        counts[family] += 1
        label = p.due_text if p.due_text is not None else "(none)"
        phrase_counts[family][label] += 1
        if label not in examples[family]:
            examples[family].append(label)
    return counts, examples, phrase_counts


def evaluate_backend(
    backend: str,
    gold_promises: list[Promise],
) -> tuple[dict[str, dict[str, int]], list[dict[str, str | None]]] | None:
    """Match predictions_<backend>.json against gold promises and tally due accuracy per family."""
    pred_path = R.RESULTS_DIR / f"predictions_{backend}.json"
    if not pred_path.exists():
        return None

    data = json.loads(pred_path.read_text(encoding="utf-8"))
    pred_promises = [Promise.from_dict(p) for p in data["promises"]]
    matched, _, _ = match_promises(pred_promises, gold_promises)

    by_family = {f: {"matched": 0, "correct": 0} for f in FAMILIES}
    wrong_dues: list[dict[str, str | None]] = []

    for pred, gold, _ in matched:
        family = classify_due_text(gold.due_text)
        by_family[family]["matched"] += 1
        if dues_match(pred.due, gold.due):
            by_family[family]["correct"] += 1
        else:
            wrong_dues.append(
                {
                    "msg_id": gold.msg_id,
                    "gold_due_text": gold.due_text,
                    "gold_due": gold.due,
                    "pred_due": pred.due,
                    "backend": backend,
                }
            )

    return by_family, wrong_dues


def build_report(
    gold_promises: list[Promise],
    active_backends: list[str],
    skipped_notes: list[str],
    backend_stats: dict[str, dict[str, dict[str, int]]],
    wrong_dues: list[dict[str, str | None]],
) -> str:
    """Render the Markdown breakdown table and wrong-due list."""
    gold_counts, examples, _ = _family_summary(gold_promises)

    lines = [
        "# Due breakdown by phrase family",
        "",
        "Gold due values were checked against `src/dates.py` by `scripts/validate_data.py`, "
        "so a wrong due on a matched promise means the model returned a different time phrase (or none).",
        "",
    ]
    if skipped_notes:
        lines.extend(skipped_notes)
        lines.append("")

    headers = [
        "Family",
        "Gold promises",
        "Example phrases (up to 3)",
        *[f"{b} due correct / matched" for b in active_backends],
    ]
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("| " + " | ".join("---" for _ in headers) + " |")

    for family in FAMILIES:
        ex_str = ", ".join(_clean_cell(x) for x in examples[family][:3]) or "(none)"
        row = [family, str(gold_counts[family]), ex_str]
        for b in active_backends:
            st = backend_stats[b][family]
            row.append(f"{st['correct']} / {st['matched']}")
        lines.append("| " + " | ".join(row) + " |")

    total_row = ["Total", str(len(gold_promises)), ""]
    for b in active_backends:
        tot_correct = sum(st["correct"] for st in backend_stats[b].values())
        tot_matched = sum(st["matched"] for st in backend_stats[b].values())
        total_row.append(f"{tot_correct} / {tot_matched}")
    lines.append("| " + " | ".join(total_row) + " |")
    lines.append("")

    lines.append("## Matched promises with wrong due")
    lines.append("")
    if wrong_dues:
        for item in wrong_dues:
            g_text = item["gold_due_text"] if item["gold_due_text"] is not None else "(none)"
            g_due = item["gold_due"] if item["gold_due"] is not None else "(none)"
            p_due = item["pred_due"] if item["pred_due"] is not None else "(none)"
            lines.append(
                f"- `{item['msg_id']}` | gold due_text: `{g_text}` | gold due: `{g_due}` "
                f"| predicted due: `{p_due}` | backend: `{item['backend']}`"
            )
    else:
        lines.append("None.")
    lines.append("")

    return "\n".join(lines)


def format_family_phrases(gold_promises: list[Promise]) -> str:
    """Format all gold phrases per family so a reader can verify the regex rules."""
    gold_counts, _, phrase_counts = _family_summary(gold_promises)
    lines = ["Gold phrases by family:"]
    for family in FAMILIES:
        items = ", ".join(f"{phrase!r} ({cnt})" for phrase, cnt in phrase_counts[family].items())
        lines.append(f"- {family} ({gold_counts[family]}): {items}")
    return "\n".join(lines)


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(description="Break down due accuracy by phrase family.")
    parser.add_argument(
        "backends",
        nargs="*",
        help="Backends to evaluate (default: ollama_fewshot ollama_decide gemini)",
    )
    args = parser.parse_args()
    requested = args.backends or DEFAULT_BACKENDS

    gold_promises, _ = R.load_labels(R.DATA_DIR / "labels.json")

    active_backends: list[str] = []
    skipped_notes: list[str] = []
    backend_stats: dict[str, dict[str, dict[str, int]]] = {}
    wrong_dues: list[dict[str, str | None]] = []

    for backend in requested:
        res = evaluate_backend(backend, gold_promises)
        if res is None:
            skipped_notes.append(f"Note: skipped `{backend}` (missing `results/predictions_{backend}.json`).")
            continue
        by_family, bad = res
        active_backends.append(backend)
        backend_stats[backend] = by_family
        wrong_dues.extend(bad)

    report = build_report(
        gold_promises=gold_promises,
        active_backends=active_backends,
        skipped_notes=skipped_notes,
        backend_stats=backend_stats,
        wrong_dues=wrong_dues,
    )
    out_path = R.RESULTS_DIR / "due_breakdown.md"
    out_path.write_text(report, encoding="utf-8")

    print(format_family_phrases(gold_promises))
    print()
    print(report)


if __name__ == "__main__":
    main()
