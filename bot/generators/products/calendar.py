"""Printable Calendar (PDF): a 31-page seasonal dated calendar and monthly planner.

Every month has its own palette and the owner's full-page watercolor frame (assets/frames, see
calendar_owner_art); the cover uses the owner's floral wreath (assets/calendar_art). US federal
holidays (bold) and popular observances and season starts are marked on the calendar pages.

Pages: cover, clickable contents + how to use, year at a glance, holidays and
important dates, yearly goals, then for every month a calendar page and a
planning page (goals, to-do list, habit tracker, notes), a notes page and the
next year at a glance. Every page has a clickable month bar for tablets.

US Letter and A4, landscape; Sunday-start and Monday-start versions. US
federal holidays are computed for the year (never typed by hand). Blank = clean
calendar; Sample = the same calendar with realistic plans written in.
"""
from __future__ import annotations

import calendar as cal
import datetime as dt
import logging
from dataclasses import dataclass, field
from pathlib import Path

from bot.colours import contrast_ratio, hex_to_rgb
from bot.config import AppConfig
from bot.generators.dates import shopping_year
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import A4, LETTER, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import calendar_art as art
from bot.generators.products.calendar_owner_art import OwnerArt, jpeg_colour
from bot.generators.products.calendar_icons import holiday_icon
from bot.generators.products.calendar_content import (
    BIRTHDAYS, GOAL_AREAS, HABITS, MONTH_PLANS, SAMPLE_GOALS, SAMPLE_PLANS, WORD_OF_THE_YEAR,
)
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

TEMPLATE = "printables/calendar.html"
FRONT_PAGES = ("Cover", "Contents", "Year at a Glance", "Holidays & Important Dates", "Goals")
BACK_PAGES = ("Notes", "Next Year at a Glance")
PAGES = len(FRONT_PAGES) + 12 * 2 + len(BACK_PAGES)          # 31
WEEKDAYS = ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat")
SUNDAY, MONDAY = 6, 0                         # calendar.Calendar(firstweekday=...)
WEEK_STARTS = {SUNDAY: "Sunday start", MONDAY: "Monday start"}
HERO_MONTH = 1                                # January page is the hero
OVERVIEW_TITLE = "Year at a Glance"
CALENDAR_LABEL, PLAN_LABEL, NOTES_LABEL = "Monthly calendar", "Monthly plan", "Notes and ideas"
TODO_LINES, HABIT_ROWS = 9, 4
SEASONS = ("Winter", "Spring", "Summer", "Fall")


def weekdays(first: int = SUNDAY) -> tuple[str, ...]:
    """Day headings in order, e.g. Mon..Sun for a Monday-start calendar."""
    start = WEEKDAYS.index("Mon") if first == MONDAY else 0
    return WEEKDAYS[start:] + WEEKDAYS[:start]


def calendar_year(today: dt.date | None = None) -> int:
    """From September on, people shop for next year's calendar."""
    return shopping_year(today)


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> dt.date:
    """n-th (1-based) weekday of a month; n = -1 for the last one. weekday: Monday = 0."""
    if n > 0:
        first = dt.date(year, month, 1)
        return first + dt.timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))
    last = dt.date(year, month, cal.monthrange(year, month)[1])
    return last - dt.timedelta(days=(last.weekday() - weekday) % 7)


def us_federal_holidays(year: int) -> dict[dt.date, str]:
    """The 11 US federal holidays (actual dates, not the observed weekday)."""
    mon, thu = 0, 3
    return {
        dt.date(year, 1, 1): "New Year's Day",
        _nth_weekday(year, 1, mon, 3): "Martin Luther King Jr. Day",
        _nth_weekday(year, 2, mon, 3): "Presidents' Day",
        _nth_weekday(year, 5, mon, -1): "Memorial Day",
        dt.date(year, 6, 19): "Juneteenth",
        dt.date(year, 7, 4): "Independence Day",
        _nth_weekday(year, 9, mon, 1): "Labor Day",
        _nth_weekday(year, 10, mon, 2): "Columbus Day",
        dt.date(year, 11, 11): "Veterans Day",
        _nth_weekday(year, 11, thu, 4): "Thanksgiving",
        dt.date(year, 12, 25): "Christmas Day",
    }


