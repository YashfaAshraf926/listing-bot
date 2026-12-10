"""Christmas Train Activity Book: page plan, puzzles and listing numbers."""
from __future__ import annotations

import pytest

from bot.generators.products import train_content as tc
from bot.generators.products import train_puzzles as tp


def test_the_book_has_48_pages_in_known_sections():
    assert tc.PAGE_COUNT == 48 >= 40
    assert len({p.key for p in tc.PAGES}) == tc.PAGE_COUNT                    # unique keys
    assert {p.section for p in tc.PAGES} == set(tc.SECTION_BY_KEY)            # every section used, none unknown
    assert {p.level for p in tc.PAGES} <= {"K-1", "2-3", "K-3"}
    assert all(s.icon in tc.ICONS for s in tc.SECTIONS)


def test_k1_word_bank_has_a_picture_for_every_word():
    for _word, picture in tc.WORDS_K1:
        assert picture in tc.ICONS or picture in ("ticket", "star")


@pytest.mark.parametrize("words,size,dirs", [
    (tuple(w for w, _ in tc.WORDS_K1), 9, tp.ACROSS_DOWN),
    (tc.WORDS_23, 14, tp.ALL_FORWARD),
])
def test_word_search_places_every_word_and_is_stable(words, size, dirs):
    a = tp.word_search(words, size, dirs, seed=11)
    assert a == tp.word_search(words, size, dirs, seed=11)                      # same grid every build
    assert len(a.placed) == len(words)
    for p in a.placed:
        assert (p.dr, p.dc) in dirs
        assert "".join(a.grid[r][c] for r, c in p.cells()) == p.word


def test_word_search_refuses_a_word_longer_than_the_grid():
    with pytest.raises(ValueError):
        tp.word_search(("CONDUCTOR",), 5)


def test_listing_numbers_come_from_the_page_plan():
    from bot.generators.products import train_listing as tl
    assert all(k in tc.PAGE_BY_KEY for k in tl.PAGE_KEYS)
    assert tc.COLOR_PAGES == tc.BW_PAGES == tc.PAGE_COUNT


def test_thumbnail_props_are_drawn_on_transparent_sprites():
    from bot.generators.products import train_props as tpr
    for img in (tpr.pencil((200, 40, 40), 300, 24), tpr.crayon((40, 120, 60), 160, 32), tpr.jingle_bell(60),
                tpr.pine_sprig(300), tpr.pinecone(120), tpr.string_lights(400, 120, 30, 80, 8)):
        a = img.getchannel("A")
        assert a.getbbox() is not None                                  # something is drawn
        assert a.getextrema()[0] == 0                                   # and the sprite is cut out (transparent)


def test_thumbnail_fan_shows_cover_letter_and_poster():
    from bot.generators.products import train_listing as tl
    assert [bw for _k, bw, *_ in tl.FAN].count(True) == 2              # B&W cover + letter, the color poster
    assert "coloring-3" not in tl.PAGE_KEYS                             # owner: no half-hidden strip


def test_box_lines_are_removed_but_the_name_line_stays():
    import numpy as np
    from bot.generators.products import train_art as ta
    dark = np.zeros((400, 300), bool)
    dark[0:4, :] = dark[-4:, :] = True                  # the drawn box
    dark[:, 0:3] = dark[:, -3:] = True
    dark[100:104, :] = True                             # a full-width rule inside the box
    dark[350:353, 60:260] = True                        # the Name line (shorter)
    out = ta._box_lines(dark)
    assert not out[0:20].any() and not out[100:104].any() and not out[:, :16].any()
    assert out[350:353, 60:260].all()


def test_thumbnail_front_pages_spill_and_tilt():
    from bot.generators.products import train_listing as tl
    front = [f for f in tl.FAN if f[-1]]
    assert {f[0] for f in front} == {"cover-color-me", "poster-1"}
    assert tl.FAN[-1][0] == "cover-color-me"


