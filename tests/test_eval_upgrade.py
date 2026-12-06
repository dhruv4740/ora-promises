"""Unit tests for the upgraded evaluation pipeline, gate, stats, and backends."""

from run_eval import make_backend
from src.backends import sanitize_ollama_backend_name
from src.evaluate import (
    compute_confidence_thresholds,
    compute_cost_per_1000,
    compute_hard_negatives,
    compute_per_source_metrics,
    evaluate_run,
    match_promises,
)
from src.gate import might_contain_promise
from src.redact import pseudonymize_names, restore_obj, restore_text
from src.schema import Promise
from src.stats import bootstrap_f1_ci, paired_bootstrap_diff


def test_match_without_owner_and_strict_f1():
    gold = [
        Promise(
            pid="P01",
            msg_id="wa_g_006",
            owner="Yash",
            counterparty="group",
            action="send updated pitch deck",
            due="2026-11-30T23:59:00+05:30",
            due_text="tonite",
            source_span="updated pitch deck tonite bhej dunga",
            kind="firm",
        )
    ]
    pred = [
        Promise(
            pid="PRED_001",
            msg_id="wa_g_006",
            owner="Priya",
            counterparty="Team",
            action="send updated pitch deck",
            due="2026-11-30T23:59:00+05:30",
            due_text="tonite",
            source_span="updated pitch deck tonite bhej dunga",
            kind="firm",
            confidence=0.95,
        )
    ]

    matched, fps, fns = match_promises(pred, gold)
    assert len(matched) == 1
    assert len(fps) == 0
    assert len(fns) == 0

    metrics, _ = evaluate_run(
        backend_name="gemini",
        num_messages=1,
        pred_promises=pred,
        gold_promises=gold,
        pred_closures_oracle=[],
        pred_closures_e2e=[],
        gold_closures=[],
        extract_stats={"wa_g_006": {"input_tokens": 100, "output_tokens": 20, "seconds": 0.5}},
    )
    ext = metrics["extraction"]
    assert ext["f1"] == 1.0
    assert ext["strict_f1"] == 0.0
    assert ext["owner_accuracy"] == 0.0
    assert ext["counterparty_accuracy"] == 1.0
    assert ext["due_accuracy"] == 1.0
    assert ext["kind_accuracy"] == 1.0


def test_bootstrap_deterministic_with_seed():
    msg_ids = ["m1", "m2", "m3", "m4", "m5"]
    counts_a = {
        "m1": (1, 0, 0),
        "m2": (0, 1, 0),
        "m3": (0, 0, 1),
        "m4": (1, 0, 0),
        "m5": (0, 0, 0),
    }
    counts_b = {
        "m1": (0, 0, 1),
        "m2": (0, 1, 0),
        "m3": (0, 0, 1),
        "m4": (1, 0, 0),
        "m5": (0, 0, 0),
    }

    ci1 = bootstrap_f1_ci(msg_ids, counts_a, rounds=1000, seed=7)
    ci2 = bootstrap_f1_ci(msg_ids, counts_a, rounds=1000, seed=7)
    assert ci1 == ci2
    assert 0.0 <= ci1["low"] <= ci1["mean"] <= ci1["high"] <= 1.0

    diff1 = paired_bootstrap_diff(msg_ids, counts_a, counts_b, rounds=1000, seed=7)
    diff2 = paired_bootstrap_diff(msg_ids, counts_a, counts_b, rounds=1000, seed=7)
    assert diff1 == diff2
    assert diff1["mean_diff"] > 0.0


def test_gate_flags_and_skips():
    assert might_contain_promise("kal bhej dunga") is True
    assert might_contain_promise("will send by EOD") is True
    assert might_contain_promise("कल सुबह तक कर दूंगा") is True
    assert might_contain_promise("ok 👍") is False


