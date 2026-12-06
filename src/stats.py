"""Bootstrap confidence intervals and paired backend comparisons."""

import random
from typing import Any


def percentile(sorted_vals: list[float], pct: float) -> float:
    """Linear-interpolated percentile on an already-sorted list of floats."""
    if not sorted_vals:
        return 0.0
    pos = (pct / 100.0) * (len(sorted_vals) - 1)
    lo = int(pos)
    hi = min(lo + 1, len(sorted_vals) - 1)
    frac = pos - lo
    return sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac


def f1_from_counts(tp: int, fp: int, fn: int) -> float:
    """Compute F1 score from TP, FP, FN counts."""
    denom = 2 * tp + fp + fn
    return (2.0 * tp / denom) if denom > 0 else 0.0


def per_message_extraction_counts(
    msg_ids: list[str],
    matched: list[tuple[Any, Any, float]],
    fps: list[Any],
    fns: list[Any],
) -> dict[str, tuple[int, int, int]]:
    """Aggregate extraction (tp, fp, fn) counts keyed by message id."""
    tp_map: dict[str, int] = {mid: 0 for mid in msg_ids}
    fp_map: dict[str, int] = {mid: 0 for mid in msg_ids}
    fn_map: dict[str, int] = {mid: 0 for mid in msg_ids}

    for _, gold, _ in matched:
        tp_map[gold.msg_id] = tp_map.get(gold.msg_id, 0) + 1
    for fp in fps:
        fp_map[fp.msg_id] = fp_map.get(fp.msg_id, 0) + 1
    for fn in fns:
        fn_map[fn.msg_id] = fn_map.get(fn.msg_id, 0) + 1

    all_ids = list(dict.fromkeys([*msg_ids, *tp_map.keys(), *fp_map.keys(), *fn_map.keys()]))
    return {mid: (tp_map.get(mid, 0), fp_map.get(mid, 0), fn_map.get(mid, 0)) for mid in all_ids}


def per_message_closure_counts(
    msg_ids: list[str],
    tp_items: list[dict[str, Any]],
    fp_items: list[dict[str, Any]],
    fn_items: list[dict[str, Any]],
) -> dict[str, tuple[int, int, int]]:
    """Aggregate closure (tp, fp, fn) counts keyed by closing message id."""
    tp_map: dict[str, int] = {mid: 0 for mid in msg_ids}
    fp_map: dict[str, int] = {mid: 0 for mid in msg_ids}
    fn_map: dict[str, int] = {mid: 0 for mid in msg_ids}

    for item in tp_items:
        mid = item["msg_id"]
        tp_map[mid] = tp_map.get(mid, 0) + 1
    for item in fp_items:
        mid = item["msg_id"]
        fp_map[mid] = fp_map.get(mid, 0) + 1
    for item in fn_items:
        mid = item["msg_id"]
        fn_map[mid] = fn_map.get(mid, 0) + 1

    all_ids = list(dict.fromkeys([*msg_ids, *tp_map.keys(), *fp_map.keys(), *fn_map.keys()]))
    return {mid: (tp_map.get(mid, 0), fp_map.get(mid, 0), fn_map.get(mid, 0)) for mid in all_ids}


def _sample_f1(
    sampled_ids: list[str],
    counts_by_msg: dict[str, tuple[int, int, int]],
) -> float:
    """Recompute F1 over one resampled list of message ids."""
    tp = fp = fn = 0
    for mid in sampled_ids:
        t, f_p, f_n = counts_by_msg.get(mid, (0, 0, 0))
        tp += t
        fp += f_p
        fn += f_n
    return f1_from_counts(tp, fp, fn)


def bootstrap_f1_ci(
    msg_ids: list[str],
    counts_by_msg: dict[str, tuple[int, int, int]],
    rounds: int = 1000,
    seed: int = 7,
) -> dict[str, float]:
    """Bootstrap 95% confidence interval (2.5 and 97.5 percentiles) for F1."""
    if not msg_ids:
        return {"low": 0.0, "high": 0.0, "mean": 0.0}

    rng = random.Random(seed)
    scores: list[float] = []
    n = len(msg_ids)
    for _ in range(rounds):
        sampled = rng.choices(msg_ids, k=n)
        scores.append(_sample_f1(sampled, counts_by_msg))

    scores.sort()
    return {
        "low": round(percentile(scores, 2.5), 4),
        "high": round(percentile(scores, 97.5), 4),
        "mean": round(sum(scores) / len(scores), 4),
    }


def paired_bootstrap_diff(
    msg_ids: list[str],
    counts_a: dict[str, tuple[int, int, int]],
    counts_b: dict[str, tuple[int, int, int]],
    rounds: int = 1000,
    seed: int = 7,
) -> dict[str, float]:
    """Paired bootstrap difference (backend_a - backend_b) on identical resamples."""
    if not msg_ids:
        return {"mean_diff": 0.0, "low": 0.0, "high": 0.0}

    rng = random.Random(seed)
    diffs: list[float] = []
    n = len(msg_ids)
    for _ in range(rounds):
        sampled = rng.choices(msg_ids, k=n)
        f1_a = _sample_f1(sampled, counts_a)
        f1_b = _sample_f1(sampled, counts_b)
        diffs.append(f1_a - f1_b)

    diffs.sort()
    return {
        "mean_diff": round(sum(diffs) / len(diffs), 4),
        "low": round(percentile(diffs, 2.5), 4),
        "high": round(percentile(diffs, 97.5), 4),
    }


def _pair_order_key(name: str) -> tuple[int, str]:
    """Sort gemini first so differences read as gemini minus other backends."""
    if name == "gemini":
        return (0, name)
    if name.startswith("gemini"):
        return (1, name)
    return (2, name)


def compute_all_paired_differences(
    msg_ids: list[str],
    backend_counts: dict[str, dict[str, dict[str, tuple[int, int, int]]]],
    rounds: int = 1000,
    seed: int = 7,
) -> list[dict[str, Any]]:
    """Compute paired bootstrap differences for every pair of evaluated backends."""
    ordered = sorted(backend_counts.keys(), key=_pair_order_key)
    results: list[dict[str, Any]] = []
    for i in range(len(ordered)):
        for j in range(i + 1, len(ordered)):
            a, b = ordered[i], ordered[j]
            ext_diff = paired_bootstrap_diff(
                msg_ids,
                backend_counts[a]["extraction"],
                backend_counts[b]["extraction"],
                rounds=rounds,
                seed=seed,
            )
            close_diff = paired_bootstrap_diff(
                msg_ids,
                backend_counts[a]["closing_oracle"],
                backend_counts[b]["closing_oracle"],
                rounds=rounds,
                seed=seed,
            )
            results.append(
                {
                    "pair": f"{a} - {b}",
                    "backend_a": a,
                    "backend_b": b,
                    "extraction_f1": ext_diff,
                    "closing_oracle_f1": close_diff,
                }
            )
    return results
