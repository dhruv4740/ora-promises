"""Unit tests for deterministic IST due date resolution."""

from src.dates import resolve_due

MON_MORNING = "2026-11-30T09:22:00+05:30"
TUE_MORNING = "2026-12-01T10:18:00+05:30"
WED_CALL = "2026-12-02T10:01:45+05:30"
FRI_AFTERNOON = "2026-12-04T14:40:00+05:30"
SAT_MORNING = "2026-12-05T11:15:00+05:30"


def test_same_day_terms():
    assert resolve_due("aaj", MON_MORNING) == "2026-11-30T23:59:00+05:30"
    assert resolve_due("today", MON_MORNING) == "2026-11-30T23:59:00+05:30"
    assert resolve_due("tonight", MON_MORNING) == "2026-11-30T23:59:00+05:30"
    assert resolve_due("aaj raat", MON_MORNING) == "2026-11-30T23:59:00+05:30"


def test_kal_and_parso():
    assert resolve_due("kal", TUE_MORNING) == "2026-12-02T23:59:00+05:30"
    assert resolve_due("tomorrow", MON_MORNING) == "2026-12-01T23:59:00+05:30"
    assert resolve_due("parso", WED_CALL) == "2026-12-04T23:59:00+05:30"
    assert resolve_due("day after tomorrow", MON_MORNING) == "2026-12-02T23:59:00+05:30"


def test_eod_and_eow():
    assert resolve_due("by EOD", MON_MORNING) == "2026-11-30T18:00:00+05:30"
    assert resolve_due("aaj EOD", TUE_MORNING) == "2026-12-01T18:00:00+05:30"
    assert resolve_due("tomorrow EOD", TUE_MORNING) == "2026-12-02T18:00:00+05:30"
    assert resolve_due("by EOW", TUE_MORNING) == "2026-12-04T18:00:00+05:30"
    assert resolve_due("by Thursday EOD", WED_CALL) == "2026-12-03T18:00:00+05:30"


def test_weekdays_and_next_week():
    assert resolve_due("by Friday", TUE_MORNING) == "2026-12-04T23:59:00+05:30"
    assert resolve_due("this Friday", TUE_MORNING) == "2026-12-04T23:59:00+05:30"
    assert resolve_due("next Monday", FRI_AFTERNOON) == "2026-12-07T23:59:00+05:30"
    assert resolve_due("by next Wednesday", FRI_AFTERNOON) == "2026-12-09T23:59:00+05:30"
    assert resolve_due("next week", SAT_MORNING) == "2026-12-07T23:59:00+05:30"


def test_relative_offsets():
    assert resolve_due("in 2 hours", TUE_MORNING) == "2026-12-01T12:18:00+05:30"
    assert resolve_due("in 30 minutes", WED_CALL) == "2026-12-02T10:31:45+05:30"
    assert resolve_due("in 1 hour", WED_CALL) == "2026-12-02T11:01:45+05:30"
    assert resolve_due("in 3 days", MON_MORNING) == "2026-12-03T09:22:00+05:30"


def test_weekend_and_end_of_month():
    assert resolve_due("this weekend", WED_CALL) == "2026-12-06T23:59:00+05:30"
    assert resolve_due("end of month", MON_MORNING) == "2026-11-30T23:59:00+05:30"
    assert resolve_due("by end of month", SAT_MORNING) == "2026-12-31T23:59:00+05:30"


def test_explicit_clock_times():
    assert resolve_due("5pm today", MON_MORNING) == "2026-11-30T17:00:00+05:30"
    assert resolve_due("kal 11am", TUE_MORNING) == "2026-12-02T11:00:00+05:30"
    assert resolve_due("tomorrow at 3:30pm", WED_CALL) == "2026-12-03T15:30:00+05:30"
    assert resolve_due("by Thursday 4pm", WED_CALL) == "2026-12-03T16:00:00+05:30"
    assert resolve_due("17:00", MON_MORNING) == "2026-11-30T17:00:00+05:30"
    assert resolve_due("5pm", MON_MORNING) == "2026-11-30T17:00:00+05:30"


def test_unknown_and_none():
    assert resolve_due(None, MON_MORNING) is None
    assert resolve_due("", MON_MORNING) is None
    assert resolve_due("sometime soon", MON_MORNING) is None
