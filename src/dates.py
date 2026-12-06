"""Deterministic relative date resolution in IST (+05:30)."""

import calendar
import re
from datetime import datetime, time, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))

WEEKDAYS = {
    "monday": 0,
    "mon": 0,
    "tuesday": 1,
    "tue": 1,
    "tues": 1,
    "wednesday": 2,
    "wed": 2,
    "thursday": 3,
    "thu": 3,
    "thur": 3,
    "thurs": 3,
    "friday": 4,
    "fri": 4,
    "saturday": 5,
    "sat": 5,
    "sunday": 6,
    "sun": 6,
}


def _parse_message_time(message_time: str | datetime) -> datetime:
    if isinstance(message_time, datetime):
        dt = message_time
    else:
        dt = datetime.fromisoformat(message_time)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=IST)
    return dt


def _extract_clock_time(text: str) -> tuple[time | None, str]:
    """Extract an explicit clock time (e.g. '5pm', '3:30pm', '17:00') and return (time, remaining_text)."""
    # 12-hour format with am/pm
    m12 = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", text)
    if m12:
        hour = int(m12.group(1))
        minute = int(m12.group(2) or 0)
        ampm = m12.group(3)
        if 1 <= hour <= 12 and 0 <= minute <= 59:
            if ampm == "pm" and hour != 12:
                hour += 12
            elif ampm == "am" and hour == 12:
                hour = 0
            cleaned = (text[: m12.start()] + " " + text[m12.end() :]).strip()
            return time(hour, minute), re.sub(r"\s+", " ", cleaned)

    # 24-hour HH:MM format
    m24 = re.search(r"\b([01]?\d|2[0-3]):([0-5]\d)\b", text)
    if m24:
        hour = int(m24.group(1))
        minute = int(m24.group(2))
        cleaned = (text[: m24.start()] + " " + text[m24.end() :]).strip()
        return time(hour, minute), re.sub(r"\s+", " ", cleaned)

    return None, text


