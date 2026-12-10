"""Cute Desk Calendar 2027: the content and the design system (owner plan, Nov 29, 2026).

Soft pastel, sweet but mature: the owner's 13 watercolor illustrations (assets/cute-desk-calendar-2027-printable:
cover + jan..dec) in 3 styles, Full Illustrated, Minimal Line and Floral Border = 39 designs (3 x 13), each in a
Sunday-start and a Monday-start version, in US Letter, A4 and the desk sizes 5 x 7 and 4 x 6 in. Plus a year at a
glance (one per week start), important dates and notes: 82 pages per size. One soft pastel per month. Pinyon Script
month names + Jost dates and labels (both Google Fonts, so the Google Slides decks keep them).
"""
from __future__ import annotations

import calendar as pycal
import datetime as dt
from dataclasses import dataclass

from bot.generators.products import calendar as base

YEAR = 2027
PRODUCT_NAME = "Cute Desk Calendar 2027"
STEM = "Cute-Desk-Calendar-2027"
ART_FOLDER = "cute-desk-calendar-2027-printable"
FONTS = {"script": {"regular": "PinyonScript-Regular.ttf"},
         "sans": {"regular": "Jost-Regular.ttf", "medium": "Jost-Medium.ttf", "semibold": "Jost-SemiBold.ttf"}}
SLIDES_FONTS = ("Pinyon Script", "Jost")
INK, MUTED, PAPER_WHITE, LINE = "3A3433", "7C7270", "FFFDFB", "E4DCD8"
SUNDAY, MONDAY = base.SUNDAY, base.MONDAY
WEEK_STARTS = ((SUNDAY, "sun", "Sunday start"), (MONDAY, "mon", "Monday start"))


@dataclass(frozen=True)
class Paper:
    key: str
    label: str
    w: float               # inches
    h: float
    desk: bool             # desk card: holidays as dots + a list under the grid


LETTER = Paper("letter", "US Letter", 8.5, 11.0, False)
A4 = Paper("a4", "A4", 8.27, 11.69, False)
DESK_5X7 = Paper("5x7", "5x7", 5.0, 7.0, True)
DESK_4X6 = Paper("4x6", "4x6", 4.0, 6.0, True)
PAPERS = (LETTER, A4, DESK_5X7, DESK_4X6)


@dataclass(frozen=True)
class Style:
    key: str
    name: str


STYLES = (Style("full", "Full Illustrated"), Style("minimal", "Minimal Line"), Style("floral", "Floral Border"))


@dataclass(frozen=True)
class Tone:
    key: str               # art file: cover, jan ... dec
    name: str
    tint: str              # the page's soft pastel
    deep: str              # titles, weekday row, holidays (readable on white and on the tint)


TONES = (
    Tone("cover", "Cover", "F9EEEC", "985B66"),
    Tone("jan", "January", "E6EEF6", "4E6E8E"),
    Tone("feb", "February", "F8E3E6", "9B4F60"),
    Tone("mar", "March", "EDE6F5", "6E5C92"),
    Tone("apr", "April", "E8F2DE", "5D7D47"),
    Tone("may", "May", "FCE7DC", "A5603F"),
    Tone("jun", "June", "FBE4DF", "AE5148"),
    Tone("jul", "July", "FBF3D8", "7F6E2B"),
    Tone("aug", "August", "DFF1EF", "3E7B78"),
    Tone("sep", "September", "F7EADC", "95653A"),
    Tone("oct", "October", "E6EBE0", "5B6C54"),
    Tone("nov", "November", "F2E8E4", "7E5F57"),
    Tone("dec", "December", "E3ECE6", "4D6A5B"),
)
MONTHS = TONES[1:]
COVER = TONES[0]
ART_KEYS = tuple(t.key for t in TONES)