def easter(year: int) -> dt.date:
    """Western Easter Sunday (Anonymous Gregorian algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 19 * l) // 433
    month = (h + l - 7 * m + 90) // 25
    return dt.date(year, month, (h + l - 7 * m + 33 * month + 19) % 32)


# Equinoxes and solstices (US Eastern date). Astronomical, so taken from published tables;
# years outside the table simply show no season starts.
SEASON_STARTS = {
    2026: ((3, 20), (6, 21), (9, 22), (12, 21)),
    2027: ((3, 20), (6, 21), (9, 23), (12, 21)),
    2028: ((3, 19), (6, 20), (9, 22), (12, 21)),
    2029: ((3, 20), (6, 20), (9, 22), (12, 21)),
    2030: ((3, 20), (6, 21), (9, 22), (12, 21)),
}
SEASON_NAMES = ("First Day of Spring", "First Day of Summer", "First Day of Fall", "First Day of Winter")


def observances(year: int) -> dict[dt.date, str]:
    """Popular US observances that are not federal holidays (shown in a lighter style)."""
    sun = 6
    days = {
        dt.date(year, 2, 2): "Groundhog Day",
        dt.date(year, 2, 14): "Valentine's Day",
        _nth_weekday(year, 3, sun, 2): "Daylight Saving Begins",
        dt.date(year, 3, 17): "St. Patrick's Day",
        easter(year): "Easter",
        dt.date(year, 4, 22): "Earth Day",
        _nth_weekday(year, 5, sun, 2): "Mother's Day",
        _nth_weekday(year, 6, sun, 3): "Father's Day",
        dt.date(year, 10, 31): "Halloween",
        _nth_weekday(year, 11, sun, 1): "Daylight Saving Ends",
        _nth_weekday(year, 11, 3, 4) + dt.timedelta(days=1): "Black Friday",
        dt.date(year, 12, 24): "Christmas Eve",
        dt.date(year, 12, 31): "New Year's Eve",
    }
    for (month, day), name in zip(SEASON_STARTS.get(year, ()), SEASON_NAMES):
        days.setdefault(dt.date(year, month, day), name)
    return dict(sorted(days.items()))


@dataclass
class Day:
    number: int
    in_month: bool
    weekend: bool
    holiday: str = ""
    plans: list[str] = field(default_factory=list)
    observance: str = ""


@dataclass
class MiniMonth:
    name: str
    number: int
    weeks: list[list[int]]            # 0 = empty cell
    holidays: set[int]                # day numbers that are holidays
    year: int = 0


@dataclass
class MonthPlan:
    goals: list[str]                  # always 3 (blank: empty strings)
    todos: list[tuple[str, bool]]     # TODO_LINES rows: (text, done)
    dates: list[str]                  # important dates this month
    habits: list[tuple[str, set[int]]]  # HABIT_ROWS rows: (habit, days done)
    notes: str


@dataclass
class MonthPage:
    name: str
    number: int
    year: int
    weeks: list[list[Day]]
    days_in_month: int
    prev: MiniMonth
    next: MiniMonth
    plan: MonthPlan

    @property
    def anchor(self) -> str:
        return f"m{self.number:02d}"


def mini_month(year: int, month: int, first: int) -> MiniMonth:
    holidays = {d.day for d in us_federal_holidays(year) if d.month == month}
    return MiniMonth(cal.month_name[month], month, cal.Calendar(firstweekday=first).monthdayscalendar(year, month),
                     holidays, year)


def year_minis(year: int, first: int) -> list[MiniMonth]:
    return [mini_month(year, month, first) for month in range(1, 13)]


def _plan(month: int, days: int, sample: bool) -> MonthPlan:
    if not sample:
        return MonthPlan(["", "", ""], [("", False)] * TODO_LINES, [], [("", set())] * HABIT_ROWS, "")
    goals, todos, notes = MONTH_PLANS[month - 1]
    done = len(todos) // 2                                    # the first half are ticked off
    rows = [(text, i < done) for i, text in enumerate(todos)] + [("", False)] * (TODO_LINES - len(todos))
    habits = [(habit, {d for d in range(1, days + 1) if (d * (i + 3) + month) % (4 + i) != 0})
              for i, habit in enumerate(HABITS)]
    dates = [f"{day} – {text}" for day, text in sorted(SAMPLE_PLANS[month - 1].items())][:4]
    return MonthPlan(list(goals), rows, dates, habits, notes)


def month_pages(year: int, *, sample: bool, first: int = SUNDAY) -> list[MonthPage]:
    holidays, extra = us_federal_holidays(year), observances(year)
    pages = []
    grid = cal.Calendar(firstweekday=first)
    for month in range(1, 13):
        weeks = []
        for week in grid.monthdatescalendar(year, month):
            days = []
            for date in week:
                in_month = date.month == month
                plans = [SAMPLE_PLANS[month - 1][date.day]] if sample and in_month and \
                    date.day in SAMPLE_PLANS[month - 1] and date not in holidays and date not in extra else []
                days.append(Day(date.day, in_month, date.weekday() >= 5,
                                holidays.get(date, "") if in_month else "", plans,
                                extra.get(date, "") if in_month else ""))
            weeks.append(days)
        prev_y, prev_m = (year - 1, 12) if month == 1 else (year, month - 1)
        next_y, next_m = (year + 1, 1) if month == 12 else (year, month + 1)
        days_in_month = cal.monthrange(year, month)[1]
        pages.append(MonthPage(cal.month_name[month], month, year, weeks, days_in_month,
                               mini_month(prev_y, prev_m, first), mini_month(next_y, next_m, first),
                               _plan(month, days_in_month, sample)))
    return pages


def month_marker(month: int, year: int) -> str:
    """Text found only on that month's calendar page."""
    return f"{cal.month_name[month]} {year} · {CALENDAR_LABEL}"


