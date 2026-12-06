"""Promise closure detection across all conversation sources."""

import json
import re
from typing import Any

from src.backends import Backend
from src.dates import resolve_due
from src.redact import pseudonymize_names, redact_text, restore_obj
from src.schema import Closure, Message, Promise

STOPWORDS = {
    "the", "and", "for", "with", "this", "that", "from", "have", "has", "had",
    "will", "can", "you", "are", "was", "were", "all", "our", "your", "hey",
    "yes", "nahi", "hain", "hai", "kar", "ke", "ka", "ki", "ko", "se", "me",
    "main", "bhi", "aur", "par", "tak", "ho", "gaya", "diya", "abhi", "please",
}

CLOSURE_PROMPT = """You decide whether a new message closes or updates an earlier open promise.

Closure types:
- "kept": evidence the promise is finished (even without the word "done", e.g. "sent!", "attached", "call ho gaya", "pushed", "check your inbox", or a matching attachment).
- "cancelled": the promise is dropped or no longer needed ("scrap that", "no need", "rehne do").
- "moved": the deadline is explicitly shifted or accepted ("push it to Monday", "tomorrow works"). Include "new_due_text".

Do NOT close a promise if the message is only asking a question, chatting, or giving an in-progress update.

Candidate open promises:
{candidates_block}

New message:
id: {msg_id}
source: {source}
timestamp: {ts}
sender: {sender}
to: {to}
attachments: {attachments}
text: {text}

Return ONLY a JSON object with keys "pid", "type", "new_due_text", "confidence" if this message closes or moves one candidate, or null if it closes none.
"""


def _keywords(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    out: set[str] = set()
    for tok in tokens:
        if len(tok) < 3 or tok in STOPWORDS:
            continue
        out.add(tok)
        if len(tok) > 4 and tok.endswith("s"):
            out.add(tok[:-1])
    return out


def shortlist_promises(
    msg: Message,
    open_promises: list[Promise],
    msg_times: dict[str, str],
    max_candidates: int = 5,
) -> list[Promise]:
    """Select up to 5 earlier open promises matching sender, attachment, or keywords."""
    msg_kw = _keywords(msg.text + " " + " ".join(msg.attachments))
    att_kw = _keywords(" ".join(msg.attachments))
    sender_lower = msg.sender.strip().lower()

    scored: list[tuple[int, str, Promise]] = []
    for p in open_promises:
        if p.msg_id == msg.id:
            continue
        p_ts = msg_times.get(p.msg_id, "")
        if p_ts and p_ts > msg.ts:
            continue

        score = 0
        if p.owner.strip().lower() == sender_lower:
            score += 3
        p_kw = _keywords(p.action + " " + p.source_span)
        att_overlap = len(att_kw & p_kw)
        kw_overlap = len(msg_kw & p_kw)
        score += att_overlap * 3 + kw_overlap
        if p.counterparty.strip().lower() == sender_lower and kw_overlap > 0:
            score += 1

        if score > 0:
            scored.append((score, p_ts, p))

    scored.sort(key=lambda item: (-item[0], item[1]))
    return [item[2] for item in scored[:max_candidates]]


# Worked examples for the few-shot ablation, inserted only when backend.few_shot is True.
CLOSURE_FEW_SHOT = """Examples, for one open promise P1 (Kabir will push the hotfix tonight):
Kabir: "hotfix pushed, check kr lo" -> {"pid": "P1", "type": "kept", "new_due_text": null, "confidence": 0.95}
Kabir: "hotfix pe kaam chal raha hai, almost done" -> {"pid": null, "type": null, "new_due_text": null, "confidence": 0.9}
Kabir: "aaj nahi ho payega, kal subah push kr dunga" -> {"pid": "P1", "type": "moved", "new_due_text": "kal subah", "confidence": 0.9}
Tara: "rehne do, hotfix ki zarurat nahi ab" -> {"pid": "P1", "type": "cancelled", "new_due_text": null, "confidence": 0.9}
Tara: "did anyone test the hotfix?" -> {"pid": null, "type": null, "new_due_text": null, "confidence": 0.9}
Most messages close nothing.

"""

# Output shape for backends that support a JSON schema (Ollama). pid and type are null
# when the message closes nothing.
CLOSURE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "pid": {"type": ["string", "null"]},
        "type": {"enum": ["kept", "cancelled", "moved", None]},
        "new_due_text": {"type": ["string", "null"]},
        "confidence": {"type": "number"},
    },
    "required": ["pid", "type", "new_due_text", "confidence"],
}

