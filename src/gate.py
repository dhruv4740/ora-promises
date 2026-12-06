"""Recall-oriented local keyword gate and privacy cascade simulation."""

import re
from typing import Any

from src.evaluate import _prf, compute_cost_per_1000, match_promises
from src.schema import Message, Promise

# English and romanized Hinglish commitment cues (case-insensitive).
ROMAN_GATE_RE = re.compile(
    r"(?:"
    r"\bwill\b"
    r"|(?:[a-z]+)?'ll\b"
    r"|\bill\b"
    r"|\bshall\b"
    r"|\bgoing\s+to\b"
    r"|\bon\s+it\b"
    r"|\bnoted\b"
    r"|\bsure\b"
    r"|\b[a-z]*(?:unga|ungi|enge|ega|egi)\b"
    r"|\b(?:dunga|dungi|lunga|lungi)\b"
    r"|\b(?:deta|deti|karta|karti)\s+(?:hu|hun|hoon)\b"
    r"|\bbhejt[ai]\b"
    r"|\bho\s+jayega\b"
    r"|\bpakka\b"
    r"|\btry\b"
    r"|\bkoshish\b"
    r"|\bdekh\b"
    r"|\b(?:tak|tk)\b"
    r"|\bby\b"
    r"|\beod\b"
    r"|\b(?:kal|kl)\b"
    r"|\bparso\b"
    r"|\btomorrow\b"
    r"|\btmrw\b"
    r"|\btonight\b"
    r"|\btonite\b"
    r"|\b(?:aaj|aj)\b"
    r")",
    re.IGNORECASE,
)

# Devanagari commitment cues (supports both anusvara and candrabindu spellings).
DEVANAGARI_GATE_RE = re.compile(
    r"(?:^|[\s,.;!?।])"
    r"(?:दूंगा|दूंगी|दूँगा|दूँगी|करूंगा|करूंगी|करूँगा|करूँगी|लूंगा|लूंगी|लूँगा|लूँगी|तक|कल|आज|परसों)"
    r"(?=$|[\s,.;!?।])"
)


def might_contain_promise(text: str) -> bool:
    """Return True if text contains any English, Hinglish, or Devanagari commitment cue."""
    if not text:
        return False
    return bool(ROMAN_GATE_RE.search(text) or DEVANAGARI_GATE_RE.search(text))


def simulate_privacy_cascade(
    messages: list[Message],
    gold_promises: list[Promise],
    gemini_pred_promises: list[Promise],
    gemini_extract_stats: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Simulate a local-gate + cloud-Gemini cascade using cached Gemini predictions."""
    flagged_ids = {m.id for m in messages if might_contain_promise(m.text)}
    gold_msg_ids = {g.msg_id for g in gold_promises}

    gate_hits = sum(1 for mid in gold_msg_ids if mid in flagged_ids)
    gate_recall = gate_hits / len(gold_msg_ids) if gold_msg_ids else 0.0
    cloud_share = len(flagged_ids) / len(messages) if messages else 0.0

    # A flagged message is sent with up to 6 earlier messages of its thread as context,
    # so those leave the device too. Count every message that is sent at least once.
    exposed_ids: set[str] = set()
    earlier_by_thread: dict[str, list[str]] = {}
    for m in sorted(messages, key=lambda x: (x.ts, x.id)):
        earlier = earlier_by_thread.setdefault(m.thread, [])
        if m.id in flagged_ids:
            exposed_ids.add(m.id)
            exposed_ids.update(earlier[-6:])
        earlier.append(m.id)
    exposed_share = len(exposed_ids) / len(messages) if messages else 0.0

    cascade_preds = [p for p in gemini_pred_promises if p.msg_id in flagged_ids]
    matched, fps, fns = match_promises(cascade_preds, gold_promises)
    p, r, f1 = _prf(len(matched), len(fps), len(fns))

    flagged_in = sum(
        int(gemini_extract_stats[mid].get("input_tokens", 0))
        for mid in flagged_ids
        if mid in gemini_extract_stats
    )
    flagged_out = sum(
        int(gemini_extract_stats[mid].get("output_tokens", 0))
        for mid in flagged_ids
        if mid in gemini_extract_stats
    )
    cascade_cost_1k = compute_cost_per_1000("gemini", flagged_in, flagged_out, len(messages))

    return {
        "total_messages": len(messages),
        "flagged_messages": len(flagged_ids),
        "cloud_share": round(cloud_share, 4),
        "exposed_messages": len(exposed_ids),
        "exposed_share": round(exposed_share, 4),
        "gate_hits_on_gold_msgs": gate_hits,
        "gold_promise_msgs": len(gold_msg_ids),
        "gate_recall": round(gate_recall, 4),
        "precision": round(p, 4),
        "recall": round(r, 4),
        "f1": round(f1, 4),
        "tp": len(matched),
        "fp": len(fps),
        "fn": len(fns),
        "input_tokens": flagged_in,
        "output_tokens": flagged_out,
        "usd_per_1000_msgs": cascade_cost_1k,
    }