def plan_marker(month: int, year: int) -> str:
    """Text found only on that month's planning page."""
    return f"{cal.month_name[month]} {year} · {PLAN_LABEL}"


def page_numbers() -> dict[str, int]:
    """Printed page number of every section (for the contents page)."""
    numbers = {name: i + 1 for i, name in enumerate(FRONT_PAGES)}
    for month in range(1, 13):
        numbers[f"m{month:02d}"] = len(FRONT_PAGES) + 2 * month - 1
    numbers["Notes"] = len(FRONT_PAGES) + 25
    numbers["Next Year at a Glance"] = len(FRONT_PAGES) + 26
    return numbers


MIN_BAR_CONTRAST = 3.0          # white bold labels on a filled bar
TINT_MIX = 0.85                 # page tint: 85% of the way from the wash to the soft tone
GARLAND_PX, FRAME_PX = 2400, 2000   # art resolution in the PDFs (~300 dpi at the printed size)
# Inner pages borrow a month's full-page frame (assets/frames); every month page uses its own
PAGE_FRAMES = {"contents": 4, "year": 6, "dates": 7, "goals": 9, "notes": 10, "nextyear": 12}


def bar_colour(t: art.MonthTheme) -> str:
    """Fill for bars with white labels: the accent, or its deep shade when the accent is too light."""
    white = (255, 255, 255)
    return t.accent if contrast_ratio(hex_to_rgb(t.accent), white) >= MIN_BAR_CONTRAST else t.deep


def page_tint(t: art.MonthTheme) -> str:
    """Soft page background matching the month's art (between its wash and its soft tone)."""
    a, b = hex_to_rgb(t.wash), hex_to_rgb(t.soft)
    return "".join(f"{round(x + (y - x) * TINT_MIX):02X}" for x, y in zip(a, b))


def _css_vars(t: art.MonthTheme) -> str:
    # The page tint as the art's JPEG background decodes it, so no box shows around the art
    return (f"--accent:#{t.accent};--deep:#{t.deep};--wash:#{t.wash};--soft:#{t.soft};--bar:#{bar_colour(t)};"
            f"--tint:#{jpeg_colour(page_tint(t))}")


