"""Unit tests for relative-date phrase family classification in scripts/due_breakdown.py."""

import json
from pathlib import Path

from scripts.due_breakdown import FAMILIES, classify_due_text

ROOT = Path(__file__).resolve().parent.parent


def test_family_examples_map_to_expected_families():
    cases = [
        (None, "no due date"),
        ("", "no due date"),
        ("in 2 hrs", "in N minutes or hours"),
        ("in 30 mins", "in N minutes or hours"),
        ("10 min me", "in N minutes or hours"),
        ("in 1 hour", "in N minutes or hours"),
        ("parso tak", "day after tomorrow (parso)"),
        ("day after tomorrow", "day after tomorrow (parso)"),
        ("परसों", "day after tomorrow (parso)"),
        ("next Monday", "next week or next weekday"),
        ("by next Wednesday", "next week or next weekday"),
        ("next week", "next week or next weekday"),
        ("EOW tak", "end of week, weekend or month"),
        ("this weekend", "end of week, weekend or month"),
        ("by end of month", "end of week, weekend or month"),
        ("monday ko", "weekday"),
        ("by Friday 2pm", "weekday"),
        ("before Friday", "weekday"),
        ("Thursday EOD tak", "weekday"),
        ("by end of day tomorrow", "tomorrow (kal, kl, tmrw)"),
        ("kal 3pm", "tomorrow (kal, kl, tmrw)"),
        ("kl", "tomorrow (kal, kl, tmrw)"),
        ("tmrw", "tomorrow (kal, kl, tmrw)"),
        ("tonight", "today or tonight (aaj, EOD)"),
        ("tonite", "today or tonight (aaj, EOD)"),
        ("aaj raat", "today or tonight (aaj, EOD)"),
        ("by EOD", "today or tonight (aaj, EOD)"),
        ("EOD tak", "today or tonight (aaj, EOD)"),
        ("aj 5pm tak", "today or tonight (aaj, EOD)"),
        ("subah tak", "time of day only"),
    ]
    for phrase, expected in cases:
        assert classify_due_text(phrase) == expected, f"{phrase!r} -> {classify_due_text(phrase)!r}"


def test_precedence_and_devanagari_rules():
    assert classify_due_text("next Monday tak") == "next week or next weekday"
    assert classify_due_text("by tomorrow EOD") == "tomorrow (kal, kl, tmrw)"
    assert classify_due_text("कल सुबह तक") == "tomorrow (kal, kl, tmrw)"
    assert classify_due_text("आज शाम तक") == "today or tonight (aaj, EOD)"


def test_all_gold_promises_classified_once_and_sum_matches():
    labels = json.loads((ROOT / "data" / "labels.json").read_text(encoding="utf-8"))
    promises = labels["promises"]

    counts = {family: 0 for family in FAMILIES}
    for p in promises:
        family = classify_due_text(p.get("due_text"))
        assert family in counts, f"Unexpected family {family!r} for {p['pid']}"
        counts[family] += 1

    assert sum(counts.values()) == len(promises)
    assert all(count > 0 for count in counts.values())


def test_totals_match_due_accuracy_in_metrics():
    import run_eval as R
    from scripts.due_breakdown import DEFAULT_BACKENDS, evaluate_backend

    metrics = json.loads((ROOT / "results" / "metrics.json").read_text(encoding="utf-8"))
    ext = {b["backend"]: b["extraction"] for b in metrics["backends"]}
    gold, _ = R.load_labels(R.DATA_DIR / "labels.json")
    checked = 0
    for backend in DEFAULT_BACKENDS:
        res = evaluate_backend(backend, gold)
        if res is None or backend not in ext:
            continue
        by_family, _ = res
        matched = sum(s["matched"] for s in by_family.values())
        correct = sum(s["correct"] for s in by_family.values())
        assert matched == ext[backend]["tp"]
        assert round(correct / matched, 4) == ext[backend]["due_accuracy"]
        checked += 1
    assert checked > 0
