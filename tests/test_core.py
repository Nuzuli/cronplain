from datetime import datetime

import pytest

from cronplain.core import CronError, explain, next_runs, parse


def test_parse_simple():
    sched = parse("0 9 * * *")
    assert sched.minute.values == {0}
    assert sched.hour.values == {9}
    assert sched.dom.is_any and sched.dow.is_any


def test_parse_step_range_names():
    sched = parse("*/15 9-17 * * mon-fri")
    assert sched.minute.values == {0, 15, 30, 45}
    assert sched.hour.values == set(range(9, 18))
    assert sched.dow.values == {1, 2, 3, 4, 5}


def test_parse_lists_and_month_names():
    sched = parse("0 0 1 jan,jun *")
    assert sched.dom.values == {1}
    assert sched.month.values == {1, 6}


def test_parse_sunday_zero_and_seven():
    assert parse("0 0 * * 0").dow.values == {0}
    assert parse("0 0 * * 7").dow.values == {0}
    assert parse("0 0 * * sun").dow.values == {0}


def test_parse_specials():
    assert parse("@daily").hour.values == {0}
    assert parse("@hourly").minute.values == {0}
    assert parse("@weekly").dow.values == {0}


def test_parse_step_from_value():
    assert parse("5/20 * * * *").minute.values == {5, 25, 45}


@pytest.mark.parametrize(
    "bad",
    [
        "",
        "0 9 * *",
        "0 9 * * * *",
        "61 * * * *",
        "0 25 * * *",
        "0 0 32 * *",
        "0 0 * 13 *",
        "0 0 * * 8",
        "x * * * *",
        "*/0 * * * *",
        "5-2 * * * *",
        "@sometimes",
    ],
)
def test_parse_errors(bad):
    with pytest.raises(CronError):
        parse(bad)


def test_explain_fixed_time():
    assert explain("0 9 * * *") == "At 09:00."


def test_explain_weekday_range():
    text = explain("*/15 9-17 * * 1-5")
    assert "Every 15 minutes" in text
    assert "09:00 to 17:00" in text
    assert "Monday" in text and "Friday" in text


def test_explain_monthly():
    text = explain("30 8 1 * *")
    assert text == "At 08:30, on day 1 of the month."


def test_explain_dom_dow_or_note():
    text = explain("0 9 15 * 1")
    assert "EITHER" in text


def test_explain_indonesian():
    text = explain("0 9 * * 1-5", lang="id")
    assert text.startswith("Pukul 09.00")
    assert "Senin" in text and "Jumat" in text


def test_explain_bad_lang():
    with pytest.raises(CronError):
        explain("0 9 * * *", lang="fr")


def test_next_runs_daily():
    runs = next_runs("0 9 * * *", 2, datetime(2026, 12, 9, 8, 0))
    assert runs == [datetime(2026, 12, 9, 9, 0), datetime(2026, 12, 10, 9, 0)]


def test_next_runs_quarter_hours():
    runs = next_runs("*/15 * * * *", 3, datetime(2026, 12, 9, 8, 7))
    assert runs == [
        datetime(2026, 12, 9, 8, 15),
        datetime(2026, 12, 9, 8, 30),
        datetime(2026, 12, 9, 8, 45),
    ]


def test_next_runs_weekday_only():
    # 2026-12-09 is a Wednesday; next Monday 09:00 is 2026-12-14.
    runs = next_runs("0 9 * * 1", 1, datetime(2026, 12, 9, 10, 0))
    assert runs == [datetime(2026, 12, 14, 9, 0)]


def test_next_runs_leap_day():
    runs = next_runs("0 0 29 2 *", 1, datetime(2026, 3, 1, 0, 0))
    assert runs == [datetime(2028, 2, 29, 0, 0)]


def test_next_runs_dom_or_dow():
    # Both restricted: runs on the 15th OR on Mondays.
    runs = next_runs("0 9 15 * 1", 3, datetime(2026, 12, 9, 0, 0))
    assert runs == [
        datetime(2026, 12, 14, 9, 0),  # Monday
        datetime(2026, 12, 15, 9, 0),  # the 15th
        datetime(2026, 12, 21, 9, 0),  # Monday
    ]
