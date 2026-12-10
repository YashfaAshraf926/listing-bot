"""Christmas Wreath Craft: counts, pages, sizes, the big-wreath split and the art clean-up (synthetic sheets)."""
import numpy as np
from PIL import Image

from bot.generators.products import bingo_content as bc
from bot.generators.products import match_archetype
from bot.generators.products import wreath_art as wa
from bot.generators.products import wreath_content as wc
from bot.generators.products import wreath_suite as ws
from bot.language import trademark_names


def test_seventy_two_unique_decorations_from_real_art():
    assert len(wc.DECORATIONS) == 72 >= 70
    assert len({d.key for d in wc.DECORATIONS}) == 72
    assert all(k in bc.BY_KEY for k in wc.BINGO_KEYS) and len(set(wc.BINGO_KEYS)) == 48
    assert sum(d.source == "extras" for d in wc.DECORATIONS) == 12
    assert sum(d.source == "tag" for d in wc.DECORATIONS) == 12
    assert len(wc.BOWS) == 4 and {b.slot for b in wc.BOWS} == {0, 1, 2, 3}
    for look in wc.LOOK.values():
        assert set(look) <= set(wc.DECO_BY_KEY)


def test_no_trademarked_names_in_the_buyer_text():
    words = " ".join([d.label for d in wc.DECORATIONS] + list(wc.TAGS) + list(wc.SAMPLE_NAMES)
                     + [b.name for b in wc.BASES] + [b.name for b in wc.BOWS])
    assert not trademark_names(words)


def test_pages_colored_then_black_and_white():
    pages = ws.page_list()
    assert ws.page_count() == 3 + 2 * 21 == 45
    assert len({p.key for p in pages}) == len(pages)
    crafts = pages[3:]
    assert [p.bw for p in crafts] == [False] * 21 + [True] * 21
    assert sum(p.kind == "quarter" for p in crafts) == 16
    decos = [k for p in crafts if p.kind == "deco" and p.size == "big" and not p.bw for k in p.decos]
    assert decos == [d.key for d in wc.DECORATIONS]
    small = [k for p in crafts if p.kind == "deco" and p.size == "small" and not p.bw for k in p.decos]
    assert small == decos
    assert ws.BUYER_FILES == ("Christmas-Wreath-Craft-US-Letter.pdf", "Christmas-Wreath-Craft-A4.pdf")


def test_every_piece_fits_the_printable_area_of_both_papers():
    width = min(p.w - 2 * p.margin for p in wc.PAPERS)
    pad = 2 * wa.QUARTER_PAD / wc.BIG_DPI
    assert wc.BIG_D / 2 + wc.TAB + pad <= width                 # a quarter plus its tab
    assert wc.SMALL_D <= width and wc.BIG_BANNER <= width
    assert 2 * wc.BIG_BOW * 0.835 + 0.25 <= width               # 2 bows across (the widest, gold, is 0.834 wide per height)
    assert 3 * wc.BIG_PIECE <= width and 6 * wc.SMALL_PIECE <= width


def test_quarters_tile_the_wreath_and_each_has_one_tab():
    size, tab = 2700, 80
    boxes = {q: wa.quarter_geometry(q, size, tab) for q, _ in wc.QUARTERS}
    for q, (x0, y0, x1, y1) in boxes.items():
        assert sorted([x1 - x0, y1 - y0]) == [size // 2, size // 2 + tab]
    assert sorted(wa.TAB_OF.values()) == list("ABCD")
    for letter, (qa, qb, _axis, _side) in wa.JOINTS.items():      # every joint: one tab, under the other quarter
        assert [wa.TAB_OF[qa] == letter, wa.TAB_OF[qb] == letter].count(True) == 1


def test_keyword_maps_to_the_wreath_craft():
    archetype, fmt, _ = match_archetype("christmas wreath craft for kids printable")
    assert archetype is not None and archetype.key == "wreath-craft" and fmt == "pdf"


def test_line_art_is_pure_black_and_white():
    rgb = np.full((10, 10, 3), 250, np.uint8)
    rgb[2, 2] = 30
    rgb[5, 5] = (230, 230, 228)      # gray paper shading goes
    out = wa.line_art(rgb)
    assert out[2, 2, 0] == 0 and out[5, 5, 0] == 255


def test_trace_turns_painted_shapes_into_hollow_outlines():
    rgb = np.full((200, 200, 3), 255, np.uint8)
    rgb[50:150, 50:150] = (40, 110, 60)                          # a painted green square
    out = wa.trace(rgb)[..., 0]
    assert out[100, 100] == 255                                  # its middle is left to color
    assert out[50:53, 50:150].min() < 80                         # its edge is a line
    assert set(np.unique(out[0:20, 0:20])) == {255}


def test_grid_boxes_and_sticker_cut_shape():
    sheet = np.full((400, 400, 3), 255, np.uint8)
    for x, y in ((40, 40), (240, 40), (40, 240), (240, 240)):
        sheet[y:y + 120, x:x + 120] = (200, 40, 40)
    boxes = wa.grid_boxes(sheet, 2, 2)
    assert [(b[0] > 200, b[1] > 200) for b in boxes] == [(False, False), (True, False), (False, True), (True, True)]
    piece = wa.sticker(sheet[20:180, 20:180].copy())
    alpha = np.array(piece.getchannel("A"))
    assert alpha[alpha.shape[0] // 2, alpha.shape[1] // 2] == 255 and alpha[0, 0] == 0


def test_word_tags_fit_their_words():
    for i, words in enumerate(wc.TAGS):
        img = wa.tag_image(words, i, bw=i % 2 == 1, size=320)
        assert isinstance(img, Image.Image) and img.width == 320
    assert wa._tag_lines("Jingle All the Way") == ["Jingle All", "the Way"]


def test_gallery_images_02_to_10_in_order():
    from bot.generators.products import wreath_gallery as wg
    assert [int(name[:2]) for name, _ in wg.IMAGES] == list(range(2, 11))
    assert len({name for name, _ in wg.IMAGES}) == 9
    assert set(wg.VIDEO_IMAGES) <= set(range(1, 11))
    assert len(wg.RING_G) == 24 and set(wg.RING_G) <= set(wc.DECO_BY_KEY)


def test_gallery_clears_the_paper_but_keeps_white_inside_pieces():
    from bot.generators.products import wreath_gallery as wg
    img = np.full((100, 100, 3), 255, np.uint8)
    img[20:80, 20:80] = (30, 120, 60)              # a green piece
    img[45:55, 45:55] = 255                        # a white spot inside it (no path to the border)
    alpha = np.array(wg._on_white_img(Image.fromarray(img)).getchannel("A"))
    assert alpha[2, 2] == 0 and alpha[30, 30] == 255
    ring = np.full((100, 100, 3), 255, np.uint8)
    ring[10:90, 10:90] = (30, 120, 60)
    ring[40:60, 40:60] = 255                       # the center hole is cleared too
    assert np.array(wg._on_white_img(Image.fromarray(ring)).getchannel("A"))[50, 50] == 0


def test_gallery_sticker_has_no_paper_box():
    from bot.generators.products import wreath_gallery as wg
    piece = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    piece.paste((200, 40, 40, 255), (60, 60, 140, 140))
    out = wg._cut(piece, 200, 4)
    alpha = np.array(out.getchannel("A"))
    assert alpha[0, 0] == 0 and alpha[out.height // 2, out.width // 2] == 255
