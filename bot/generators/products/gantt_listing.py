"""Listing images for the Gantt Chart Template ("Fresh Mint" identity, CLAUDE.md Rule 3).

Modeled on what sells for "gantt chart excel" (references/gantt chart excel/analysis.md):
light backgrounds, real laptop/tablet screens, big benefit headlines with one highlighted
word, badges, and a different layout on every image. Nothing is copied from competitors.
Every number comes from the generator.
"""
from __future__ import annotations

from bot.generators.products import gantt as g
from bot.generators.products.gantt_data import SAMPLE_TASKS
from bot.generators.xlsx_gen import Variant
from bot.images.content import (
    SCREEN, DesignedListing, Feature, FontFace, Identity, ImageSlot, RenderTarget, Shot, VideoDetail,
)

SAMPLE, BLANK = Variant.SAMPLE, Variant.BLANK
BIG, MEDIUM = 5600, 3400
LAPTOP, TABLET, CARD = 1.6, 4 / 3, 1.3          # screen shapes (width / height)
SPLIT = 1320 / 820                               # the before/after screen

HOME_MARKER = "Plan your project, link tasks and see every deadline on one timeline."
DAILY_MARKER = "12 weeks day by day: weekends shaded, today in gold."
DASH_MARKER = "Where the project stands today."
RAID_MARKER = "Risks, assumptions, issues and decisions: who owns them and what happens next."
SETTINGS_MARKER = "Name your phases and your team. Every dropdown updates."
TABLE_COLUMNS = ("Waits for #", "Status", "Variance", "Critical")
KANBAN_MARKER = "Every task as a card, sorted by status. Change status on the Gantt Chart."
WEEKLY_MARKER = "Pick any week: its tasks day by day, plus the recurring tasks due."
MONTHLY_MARKER = "Pick any month: active tasks, due dates and milestones per day."
RECURRING_MARKER = "Meetings, reports and checks that repeat: see the next due date."
TABLE_SHARE = 0.636         # task columns Task..Critical: their share of the sheet width right of #/Phase
STRIP = 2.2                # wide top-of-sheet views for blank vs sample

IDENTITY = Identity(
    key="gantt",
    accent="4F8A8B",            # teal (brand chart palette)
    accent_deep="41505A",       # slate
    ink="1D2830",
    paper="F3F8F8",
    wash="DCEFEC",              # fresh mint
    line="D3E1E3",
    display=(FontFace("IBMPlexSans-Variable.ttf", "100 700"),),
    sans=(FontFace("IBMPlexSans-Variable.ttf", "100 700"),),
)


def _sunday_label() -> str:
    """Header text of Sunday's column on the Weekly View today, e.g. "Sun 15"."""
    import datetime as dt
    today = dt.date.today()
    return f"Sun {(today + dt.timedelta(days=6 - today.weekday())).day}"


def _last_task_this_week() -> str:
    """The last sample task listed on the Weekly View today (its crop ends there)."""
    import datetime as dt
    from bot.generators.products.gantt_data import sample_start
    start, today = sample_start(), dt.date.today()
    monday = today - dt.timedelta(days=today.weekday())
    active = [t.name for t in SAMPLE_TASKS
              if start + dt.timedelta(days=t.start_day) <= monday + dt.timedelta(days=6)
              and start + dt.timedelta(days=t.start_day + t.days - 1) >= monday]
    return active[-1]


