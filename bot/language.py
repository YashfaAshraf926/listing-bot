"""Buyer-facing text checks shared by generators and tests: US English, no AI mentions, no trademarked names."""
from __future__ import annotations

import re

# British spellings (word stems) that must not appear in buyer-facing text
BRITISH = re.compile(
    r"\b(\w*organis\w*|colour\w*|maths|\w*customis\w*|\w*personalis\w*|favourit\w*|centre\w*|behaviour\w*"
    r"|analys(e|ed|ing)|licence|catalogue|cheque|travell\w*|cancell(ed|ing)|labell(ed|ing)|modell(ed|ing)"
    r"|\w*prioritis\w*|\w*summaris\w*|\w*recognis\w*|\w*optimis\w*|\w*minimis\w*|\w*maximis\w*"
    r"|realis(e|ed|ing)|programme|grey|aluminium|instalment|enrolment|judgement)\b",
    re.IGNORECASE,
)


def british_spellings(text: str) -> list[str]:
    return sorted({m.group(0) for m in BRITISH.finditer(text)})


# Owner rule (CLAUDE.md, permanent): buyer-facing content never mentions AI or any AI tool.
# Case-sensitive "AI" (so "said", "aim" and Excel references like AI$10 don't match).
AI_WORDS = re.compile(
    r"(?<![A-Za-z$])A\.?I\.?(?![A-Za-z0-9$])"
    r"|(?i:\b(ai-generated|ai-made|ai-powered|artificial intelligence|gemini|chatgpt|gpt-?\d\w*|openai|midjourney"
    r"|dall-?e|stable diffusion|copilot|claude|anthropic|generative|machine learning|chatbot|llm)\b)"
)


def ai_mentions(text: str) -> list[str]:
    """Every AI mention in buyer-facing text (empty when clean)."""
    return sorted({m.group(0) for m in AI_WORDS.finditer(text)})


# Owner rule (CLAUDE.md Rule 11, permanent): no trademarked game or brand names in any listing (files, images,
# title, tags, description). Use generic names instead: "Guess the Price", "Baby Emoji Quiz", "Baby Story Fill-in".
# Bingo, trivia, charades, word search, crossword and scavenger hunt are generic and allowed.
TRADEMARKS = re.compile(
    r"(?i:\b("
    r"pictionary|mad[\s-]?libs?|(the\s+)?price\s+is\s+right|scrabble|jeopardy|family\s+feud|boggle|yahtzee"
    r"|monopoly|wheel\s+of\s+fortune|candy\s?land|connect\s+(four|4)|cards\s+against\s+humanity"
    r"|disney|pixar|marvel|barbie|lego|hello\s+kitty|winnie[\s-]the[\s-]pooh|peppa\s+pig|bluey|paw\s+patrol"
    r"|sesame\s+street|pok[eé]mon|harry\s+potter|grinch|starbucks|coca[\s-]?cola|pampers|huggies|gerber"
    r")\b|\bguess\s+who\?)"
)


def trademark_names(text: str) -> list[str]:
    """Every trademarked game or brand name in buyer-facing text (empty when clean)."""
    return sorted({m.group(0) for m in TRADEMARKS.finditer(text)})
