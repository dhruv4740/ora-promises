"""Shared LLM promise extractor for local and hosted backends."""

import json
import re
from typing import Any

from src.backends import Backend
from src.dates import resolve_due
from src.extractors.base import Extractor
from src.redact import pseudonymize_names, redact_text, restore_obj
from src.schema import Message, Promise

EXTRACTION_PROMPT = """You extract commitments (promises) from workplace messages in English or Hinglish.

A promise exists ONLY when a speaker commits a specific person (themselves or a named colleague) to a future action.
Rules:
- "firm": clear commitment ("I will send it tonight", "kal bhej dunga").
- "tentative": hedged commitment ("I'll try", "shayad kal", "let me see if I can"). Include these with kind="tentative".
- "delegated": speaker commits another named person ("Rohan will send it", "main Neha se bolta hoon"). Set owner to the person who will do the task.
- NOT promises (return empty list []):
  * Unassigned wishes ("someone should fix this")
  * Questions or requests ("can you send it?", "please share")
  * Sarcasm or jokes ("haan haan, I'll rewrite the whole backend before lunch 🙄")
  * Past status updates ("fixed it yesterday", "sent!")
- A message can have 0, 1, or 2+ promises.
- "source_span" MUST be an exact substring from the target message text.
- "due_text" MUST be the time phrase from the message (e.g. "tonight", "kal 11am", "by EOD", "in 2 hours", "next Monday"), or null if none.

Return ONLY a JSON array of objects with keys:
"owner", "counterparty", "action", "due_text", "source_span", "kind", "confidence"
Return [] if there is no promise.

Thread history (oldest to newest):
{history_block}

Target message:
id: {msg_id}
source: {source}
timestamp: {ts}
sender: {sender}
to: {to}
attachments: {attachments}
text: {text}
"""


# Worked examples for the few-shot ablation. Inserted before the thread history only when
# backend.few_shot is True, so the zero-shot prompt stays exactly as measured.
# Names and topics here do not appear anywhere in the dataset.
FEW_SHOT_EXAMPLES = """Examples (sender: target message -> output):
Kabir: "I'll push the hotfix tonight" -> [{"owner": "Kabir", "counterparty": "group", "action": "push the hotfix", "due_text": "tonight", "source_span": "I'll push the hotfix tonight", "kind": "firm", "confidence": 0.95}]
Ananya to Tara: "kl subah tak invoice bhej dungi" -> [{"owner": "Ananya", "counterparty": "Tara", "action": "send the invoice", "due_text": "kl subah tak", "source_span": "kl subah tak invoice bhej dungi", "kind": "firm", "confidence": 0.9}]
Tara: "main Ishaan ko bolti hu, woh logs check kr lega" -> [{"owner": "Ishaan", "counterparty": "group", "action": "check the logs", "due_text": null, "source_span": "woh logs check kr lega", "kind": "delegated", "confidence": 0.85}]
Ishaan: "try karta hu aaj raat tak, pakka nahi" -> [{"owner": "Ishaan", "counterparty": "group", "action": "try to finish it", "due_text": "aaj raat tak", "source_span": "try karta hu aaj raat tak", "kind": "tentative", "confidence": 0.7}]
Kabir: "someone should update the wiki" -> []
Ananya: "contract kal hi bhej diya tha" -> []
Tara: "can you share the logs?" -> []
Ishaan: "haan bilkul, poora app ek raat mein rewrite kar dunga, aur kuch?" -> []

"""

# Output shape for backends that support a JSON schema (Ollama). Same keys as the prompt.
EXTRACTION_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "promises": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "owner": {"type": "string"},
                    "counterparty": {"type": "string"},
                    "action": {"type": "string"},
                    "due_text": {"type": ["string", "null"]},
                    "source_span": {"type": "string"},
                    "kind": {"type": "string", "enum": ["firm", "tentative", "delegated"]},
                    "confidence": {"type": "number"},
                },
                "required": [
                    "owner", "counterparty", "action", "due_text", "source_span", "kind", "confidence",
                ],
            },
        }
    },
    "required": ["promises"],
}


