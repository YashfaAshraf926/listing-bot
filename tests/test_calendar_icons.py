"""Holiday icons and the previous / next month minis on the calendar month pages."""
import pytest

from bot.generators.products import calendar as cl
from bot.generators.products.calendar_icons import GLYPHS, HOLIDAY_ICONS, HolidayIconError, holiday_icon


@pytest.mark.parametrize("year", [2026, 2027, 2028, 2031])
def test_every_holiday_and_observance_has_an_icon(year):
    for name in (*cl.us_federal_holidays(year).values(), *cl.observances(year).values()):
        svg = holiday_icon(name)
        assert svg.startswith('<svg class="ic"') and 'stroke="currentColor"' in svg


def test_icon_names_point_at_real_glyphs():
    assert set(HOLIDAY_ICONS.values()) <= set(GLYPHS)


def test_unknown_holiday_is_reported_clearly():
    with pytest.raises(HolidayIconError, match="No calendar icon for 'Made-up Day'"):
        holiday_icon("Made-up Day")


def test_corner_minis_cross_the_year_boundary():
    pages = cl.month_pages(2027, sample=False, first=cl.MONDAY)
    assert (pages[0].prev.name, pages[0].prev.year) == ("December", 2026)
    assert (pages[11].next.name, pages[11].next.year) == ("January", 2028)
    assert 15 in pages[0].next.holidays                       # Presidents' Day 2027 is Feb 15
    assert pages[9].prev.weeks[0][0] == 0                     # Sep 2027 starts on a Wednesday
