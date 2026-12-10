"""listing_ideas.md for one product (PRD 10). The owner writes the final listing.

* Titles: 3 original ideas, main keyword first, max 140 characters, US English,
  no keyword stuffing.
* Tags: 13 tags (max 20 characters): the keyword group first (including
  misspelling variants buyers type), then related low-KD keywords from the
  keyword sheet, then product-type tags.
* Description outline built from the real file (what's included, features,
  steps, compatibility), plus FAQ. Owner rule: no mention of AI or any AI tool anywhere.
* Competitor-based parts (competitor titles, description structure, prices)
  are marked "pending competitor data" until the Etsy API is connected; the
  sheet has no price data, so nothing is invented.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

from bot.catalog import KeywordGroup, KeywordRow, canonical_words
from bot.images.content import ListingContent
from bot.language import ai_mentions, british_spellings, trademark_names

MAX_TITLE, MAX_TAG, TAG_COUNT = 140, 20, 13
MAX_MISSPELLED_TAGS = 4          # useful for search, but most tags should be spelled correctly
PENDING = "_Pending competitor data (Etsy API not connected yet)._"
FILE_NAME = "listing_ideas.md"
_SMALL_WORDS = {"a", "an", "and", "the", "for", "in", "of", "with", "to", "or", "at", "on", "by", "&", "|", "-", "–"}
FORMAT_TAGS = {
    "xlsx": ("excel template", "google sheets", "spreadsheet template", "instant download"),
    "docx": ("word template", "google docs template", "editable template", "instant download"),
    "pdf": ("printable pdf", "instant download", "print at home", "letter and a4"),
    "suite": ("google slides template", "editable template", "printable", "instant download"),
}
FORMAT_WORDS = {"xlsx": "Excel & Google Sheets", "docx": "Word & Google Docs", "pdf": "Printable PDF",
                "suite": "Google Slides, Word & PDF"}


class IdeasError(Exception):
    """Listing ideas break a rule (length, spelling, stuffing)."""


@dataclass(frozen=True)
class Ideas:
    titles: tuple[str, ...]
    tags: tuple[str, ...]
    misspelled_tags: tuple[str, ...]


def title_case(text: str) -> str:
    words = text.split()
    return " ".join(w if w.isupper() or w.isdigit() else (w.capitalize() if i == 0 or w.lower() not in _SMALL_WORDS
                    else w.lower()) for i, w in enumerate(words))


def is_stuffed(title: str) -> bool:
    """A content word used 3+ times reads as keyword stuffing."""
    words = [w for w in re.findall(r"[a-z0-9]+", title.lower()) if w not in _SMALL_WORDS]
    return any(n >= 3 for n in Counter(words).values())


def _content_words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _SMALL_WORDS}


def _compose(segments: Sequence[str], separator: str = " | ") -> str:
    """Join segments; skip a segment that mostly repeats the title (half or more of its
    words already there), would push a word to 3 uses, or would pass 140 characters."""
    title = segments[0]
    for segment in segments[1:]:
        words = _content_words(segment)
        if not words or len(words & _content_words(title)) * 2 >= len(words):
            continue
        candidate = f"{title}{separator}{segment}"
        if len(candidate) <= MAX_TITLE and not is_stuffed(candidate):
            title = candidate
    return title


def make_titles(keyword: str, content: ListingContent, fmt: str) -> tuple[str, ...]:
    # Lead with the product name when it starts with the keyword (e.g. "Printable Calendar 2027")
    main = content.title if content.title.lower().startswith(keyword.lower()) else title_case(keyword)
    h = [title_case(x) for x in content.highlights]
    f = [title_case(x.title) for x in content.features]
    candidates = (
        _compose([main, content.title, getattr(content, "format_words", "") or FORMAT_WORDS[fmt], h[0], h[2]]),
        _compose([f"{main}, {h[1]}", h[2], "Instant Download"]),
        _compose([main, f[0], f[1], h[0]]),
    )
    titles = []
    for title in candidates:
        if not title.lower().startswith(keyword.lower()):
            raise IdeasError(f"Title does not start with the main keyword: {title}")
        if is_stuffed(title) or len(title) > MAX_TITLE:
            raise IdeasError(f"Title breaks the length or repetition rule: {title}")
        if british_spellings(title):
            raise IdeasError(f"Title is not US English: {title}")
        titles.append(title)
    if len(set(titles)) != len(titles):
        raise IdeasError("Title ideas must all be different.")
    return tuple(titles)


# Words that would misdescribe a product of this format (e.g. "pdf" on an Excel file)
CONFLICTING_WORDS = {
    "xlsx": {"pdf", "printable", "word", "doc", "docx", "page", "digital"},
    "docx": {"excel", "sheet", "spreadsheet", "pdf", "printable", "fillable"},
    "pdf": {"excel", "sheet", "spreadsheet", "word", "doc", "docx", "editable", "fillable", "digital"},
    "suite": {"excel", "sheet", "spreadsheet", "canva", "fillable"},
}


def _clean_tag(text: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", text.lower()).split())


def accurate_for(tag: str, fmt: str, product_years: set[str]) -> bool:
    """False if the tag names another format or a year the product is not for."""
    words = set(canonical_words(tag))                  # plurals folded: "sheets" -> "sheet"
    years = {w for w in words if re.fullmatch(r"20\d\d", w)}
    return not (words & CONFLICTING_WORDS[fmt]) and years <= product_years


def make_tags(keyword: str, variants: Sequence[str], related: Sequence[KeywordRow], fmt: str,
              *, product_tags: Sequence[str] = (), product_years: set[str] = frozenset()
              ) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """13 tags (<= 20 chars): the keyword group (incl. misspellings), related sheet keywords
    (low KD first), the product type's own tags, then format tags; never a misleading one."""
    tags: list[str] = []
    misspelled: list[str] = []
    seen: set[tuple[str, ...]] = set()                 # same words in another form/order = duplicate

    def add(raw: str) -> None:
        tag = _clean_tag(raw)
        if not tag or len(tag) > MAX_TAG or len(tags) >= TAG_COUNT or not accurate_for(tag, fmt, set(product_years)):
            return
        is_misspelling = " ".join(canonical_words(tag, singular=False)) != tag
        key = (tag,) if is_misspelling else tuple(sorted(canonical_words(tag)))
        if key in seen or (is_misspelling and len(misspelled) >= MAX_MISSPELLED_TAGS):
            return
        seen.add(key)
        tags.append(tag)
        if is_misspelling:
            misspelled.append(tag)

    for raw in (keyword, *variants, *(r.keyword for r in related), *product_tags, *FORMAT_TAGS[fmt]):
        add(raw)
    return tuple(tags), tuple(misspelled)