def test_pseudonymize_names_round_trip():
    names = ["Yash", "Priya", "Arjun"]
    sample = "Yash told Priya that Arjun will send the file, and Priya agreed."
    masked, mapping = pseudonymize_names(sample, names)

    assert "Yash" not in masked
    assert "Priya" not in masked
    assert "Arjun" not in masked
    assert "PERSON_1" in masked
    assert "PERSON_2" in masked
    assert "PERSON_3" in masked
    assert restore_text(masked, mapping) == sample
    assert restore_obj([{"owner": "PERSON_1", "counterparty": "PERSON_2"}], mapping) == [
        {"owner": "Yash", "counterparty": "Priya"}
    ]

    # Whole-word and case-insensitive check
    whole_word_masked, _ = pseudonymize_names("Priyanka and priya talked", ["Priya"])
    assert whole_word_masked == "Priyanka and PERSON_1 talked"

    # Longer placeholder must restore before prefix placeholder
    assert restore_text("PERSON_10 and PERSON_1", {"PERSON_1": "Yash", "PERSON_10": "Meera"}) == (
        "Meera and Yash"
    )


def test_ollama_model_name_sanitising():
    assert sanitize_ollama_backend_name("llama3.2:3b") == "ollama_llama3_2_3b"
    backend = make_backend("ollama:llama3.2:3b")
    assert backend.name == "ollama_llama3_2_3b"
    assert backend.model == "llama3.2:3b"
    assert compute_cost_per_1000(backend.name, 10000, 5000, 100) == 0.0


def test_hard_negatives_per_source_and_confidence_thresholds():
    gold = [
        Promise(
            pid="P1",
            msg_id="m1",
            owner="Yash",
            counterparty="Priya",
            action="send deck",
            due=None,
            due_text=None,
            source_span="will send deck",
        )
    ]
    preds = [
        Promise(
            pid="PRED_1",
            msg_id="m1",
            owner="Yash",
            counterparty="Priya",
            action="send deck",
            due=None,
            due_text=None,
            source_span="will send deck",
            confidence=0.8,
        ),
        Promise(
            pid="PRED_2",
            msg_id="m2",
            owner="Arjun",
            counterparty="group",
            action="rewrite backend",
            due=None,
            due_text=None,
            source_span="rewrite backend",
            confidence=0.4,
        ),
    ]
    matched, fps, fns = match_promises(preds, gold)
    per_src = compute_per_source_metrics(
        matched,
        fps,
        fns,
        {"m1": "email", "m2": "whatsapp_group"},
    )
    assert per_src["email"]["f1"] == 1.0
    assert per_src["whatsapp_group"]["fp"] == 1

    hn = compute_hard_negatives(
        preds,
        [{"msg_id": "m2", "category": "sarcasm"}, {"msg_id": "m3"}],
    )
    assert hn["sarcasm"] == {"total": 1, "false_alarms": 1}
    assert hn["other"] == {"total": 1, "false_alarms": 0}

    thresh = compute_confidence_thresholds(preds, gold)
    assert thresh["0.5"]["f1"] == 1.0
    assert thresh["0.7"]["f1"] == 1.0
    assert thresh["0.9"]["f1"] == 0.0


def test_ollama_fewshot_and_think_specs():
    b = make_backend("ollama_fewshot:qwen3.5:2b")
    assert b.name == "ollama_fewshot_qwen3_5_2b"
    assert b.few_shot is True
    assert b.model == "qwen3.5:2b"
    t = make_backend("ollama_think:qwen3.5:2b")
    assert t.name == "ollama_think_qwen3_5_2b"
    assert t.think is True


def test_ollama_think_payload(monkeypatch):
    import requests

    sent = []

    class Resp:
        def raise_for_status(self):
            pass

        def json(self):
            return {"message": {"content": "{}"}, "prompt_eval_count": 1, "eval_count": 1}

    def fake_post(url, json=None, timeout=None):
        sent.append(json)
        return Resp()

    monkeypatch.setattr(requests, "post", fake_post)
    backend = make_backend("ollama")
    backend._thinking = False
    backend.complete("hi")
    assert "think" not in sent[-1]
    backend._thinking = True
    backend.complete("hi")
    assert sent[-1]["think"] is False
    assert sent[-1]["options"] == {"temperature": 0, "num_predict": 512}
    thinker = make_backend("ollama_think:qwen3.5:2b")
    thinker._thinking = True
    thinker.complete("hi")
    assert sent[-1]["think"] is True
    assert sent[-1]["options"]["num_ctx"] == 8192


