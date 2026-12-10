"""Seasonal edition of the Printable Calendar: observances, Easter, art and colors."""
import datetime as dt
import re

import pytest

from bot.colours import contrast_ratio, hex_to_rgb
from bot.generators.products import calendar as cl
from bot.generators.products import calendar_art as art


@pytest.mark.parametrize("year, expected", [(2024, (3, 31)), (2025, (4, 20)), (2026, (4, 5)), (2027, (3, 28)),
                                            (2028, (4, 16))])
def test_easter_matches_published_dates(year, expected):
    assert cl.easter(year) == dt.date(year, *expected)


def test_observances_2027_are_on_the_right_days():
    days = {name: date for date, name in cl.observances(2027).items()}
    assert days["Mother's Day"] == dt.date(2027, 5, 9)
    assert days["Father's Day"] == dt.date(2027, 6, 20)
    assert days["Daylight Saving Begins"] == dt.date(2027, 3, 14)
    assert days["Daylight Saving Ends"] == dt.date(2027, 11, 7)
    assert days["Black Friday"] == dt.date(2027, 11, 26)
    assert days["First Day of Fall"] == dt.date(2027, 9, 23)
    assert not set(cl.observances(2027)) & set(cl.us_federal_holidays(2027))     # never doubles a holiday


def test_years_without_season_table_still_work():
    names = set(cl.observances(2040).values())
    assert "Easter" in names and not any(n.startswith("First Day of") for n in names)


def test_month_pages_show_observances_and_keep_sample_plans_off_them():
    pages = cl.month_pages(2027, sample=True)
    feb = [d for w in pages[1].weeks for d in w if d.in_month]
    valentine = next(d for d in feb if d.number == 14)
    assert valentine.observance == "Valentine's Day" and valentine.plans == []
    assert all(not d.observance for w in pages[0].weeks for d in w if not d.in_month)


def test_every_month_has_its_own_palette_and_readable_text():
    accents = {t.accent for t in art.THEMES}
    assert len(accents) == 12
    for t in art.THEMES:
        assert contrast_ratio(hex_to_rgb(t.deep), (255, 255, 255)) >= 4.5, t.name      # small text on white
        assert contrast_ratio(hex_to_rgb(cl.bar_colour(t)), (255, 255, 255)) >= cl.MIN_BAR_CONTRAST, t.name


def test_theme_rejects_bad_month():
    with pytest.raises(ValueError):
        art.theme(13)


def test_template_context_carries_art_for_every_month():
    ctx = cl.template_context(2027, sample=False, first=cl.SUNDAY)
    assert len(ctx["month_art"]) == 12 and ctx["month_art"][0]["season"] == "Winter"
    assert [a["season"] for a in ctx["month_art"]][11] == "Winter" and ctx["month_art"][5]["season"] == "Summer"
    assert ctx["observances"] and {"strip", "frame"} <= set(ctx["year_art"])
    garlands = [a["garland"] for a in ctx["month_art"]]
    assert len(set(garlands)) == 12 and all(g.startswith("file:") and g.endswith(".jpg") for g in garlands)


def test_page_tint_sits_between_wash_and_soft():
    for t in art.THEMES:
        tint = hex_to_rgb(cl.page_tint(t))
        for x, lo, hi in zip(tint, hex_to_rgb(t.wash), hex_to_rgb(t.soft)):
            assert min(lo, hi) <= x <= max(lo, hi), t.name
