"""Permanent checks: titles <= 140 characters, 13 tags <= 20 characters, every number matches the files."""
from pathlib import Path

import pytest

from bot import etsy_text as et
from bot.config import PROJECT_ROOT
from bot.generators.products import morris_content as mc
from bot.generators.products import morris_listing as ml
from bot.generators.products import recipe_listing as rl


def test_title_and_tag_limits():
    assert et.check_title("x" * 140) == [] and et.check_title("x" * 141)
    tags = [f"tag {i}" for i in range(13)]
    assert et.check_tags(tags) == []
    assert et.check_tags(tags[:12]) and et.check_tags([*tags[:12], "x" * 21]) and et.check_tags([*tags[:12], "tag 0"])


def test_numbers_must_match_the_facts():
    texts = ["128 papers", "Six Colorways Each", "an 18-page PDF", "8 Patterns · 8 Colorways"]
    errors = et.check_numbers(texts, {"papers": 128, "colorways": 6, "pages": 18, "patterns": 8})
    assert errors == ['"colorways": the listing says 8, the files have 6']
    assert et.claims(["4x6 + 5x7 Recipe Cards", "2 per page"], ["recipe cards", "pages"]) == {}


@pytest.mark.parametrize("listing", [ml, rl], ids=["william-morris", "recipe-binder"])
def test_every_listing_passes(listing):
    content = listing.listing_content()
    errors = et.check_listing(listing.ETSY_TITLE, listing.ETSY_TAGS, listing.etsy_description(),
                              et.image_texts(content), listing.listing_facts())
    assert errors == []
    assert listing.ETSY_TITLE.lower().startswith(listing.ETSY_TAGS[0].split()[0])   # keyword words lead


def test_owner_titles_are_used_exactly():
    assert rl.ETSY_TITLE == ("Recipe Binder Printable Kit, Editable Google Slides Recipe Pages, 4x6 5x7 Recipe Cards, "
                             "Dividers, Meal Planner, Letter A4 Half Letter")
    assert ml.ETSY_TITLE == ("William Morris Printable Junk Journal Kit, 128 Pattern Papers, 64 Ephemera, Journaling "
                             "Cards, Tags, Pockets, US Letter A4")


def test_paper_count_matches_the_files_on_disk():
    folder = PROJECT_ROOT / "output" / "William Morris Junk Journal" / "01 Source Files" / "Blank" / "Papers"
    if not folder.is_dir():
        pytest.skip("product not built here")
    assert len(list(folder.glob("*.jpg"))) == len(mc.PAPERS) == ml.listing_facts()["papers"]
