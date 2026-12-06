"""Scorer sanity checks on the real dataset.

If the labels themselves are fed in as predictions, every score must be perfect.
If nothing is predicted, every score must be zero. This guards the scorer, not the models.
"""

from pathlib import Path

from run_eval import load_labels, load_messages, load_not_promises
from src.evaluate import evaluate_run
from src.schema import Closure, Promise

ROOT = Path(__file__).resolve().parents[1]


def _run(pred_promises, pred_closures):
    messages = load_messages(ROOT / "data" / "messages.jsonl")
    gold_promises, gold_closures = load_labels(ROOT / "data" / "labels.json")
    metrics, _ = evaluate_run(
        "sanity",
        len(messages),
        pred_promises(gold_promises),
        gold_promises,
        pred_closures(gold_closures),
        pred_closures(gold_closures),
        gold_closures,
        {},
        msg_ids=[m.id for m in messages],
        msg_sources={m.id: m.source for m in messages},
        not_promises=load_not_promises(ROOT / "data" / "labels.json"),
    )
    return metrics


def test_gold_as_predictions_scores_perfect():
    metrics = _run(
        lambda gold: [Promise.from_dict(p.to_dict()) for p in gold],
        lambda gold: [Closure.from_dict(c.to_dict()) for c in gold],
    )
    ext = metrics["extraction"]
    assert ext["f1"] == 1.0
    assert ext["strict_f1"] == 1.0
    for key in ("owner_accuracy", "counterparty_accuracy", "due_accuracy", "kind_accuracy"):
        assert ext[key] == 1.0, key
    assert metrics["closing_oracle"]["f1"] == 1.0
    assert metrics["closing_e2e"]["f1"] == 1.0
    for category, counts in ext["hard_negatives"].items():
        assert counts["false_alarms"] == 0, category
    for source, scores in ext["per_source"].items():
        assert scores["fp"] == 0 and scores["fn"] == 0, source


def test_empty_predictions_score_zero():
    metrics = _run(lambda gold: [], lambda gold: [])
    assert metrics["extraction"]["f1"] == 0.0
    assert metrics["extraction"]["tp"] == 0
    assert metrics["closing_oracle"]["f1"] == 0.0
    assert metrics["closing_e2e"]["f1"] == 0.0
