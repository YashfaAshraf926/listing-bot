"""Christmas Bingo: the 48 pictures, the 100 cards and the cleaned art pieces."""
from collections import Counter

import numpy as np
import pytest
from PIL import Image

from bot.generators.products import bingo_art as ba
from bot.generators.products import bingo_content as bc
from bot.language import trademark_names


def test_48_pictures_with_unique_names():
    assert len(bc.PICTURES) == 48
    assert (len(bc.HEADS), len(bc.MOTIFS), len(bc.ICONS)) == (12, 12, 24)
    assert len({p.label.lower() for p in bc.PICTURES}) == 48
    assert len(bc.BY_KEY) == 48


def test_no_trademarked_names():
    assert not trademark_names(" ".join(p.label for p in bc.PICTURES))


def test_100_unique_fair_cards_with_free_center():
    cards = bc.cards()
    assert len(cards) == bc.CARDS == 100
    for card in cards:
        assert len(card) == 25 and card[bc.FREE_INDEX] is None
        pics = [k for k in card if k is not None]
        assert len(pics) == len(set(pics)) == 24
        assert all(k in bc.BY_KEY for k in pics)
    assert len({frozenset(k for k in c if k) for c in cards}) == 100
    use = Counter(k for c in cards for k in c if k)
    assert set(use.values()) == {50}                 # every picture on exactly 50 cards
    assert bc.cards() == cards                       # stable: the same cards every build


def test_untint_and_line_art_are_gray():
    rgb = np.array([[[250, 240, 200], [30, 90, 20]]], np.uint8)
    g = ba.untint(rgb)
    assert (g[..., 0] == g[..., 1]).all() and (g[..., 1] == g[..., 2]).all()
    line = ba.to_line_art(np.array([[[40, 40, 40], [230, 230, 230]]], np.uint8))
    assert line[0, 0, 0] == 0 and line[0, 1, 0] == 255


@pytest.mark.skipif(not (ba.ART / "bingo-icons-1.jpg").is_file(), reason="owner art not present")
def test_pieces_are_clean_and_trimmed():
    for pic in (bc.BY_KEY["stocking"], bc.BY_KEY["candy-cane"], bc.BY_KEY["toy-train"]):
        for bw in (False, True):
            im = np.array(Image.open(ba.piece(pic, bw)).convert("RGB"))
            assert max(im.shape[:2]) <= ba.PIECE_MAX
            edge = np.concatenate([im[:3].reshape(-1, 3), im[-3:].reshape(-1, 3), im[:, :3].reshape(-1, 3),
                                   im[:, -3:].reshape(-1, 3)])
            assert edge.min() > 235, f"{pic.key}: a neighbor's ink reaches the piece edge"
            if bw:
                assert (np.ptp(im, axis=2) == 0).all(), f"{pic.key}: color tint left in the line art"


def test_page_list_and_sections():
    from bot.generators.products import bingo_pages as bp
    pages = bp.page_list()
    assert len(pages) == 160
    kinds = Counter(p.kind for p in pages)
    assert kinds["card1"] == 100 and kinds["card2"] == 50 and kinds["calls"] == 4
    assert {n for p in pages if p.kind == "card2" for n in p.numbers} == set(range(1, 101))
    assert bp.page_number("card1", 1) == 3
    assert all(1 <= t["page"] <= len(pages) for t in bp.toc())
    assert all(p.bw for p in bp.page_list(bw=True))


def test_template_renders_both_editions():
    from bot.generators.products import bingo_pages as bp
    pages = bp.page_list()[:4]
    for bw in (False, True):
        html = bp.html(bc.PAPERS[0], pages, bw)
        assert "FREE" in html and "Christmas" in html
    assert '<body class="bw">' in bp.html(bc.PAPERS[0], pages, True)
    assert '<body class="bw">' not in bp.html(bc.PAPERS[0], pages, False)


def test_buyer_files_are_etsy_safe():
    import re

    from bot.generators.products import bingo_suite as bs
    assert len(bs.BUYER_FILES) <= 5
    names = list(bs.BUYER_FILES) + [bs.print_name(p, bw) for p in bc.PAPERS for bw in (False, True)]
    assert all(re.fullmatch(r"[A-Za-z0-9.-]+", n) for n in names)
