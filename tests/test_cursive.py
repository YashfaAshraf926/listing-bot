"""Cursive Writing Worksheets (pdf): tracing engine, content, page layout and listing facts."""
from __future__ import annotations

import string

import numpy as np
import pytest

from bot.generators.products import cursive as cu
from bot.generators.products import cursive_content as cc
from bot.generators.products import find_entry, match_archetype
from bot.generators.products import cursive_art as ca
from bot.generators.products.cursive_trace import Trace, thin, trace_from_bitmap
from bot.generators.products.cursive_warmup import WARMUPS


# --- tracing engine ------------------------------------------------------------------------------

def test_thinning_turns_a_thick_bar_into_a_one_pixel_line():
    img = np.zeros((40, 120), dtype=bool)
    img[15:26, 10:110] = True
    skel = thin(img)
    rows = np.nonzero(skel)[0]
    assert skel.sum() > 80                                    # the line survives
    assert rows.max() - rows.min() <= 2                       # ...as a one-pixel center line
    assert 18 <= rows.mean() <= 22


def test_bitmap_trace_is_in_em_units_from_the_baseline():
    gray = np.full((300, 400), 255, dtype=np.uint8)
    gray[195:206, 50:350] = 0                                 # a stroke ending 100 px above y=300
    trace = trace_from_bitmap(gray, em_px=100, origin=(50, 300), text="-", width_em=3.0)
    pts = np.array([p for path in trace.paths for p in path])
    assert pts[:, 0].min() >= -0.05 and pts[:, 0].max() <= 3.05
    assert np.allclose(pts[:, 1], -1.0, atol=0.06)            # 1 em above the baseline


def test_small_marks_become_single_dots():
    gray = np.full((200, 200), 255, dtype=np.uint8)
    gray[100:104, 100:104] = 0                                # an i-dot / period
    trace = trace_from_bitmap(gray, em_px=100, origin=(0, 150), text=".", width_em=1.0)
    assert len(trace.dots()) == 1


def test_dot_points_are_evenly_spaced_and_never_crowded():
    line = tuple((x / 100, 0.0) for x in range(0, 101))     # 1 em long
    trace = Trace("-", 1.0, (line, line))                     # drawn twice (overlap at a junction)
    pts = trace.dot_points(0.1)
    assert 10 <= len(pts) <= 12                               # the overlap adds no extra dots
    d = [np.hypot(a[0] - b[0], a[1] - b[1]) for i, a in enumerate(pts) for b in pts[i + 1:]]
    assert min(d) >= 0.06
    assert trace.dot_d(0.1).count("M") == len(pts)


# --- product wiring ------------------------------------------------------------------------------

@pytest.mark.parametrize("keyword", ["cursive writing worksheets", "cursive practice", "handwriting worksheets"])
def test_cursive_keywords_build_this_product(keyword):
    archetype, fmt, _ = match_archetype(keyword)
    assert fmt == "pdf" and archetype is not None and archetype.key == "cursive-worksheets"
    assert find_entry(keyword).name == "Cursive Writing Worksheets"


def test_five_files_blank_and_sample(tmp_path):
    source = find_entry("cursive writing worksheets").expected(tmp_path)
    names = [p.name for p in source.deliverables]
    assert len(names) == len(set(names)) == 5                 # Etsy: at most 5 files
    assert "Blank" in source.blank.parent.name and "Sample" in source.sample.parent.name
    assert {"Large Lines (US Letter)", "Large Lines (A4)", "Standard Lines (US Letter)", "Standard Lines (A4)"} <= {
        n.split(" - ", 1)[1][:-4] for n in names}


# --- content -------------------------------------------------------------------------------------

def test_every_letter_has_matching_practice_words():
    assert set(cc.LOWER_WORDS) == set(string.ascii_lowercase)
    assert set(cc.UPPER_WORDS) == set(string.ascii_uppercase)
    for letter, words in cc.LOWER_WORDS.items():
        assert all(letter in w for w in words), letter
    for letter, words in cc.UPPER_WORDS.items():
        assert all(w.startswith(letter) for w in words), letter


