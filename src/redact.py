"""Privacy redaction step for hosted backends: redact PII/amounts and restore after."""

import re
from typing import Any

EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(
    r"(?<!\d)(?:\+\d{1,3}[\s-]?)?(?:\d{5}[\s-]?\d{5}|\d{3}[\s-]?\d{3}[\s-]?\d{4}|\d{4}[\s-]?\d{3}[\s-]?\d{3}|\d{10})(?!\d)"
)
AMOUNT_RE = re.compile(
    r"(?:(?:Rs\.?|INR|USD|EUR)\s*|₹|\$)\d[\d,]*(?:\.\d{1,2})?",
    re.IGNORECASE,
)


def redact_text(text: str) -> tuple[str, dict[str, str]]:
    """Replace emails, phone numbers, and monetary amounts with placeholders.

    Returns (redacted_text, placeholder_to_original_mapping).
    """
    mapping: dict[str, str] = {}
    counts = {"EMAIL": 0, "PHONE": 0, "AMOUNT": 0}

    def _replace(kind: str):
        def _sub(match: re.Match[str]) -> str:
            original = match.group(0)
            for placeholder, existing in mapping.items():
                if existing == original:
                    return placeholder
            counts[kind] += 1
            placeholder = f"[{kind}_{counts[kind]}]"
            mapping[placeholder] = original
            return placeholder

        return _sub

    redacted = EMAIL_RE.sub(_replace("EMAIL"), text)
    redacted = PHONE_RE.sub(_replace("PHONE"), redacted)
    redacted = AMOUNT_RE.sub(_replace("AMOUNT"), redacted)
    return redacted, mapping


def restore_text(text: str, mapping: dict[str, str]) -> str:
    """Restore redacted placeholders back to their original values."""
    if not text or not mapping:
        return text
    restored = text
    for placeholder, original in mapping.items():
        restored = restored.replace(placeholder, original)
    return restored


def restore_obj(obj: Any, mapping: dict[str, str]) -> Any:
    """Recursively restore placeholders inside dicts, lists, and strings."""
    if not mapping:
        return obj
    if isinstance(obj, str):
        return restore_text(obj, mapping)
    if isinstance(obj, list):
        return [restore_obj(item, mapping) for item in obj]
    if isinstance(obj, dict):
        return {k: restore_obj(v, mapping) for k, v in obj.items()}
    return obj