# Real-life sample plans for the Sample files (the listing images show the editable Google Slides cells in use)
SAMPLE_EVENTS = {
    1: {5: "Back to work", 12: "Dentist 9:30", 20: "Book club", 28: "Pay rent"},
    2: {3: "Yoga class", 14: "Dinner at 7", 19: "Lily's recital", 26: "Pay rent"},
    3: {6: "Farmers market", 13: "Spring clean", 21: "Brunch w/ Kate", 27: "Pay rent"},
    4: {3: "Plant herbs", 10: "Car service", 17: "Mom's birthday", 28: "Pay rent"},
    5: {1: "Garden tour", 15: "Picnic", 22: "Book club", 27: "Pay rent"},
    6: {4: "Last school day", 12: "Beach trip", 25: "Pay rent", 27: "BBQ at Sam's"},
    7: {2: "Road trip", 15: "Dentist 2:00", 24: "Lake weekend", 28: "Pay rent"},
    8: {7: "Wedding", 16: "First day school", 21: "Book club", 27: "Pay rent"},
    9: {9: "Parent night", 18: "Apple picking", 25: "Brunch w/ Kate", 28: "Pay rent"},
    10: {2: "Pumpkin patch", 14: "Flu shot", 23: "Book club", 27: "Pay rent"},
    11: {6: "Craft fair", 13: "Car service", 20: "Plan Thanksgiving", 26: "Pay rent"},
    12: {4: "Decorate", 11: "Cookie swap", 18: "Holiday party", 28: "Pay rent"},
}
SAMPLE_DATES = {1: ("Jan 9  Anna's birthday",), 4: ("Apr 17  Mom's birthday",), 6: ("Jun 12  Anniversary",),
                8: ("Aug 7  Mia + Leo's wedding",), 10: ("Oct 30  Dad's birthday",), 12: ("Dec 18  Holiday party",)}


@dataclass(frozen=True)
class Cell:
    day: int                     # 0: outside the month
    weekend: bool
    holiday: str = ""            # federal holiday
    observance: str = ""         # a popular observance (lighter)
    event: str = ""              # sample mode only


def holidays(year: int = YEAR) -> dict[dt.date, tuple[str, bool]]:
    """{date: (name, federal)}: the 11 US federal holidays and the popular observances."""
    out = {d: (n, False) for d, n in base.observances(year).items()}
    out.update({d: (n, True) for d, n in base.us_federal_holidays(year).items()})
    return dict(sorted(out.items()))


def weekdays(first: int) -> tuple[str, ...]:
    return base.weekdays(first)


def month_weeks(month: int, first: int, sample: bool, year: int = YEAR) -> list[list[Cell]]:
    days = holidays(year)
    weeks = []
    for week in pycal.Calendar(firstweekday=first).monthdayscalendar(year, month):
        row = []
        for d in week:
            if not d:
                row.append(Cell(0, False))
                continue
            date = dt.date(year, month, d)
            name, federal = days.get(date, ("", False))
            row.append(Cell(d, date.weekday() >= 5, name if federal else "", "" if federal else name,
                            SAMPLE_EVENTS.get(month, {}).get(d, "") if sample else ""))
        weeks.append(row)
    return weeks


def month_holidays(month: int, year: int = YEAR) -> list[tuple[int, str, bool]]:
    return [(d.day, n, f) for d, (n, f) in holidays(year).items() if d.month == month]


@dataclass(frozen=True)
class Page:
    key: str                     # unique, e.g. "full-sun-jan", "yag-mon", "dates", "notes"
    kind: str                    # cover | month | yag | dates | notes
    style: str = ""
    first: int = SUNDAY
    tone: Tone = COVER
    month: int = 0

    @property
    def marker(self) -> str:
        return f"ZVDC-{self.key}"


def pages() -> tuple[Page, ...]:
    """82 pages: for each week start and style, a cover + 12 months; then 2 year-at-a-glance pages, important
    dates and notes."""
    out = []
    for first, fkey, _label in WEEK_STARTS:
        for style in STYLES:
            out.append(Page(f"{style.key}-{fkey}-cover", "cover", style.key, first, COVER))
            out += [Page(f"{style.key}-{fkey}-{t.key}", "month", style.key, first, t, i)
                    for i, t in enumerate(MONTHS, start=1)]
    out += [Page(f"yag-{fkey}", "yag", "", first, COVER) for first, fkey, _l in WEEK_STARTS]
    out += [Page("dates", "dates", "", SUNDAY, COVER), Page("notes", "notes", "", SUNDAY, COVER)]
    return tuple(out)


PAGES = pages()
BY_KEY = {p.key: p for p in PAGES}
DESIGNS = len(STYLES) * len(TONES)                     # 39 = 3 styles x (cover + 12 months)
assert DESIGNS == 39 and len(PAGES) == 82, (DESIGNS, len(PAGES))