def test_list_pages_have_enough_items_for_standard_lines():
    assert all(len(words) >= cu.STANDARD.rows for _, words in cc.WORD_THEMES)
    assert all(len(joins) >= cu.STANDARD.rows // 2 for _, _, joins in cc.JOINS)


# --- layout (measured with a stand-in tracer, about as wide as the real font) --------------------------

EM_PER_CHAR = 0.46

class FakeTracer:
    def trace(self, text: str) -> Trace:
        return Trace(text, EM_PER_CHAR * len(text), ((( 0.0, 0.0), (EM_PER_CHAR * len(text), 0.0)),))


@pytest.fixture(scope="module", params=list(cu.VERSIONS), ids=list(cu.VERSIONS))
def pages(request):
    version = cu.VERSIONS[request.param]
    width = version.paper.width_in * cu.PT - 2 * cu.SIDE
    lay = cu.Layout(FakeTracer(), version.size, width, version.sample)
    return version, width, cu.build_pages(lay)


def test_page_count_and_unique_markers(pages):
    _version, _width, built = pages
    assert len(built) == cu.PAGES == 107
    kickers = [p.kicker for p in built]
    assert len(set(kickers)) == len(kickers)
    for a in kickers:                                         # a marker never hides inside another one
        assert not any(a != b and a in b for b in kickers), a
    assert [p.number for p in built] == list(range(1, cu.PAGES + 1))
    assert all(p.anchor for p in built) and len({p.anchor for p in built}) == len(built)


def test_rows_fill_the_page_and_stay_inside_it(pages):
    version, width, built = pages
    for page in built:
        if not page.rows:
            continue
        assert len(page.rows) == version.size.rows, page.title
        for row in page.rows:
            for item in row.items:
                w = EM_PER_CHAR * len(item.text) * version.size.cap_pt
                assert item.x >= cu.ROW_PAD - 0.01 and item.x + w <= width - cu.ROW_PAD + 0.01, (page.title, item.text)


def test_blank_has_no_handwriting_and_sample_has_it(pages):
    version, _width, built = pages
    inks = [i for p in built for r in p.rows for i in r.items if i.kind == "ink"]
    assert bool(inks) == version.sample


def test_letter_pages_follow_the_method(pages):
    _version, _width, built = pages
    page = next(p for p in built if p.kind == "letter" and p.letter == "g")
    first = page.rows[0].items
    assert first[0].kind == "solid" and all(i.kind == "trace" for i in first[1:])
    fade = next(r for r in page.rows if any(i.opacity < 1 for i in r.items))
    assert [i.opacity for i in fade.items if i.kind == "trace"] == list(cu.FADE)


def test_contents_sections_point_at_real_pages(pages):
    _version, _width, built = pages
    anchors = {p.anchor for p in built}
    assert all(anchor in anchors for _, anchor in cu.SECTIONS)


def test_row_pitch_leaves_room_between_rows():
    for paper in (cu.LETTER, cu.A4):
        for size in cu.SIZES:
            assert cu.row_pitch(paper, size) > size.ruling_pt + 8


# --- listing -------------------------------------------------------------------------------------

def test_listing_facts_come_from_the_generator():
    content = find_entry("cursive writing worksheets").listing_content(2027)
    assert len(content.slots) == 10 and len({s.template for s in content.slots}) == 10
    assert content.slots[0].values["pages"] == str(cu.PAGES)
    names = content.render_names()
    for slot in content.slots:
        assert slot.render_names() <= names, slot.name
    inside = {c[0]: c[1] for c in content.slots[5].values["captions"]}
    assert inside["Sentences"] == f"{len(cc.SENTENCES)} pages" and inside["Themed words"] == f"{len(cc.WORD_THEMES)} pages"
    assert inside["Warm-ups"] == f"{len(WARMUPS)} pages"
    assert content.slots[5].headline.startswith(str(cu.PAGES))
    files = content.slots[9].values["files"]
    assert len(files) == len(cu.VERSIONS) == 5
    strokes = content.slots[4].values["strokes"]
    assert len(strokes) == sum(len(patterns) for _, _, patterns in WARMUPS)


# --- v2: warm-ups, before and after, FAQ, section colors, light dots ------------------------------

def test_warmup_patterns_stay_on_the_ruling_and_inside_the_run():
    for _, _, patterns in WARMUPS:
        for pattern in patterns:
            trace = pattern.trace(10.0)
            pts = np.array([p for path in trace.paths for p in path])
            assert len(trace.dot_points(0.07)) > 40, pattern.name          # enough dots to trace
            assert pts[:, 1].min() >= -1.02 and pts[:, 1].max() <= 0.52, pattern.name   # top line .. descender
            assert pts[:, 0].min() >= -0.2 and pts[:, 0].max() <= 10.05, pattern.name


def test_warmup_pages_trace_part_of_each_row(pages):
    version, _width, built = pages
    warm = [p for p in built if p.kind == "warmup"]
    assert len(warm) == len(WARMUPS) == 3
    for page in warm:
        assert len(page.rows) == version.size.rows
        for row in page.rows:
            traces = [i for i in row.items if i.kind == "trace"]
            assert len(traces) == 1
            pencil = [i for i in row.items if i.kind == "pencil"]
            assert bool(pencil) == version.sample
            if pencil:                                                  # the learner carried on past the dots
                assert pencil[0].trace.width > traces[0].trace.width


def test_before_and_after_page(pages):
    version, _width, built = pages
    page = next(p for p in built if p.kind == "beforeafter")
    assert len(page.panels) == 4 and not page.rows
    kinds = [i.kind for row in page.panels for i in row.items]
    assert kinds == (["print", "print", "ink", "ink"] if version.sample else [])
    assert [r.label for r in page.panels] == list(cu.BEFORE_AFTER_LABELS) * 2


def test_new_pages_are_in_the_contents_in_page_order(pages):
    _version, _width, built = pages
    numbers = cu.page_numbers(built)
    order = [numbers[anchor] for _, anchor in cu.SECTIONS]
    assert order == sorted(order)
    assert {"faq", "warmup-1", "before-after"} <= {anchor for _, anchor in cu.SECTIONS}


def test_every_section_has_its_color_and_first_page_art(pages):
    _version, _width, built = pages
    by_anchor = {p.anchor: p for p in built}
    for _, anchor, theme, art in cu.SECTION_STYLE:
        assert theme in cu.THEMES and art in ca.CHARACTERS
        assert by_anchor[anchor].art == art and by_anchor[anchor].theme == theme
    letters = [p for p in built if p.kind == "letter"]
    assert {p.theme for p in letters if p.case == "lower"} == {"coral"}
    assert {p.theme for p in letters if p.case == "upper"} == {"violet"}
    assert [p.sticker for p in letters] == list(range(52))           # a sticker on every letter tile
    assert all(not p.art for p in letters if p.letter not in ("a", "A"))   # art never near the writing rows


def test_tracing_dots_are_light_gray_but_visible_and_the_model_is_dark():
    def lum(hex_: str) -> float:
        r, g, b = (int(hex_.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
        return 0.2126 * r + 0.7152 * g + 0.0722 * b
    faintest = 255 - min(cu.FADE) * (255 - lum(cu.DOT_COLOUR))         # the lightest fading copy on white
    assert 140 <= lum(cu.DOT_COLOUR) <= 175                             # light gray, not slate
    assert faintest <= 215                                              # still prints visibly
    assert lum(cu.INK) < 70                                             # the solid model letter stays dark


def test_faq_is_complete():
    assert len(cc.FAQ) == 8 and all(q.endswith("?") and len(a) > 40 for q, a in cc.FAQ)


# --- the owner's art (numpy-only cut-out) --------------------------------------------------------

def test_label_regions_finds_separate_shapes():
    mask = np.zeros((20, 30), dtype=bool)
    mask[2:6, 2:6] = True
    mask[10:15, 20:28] = True
    mask[2:4, 10:25] = True
    labels = ca.label_regions(mask)
    assert len(np.unique(labels[mask])) == 3 and (labels[~mask] == 0).all()


def test_outside_white_keeps_white_inside_a_closed_outline():
    white = np.ones((30, 30), dtype=bool)
    white[5, 5:25] = white[24, 5:25] = white[5:25, 5] = white[5:25, 24] = False   # a closed square outline
    outside = ca.outside_white(white)
    assert outside[0, 0] and outside[29, 29] and not outside[15, 15]


def test_cut_out_removes_outside_white_only():
    img = np.full((60, 60, 3), 255, dtype=np.uint8)
    img[10:50, 10:50] = (40, 40, 40)                                 # dark outline box...
    img[14:46, 14:46] = (255, 255, 255)                             # ...with a white middle (like an eye)
    alpha = np.asarray(ca.cut_out(ca.Image.fromarray(img)).getchannel("A"))
    assert alpha[2, 2] == 0 and alpha[30, 30] == 255 and alpha[12, 30] == 255


def test_frame_stickers_move_without_stretching():
    h = 1000.0
    assert ca.frame_y(100, h, 300) == 100                            # top row stays
    assert ca.frame_y(900, h, 300) == 1200                           # bottom row moves down
    assert 500 < ca.frame_y(500, h, 300) < 800                       # sides spread out between


def test_owner_art_is_present():
    assert ca.has_owner_art(), "assets/cursive needs k1..k6"
