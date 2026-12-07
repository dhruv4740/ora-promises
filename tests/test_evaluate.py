"""Unit tests for evaluation, redaction, and dataset integrity."""

import json
from datetime import datetime
from pathlib import Path

from src.dates import resolve_due
from src.evaluate import dues_match, evaluate_closures, evaluate_run, match_promises
from src.redact import redact_text, restore_obj, restore_text
from src.schema import Closure, Promise

ROOT = Path(__file__).resolve().parent.parent


def test_match_promises_greedy_one_to_one():
    gold = [
        Promise(
            pid="P09",
            msg_id="wa_g_026",
            owner="Rohan",
            counterparty="Yash",
            action="draft the investor metrics sheet",
            due="2026-12-04T23:59:00+05:30",
            due_text="by Friday",
            source_span="I'll draft the investor metrics sheet by Friday",
        ),
        Promise(
            pid="P10",
            msg_id="wa_g_026",
            owner="Priya",
            counterparty="Rohan",
            action="review the investor numbers",
            due="2026-12-04T18:00:00+05:30",
            due_text="by EOW",
            source_span="Priya will review the numbers by EOW",
            kind="delegated",
        ),
    ]
    pred = [
        Promise(
            pid="PRED_1",
            msg_id="wa_g_026",
            owner="rohan",
            counterparty="Yash",
            action="draft investor metrics sheet",
            due="2026-12-04T23:59:00+05:30",
            due_text="by Friday",
            source_span="I'll draft the investor metrics sheet by Friday",
        ),
        Promise(
            pid="PRED_2",
            msg_id="wa_g_026",
            owner="Rohan",
            counterparty="Yash",
            action="draft the investor metrics sheet",
            due="2026-12-04T23:59:00+05:30",
            due_text="by Friday",
            source_span="draft the investor metrics sheet",
        ),
    ]
    matched, fps, fns = match_promises(pred, gold)
    assert len(matched) == 1
    assert matched[0][1].pid == "P09"
    assert len(fps) == 1
    assert len(fns) == 1
    assert fns[0].pid == "P10"


def test_match_threshold_parameter():
    gold = [
        Promise(
            pid="P01",
            msg_id="wa_g_004",
            owner="Yash",
            counterparty="Priya",
            action="deliver something else",
            due=None,
            due_text=None,
            source_span="send the updated deck tonight",
        )
    ]
    pred = [
        Promise(
            pid="PRED_1",
            msg_id="wa_g_004",
            owner="Yash",
            counterparty="Priya",
            action="unrelated task description",
            due=None,
            due_text=None,
            source_span="send the updated deck tomorrow morning",
        )
    ]
    matched_default, fps_default, fns_default = match_promises(pred, gold)
    assert len(matched_default) == 1
    assert 0.5 < matched_default[0][2] < 0.6
    assert fps_default == []
    assert fns_default == []

    matched_high, fps_high, fns_high = match_promises(pred, gold, threshold=0.6)
    assert matched_high == []
    assert len(fps_high) == 1
    assert len(fns_high) == 1


def test_dues_match_within_one_hour_and_nulls():
    assert dues_match(None, None) is True
    assert dues_match(None, "2026-11-30T18:00:00+05:30") is False
    assert dues_match("2026-11-30T18:00:00+05:30", "2026-11-30T18:45:00+05:30") is True
    assert dues_match("2026-11-30T18:00:00+05:30", "2026-11-30T20:00:00+05:30") is False


def test_evaluate_closures_oracle_and_e2e():
    gold_closures = [
        Closure(msg_id="em_002", pid="P01", type="kept"),
        Closure(msg_id="wa_g_015", pid="P05", type="cancelled"),
    ]
    oracle_res = evaluate_closures(
        [Closure(msg_id="em_002", pid="P01", type="kept")],
        gold_closures,
        pred_to_gold_pid=None,
    )
    assert oracle_res["precision"] == 1.0
    assert oracle_res["recall"] == 0.5

    e2e_res = evaluate_closures(
        [
            Closure(msg_id="em_002", pid="PRED_1", type="kept"),
            Closure(msg_id="wa_g_015", pid="PRED_UNMATCHED", type="cancelled"),
        ],
        gold_closures,
        pred_to_gold_pid={"PRED_1": "P01"},
    )
    assert e2e_res["tp"] == 1
    assert e2e_res["fp"] == 1
    assert e2e_res["fn"] == 1