# "Decide first" variant for small local models (ollama_decide specs). With the array schema
# above, every promise the local models missed was an empty answer, so this variant asks for the
# message's category before the list. It is built by replacing text in the shared prompt, so the
# zero shot and few shot prompts stay byte identical to the measured runs.
RETURN_BLOCK = """Return ONLY a JSON array of objects with keys:
"owner", "counterparty", "action", "due_text", "source_span", "kind", "confidence"
Return [] if there is no promise."""
DECIDE_RETURN = """Answer with a JSON object. First set "category" for the target message:
"firm", "tentative" or "delegated" if it contains a promise as defined above; otherwise "request", "sarcasm", "someone_should", "past_update" or "no_commitment".
Then "promises": one object per promise (keys "source_span", "owner", "counterparty", "action", "due_text", "kind", "confidence"), or [] when the category is not firm, tentative or delegated."""
DECIDE_EXAMPLES = """Examples (sender: target message -> output):
Kabir: "I'll push the hotfix tonight" -> {"category": "firm", "promises": [{"source_span": "I'll push the hotfix tonight", "owner": "Kabir", "counterparty": "group", "action": "push the hotfix", "due_text": "tonight", "kind": "firm", "confidence": 0.95}]}
Ananya to Tara: "kl subah tak invoice bhej dungi" -> {"category": "firm", "promises": [{"source_span": "kl subah tak invoice bhej dungi", "owner": "Ananya", "counterparty": "Tara", "action": "send the invoice", "due_text": "kl subah tak", "kind": "firm", "confidence": 0.9}]}
Tara: "main Ishaan ko bolti hu, woh logs check kr lega" -> {"category": "delegated", "promises": [{"source_span": "woh logs check kr lega", "owner": "Ishaan", "counterparty": "group", "action": "check the logs", "due_text": null, "kind": "delegated", "confidence": 0.85}]}
Ishaan: "try karta hu aaj raat tak, pakka nahi" -> {"category": "tentative", "promises": [{"source_span": "try karta hu aaj raat tak", "owner": "Ishaan", "counterparty": "group", "action": "try to finish it", "due_text": "aaj raat tak", "kind": "tentative", "confidence": 0.7}]}
Kabir: "someone should update the wiki" -> {"category": "someone_should", "promises": []}
Ananya: "contract kal hi bhej diya tha" -> {"category": "past_update", "promises": []}
Tara: "can you share the logs?" -> {"category": "request", "promises": []}
Ishaan: "haan bilkul, poora app ek raat mein rewrite kar dunga, aur kuch?" -> {"category": "sarcasm", "promises": []}

"""
POSITIVE_CATEGORIES = ["firm", "tentative", "delegated"]
_DECIDE_ITEM: dict[str, Any] = {
    "type": "object",
    "properties": {
        "source_span": {"type": "string"},
        "owner": {"type": "string"},
        "counterparty": {"type": "string"},
        "action": {"type": "string"},
        "due_text": {"type": ["string", "null"]},
        "kind": {"type": "string", "enum": POSITIVE_CATEGORIES},
        "confidence": {"type": "number"},
    },
    "required": ["source_span", "owner", "counterparty", "action", "due_text", "kind", "confidence"],
}
DECIDE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "category": {
            "type": "string",
            "enum": POSITIVE_CATEGORIES + ["request", "sarcasm", "someone_should", "past_update", "no_commitment"],
        },
        "promises": {"type": "array", "items": _DECIDE_ITEM},
    },
    "required": ["category", "promises"],
}
# Asked once more when the category says promise but the list came back empty.
DECIDE_RETRY_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "category": {"type": "string", "enum": POSITIVE_CATEGORIES},
        "promises": {"type": "array", "items": _DECIDE_ITEM, "minItems": 1},
    },
    "required": ["category", "promises"],
}


def _parse_decide(raw_text: str) -> tuple[str | None, list[dict[str, Any]]]:
    """Return (category, promise dicts); the list is empty unless the category is a promise kind."""
    try:
        parsed = json.loads(raw_text.strip() or "{}")
    except json.JSONDecodeError:
        return None, []
    if not isinstance(parsed, dict):
        return None, []
    category = parsed.get("category")
    items = parsed.get("promises")
    if category not in POSITIVE_CATEGORIES or not isinstance(items, list):
        return category if isinstance(category, str) else None, []
    return category, [item for item in items if isinstance(item, dict)]


def _parse_json_list(raw_text: str) -> list[dict[str, Any]]:
    """Parse model output into a list of promise dicts, tolerating wrappers or code fences."""
    text = raw_text.strip()
    if not text:
        return []
    # Strip optional markdown code fences
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence_match:
        text = fence_match.group(1).strip()

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        # Fallback: extract first JSON array or object substring
        arr_match = re.search(r"\[[\s\S]*\]", text)
        if not arr_match:
            return []
        try:
            parsed = json.loads(arr_match.group(0))
        except json.JSONDecodeError:
            return []

    if isinstance(parsed, list):
        return [item for item in parsed if isinstance(item, dict)]
    if isinstance(parsed, dict):
        for key in ("promises", "items", "results", "data"):
            val = parsed.get(key)
            if isinstance(val, list):
                return [item for item in val if isinstance(item, dict)]
        if "action" in parsed and "owner" in parsed:
            return [parsed]
    return []


