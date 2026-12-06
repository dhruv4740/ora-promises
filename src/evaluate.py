"""Matching, metrics, cost calculation, and error analysis."""

import re
import statistics
from datetime import datetime
from typing import Any

from src.schema import Closure, Promise

# List prices in USD per 1,000,000 tokens, paid tier (checked 2026-12-06 on
# ai.google.dev/gemini-api/docs/pricing) for gemini-3.5-flash-lite: $0.30 in / $2.50 out.
# The run itself used the free tier, so the real bill was $0.
# Local Ollama models incur $0 API cost; CPU wall-clock time is reported instead.
PRICES_PER_MILLION_TOKENS: dict[str, dict[str, float]] = {
    "ollama": {"input": 0.0, "output": 0.0},
    "gemini": {"input": 0.30, "output": 2.50},
    "gemini_noredact": {"input": 0.30, "output": 2.50},
}


def tokenize(text: str) -> set[str]:
    """Lowercase alphanumeric word tokens."""
    return set(re.findall(r"[a-z0-9]+", (text or "").lower()))


def token_jaccard(a: str, b: str) -> float:
    """Compute Jaccard similarity over word tokens."""
    sa = tokenize(a)
    sb = tokenize(b)
    if not sa and not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def _prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return precision, recall, f1


def dues_match(pred_due: str | None, gold_due: str | None) -> bool:
    """Return True if both due dates are null or within 1 hour of each other."""
    if pred_due is None and gold_due is None:
        return True
    if pred_due is None or gold_due is None:
        return False
    try:
        dt_p = datetime.fromisoformat(pred_due)
        dt_g = datetime.fromisoformat(gold_due)
        return abs((dt_p - dt_g).total_seconds()) <= 3600
    except ValueError:
        return False


def match_promises(
    predicted: list[Promise],
    gold: list[Promise],
) -> tuple[list[tuple[Promise, Promise, float]], list[Promise], list[Promise]]:
    """Greedy one-to-one matching between predicted and gold promises.

    A pair matches if same msg_id, case-insensitive owner matches, and
    max(source_span Jaccard, action Jaccard) >= 0.5.
    """
    candidates: list[tuple[float, int, int]] = []
    for pi, p in enumerate(predicted):
        for gi, g in enumerate(gold):
            if p.msg_id != g.msg_id:
                continue
            if p.owner.strip().lower() != g.owner.strip().lower():
                continue
            span_j = token_jaccard(p.source_span, g.source_span)
            act_j = token_jaccard(p.action, g.action)
            score = max(span_j, act_j)
            if score >= 0.5:
                candidates.append((score, pi, gi))

    candidates.sort(key=lambda item: -item[0])
    used_pred: set[int] = set()
    used_gold: set[int] = set()
    matched: list[tuple[Promise, Promise, float]] = []

    for score, pi, gi in candidates:
        if pi in used_pred or gi in used_gold:
            continue
        used_pred.add(pi)
        used_gold.add(gi)
        matched.append((predicted[pi], gold[gi], score))

    false_positives = [p for i, p in enumerate(predicted) if i not in used_pred]
    false_negatives = [g for i, g in enumerate(gold) if i not in used_gold]
    return matched, false_positives, false_negatives