def build_ideas(keyword: str, variants: Sequence[str], related: Sequence[KeywordRow], content: ListingContent,
                fmt: str, product_tags: Sequence[str] = ()) -> Ideas:
    titles = make_titles(keyword, content, fmt)
    years = set(re.findall(r"20\d\d", content.title))
    tags, misspelled = make_tags(keyword, variants, related, fmt, product_tags=product_tags, product_years=years)
    if len(tags) < TAG_COUNT:
        raise IdeasError(f"Only {len(tags)} accurate tags found; add tag ideas for this product type.")
    return Ideas(titles, tags, misspelled)


def render_markdown(*, keyword: str, group: KeywordGroup | None, ideas: Ideas, content: ListingContent,
                    fmt: str, product_name: str) -> str:
    lines = [f"# Listing ideas: {product_name}", ""]
    lines += [f"**Main keyword:** {keyword}"]
    if group:
        lead = group.lead
        kd = f"{lead.kd:g}" if lead.kd is not None else "n/a"
        lines += [f"**Keyword sheet:** {lead.searches:,} monthly searches, KD {kd}, batch {group.batch_number}",
                  f"**Variants buyers type:** {', '.join(group.variants)}"]
    lines += ["", "You write the final title, description and price. These are starting points built from the "
                  "real file and your keyword sheet.", ""]

    lines += ["## Titles", "", "**Competitor titles and their structure:** " + PENDING, "",
              "**Structure used below:** Main keyword | Format | Key benefits (max 140 characters).", ""]
    lines += [f"{i}. {t}  _( {len(t)} characters )_" for i, t in enumerate(ideas.titles, 1)]

    lines += ["", "## Tags (13, max 20 characters each)", ""]
    for tag in ideas.tags:
        note = "  _(misspelling buyers search for)_" if tag in ideas.misspelled_tags else ""
        lines.append(f"- `{tag}`{note}")
    lines += ["", "Order: the keyword group first, then related low-KD keywords from your sheet, then format tags.", ""]

    lines += ["## Description outline", "", "**How the top competitor structures its description:** " + PENDING, "",
              "**Suggested outline for ours:**", "",
              f"1. **Hook:** one sentence on the main benefit of the {content.title.lower()}.",
              "2. **What's included:**"]
    lines += [f"   - {shot.title}: {shot.caption}" for shot in content.included]
    lines += ["3. **Features:**"] + [f"   - {f.title}: {f.text}" for f in content.features]
    lines += ["4. **How it works:**"] + [f"   {i}. {s.title}: {s.text}" for i, s in enumerate(content.steps, 1)]
    lines += [f"5. **Compatibility:** {', '.join(content.apps)} ({content.compat_note.replace(chr(183), '-')}).",
              "6. **Instant download, no physical item.** Nothing will be shipped.",
              "7. **FAQ:**"]
    lines += [f"   - **{q}** {a}" for q, a in _faq(content, fmt)]
    lines += [""]

    lines += ["## Price", "",
              "- **Top-10 competitor price range (min / median / max):** " + PENDING,
              "- **Main competitor's price:** " + PENDING,
              "- **Keyword sheet:** the 'Avg Price ($)' column is empty for this keyword group.",
              "- **Suggested range:** " + PENDING + " It will be set from the top-10 prices once the Etsy API "
              "is connected.", ""]
    text = "\n".join(lines)
    problems = british_spellings(text)
    if problems:
        raise IdeasError(f"listing_ideas.md is not US English: {problems}")
    if ai_mentions(text):
        raise IdeasError(f"listing_ideas.md mentions AI (owner rule): {ai_mentions(text)}")
    if trademark_names(text):
        raise IdeasError(f"listing_ideas.md names a trademark (owner Rule 11): {trademark_names(text)}")
    return text


