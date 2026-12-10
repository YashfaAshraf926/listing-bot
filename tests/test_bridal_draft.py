"""Bridal Shower Games Bundle: content, art, the shared games engine, the Gift Box thumbnail, the full bundle builder
and listing images 02-10."""
from pathlib import Path

import pytest

from bot.generators.products import babyshower_content as bc
from bot.generators.products import babyshower_suite as bs
from bot.generators.products import bridal_art as ra
from bot.generators.products import bridal_content as rc
from bot.images import brand
from bot.language import ai_mentions, trademark_names


def test_three_coquette_variants_on_light_colors():
    assert [t.label for t in rc.THEMES] == ["Champagne Gold", "Blush Pink", "Dusty Blue"]
    for t in rc.THEMES:
        lum = [sum(int(c[i:i + 2], 16) for i in (0, 2, 4)) / 3 for c in (t.bg, t.wash, *t.tints)]
        assert min(lum) > 220, f"{t.label}: no dark page colors (owner, Dec 3)"
        assert len(t.motifs) == 12 and len(t.tints) == 7


def test_fonts_are_one_script_and_one_serif():
    assert rc.FONTS["script"] == rc.FONTS["hand"] == "PinyonScript-Regular.ttf"
    assert {Path(f).stem.split("-")[0] for f in rc.FONTS["sans"].values()} == {"ListingSerif"}


def test_games_are_valid_and_buyer_text_is_clean():
    assert len({g.key for g in rc.GAMES}) == len(rc.GAMES)
    for g in rc.GAMES:
        assert g.group in rc.BY_GROUP
        if g.answers and g.kind != "wordsearch":
            assert len(g.answers) == len(g.items), g.key
        if g.sample and g.items:                     # (card games: the sample is handwritten lines)
            assert len(g.sample) == len(g.items), g.key
        if g.kind == "emoji":
            assert all(ic in rc.ICON_NAMES for pair in g.items for ic in pair), g.key
        text = " ".join([g.title, g.intro, g.host, *map(str, g.items), *map(str, g.answers)])
        assert not ai_mentions(text) and not trademark_names(text), g.key
    search = rc.search_of(rc.BY_KEY["wordsearch"])
    assert len(search.grid) == 15


def test_pages_cover_every_game_and_the_gift_box_sheets():
    from bot.generators.products.bridal_listing import MOOD, SHEETS
    assert {p.game for p in rc.PAGES if p.game} == set(rc.BY_KEY)
    assert [(k, v) for k, v, _q in SHEETS] == [("wedding-trivia", "blue_sample"), ("picture-bingo-1", "champagne"),
                                               ("bride-or-groom", "blush_sample")]         # back left, middle, front
    assert all(k in rc.BY_PAGE and len(q) == 4 for k, _v, q in SHEETS)
    assert MOOD.key == "blush"
    assert len(rc.word_cards()) == rc.WORD_BINGO_CARDS == len({tuple(sorted(filter(None, c))) for c in rc.word_cards()})


def test_every_game_page_gets_a_huge_two_part_title():
    assert set(rc.HERO_TITLES) == set(rc.BY_KEY)
    assert rc.HERO_COLORS["blush"][0] == "9E2A4F"                       # the owner's deep rose
    for key, (script, caps, size) in rc.COPY["hero"]["titles"].items():
        assert script == script.lower() and all(line == line.upper() for line in caps), key
        assert 44 <= size <= 72, key
    page = rc.HERO_COLORS["blush"][2]
    assert min(int(page[i:i + 2], 16) for i in (0, 2, 4)) >= 0xF6       # Blush Pink: clean, near-white pages
    for t in rc.THEMES:                                                   # Champagne Gold, Dusty Blue: full light tints
        page = rc.HERO_COLORS[t.key][2]
        assert sum(int(page[i:i + 2], 16) for i in (0, 2, 4)) / 3 > 215, t.key
    assert "bride-or-groom" in rc.BY_KEY


def test_baby_shower_pages_keep_their_old_style():
    ctx = bs.context(bc.THEMES[0], bc.LETTER, "blank", "t", {})
    assert "hero" not in ctx["copy"] and ctx["fz"] == bs.FRAME_ZOOM and ctx["mx"] == 0.62
    art = {f"{t.key}:{m}": Path("x.png") for t in rc.THEMES for m in t.motifs}
    bridal = bs.context(rc.THEMES[0], rc.LETTER, "blank", "t", art, ct=rc)
    assert bridal["fz"] == 1.0 and bridal["mx"] == 0.95 and bridal["hero_body"] > bridal["body_top"]


