"""Every 2027 date the calendars print (owner, Nov 29, 2026: verify in code, 0 errors)."""
import calendar as pycal
import datetime as dt

import pytest

from bot.generators.products import calendar as cal

YEAR = 2027


def test_jan_1_2027_is_a_friday_and_2027_is_not_a_leap_year():
    assert dt.date(YEAR, 1, 1).strftime("%A") == "Friday"
    assert not pycal.isleap(YEAR)


@pytest.mark.parametrize("first", [cal.SUNDAY, cal.MONDAY])
def test_every_2027_day_sits_under_its_weekday(first):
    for month in range(1, 13):
        weeks = [[d or 0 for d in w] for w in cal.mini_month(YEAR, month, first).weeks]
        assert weeks == pycal.Calendar(firstweekday=first).monthdayscalendar(YEAR, month), month
        for row in weeks:
            for col, day in enumerate(row):
                if day:
                    assert (dt.date(YEAR, month, day).weekday() - first) % 7 == col


def test_2027_us_holidays():
    expected = [(1, 1), (1, 18), (2, 15), (5, 31), (6, 19), (7, 4), (9, 6), (10, 11), (11, 11), (11, 25), (12, 25)]
    assert sorted(cal.us_federal_holidays(YEAR)) == [dt.date(YEAR, m, d) for m, d in expected]
    assert cal.easter(YEAR) == dt.date(YEAR, 3, 28)
    obs = {name: day for day, name in cal.observances(YEAR).items()}
    assert obs["Mother's Day"] == dt.date(YEAR, 5, 9) and obs["Father's Day"] == dt.date(YEAR, 6, 20)
    assert obs["Daylight Saving Begins"] == dt.date(YEAR, 3, 14) and obs["Daylight Saving Ends"] == dt.date(YEAR, 11, 7)