def listing_content(year: int) -> DesignedListing:
    first, last = SAMPLE_TASKS[0].name, SAMPLE_TASKS[-1].name
    renders = (
        RenderTarget("laptop_gantt", SAMPLE, g.GANTT_SUBTITLE, BIG, aspect=LAPTOP, trim=False),
        RenderTarget("table", SAMPLE, g.GANTT_SUBTITLE, BIG, crop_from=first, from_gap_pt=22, crop_x_from="Phase",
                     crop_until=SAMPLE_TASKS[22].name, until_pad_pt=8, box=(0, 0, TABLE_SHARE, 1), trim=False,
                     anchors=TABLE_COLUMNS),
        RenderTarget("top_blank", BLANK, g.GANTT_SUBTITLE, BIG, aspect=STRIP, trim=False),
        RenderTarget("top_sample", SAMPLE, g.GANTT_SUBTITLE, BIG, aspect=STRIP, trim=False),
        RenderTarget("dash_charts", SAMPLE, DASH_MARKER, BIG, aspect=LAPTOP, trim=False),
        RenderTarget("dash_lower", SAMPLE, DASH_MARKER, MEDIUM, crop_from="Workdays by owner", from_gap_pt=12,
                     crop_above="Tasks by status", trim=False),
        RenderTarget("kanban", SAMPLE, KANBAN_MARKER, BIG, aspect=1.9, trim=False),
        RenderTarget("weekly", SAMPLE, WEEKLY_MARKER, BIG, crop_from="Week of", from_gap_pt=6,
                     crop_until=_last_task_this_week(), until_pad_pt=8, crop_x_until=_sunday_label(), trim=False),
        RenderTarget("monthly", SAMPLE, MONTHLY_MARKER, BIG, crop_from="Blank = this month", from_gap_pt=10, crop_x_until="SUN",
                     x_until_pad_pt=62, trim=False),
        RenderTarget("daily", SAMPLE, DAILY_MARKER, BIG, crop_from="Start the view on", from_gap_pt=6, box=(0, 0, 0.5, 1),
                     aspect=1.25, trim=False),
        RenderTarget("recurring", SAMPLE, RECURRING_MARKER, BIG, aspect=1.9, trim=False),
        RenderTarget("laptop_home", SAMPLE, HOME_MARKER, MEDIUM, aspect=LAPTOP, trim=False),
    )
    tabs = len(g.TABS)
    slots = (
        ImageSlot("Main_Thumbnail", "thumb", "Gantt Chart Template", "Plan every task. Hit every deadline.",
                  (("mark", "Gantt"), ("render", "laptop_gantt"), ("tablet_render", "dash_lower"),
                   ("seal", (str(g.TASK_ROWS), "TASKS")),
                   ("pills", ("Kanban + calendar views", "Critical path", f"{g.CHARTS} dashboard charts")))),
        ImageSlot("Whole_Project", "timeline", "See Your Whole Project", "Automatic Gantt bars",
                  (("mark", "Whole"), ("render", "laptop_gantt"),
                   ("stats", ((str(g.TASK_ROWS), "task rows"), (str(g.WEEKS), "week timeline"), (str(tabs), "connected tabs"))))),
        ImageSlot("Smart_Columns", "pointers", "Smart Columns Do the Work", "Built-in logic",
                  (("mark", "Smart"), ("render", "table"), ("anchor_render", "table"), ("anchor_texts", TABLE_COLUMNS),
                   ("labels", (("Dependencies", "a task waits for another"), ("Auto status", "late tasks turn red"),
                               ("Baseline variance", "days late vs plan"), ("Critical path", "flagged for you"))))),
        ImageSlot("Blank_and_Sample", "beforeafter", "Blank Sheet or Ready Example", "Both included",
                  (("mark", "Ready"), ("left_render", "top_blank"), ("right_render", "top_sample"),
                   ("labels", ("Blank: your project", "Sample: website launch")))),
        ImageSlot("Dashboard", "dashboard", "Spot Delays Early", f"8 KPIs + {g.CHARTS} charts",
                  (("mark", "Delays"), ("render", "dash_charts"),
                   ("cards", (("Late tasks", "listed with due dates"), ("Next milestones", "always in view"),
                              ("Workload", "workdays per person"))))),
        ImageSlot("Kanban_Board", "kanban", "Kanban Board, Built In", "Cards move by themselves as status changes",
                  (("mark", "Kanban"), ("render", "kanban"),
                   ("statuses", (("Not started", "#8FA39A"), ("In progress", "#4F8A8B"), ("Waiting", "#C9962F"),
                                 ("Overdue", "#A3472E"), ("Done", "#41505A"))))),
        ImageSlot("Every_View", "views", "Week, Month or Day View", "Same tasks, no retyping",
                  (("mark", "Month"), ("renders", ("monthly", "weekly", "daily")),
                   ("labels", ("Monthly calendar", "Weekly view", f"Daily view: {g.DAYS // 7} weeks")))),
        ImageSlot("Recurring_Tasks", "recurring", "Never Miss a Recurring Task", "Next due date, calculated",
                  (("mark", "Recurring"), ("render", "recurring"),
                   ("kinds", (("Daily", "stand-ups, check-ins"), ("Weekly", "pick the weekday"),
                              ("Monthly", "pick the day of the month"))),
                   ("note", "Due this week shows up on the Weekly View automatically"))),
        ImageSlot("Ten_Tabs", "tabs", f"{tabs} Tabs, One Connected Plan", "What's inside",
                  (("mark", f"{tabs} Tabs"), ("render", "laptop_home"),
                   ("tabs", ((g.HOME, "settings, links, how to use"), (g.GANTT, f"{g.TASK_ROWS} tasks, critical path"),
                             (g.KANBAN, "cards by status"), (g.WEEKLY, "any week, day by day"),
                             (g.MONTHLY, "any month at a glance"), (g.DAILY, f"{g.DAYS // 7} weeks"),
                             (g.DASHBOARD, f"8 KPIs, {g.CHARTS} charts"), (g.RECURRING, "daily, weekly, monthly"),
                             (g.RAID, "risks and issues"), (g.SETTINGS, "phases and team"))))),
        ImageSlot("Excel_and_Sheets", "compat", "Works in Excel and Google Sheets", "One file, both apps",
                  (("mark", "Excel"), ("render", "laptop_gantt"), ("tablet_render", "monthly"),
                   ("apps", ("Microsoft Excel", "Google Sheets")),
                   ("badges", ("No macros", "Make a copy in one click", "Print-ready tabs")))),
    )
    return DesignedListing(
        title=g.GanttProduct.name,
        format_kicker="Excel & Google Sheets Template",
        renders=renders,
        identity=IDENTITY,
        slots=slots,
        video_details=(VideoDetail("table", "pan", (0.5, 0.4)), VideoDetail("kanban", "zoom", (0.4, 0.3))),
        highlights=(f"{g.TASK_ROWS} tasks, {g.WEEKS}-week timeline", "Kanban, weekly & monthly views", "Critical path + baseline"),
        features=(
            Feature("chart", "Automatic Gantt bars", "Bars, progress and milestones draw themselves from your dates."),
            Feature("link", "Dependencies", "Each task can wait for another; early starts are flagged."),
            Feature("alert", "Late tasks flagged", "Status updates itself: Done, In progress, Waiting, Overdue."),
            Feature("target", "Dashboard + RAID log", "Next milestones, workload, risks and issues in one place."),
        ),
        included=(
            Shot("laptop_home", g.HOME, "Settings, navigation, how to use"),
            Shot("laptop_gantt", g.GANTT, f"{g.TASK_ROWS} tasks, {g.WEEKS} weeks"),
            Shot("daily", g.DAILY, f"{g.DAYS // 7} weeks day by day"),
            Shot("dash_charts", g.DASHBOARD, "KPIs, late tasks, milestones, charts"),
            Shot("kanban", g.KANBAN, "Cards sorted by status"),
            Shot("recurring", g.RECURRING, "Daily, weekly, monthly"),
        ),
        steps=(
            Feature("download", "Download", "Instant digital download."),
            Feature("sheet", "Open your file", "In Excel, or make your own copy in Google Sheets."),
            Feature("edit", "Plan", "Add tasks; the timeline and dashboard update themselves."),
        ),
        apps=("Microsoft Excel", "Google Sheets", "LibreOffice Calc"),
        compat_note=".xlsx file  ·  No macros  ·  Print-ready tabs",
        mockup=SCREEN,
    )
