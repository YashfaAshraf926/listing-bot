"""Cute Desk Calendar 2027: 39 designs, 82 pages in 4 sizes, true listing numbers, no art box on the page."""
import datetime as dt

import pytest

from bot import etsy_text as et
from bot.generators.products import deskcal as d
from bot.generators.products import deskcal_content as dc
from bot.generators.products import deskcal_listing as dl
from bot.generators.products import match_archetype


def test_39_designs_in_82_pages():
    assert dc.DESIGNS == 39 and d.page_count() == 82
    kinds = [p.kind for p in dc.PAGES]
    assert kinds.count("cover") == 6 and kinds.count("month") == 72                 # 3 styles x 2 week starts
    assert kinds.count("yag") == 2 and "dates" in kinds and "notes" in kinds
    assert len({p.key for p in dc.PAGES}) == 82


def test_the_keyword_builds_the_desk_calendar():
    assert match_archetype("cute desk calendar 2027")[0].key == "cute-desk-calendar"
    assert match_archetype("printable calendar 2027")[0].key == "printable-calendar"


@pytest.mark.parametrize("paper", dc.PAPERS, ids=lambda p: p.key)
def test_every_block_fits_inside_the_page(paper):
    g = d.numbers(paper)
    for top, height in ((g["full_grid_top"], g["full_grid_h"]), (g["min_grid_top"], g["min_grid_h"]),
                        (g["fl_grid_top"], g["fl_grid_h"])):
        assert height > 0.35 * paper.h * (0.55 if paper.desk else 0.7)        # a real grid, not a sliver
        assert top + height + g["list_h"] <= paper.h - 0.2
    assert g["num"] >= 7 and g["dow"] >= 5.5 and g["m"] >= 0.24


def test_month_grids_hold_every_day_with_its_holidays():
    for first, _k, _l in dc.WEEK_STARTS:
        for month in range(1, 13):
            days = [c for wk in dc.month_weeks(month, first, sample=False) for c in wk if c.day]
            assert [c.day for c in days] == list(range(1, len(days) + 1))
    jan = {c.day: c for wk in dc.month_weeks(1, dc.SUNDAY, False) for c in wk if c.day}
    assert jan[1].holiday == "New Year's Day" and jan[18].holiday == "Martin Luther King Jr. Day"
    assert dt.date(2027, 1, 1).weekday() == 4 and dc.month_weeks(1, dc.SUNDAY, False)[0][5].day == 1   # Friday


def test_sample_events_only_in_the_sample():
    blank = [c.event for wk in dc.month_weeks(1, dc.SUNDAY, False) for c in wk]
    sample = [c.event for wk in dc.month_weeks(1, dc.SUNDAY, True) for c in wk]
    assert not any(blank) and "Dentist 9:30" in sample


def test_listing_text_and_numbers_are_true():
    errors = et.check_listing(dl.ETSY_TITLE, dl.ETSY_TAGS, dl.etsy_description(),
                              et.image_texts(dl.listing_content()), dl.listing_facts())
    assert errors == []
    assert dl.ETSY_TITLE.startswith("Cute Desk Calendar 2027 Printable")


def test_art_blends_into_the_page_color():
    """Every painting is flattened onto pure white and multiplied into the page: no box around it."""
    from pathlib import Path
    template = (Path(d.TEMPLATES_DIR) / d.TEMPLATE).read_text(encoding="utf-8")
    assert "mix-blend-mode: multiply" in template
    try:
        art = d.da.prepare()
    except d.da.ArtError:
        pytest.skip("the owner's art is not in assets/")
    from PIL import Image
    for t in dc.TONES:
        with Image.open(art[f"{t.key}-white"]) as im:
            px = im.convert("RGB").getpixel((1, 1))
        assert min(px) >= 250, (t.key, px)                                   # the corner is paper: white