def resolve_due(due_text: str | None, message_time: str | datetime) -> str | None:
    """Resolve a relative or natural due phrase into an ISO 8601 IST string, or None if unknown."""
    if not due_text or not isinstance(due_text, str):
        return None

    msg_dt = _parse_message_time(message_time)
    raw = due_text.strip().lower()
    if not raw or raw in {"none", "null", "n/a", "unknown"}:
        return None

    # Clean common filler words while keeping 'this' and 'next'
    text = re.sub(r"[,.;!?]+$", "", raw).strip()
    text = re.sub(r"^(?:by|before|until|till|on|at|within)\s+", "", text).strip()
    text = re.sub(r"\s+(?:tak|tk|ko|तक|को)$", "", text).strip()

    # 1. Relative durations: "in N hours/minutes/days" or "10 min me"
    rel_match = re.match(
        r"^(?:in\s+)?(\d+|an?|one)\s+(minute|minutes|min|mins|hour|hours|hr|hrs|day|days)(?:\s+(?:me|mein|mai))?$",
        text,
    )
    if rel_match and ("in " in text or "within " in raw or rel_match.group(1).isdigit()):
        qty_str = rel_match.group(1)
        qty = 1 if qty_str in {"a", "an", "one"} else int(qty_str)
        unit = rel_match.group(2)
        if unit.startswith("min"):
            target_dt = msg_dt + timedelta(minutes=qty)
        elif unit.startswith("h"):
            target_dt = msg_dt + timedelta(hours=qty)
        else:
            target_dt = msg_dt + timedelta(days=qty)
        return target_dt.isoformat()

    # Extract explicit time if present (e.g. "kal 11am", "tomorrow at 3:30pm", "Thursday 4pm")
    explicit_time, rest = _extract_clock_time(text)
    rest = re.sub(r"\b(?:at|around|by|before|on)\b", " ", rest)
    rest = re.sub(r"\s+", " ", rest).strip()
    rest = re.sub(r"\s+(?:tak|tk|ko|तक|को)$", "", rest).strip()

    has_eod = bool(re.search(r"\beod\b", rest)) or bool(re.search(r"\bend of (?:the )?day\b", rest))
    has_eow = bool(re.search(r"\beow\b", rest)) or bool(re.search(r"\bend of (?:the )?week\b", rest))
    rest_no_eod = re.sub(r"\b(?:eod|eow)\b|\bend of (?:the )?(?:day|week)\b", "", rest).strip()
    rest_no_eod = re.sub(r"\s+(?:tak|tk|ko|तक|को)$", "", rest_no_eod).strip()

    has_subah = bool(re.search(r"\bsubah\b", rest_no_eod)) or ("सुबह" in rest_no_eod)
    has_shaam = bool(re.search(r"\b(?:shaam|sham)\b", rest_no_eod)) or ("शाम" in rest_no_eod)

    default_time = explicit_time
    if default_time is None:
        if has_eod or has_eow:
            default_time = time(18, 0)
        elif has_subah:
            default_time = time(12, 0)
        elif has_shaam:
            default_time = time(19, 0)
        else:
            default_time = time(23, 59)

    msg_date = msg_dt.date()
    start_of_this_week = msg_date - timedelta(days=msg_dt.weekday())
    target_date = None

    # 2. EOW without explicit weekday
    if has_eow and not rest_no_eod:
        if msg_dt.weekday() == 5:  # Saturday -> same day per guide
            target_date = msg_date
        else:
            days_to_fri = (4 - msg_dt.weekday()) % 7
            target_date = msg_date + timedelta(days=days_to_fri)

    # 3. Same day / tonight / aaj / aj / shaam / EOD alone
    elif (has_eod and not rest_no_eod) or rest_no_eod in {
        "aaj",
        "aj",
        "today",
        "tonight",
        "tonite",
        "aaj raat",
        "aj raat",
        "aaj rat",
        "aj rat",
        "aaj shaam",
        "aj shaam",
        "aaj sham",
        "aj sham",
        "shaam",
        "sham",
        "this evening",
        "evening",
        "आज",
        "आज रात",
        "आज शाम",
        "शाम",
    }:
        target_date = msg_date

    # 4. Next day: kal / kl / tmrw / tomorrow (including "kal subah")
    elif rest_no_eod in {
        "kal",
        "kl",
        "tomorrow",
        "tmrw",
        "tomo",
        "kal subah",
        "kl subah",
        "tomorrow morning",
        "tmrw morning",
        "kal morning",
        "kl morning",
        "kal shaam",
        "kl shaam",
        "kal sham",
        "kl sham",
        "kal raat",
        "kl raat",
        "kal rat",
        "kl rat",
        "कल",
        "कल सुबह",
        "कल शाम",
        "कल रात",
    }:
        target_date = msg_date + timedelta(days=1)

    # 4b. Bare "subah": next morning if sent from 10am onward, else same morning
    elif rest_no_eod in {"subah", "सुबह"}:
        target_date = msg_date + timedelta(days=1) if msg_dt.hour >= 10 else msg_date

    # 5. Two days after: parso / day after tomorrow
    elif rest_no_eod in {"parso", "parson", "day after tomorrow", "परसों"}:
        target_date = msg_date + timedelta(days=2)

    # 6. This weekend -> Sunday of current week
    elif rest_no_eod in {"this weekend", "weekend"}:
        target_date = start_of_this_week + timedelta(days=6)

    # 7. Next week -> Monday of next week
    elif rest_no_eod == "next week":
        target_date = start_of_this_week + timedelta(days=7)

    # 8. End of month
    elif rest_no_eod in {"end of month", "end of the month", "end of this month", "eom"}:
        last_day = calendar.monthrange(msg_date.year, msg_date.month)[1]
        target_date = msg_date.replace(day=last_day)

    # 9. Weekdays: "next <weekday>" or "(this)? <weekday>"
    else:
        wd_match = re.match(r"^(?:(next|this)\s+)?([a-z]+)$", rest_no_eod)
        if wd_match and wd_match.group(2) in WEEKDAYS:
            modifier = wd_match.group(1)
            target_wd = WEEKDAYS[wd_match.group(2)]
            if modifier == "next":
                target_date = start_of_this_week + timedelta(days=7 + target_wd)
            else:
                days_ahead = (target_wd - msg_dt.weekday()) % 7
                target_date = msg_date + timedelta(days=days_ahead)

    # 10. Standalone explicit time (e.g. "5pm", "17:00") -> same day
    if target_date is None and explicit_time is not None and not rest_no_eod:
        target_date = msg_date

    if target_date is None:
        return None

    return datetime.combine(target_date, default_time, tzinfo=msg_dt.tzinfo).isoformat()
