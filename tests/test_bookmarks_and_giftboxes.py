"""Library Card Bookmarks and Printable Gift Box Templates: content, layout math and geometry."""
from __future__ import annotations

import xml.etree.ElementTree as ET

import pytest

from bot.catalog import FORMAT_PDF, classify
from bot.generators.products import bookmark_content as bc
from bot.generators.products import bookmark_suite as bs
from bot.generators.products import giftbox_content as gc
from bot.generators.products import giftbox_dielines as gd
from bot.generators.products import giftbox_suite as gs
from bot.generators.products import match_archetype


# --- keywords ---------------------------------------------------------------------------------------------
def test_bookmark_keyword_is_a_printable_not_a_card_design():
    assert classify({"library", "card", "bookmark"})[0] == FORMAT_PDF
    assert classify({"birthday", "card"})[0] == "manual"          # plain card designs stay manual
    assert match_archetype("library card bookmark")[0].key == "library-card-bookmarks"


def test_gift_box_keyword_matches_its_builder():
    assert match_archetype("printable gift box template")[0].key == "gift-box-templates"


# --- bookmarks ---------------------------------------------------------------------------------------------
def test_thirty_designs_with_unique_titles():
    assert len(bc.DESIGNS) == 30 and bc.QUOTE_COUNT == 24 and bc.USEFUL_COUNT == 6
    assert len({d.title for d in bc.DESIGNS}) == 30
    assert {d.motif for d in bc.DESIGNS} == set(bc.MOTIFS)


@pytest.mark.parametrize("size", bc.SIZES)
def test_every_size_fills_the_grid_and_whole_sheets(size):
    assert size.cols * size.w == pytest.approx(bc.GRID_W)
    assert size.rows * size.h == pytest.approx(bc.GRID_H)
    assert len(bc.DESIGNS) % size.per_sheet == 0                      # no repeated designs to fill a sheet
    sheets = bc.sheets(size)
    assert [d.key for chunk in sheets for d in chunk] == [d.key for d in bc.DESIGNS]


@pytest.mark.parametrize("paper", bc.PAPERS)
def test_grid_fits_print_safe_margins(paper):
    assert paper.left >= 0.38 and paper.top >= 0.5


def test_card_box_is_on_the_page_and_matches_the_size():
    for paper in bc.PAPERS:
        for size in bc.SIZES:
            x0, y0, x1, y1 = bs.card_box(paper, size, size.per_sheet - 1)
            assert 0 < x0 < x1 < 1 and 0 < y0 < y1 < 1
            assert (x1 - x0) * paper.w == pytest.approx(size.w)
            assert (y1 - y0) * paper.h == pytest.approx(size.h)


def test_page_count_and_contents():
    assert bs.page_count() == 2 + sum(s.sheets + 1 for s in bc.SIZES) == 12
    assert all(1 <= t["page"] <= bs.page_count() for t in bs.toc())


def test_sample_due_dates_stay_in_range():
    for card in range(1, 31):
        for n in (2, 4, 5):
            rows = bs.due_entries(False, n, card)
            assert len(rows) == n and all(d in bc.SAMPLE_DUE for d, _b in rows)


# --- gift boxes -------------------------------------------------------------------------------------------
def test_template_count():
    assert gc.TEMPLATE_COUNT == len(gc.STYLES) * len(gc.PATTERNS) == 78
    assert gs.page_count() == gs.INFO_PAGES + 78 + 1


@pytest.mark.parametrize("style", [s.key for s in gc.STYLES])
@pytest.mark.parametrize("paper", gc.PAPERS)
def test_every_dieline_fits_every_paper(style, paper):
    d = gd.dieline(style)
    assert gd.fits(d, paper)
    at = gs.placement(style, paper)
    assert at["x"] >= paper.margin - 1e-6 and at["y"] >= paper.head - 1e-6


def test_tuck_box_dimensions():
    net = gd.tuck_box(2.25, 2.25, 2.25)
    xs = [p[0] for p in net.outline]
    assert max(xs) - min(xs) == pytest.approx(gd.GLUE + 4 * 2.25)
    assert net.face == (gd.GLUE + 2 * 2.25, 2.25 + gd.TUCK, 2.25, 2.25)     # the full panel opposite the glue flap


