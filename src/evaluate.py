"""Matching, metrics, cost calculation, and error analysis."""

import re
import statistics
import unicodedata
from datetime import datetime
from typing import Any

from src.closer import shortlist_promises
from src.schema import Closure, Message, Promise
from src.stats import (
    bootstrap_f1_ci,
    per_message_closure_counts,
    per_message_extraction_counts,
)

# List prices in USD per 1,000,000 tokens, paid tier (checked 2026-12-06 on
# ai.google.dev/gemini-api/docs/pricing) for gemini-3.5-flash-lite: $0.30 in / $2.50 out.
# The run itself used the free tier, so the real bill was $0.
# Local Ollama models incur $0 API cost; CPU wall-clock time is reported instead.
PRICES_PER_MILLION_TOKENS: dict[str, dict[str, float]] = {
    "ollama": {"input": 0.0, "output": 0.0},
    "gemini": {"input": 0.30, "output": 2.50},
    "gemini_noredact": {"input": 0.30, "output": 2.50},
    "gemini_pseudo": {"input": 0.30, "output": 2.50},
}

SOURCES = ("whatsapp_group", "whatsapp_dm", "email", "call")
GROUP_COUNTERPARTY_ALIASES = {"group", "team", "all", "everyone", "guys"}
CONFIDENCE_THRESHOLDS = (0.5, 0.7, 0.9)


def tokenize(text: str) -> set[str]:
    """Lowercase word tokens: Latin letters, digits and Devanagari (NFC, dandas split words).

    Until 7 Dec this was ASCII only, so a Devanagari span could match only through its action.
    """
    norm = unicodedata.normalize("NFC", (text or "").lower())
    return set(re.findall(r"[a-z0-9ऀ-ॣ०-ॿ]+", norm))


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


def _normalize_counterparty(value: str | None) -> str:
    """Normalize counterparty names; group aliases map to 'group'."""
    norm = (value or "").strip().lower()
    return "group" if norm in GROUP_COUNTERPARTY_ALIASES else norm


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
    threshold: float = 0.5,
) -> tuple[list[tuple[Promise, Promise, float]], list[Promise], list[Promise]]:
    """Greedy one-to-one matching between predicted and gold promises.

    A pair matches if same msg_id and max(source_span Jaccard, action Jaccard) >= threshold.
    Owner is NOT required to match so owner accuracy can be measured honestly.
    """
    candidates: list[tuple[float, int, int]] = []
    for pi, p in enumerate(predicted):
        for gi, g in enumerate(gold):
            if p.msg_id != g.msg_id:
                continue
            span_j = token_jaccard(p.source_span, g.source_span)
            act_j = token_jaccard(p.action, g.action)
            score = max(span_j, act_j)
            if score >= threshold:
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
        "tp_items": tp_items,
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


def compute_per_source_metrics(
    matched: list[tuple[Promise, Promise, float]],
    fps: list[Promise],
    fns: list[Promise],
    msg_sources: dict[str, str],
    sources: tuple[str, ...] = SOURCES,
) -> dict[str, dict[str, Any]]:
    """Compute extraction P, R, F1 broken down by message source."""
    out: dict[str, dict[str, Any]] = {}
    for src in sources:
        tp_s = sum(1 for _, gold, _ in matched if msg_sources.get(gold.msg_id) == src)
        fp_s = sum(1 for fp in fps if msg_sources.get(fp.msg_id) == src)
        fn_s = sum(1 for fn in fns if msg_sources.get(fn.msg_id) == src)
        p, r, f1 = _prf(tp_s, fp_s, fn_s)
        out[src] = {
            "precision": round(p, 4),
            "recall": round(r, 4),
            "f1": round(f1, 4),
            "tp": tp_s,
            "fp": fp_s,
            "fn": fn_s,
        }
    return out


def compute_hard_negatives(
    pred_promises: list[Promise],
    not_promises: list[dict[str, Any]],
) -> dict[str, dict[str, int]]:
    """Count false alarms per not_promise category (missing category -> 'other')."""
    pred_msg_ids = {p.msg_id for p in pred_promises}
    by_cat: dict[str, list[str]] = {}
    seen_per_cat: dict[str, set[str]] = {}

    for entry in not_promises:
        cat = str(entry.get("category") or "other").strip() or "other"
        mid = entry["msg_id"]
        if mid in seen_per_cat.setdefault(cat, set()):
            continue
        seen_per_cat[cat].add(mid)
        by_cat.setdefault(cat, []).append(mid)

    return {
        cat: {
            "total": len(mids),
            "false_alarms": sum(1 for mid in mids if mid in pred_msg_ids),
        }
        for cat, mids in sorted(by_cat.items())
    }


