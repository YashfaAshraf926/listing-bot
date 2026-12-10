"""Baby Shower Games Printable Bundle: content, generated games, art, layout helpers and listing (no browser)."""
import pytest
from PIL import Image

from bot.generators.products import babyshower_art as ba
from bot.generators.products import babyshower_content as bc
from bot.generators.products import babyshower_listing as bl
from bot.generators.products import babyshower_suite as bs
from bot.generators.products import find_entry, match_archetype
from bot.language import ai_mentions, british_spellings, trademark_names

KEYWORD = "baby shower games printable"


def test_counts_are_one_source_of_truth():
    assert bc.GAME_COUNT == 60 and len({g.key for g in bc.GAMES}) == 60
    assert bc.SIGN_COUNT == 12 and len(bc.THEMES) == 3 and len(bc.PAPERS) == 2
    assert len({p.key for p in bc.PAGES}) == bc.PAGE_COUNT == 110
    assert {g.group for g in bc.GAMES} == {g.key for g in bc.GROUPS}
    assert all(any(p.game == g.key for p in bc.PAGES) for g in bc.GAMES)      # every game has a page


def test_answer_keys_match_their_questions():
    for g in bc.KEYED:
        if g.kind == "wordsearch":
            continue
        assert len(bc.key_answers(g)) == len(g.items), g.key
    for g in bc.GAMES:
        if g.sample and g.kind in ("lines", "fields", "card_fields"):
            assert len(g.sample) == len(g.items), g.key


def test_scrambles_are_real_scrambles():
    for g in (bc.BY_KEY["word-scramble"], bc.BY_KEY["name-scramble"]):
        for scrambled, word in zip(g.items, g.answers):
            assert sorted(scrambled) == sorted(word.upper()) and scrambled != word.upper()


def test_word_searches_hold_every_word():
    for g in bc.SEARCHES:
        ws = bc.search_of(g)
        assert len(ws.grid) == ws.size and all(len(row) == ws.size for row in ws.grid)
        lines = ["".join(row) for row in ws.grid] + ["".join(col) for col in zip(*ws.grid)]
        n = ws.size
        diag = ["".join(ws.grid[r + i][c + i] for i in range(n) if r + i < n and c + i < n)
                for r in range(n) for c in range(n) if r == 0 or c == 0]
        anti = ["".join(ws.grid[r + i][c - i] for i in range(n) if r + i < n and c - i >= 0)
                for r in range(n) for c in range(n) if r == 0 or c == n - 1]
        every = lines + diag + anti
        every += [s[::-1] for s in every]
        for word in g.items:
            assert any(word in s for s in every), (g.key, word)


def test_bingo_cards_are_unique_with_a_free_center():
    pics = bc.picture_cards()
    assert len(pics) == bc.PICTURE_BINGO_CARDS and len({tuple(c) for c in pics}) == len(pics)
    assert all(len(c) == 25 and c[12] is None and set(c[:12] + c[13:]) == {k for k, _ in bc.ICONS} for c in pics)
    words = bc.word_cards()
    assert len({tuple(c) for c in words}) == bc.WORD_BINGO_CARDS
    assert all(c[12] is None and len(set(c) - {None}) == 24 for c in words)


def test_seek_and_find_counts_match_the_key():
    g = bc.BY_KEY["seek-and-find"]
    placed = [icon for icon, *_ in bc.seek_layout(g)]
    for (icon, count), answer in zip(g.items, g.answers):
        assert placed.count(icon) == count and answer.startswith(str(count))


def test_match_key_points_at_the_right_letters():
    g = bc.BY_KEY["animal-match"]
    letters = dict(bc.match_letters(g))
    for line in bc.match_key(g):
        letter, name = line.split(" (")
        assert letters[letter] == name.rstrip(")")


def test_passing_games_end_on_a_win_and_have_cues():
    for key in ("pass-the-bottle", "pass-the-gift"):
        verses = bc.BY_KEY[key].items
        assert all("{L}" in v or "{R}" in v for v in verses[:-1])
        assert any(cue for v in verses for _part, cue in bs.cues(v))
        assert "keep" in verses[-1]
    assert bs.plain_cues("pass it {L} then {R}") == "pass it LEFT then RIGHT"


