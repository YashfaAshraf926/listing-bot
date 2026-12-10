"""Baby Shower Guest Book (Baby's First ABC Book): content, letters, layout helpers and listing (no browser)."""
import pytest

from bot.generators.products import babyshower_content as bc
from bot.generators.products import find_entry, match_archetype
from bot.generators.products import guestbook_content as gc
from bot.generators.products import guestbook_listing as gl
from bot.generators.products import guestbook_suite as gs
from bot.language import ai_mentions, british_spellings, trademark_names

KEYWORD = "baby shower guest book"


def test_pages_are_one_source_of_truth():
    assert gc.PAGE_COUNT == 62 and len({p.key for p in gc.PAGES}) == 62
    assert gc.LETTER_PAGES == 52 and gc.WISH_PAGES == 4
    assert [p.letter for p in gc.PAGES if p.kind == "write"] == list(gc.LETTERS)
    assert [p.letter for p in gc.PAGES if p.kind == "draw"] == list(gc.LETTERS)
    assert set(gc.EXAMPLES) == set(gc.LETTERS)


def test_matches_the_games_bundle():
    assert gc.THEMES is bc.THEMES and gc.PAPERS is bc.PAPERS and gc.ART_FOLDER == bc.ART_FOLDER
    assert gl.IDENTITY == __import__("bot.generators.products.babyshower_listing", fromlist=["IDENTITY"]).IDENTITY


def test_letters_are_vector_outlines_sized_to_their_box():
    d, adv, cap = gs.letter_paths("Aa")
    assert d.startswith("M") and adv > 0 and cap > 0
    svg = gs.letter_svg("Ww", 7.26, 4.6, 3.2)
    assert "<path" in svg and "<text" not in svg and 'width="7.26in"' in svg


def test_buyer_text_is_clean():
    text = "\n".join([str(gc.HOW_TO), " ".join(gc.EXAMPLES.values()), " ".join(gc.SAMPLE_WISHES), gl.ETSY_TITLE,
                      " ".join(gl.ETSY_TAGS), gl.etsy_description()])
    assert ai_mentions(text) == [] and trademark_names(text) == [] and british_spellings(text) == []


def test_keyword_builds_this_product():
    archetype, fmt, _ = match_archetype(KEYWORD)
    assert archetype.key == "baby-shower-guest-book" and fmt == "pdf"
    assert isinstance(find_entry(KEYWORD), gs.GuestBookBuilder)


def test_etsy_title_and_tags():
    assert gl.ETSY_TITLE.lower().startswith(KEYWORD) and len(gl.ETSY_TITLE) <= 140
    assert len(gl.ETSY_TAGS) == 13 and len(set(gl.ETSY_TAGS)) == 13 and all(len(t) <= 20 for t in gl.ETSY_TAGS)
    assert gl.etsy_description().lower().startswith("this " + KEYWORD)


def test_buyer_download_is_four_etsy_safe_files(tmp_path):
    b = gs.GuestBookBuilder()
    names = [p.name for p in b.buyer_files(tmp_path)] + [b.thank_you_name]
    assert len(names) == 4 and all(n.replace("-", "").replace(".", "").isalnum() for n in names)
    assert len(b.theme_blanks(tmp_path)) == 6 and set(b.deck_slide_counts().values()) == {gc.PAGE_COUNT}


def test_layout_numbers_fit_both_papers():
    for paper in gc.PAPERS:
        n = gs.numbers(paper)
        assert n["letter_top"] + n["letter_h"] < paper.h * 0.6
        assert n["cards_top"] > 0.25 and n["cards_top"] + 2 * gc.CARD_H + n["card_gap"] < paper.h - 0.25


def test_listing_counts_match_the_file():
    facts = gl.listing_facts()
    assert facts["pages"] == 62 and facts["letter pages"] == 52 and facts["files"] == 4
    content = gl.listing_content()
    assert len(content.slots) == 10 and [s.template for s in content.slots][:3] == ["cover", "included", "signature"]
    rendered = {r.name for r in content.renders} | {p.name for p in content.photos}
    for slot in content.slots:
        for name in slot.values.get("renders", ()):
            assert name in rendered, (slot.template, name)


def test_every_letter_has_a_picture_to_color():
    from bot.generators.products import guestbook_lineart as la
    assert list(la.PICTURES) == list(gc.LETTERS)
    for ch in gc.LETTERS:
        assert la.word(ch)[0] == ch                                  # A is for Apple ... Z is for Zeppelin
        plain, colored = la.picture_svg(ch, 2.0, "#000"), la.picture_svg(ch, 2.0, "#000", colored=True)
        assert "<svg" in plain and 'fill="#fff"' in plain and "#F" not in plain.replace('fill="#fff"', "")
        assert colored != plain


def test_four_print_sizes_and_the_mini_books():
    assert [p.key for p in gc.PRINT_PAPERS] == ["letter", "a4", "5x7", "4x6"]
    for p in gc.PRINT_PAPERS:
        pages = gc.pages_for(p)
        mini = p.key in gc.SMALL
        assert len(pages) == (60 if mini else 62)
        assert all(pg.kind not in gc.SIGN_KINDS for pg in pages) == mini
        layout, zoom = gs.layout_paper(p)
        assert abs(layout.w * zoom - p.w) < 0.01 and abs(layout.h * zoom - p.h) < 0.01
        assert layout.w / layout.h == pytest.approx(p.w / p.h, abs=0.001)


def test_sample_letters_are_colored_and_filled_in():
    assert set(gs.SAMPLES) >= {"A", "B", "C", "M"}
    assert all(len(v) == 4 for v in gs.SAMPLES.values())
    assert gs.crayons_for("A") != gs.crayons_for("B")
    assert "url(#crayon)" in gs.letter_svg("Aa", 4, 2.6, 3.2, gs.crayons_for("A"))
