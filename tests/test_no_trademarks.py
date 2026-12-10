"""Owner Rule 11 (CLAUDE.md, permanent): no trademarked game or brand names in any listing.

Listings are made from the generator code and templates (source files, listing images, video, Thank You PDF),
listing_ideas.md, the plan the 3 PM run builds from (references/next_day_plan.md) and the keyword files
(titles, tags, descriptions), so all of them are scanned. Bingo and other generic game names are allowed.
"""
from pathlib import Path

import pytest

from bot.config import PROJECT_ROOT
from bot.language import trademark_names
from tests.test_no_ai_mentions import BUYER_SOURCES, buyer_strings

REFERENCES = PROJECT_ROOT / "references"


@pytest.mark.parametrize("text", [
    "Baby Shower Pictionary", "Mad Libs story", "Mad-Lib", "The Price Is Right game", "price is right",
    "Bridal Scrabble", "Baby Jeopardy", "Family Feud slides", "Boggle", "Wheel of Fortune", "Disney baby shower",
    "Winnie the Pooh games", "Grinch baby shower", "Guess Who? card",
])
def test_trademarks_are_caught(text):
    assert trademark_names(text)


@pytest.mark.parametrize("text", [
    "Baby Shower Bingo", "Guess the Price", "Baby Emoji Quiz", "Baby Story Fill-in", "Baby Trivia",
    "Word Scramble", "Who Knows Mommy Best", "Charades", "Word Search", "Pass the Bottle", "Legendary",
    "Guess who the baby looks like", "Marvelous", "fresh feuds", "Google Slides, no Canva needed",
])
def test_generic_names_pass(text):
    assert trademark_names(text) == []


@pytest.mark.parametrize("path", BUYER_SOURCES, ids=lambda p: p.relative_to(PROJECT_ROOT).as_posix())
def test_generators_and_templates_name_no_trademark(path):
    assert trademark_names(buyer_strings(path)) == []


def test_existing_listing_ideas_name_no_trademark():
    for path in sorted((PROJECT_ROOT / "output").glob("*/06 Notes/listing_ideas.md")):
        assert trademark_names(path.read_text(encoding="utf-8")) == [], path


def test_plan_and_keyword_files_name_no_trademark():
    paths = [REFERENCES / "next_day_plan.md", *sorted((REFERENCES / "keywords").glob("*.md"))]
    for path in (p for p in paths if p.is_file()):
        assert trademark_names(path.read_text(encoding="utf-8")) == [], path