EDITORS = ("Google Slides", "Google Docs", "Google Sheets", "Microsoft Word", "Microsoft Excel")


def _faq(content: ListingContent, fmt: str) -> list[tuple[str, str]]:
    faq = [("Is this a physical product?", "No. It is an instant digital download; nothing is shipped.")]
    if fmt == "xlsx":
        faq += [("Do I need Excel?", "No. It also works in Google Sheets (free) and LibreOffice Calc."),
                ("Can I change the categories and colors?", "Yes. Peach cells are for typing; tabs can be unprotected "
                 "(no password) to change anything else.")]
    elif fmt == "docx":
        faq += [("Do I need Microsoft Word?", "No. You can make your own copy in Google Docs (free)."),
                ("Which paper sizes are included?", "US Letter and A4.")]
    elif fmt == "suite":
        editors = [a for a in getattr(content, "apps", ()) if a in EDITORS] or ["Google Slides"]
        joined = editors[0] if len(editors) == 1 else ", ".join(editors[:-1]) + " or " + editors[-1]
        faq += [("Do I need Canva?", f"No. Edit free in {joined}."),
                ("Which paper sizes are included?", getattr(content, "sizes", "") or "Print sheets for US Letter and A4.")]
    else:
        faq += [("Which paper sizes are included?", "US Letter and A4 PDFs."),
                ("Can I print it more than once?", "Yes, for your own personal use.")]
    return faq


def write_listing_ideas(folder: Path, *, keyword: str, group: KeywordGroup | None, related: Sequence[KeywordRow],
                        content: ListingContent, fmt: str, product_name: str,
                        product_tags: Sequence[str] = ()) -> Path:
    variants = group.variants if group else [keyword]
    ideas = build_ideas(keyword, variants, related, content, fmt, product_tags)
    path = folder / FILE_NAME
    path.write_text(render_markdown(keyword=keyword, group=group, ideas=ideas, content=content, fmt=fmt,
                                    product_name=product_name), encoding="utf-8")
    return path