class LLMExtractor(Extractor):
    """Calls a Backend with one shared prompt, parses JSON, and resolves due dates."""

    def __init__(
        self,
        backend: Backend,
        cache: dict[str, dict[str, Any]] | None = None,
        participant_names: list[str] | None = None,
    ):
        self.backend = backend
        self.cache = cache if cache is not None else {}
        self.participant_names = (
            list(participant_names)
            if participant_names is not None
            else list(getattr(backend, "participant_names", []))
        )
        # Called after every live model call so a killed run keeps its progress.
        self.after_call = None
        self.stats: dict[str, dict[str, Any]] = {}
        self._counter = 0

    def _next_pid(self) -> str:
        self._counter += 1
        return f"PRED_{self._counter:03d}"

    def _build_prompt(self, msg: Message, history: list[Message]) -> tuple[str, dict[str, str]]:
        recent = history[-6:]
        if recent:
            history_lines = [
                f"[{m.ts}] {m.sender} -> {', '.join(m.to)}: {m.text}"
                for m in recent
            ]
            history_block = "\n".join(history_lines)
        else:
            history_block = "(no earlier messages)"

        sender_to_send = msg.sender
        to_to_send = ", ".join(msg.to)
        attachments_to_send = ", ".join(msg.attachments) if msg.attachments else "none"
        text_to_send = msg.text
        mapping: dict[str, str] = {}
        if self.backend.redact or getattr(self.backend, "pseudonymize", False):
            combined = "\n<<SPLIT>>\n".join(
                [history_block, sender_to_send, to_to_send, attachments_to_send, text_to_send]
            )
            if self.backend.redact:
                combined, pii_map = redact_text(combined)
                mapping.update(pii_map)
            if getattr(self.backend, "pseudonymize", False) and self.participant_names:
                combined, name_map = pseudonymize_names(combined, self.participant_names)
                mapping.update(name_map)
            history_block, sender_to_send, to_to_send, attachments_to_send, text_to_send = combined.split(
                "\n<<SPLIT>>\n", 4
            )

        prompt = EXTRACTION_PROMPT.format(
            history_block=history_block,
            msg_id=msg.id,
            source=msg.source,
            ts=msg.ts,
            sender=sender_to_send,
            to=to_to_send,
            attachments=attachments_to_send,
            text=text_to_send,
        )
        if getattr(self.backend, "few_shot", False):
            prompt = prompt.replace("Thread history (oldest to newest):", FEW_SHOT_EXAMPLES + "Thread history (oldest to newest):", 1)
        if getattr(self.backend, "decide", False):
            prompt = prompt.replace(FEW_SHOT_EXAMPLES, DECIDE_EXAMPLES, 1).replace(RETURN_BLOCK, DECIDE_RETURN, 1)
        return prompt, mapping

    def _complete_decide(self, prompt: str) -> tuple[str, int, int, float, str | None]:
        """Category first call, plus one retry when the category is a promise but the list is empty."""
        raw_text, in_tok, out_tok, secs = self.backend.complete(prompt, json_schema=DECIDE_SCHEMA)
        category, items = _parse_decide(raw_text)
        if category in POSITIVE_CATEGORIES and not items:
            first = raw_text
            raw_text, in2, out2, secs2 = self.backend.complete(prompt, json_schema=DECIDE_RETRY_SCHEMA)
            return raw_text, in_tok + in2, out_tok + out2, secs + secs2, first
        return raw_text, in_tok, out_tok, secs, None

    def extract(self, msg: Message, history: list[Message]) -> list[Promise]:
        prompt, mapping = self._build_prompt(msg, history)
        decide = getattr(self.backend, "decide", False)

        if msg.id in self.cache:
            entry = self.cache[msg.id]
            raw_text = entry["text"]
            in_tok = int(entry.get("input_tokens", 0))
            out_tok = int(entry.get("output_tokens", 0))
            secs = float(entry.get("seconds", 0.0))
        else:
            first_text = None
            if decide:
                raw_text, in_tok, out_tok, secs, first_text = self._complete_decide(prompt)
            else:
                raw_text, in_tok, out_tok, secs = self.backend.complete(prompt, json_schema=EXTRACTION_SCHEMA)
            self.cache[msg.id] = {
                "text": raw_text,
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "seconds": secs,
            }
            if first_text is not None:
                self.cache[msg.id]["first_text"] = first_text
            if self.after_call:
                self.after_call()

        self.stats[msg.id] = {
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "seconds": secs,
        }

        items = _parse_decide(raw_text)[1] if decide else _parse_json_list(raw_text)
        if mapping:
            items = restore_obj(items, mapping)

        promises: list[Promise] = []
        for item in items:
            owner = str(item.get("owner") or "").strip()
            action = str(item.get("action") or "").strip()
            if not owner or not action:
                continue
            due_text = item.get("due_text")
            if isinstance(due_text, str):
                due_text = due_text.strip() or None
            else:
                due_text = None
            due_iso = resolve_due(due_text, msg.ts)
            kind = str(item.get("kind") or "firm").strip().lower()
            if kind not in {"firm", "tentative", "delegated"}:
                kind = "firm"
            try:
                confidence = float(item.get("confidence", 0.8))
            except (TypeError, ValueError):
                confidence = 0.8

            promises.append(
                Promise(
                    pid=self._next_pid(),
                    msg_id=msg.id,
                    owner=owner,
                    counterparty=str(item.get("counterparty") or "group").strip(),
                    action=action,
                    due=due_iso,
                    due_text=due_text,
                    source_span=str(item.get("source_span") or "").strip(),
                    kind=kind,
                    confidence=confidence,
                )
            )
        return promises
