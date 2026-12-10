"""Wedding Seating Chart Template Suite: art cut-outs, layouts that fit every size, true listing claims."""
from __future__ import annotations

import numpy as np
import pytest

from bot.generators.products import seating_art as art
from bot.generators.products import seating_content as sc
from bot.generators.products import seating_design as sd
from bot.generators.products import seating_suite as ss


def test_color_to_alpha_removes_white_without_halo():
    rgb = np.array([[[255, 255, 255], [250, 251, 249], [110, 31, 47], [235, 200, 205]]], np.uint8)
    rgba = art.color_to_alpha(rgb)
    assert rgba[0, 0, 3] == 0 and rgba[0, 1, 3] == 0              # paper and JPEG noise: fully clear
    for i in (2, 3):                                              # paint looks exactly the same over white
        a = rgba[0, i, 3] / 255
        over_white = rgba[0, i, :3] * a + 255 * (1 - a)
        assert np.allclose(over_white, rgb[0, i], atol=1.5)


def test_shapes_in_keeps_whole_shapes():
    rgb = np.full((100, 100, 3), 255, np.uint8)
    rgb[10:20, 10:20] = 0                                         # shape centered top-left
    rgb[60:90, 40:95] = 0                                         # shape centered bottom-right
    mask = art.shapes_in(rgb, ((0, 50, 100, 100),))
    assert mask[70, 60] and mask[60, 94] and not mask[15, 15]


@pytest.mark.parametrize("size", sc.SIZES, ids=lambda s: s.key)
@pytest.mark.parametrize("words", (sc.SAMPLE, sc.BLANK), ids=lambda w: w.key)
def test_every_chart_fits(size, words):
    s = size.w / 18
    for chart in sd.charts(words, size, sc.THEMES[0]):
        assert chart.name_pt >= sd.MIN_NAME_PT * s
        for t in chart.texts:
            for line in t.lines:                                  # no line wider than its box
                assert sd.text_width(line, t.font, t.size, t.variant, t.tracking, t.caps) <= t.w + 1e-6, (chart.key, line)
            assert 0 < t.x and t.x + t.w < chart.w and 0 < t.y and t.y + t.h < chart.h


def test_arch_grid_stays_inside_the_arch():
    size = sc.SIZE_BY_KEY["18x24"]
    for layout in sd.LAYOUTS:
        chart = sd.chart("arch", layout, size, sc.THEMES[0], sc.SAMPLE)
        body = [t for t in chart.texts if t.role in ("guests", "table", "guest", "letter", "table-no")]
        for t in body:
            assert t.x >= sd.arch_x(chart.frame, t.y) + 0.3, (layout, t.lines[0])


def test_grid_and_swag_never_overlap():
    for shape, _n in sc.SHAPES:
        chart = sd.chart(shape, 30, sc.SIZE_BY_KEY["18x24"], sc.THEMES[0], sc.SAMPLE)
        swag = next(a for a in chart.art if a.name == "swag")
        assert max(t.y + t.h for t in chart.texts) < swag.y


def test_tables_and_guests():
    for n in sc.TABLE_COUNTS:
        groups = sc.tables(n, sc.SAMPLE)
        assert len(groups) == n and all(8 <= len(g) <= sc.MAX_NAMES for g in groups)
        names = [x for g in groups for x in g]
        assert len(set(names)) == len(names)
    assert all(g == ["Guest Name"] * sc.MAX_NAMES for g in sc.tables(6, sc.BLANK))
    pairs = sc.alphabetical(sc.SAMPLE)
    assert [p[0].split()[-1] for p in pairs] == sorted(p[0].split()[-1] for p in pairs)


def test_suite_counts_and_names():
    assert sc.TABLE_COUNTS == (6, 9, 12, 15, 20, 25, 30) and sc.MAX_NAMES == 10
    assert [t.key for t in sc.THEMES] == ["burgundy", "sage", "blue"]
    assert ss.print_name(sc.SIZE_BY_KEY["18x24"]) == "Seating-Chart-Print-18x24.pdf"
    assert ss.print_name(sc.SIZE_BY_KEY["a1"], sample=True) == "Seating-Chart-Sample-A1.pdf"
    assert len(ss.all_charts(sc.SAMPLE, sc.SIZES[0])) == 48
    assert len(sd.size_pages(sc.SAMPLE, sc.SIZES[0])) == ss.SeatingSuiteBuilder.pages == 51


def test_listing_claims_match_the_files():
    from bot.generators.products.seating_listing import listing_content
    content = listing_content()
    assert len(content.slots) == 10 and len({s.template for s in content.slots}) == 10
    thumb = content.slots[0].values
    assert thumb["seal"] == (str(max(sc.TABLE_COUNTS)), "Tables")
    assert thumb["colors_label"] == f"{len(sc.THEMES)} Colors"
    tables = content.slots[2].values
    assert len(tables["renders"]) == len(sc.TABLE_COUNTS) + 1


def _fits(page):
    for t in page.texts:
        for line in t.lines:
            assert sd.text_width(line, t.font, t.size, t.variant, t.tracking, t.caps) <= t.w + 1e-6, (page.key, line)
        assert 0 < t.x and t.x + t.w < page.w and 0 < t.y and t.y + t.h < page.h, (page.key, t.lines)