def test_buyer_text_is_clean():
    text = "\n".join([*(f"{g.title} {g.intro} {g.host} {g.items} {g.answers}" for g in bc.GAMES),
                      *(f"{s.title} {s.lines}" for s in bc.SIGNS), str(bc.HOW_TO), bc.STORY,
                      bl.ETSY_TITLE, " ".join(bl.ETSY_TAGS), bl.etsy_description()])
    assert ai_mentions(text) == [] and trademark_names(text) == [] and british_spellings(text) == []


def test_keyword_builds_this_product():
    archetype, fmt, _ = match_archetype(KEYWORD)
    assert archetype.key == "baby-shower-games" and fmt == "pdf"
    assert isinstance(find_entry(KEYWORD), bs.BabyShowerBuilder)


def test_etsy_title_and_tags():
    assert bl.ETSY_TITLE.lower().startswith(KEYWORD) and len(bl.ETSY_TITLE) <= 140
    assert len(bl.ETSY_TAGS) == 13 and all(len(t) <= 20 for t in bl.ETSY_TAGS)
    assert len(set(bl.ETSY_TAGS)) == 13
    assert bl.etsy_description().lower().startswith("these " + KEYWORD)


def test_buyer_download_is_four_etsy_safe_files(tmp_path):
    b = bs.BabyShowerBuilder()
    names = [p.name for p in b.buyer_files(tmp_path)] + [b.thank_you_name]
    assert len(names) == 4 and all(n.replace("-", "").replace(".", "").isalnum() for n in names)
    assert len(b.theme_blanks(tmp_path)) == 6 and set(b.deck_slide_counts().values()) == {bc.PAGE_COUNT}


def test_contents_links_every_game_and_section():
    listed = [row["page"] for col in bs.toc_columns() for _g, rows in col for row in rows]
    assert bs.toc_link_count() == bc.GAME_COUNT + 4 == len(listed)
    assert {bc.first_page(g.key) for g in bc.GAMES} <= set(listed)


def test_layout_numbers_fit_both_papers():
    for paper in bc.PAPERS:
        n = bs.numbers(paper)
        assert n["body_top"] < paper.h - n["body_bottom"] - 6
        assert 2 * n["pb_w"] + 0.3 <= paper.w - 2 * n["mx"] + 0.01          # 2 bingo cards side by side
        assert n["cards_top"] > 0.25 and n["cards_top"] + 2 * bc.CARD_H + n["card_gap"] < paper.h - 0.25
        assert bc.SIGN_W < paper.w and bc.SIGN_H < paper.h
    card_page = bc.BY_PAGE["advice-card"]          # the cards fill the sheet: no footer under them
    assert not bs.has_footer(card_page) and bs.has_footer(bc.BY_PAGE["baby-trivia"])


def test_listing_counts_match_the_file():
    facts = bl.listing_facts()
    assert facts["games"] == 60 and facts["signs"] == 12 and facts["themes"] == 3 and facts["files"] == 4
    content = bl.listing_content()
    assert len(content.slots) == 10 and [s.template for s in content.slots][:3] == ["cover", "included", "signature"]
    rendered = {r.name for r in content.renders} | {p.name for p in content.photos}
    for slot in content.slots:
        for name in slot.values.get("renders", ()):
            assert name in rendered, (slot.layout, name)


@pytest.mark.skipif(not ba.ASSETS.is_dir(), reason="the owner's art is not in this checkout")
def test_art_cuts_every_motif_and_icon():
    art = ba.prepare()
    for t in bc.THEMES:
        assert all(f"{t.key}:{m}" in art for m in t.motifs)
        with Image.open(art[f"{t.key}:header"]) as im:
            assert im.width >= 1800
    for k, _ in bc.ICONS:
        with Image.open(art[f"icon:{k}"]) as im:
            assert im.mode in ("P", "RGBA") and min(im.size) > 100