def test_evaluate_run_outputs_metrics_and_errors():
    gold = [
        Promise(
            pid="P01",
            msg_id="wa_g_004",
            owner="Yash",
            counterparty="Priya",
            action="send the updated pitch deck",
            due="2026-11-30T23:59:00+05:30",
            due_text="tonight",
            source_span="I'll send the updated pitch deck tonight",
        )
    ]
    pred = [
        Promise(
            pid="PRED_1",
            msg_id="wa_g_004",
            owner="Yash",
            counterparty="Priya",
            action="send the updated pitch deck",
            due="2026-11-30T18:00:00+05:30",
            due_text="by EOD",
            source_span="I'll send the updated pitch deck tonight",
        )
    ]
    metrics, errors = evaluate_run(
        backend_name="gemini",
        num_messages=10,
        pred_promises=pred,
        gold_promises=gold,
        pred_closures_oracle=[],
        pred_closures_e2e=[],
        gold_closures=[],
        extract_stats={"wa_g_004": {"input_tokens": 500, "output_tokens": 100, "seconds": 0.5}},
    )
    assert metrics["extraction"]["f1"] == 1.0
    assert metrics["extraction"]["due_accuracy"] == 0.0
    assert len(errors["wrong_dates"]) == 1


def test_redact_and_restore():
    sample = (
        "Contact meera@finbridge-demo.example or +91-98765-43210 on 2026-12-03 "
        "for Rs 45,000 and ₹1,20,000."
    )
    redacted, mapping = redact_text(sample)
    assert "meera@finbridge-demo.example" not in redacted
    assert "+91-98765-43210" not in redacted
    assert "Rs 45,000" not in redacted
    assert "₹1,20,000" not in redacted
    assert "2026-12-03" in redacted
    assert restore_text(redacted, mapping) == sample
    assert restore_obj([{"span": redacted}], mapping) == [{"span": sample}]


def test_dataset_and_labels_integrity():
    msgs_path = ROOT / "data" / "messages.jsonl"
    labels_path = ROOT / "data" / "labels.json"

    messages = [json.loads(line) for line in msgs_path.read_text(encoding="utf-8").splitlines() if line.strip()]
    assert len(messages) >= 240

    msg_by_id = {m["id"]: m for m in messages}
    assert len(msg_by_id) == len(messages)

    sources = {m["source"] for m in messages}
    assert sources == {"whatsapp_group", "whatsapp_dm", "email", "call"}

    call_msgs = [m for m in messages if m["source"] == "call"]
    assert len(call_msgs) >= 55
    call_start = datetime.fromisoformat(call_msgs[0]["ts"])
    call_end = datetime.fromisoformat(call_msgs[-1]["ts"])
    assert (call_end - call_start).total_seconds() >= 360

    labels = json.loads(labels_path.read_text(encoding="utf-8"))
    promises = labels["promises"]
    closures = labels["closures"]
    assert len(promises) >= 90  # v2.1: 94 promises after the extension

    prom_by_pid = {p["pid"]: p for p in promises}
    for p in promises:
        msg = msg_by_id[p["msg_id"]]
        assert p["source_span"] in msg["text"], f"{p['pid']} span missing from {p['msg_id']}"
        assert resolve_due(p["due_text"], msg["ts"]) == p["due"], f"{p['pid']} due mismatch"

    cross_source = 0
    for c in closures:
        close_msg = msg_by_id[c["msg_id"]]
        orig_msg = msg_by_id[prom_by_pid[c["pid"]]["msg_id"]]
        if close_msg["source"] != orig_msg["source"]:
            cross_source += 1
    assert cross_source >= 12
