"""Listing images for the Printable Calendar ("Seasonal Garden" identity, CLAUDE.md Rule 3).

Modeled on what sells for "printable calendar 2027" (references/printable calendar 2027/analysis.md,
benchmark: a top seller for the keyword): a bright thumbnail with all 12 months large, a big bold title, a
gold "With US Holidays" seal and a ribbon; seasonal months up close, the four seasons, then what the
competitors do not show: holidays + observances, planning pages, Sunday/Monday start, tablet links
and two paper sizes. All art is the owner's watercolor (calendar_owner_art). Every number comes
from the generator.
"""
from __future__ import annotations

import math

from bot.generators.products import calendar as cl
from bot.generators.products import calendar_art as art
from bot.generators.products.calendar_owner_art import OwnerArt
from bot.generators.xlsx_gen import Variant
from bot.images.content import (
    Callout, DesignedListing, Feature, FontFace, Identity, ImageSlot, RenderTarget, Shot, VideoDetail,
)

SAMPLE, BLANK = Variant.SAMPLE, Variant.BLANK
BIG, MEDIUM, SMALL = 5200, 3300, 1500       # render widths (>= 2x the CSS width they are shown at)
SEAL_POINTS, SEAL_DIP = 30, 4.5             # thumbnail seal: 30 short rays
# Image 02 markers sit in the bottom-right corner of the day they explain. Day cells are 1/7 of the
# grid inside the framed page's 0.98 in side padding on an 11 in page; labels start 6 pt in; marker
# radius 28 px on the 1200 px page.
CELL_W, LABEL_IN, MARKER_R, MARKER_PAD = (11 - 2 * 0.98) / 11 / 7, 6 / 792, 28 / 1200, 0.008
CELL_DX, CELL_DY = CELL_W - LABEL_IN - MARKER_R - MARKER_PAD, 0.047   # below the label line, in the empty cell
# Image 08 tap ring: from 18 pt left of the month name (past the 7.5 pt dot + 7 pt gap, clear of the
# page number) to 8 pt right of it, as fractions of the 792 pt page width.
TAP_LEFT, TAP_RIGHT = 18 / 792, 8 / 792
THUMB_BACKGROUND, THUMB_TITLE = "FBE4E7", "B42F55"   # rich garden rose on light rose pink
THUMB_PANEL = ("D66F8F", "B8496D")          # bright garden rose behind the 12 months (our own color, not green)

IDENTITY = Identity(
    key="calendar",
    accent="B4475F",            # garden rose (brand palette)
    accent_deep="8E3047",
    ink="2E2926",
    paper="FBEFEA",             # warm blush (brighter than plain cream)
    wash="F6E0DA",
    line="E8D6CE",
    display=(FontFace("ListingSerif-Regular.ttf", 400), FontFace("ListingSerif-SemiBold.ttf", 700),
             FontFace("ListingSerif-MediumItalic.ttf", 500, "italic")),
    sans=(FontFace("Jost-Regular.ttf", 400), FontFace("Jost-Medium.ttf", 500), FontFace("Jost-SemiBold.ttf", 700)),
    video_background="F6DFE2",  # bright rose wash behind the video's pages
)


def _version(year: int, key: str) -> str:
    """Render source: one of the extra PDFs (by its file stem, see images.package)."""
    builder = cl.CalendarBuilder(year)
    return f"{builder.name} - {builder.VERSIONS[key][0]}"


def seal_outline(points: int = SEAL_POINTS, dip: float = SEAL_DIP) -> str:
    """CSS clip-path for a gold seal: a circle with `points` short rays (stays inside its box)."""
    coords = []
    for i in range(points * 2):
        r = 50 if i % 2 == 0 else 50 - dip
        angle = math.pi * i / points
        coords.append(f"{50 + r * math.cos(angle):.2f}% {50 + r * math.sin(angle):.2f}%")
    return f"polygon({', '.join(coords)})"


def _deco() -> tuple[str, str]:
    """The owner's rose corners (from the cover frame) for the top corners of an image."""
    owner = OwnerArt()
    return owner.corner("left").uri, owner.corner("right").uri


def _tone(month: int) -> tuple[str, str, str]:
    """A month's accent, deep tone and a background tint brighter than its page tint."""
    t = art.theme(month)
    return t.accent, t.deep, t.soft


