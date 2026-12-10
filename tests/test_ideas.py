"""listing_ideas.md: titles, tags, outline and honest 'pending' markers (PRD 10)."""
import re

import pytest

from bot.catalog import KeywordRow, build_groups, canonical_words
from bot.generators.products import find_entry, match_archetype
from bot.ideas import (
    MAX_MISSPELLED_TAGS, PENDING, IdeasError, accurate_for, build_ideas, is_stuffed, write_listing_ideas,
)
from bot.language import ai_mentions, british_spellings

KEYWORDS = ("monthly budget spreadsheet", "gantt chart excel", "cover letter template", "printable calendar")


def _row(keyword, kd=5, searches=100):
    return KeywordRow(keyword, kd, searches, "", "", "1 - x", None)


@pytest.fixture(params=KEYWORDS)
def product(request):
    keyword = request.param
    archetype = match_archetype(keyword)[0]
    builder = find_entry(keyword)
    return keyword, archetype, builder, builder.listing_content(2027)


def test_titles_follow_the_rules(product):
    keyword, archetype, builder, content = product
    ideas = build_ideas(keyword, [keyword], [], content, builder.format, archetype.tag_ideas)
    assert len(ideas.titles) == 3 and len(set(ideas.titles)) == 3
    for title in ideas.titles:
        assert len(title) <= 140
        assert title.lower().startswith(keyword)
        assert not is_stuffed(title)
        assert not british_spellings(title)


def test_thirteen_accurate_tags(product):
    keyword, archetype, builder, content = product
    variants = [keyword, "printable calander", "calender 2026", "weekly calender"]
    related = [_row("monthly calendar"), _row("budget planner pdf"), _row("google sheet resume")]
    ideas = build_ideas(keyword, variants, related, content, builder.format, archetype.tag_ideas)
    assert len(ideas.tags) == 13
    years = set(re.findall(r"20\d\d", content.title))
    for tag in ideas.tags:
        assert len(tag) <= 20 and tag == tag.lower()
        assert accurate_for(tag, builder.format, years), tag
    assert len(ideas.misspelled_tags) <= MAX_MISSPELLED_TAGS
    assert "calender 2026" not in ideas.tags          # a different year than the product


@pytest.mark.parametrize("tag, fmt, ok", [
    ("budget planner pdf", "xlsx", False), ("google sheet resume", "docx", False),
    ("editable calendar", "pdf", False), ("calendar 2026", "pdf", False), ("monthly calendar", "pdf", True),
])
def test_misleading_tags_are_rejected(tag, fmt, ok):
    assert accurate_for(tag, fmt, {"2027"}) is ok


def test_misspellings_buyers_type_are_kept_but_capped():
    keyword, archetype = "printable calendar", match_archetype("printable calendar")[0]
    builder = find_entry(keyword)
    variants = ["printable calander", "calender printable", "printable calender", "calender 2027",
                "simple calender", "blank calender"]
    ideas = build_ideas(keyword, variants, [], builder.listing_content(2027), "pdf", archetype.tag_ideas)
    assert "printable calander" in ideas.tags
    assert len(ideas.misspelled_tags) == MAX_MISSPELLED_TAGS
    for tag in ideas.misspelled_tags:
        assert " ".join(canonical_words(tag, singular=False)) != tag


def test_too_few_tags_is_an_error():
    builder = find_entry("gantt chart excel")
    with pytest.raises(IdeasError, match="accurate tags"):
        build_ideas("gantt chart excel", ["gantt chart excel"], [], builder.listing_content(2027), "xlsx", ())


def test_markdown_outline_and_pending_parts(tmp_path, product):
    keyword, archetype, builder, content = product
    group = build_groups([_row(keyword, searches=5400)])[0]
    path = write_listing_ideas(tmp_path, keyword=keyword, group=group, related=[], content=content,
                               fmt=builder.format, product_name=builder.name, product_tags=archetype.tag_ideas)
    text = path.read_text(encoding="utf-8")
    for section in ("## Titles", "## Tags", "## Description outline", "## Price", "What's included",
                    "Instant download, no physical item", "FAQ", "5,400 monthly searches"):
        assert section in text, section
    assert text.count(PENDING) >= 5                   # competitor parts are never invented
    assert not re.search(r"\$\s?\d", text.split("## Price")[1])   # no made-up prices
    assert not british_spellings(text)
    assert not ai_mentions(text)                      # owner rule: never mention AI to buyers


def test_suite_faq_names_only_the_products_own_editors_and_sizes():
    from bot.generators.products.recipe_listing import listing_content
    from bot.ideas import _faq
    faq = dict(_faq(listing_content(), "suite"))
    assert faq["Do I need Canva?"] == "No. Edit free in Google Slides."
    assert "Half Letter" in faq["Which paper sizes are included?"]
    assert "Word" not in " ".join(faq.values())
