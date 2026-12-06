"""Unit tests for scripts/try_message.py using a fake backend."""

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _load_try_message():
    path = ROOT / "scripts" / "try_message.py"
    spec = importlib.util.spec_from_file_location("try_message", path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class _FakeBackend:
    name = "fake"
    model = "fake-model"
    is_hosted = False
    redact = False
    pseudonymize = False
    few_shot = False
    decide = False
    participant_names: list[str] = []

    def __init__(self, reply: str):
        self.reply = reply
        self.prompts: list[str] = []

    def complete(self, prompt: str, json_schema=None):
        self.prompts.append(prompt)
        return self.reply, 10, 5, 0.5


def _snapshot_results() -> dict[str, int]:
    results_dir = ROOT / "results"
    if not results_dir.exists():
        return {}
    return {
        str(p.relative_to(results_dir)): p.stat().st_mtime_ns
        for p in sorted(results_dir.rglob("*"))
        if p.is_file()
    }


def test_try_message_resolves_due_and_prints_summary(monkeypatch, capsys):
    mod = _load_try_message()
    reply = json.dumps(
        {
            "promises": [
                {
                    "owner": "Kabir",
                    "counterparty": "Yash",
                    "action": "send the deck",
                    "due_text": "by Friday 5pm",
                    "source_span": "by Friday 5pm deck bhej dunga",
                    "kind": "firm",
                    "confidence": 0.95,
                }
            ]
        }
    )
    fake = _FakeBackend(reply)
    monkeypatch.setattr(mod, "make_backend", lambda spec: fake)

    rc = mod.main(
        [
            "by Friday 5pm deck bhej dunga",
            "--sender",
            "Kabir",
            "--to",
            "Yash",
            "--ts",
            "2026-12-07T10:00:00+05:30",
        ]
    )
    assert rc == 0

    lines = capsys.readouterr().out.strip().splitlines()
    assert lines[0] == reply
    parsed = json.loads("\n".join(lines[1:-1]))
    assert len(parsed) == 1
    assert parsed[0]["owner"] == "Kabir"
    assert parsed[0]["action"] == "send the deck"
    assert parsed[0]["due"] == "2026-12-11T17:00:00+05:30"
    assert lines[-1] == "1 promise(s), 0.50 s, 10 input tokens, 5 output tokens"


def test_try_message_leaves_results_untouched(monkeypatch, capsys):
    mod = _load_try_message()
    fake = _FakeBackend('{"promises": []}')
    monkeypatch.setattr(mod, "make_backend", lambda spec: fake)

    before = _snapshot_results()
    rc = mod.main(["just checking in", "--sender", "Kabir", "--to", "Yash"])
    capsys.readouterr()
    after = _snapshot_results()

    assert rc == 0
    assert after == before


def test_try_message_show_prompt(monkeypatch, capsys):
    mod = _load_try_message()
    reply = '{"promises": []}'
    fake = _FakeBackend(reply)
    monkeypatch.setattr(mod, "make_backend", lambda spec: fake)

    msg_text = "kl shaam tak deck bhej dunga"
    rc = mod.main([msg_text, "--sender", "Kabir", "--to", "Yash", "--show-prompt"])
    assert rc == 0

    out = capsys.readouterr().out
    prompt_part, sep, _ = out.partition(reply)
    assert sep == reply
    assert msg_text in prompt_part
    assert len(fake.prompts) == 1