def test_planned_counts_stay_the_plan():
    assert (rc.PLANNED_GAMES, rc.PLANNED_SIGNS) == (60, 12)


def test_all_16_owner_files_are_used_and_nothing_from_baby_shower():
    assert len(ra.ALL_ART) == 17                     # the owner added bingo-icons-2 and giftbox-scene (Dec 3)
    assert ra.ASSETS.name == "bridal-shower-games"
    if ra.missing():
        pytest.skip("owner art not present on this machine")
    art = ra.prepare()
    assert "champagne:cutout" in art and sum(k.startswith("icon:") for k in art) >= 25
    for t in rc.THEMES:
        assert {f"{t.key}:frame", f"{t.key}:coverart", f"{t.key}:header"} <= set(art)
    assert all("baby" not in str(p) for p in art.values())


def test_title_band_keeps_the_bows_and_fills_the_width(tmp_path):
    if ra.missing():
        pytest.skip("owner art not present on this machine")
    from PIL import Image
    with Image.open(ra.title_band(1200, 120, cache=tmp_path)) as band:
        assert band.size == (1200, 120)
    with pytest.raises(ra.ArtError):
        ra.title_band(100, 120, cache=tmp_path)


def test_engine_context_takes_the_content_module():
    art = {f"{t.key}:{m}": Path("x.png") for t in rc.THEMES for m in t.motifs}
    ctx = bs.context(rc.THEMES[0], rc.LETTER, "blank", "t", art, ct=rc, counts=(60, 12))
    assert ctx["copy"]["footer"] == "Bridal Shower Games" and ctx["game_count"] == 60
    assert ctx["pages"] is rc.PAGES and ctx["font_files"] is rc.FONTS
    baby = bs.context(bc.THEMES[0], bc.LETTER, "blank", "t", {})
    assert baby["copy"] is bs.COPY and baby["game_count"] == bc.GAME_COUNT and baby["pages"] is bc.PAGES


def test_collage_takes_owner_backdrop_and_band(tmp_path):
    pages = tuple(f"p{i}" for i in range(9))
    plain = brand.collage("h", pages, "EADBC4", "F3EEE4", ("a", "b"))
    assert plain["backdrop"] == "" and plain["band_art"] == ""
    art = tmp_path / "bg.png"
    art.write_bytes(b"x")
    rich = brand.collage("h", pages, "EADBC4", "F3EEE4", ("a", "b"), backdrop=art, band_art=art)
    assert rich["backdrop"].startswith("file:") and rich["band_art"].startswith("file:")


def test_a_one_image_draft_plans_only_the_thumbnail():
    from bot.generators.products.bridal_listing import draft_listing
    from bot.images.plan import ListingImageError, _plan_designed
    if ra.missing():
        pytest.skip("owner art not present on this machine")
    content = draft_listing()
    assert len(content.slots) == 1 and content.rich
    data = dict(content.slots[0].data)
    assert "banner" in data and "collage" not in data and "seal" not in data      # the banner layout, not the old one
    banner = data["banner"]
    assert banner["band_bottom"] and banner["scene"] == "gift_box" and not banner["quads"] and banner["mock"]
    scene = content.photos[0]
    assert scene.name == "gift_box" and len(scene.placements) == 3                    # the 3 pages, back to front
    with pytest.raises(ListingImageError, match="needs renders"):
        _plan_designed(content, {}, 10)


def test_every_owner_art_file_has_a_place():
    assert len(ra.ALL_ART) == 17 and len(ra.ASSET_USAGE) == 17
    names = {Path(k).stem for k in ra.ASSET_USAGE}
    assert names >= set(ra.ALL_ART) | {"m1", "m2", "m3", "m4"}
    table = ra.asset_usage_md()
    assert all(f"`{n}" in table for n in names) and "| now |" in table and "| after OK |" not in table   # all in use


