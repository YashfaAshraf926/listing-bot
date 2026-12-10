"""Fairy House Craft Bundle: counts, pages and links, sizes, and the art clean-up (synthetic sheets)."""
import math

import numpy as np

from bot.generators.products import fairy_art as fa
from bot.generators.products import fairy_content as fc
from bot.generators.products import fairy_suite as fs
from bot.generators.products import match_archetype


def test_twelve_houses_each_with_its_own_wall_fairy_and_roof():
    assert len(fc.HOUSES) == 12 and len(fc.PROPS) == 12
    assert len({(h.wall_sheet, h.wall_slot) for h in fc.HOUSES}) == 12
    assert len({(h.fairy_sheet, h.fairy_slot) for h in fc.HOUSES}) == 12
    assert sorted(h.roof_tile for h in fc.HOUSES) == list(range(12))
    assert sorted(p.slot for p in fc.PROPS) == list(range(12))


def test_pages_colored_set_then_black_and_white_set_then_diy():
    pages = fs.page_list()
    assert fs.page_count() == 3 + 2 * (12 + 3 + 4) + 1 == 42
    assert fs.page_number("rose") == 4 and fs.page_number("rose-bw") == 23
    assert [p.kind for p in pages[3:22]] == ["house"] * 12 + ["props"] * 3 + ["mat"] * 4
    assert [p.bw for p in pages[3:41]] == [False] * 19 + [True] * 19
    assert pages[-1].kind == "diy"
    assert fs.BUYER_FILES == ("Fairy-House-Craft-US-Letter.pdf", "Fairy-House-Craft-A4.pdf")


def test_roof_cone_fits_the_wall_tube():
    assert math.isclose(fc.ROOF_ANGLE * fc.ROOF_SLANT, 2 * math.pi * fc.ROOF_R)      # the sector closes into the cone
    assert fc.ROOF_R > fc.HOUSE_R                                                     # the eaves overhang the wall
    assert math.isclose(fc.WALL_AROUND / fc.WALL_H, fc.WALL_ASPECT, rel_tol=0.01)


def test_wall_and_pieces_fit_both_papers():
    for paper in fc.PAPERS:
        inner_w = paper.w - 2 * paper.margin
        assert fc.WALL_AROUND + fc.GLUE_TAB < inner_w
        assert fc.MAT_PIECE[1] < inner_w and fc.MAT_PIECE[0] < paper.h - 2 * paper.margin


def test_mat_pieces_keep_the_mat_proportions():
    w, h = fc.mat_size()
    assert math.isclose(w / h, 2752 / 1536, rel_tol=0.02)
    assert 2 * fc.HOUSE_R < 0.11 * w                     # a house about fills one round spot (10% of the mat)


def test_mat_joins_name_the_neighbors():
    assert fs.mat_joins(0) == ["its right edge to piece B", "its bottom edge to piece C"]
    assert fs.mat_joins(1) == ["its bottom edge to piece D"]
    assert fs.mat_joins(2) == ["its right edge to piece D"]
    assert fs.mat_joins(3) == []


def test_keyword_maps_to_the_fairy_house_craft():
    archetype, fmt, _ = match_archetype("fairy house craft printable")
    assert archetype is not None and archetype.key == "fairy-house-craft" and fmt == "pdf"


def test_line_art_drops_colored_fills_and_keeps_lines():
    rgb = np.full((6, 6, 3), 250, np.uint8)
    rgb[1, 1] = 30                    # a black line
    rgb[2, 2] = (170, 200, 240)       # a pale blue door fill
    rgb[3, 3] = (150, 120, 205)       # a lavender fill
    out = fa.to_line_art(rgb)
    assert out[1, 1, 0] == 0 and out[2, 2, 0] == 255 and out[3, 3, 0] == 255


def test_reading_order_groups_rows_then_columns():
    boxes = [(300, 10, 50, 50), (10, 12, 50, 50), (160, 8, 50, 50), (10, 200, 50, 50), (300, 205, 50, 50), (160, 198, 50, 50)]
    assert [b[0] for b in fa.reading_order(boxes, 2)] == [10, 160, 300, 10, 160, 300]


def test_cutout_gives_one_shape_with_a_white_margin():
    sheet = np.full((200, 200, 3), 255, np.uint8)
    sheet[60:140, 60:140] = (200, 60, 90)
    sheet[50:55, 95:105] = (200, 60, 90)          # a loose bit (a wing tip) joins the piece
    piece = fa.cutout(sheet, (60, 50, 80, 90), bw=False)
    a = np.array(piece.getchannel("A"))
    assert piece.mode == "RGBA" and a.max() == 255
    rgb = np.array(piece.convert("RGB"))
    assert (rgb[a > 250].min(axis=1) > 240).any()  # the die-cut margin is white


def test_mat_line_art_is_mostly_white_with_dark_lines():
    rgb = np.full((120, 120, 3), (120, 170, 80), np.uint8)       # a green wash
    rgb[:, 60:62] = (40, 50, 30)                                  # a painted outline
    out = fa.mat_line_art(rgb)
    assert out[:, 20].mean() > 250 and out[:, 60:62].min() < 120


def test_gallery_has_images_02_to_10_with_callouts_on_the_page():
    from bot.generators.products import fairy_gallery as fg
    assert [int(name[:2]) for name, _build in fg.IMAGES] == list(range(2, 11))
    assert all(0 < fx < 1 and 0 < fy < 1 for _t, _d, (fx, fy) in fg.CALLOUTS)
    assert set(fg.VIDEO_IMAGES) <= set(range(1, 11))
