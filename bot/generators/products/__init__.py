"""Product types (archetypes) the bot can build, and how keywords map to them.

A keyword is classified into a format (xlsx / docx / pdf, PRD 7.1) by
bot.catalog, then matched to an archetype here. Keywords whose format has no
matching archetype yet are reported as "manual" with a clear reason.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from bot.catalog import FORMAT_MANUAL, canonical_words, classify
from bot.generators.package import ProductBuilder, SpreadsheetBuilder
from bot.generators.xlsx_gen import SpreadsheetProduct
from bot.keywords import normalise_keyword


class UnknownProductError(LookupError):
    """No product generator exists for the keyword (yet)."""


@dataclass(frozen=True)
class Archetype:
    key: str
    format: str
    label: str                                       # plain-English product type
    matches: Callable[[set[str]], bool]
    create: Callable[[str], ProductBuilder]          # keyword -> builder
    core_words: frozenset[str] = frozenset()         # a related keyword must contain one (tags)
    vocabulary: frozenset[str] = frozenset()         # ... and use only these (plus generic words)
    tag_ideas: tuple[str, ...] = ()                  # accurate product tags to complete the 13
    includes_spreadsheet: bool = False                # a printable that also ships a spreadsheet (its images may say so)


def _monthly_budget(keyword: str) -> ProductBuilder:
    from bot.generators.products import monthly_budget_listing
    from bot.generators.products.monthly_budget import MonthlyBudgetProduct
    return SpreadsheetBuilder("monthly-budget", MonthlyBudgetProduct(), monthly_budget_listing.listing_content)


_OTHER_BUDGETS = {"wedding", "business", "event", "project", "travel", "baby", "renovation", "holiday",
                  "christmas", "party", "construction", "college", "trip"}

ARCHETYPES: list[Archetype] = [
    Archetype("monthly-budget", "xlsx", "personal monthly budget spreadsheet",
              lambda t: "budget" in t and not t & _OTHER_BUDGETS, _monthly_budget,
              core_words=frozenset({"budget"}),
              vocabulary=frozenset({"budget", "spreadsheet", "planner", "tracker", "personal", "household",
                                    "family", "expense", "finance", "money", "income", "bill", "saving",
                                    "paycheck", "biweekly", "zero", "based"}),
              tag_ideas=("budget spreadsheet", "budget template", "expense tracker", "savings tracker",
                         "debt payoff tracker", "bill tracker", "budget dashboard", "monthly budget",
                         "personal budget", "household budget", "finance tracker", "savings goals",
                         "budget excel", "budget google sheet")),
]


def register(archetype: Archetype) -> None:
    """Add a product type (used by the archetype modules below)."""
    if any(a.key == archetype.key for a in ARCHETYPES):
        raise ValueError(f"Archetype '{archetype.key}' is already registered")
    ARCHETYPES.append(archetype)


def match_archetype(keyword: str) -> tuple[Archetype | None, str, str]:
    """(archetype or None, format, reason) for a keyword."""
    tokens = set(canonical_words(normalise_keyword(keyword)))
    fmt, reason = classify(tokens)
    if fmt == FORMAT_MANUAL:
        return None, fmt, reason
    for archetype in ARCHETYPES:
        if archetype.format == fmt and archetype.matches(tokens):
            return archetype, fmt, reason
    return None, fmt, f"no {fmt} generator for this product type yet"


def supported_keywords() -> list[str]:
    return [a.label for a in ARCHETYPES]


def find_entry(keyword: str) -> ProductBuilder:
    archetype, fmt, reason = match_archetype(keyword)
    if archetype is None:
        raise UnknownProductError(
            f"No product generator for '{keyword}' ({reason}). Supported product types: "
            f"{', '.join(supported_keywords())}"
        )
    return archetype.create(normalise_keyword(keyword))


def find_product(keyword: str) -> SpreadsheetProduct:
    """The spreadsheet product for an xlsx keyword (used by the xlsx tests and tools)."""
    builder = find_entry(keyword)
    if not isinstance(builder, SpreadsheetBuilder):
        raise UnknownProductError(f"'{keyword}' is not a spreadsheet product.")
    return builder.spreadsheet


# Product types in their own modules register themselves on import
from bot.generators.products import gantt, resume, calendar, cursive, funeral, thanks_suite, seating_suite, savings_suite, bookmark_suite, giftbox_suite, morris_suite, recipe_suite, deskcal, pockets, babyshower_suite, guestbook_suite, bridal_suite, debt_tracker_suite, rollcraft_suite, fairy_suite, wreath_suite, train_suite  # noqa: E402,F401  (registration)
