"""Privacy redaction and name pseudonymization for hosted backends."""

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

NON_PERSON_RECIPIENTS = {"group", "team", "all", "everyone", "guys"}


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


def collect_participant_names(messages: list[Any]) -> list[str]:
    """Collect unique participant names from senders and recipients (excluding group aliases)."""
    names: list[str] = []
    seen: set[str] = set()
    for msg in messages:
        for raw in (msg.sender, *msg.to):
            name = str(raw or "").strip()
            low = name.lower()
            if not name or low in NON_PERSON_RECIPIENTS or low in seen:
                continue
            seen.add(low)
            names.append(name)
    return names


def pseudonymize_names(
    text: str,
    names: list[str] | set[str] | tuple[str, ...],
) -> tuple[str, dict[str, str]]:
    """Replace participant names (whole word, case insensitive) with PERSON_1, PERSON_2, ...

    Returns (pseudonymized_text, placeholder_to_canonical_name_mapping).
    """
    if not text or not names:
        return text, {}

    canonical_by_low: dict[str, str] = {}
    for raw in names:
        clean = str(raw or "").strip()
        if not clean:
            continue
        canonical_by_low.setdefault(clean.lower(), clean)

    if not canonical_by_low:
        return text, {}

    ordered = sorted(canonical_by_low.values(), key=len, reverse=True)
    name_re = re.compile(r"\b(?:" + "|".join(re.escape(n) for n in ordered) + r")\b", re.IGNORECASE)

    placeholder_by_low: dict[str, str] = {}
    mapping: dict[str, str] = {}

    def _sub(match: re.Match[str]) -> str:
        low = match.group(0).lower()
        if low in placeholder_by_low:
            return placeholder_by_low[low]
        placeholder = f"PERSON_{len(placeholder_by_low) + 1}"
        placeholder_by_low[low] = placeholder
        mapping[placeholder] = canonical_by_low[low]
        return placeholder

    return name_re.sub(_sub, text), mapping


def restore_text(text: str, mapping: dict[str, str]) -> str:
    """Restore redacted or pseudonymized placeholders back to their original values."""
    if not text or not mapping:
        return text
    # Sort longest placeholder first so PERSON_10 is restored before PERSON_1.
    pattern = re.compile("|".join(re.escape(k) for k in sorted(mapping, key=len, reverse=True)))
    return pattern.sub(lambda m: mapping[m.group(0)], text)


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
