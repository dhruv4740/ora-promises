"""Unit tests for deterministic IST due date resolution."""

from src.dates import resolve_due

MON_MORNING = "2026-11-30T09:22:00+05:30"
TUE_MORNING = "2026-12-01T10:18:00+05:30"
WED_CALL = "2026-12-02T10:01:45+05:30"
WED_EVENING = "2026-12-02T18:30:00+05:30"
FRI_AFTERNOON = "2026-12-04T14:40:00+05:30"
SAT_MORNING = "2026-12-05T11:15:00+05:30"


def test_same_day_terms():
    assert resolve_due("aaj", MON_MORNING) == "2026-11-30T23:59:00+05:30"
    assert resolve_due("aj", MON_MORNING) == "2026-11-30T23:59:00+05:30"
    assert resolve_due("today", MON_MORNING) == "2026-11-30T23:59:00+05:30"
    assert resolve_due("tonight", MON_MORNING) == "2026-11-30T23:59:00+05:30"
    assert resolve_due("tonite", MON_MORNING) == "2026-11-30T23:59:00+05:30"
    assert resolve_due("aaj raat", MON_MORNING) == "2026-11-30T23:59:00+05:30"
    assert resolve_due("aj raat", MON_MORNING) == "2026-11-30T23:59:00+05:30"
    assert resolve_due("shaam tak", TUE_MORNING) == "2026-12-01T19:00:00+05:30"
    assert resolve_due("aaj shaam tak", TUE_MORNING) == "2026-12-01T19:00:00+05:30"


def test_kal_and_parso():
    assert resolve_due("kal", TUE_MORNING) == "2026-12-02T23:59:00+05:30"
    assert resolve_due("kl", TUE_MORNING) == "2026-12-02T23:59:00+05:30"
    assert resolve_due("tmrw", MON_MORNING) == "2026-12-01T23:59:00+05:30"
    assert resolve_due("tomorrow", MON_MORNING) == "2026-12-01T23:59:00+05:30"
    assert resolve_due("kal subah", MON_MORNING) == "2026-12-01T12:00:00+05:30"
    assert resolve_due("kl subah", MON_MORNING) == "2026-12-01T12:00:00+05:30"
    assert resolve_due("subah", WED_EVENING) == "2026-12-03T12:00:00+05:30"
    assert resolve_due("subah tak", WED_EVENING) == "2026-12-03T12:00:00+05:30"
    assert resolve_due("subah tak", MON_MORNING) == "2026-11-30T12:00:00+05:30"
    assert resolve_due("parso", WED_CALL) == "2026-12-04T23:59:00+05:30"
    assert resolve_due("parso tak", WED_CALL) == "2026-12-04T23:59:00+05:30"
    assert resolve_due("day after tomorrow", MON_MORNING) == "2026-12-02T23:59:00+05:30"


def test_devanagari_terms():
    assert resolve_due("कल", TUE_MORNING) == "2026-12-02T23:59:00+05:30"
    assert resolve_due("कल सुबह तक", TUE_MORNING) == "2026-12-02T12:00:00+05:30"
    assert resolve_due("आज", MON_MORNING) == "2026-11-30T23:59:00+05:30"
    assert resolve_due("आज शाम तक", MON_MORNING) == "2026-11-30T19:00:00+05:30"
    assert resolve_due("परसों", MON_MORNING) == "2026-12-02T23:59:00+05:30"


def test_eod_and_eow():
    assert resolve_due("by EOD", MON_MORNING) == "2026-11-30T18:00:00+05:30"
    assert resolve_due("EOD tak", MON_MORNING) == "2026-11-30T18:00:00+05:30"
    assert resolve_due("EOD tk", MON_MORNING) == "2026-11-30T18:00:00+05:30"
    assert resolve_due("end of day", MON_MORNING) == "2026-11-30T18:00:00+05:30"
    assert resolve_due("end of day tak", MON_MORNING) == "2026-11-30T18:00:00+05:30"
    assert resolve_due("by end of day tomorrow", MON_MORNING) == "2026-12-01T18:00:00+05:30"
    assert resolve_due("aaj EOD", TUE_MORNING) == "2026-12-01T18:00:00+05:30"
    assert resolve_due("aaj EOD tak", TUE_MORNING) == "2026-12-01T18:00:00+05:30"
    assert resolve_due("tomorrow EOD", TUE_MORNING) == "2026-12-02T18:00:00+05:30"
    assert resolve_due("by EOW", TUE_MORNING) == "2026-12-04T18:00:00+05:30"
    assert resolve_due("by Thursday EOD", WED_CALL) == "2026-12-03T18:00:00+05:30"
    assert resolve_due("Friday EOD tak", WED_CALL) == "2026-12-04T18:00:00+05:30"


