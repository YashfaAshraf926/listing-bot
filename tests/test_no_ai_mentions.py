"""Owner rule (CLAUDE.md, permanent): buyer-facing content never mentions AI or any AI tool.

Buyer-facing text comes from the generator code and templates (source files, listing images, video,
Thank You PDF, guides) and from listing_ideas.md (titles, tags, description), so all of them are scanned.
"""
import ast
import re
from pathlib import Path

import pytest

from bot.config import PROJECT_ROOT
from bot.language import ai_mentions

BOT = PROJECT_ROOT / "bot"
BUYER_SOURCES = [
    *sorted((BOT / "generators").rglob("*.py")),
    *sorted((BOT / "generators" / "templates").rglob("*.html")),
    *sorted((BOT / "images").rglob("*.py")),
    *sorted((BOT / "images" / "templates").rglob("*.html")),
    BOT / "ideas.py", BOT / "thankyou.py", BOT / "video.py", BOT / "listing_media.py", BOT / "product_notes.py",
]


@pytest.mark.parametrize("text", [
    "Made with AI", "AI-generated art", "ai-generated", "Designed in Gemini", "ChatGPT prompts",
    "Midjourney art", "artificial intelligence", "Claude", "made by A.I.", "Generative art",
])
def test_ai_mentions_are_caught(text):
    assert ai_mentions(text)


@pytest.mark.parametrize("text", [
    "=IF(AI$10<=$J11,1,0)", "Said the bride", "Aim for 8 guests", "AIRPORT", "Maid of honor", "Rain plan",
    "Fair trade", "SAID", "Detail", "Thai menu",
])
def test_normal_words_and_cell_references_pass(text):
    assert ai_mentions(text) == []


def buyer_strings(path: Path) -> str:
    """The text a generator can put in front of buyers: string literals in Python (not docstrings,
    error messages or log lines, which only the owner and developers see); template text without comments."""
    source = path.read_text(encoding="utf-8")
    if path.suffix == ".html":
        return re.sub(r"<!--.*?-->|\{#.*?#\}", "", source, flags=re.S)
    tree = ast.parse(source)
    skip: set[int] = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr) \
                and isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value, str):
            skip.add(id(body[0].value))                                         # docstring
        is_log = isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) \
            and isinstance(node.func.value, ast.Name) and node.func.value.id in ("log", "logging", "logger")
        if isinstance(node, ast.Raise) or is_log:
            skip.update(id(n) for n in ast.walk(node))
    return "\n".join(n.value for n in ast.walk(tree)
                     if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in skip)


@pytest.mark.parametrize("path", BUYER_SOURCES, ids=lambda p: p.relative_to(PROJECT_ROOT).as_posix())
def test_generators_and_templates_never_mention_ai(path):
    assert path.is_file(), path
    assert ai_mentions(buyer_strings(path)) == []


def test_existing_listing_ideas_never_mention_ai():
    for path in sorted((PROJECT_ROOT / "output").glob("*/06 Notes/listing_ideas.md")):
        assert ai_mentions(path.read_text(encoding="utf-8")) == [], path
