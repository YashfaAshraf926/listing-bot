"""Rich style (owner, Dec 2, 2026): colored pages with a gold border and corner sprays, and the collage thumbnail."""
import colorsys

import pytest

from bot.generators.products import babyshower_art as ba
from bot.generators.products import babyshower_content as bc
from bot.generators.products import babyshower_listing as bl
from bot.generators.products import guestbook_listing as gl
from bot.generators.products import guestbook_suite as gs
from bot.images import brand
from bot.images.render import MIN_BUNDLE_PAGES


def _sat(hex_color: str) -> float:
    r, g, b = (int(hex_color[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return colorsys.rgb_to_hsv(r, g, b)[1]


@pytest.mark.parametrize("theme", bc.THEMES, ids=lambda t: t.key)
def test_every_theme_has_a_colored_page_never_white(theme):
    assert _sat(theme.bg) > 0.10                    # above the richness gate's "plain" line
    assert theme.wash != "FFFEFC" and len(theme.wash_rgb.split(",")) == 3


def test_frame_layout_stays_inside_the_flowers():
    from bot.generators.products import babyshower_suite as bs
    n = bs.frame_numbers(bc.LETTER)
    assert 0.85 <= n["fz"] < 1 and n["panel_x"] < n["fx"] + 0.62 * n["fz"]   # the panel starts left of the text
    assert all(ba.source(f"{t.key}-{k}") for t in bc.THEMES for k in ("frame", "cover"))


def test_both_templates_put_pages_on_the_owners_frame_and_cover():
    for path in ("bot/generators/templates/printables/babyshower/games.html",
                 "bot/generators/templates/printables/guestbook/book.html"):
        html = open(path, encoding="utf-8").read()
        assert ":frame'] }}" in html and ":coverart'] }}" in html and 'class="panel"' in html
        assert 'class="spray"' not in html
        rules = [line for line in html.splitlines() if line.startswith((".trim {", ".card {"))]
        assert rules and all("theme.bg" in r and "#fff" not in r for r in rules)   # signs and cards: the page color


def test_collage_needs_8_to_12_pages():
    with pytest.raises(ValueError):
        brand.collage("hero", tuple(f"p{i}" for i in range(7)), "8FA4BF", "D3DEEC", ("a", "b"))
    data = brand.collage("hero", tuple(f"p{i}" for i in range(9)), "8FA4BF", "D3DEEC", ("a", "b"))
    assert len(data["pages"]) == 9 and data["hero"][0] == "hero"


@pytest.mark.parametrize("module", (bl, gl), ids=("games", "guest book"))
def test_thumbnail_is_a_bundle_collage(module):
    content = module.listing_content()
    slot = content.slots[0].values
    assert content.rich and content.bundle
    assert len(slot["collage"]["pages"]) + 1 >= MIN_BUNDLE_PAGES
    names = {t.name for t in content.renders}
    assert slot["collage"]["hero"][0] in names and all(p[0] in names for p in slot["collage"]["pages"])
    assert _sat(slot["collage"]["background"]) > 0.2


def test_guest_book_collage_letters_are_colored_samples():
    for key, _variant in gl.COLLAGE:
        if key.startswith(("write-", "draw-")):
            assert key[-1] in gs.SAMPLES