def test_token_jaccard_devanagari():
    from src.evaluate import token_jaccard

    span = "कल सुबह तक सारा डेक डेटा चेक कर लूँगा"
    assert token_jaccard(span, span + "।") == 1.0
    assert token_jaccard(span, "कल सुबह तक डेटा चेक कर लूँगा") > 0.5
    assert token_jaccard("I will send the deck", "i will SEND the deck!") == 1.0


def test_local_sweep_subset_ids(tmp_path):
    import importlib.util
    from pathlib import Path

    import run_eval as R

    path = Path(__file__).resolve().parent.parent / "scripts" / "local_sweep.py"
    spec = importlib.util.spec_from_file_location("local_sweep", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    ids_file = tmp_path / "ids.txt"
    ids_file.write_text("# comment\nwa_g_006\n\n  em_005  \n", encoding="utf-8")
    assert mod.read_ids(ids_file) == ["wa_g_006", "em_005"]
    known = {m.id for m in R.load_messages(R.DATA_DIR / "messages.jsonl")}
    shipped = mod.read_ids(R.DATA_DIR / "hard_subset_40.txt")
    assert len(shipped) == 40 and len(set(shipped)) == 40 and set(shipped) <= known


def test_ollama_decide_specs():
    b = make_backend("ollama_decide")
    assert b.name == "ollama_decide" and b.few_shot is True and b.decide is True
    d = make_backend("ollama_decide:qwen3.5:2b")
    assert d.name == "ollama_decide_qwen3_5_2b" and d.model == "qwen3.5:2b"
    assert d.few_shot is True and d.decide is True
    assert make_backend("ollama_fewshot").decide is False


def _decide_msg():
    from src.schema import Message

    return Message(
        id="t1", source="whatsapp_dm", thread="t", ts="2026-12-01T10:00:00+05:30",
        sender="Kabir", to=["Tara"], text="kl tak deck bhej dunga",
    )


class _FakeBackend:
    name, is_hosted, redact, pseudonymize, few_shot, decide = "fake", False, False, False, True, True

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def complete(self, prompt, json_schema=None):
        self.calls.append((prompt, json_schema))
        return self.replies.pop(0), 10, 5, 1.0


def test_decide_prompt_only_swaps_examples_and_return_block():
    from src.extractors.llm import (
        DECIDE_EXAMPLES, DECIDE_RETURN, FEW_SHOT_EXAMPLES, RETURN_BLOCK, LLMExtractor,
    )

    fewshot = _FakeBackend([])
    fewshot.decide = False
    base, _ = LLMExtractor(fewshot)._build_prompt(_decide_msg(), [])
    decide, _ = LLMExtractor(_FakeBackend([]))._build_prompt(_decide_msg(), [])
    assert FEW_SHOT_EXAMPLES in base and RETURN_BLOCK in base
    assert FEW_SHOT_EXAMPLES not in decide and RETURN_BLOCK not in decide
    assert decide.replace(DECIDE_EXAMPLES, FEW_SHOT_EXAMPLES).replace(DECIDE_RETURN, RETURN_BLOCK) == base


def test_parse_decide():
    from src.extractors.llm import _parse_decide

    item = {"owner": "Kabir", "action": "send the deck"}
    assert _parse_decide('{"category": "firm", "promises": [{"owner": "Kabir", "action": "send the deck"}]}') == ("firm", [item])
    assert _parse_decide('{"category": "sarcasm", "promises": [{"owner": "Kabir", "action": "x"}]}') == ("sarcasm", [])
    assert _parse_decide("not json") == (None, [])
    assert _parse_decide('{"category": "firm", "promises": "x"}') == ("firm", [])


def test_decide_retries_once_when_category_is_promise_but_list_is_empty():
    from src.extractors.llm import DECIDE_RETRY_SCHEMA, DECIDE_SCHEMA, LLMExtractor

    full = ('{"category": "firm", "promises": [{"source_span": "kl tak deck bhej dunga", "owner": "Kabir", '
            '"counterparty": "Tara", "action": "send the deck", "due_text": "kl tak", "kind": "firm", "confidence": 0.9}]}')
    backend = _FakeBackend(['{"category": "firm", "promises": []}', full])
    cache = {}
    got = LLMExtractor(backend, cache=cache).extract(_decide_msg(), [])
    assert [c[1] for c in backend.calls] == [DECIDE_SCHEMA, DECIDE_RETRY_SCHEMA]
    assert len(got) == 1 and got[0].owner == "Kabir" and got[0].due_text == "kl tak"
    assert cache["t1"]["first_text"] == '{"category": "firm", "promises": []}'
    assert (cache["t1"]["input_tokens"], cache["t1"]["output_tokens"], cache["t1"]["seconds"]) == (20, 10, 2.0)
    no_retry = _FakeBackend(['{"category": "request", "promises": []}'])
    assert LLMExtractor(no_retry).extract(_decide_msg(), []) == [] and len(no_retry.calls) == 1


def test_make_backend_ollama_decide_close():
    b = make_backend("ollama_decide_close")
    assert b.name == "ollama_decide_close"
    assert b.few_shot and b.decide and b.close_decide
    assert make_backend("ollama_decide").close_decide is False


def test_closure_return_is_last_instruction_once():
    from src.closer import CLOSURE_PROMPT, CLOSURE_RETURN

    assert CLOSURE_PROMPT.count(CLOSURE_RETURN) == 1


def _close_setup(close_decide, replies):
    from src.schema import Promise

    backend = _FakeBackend(replies)
    backend.decide = False
    backend.close_decide = close_decide
    promise = Promise(
        pid="P1", msg_id="m0", owner="Kabir", counterparty="Tara", action="send the deck",
        due=None, due_text=None, source_span="deck bhej dunga",
    )
    msg = _decide_msg()
    msg.id = "c1"
    msg.text = "deck bhej diya"
    return backend, promise, msg


def test_close_decide_prompt_only_swaps_examples_and_return_block():
    from src.closer import (
        CLOSE_DECIDE_EXAMPLES, CLOSE_DECIDE_RETURN, CLOSE_DECIDE_SCHEMA, CLOSURE_FEW_SHOT,
        CLOSURE_RETURN, CLOSURE_SCHEMA, Closer,
    )

    base_b, p, msg = _close_setup(False, ["null"])
    dec_b, _, _ = _close_setup(True, ["{}"])
    Closer(base_b)._check_message(msg, [p])
    Closer(dec_b)._check_message(msg, [p])
    base, base_schema = base_b.calls[0]
    dec, dec_schema = dec_b.calls[0]
    assert CLOSE_DECIDE_EXAMPLES in dec and CLOSE_DECIDE_RETURN in dec
    assert dec.replace(CLOSE_DECIDE_EXAMPLES, CLOSURE_FEW_SHOT).replace(CLOSE_DECIDE_RETURN, CLOSURE_RETURN) == base
    assert base_schema is CLOSURE_SCHEMA and dec_schema is CLOSE_DECIDE_SCHEMA


def test_parse_close_decide():
    from src.closer import _parse_close_decide

    got = _parse_close_decide('{"category": "kept", "pid": "P1", "new_due_text": null, "confidence": 0.9}')
    assert got["type"] == "kept" and got["pid"] == "P1"
    assert _parse_close_decide('{"category": "in_progress", "pid": "P1", "new_due_text": null, "confidence": 0.9}') is None
    assert _parse_close_decide('{"category": "moved", "pid": null, "new_due_text": null, "confidence": 0.9}') is None
    assert _parse_close_decide("not json") is None


def test_close_decide_closer_end_to_end():
    from src.closer import Closer

    backend, p, msg = _close_setup(
        True, ['{"category": "question", "pid": "P1", "new_due_text": null, "confidence": 0.9}']
    )
    assert Closer(backend)._check_message(msg, [p]) is None
    backend, p, msg = _close_setup(
        True, ['{"category": "moved", "pid": "P1", "new_due_text": "kal", "confidence": 0.9}']
    )
    got = Closer(backend)._check_message(msg, [p])
    assert got is not None and got.pid == "P1" and got.type == "moved"