def evaluate_closures(
    predicted: list[Closure],
    gold: list[Closure],
    pred_to_gold_pid: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Evaluate predicted closures against gold closures.

    If pred_to_gold_pid is None, oracle mode is assumed (pred pids are gold pids).
    """
    gold_set = {(c.msg_id, c.pid, c.type) for c in gold}
    tp_items: list[dict[str, Any]] = []
    fp_items: list[dict[str, Any]] = []
    matched_gold_keys: set[tuple[str, str, str]] = set()

    for c in predicted:
        mapped_pid = c.pid if pred_to_gold_pid is None else pred_to_gold_pid.get(c.pid)
        key = (c.msg_id, mapped_pid, c.type) if mapped_pid else None
        if key is not None and key in gold_set and key not in matched_gold_keys:
            matched_gold_keys.add(key)
            tp_items.append(c.to_dict())
        else:
            fp_items.append(c.to_dict())

    fn_items = [
        c.to_dict()
        for c in gold
        if (c.msg_id, c.pid, c.type) not in matched_gold_keys
    ]

    p, r, f1 = _prf(len(tp_items), len(fp_items), len(fn_items))
    return {
        "precision": round(p, 4),
        "recall": round(r, 4),
        "f1": round(f1, 4),
        "tp": len(tp_items),
        "fp": len(fp_items),
        "fn": len(fn_items),
        "false_positives": fp_items,
        "false_negatives": fn_items,
    }


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(round((pct / 100.0) * (len(ordered) - 1)))))
    return ordered[idx]


def compute_cost_per_1000(
    backend_name: str,
    input_tokens: int,
    output_tokens: int,
    num_messages: int,
) -> float:
    if num_messages <= 0:
        return 0.0
    rates = PRICES_PER_MILLION_TOKENS.get(backend_name, {"input": 0.0, "output": 0.0})
    total_usd = (input_tokens / 1_000_000.0) * rates["input"] + (
        output_tokens / 1_000_000.0
    ) * rates["output"]
    return round((total_usd / num_messages) * 1000.0, 4)


def evaluate_run(
    backend_name: str,
    num_messages: int,
    pred_promises: list[Promise],
    gold_promises: list[Promise],
    pred_closures_oracle: list[Closure],
    pred_closures_e2e: list[Closure],
    gold_closures: list[Closure],
    extract_stats: dict[str, dict[str, Any]],
    closer_oracle_stats: dict[str, dict[str, Any]] | None = None,
    closer_e2e_stats: dict[str, dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Compute all extraction, closing, latency, cost, and error analysis outputs."""
    matched, fps, fns = match_promises(pred_promises, gold_promises)
    tp = len(matched)
    p, r, f1 = _prf(tp, len(fps), len(fns))

    owner_acc = (
        sum(1 for pred, gold, _ in matched if pred.owner.strip().lower() == gold.owner.strip().lower())
        / tp
        if tp > 0
        else 0.0
    )
    due_acc = (
        sum(1 for pred, gold, _ in matched if dues_match(pred.due, gold.due)) / tp
        if tp > 0
        else 0.0
    )
    wrong_dates = [
        {
            "msg_id": gold.msg_id,
            "pid": gold.pid,
            "due_text": gold.due_text,
            "gold_due": gold.due,
            "pred_due_text": pred.due_text,
            "pred_due": pred.due,
        }
        for pred, gold, _ in matched
        if not dues_match(pred.due, gold.due)
    ]

    # Subset F1 for tentative and delegated
    subset_metrics: dict[str, dict[str, float]] = {}
    for kind in ("tentative", "delegated"):
        sub_tp = sum(1 for pred, gold, _ in matched if gold.kind == kind and pred.kind == kind)
        sub_fp = sum(1 for pred in fps if pred.kind == kind) + sum(
            1 for pred, gold, _ in matched if pred.kind == kind and gold.kind != kind
        )
        sub_fn = sum(1 for gold in fns if gold.kind == kind) + sum(
            1 for pred, gold, _ in matched if gold.kind == kind and pred.kind != kind
        )
        sp, sr, sf1 = _prf(sub_tp, sub_fp, sub_fn)
        subset_metrics[kind] = {
            "precision": round(sp, 4),
            "recall": round(sr, 4),
            "f1": round(sf1, 4),
        }

    # Cancelled-related: extraction recall on promises with final_status == "cancelled"
    # plus closure F1 restricted to type == "cancelled"
    cancel_gold_promises = {g.pid for g in gold_promises if g.final_status == "cancelled"}
    cancel_matched = sum(1 for _, gold, _ in matched if gold.pid in cancel_gold_promises)
    cancel_ext_recall = (
        cancel_matched / len(cancel_gold_promises) if cancel_gold_promises else 0.0
    )

    oracle_cancel_eval = evaluate_closures(
        [c for c in pred_closures_oracle if c.type == "cancelled"],
        [c for c in gold_closures if c.type == "cancelled"],
    )
    subset_metrics["cancelled_related"] = {
        "extraction_recall": round(cancel_ext_recall, 4),
        "oracle_closure_f1": oracle_cancel_eval["f1"],
        "f1": oracle_cancel_eval["f1"],
    }

    # Closures: oracle and end-to-end
    oracle_eval = evaluate_closures(pred_closures_oracle, gold_closures, pred_to_gold_pid=None)
    pred_to_gold_pid = {pred.pid: gold.pid for pred, gold, _ in matched}
    e2e_eval = evaluate_closures(pred_closures_e2e, gold_closures, pred_to_gold_pid=pred_to_gold_pid)

    # Latency and tokens
    latencies = [float(s.get("seconds", 0.0)) for s in extract_stats.values()]
    median_s = round(statistics.median(latencies), 4) if latencies else 0.0
    p90_s = round(_percentile(latencies, 90), 4) if latencies else 0.0
    total_extract_s = round(sum(latencies), 2)

    all_stats = list(extract_stats.values()) + list((closer_e2e_stats or {}).values())
    total_in_tok = sum(int(s.get("input_tokens", 0)) for s in all_stats)
    total_out_tok = sum(int(s.get("output_tokens", 0)) for s in all_stats)
    cost_1k = compute_cost_per_1000(backend_name, total_in_tok, total_out_tok, num_messages)

    metrics = {
        "backend": backend_name,
        "num_messages": num_messages,
        "extraction": {
            "precision": round(p, 4),
            "recall": round(r, 4),
            "f1": round(f1, 4),
            "tp": tp,
            "fp": len(fps),
            "fn": len(fns),
            "owner_accuracy": round(owner_acc, 4),
            "due_accuracy": round(due_acc, 4),
            "subsets": subset_metrics,
        },
        "closing_oracle": {
            "precision": oracle_eval["precision"],
            "recall": oracle_eval["recall"],
            "f1": oracle_eval["f1"],
        },
        "closing_e2e": {
            "precision": e2e_eval["precision"],
            "recall": e2e_eval["recall"],
            "f1": e2e_eval["f1"],
        },
        "latency": {
            "median_s": median_s,
            "p90_s": p90_s,
            "total_extract_s": total_extract_s,
        },
        "cost": {
            "input_tokens": total_in_tok,
            "output_tokens": total_out_tok,
            "usd_per_1000_msgs": cost_1k,
        },
    }

    errors = {
        "backend": backend_name,
        "false_positives": [fp.to_dict() for fp in fps],
        "false_negatives": [fn.to_dict() for fn in fns],
        "wrong_dates": wrong_dates,
        "closure_oracle_fp": oracle_eval["false_positives"],
        "closure_oracle_fn": oracle_eval["false_negatives"],
        "closure_e2e_fp": e2e_eval["false_positives"],
        "closure_e2e_fn": e2e_eval["false_negatives"],
    }
    return metrics, errors


def format_results_table(results: list[dict[str, Any]]) -> str:
    """Render a compact Markdown comparison table across backends."""
    headers = [
        "Backend",
        "Ext P",
        "Ext R",
        "Ext F1",
        "Owner Acc",
        "Due Acc",
        "Tent F1",
        "Deleg F1",
        "Cancel F1",
        "Close Oracle F1",
        "Close E2E F1",
        "Med Lat (s)",
        "p90 Lat (s)",
        "Cost/1k ($)",
    ]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for r in results:
        ext = r["extraction"]
        subs = ext["subsets"]
        row = [
            r["backend"],
            f"{ext['precision']:.3f}",
            f"{ext['recall']:.3f}",
            f"{ext['f1']:.3f}",
            f"{ext['owner_accuracy']:.3f}",
            f"{ext['due_accuracy']:.3f}",
            f"{subs['tentative']['f1']:.3f}",
            f"{subs['delegated']['f1']:.3f}",
            f"{subs['cancelled_related']['f1']:.3f}",
            f"{r['closing_oracle']['f1']:.3f}",
            f"{r['closing_e2e']['f1']:.3f}",
            f"{r['latency']['median_s']:.2f}",
            f"{r['latency']['p90_s']:.2f}",
            f"${r['cost']['usd_per_1000_msgs']:.4f}",
        ]
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)
