"""Document crops never cut a text line; callout markers sit in empty space."""
import pymupdf as fitz
import pytest
from PIL import Image, ImageDraw

from bot.images.content import Callout
from bot.images.plan import place_callouts
from bot.images.renders import Render, clean_crop, _text_lines


@pytest.fixture()
def two_column_page():
    """A page with a main column and a sidebar whose lines interleave (different line heights)."""
    doc = fitz.open()
    page = doc.new_page(width=612, height=792)
    page.draw_rect(fitz.Rect(400, 100, 570, 750), color=None, fill=(0.96, 0.94, 0.9))
    for i in range(30):
        page.insert_text((50, 120 + i * 14.5), f"Main column line {i} with some words", fontsize=10)
    for i in range(30):
        page.insert_text((410, 124 + i * 17.2), f"Sidebar item {i}", fontsize=9)
    yield page
    doc.close()


def _cut(lines, rect):
    return [ln for ln in lines if ln.x1 > rect.x0 and ln.x0 < rect.x1
            and (ln.y0 < rect.y0 < ln.y1 or ln.y0 < rect.y1 < ln.y1)]


@pytest.mark.parametrize("top, bottom", [(100, 300), (133, 411), (150.2, 480.7)])
def test_clean_crop_never_cuts_a_line(two_column_page, top, bottom):
    lines = _text_lines(two_column_page)
    for pad in (None, 12, 20):
        rect = clean_crop(two_column_page, fitz.Rect(0, top, 612, bottom), pad)
        assert not _cut(lines, rect), (pad, rect)


def test_padded_crop_keeps_padding_and_sidebar(two_column_page):
    rect = clean_crop(two_column_page, fitz.Rect(0, 110, 612, 300), 20)
    inside = [ln for ln in _text_lines(two_column_page) if rect.contains(ln)]
    assert min(ln.x0 for ln in inside) - rect.x0 == pytest.approx(20, abs=0.5)   # even side padding
    assert rect.x1 >= 570 + 19                                                      # the shaded sidebar is kept


def _render(tmp_path, ink_boxes):
    image = Image.new("RGB", (1320, 660), "white")
    draw = ImageDraw.Draw(image)
    for box in ink_boxes:
        draw.rectangle(box, fill="black")
    path = tmp_path / "zoom.png"
    image.save(path)
    anchors = {"Label": (0.30, 0.48, 0.40, 0.52)}
    return Render("zoom", path, 1320, 660, anchors)


def test_callout_keeps_default_spot_when_empty(tmp_path):
    render = _render(tmp_path, [])
    (x, y), = place_callouts((Callout("Label", "text"),), render)
    assert x == pytest.approx(0.48) and y == pytest.approx(0.5)


def test_callout_moves_off_text(tmp_path):
    # Text right of the label where the default marker would go
    render = _render(tmp_path, [(560, 290, 760, 370)])
    (x, y), = place_callouts((Callout("Label", "text"),), render)
    px, py = x * 1320, y * 660
    assert not (560 - 42 < px < 760 + 42 and 290 - 42 < py < 370 + 42)


def test_explicit_offset_is_kept(tmp_path):
    render = _render(tmp_path, [(560, 290, 760, 370)])
    (x, _), = place_callouts((Callout("Label", "text", dx=0.2),), render)
    assert x == pytest.approx(0.6)


def test_gold_rules_do_not_count_as_text(tmp_path):
    image = Image.new("RGB", (1320, 660), "white")
    ImageDraw.Draw(image).rectangle((560, 325, 760, 333), fill=(183, 137, 47))   # a card's gold rule
    path = tmp_path / "zoom.png"
    image.save(path)
    render = Render("zoom", path, 1320, 660, {"Label": (0.30, 0.48, 0.40, 0.52)})
    (x, _), = place_callouts((Callout("Label", "text"),), render)
    assert x == pytest.approx(0.48)                                           # stays at the default spot


def test_offset_from_the_left_edge_and_below(tmp_path):
    """Calendar markers: the same corner of every day cell, whatever the label's length."""
    render = _render(tmp_path, [(560, 290, 760, 370)])
    (x, y), = place_callouts((Callout("Label", "text", dx=0.1, dy=0.03, from_left=True),), render)
    assert x == pytest.approx(0.40) and y == pytest.approx(0.53)
