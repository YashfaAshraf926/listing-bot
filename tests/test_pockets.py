"""Junk Journal Illusion Pockets: the art check, pieces that print, cut, glue and fit, and true listing numbers."""
import pytest

from bot import etsy_text as et
from bot.generators.products import match_archetype
from bot.generators.products import pockets as pk
from bot.generators.products import pockets_art as pa


@pytest.fixture(scope="module")
def art():
    try:
        return pa.prepare()
    except pa.ArtError:
        pytest.skip("the owner's art is not in assets/")


def test_the_keyword_builds_the_pockets_kit():
    assert match_archetype("junk journal illusion pockets printable")[0].key == "junk-journal-illusion-pockets"


def test_all_8_pockets_pass_the_art_check_after_the_redo(art):
    """Owner redo, Nov 30, 2026: every pocket is one flat green with openings a buyer can cut."""
    assert {p: pa.pocket_problems(p) for p in pa.POCKETS} == {p: [] for p in pa.POCKETS}
    assert len(art["pockets"]) == 8 and len(art["items"]) == 48
    assert pk.NAMES["birdcage"] == "Bell Jar"


def test_the_art_check_catches_copies_extra_greens_and_too_many_openings(tmp_path, monkeypatch):
    import numpy as np
    from PIL import Image
    img = np.full((400, 300, 3), 255, np.uint8)
    img[40:360, 40:260] = (120, 90, 60)                                   # a frame
    for k in range(6):                                                     # 6 window panes
        img[60 + k * 48:96 + k * 48, 70:230] = (0, 255, 0)
    Image.fromarray(img).save(tmp_path / "pocket-apothecary.png")
    img[60:96, 70:230] = (40, 140, 60)                                    # a second, darker green
    Image.fromarray(img).save(tmp_path / "pocket-bookcase.png")
    Image.open(tmp_path / "pocket-apothecary.png").save(tmp_path / "pocket-cabinet.png")
    monkeypatch.setattr(pa, "ASSETS", tmp_path)
    assert any("openings" in s for s in pa.pocket_problems("apothecary"))
    assert any("darker green" in s for s in pa.pocket_problems("bookcase"))
    assert any("same image" in s for s in pa.pocket_problems("cabinet"))


def test_green_too_small_to_cut_never_prints_green(art):
    """Filigree and transom panes are printed as the lining: no bright green is left on any piece."""
    for pc in art["pockets"]:
        for path in (pc.front, pc.back):
            bright, _ = pa.green_masks(pa._rgb(path))
            assert (bright > 0).mean() < 0.0005, (pc.name, path.name)


def test_cut_and_glue_lines_belong_to_their_piece(art):
    for pc in art["pockets"]:
        assert pc.outer and pc.windows and pc.glue
        for poly in pc.outer + pc.windows + pc.glue:
            assert all(-0.01 <= x <= pc.w + 0.01 and -0.01 <= y <= pc.h + 0.01 for x, y in poly), pc.name
        win_top = min(y for poly in pc.windows for _x, y in poly)
        glue_top = min(y for poly in pc.glue for _x, y in poly)
        assert glue_top >= win_top - 0.02, f"{pc.name}: glue above the window top would close the pocket"


def test_every_insert_fits_every_pocket(art):
    assert pk.fit_problems(art) == []


def test_pages_and_sample_demo(art):
    blank, sample = pk.pages(art), pk.pages(art, sample=True)
    assert len(sample) == len(blank) + 2 and sample[-1]["key"] == "demo-right"
    c = pk.counts(art)
    assert c["cards"] == pk.JOURNAL_CARDS + pk.TAGS + pk.FOLD_CARDS
    assert len(blank) == 2 + c["pocket pages"] + c["sheets"] + 2


def test_listing_text_and_numbers_are_true(art):
    from bot.generators.products import pockets_listing as pl
    errors = et.check_listing(pl.etsy_title(), pl.ETSY_TAGS, pl.etsy_description(),
                              et.image_texts(pl.listing_content()), pl.listing_facts())
    assert errors == []