@pytest.mark.parametrize("words", (sc.SAMPLE, sc.BLANK), ids=lambda w: w.key)
def test_extras_fit(words):
    pages = sd.extras(words)
    assert len(pages) == len(sc.THEMES) * (sc.MAX_TABLES + 4)
    for page in pages:
        _fits(page)
    numbers = [p for p in pages if p.shape == "number"]
    assert sorted({p.texts[1].lines[0] for p in numbers}, key=int) == [str(n) for n in range(1, sc.MAX_TABLES + 1)]


def test_card_sheets_have_marks_and_upside_down_tent_backs():
    escort = sd.card_sheet("escort", sc.LETTER, sc.THEMES[0], sc.SAMPLE)
    place = sd.card_sheet("place", sc.A4, sc.THEMES[0], sc.SAMPLE)
    assert len([t for t in escort.texts if t.role == "guest"]) == 10
    assert len([t for t in place.texts if t.role == "guest" and t.rotate]) == 4
    assert any(ln.dash for ln in place.lines) and not any(ln.dash for ln in escort.lines)
    for sheet in (escort, place):                         # marks stay outside the cards, inside the paper
        assert all(0 < min(ln.x1, ln.x2) and max(ln.x1, ln.x2) < sheet.w for ln in sheet.lines)


@pytest.mark.parametrize("size", sc.SIZES, ids=lambda s: s.key)
def test_welcome_sign_words_sit_inside_the_arch(size):
    page = sd.welcome_sign(size, sc.THEMES[0], sc.SAMPLE)
    _fits(page)
    arch = page.art[0]
    for t in page.texts:
        assert arch.x + arch.w * 0.27 <= t.x and t.x + t.w <= arch.x + arch.w * 0.73
        assert arch.y + arch.h * 0.25 <= t.y and t.y + t.h <= arch.y + arch.h * 0.95


def test_decks_one_size_each_and_slide_counts():
    decks = ss.deck_pages()
    assert len(decks) == 7 and next(iter(decks)).endswith("18 x 24 in")
    counts = ss.SeatingSuiteBuilder().deck_slide_counts()
    assert list(counts.values()) == [51, 51, 51, 51, 90, 6, 6]
    for _label, (_name, pages) in decks.items():
        assert len({(round(p.w, 3), round(p.h, 3)) for p in pages}) == 1


def test_write_deck_makes_editable_text_boxes(tmp_path):
    from pptx import Presentation
    from PIL import Image
    from bot.generators.products import seating_office as office
    art = {}
    for name in sd.ART_ASPECT:
        art[name] = tmp_path / f"{name}.png"
        Image.new("RGBA", (40, 30), (110, 31, 47, 255)).save(art[name])
    pages = [sd.card_sheet("place", sc.LETTER, sc.THEMES[0], sc.SAMPLE),
             sd.chart("arch", 6, sc.SIZE_BY_KEY["18x24"], sc.THEMES[0], sc.SAMPLE)]
    with pytest.raises(ValueError):                       # one page size per deck
        office.write_deck(tmp_path / "mixed.pptx", pages, art)
    path = tmp_path / "arch.pptx"
    assert office.write_deck(path, pages[1:], art) == 1
    prs = Presentation(path)
    assert round(prs.slide_width / 914400, 3) == 18 and round(prs.slide_height / 914400, 3) == 24
    boxes = [sh for sh in prs.slides[0].shapes if sh.has_text_frame and sh.text_frame.text]
    assert len(boxes) == len(pages[1].texts)
    fonts = {r.font.name for sh in boxes for p in sh.text_frame.paragraphs for r in p.runs}
    assert fonts == {"Pinyon Script", "Cormorant Garamond"}
    assert any(sh.name == "frame" and sh.shape_type == 5 for sh in prs.slides[0].shapes)    # freeform arch


def test_buyer_files_are_five_etsy_safe_names():
    import re
    assert len(ss.BUYER_FILES) == 5
    assert all(re.fullmatch(r"[A-Za-z0-9-]+\.(pdf|zip)", n) for n in ss.BUYER_FILES)


def test_slides_spacing_uses_each_fonts_natural_line_height():
    """Google Slides spaces lines as a multiple of the font's natural height: the decks must know it exactly."""
    from fontTools.ttLib import TTFont
    from bot.generators.products import seating_office as office
    for key, (_family, files) in sc.FONTS.items():
        font = TTFont(sd.FONTS_DIR / files["normal"])
        hhea = font["hhea"]
        natural = (hhea.ascent - hhea.descent + hhea.lineGap) / font["head"].unitsPerEm
        assert abs(office.NATURAL[key] - natural) < 0.002, key


def test_thank_you_page_has_a_labeled_button_for_every_deck():
    links = {label: f"https://docs.google.com/presentation/d/deck{i}/copy" for i, label in enumerate(ss.deck_pages())}
    spec = ss.SeatingSuiteBuilder().thank_you_page(links)
    assert [b.url for b in spec.buttons] == list(links.values())
    details = [b.detail for b in spec.buttons]
    assert len(set(details)) == len(details) == 7
    assert any("A1" in d for d in details) and "US Letter" in details and "A4" in details
    with pytest.raises(Exception):
        ss.SeatingSuiteBuilder().thank_you_page(dict(list(links.items())[:3]))