CLOSURE_RETURN = 'Return ONLY a JSON object with keys "pid", "type", "new_due_text", "confidence" if this message closes or moves one candidate, or null if it closes none.'

# The few-shot local closer closed something on almost every message it checked. This variant
# asks for the message category before the pid, so a promise is named only for kept, cancelled
# or moved. Built by replacing text, so the other prompts stay byte identical.
CLOSE_DECIDE_RETURN = """Answer with a JSON object. First set "category" for the new message:
"kept", "cancelled" or "moved" if it closes or moves one candidate as defined above; otherwise "in_progress", "question", "new_promise" or "other".
Then "pid": the candidate it closes or moves, or null when the category is not kept, cancelled or moved. Then "new_due_text" (the new time phrase for moved, else null) and "confidence"."""

CLOSE_DECIDE_EXAMPLES = """Examples, for one open promise P1 (Kabir will push the hotfix tonight):
Kabir: "hotfix pushed, check kr lo" -> {"category": "kept", "pid": "P1", "new_due_text": null, "confidence": 0.95}
Kabir: "hotfix pe kaam chal raha hai, almost done" -> {"category": "in_progress", "pid": null, "new_due_text": null, "confidence": 0.9}
Kabir: "aaj nahi ho payega, kal subah push kr dunga" -> {"category": "moved", "pid": "P1", "new_due_text": "kal subah", "confidence": 0.9}
Tara: "rehne do, hotfix ki zarurat nahi ab" -> {"category": "cancelled", "pid": "P1", "new_due_text": null, "confidence": 0.9}
Tara: "did anyone test the hotfix?" -> {"category": "question", "pid": null, "new_due_text": null, "confidence": 0.9}
Kabir: "release notes bhi kal tak bhej dunga" -> {"category": "new_promise", "pid": null, "new_due_text": null, "confidence": 0.9}
Most messages close nothing.

"""

CLOSE_DECIDE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "category": {"type": "string", "enum": ["kept", "cancelled", "moved", "in_progress", "question", "new_promise", "other"]},
        "pid": {"type": ["string", "null"]},
        "new_due_text": {"type": ["string", "null"]},
        "confidence": {"type": "number"},
    },
    "required": ["category", "pid", "new_due_text", "confidence"],
}


def _parse_close_decide(raw_text: str) -> dict[str, Any] | None:
    """Parse the category-first closer reply; None unless it is kept, cancelled or moved with a pid."""
    try:
        parsed = json.loads(raw_text.strip() or "{}")
    except json.JSONDecodeError:
        return None
    if not isinstance(parsed, dict):
        return None
    pid = parsed.get("pid")
    if parsed.get("category") not in {"kept", "cancelled", "moved"} or not isinstance(pid, str) or not pid:
        return None
    return {**parsed, "type": parsed["category"]}


def _parse_closure_json(raw_text: str) -> dict[str, Any] | None:
    text = raw_text.strip()
    if not text or text.lower() == "null":
        return None
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence_match:
        text = fence_match.group(1).strip()
    if not text or text.lower() == "null":
        return None

    try:
        parsed = json.loads(text)
    except json.JSONDecodeError:
        obj_match = re.search(r"\{[\s\S]*\}", text)
        if not obj_match:
            return None
        try:
            parsed = json.loads(obj_match.group(0))
        except json.JSONDecodeError:
            return None

    if not isinstance(parsed, dict):
        return None
    if "closure" in parsed and (parsed["closure"] is None or isinstance(parsed["closure"], dict)):
        parsed = parsed["closure"]
    if not isinstance(parsed, dict) or not parsed.get("pid") or not parsed.get("type"):
        return None
    return parsed