def test_picture_bingo_cards_are_unique_and_use_both_icon_sheets():
    cards = rc.picture_cards()
    assert len(cards) == rc.PICTURE_BINGO_CARDS == 12 and len({tuple(c) for c in cards}) == 12
    keys = {k for k, _ in rc.PICTURE_ICONS}
    assert len(keys) == 24 and {k for _f, k, _n in rc.ICONS_2} <= keys
    for card in cards:
        assert len(card) == 25 and card[12] is None and set(card[:12] + card[13:]) <= keys


def test_blob_cut_and_cutout_keep_the_art_and_drop_the_paper():
    from PIL import Image, ImageDraw
    sheet = Image.new("RGB", (400, 200), (250, 246, 240))
    d = ImageDraw.Draw(sheet)
    d.ellipse((40, 40, 140, 140), fill=(200, 120, 140))
    d.rectangle((260, 50, 360, 150), fill=(120, 140, 200))
    left, right = ra.blob_cut(sheet, [(0.22, 0.45), (0.77, 0.5)])
    assert abs(left.width - right.width) < 20 and left.getpixel((5, 5))[3] == 0
    art = ra.cutout(sheet, (0.0, 0.0, 0.5, 1.0))
    assert art.mode == "RGBA" and art.getpixel((art.width // 2, art.height // 2))[3] == 255


def test_banner_takes_props_and_a_seal(tmp_path):
    bg = tmp_path / "bg.png"
    bg.write_bytes(b"x")
    pages = (("a", 0, 0, 800, -6), ("b", 300, 0, 800, 0))
    data = brand.banner(pages, bg, "F4D6DA", props=((bg, 10, 20, 600),), seal=("60", "GAMES", 1338, 338, 196))
    assert data["props"][0][0].startswith("file:") and data["seal"][0] == "60"
    with pytest.raises(FileNotFoundError):
        brand.banner(pages, bg, "F4D6DA", props=((tmp_path / "none.png", 0, 0, 1),))


def test_game_pages_carry_bow_and_pearl_decor():
    decor = rc.COPY["hero"]["decor"]
    assert decor["bow"] and decor["pearls"] and set(decor["tint"]) >= {t.key for t in rc.THEMES}


def test_gift_box_thumbnail_keeps_the_lid_bow_and_tints_the_pages():
    from bot.generators.products import bridal_listing as bl
    assert rc.HERO_COLORS["champagne"][2] == "F5EBDD" and rc.HERO_COLORS["blue"][2] == "DCE6F0"
    assert bl.SCENE_BOX == (180, 300, 1600) and bl.SCENE_PX == 2000           # the owner's crop, made at 2000 px
    scene = bl.gift_box_scene(["a", "b", "c"])
    assert scene.crop == (180 / 2048, 300 / 2048, 1600 / 2048) and scene.size == 2000
    for pl, (_k, _v, quad) in zip(scene.placements, bl.SHEETS):        # each page exactly on its sheet: one warp,
        assert pl.stretch and pl.mode == "screen" and pl.margin == 0     # full opacity, no scaling beyond the sheet
        assert pl.corners == tuple((x / 2048, y / 2048) for x, y in quad)
        for x, y in quad:                                                # inside the frame, above the title band
            cx, cy = bl.src_to_canvas(x, y)
            assert 0 <= cx <= 1500 and 0 <= cy <= 1500 - bl.BAND_H
    sx, sy, d = bl.SEAL[2:]
    assert d / 2 <= sx and d / 2 <= sy                                    # the seal whole, on the lid
    assert rc.DECOR["top_h"] >= 3 * 0.78 - 0.01                          # the bow above the title, 3x (owner, Dec 3)
    assert "Kills the spiders" in str(rc.GAMES)


def test_list_games_use_the_themed_table():
    t = rc.COPY["hero"]["table"]
    assert t["border"] == "C9A35B" and t["colors"]["blush"][0] == "F6D9DD" and set(t["colors"]) == {x.key for x in rc.THEMES}
    for key in ("bride-or-groom", "he-said-she-said", "would-she-rather"):
        g = rc.BY_KEY[key]
        assert len(g.sample) == len(g.items) and "Tick" in g.intro, key
        assert all(v in (g.options or ()) or any(v in pair for pair in g.items) for v in g.sample), key


def test_the_table_renders_pearl_ticks_icons_and_a_score_box():
    art = {f"{t.key}:{m}": Path("x.png") for t in rc.THEMES for m in t.motifs}
    art.update({f"{t.key}:{k}": Path("x.png") for t in rc.THEMES for k in ("frame", "coverart", "header")})
    art.update({f"icon:{k}": Path("x.png") for k, _ in rc.ICONS})
    art.update({f"sil:{t.key}:{k}": Path("x.png") for t in rc.THEMES for k in rc.SILHOUETTES})
    ctx = bs.context(rc.BY_THEME["blush"], rc.LETTER, "sample", "t", art, ct=rc)
    html = bs._env().get_template(bs.TEMPLATE).render(**ctx)
    assert html.count('class="tbl choice"') >= 2 and 'class="tbl pairs"' in html and 'class="tbl lines"' in html
    assert "Total<i>" in html and 'class="pearl"' in html and "<svg" in html
    assert '<circle cx="12" cy="15.6" r="5.9"/>' in html            # the Bride column: a diamond ring (owner, Dec 3)
    assert "border-image" in html                                   # no pre-rendered frame given: the CSS frame
    art.update({f"blush:framebg:letter": Path("f.jpg"), "blush:dk:bow": Path("b.png"), "blush:dk:pearls": Path("p.png")})
    html = bs._env().get_template(bs.TEMPLATE).render(**bs.context(rc.BY_THEME["blush"], rc.LETTER, "blank", "t", art,
                                                                   ct=rc))
    assert "border-image" not in html and "f.jpg" in html and "b.png" in html   # one frame image, decor pre-tinted


def test_banner_lays_pages_on_photo_quads(tmp_path):
    bg = tmp_path / "bg.png"
    bg.write_bytes(b"x")
    quad = ((10, 10), (110, 20), (100, 150), (5, 140))
    data = brand.banner((), bg, "F6D9DD", quads=(("a", quad), ("b", quad)), band_bottom=True, mock=(0, 0, 50, 50))
    assert data["band_bottom"] and data["quads"][0][3].startswith("matrix3d(") and data["mock"] == (0, 0, 50, 50)
    import numpy as np
    m = np.array([float(v) for v in data["quads"][0][3][9:-1].split(",")]).reshape(4, 4).T
    w, h = data["quads"][0][1:3]
    for (x, y), (u, v) in zip(((0, 0), (w, 0), (w, h), (0, h)), quad):   # the page corners land on the sheet corners
        p = m @ np.array([x, y, 0, 1])
        assert abs(p[0] / p[3] - u) < 0.01 and abs(p[1] / p[3] - v) < 0.01
    with pytest.raises(ValueError):
        brand.banner((), bg, "F6D9DD", quads=(("a", quad),))


def test_the_full_bundle_holds_60_games_and_12_signs():
    assert (rc.GAME_COUNT, rc.SIGN_COUNT) == (rc.PLANNED_GAMES, rc.PLANNED_SIGNS) == (60, 12)
    assert len(rc.KEYED) >= 13 and rc.PAGE_COUNT == len(rc.PAGES)
    assert bs.toc_link_count(rc) == rc.GAME_COUNT + 4
    sil = rc.BY_KEY["silhouette"]
    assert set(sil.items) == set(rc.SILHOUETTES) <= set(rc.ICON_NAMES)
    assert len(set(rc.WORDSEARCH_HARD)) == len(rc.WORDSEARCH_HARD)


def test_bridal_builder_files_and_etsy_set(tmp_path):
    from bot.generators.products import find_entry
    from bot.generators.products.bridal_suite import BridalBuilder, zip_name
    b = find_entry("bridal shower games")
    assert isinstance(b, BridalBuilder)
    f = b.files(tmp_path)
    assert len([k for k in f if k.startswith("print_")]) == 6 and len([k for k in f if k.startswith("slides_")]) == 6
    assert all(p.name.startswith(rc.STEM) and " " not in p.name for p in f.values())
    buyer = b.buyer_files(tmp_path)
    assert [p.name for p in buyer] == [zip_name(t) for t in rc.THEMES] and len(buyer) + 1 <= 5
    src = b.expected(tmp_path)
    assert {"blush", "blue", "champagne_a4", "blush_sample", "blue_sample"} <= set(src.previews)
    assert len(b.deck_slide_counts()) == 6


def test_listing_images_02_to_10_use_every_owner_file():
    from bot.generators.products import bridal_listing as bl
    if ra.missing():
        pytest.skip("owner art not present on this machine")
    content = bl.listing_content()
    assert len(content.slots) == 10 and content.video_backdrop.stem == "video-backdrop"
    assert [s.template for s in content.slots] == ["cover", "included", "signature", "device", "showcase",
                                                   "versions", "steps", "closeup", "specs", "files"]
    text = repr(content)
    used = {n for n in ra.ALL_ART if n in text}
    used |= {"champagne-cover"} if "champagne_cutout" in text else set()
    used |= {"giftbox-scene"} if "giftbox_" in text else set()            # the cached 115% crop of the photo
    used |= {"title-band"} if "band_1500x" in text else set()             # the band built from the owner's strip
    used |= {f"{t.key}-cover" for t in rc.THEMES}                    # the cover page of every variant file
    used |= {f"{t.key}-frame" for t in rc.THEMES} | {"coquette-motifs", "bingo-icons", "bingo-icons-2"}   # pages
    assert used == set(ra.ALL_ART)
    for slot in content.slots[1:]:
        rich = dict(slot.data)["rich"]
        assert rich["band_img"]                                       # the owner's title band behind every title
    numbers = repr([s.data for s in content.slots])
    assert f"{rc.GAME_COUNT} games" in numbers and f"For {len(rc.KEYED)} games" in numbers


def test_video_backdrop_keeps_the_painted_borders():
    from PIL import Image
    from bot.video import backdrop_frame
    art = Image.new("RGB", (90, 160), (250, 245, 235))
    art.paste((200, 120, 130), (0, 0, 10, 160))                        # a painted left border
    frame = backdrop_frame(art, 400, 300)
    assert frame.size == (400, 300)
    assert frame.getpixel((2, 150)) != frame.getpixel((200, 150))       # the border at the edge, plain center


def test_images_11_to_15_own_layouts_true_counts_and_gate():
    from bot.generators.products import bridal_listing as bl
    if ra.missing():
        pytest.skip("owner art not present on this machine")
    content = bl.listing_content()
    extras = content.extra_slots
    assert [s.name for s in extras] == ["All_Games", "Picture_Bingo", "Twelve_Signs", "Sample_And_Blank", "More_Games"]
    templates = [s.template for s in (*content.slots, *extras)]
    assert len(set(templates)) == 15                                  # no layout repeats 02-10
    assert content.gate_images == 15                                  # the Quality Gate checks all 15
    columns = dict(extras[0].data)["columns"]
    names = [n for col in columns for _t, count, games in col for n in games]
    assert sorted(names) == sorted(g.title for g in rc.GAMES)         # every game, once
    assert all(int(count) == len(games) for col in columns for _t, count, games in col)
    shown_02 = {k for k, _c, _v in bl.TILES}
    assert len(bl.MORE) == 8 and not {k for k, _n, _v in bl.MORE} & shown_02
    signs = dict(extras[2].data)["signs"]
    assert list(signs) == [s.title for s in rc.SIGNS]
    cards = dict(extras[1].data)["cards"]
    assert len(cards) == 6 and f"{rc.PICTURE_BINGO_CARDS} cards" in dict(extras[1].data)["chip"]


def test_extra_images_are_planned_only_with_the_full_set():
    from bot.images.content import DesignedListing, ImageSlot
    from bot.images.plan import ListingImageError, plan_images
    slots = tuple(ImageSlot(f"S{i}", f"t{i}", f"Image {i}") for i in range(10))
    extras = (ImageSlot("E1", "t10", "Extra one"),)
    base = dict(title="x", format_kicker="x", renders=(), identity=pytest.importorskip("bot.images.brand").identity(
        "C9A227", "7A5F12"), slots=slots, video_details=(), highlights=(), features=(), included=(), steps=(),
        apps=(), compat_note="")
    full = DesignedListing(**base, extra_slots=extras)
    assert [s.slot.number for s in plan_images(full, {}, 10)][-1] == 11
    assert len(plan_images(full, {}, 5)) == 5
    with pytest.raises(ListingImageError):
        plan_images(DesignedListing(**base, extra_slots=(ImageSlot("E1", "t3", "Repeat layout"),)), {}, 10)
