"""Keyword sheet -> product groups -> format -> product type (PRD 3.1, 7.1).

* Rows come from data/Etsy_Keyword_Screening.xlsx, sheet "Keywords".
* Near-duplicates (plural/singular, word order, common misspellings such as
  "printable calander" / "calender printable") form one group, processed once;
  all variants are kept as tag ideas.
* Each group gets a format from its words (xlsx / docx / pdf) or "manual"
  when it is out of scope (SVG, fonts, Canva, coloring pages, ...).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from openpyxl import load_workbook

SHEET_NAME = "Keywords"
COLUMNS = ("Keyword", "KD (iSkills)", "Monthly Searches", "Digital Signal", "Risk Flag", "Check Batch",
           "Avg Price ($)")

# Common Etsy-search misspellings and joined words -> correct spelling (US English).
# Kept explicit (not fuzzy) so a real word is never "corrected" by accident.
SPELLING = {
    "calander": "calendar", "calender": "calendar", "calandar": "calendar", "calenders": "calendars",
    "coverletter": "cover letter", "birtday": "birthday", "bday": "birthday", "weeding": "wedding",
    "babyshower": "baby shower", "colouring": "coloring", "colours": "colors", "colour": "color",
    "gallary": "gallery", "asthetic": "aesthetic", "amigrumi": "amigurumi", "biz": "business",
    "resumé": "resume", "résumé": "resume", "cv's": "cv", "planer": "planner", "jounal": "journal",
    "checklist's": "checklist", "spreadsheat": "spreadsheet", "excell": "excel",
}

FORMAT_XLSX, FORMAT_DOCX, FORMAT_PDF, FORMAT_MANUAL = "xlsx", "docx", "pdf", "manual"

# PRD 7.1: out of scope or Phase 2 -> "manual" (with the reason shown to the owner)
_MANUAL = (
    ({"svg"}, "SVG files are out of scope"),
    ({"font"}, "fonts are out of scope"),
    ({"mp3"}, "audio is out of scope"),
    ({"preset"}, "presets are out of scope"),
    ({"stl"}, "3D files are out of scope"),
    ({"notion"}, "Notion templates are out of scope"),
    ({"canva"}, "Canva templates are Phase 2"),
    ({"invitation"}, "invitations are Canva templates (Phase 2)"),
    ({"invite"}, "invitations are Canva templates (Phase 2)"),
    ({"social"}, "social media templates are Phase 2"),
    ({"instagram"}, "social media templates are Phase 2"),
    ({"thumbnail"}, "social media templates are Phase 2"),
    ({"coloring"}, "coloring pages are Phase 2"),
    ({"clipart"}, "clipart is Phase 2"),
    ({"png"}, "PNG graphics are Phase 2"),
    ({"sticker"}, "stickers are Phase 2"),
    ({"wallpaper"}, "wallpapers are Phase 2"),
    ({"wall", "art"}, "wall art is Phase 2"),
    ({"pattern"}, "craft patterns are skipped"),
    ({"digital"}, "digital (hyperlinked) planners are not supported yet"),
    ({"app"}, "apps are out of scope"),
    ({"maker"}, "online makers are out of scope"),
    ({"card"}, "card designs are Canva templates (Phase 2)"),
)
_XLSX_STRONG = {"excel", "spreadsheet", "gantt", "xlsx"}
_PDF = {"printable", "pdf", "planner", "journal", "checklist", "worksheet", "calendar", "log", "tracker",
        "chart", "wheel", "cursive", "handwriting", "tracing", "bookmark", "game", "guest"}
# Printed paper goods whose name holds a manual word ("library card bookmark" is a bookmark, not a card design)
_PRINTED_GOODS = {"bookmark"}
_DOCX = {"resume", "cv", "contract", "agreement", "invoice", "letterhead", "sop", "note", "letter", "docx", "word"}
_XLSX_WEAK = {"budget", "inventory", "ledger", "spreadsheet"}


@dataclass(frozen=True)
class KeywordRow:
    keyword: str
    kd: float | None
    searches: int
    signal: str
    risk_flag: str
    batch: str
    avg_price: float | None


@dataclass
class KeywordGroup:
    key: str                                   # sorted canonical tokens, e.g. "calendar printable"
    rows: list[KeywordRow] = field(default_factory=list)

    @property
    def lead(self) -> KeywordRow:
        return max(self.rows, key=lambda r: (r.searches, -(r.kd or 0)))

    @property
    def keyword(self) -> str:
        """Correctly spelled lead keyword, e.g. 'printable calendar'."""
        return " ".join(canonical_words(self.lead.keyword, singular=False))

    @property
    def variants(self) -> list[str]:
        return [r.keyword for r in sorted(self.rows, key=lambda r: -r.searches)]

    @property
    def searches(self) -> int:
        return sum(r.searches for r in self.rows)

    @property
    def batch_number(self) -> int:
        return min(batch_number(r.batch) for r in self.rows)

    @property
    def risky(self) -> bool:
        return any(r.risk_flag for r in self.rows)

    @property
    def tokens(self) -> set[str]:
        return set(self.key.split())


def batch_number(batch: str) -> int:
    match = re.match(r"\s*(\d+)", batch or "")
    return int(match.group(1)) if match else 99      # "Skip - risk" and blanks sort last


def _singular(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def canonical_words(text: str, *, singular: bool = True) -> list[str]:
    """Lower-case words with known misspellings fixed (and plurals folded)."""
    words: list[str] = []
    for raw in re.findall(r"[a-z0-9'éè]+", (text or "").lower()):
        fixed = SPELLING.get(raw, raw)
        for word in fixed.split():
            words.append(_singular(word) if singular else word)
    return words


def group_key(text: str) -> str:
    return " ".join(sorted(set(canonical_words(text))))


# Searches for software or file tools ("microsoft word pdf", "pdf fill in form"), not products
_TOOL_WORDS = {"microsoft", "word", "pdf", "excel", "google", "sheet", "doc", "adobe", "acrobat", "fill", "in",
               "form", "convert", "converter", "editor", "online", "free", "download", "to", "file"}
# Documents that are always Word + Google Docs products, even with "printable" or "pdf" in the
# keyword ("printable resume", "rental agreement pdf"). Legal templates must carry a
# not-legal-advice disclaimer and never claim to be legally binding (owner decision).
_LEGAL_WORDS = {"agreement", "contract", "lease", "nda", "waiver"}
_DOCX_STRONG = {"resume", "cv"} | _LEGAL_WORDS


def classify(tokens: set[str]) -> tuple[str, str]:
    """(format, reason) for a keyword group, following PRD 7.1."""
    for required, reason in _MANUAL:
        if required == {"card"} and tokens & _PRINTED_GOODS:
            continue
        if required <= tokens:
            return FORMAT_MANUAL, reason
    if tokens and tokens <= _TOOL_WORDS:
        return FORMAT_MANUAL, "a search for a software tool, not a product"
    if tokens & _XLSX_STRONG or {"google", "sheet"} <= tokens:
        return FORMAT_XLSX, "spreadsheet keyword"
    if tokens & _DOCX_STRONG or {"cover", "letter"} <= tokens:
        return FORMAT_DOCX, "document keyword"
    if tokens & _PDF:
        return FORMAT_PDF, "printable keyword"
    if tokens & _DOCX or {"cover", "letter"} <= tokens:
        return FORMAT_DOCX, "document keyword"
    if tokens & _XLSX_WEAK:
        return FORMAT_XLSX, "spreadsheet keyword"
    return FORMAT_MANUAL, "format unclear from the keyword"


def _number(value) -> float | None:
    try:
        return float(value) if value not in (None, "") else None
    except (TypeError, ValueError):
        return None


def read_rows(path: Path) -> list[KeywordRow]:
    """All keyword rows from the sheet (validated header)."""
    if not path.is_file():
        raise FileNotFoundError(f"Keyword sheet not found: {path}. Put it in data/ as the PRD says.")
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        if SHEET_NAME not in workbook.sheetnames:
            raise ValueError(f"The keyword sheet has no '{SHEET_NAME}' tab.")
        rows = workbook[SHEET_NAME].iter_rows(values_only=True)
        header = [str(h).strip() if h is not None else "" for h in next(rows)]
        missing = [c for c in COLUMNS[:6] if c not in header]
        if missing:
            raise ValueError(f"The '{SHEET_NAME}' tab is missing columns: {', '.join(missing)}")
        index = {name: header.index(name) for name in COLUMNS if name in header}
        result = []
        for row in rows:
            keyword = row[index["Keyword"]]
            if not keyword or not str(keyword).strip():
                continue
            get = lambda col: row[index[col]] if col in index else None   # noqa: E731
            result.append(KeywordRow(
                keyword=" ".join(str(keyword).split()), kd=_number(get("KD (iSkills)")),
                searches=int(_number(get("Monthly Searches")) or 0), signal=str(get("Digital Signal") or ""),
                risk_flag=str(get("Risk Flag") or "").strip(), batch=str(get("Check Batch") or ""),
                avg_price=_number(get("Avg Price ($)")),
            ))
        return result
    finally:
        workbook.close()


def build_groups(rows: Iterable[KeywordRow]) -> list[KeywordGroup]:
    """Group near-duplicates; order by batch (1 -> 5), then monthly searches (desc)."""
    groups: dict[str, KeywordGroup] = {}
    for row in rows:
        key = group_key(row.keyword)
        if key:
            groups.setdefault(key, KeywordGroup(key)).rows.append(row)
    return sorted(groups.values(), key=lambda g: (g.batch_number, -g.searches, g.key))


# Words that describe a format or style, not a different product
GENERIC_WORDS = frozenset({
    "printable", "template", "pdf", "editable", "download", "instant", "simple", "minimalist", "modern", "clean",
    "professional", "pro", "basic", "best", "easy", "excel", "google", "sheet", "doc", "word", "microsoft",
    "letter", "a4", "us", "size", "page", "blank", "fillable", "monthly", "yearly", "annual",
    "2025", "2026", "2027", "2028", "for", "and", "the", "with", "of", "a", "to", "in",
})


def related_rows(rows: Iterable[KeywordRow], group: KeywordGroup, *, core: Iterable[str],
                 vocabulary: Iterable[str], limit: int = 60) -> list[KeywordRow]:
    """Other sheet keywords for the same product: they contain a core word of the product
    type and only words from its vocabulary (so 'calendar for elderly' or 'digital calendar'
    never become tags of a printable calendar). Risk-flagged rows are excluded. Low KD first."""
    core, allowed = set(core), set(vocabulary) | GENERIC_WORDS | group.tokens
    related = []
    for row in rows:
        if row.risk_flag or row.keyword in group.variants:
            continue
        tokens = set(canonical_words(row.keyword))
        if tokens & core and tokens <= allowed:
            related.append(row)
    related.sort(key=lambda r: ((r.kd if r.kd is not None else 99), -r.searches))
    return related[:limit]
