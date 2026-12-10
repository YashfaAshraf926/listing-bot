"""Christmas Paper Roll Craft: counts, pages and links, and the art clean-up (synthetic sheets)."""
import numpy as np
import pytest
from PIL import Image

from bot.generators.products import match_archetype
from bot.generators.products import rollcraft_art as ra
from bot.generators.products import rollcraft_content as rc
from bot.generators.products import rollcraft_suite as rs


def test_twelve_characters_each_with_its_own_sheet_slot():
    assert len(rc.CHARACTERS) == 12
    assert len({c.key for c in rc.CHARACTERS}) == 12
    assert len({(c.head_sheet, c.head_slot) for c in rc.CHARACTERS}) == 12
    assert len({(c.body_sheet, c.body_slot) for c in rc.CHARACTERS}) == 12
    assert {p.key for p in rc.PAPERS} == {"letter", "a4"}


def test_pages_colored_then_black_and_white_then_diy():
    pages = rs.page_list()
    assert rs.page_count() == 3 + 12 + 12 + 1 == 28
    crafts = [p for p in pages if p.kind == "craft"]
    assert [p.bw for p in crafts] == [False] * 12 + [True] * 12
    assert rs.page_number("santa") == 4 and rs.page_number("santa-bw") == 16
    assert pages[-1].kind == "diy"
    assert rs.BUYER_FILES == ("Christmas-Paper-Roll-Craft-US-Letter.pdf", "Christmas-Paper-Roll-Craft-A4.pdf")


def test_keyword_maps_to_the_roll_craft():
    archetype, fmt, _ = match_archetype("christmas toilet paper roll craft printable")
    assert archetype is not None and archetype.key == "paper-roll-craft" and fmt == "pdf"


def test_line_art_is_pure_black_and_white():
    rgb = np.full((10, 10, 3), 250, np.uint8)
    rgb[2, 2] = 30                 # a line
    rgb[5, 5] = (245, 235, 215)    # a cream fill
    rgb[7, 7] = 200                # light gray shading
    out = ra.to_line_art(rgb)
    assert out[2, 2, 0] == 0 and out[5, 5, 0] == 255 and out[7, 7, 0] == 255


def test_head_boxes_find_four_heads_in_reading_order():
    sheet = np.full((400, 400, 3), 255, np.uint8)
    for (x, y) in ((40, 40), (240, 40), (40, 240), (240, 240)):
        sheet[y:y + 120, x:x + 120] = (200, 40, 40)
    sheet[20:30, 90:110] = (210, 170, 60)          # a small halo above the first head joins it
    boxes = ra.head_boxes(sheet)
    assert [(b[0] > 200, b[1] > 200) for b in boxes] == [(False, False), (True, False), (False, True), (True, True)]
    assert boxes[0][1] == 20                        # the halo is inside the first head's box


def test_background_key_never_leaks_into_white_parts_of_the_figure():
    """A white mitten inside a brown outline with a 2 px gap (fuzzy fur) keeps its white."""
    panel = np.full((300, 600, 3), 252, np.uint8)
    panel[100:220, 200:400] = (90, 50, 30)          # outline
    panel[104:216, 204:396] = 250                   # white mitten inside
    panel[150:152, 200:204] = 252                   # a thin gap in the outline
    mask = ra.background_mask(panel)
    assert mask[10, 10] and mask[290, 590]          # the paper is background
    assert not mask[160, 300]                       # the mitten is not


def test_colored_wash_background_is_keyed():
    panel = np.full((200, 400, 3), (200, 242, 228), np.uint8)    # mint wash
    panel[:8] = 255                                              # a thin white strip at the top
    panel[60:180, 120:280] = (40, 130, 70)                       # a green sweater
    mask = ra.background_mask(panel)
    assert mask[100, 10] and mask[3, 200] and not mask[120, 200]


def test_wrap_is_true_size_with_glue_tab(monkeypatch):
    panel = np.full((200, 480, 3), 252, np.uint8)
    panel[60:200, 160:320] = (180, 30, 40)
    monkeypatch.setattr(ra, "body_panel", lambda c, bw: panel)
    img = ra.wrap_image(rc.BY_KEY["santa"], False, dpi=100)
    assert img.size == (round((rc.ROLL_AROUND + rc.GLUE_TAB) * 100), round(rc.ROLL_H * 100))
    top = np.array(img)[5, 50].astype(int)
    assert np.abs(top - np.array(ra._hex(rc.BY_KEY["santa"].base))).max() < 25    # filled with Santa's red


def test_missing_art_names_the_file(monkeypatch, tmp_path):
    monkeypatch.setattr(ra, "ART", tmp_path)
    with pytest.raises(ra.ArtError, match="heads-1.jpg"):
        ra.head_piece(rc.BY_KEY["santa"], False)


def test_blank_label_paints_printed_text_plain():
    """Rule 11: the glue stick's brand print in m1 becomes plain label color."""
    rgb = np.full((60, 60, 3), (230, 200, 40), np.uint8)     # yellow label
    rgb[20:30, 15:45] = (20, 20, 20)                          # printed brand letters
    rgb[:, :5] = (90, 60, 40)                                 # wood outside the box stays
    out = ra.blank_label(rgb, (10, 10, 50, 50))
    assert np.abs(out[25, 30].astype(int) - (230, 200, 40)).max() < 12
    assert (out[:, :5] == (90, 60, 40)).all()


def test_gallery_is_images_02_to_10_in_upload_order():
    from bot.generators.products import rollcraft_gallery as g
    names = [n for n, _build in g.IMAGES]
    assert [int(n[:2]) for n in names] == list(range(2, 11))
    assert len(set(names)) == 9
    assert g.VIDEO_IMAGES[0] == 1 and set(g.VIDEO_IMAGES) <= set(range(1, 11))


def test_closeup_and_sizes_numbers_come_from_the_content():
    from bot.generators.products import rollcraft_gallery as g
    assert dict((t, d) for t, d, _p in g.CALLOUTS)["Body wrap"] == f"{rc.ROLL_AROUND:g} in around the roll"
    assert all(0 < fx < 1 and 0 < fy < 1 for _t, _d, (fx, fy) in g.CALLOUTS)