def test_arc_bulges_the_right_way():
    up = gd._arc((0, 0), (3, 0), 0.8)
    down = gd._arc((0, 0), (3, 0), -0.8)
    assert min(y for _x, y in up) == pytest.approx(-0.8, abs=0.01)
    assert max(y for _x, y in down) == pytest.approx(0.8, abs=0.01)
    assert up[-1] == pytest.approx((3, 0))


def test_pillow_box_height():
    d = gd.dieline("pillow")
    assert d.height == pytest.approx(5 + 2 * 0.85, abs=0.01)


def test_lid_is_bigger_than_its_base():
    lid, base = gd.dieline("lid").nets
    assert lid.face[2] > base.face[2] and lid.face[3] > base.face[3]


@pytest.mark.parametrize("style", [s.key for s in gc.STYLES])
def test_cut_files_are_valid_true_size_svg(style):
    d = gd.dieline(style)
    root = ET.fromstring(gd.cut_file(d).split("\n", 1)[1])
    w = float(root.get("width").removesuffix("in"))
    assert w == pytest.approx(d.height if d.rotate else d.width, abs=0.001)
    ids = {g.get("id") for g in root.iter("{http://www.w3.org/2000/svg}g")}
    assert {"cut", "score"} <= ids


def test_face_box_is_inside_the_page():
    for style in (s.key for s in gc.STYLES):
        for paper in gc.PAPERS:
            x0, y0, x1, y1 = gs.face_box(style, paper)
            assert 0 < x0 < x1 < 1 and 0 < y0 < y1 < 1


def test_tags_use_wording_for_their_occasion():
    assert "Merry" in gd.tag_svg(gc.BY_PATTERN["tartan"], "t")
    assert "Merry" not in gd.tag_svg(gc.BY_PATTERN["dots"], "t")


def test_every_template_page_is_linked():
    numbers = {gs.page_number(s.key, p.key) for s in gc.STYLES for p in gc.PATTERNS}
    assert numbers == set(range(gs.INFO_PAGES + 1, gs.INFO_PAGES + 79))


@pytest.mark.parametrize("style", [s.key for s in gc.STYLES])
def test_label_panel_is_a_full_panel_clear_of_the_glue_flap(style):
    d = gd.dieline(style)
    net = d.nets[0]
    fx, fy, fw, fh = net.face
    xs = [p[0] for p in net.outline]
    glue_right = max((max(x for x, _y in g) for g in net.glue if min(x for x, _y in g) < 0.01), default=0)
    assert fx >= glue_right + fw * 0.5 or style == "lid"            # never the panel next to the glue flap
    assert min(xs) < fx and fx + fw <= max(xs) + 1e-6


# --- owner rule: printable-only products get no Thank You PDF ------------------------------------------------
def test_printable_only_products_ship_their_own_files():
    from types import SimpleNamespace

    from bot.publish import is_direct_download
    printable = SimpleNamespace()
    assert is_direct_download(printable, None, {})                               # PDFs only
    assert not is_direct_download(printable, None, {"Tracker": "t.xlsx"})        # + Google Sheet: keeps it
    assert not is_direct_download(printable, "application/vnd.google-apps.presentation", {})   # Slides
    assert is_direct_download(SimpleNamespace(direct_download=True), "x", {})


@pytest.mark.parametrize("names", [bs.BUYER_FILES, gs.BUYER_FILES])
def test_no_thank_you_pdf_in_printable_downloads(names):
    assert names and not any("thank" in n.lower() for n in names)
    assert len(names) <= 5


def test_printable_only_default_download_uses_etsy_safe_names(tmp_path):
    from bot.publish import DriveError, copy_buyer_files, etsy_safe_name
    assert etsy_safe_name("Cursive Writing - Large Lines (A4).pdf") == "Cursive-Writing-Large-Lines-A4.pdf"
    src = tmp_path / "Blank Sheet (A4).pdf"
    src.write_bytes(b"%PDF")
    out = copy_buyer_files([src], tmp_path / "buyer")
    assert [p.name for p in out] == ["Blank-Sheet-A4.pdf"]
    many = []
    for i in range(6):
        many.append(tmp_path / f"f{i}.pdf")
        many[-1].write_bytes(b"x")
    with pytest.raises(DriveError):
        copy_buyer_files(many, tmp_path / "buyer2")
