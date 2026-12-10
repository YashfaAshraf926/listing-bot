"""Keyword handling: validation, normalisation and folder-safe slugs."""
from __future__ import annotations

import re

MAX_KEYWORD_LENGTH = 100
_ALLOWED = re.compile(r"^[a-z0-9][a-z0-9 '&\-]*$")


class KeywordError(ValueError):
    """The keyword is empty or contains characters we do not accept."""


def normalise_keyword(keyword: str) -> str:
    """Lower-case and collapse whitespace; reject unsafe or empty input."""
    if not isinstance(keyword, str):
        raise KeywordError("Keyword must be text.")
    cleaned = " ".join(keyword.lower().split())
    if not cleaned:
        raise KeywordError("Keyword is empty.")
    if len(cleaned) > MAX_KEYWORD_LENGTH:
        raise KeywordError(f"Keyword is longer than {MAX_KEYWORD_LENGTH} characters.")
    if not _ALLOWED.match(cleaned):
        raise KeywordError(
            f"Keyword '{keyword}' contains unsupported characters "
            "(use letters, numbers, spaces, - & ')."
        )
    return cleaned


def slugify(keyword: str) -> str:
    """'Monthly Budget Spreadsheet' -> 'monthly-budget-spreadsheet' (safe folder name)."""
    cleaned = normalise_keyword(keyword)
    slug = re.sub(r"[^a-z0-9]+", "-", cleaned).strip("-")
    return slug
