"""William Morris Junk Journal: counts, sheet layout, file plan and listing (no browser needed)."""
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from bot.generators.products import find_entry
from bot.generators.products import morris_art as ma
from bot.generators.products import morris_content as mc
from bot.generators.products import morris_suite as ms
from bot.language import ai_mentions

KEYWORD = "william morris printable junk journal"


def test_counts_are_one_source_of_truth():
    assert len(mc.PAPERS) == 128 and len({p.file for p in mc.PAPERS}) == 128
    assert mc.KIND_COUNTS == {"original": 8, "colorway": 48, "detail": 32, "aged": 8, "faded": 8, "solid": 16, "plain": 8}
    assert mc.EPHEMERA_COUNT == 64 and mc.COUNTS["journal"] == 16 and mc.COUNTS["band"] == 4
    assert all(len(set(p.colorways)) == 6 and set(p.colorways) <= set(mc.COLORWAYS) for p in mc.PATTERNS)
    assert len(mc.COLORWAYS) == 8


def test_every_sheet_fits_the_print_area_and_every_pattern_paper_is_used():
    for sp in mc.SHEET_PAGES:
        assert max(b.size[0] for b in sp.blocks) <= mc.GRID_W and sp.height <= mc.GRID_H, sp.key
    used = {i.paper for sp in mc.SHEET_PAGES for _b, its in mc.page_items(sp, False) for i in its}
    assert used == set(mc.POOL)


def test_markers_are_unique_and_never_prefixes_of_each_other():
    keys = [p.key for p in ms.pages()] + [p.key for p in ms.gallery_pages()]
    markers = [ms.marker(k) for k in keys]
    assert len(set(markers)) == len(markers)
    assert not any(a != b and a in b for a in markers for b in markers)


def test_download_is_2_zips_plus_the_thank_you_link_to_every_paper():
    groups = [[p for p in mc.PAPERS if rule(p)] for _stem, _label, rule in ms.ZIPS]
    assert [len(g) for g in groups] == [8, 16]                           # originals; faded + textures
    assert not set(p.key for p in groups[0]) & set(p.key for p in groups[1])
    assert len(ms.BUYER_FILES) == 4 and ms.THANK_YOU not in ms.BUYER_FILES  # + the Thank You PDF = 5 files
    assert all(n.replace("-", "").replace(".", "").isalnum() for n in (*ms.BUYER_FILES, ms.THANK_YOU))
    from bot.publish import is_direct_download
    assert not is_direct_download(ms.MorrisBuilder(), None, {})          # folder_download: Thank You PDF


def test_contents_links_point_at_the_right_pages():
    pages = ms.pages()
    for row in ms.toc():
        assert 1 <= row["page"] <= len(pages)
    assert pages[ms.first_page("fold") - 1].kind == "fold"
    index = [p for p in pages if p.kind == "index"]
    assert [len(p.items) for p in index] == [43, 43, 42] and ms.page_count() == 18


def test_colorway_maps_tones_onto_the_ink_set():
    im = Image.fromarray(np.tile(np.linspace(0, 255, 256, dtype=np.uint8), (8, 1)), "L").convert("RGB")
    out = np.asarray(ma.recolor(im, mc.COLORWAYS["indigo"]))
    assert tuple(out[0, 0]) == (0x1D, 0x27, 0x42) and tuple(out[0, -1]) == (0xF2, 0xEA, 0xD8)


def test_template_renders_both_variants_without_ai_words(tmp_path):
    fake = tmp_path / "x.jpg"
    Image.new("RGB", (8, 10), "white").save(fake)
    art = {p.key: {"full": fake, "small": fake, "preview": fake} for p in mc.PAPERS}
    env = ms._env()
    for sample in (False, True):
        html = env.get_template(ms.TEMPLATE).render(**ms.context(mc.LETTER, sample, "t", art))
        assert html.count('class="page"') == ms.page_count()
        assert not ai_mentions(html)
    sample_html = env.get_template(ms.TEMPLATE).render(**ms.context(mc.LETTER, True, "t", art))
    assert "Oct 12" in sample_html and "Botanical Notes" in sample_html
    gallery = env.get_template(ms.TEMPLATE).render(**ms.context(mc.LETTER, True, "t", art, gallery=True))
    assert gallery.count('class="page"') == len(mc.PAPERS)


def test_keyword_finds_the_builder_and_the_listing_has_10_true_slots():
    builder = find_entry(KEYWORD)
    assert isinstance(builder, ms.MorrisBuilder)
    content = builder.listing_content(2027)
    assert len(content.slots) == 10 and len({s.template for s in content.slots}) == 10
    cover = content.slots[0]
    assert cover.values["seal"] == ("192", "Pieces")
    assert len(cover.headline) <= 21                                    # one line at 128 px
    renders = {r.name for r in content.renders} | {p.name for p in content.photos}
    for slot in content.slots:
        assert slot.render_names() <= renders, slot.name


@pytest.mark.skipif(not (ma.ASSETS / "p1.jpg").exists() and not list(ma.ASSETS.glob("p1.*")),
                    reason="owner art not present")
def test_papers_are_print_size():
    paper = mc.PAPERS[0]
    im = ma.make_paper(paper)
    assert im.size == ma.PAPER_PX == (2550, 3300)                     # 8.5 x 11 in at 300 dpi


def test_blockiness_flags_jpeg_blocks_and_grain_fixes_them(tmp_path):
    rng = np.random.default_rng(0)
    blocky = np.kron(rng.integers(200, 215, (64, 64)), np.ones((8, 8))).astype(np.uint8)   # flat 8 x 8 blocks
    Image.fromarray(blocky).convert("RGB").save(tmp_path / "blocky.jpg", quality=95)
    assert ma.blockiness(tmp_path / "blocky.jpg") > ma.MAX_BLOCKINESS
    flat = Image.new("RGB", (512, 512), (120, 160, 170))
    ma.grain(flat, 1).save(tmp_path / "grain.jpg", quality=ma.SMOOTH_QUALITY["solid"], subsampling=0)
    assert ma.blockiness(tmp_path / "grain.jpg") < ma.MAX_BLOCKINESS
    assert np.array_equal(np.asarray(ma.grain(flat, 1)), np.asarray(ma.grain(flat, 1)))   # seeded: same every build