def test_weekdays_and_next_week():
    assert resolve_due("by Friday", TUE_MORNING) == "2026-12-04T23:59:00+05:30"
    assert resolve_due("friday tk", TUE_MORNING) == "2026-12-04T23:59:00+05:30"
    assert resolve_due("this Friday", TUE_MORNING) == "2026-12-04T23:59:00+05:30"
    assert resolve_due("monday ko", FRI_AFTERNOON) == "2026-12-07T23:59:00+05:30"
    assert resolve_due("monday ko", SAT_MORNING) == "2026-12-07T23:59:00+05:30"
    assert resolve_due("next Monday", FRI_AFTERNOON) == "2026-12-07T23:59:00+05:30"
    assert resolve_due("next Monday tak", SAT_MORNING) == "2026-12-07T23:59:00+05:30"
    assert resolve_due("by next Wednesday", FRI_AFTERNOON) == "2026-12-09T23:59:00+05:30"
    assert resolve_due("next week", SAT_MORNING) == "2026-12-07T23:59:00+05:30"


def test_relative_offsets():
    assert resolve_due("in 2 hours", TUE_MORNING) == "2026-12-01T12:18:00+05:30"
    assert resolve_due("in 2 hrs", TUE_MORNING) == "2026-12-01T12:18:00+05:30"
    assert resolve_due("in 30 minutes", WED_CALL) == "2026-12-02T10:31:45+05:30"
    assert resolve_due("in 30 mins", WED_CALL) == "2026-12-02T10:31:45+05:30"
    assert resolve_due("10 min me", WED_CALL) == "2026-12-02T10:11:45+05:30"
    assert resolve_due("in 1 hour", WED_CALL) == "2026-12-02T11:01:45+05:30"
    assert resolve_due("in 3 days", MON_MORNING) == "2026-12-03T09:22:00+05:30"


def test_weekend_and_end_of_month():
    assert resolve_due("this weekend", WED_CALL) == "2026-12-06T23:59:00+05:30"
    assert resolve_due("end of month", MON_MORNING) == "2026-11-30T23:59:00+05:30"
    assert resolve_due("by end of month", SAT_MORNING) == "2026-12-31T23:59:00+05:30"


def test_explicit_clock_times():
    assert resolve_due("5pm today", MON_MORNING) == "2026-11-30T17:00:00+05:30"
    assert resolve_due("aj 5pm tak", MON_MORNING) == "2026-11-30T17:00:00+05:30"
    assert resolve_due("aaj raat 10pm", TUE_MORNING) == "2026-12-01T22:00:00+05:30"
    assert resolve_due("kal 11am", TUE_MORNING) == "2026-12-02T11:00:00+05:30"
    assert resolve_due("kl 11am tk", TUE_MORNING) == "2026-12-02T11:00:00+05:30"
    assert resolve_due("tomorrow at 3:30pm", WED_CALL) == "2026-12-03T15:30:00+05:30"
    assert resolve_due("by Thursday 4pm", WED_CALL) == "2026-12-03T16:00:00+05:30"
    assert resolve_due("17:00", MON_MORNING) == "2026-11-30T17:00:00+05:30"
    assert resolve_due("5pm", MON_MORNING) == "2026-11-30T17:00:00+05:30"


def test_unknown_and_none():
    assert resolve_due(None, MON_MORNING) is None
    assert resolve_due("", MON_MORNING) is None
    assert resolve_due("sometime soon", MON_MORNING) is None