def listing_content(year: int) -> DesignedListing:
    holidays, extra = cl.us_federal_holidays(year), cl.observances(year)
    n_holidays, n_extra, pages = len(holidays), len(extra), cl.PAGES
    month = {m: cl.month_marker(m, year) for m in range(1, 13)}
    year_page = f"{year} {cl.OVERVIEW_TITLE}"
    monday, a4 = _version(year, "blank_monday"), _version(year, "blank_a4")
    builder = cl.CalendarBuilder(year)
    files = tuple(f"{builder.name} - {label}.pdf" for label, *_ in builder.VERSIONS.values())
    feb_holiday = next(name for date, name in holidays.items() if date.month == 2)
    feb_extra = next(name for date, name in extra.items() if date.month == 2 and date.day > 2)
    feb_plan = "Yoga class"
    seasons = ((1, "Winter"), (4, "Spring"), (7, "Summer"), (10, "Fall"))
    deco = _deco()

    renders = (
        *(RenderTarget(f"m{m:02d}", SAMPLE, month[m], SMALL, trim=False) for m in range(1, 13)),
        *(RenderTarget(f"s{m:02d}", SAMPLE, month[m], MEDIUM, trim=False) for m, _ in seasons),
        RenderTarget("feb_big", SAMPLE, month[2], BIG, trim=False, anchors=(feb_holiday, feb_extra, feb_plan)),
        RenderTarget("mar", SAMPLE, month[3], MEDIUM, trim=False),
        RenderTarget("mar_plan", SAMPLE, cl.plan_marker(3, year), MEDIUM, trim=False),
        RenderTarget("may_sunday", BLANK, month[5], MEDIUM, trim=False),
        RenderTarget("may_monday", monday, month[5], MEDIUM, trim=False),
        RenderTarget("year", SAMPLE, year_page, BIG, trim=False),
        RenderTarget("contents", SAMPLE, "Contents", 4600, trim=False, anchors=("March",)),
        RenderTarget("cover", SAMPLE, "Seasonal Calendar & Planner", MEDIUM, trim=False),
        RenderTarget("dates", SAMPLE, "Holidays & important dates", BIG, trim=False),
        RenderTarget("goals", SAMPLE, f"{year} goals", MEDIUM, trim=False),
        RenderTarget("notes", SAMPLE, cl.NOTES_LABEL, MEDIUM, trim=False),
        RenderTarget("letter_year", BLANK, year_page, MEDIUM, trim=False),
        RenderTarget("a4_year", a4, year_page, MEDIUM, trim=False),
    )
    slots = (
        ImageSlot("All_12_Months", "twelve", f"Printable {year} Calendar", "12 illustrated months · PDF",
                  (("renders", tuple(f"m{m:02d}" for m in range(1, 13))), ("frame", OwnerArt().cover().uri),
                   ("background", THUMB_BACKGROUND), ("title_colour", THUMB_TITLE), ("panel", THUMB_PANEL),
                   ("year", str(year)), ("seal", ("With", "US Holidays", str(year))), ("seal_outline", seal_outline()),
                   ("ribbon", f"{pages} Pages + Monthly Planner"))),
        ImageSlot("Month_Up_Close", "closeup", "Holidays Marked, Room to Write", "February up close",
                  (("render", "feb_big"), ("callout_render", "feb_big"), ("card_width", 1240),
                   ("deco", deco), ("tone", _tone(2)),
                   # each marker sits inside the day it explains, in its bottom-right corner
                   ("callouts", (Callout(feb_holiday, "Federal holidays in bold", dx=CELL_DX, dy=CELL_DY, from_left=True),
                                 Callout(feb_extra, "Observances marked too", dx=CELL_DX, dy=CELL_DY, from_left=True),
                                 Callout(feb_plan, "Room to write every day", dx=CELL_DX, dy=CELL_DY, from_left=True))))),
        ImageSlot("Four_Seasons", "seasons", "A Fresh Look Every Season", "Its own colors and art each month",
                  (("seasons", tuple((f"s{m:02d}", label, art.theme(m).deep) for m, label in seasons)),
                   ("deco", deco))),
        ImageSlot("Plan_Each_Month", "spread", "Plan Each Month, Page by Page", "Calendar + planning page",
                  (("left_render", "mar"), ("right_render", "mar_plan"), ("deco", deco), ("tone", _tone(3)),
                   ("parts", ("Top 3 goals", "Important dates", "To-do list", "Habit tracker", "Notes")),
                   ("note", "24 monthly pages: a calendar and a plan for every month"))),
        ImageSlot("Year_at_a_Glance", "yearpage", "Your Whole Year on One Page", "Year at a glance",
                  (("render", "year"), ("deco", deco),
                   ("note", f"Tap a month to open it  ·  plus {year + 1} at a glance"))),
        ImageSlot("Bonus_Pages", "bonus", "Bonus Pages for a Planned Year", "Included in every file",
                  (("renders", ("dates", "goals", "notes")), ("deco", deco),
                   ("captions", ("Holidays, observances & birthdays", f"{year} goals", "Lined notes")),
                   ("extras", ((str(n_holidays), "US federal holidays"), (str(n_extra), "observances & seasons"),
                               ("6", "goal areas"), ("12", "habit trackers"))))),
        ImageSlot("Sunday_or_Monday", "weekstart", "Sunday or Monday Start", "Choose your week",
                  (("left_render", "may_sunday"), ("right_render", "may_monday"), ("deco", deco),
                   ("tone", _tone(5)), ("labels", ("Sunday start", "Monday start")),
                   ("hints", ("The classic US layout", "Weekends side by side")),
                   ("sizes", "Both week starts in US Letter and A4"))),
        ImageSlot("Tap_to_Jump", "tablet", "Tap Any Month to Jump There", "Works on a tablet too",
                  (("render", "contents"), ("anchor_render", "contents"), ("anchor_texts", ("March",)),
                   ("tap_pad", (TAP_LEFT, TAP_RIGHT)),
                   ("note", "Clickable contents and a month bar on every page"))),
        ImageSlot("Paper_Sizes", "sizes", "Print on US Letter or A4", "Two paper sizes",
                  (("letter_render", "letter_year"), ("a4_render", "a4_year"), ("deco", deco),
                   ("tone", _tone(8)),
                   ("letter", ("US Letter", "11 × 8.5 in", 11.0)), ("a4", ("A4", "297 × 210 mm", 11.69)))),
        ImageSlot("Your_Download", "download", "What's in Your Download", "Instant digital download",
                  (("render", "cover"), ("files", files),
                   ("facts", (f"{pages} pages in every file", "Print-ready PDF",
                              "Landscape pages", "Print as often as you like")))),
    )
    return DesignedListing(
        title=f"Printable Calendar {year}",
        format_kicker="Printable PDF Calendar",
        renders=renders,
        identity=IDENTITY,
        slots=slots,
        video_details=(VideoDetail("feb_big", "zoom", (0.3, 0.4)), VideoDetail("year", "zoom", (0.5, 0.45))),
        highlights=(f"{pages} pages", "Sunday or Monday start", "US Letter & A4"),
        features=(
            Feature("calendar", "12 seasonal monthly calendars", "Its own colors and watercolor art every month."),
            Feature("check", "A planning page every month", "Top 3 goals, to-do list, habit tracker and notes."),
            Feature("target", "Holidays already marked",
                    f"{n_holidays} US federal holidays and {n_extra} observances and seasons."),
            Feature("link", "Clickable on a tablet", "Tap the contents or the month bar to jump to any page."),
        ),
        included=(
            Shot("cover", "Cover", f"{year} seasonal cover"),
            Shot("contents", "Contents & how to use", "Clickable page index"),
            Shot("year", "Year at a glance", f"Plus {year + 1}"),
            Shot("dates", "Holidays & important dates", "Observances and birthdays"),
            Shot("goals", f"{year} goals", "Six life areas"),
            Shot("mar", "12 calendars + 12 planning pages", "Goals, to-do, habits, notes"),
        ),
        steps=(
            Feature("download", "Download", "Instant digital download after purchase."),
            Feature("pages", "Pick your version", "Sunday or Monday start, US Letter or A4."),
            Feature("printer", "Print and plan", "Print at home or at a print shop."),
        ),
        apps=("US Letter", "A4", "Any PDF reader"),
        compat_note=f"Printable PDF  ·  {pages} landscape pages  ·  Instant download",
    )
