"""Core dataclasses for messages, promises, and closures."""

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Message:
    id: str
    source: str
    thread: str
    ts: str
    sender: str
    to: list[str]
    text: str
    attachments: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Message":
        return cls(
            id=data["id"],
            source=data["source"],
            thread=data["thread"],
            ts=data["ts"],
            sender=data["sender"],
            to=list(data.get("to", [])),
            text=data["text"],
            attachments=list(data.get("attachments", [])),
        )


@dataclass
class Promise:
    pid: str
    msg_id: str
    owner: str
    counterparty: str
    action: str
    due: str | None
    due_text: str | None
    source_span: str
    kind: str = "firm"
    confidence: float = 1.0
    final_status: str = "open"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Promise":
        return cls(
            pid=data.get("pid", ""),
            msg_id=data["msg_id"],
            owner=data["owner"],
            counterparty=data.get("counterparty", "group"),
            action=data["action"],
            due=data.get("due"),
            due_text=data.get("due_text"),
            source_span=data.get("source_span", ""),
            kind=data.get("kind", "firm"),
            confidence=float(data.get("confidence", 1.0)),
            final_status=data.get("final_status", "open"),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Closure:
    msg_id: str
    pid: str
    type: str
    new_due: str | None = None
    confidence: float = 1.0

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Closure":
        return cls(
            msg_id=data["msg_id"],
            pid=data["pid"],
            type=data["type"],
            new_due=data.get("new_due"),
            confidence=float(data.get("confidence", 1.0)),
        )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