def test_crossword_entries_agree_where_they_cross():
    from bot.generators.products import train_content as tc
    from bot.generators.products import train_puzzles as tp
    words = tuple(w for w, _icon in tc.CROSSWORD)
    cw = tp.crossword(words)
    seen: dict[tuple[int, int], str] = {}
    for e in cw.entries:
        for cell, ch in zip(e.cells(), e.word):
            assert seen.setdefault(cell, ch) == ch                        # crossing letters match
            assert 0 <= cell[0] < cw.rows and 0 <= cell[1] < cw.cols
    assert len(cw.entries) >= 8 and {e.word for e in cw.entries} <= set(words)


def test_maze_solution_walks_through_open_passages():
    from bot.generators.products import train_puzzles as tp
    mz = tp.maze(13, 11)
    assert mz.path[0] == (0, 0) and mz.path[-1] == (12, 10)
    for a, b in zip(mz.path, mz.path[1:]):
        assert abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1
        assert tuple(sorted((a, b))) not in mz.walls


def test_sums_stay_within_the_limit_and_never_go_negative():
    from bot.generators.products import train_puzzles as tp
    for a, op, b, ans in tp.sums(20, 20, 7, subtract=True):
        assert ans == (a + b if op == "+" else a - b) and 0 <= ans <= 20
    assert tp.scramble("TRAIN", 1) != "TRAIN"


def test_hero_marker_is_unique_per_page():
    from bot.generators.products import train_content as tc
    from bot.generators.products import train_suite as ts
    marks = [ts.marker(p.key, bw) for p in tc.PAGES for bw in (False, True)]
    for m in marks:
        assert sum(m in other for other in marks) == 1                  # 'cover.' never matches 'cover-color-me.'


def test_gallery_section_counts_add_up_to_the_book():
    from bot.generators.products import train_content as tc
    from bot.generators.products import train_gallery as tg
    assert sum(n for _name, n in tg.section_counts()) == tc.PAGE_COUNT
    assert all(k in tc.PAGE_BY_KEY for k, _label in tg.INSIDE) and tg.VERSION_PAGE in tc.PAGE_BY_KEY


def test_shrink_images_recompresses_big_art_and_keeps_small_images(tmp_path):
    import io
    import random
    import fitz
    from PIL import Image
    from bot.generators.products import train_suite as ts
    rnd = random.Random(1)
    big = Image.frombytes("RGB", (900, 900), bytes(rnd.getrandbits(8) for _ in range(900 * 900 * 3)))
    buf = io.BytesIO(); big.save(buf, "PNG")
    pdf = tmp_path / "t.pdf"
    doc = fitz.open(); page = doc.new_page()
    page.insert_image(fitz.Rect(0, 0, 300, 300), stream=buf.getvalue())
    doc.save(pdf); doc.close()
    before = pdf.stat().st_size
    ts.shrink_images(pdf, over=100_000, quality=80)
    assert pdf.stat().st_size < before
    with fitz.open(pdf) as d:
        xref = d[0].get_images()[0][0]
        assert "DCTDecode" in d.xref_get_key(xref, "Filter")[1]
        assert fitz.Pixmap(d, xref).width == 900


def test_bw_icons_are_outline_line_art_without_solid_black_fills():
    """Owner (Dec 5): B&W pages never show solid black areas: outlines with white inside, to color and save ink."""
    import numpy as np
    from PIL import Image, ImageFilter
    from bot.generators.products import train_art as ta
    from bot.generators.products import train_content as tc
    for key in (*tc.ICONS, "ticket"):
        im = Image.open(ta.line_icon(key)).convert("RGBA")
        a = np.asarray(im)
        solid = a[..., 3] > 0
        black = solid & (a[..., :3].max(axis=2) < 60)
        assert black.sum() / solid.sum() < 0.55, key                   # lines, not fills (the engine is detailed)
        core = np.asarray(Image.fromarray(black.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(15))) > 127
        assert core.sum() / solid.sum() < 0.01, key                    # no black block wider than a line


def test_bw_pages_use_the_line_icons():
    from bot.generators.products import train_suite as ts
    assert "icons-line" in ts._icon("gift", bw=True) and "icons-line" not in ts._icon("gift")
    assert all("icons-line" in s["img"] for s in ts.page_context("i-spy", True)["spots"])