class Closer:
    """Finds kept, cancelled, and moved closures across all messages in time order."""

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

    def find_closures(
        self,
        messages: list[Message],
        promises: list[Promise],
    ) -> list[Closure]:
        ordered_msgs = sorted(messages, key=lambda m: (m.ts, m.id))
        msg_times = {m.id: m.ts for m in ordered_msgs}

        promises_by_msg: dict[str, list[Promise]] = {}
        for p in promises:
            promises_by_msg.setdefault(p.msg_id, []).append(p)

        open_promises: list[Promise] = []
        closures: list[Closure] = []

        for msg in ordered_msgs:
            shortlist = shortlist_promises(msg, open_promises, msg_times, max_candidates=5)
            if shortlist:
                closure = self._check_message(msg, shortlist)
                if closure is not None:
                    closures.append(closure)
                    if closure.type in {"kept", "cancelled"}:
                        open_promises = [p for p in open_promises if p.pid != closure.pid]
                    elif closure.type == "moved" and closure.new_due:
                        for p in open_promises:
                            if p.pid == closure.pid:
                                p.due = closure.new_due

            # Add promises created in this message after checking closures for earlier ones
            for new_p in promises_by_msg.get(msg.id, []):
                open_promises.append(new_p)

        return closures

    def _check_message(self, msg: Message, shortlist: list[Promise]) -> Closure | None:
        cand_lines = [
            f"- pid={p.pid} | owner={p.owner} | counterparty={p.counterparty} | "
            f"action={p.action} | due={p.due} | span={p.source_span}"
            for p in shortlist
        ]
        cand_block = "\n".join(cand_lines)
        sender_to_send = msg.sender
        to_to_send = ", ".join(msg.to)
        attachments_to_send = ", ".join(msg.attachments) if msg.attachments else "none"
        text_to_send = msg.text
        mapping: dict[str, str] = {}
        if self.backend.redact or getattr(self.backend, "pseudonymize", False):
            combined = "\n<<SPLIT>>\n".join(
                [cand_block, sender_to_send, to_to_send, attachments_to_send, text_to_send]
            )
            if self.backend.redact:
                combined, pii_map = redact_text(combined)
                mapping.update(pii_map)
            if getattr(self.backend, "pseudonymize", False) and self.participant_names:
                combined, name_map = pseudonymize_names(combined, self.participant_names)
                mapping.update(name_map)
            cand_block, sender_to_send, to_to_send, attachments_to_send, text_to_send = combined.split(
                "\n<<SPLIT>>\n", 4
            )

        prompt = CLOSURE_PROMPT.format(
            candidates_block=cand_block,
            msg_id=msg.id,
            source=msg.source,
            ts=msg.ts,
            sender=sender_to_send,
            to=to_to_send,
            attachments=attachments_to_send,
            text=text_to_send,
        )
        close_decide = getattr(self.backend, "close_decide", False)
        if getattr(self.backend, "few_shot", False):
            examples = CLOSE_DECIDE_EXAMPLES if close_decide else CLOSURE_FEW_SHOT
            prompt = prompt.replace("Candidate open promises:", examples + "Candidate open promises:", 1)
        if close_decide:
            prompt = prompt.replace(CLOSURE_RETURN, CLOSE_DECIDE_RETURN, 1)

        if msg.id in self.cache:
            entry = self.cache[msg.id]
            raw_text = entry["text"]
            in_tok = int(entry.get("input_tokens", 0))
            out_tok = int(entry.get("output_tokens", 0))
            secs = float(entry.get("seconds", 0.0))
        else:
            raw_text, in_tok, out_tok, secs = self.backend.complete(prompt, json_schema=CLOSE_DECIDE_SCHEMA if close_decide else CLOSURE_SCHEMA)
            self.cache[msg.id] = {
                "text": raw_text,
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "seconds": secs,
            }
            if self.after_call:
                self.after_call()

        self.stats[msg.id] = {
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "seconds": secs,
        }

        parsed = _parse_close_decide(raw_text) if close_decide else _parse_closure_json(raw_text)
        if not parsed:
            return None
        if mapping:
            parsed = restore_obj(parsed, mapping)

        pid = str(parsed.get("pid") or "").strip()
        ctype = str(parsed.get("type") or "").strip().lower()
        valid_pids = {p.pid for p in shortlist}
        if pid not in valid_pids or ctype not in {"kept", "cancelled", "moved"}:
            return None

        new_due_text = parsed.get("new_due_text")
        new_due = resolve_due(new_due_text, msg.ts) if (ctype == "moved" and new_due_text) else None
        try:
            confidence = float(parsed.get("confidence", 0.8))
        except (TypeError, ValueError):
            confidence = 0.8

        return Closure(
            msg_id=msg.id,
            pid=pid,
            type=ctype,
            new_due=new_due,
            confidence=confidence,
        )
