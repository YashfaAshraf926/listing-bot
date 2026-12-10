"""Permanent checks for the Etsy text and every number a listing claims (owner rules, Nov 28, 2026).

* Title: at most 140 characters (Etsy's limit).
* Tags: exactly 13, each at most 20 characters, no repeats.
* Numbers: every count shown on the listing images, in the title, tags and description ("128 papers",
  "6 colorways", "42 pages", "an 18-page PDF") must equal the product's real count (its facts, taken from the
  files' own source of truth). A phrase with two different numbers anywhere is an error.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Mapping

TITLE_MAX, TAG_MAX, TAG_COUNT = 140, 20, 13
WORD_NUMBERS = {w: i for i, w in enumerate(("zero", "one", "two", "three", "four", "five", "six", "seven", "eight",
                                            "nine", "ten", "eleven", "twelve"))}


def check_title(title: str) -> list[str]:
    errors = []
    if not title.strip():
        errors.append("the title is empty")
    if len(title) > TITLE_MAX:
        errors.append(f"the title has {len(title)} characters (max {TITLE_MAX})")
    return errors


def check_tags(tags: Iterable[str]) -> list[str]:
    tags = list(tags)
    errors = []
    if len(tags) != TAG_COUNT:
        errors.append(f"{len(tags)} tags (Etsy takes exactly {TAG_COUNT})")
    errors += [f'tag "{t}" has {len(t)} characters (max {TAG_MAX})' for t in tags if len(t) > TAG_MAX]
    if len({t.lower() for t in tags}) != len(tags):
        errors.append("a tag is repeated")
    return errors


def _number(token: str) -> int | None:
    token = token.lower().replace(",", "")
    if token.isdigit():
        return int(token)
    return WORD_NUMBERS.get(token)


COMPOUND_HEADS = {"pdf", "pdfs", "zip", "zips", "pieces", "papers", "files", "cards", "sets"}


def claims(texts: Iterable[str], phrases: Iterable[str]) -> dict[str, set[int]]:
    """{phrase: every number written before it}, e.g. "128 papers", "Six Colorways", "an 18-page PDF".
    A phrase that only describes the next noun is not a claim about itself ("128 Pattern Papers",
    "2 ephemera PDFs")."""
    phrases = list(phrases)
    heads = COMPOUND_HEADS | {p.split()[-1].lower() for p in phrases}
    found: dict[str, set[int]] = {}
    words = "|".join(WORD_NUMBERS)
    for text in texts:
        for phrase in phrases:
            singular = phrase[:-1] if phrase.endswith("s") else phrase
            pattern = rf"\b(\d[\d,]*|{words})[\s-]+(?:{re.escape(phrase)}|{re.escape(singular)})\b(?:\s+(\w+))?"
            for m in re.finditer(pattern, text, re.IGNORECASE):
                following = (m.group(2) or "").lower()
                if following in heads and following != phrase.split()[-1].lower():
                    continue
                value = _number(m.group(1))
                if value is not None:
                    found.setdefault(phrase.lower(), set()).add(value)
    return found


def check_numbers(texts: Iterable[str], facts: Mapping[str, int]) -> list[str]:
    """Every claimed count must be the real one (facts: {"papers": 128, "colorways": 6, ...})."""
    errors = []
    for phrase, values in claims(list(texts), facts).items():
        real = facts[phrase] if phrase in facts else facts[next(k for k in facts if k.lower() == phrase)]
        wrong = sorted(v for v in values if v != real)
        if wrong:
            errors.append(f'"{phrase}": the listing says {", ".join(map(str, wrong))}, the files have {real}')
    return errors


def check_listing(title: str, tags: Iterable[str], description: str, image_texts: Iterable[str],
                  facts: Mapping[str, int]) -> list[str]:
    return [*check_title(title), *check_tags(tags),
            *check_numbers([title, *tags, description, *image_texts], facts)]


def image_texts(content) -> list[str]:
    """Every text a designed listing shows: headlines, kickers and all strings in the slots' data."""
    out: list[str] = []

    def walk(value) -> None:
        if isinstance(value, str):
            out.append(value)
        elif isinstance(value, (tuple, list)):
            for v in value:
                walk(v)

    for slot in content.slots:
        out += [slot.headline, slot.kicker]
        for key, value in slot.data:
            if not (key.endswith("render") or key.endswith("renders") or key.startswith("anchor")
                    or key in ("photo", "tiles", "pages", "steps")):
                walk(value)
            elif key in ("tiles", "pages", "steps"):           # (render, caption, ...): captions only
                for item in value:
                    walk(item[1:])
    return out