def compute_confidence_thresholds(
    pred_promises: list[Promise],
    gold_promises: list[Promise],
    thresholds: tuple[float, ...] = CONFIDENCE_THRESHOLDS,
) -> dict[str, dict[str, Any]]:
    """Evaluate extraction P, R, F1 when keeping predictions >= confidence threshold."""
    out: dict[str, dict[str, Any]] = {}
    for thresh in thresholds:
        kept = [p for p in pred_promises if p.confidence >= thresh]
        matched, fps, fns = match_promises(kept, gold_promises)
        p, r, f1 = _prf(len(matched), len(fps), len(fns))
        out[f"{thresh:.1f}"] = {
            "threshold": thresh,
            "precision": round(p, 4),
            "recall": round(r, 4),
            "f1": round(f1, 4),
            "predicted_count": len(kept),
        }
    return out


def compute_shortlist_recall(
    messages: list[Message],
    gold_promises: list[Promise],
    gold_closures: list[Closure],
) -> dict[str, Any]:
    """Share of gold closures whose promise appears in shortlist_promises for that message."""
    ordered_msgs = sorted(messages, key=lambda m: (m.ts, m.id))
    msg_times = {m.id: m.ts for m in ordered_msgs}

    promises_by_msg: dict[str, list[Promise]] = {}
    for p in gold_promises:
        # Clone so simulated deadline updates never mutate caller's gold promises.
        promises_by_msg.setdefault(p.msg_id, []).append(Promise.from_dict(p.to_dict()))

    closures_by_msg: dict[str, list[Closure]] = {}
    for c in gold_closures:
        closures_by_msg.setdefault(c.msg_id, []).append(c)

    open_promises: list[Promise] = []
    hits = 0
    total = 0
    missed: list[dict[str, str]] = []

    for msg in ordered_msgs:
        shortlist = shortlist_promises(msg, open_promises, msg_times, max_candidates=5)
        shortlist_pids = {p.pid for p in shortlist}

        msg_closures = closures_by_msg.get(msg.id, [])
        for gc in msg_closures:
            total += 1
            if gc.pid in shortlist_pids:
                hits += 1
            else:
                missed.append({"msg_id": gc.msg_id, "pid": gc.pid, "type": gc.type})

        # Apply gold closures so closed items leave open_promises as in find_closures.
        for gc in msg_closures:
            if gc.type in {"kept", "cancelled"}:
                open_promises = [p for p in open_promises if p.pid != gc.pid]
            elif gc.type == "moved" and gc.new_due:
                for p in open_promises:
                    if p.pid == gc.pid:
                        p.due = gc.new_due

        for new_p in promises_by_msg.get(msg.id, []):
            open_promises.append(new_p)

    return {
        "hits": hits,
        "total": total,
        "recall": round(hits / total, 4) if total > 0 else 0.0,
        "missed": missed,
    }