def art_context(owner: OwnerArt | None = None) -> dict:
    """The owner's watercolor art for every page, flattened onto each page's tint (calendar_owner_art)."""
    owner = owner or OwnerArt()
    months = []
    for i, t in enumerate(art.THEMES):
        garland = owner.flattened(f"{i + 1:02d}", page_tint(t), GARLAND_PX)
        months.append(dict(css=_css_vars(t), garland=garland.uri, frame=owner.frame(i + 1).uri, aspect=round(garland.aspect, 3),
                           accent=t.accent, deep=t.deep, wash=t.wash, bar=bar_colour(t),
                           season=SEASONS[(i + 1) // 3 % 4]))
    y = art.YEAR_THEME
    strip = owner.flattened("Cover", page_tint(y), GARLAND_PX, art=owner.strip())
    frame = owner.flattened("Cover", page_tint(y), FRAME_PX)
    year_art = dict(css=_css_vars(y), strip=strip.uri, strip_aspect=round(strip.aspect, 3), frame=frame.uri)
    page_frames = {page: months[m - 1]["frame"] for page, m in PAGE_FRAMES.items()}
    return dict(month_art=months, year_art=year_art, page_frames=page_frames)


def template_context(year: int, *, sample: bool, first: int) -> dict:
    holidays = sorted(us_federal_holidays(year).items())
    return dict(
        **art_context(), observances=sorted(observances(year).items()),
        year=year, next_year=year + 1, sample=sample, week_start=WEEK_STARTS[first], weekdays=weekdays(first),
        months=month_pages(year, sample=sample, first=first), minis=year_minis(year, first),
        next_minis=year_minis(year + 1, first), holidays=holidays, page_total=PAGES, page_numbers=page_numbers(),
        overview_title=OVERVIEW_TITLE, calendar_label=CALENDAR_LABEL, plan_label=PLAN_LABEL, notes_label=NOTES_LABEL,
        birthdays=BIRTHDAYS if sample else {}, goal_areas=GOAL_AREAS,
        goals=SAMPLE_GOALS if sample else {}, word_of_the_year=WORD_OF_THE_YEAR if sample else "",
        habit_rows=HABIT_ROWS, todo_lines=TODO_LINES, holiday_icon=holiday_icon,
    )


class CalendarBuilder:
    archetype = "printable-calendar"
    format = "pdf"
    pages = PAGES

    # key: (file name part, paper, sample?, first weekday). Sunday start is the US default.
    VERSIONS = {
        "blank": ("Blank (US Letter)", LETTER, False, SUNDAY),
        "sample": ("Sample (US Letter)", LETTER, True, SUNDAY),
        "blank_a4": ("Blank (A4)", A4, False, SUNDAY),
        "blank_monday": ("Blank Monday Start (US Letter)", LETTER, False, MONDAY),
        "blank_monday_a4": ("Blank Monday Start (A4)", A4, False, MONDAY),
    }

    def __init__(self, year: int | None = None):
        self.year = year or calendar_year()
        self.name = f"Printable Calendar {self.year}"

    def _files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        return {key: (layout.sample_dir if sample else layout.blank_dir) / f"{self.name} - {label}.pdf"
                for key, (label, _paper, sample, _first) in self.VERSIONS.items()}

    def expected(self, folder: Path) -> SourceFiles:
        files = self._files(folder)
        layout = ProductFolder(folder)
        return SourceFiles(folder, files["blank"], files["sample"], layout.hero, layout.hero_full,
                           extras=(files["blank_a4"], files["blank_monday"], files["blank_monday_a4"]))

    def build(self, config: AppConfig, folder: Path, office: LibreOffice) -> SourceFiles:
        ProductFolder(folder).create()
        files = self._files(folder)
        with PdfRenderer(config.brand) as renderer:
            for key, (_label, paper, sample, first) in self.VERSIONS.items():
                renderer.render(TEMPLATE, files[key], paper=paper, landscape=True, pages=PAGES,
                                **template_context(self.year, sample=sample, first=first))
        log.info("Built %s (%d pages; Sunday + Monday start, US Letter + A4, Blank + Sample)", self.name, PAGES)
        source = self.expected(folder)
        render_pdf_images(files["sample"], marker=month_marker(HERO_MONTH, self.year),
                          canvas_colour=config.brand.canvas,
                          images=[HeroImage(source.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                                  HeroImage(source.hero_full, config.hero.full_width_px, trim=False)])
        return source

    def listing_content(self, year: int):
        from bot.generators.products.calendar_listing import listing_content
        return listing_content(self.year)


def _year_from_keyword(keyword: str) -> int | None:
    for word in keyword.split():
        if word.isdigit() and 2000 <= int(word) <= 2100:
            return int(word)
    return None


register(Archetype("printable-calendar", "pdf", "printable calendar (PDF)",
                   # Editorial / content / social calendars are content-planning products, not printable calendars
                   lambda t: "calendar" in t and not t & {"advent", "content", "social", "digital", "perpetual", "desk",
                                                          "editorial", "marketing", "posting", "blog"},
                   lambda keyword: CalendarBuilder(_year_from_keyword(keyword)),
                   core_words=frozenset({"calendar"}),
                   vocabulary=frozenset({"calendar", "planner", "holiday", "family", "landscape",
                                         "horizontal", "month", "year", "glance", "overview", "planning"}),
                   tag_ideas=("monthly calendar", "calendar printable", "year at a glance", "us holiday calendar",
                              "landscape calendar", "printable planner", "monthly planner", "calendar template",
                              "holiday calendar", "family calendar", "letter calendar", "a4 calendar",
                              "yearly calendar")))