def extract_bootstrap_counts(
    msg_ids: list[str],
    pred_promises: list[Promise],
    gold_promises: list[Promise],
    pred_closures_oracle: list[Closure],
    gold_closures: list[Closure],
) -> dict[str, dict[str, tuple[int, int, int]]]:
    """Compute per-message (tp, fp, fn) counts for paired bootstrap comparisons."""
    matched, fps, fns = match_promises(pred_promises, gold_promises)
    oracle_eval = evaluate_closures(pred_closures_oracle, gold_closures, pred_to_gold_pid=None)
    return {
        "extraction": per_message_extraction_counts(msg_ids, matched, fps, fns),
        "closing_oracle": per_message_closure_counts(
            msg_ids,
            oracle_eval["tp_items"],
            oracle_eval["false_positives"],
            oracle_eval["false_negatives"],
        ),
    }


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
    msg_ids: list[str] | None = None,
    msg_sources: dict[str, str] | None = None,
    not_promises: list[dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Compute all extraction, closing, latency, cost, and error analysis outputs."""
    matched, fps, fns = match_promises(pred_promises, gold_promises)
    tp = len(matched)
    p, r, f1 = _prf(tp, len(fps), len(fns))

    # Strict F1 requires the predicted owner to match the gold owner as well.
    strict_tp = sum(
        1 for pred, gold, _ in matched if pred.owner.strip().lower() == gold.owner.strip().lower()
    )
    strict_fp = len(fps) + (tp - strict_tp)
    strict_fn = len(fns) + (tp - strict_tp)
    _, _, strict_f1 = _prf(strict_tp, strict_fp, strict_fn)

    owner_acc = strict_tp / tp if tp > 0 else 0.0
    counterparty_acc = (
        sum(
            1
            for pred, gold, _ in matched
            if _normalize_counterparty(pred.counterparty) == _normalize_counterparty(gold.counterparty)
        )
        / tp
        if tp > 0
        else 0.0
    )
    due_acc = (
        sum(1 for pred, gold, _ in matched if dues_match(pred.due, gold.due)) / tp
        if tp > 0
        else 0.0
    )
    kind_acc = (
        sum(1 for pred, gold, _ in matched if pred.kind.strip().lower() == gold.kind.strip().lower())
        / tp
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

    # Bootstrap confidence intervals on extraction F1 and oracle closing F1
    ext_ci: dict[str, float] | None = None
    oracle_ci: dict[str, float] | None = None
    if msg_ids:
        ext_counts = per_message_extraction_counts(msg_ids, matched, fps, fns)
        ext_ci = bootstrap_f1_ci(msg_ids, ext_counts, rounds=1000, seed=7)
        oracle_counts = per_message_closure_counts(
            msg_ids,
            oracle_eval["tp_items"],
            oracle_eval["false_positives"],
            oracle_eval["false_negatives"],
        )
        oracle_ci = bootstrap_f1_ci(msg_ids, oracle_counts, rounds=1000, seed=7)

    # Latency and tokens
    latencies = [float(s.get("seconds", 0.0)) for s in extract_stats.values()]
    median_s = round(statistics.median(latencies), 4) if latencies else 0.0
    p90_s = round(_percentile(latencies, 90), 4) if latencies else 0.0
    total_extract_s = round(sum(latencies), 2)

    e2e_latencies = [float(s.get("seconds", 0.0)) for s in (closer_e2e_stats or {}).values()]
    closer_e2e_median_s = round(statistics.median(e2e_latencies), 4) if e2e_latencies else 0.0
    total_e2e_s = sum(e2e_latencies)
    pipeline_s_per_msg = (
        round((sum(latencies) + total_e2e_s) / num_messages, 4) if num_messages > 0 else 0.0
    )

    all_stats = list(extract_stats.values()) + list((closer_e2e_stats or {}).values())
    total_in_tok = sum(int(s.get("input_tokens", 0)) for s in all_stats)
    total_out_tok = sum(int(s.get("output_tokens", 0)) for s in all_stats)
    cost_1k = compute_cost_per_1000(backend_name, total_in_tok, total_out_tok, num_messages)

    ext_dict: dict[str, Any] = {
        "precision": round(p, 4),
        "recall": round(r, 4),
        "f1": round(f1, 4),
        "strict_f1": round(strict_f1, 4),
        "tp": tp,
        "fp": len(fps),
        "fn": len(fns),
        "owner_accuracy": round(owner_acc, 4),
        "counterparty_accuracy": round(counterparty_acc, 4),
        "due_accuracy": round(due_acc, 4),
        "kind_accuracy": round(kind_acc, 4),
        "subsets": subset_metrics,
        "confidence_thresholds": compute_confidence_thresholds(pred_promises, gold_promises),
    }
    if ext_ci is not None:
        ext_dict["ci_95"] = ext_ci
    if msg_sources is not None:
        ext_dict["per_source"] = compute_per_source_metrics(matched, fps, fns, msg_sources)
    if not_promises is not None:
        ext_dict["hard_negatives"] = compute_hard_negatives(pred_promises, not_promises)

    oracle_dict: dict[str, Any] = {
        "precision": oracle_eval["precision"],
        "recall": oracle_eval["recall"],
        "f1": oracle_eval["f1"],
        "tp": oracle_eval["tp"],
        "fp": oracle_eval["fp"],
        "fn": oracle_eval["fn"],
        # Messages the closer asked the model about (non-empty shortlist).
        "checked": len(closer_oracle_stats or {}),
    }
    if oracle_ci is not None:
        oracle_dict["ci_95"] = oracle_ci

    metrics = {
        "backend": backend_name,
        "num_messages": num_messages,
        "extraction": ext_dict,
        "closing_oracle": oracle_dict,
        "closing_e2e": {
            "precision": e2e_eval["precision"],
            "recall": e2e_eval["recall"],
            "f1": e2e_eval["f1"],
            "tp": e2e_eval["tp"],
            "fp": e2e_eval["fp"],
            "fn": e2e_eval["fn"],
            "checked": len(closer_e2e_stats or {}),
        },
        "latency": {
            "median_s": median_s,
            "p90_s": p90_s,
            "total_extract_s": total_extract_s,
            "closer_e2e_median_s": closer_e2e_median_s,
            # Each end to end closer call also sends the message and open promises out.
            "closer_e2e_calls": len(e2e_latencies),
            "total_closer_e2e_s": round(total_e2e_s, 2),
            "pipeline_s_per_msg": pipeline_s_per_msg,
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


def _format_f1_with_ci(score: float, ci: dict[str, float] | None) -> str:
    if ci:
        return f"{score:.3f} [{ci['low']:.2f}, {ci['high']:.2f}]"
    return f"{score:.3f}"


def format_results_table(results: list[dict[str, Any]]) -> str:
    """Render a compact Markdown comparison table across backends."""
    headers = [
        "Backend",
        "Ext P",
        "Ext R",
        "Ext F1",
        "Strict F1",
        "Owner Acc",
        "Counterparty Acc",
        "Due Acc",
        "Kind Acc",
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
        co = r["closing_oracle"]
        row = [
            r["backend"],
            f"{ext['precision']:.3f}",
            f"{ext['recall']:.3f}",
            _format_f1_with_ci(ext["f1"], ext.get("ci_95")),
            f"{ext.get('strict_f1', ext['f1']):.3f}",
            f"{ext['owner_accuracy']:.3f}",
            f"{ext.get('counterparty_accuracy', 0.0):.3f}",
            f"{ext['due_accuracy']:.3f}",
            f"{ext.get('kind_accuracy', 0.0):.3f}",
            f"{subs['tentative']['f1']:.3f}",
            f"{subs['delegated']['f1']:.3f}",
            f"{subs['cancelled_related']['f1']:.3f}",
            _format_f1_with_ci(co["f1"], co.get("ci_95")),
            f"{r['closing_e2e']['f1']:.3f}",
            f"{r['latency']['median_s']:.2f}",
            f"{r['latency']['p90_s']:.2f}",
            f"${r['cost']['usd_per_1000_msgs']:.4f}",
        ]
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def format_results_markdown(
    num_messages: int,
    num_gold_promises: int,
    results: list[dict[str, Any]],
    paired_differences: list[dict[str, Any]],
    shortlist_recall: dict[str, Any],
    privacy_cascade: dict[str, Any] | None,
) -> str:
    """Render the full results/results.md report with all required sections."""
    sections: list[str] = [
        "# Evaluation Results",
        f"Evaluated on {num_messages} messages and {num_gold_promises} gold promises.",
        format_results_table(results),
    ]

    # Closing precision and recall: oracle uses gold promises, end to end uses predicted ones.
    # Checked = messages the closer asked the model about; Closed = closures it predicted.
    sections.append("## Closing")
    close_rows = []
    for r in results:
        for mode, key in (("oracle", "closing_oracle"), ("end to end", "closing_e2e")):
            c = r.get(key, {})
            close_rows.append(
                [
                    r["backend"],
                    mode,
                    f"{c.get('precision', 0.0):.3f}",
                    f"{c.get('recall', 0.0):.3f}",
                    f"{c.get('f1', 0.0):.3f}",
                    str(c.get("tp", 0)),
                    str(c.get("fp", 0)),
                    str(c.get("fn", 0)),
                    str(c.get("checked", 0)),
                    str(c.get("tp", 0) + c.get("fp", 0)),
                ]
            )
    sections.append(
        _md_table(
            ["Backend", "Mode", "P", "R", "F1", "TP", "FP", "FN", "Checked", "Closed"],
            close_rows,
        )
    )

    # Paired differences
    sections.append("## Paired differences")
    if paired_differences:
        diff_rows = []
        for item in paired_differences:
            ed = item["extraction_f1"]
            cd = item["closing_oracle_f1"]
            diff_rows.append(
                [
                    item["pair"],
                    f"{ed['mean_diff']:+.3f} [{ed['low']:+.2f}, {ed['high']:+.2f}]",
                    f"{cd['mean_diff']:+.3f} [{cd['low']:+.2f}, {cd['high']:+.2f}]",
                ]
            )
        sections.append(
            _md_table(
                ["Pair", "Ext F1 Diff (95% CI)", "Close Oracle F1 Diff (95% CI)"],
                diff_rows,
            )
        )
    else:
        sections.append("At least two backends are required for paired bootstrap comparisons.")

    # Per source
    sections.append("## Per source")
    src_rows = []
    for r in results:
        per_src = r["extraction"].get("per_source", {})
        for src in SOURCES:
            m = per_src.get(src, {"precision": 0.0, "recall": 0.0, "f1": 0.0, "tp": 0, "fp": 0, "fn": 0})
            src_rows.append(
                [
                    r["backend"],
                    src,
                    f"{m['precision']:.3f}",
                    f"{m['recall']:.3f}",
                    f"{m['f1']:.3f}",
                    str(m["tp"]),
                    str(m["fp"]),
                    str(m["fn"]),
                ]
            )
    sections.append(_md_table(["Backend", "Source", "P", "R", "F1", "TP", "FP", "FN"], src_rows))

    # Hard negatives
    sections.append("## Hard negatives")
    categories: list[str] = []
    seen_cats: set[str] = set()
    for r in results:
        for cat in r["extraction"].get("hard_negatives", {}):
            if cat not in seen_cats:
                seen_cats.add(cat)
                categories.append(cat)
    if categories:
        hn_headers = ["Category", "Messages", *[f"{r['backend']} False Alarms" for r in results]]
        hn_rows = []
        for cat in sorted(categories):
            total = results[0]["extraction"]["hard_negatives"][cat]["total"]
            row = [cat, str(total)]
            for r in results:
                fa = r["extraction"].get("hard_negatives", {}).get(cat, {}).get("false_alarms", 0)
                row.append(str(fa))
            hn_rows.append(row)
        sections.append(_md_table(hn_headers, hn_rows))
    else:
        sections.append("No hard-negative categories found.")

    # Closing shortlist recall
    sections.append("## Closing shortlist recall")
    sections.append(
        f"Gold closures in shortlist: {shortlist_recall['hits']} / {shortlist_recall['total']} "
        f"({shortlist_recall['recall']:.3f})."
    )
    if shortlist_recall.get("missed"):
        missed_str = ", ".join(
            f"{m['msg_id']} ({m['pid']}, {m['type']})" for m in shortlist_recall["missed"]
        )
        sections.append(f"Missed by shortlist: {missed_str}")

    # Confidence thresholds
    sections.append("## Confidence thresholds")
    conf_rows = []
    for r in results:
        th_map = r["extraction"].get("confidence_thresholds", {})
        for key in ("0.5", "0.7", "0.9"):
            m = th_map.get(key)
            if m:
                conf_rows.append(
                    [
                        r["backend"],
                        f">= {key}",
                        str(m["predicted_count"]),
                        f"{m['precision']:.3f}",
                        f"{m['recall']:.3f}",
                        f"{m['f1']:.3f}",
                    ]
                )
    sections.append(_md_table(["Backend", "Threshold", "Predicted", "P", "R", "F1"], conf_rows))

    # Privacy cascade
    sections.append("## Privacy cascade")
    if privacy_cascade is not None:
        casc_rows = [
            [
                f"{privacy_cascade['gate_hits_on_gold_msgs']} / {privacy_cascade['gold_promise_msgs']} ({privacy_cascade['gate_recall']:.3f})",
                f"{privacy_cascade['flagged_messages']} / {privacy_cascade['total_messages']} ({privacy_cascade['cloud_share']:.3f})",
                f"{privacy_cascade['exposed_messages']} / {privacy_cascade['total_messages']} ({privacy_cascade['exposed_share']:.3f})",
                f"{privacy_cascade['precision']:.3f}",
                f"{privacy_cascade['recall']:.3f}",
                f"{privacy_cascade['f1']:.3f}",
                f"${privacy_cascade['usd_per_1000_msgs']:.4f}",
            ]
        ]
        sections.append(
            _md_table(
                ["Gate Recall (Gold Msgs)", "Flagged (sent for extraction)", "Exposed (incl. 6 msg context)", "Cascade P", "Cascade R", "Cascade F1", "Cost/1k ($)"],
                casc_rows,
            )
        )
    else:
        sections.append("Privacy cascade skipped: cached Gemini predictions unavailable.")

    # Latency
    sections.append("## Latency")
    lat_rows = []
    for r in results:
        lat = r["latency"]
        lat_rows.append(
            [
                r["backend"],
                f"{lat['median_s']:.4f}",
                f"{lat['p90_s']:.4f}",
                f"{lat['total_extract_s']:.2f}",
                f"{lat.get('closer_e2e_median_s', 0.0):.4f}",
                f"{lat.get('total_closer_e2e_s', 0.0):.2f}",
                f"{lat.get('pipeline_s_per_msg', 0.0):.4f}",
            ]
        )
    sections.append(
        _md_table(
            [
                "Backend",
                "Ext Med (s)",
                "Ext p90 (s)",
                "Ext Total (s)",
                "Closer E2E Med (s)",
                "Closer E2E Total (s)",
                "Pipeline (s/msg)",
            ],
            lat_rows,
        )
    )

    return "\n\n".join(sections) + "\n"

