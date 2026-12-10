"""Gantt Chart Template (xlsx): a 10-tab project planner in the "Blueprint Slate" design.

One task list (Gantt Chart, 500 rows) feeds every other view, so nothing is typed twice:
Kanban Board, Weekly View, Monthly Calendar, Daily View and the Dashboard read it through
small hidden helper columns. Recurring Tasks and the RAID Log have their own lists.

Features: phases, owners, priority, milestones, dependencies, workdays, % done, automatic
status, baseline vs actual with variance, a critical-path flag (the dependency chain that
drives the end date), a 26-week timeline, and 9 dashboard charts.

No macros, no array formulas, no circular references: works the same in Excel, Google
Sheets and LibreOffice.
"""
from __future__ import annotations

import datetime as dt

from openpyxl import Workbook
from openpyxl.chart import Reference
from openpyxl.styles import Alignment, Border, Font, Side
from openpyxl.utils import get_column_letter

from bot.generators.products import Archetype, register
from bot.generators.products import gantt_style as gs
from bot.generators.products.gantt_data import (
    MILESTONE, SAMPLE_PHASES, SAMPLE_PROJECT, SAMPLE_RAID, SAMPLE_RECURRING, SAMPLE_SLIPS, SAMPLE_TASKS, SAMPLE_TEAM,
    TASK, sample_start,
)
from bot.generators.xlsx_charts import SeriesSpec, column_chart, doughnut_chart, place_chart
from bot.generators.xlsx_gen import BuildContext
from bot.generators.xlsx_styles import INTEGER_FORMAT, LONG_DATE_FORMAT, PERCENT_FORMAT, CellKind, Theme
from bot.generators.xlsx_widgets import UNLOCKED, Column, SheetPainter, sheet_ref

HOME, GANTT, KANBAN, WEEKLY, MONTHLY, DAILY, DASHBOARD, RECURRING, RAID, SETTINGS = (
    "Project Home", "Gantt Chart", "Kanban Board", "Weekly View", "Monthly Calendar", "Daily View", "Dashboard",
    "Recurring Tasks", "RAID Log", "Settings")
TABS = (HOME, GANTT, KANBAN, WEEKLY, MONTHLY, DAILY, DASHBOARD, RECURRING, RAID, SETTINGS)
GANTT_SUBTITLE = "Plan every task, link dependencies and see every deadline week by week."
FOOTER = "Bars redraw as you type: teal = planned, slate = done, coral = critical path, gold = milestone or this week."
TASK_ROWS, WEEKS, DAYS, CHARTS = 500, 26, 84, 9
PHASES_N, TEAM_N, RAID_ROWS, RECURRING_ROWS = 8, 10, 30, 20
KANBAN_ROWS, WEEK_ROWS, CHAIN_ROWS = 40, 40, 60
STATUSES = ("Not started", "In progress", "Waiting", "Overdue", "Done")
PRIORITIES = ("High", "Medium", "Low")
EVERY = ("Daily", "Weekly", "Monthly")
WEEKDAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
RAID_TYPES = ("Risk", "Assumption", "Issue", "Decision")
RAID_STATUSES = ("Open", "In progress", "Closed")
BLANK_PHASES = ("Planning", "Design", "Build", "Testing", "Launch")
CRITICAL = "Critical"
DIAMOND = "◆"
DAYS_FORMAT = '0;-0;""'
VARIANCE_FORMAT = '+0;-0;0'
CORAL = "D9876F"

PROJECT_NAME_CELL, PROJECT_START_CELL = "D8", "D9"

# --- Gantt Chart columns and rows (formulas and tests share these) ---------------------------
HEADER_ROW = 10
FIRST_TASK = HEADER_ROW + 1                          # 11
LAST_TASK = FIRST_TASK + TASK_ROWS - 1               # 310
FOOTER_ROW = LAST_TASK + 2
COLS = dict(num="B", phase="C", task="D", owner="E", priority="F", type="G", dep="H", start="I", end="J",
            workdays="K", done="L", status="M", bstart="N", bend="O", variance="P", critical="Q")
FIRST_WEEK_COL = 19                                   # S (R is a spacer)
LAST_WEEK_COL = FIRST_WEEK_COL + WEEKS - 1
WEEK_LETTERS = tuple(get_column_letter(FIRST_WEEK_COL + i) for i in range(WEEKS))
_H = LAST_WEEK_COL + 3                                # hidden helper columns after the timeline
HELPER_MILESTONE, HELPER_LATE, HELPER_MS_DATE, HELPER_WEEK, HELPER_CHAIN = (get_column_letter(_H + i) for i in range(5))
KANBAN_HELPERS = {s: get_column_letter(_H + 5 + i) for i, s in enumerate(STATUSES)}

# --- other tabs -------------------------------------------------------------------------------
WEEK_PICK, WEEK_START = "D7", "$H$7"                  # Weekly View: chosen date, computed Monday
MONTH_PICK, MONTH_START = "D7", "$H$7"                # Monthly Calendar
DAILY_START_CELL, DAILY_START_ABS = "F7", "$F$7"
DAILY_FIRST_DAY_COL = 8
DAY_LETTERS = tuple(get_column_letter(DAILY_FIRST_DAY_COL + i) for i in range(DAYS))
LIST_PHASE_FIRST, LIST_TEAM_FIRST = 9, 9
REC_FIRST = 11
MONTH_HELPER_COL, MONTH_HELPER_ROW = 14, 30           # Monthly Calendar: hidden 42 x TASK_ROWS block
REC_LAST = REC_FIRST + RECURRING_ROWS - 1


def _rng(col: str, sheet: str | None = None) -> str:
    """A whole task column on the Gantt Chart, e.g. $D$11:$D$310 (optionally from another tab)."""
    local = f"${col}${FIRST_TASK}:${col}${LAST_TASK}"
    return f"'{sheet}'!{local}" if sheet else local


def _project_start() -> str:
    start = sheet_ref(HOME, PROJECT_START_CELL)
    return f"IF(ISNUMBER({start}),{start},TODAY())"


def _week_start() -> str:
    return f"'{WEEKLY}'!{WEEK_START}"


def _input(ws, theme: Theme, cell: str, value=None, *, number_format: str | None = None) -> None:
    c = ws[cell]
    c.value = value
    c.fill = theme.fill(gs.INPUT)
    c.font = Font(name=gs.BODY_FONT, size=11, bold=True, color=gs.SLATE)
    c.protection = UNLOCKED
    c.alignment = Alignment(horizontal="center", vertical="center")
    if number_format:
        c.number_format = number_format


def _head_cells(ws, theme: Theme, row: int, first_col: int, texts, fill: str) -> None:
    for k, text in enumerate(texts):
        cell = ws.cell(row=row, column=first_col + k, value=text or None)
        cell.font = Font(name=gs.BODY_FONT, size=9, bold=True, color="FFFFFF")
        cell.fill = theme.fill(fill)


def _body_cell(cell, formula: str, fmt: str | None = None) -> None:
    cell.value = formula
    cell.font = Font(name=gs.BODY_FONT, size=9, color=gs.INK)
    cell.border = Border(bottom=Side(style="thin", color=gs.RULE))
    if fmt:
        cell.number_format = fmt


class GanttProduct:
    name = "Gantt Chart Template"
    hero_sheet = GANTT
    hero_marker = GANTT_SUBTITLE
    hero_crop_marker = FOOTER

    def build(self, ctx: BuildContext) -> Workbook:
        sample = ctx.is_sample
        theme = gs.gantt_theme(ctx.theme.brand)
        wb = Workbook()
        wb.remove(wb.active)
        start = sample_start() if sample else None
        for tab in TABS:
            wb.create_sheet(tab)
        self._home(wb[HOME], theme, start)
        self._settings(wb[SETTINGS], theme, sample)
        self._gantt(wb[GANTT], theme, start)
        self._kanban(wb[KANBAN], theme)
        self._weekly(wb[WEEKLY], theme)
        self._monthly(wb[MONTHLY], theme)
        self._daily(wb[DAILY], theme)
        self._dashboard(wb[DASHBOARD], theme)
        self._recurring(wb[RECURRING], theme, start)
        self._raid(wb[RAID], theme, start)
        wb.active = 0
        colours = {HOME: gs.GOLD, GANTT: gs.TEAL, KANBAN: gs.TEAL, WEEKLY: gs.TEAL, MONTHLY: gs.TEAL, DAILY: gs.TEAL,
                   DASHBOARD: gs.GOLD, RECURRING: gs.SLATE, RAID: gs.SLATE, SETTINGS: gs.SLATE}
        for tab, colour in colours.items():
            wb[tab].sheet_properties.tabColor = colour
        return wb

    # ------------------------------------------------------------------ Project Home
    def _home(self, ws, theme: Theme, start: dt.date | None) -> None:
        p = SheetPainter(ws, theme)
        p.set_widths({"A": 2, "B": 5, "C": 22, "D": 30, "E": 18, "F": 18, "G": 18, "H": 18, "I": 18, "J": 2})
        gs.header(ws, title=self.name, subtitle="Plan your project, link tasks and see every deadline on one timeline.",
                  last_col=9, tabs=TABS, current=HOME, tab_width=16)
        gs.section(ws, 7, 2, 4, "Your project")
        for i, (label, value) in enumerate((("Project name", SAMPLE_PROJECT if start else None), ("Project start", start))):
            row = 8 + i
            gs.note(ws, row, 3, label, size=10, colour=gs.INK, bold=True)
            _input(ws, theme, f"D{row}", value, number_format=LONG_DATE_FORMAT if i else None)
            ws.row_dimensions[row].height = 24
        p.date_rule(PROJECT_START_CELL)
        gs.note(ws, 10, 3, "The name titles every tab. The timeline starts on the Monday of the start week.")
        gs.section(ws, 7, 6, 9, "At a glance")
        G = lambda col: _rng(COLS[col], GANTT)                  # noqa: E731
        gs.stat_tile(ws, 8, 6, "Progress", f'=IF(SUM({G("workdays")})=0,0,SUMPRODUCT({G("workdays")},'
                                           f'{G("done")})/SUM({G("workdays")}))', number_format="0%")
        gs.stat_tile(ws, 8, 7, "Tasks", f'=COUNTIF({G("task")},"?*")')
        gs.stat_tile(ws, 8, 8, "Overdue", f'=COUNTIF({G("status")},"Overdue")')
        gs.stat_tile(ws, 8, 9, "Next milestone", f'=IFERROR(TEXT(SMALL({_rng(HELPER_MILESTONE, GANTT)},1),"mmm d"),"-")')

        gs.section(ws, 12, 2, 9, "Go to")
        destinations = (
            (GANTT, f"Up to {TASK_ROWS} tasks on a {WEEKS}-week timeline, critical path, baseline vs actual"),
            (KANBAN, "Every task as a card, sorted by status automatically"),
            (WEEKLY, "Pick any week: its tasks day by day, plus recurring tasks"),
            (MONTHLY, "Pick any month: active tasks, due dates and milestones per day"),
            (DAILY, f"{DAYS // 7} weeks, day by day"),
            (DASHBOARD, f"8 KPIs, {CHARTS} charts, late tasks, next milestones, workload"),
            (RECURRING, f"Up to {RECURRING_ROWS} daily, weekly or monthly tasks with the next due date"),
            (RAID, f"Risks, assumptions, issues and decisions ({RAID_ROWS} rows)"),
            (SETTINGS, f"Your {PHASES_N} phases and {TEAM_N} team members"),
        )
        for i, (tab, purpose) in enumerate(destinations):
            row = 13 + i
            link = ws.cell(row=row, column=3, value=f"{tab}  →")
            link.hyperlink = f"#'{tab}'!A1"
            link.font = Font(name=gs.HEADING_FONT, size=11, bold=True, color=gs.TEAL, underline="single")
            gs.note(ws, row, 4, purpose, size=10, colour=gs.INK)
            ws.row_dimensions[row].height = 22
        gs.section(ws, 23, 2, 9, "How to use")
        steps = (
            "Type your project name and start date above.",
            f"On {SETTINGS}, name your phases and your team. They fill the dropdowns.",
            f"On {GANTT}, add tasks: phase, owner, priority, start and end. Mark milestones and the task each one waits for.",
            "Optional: copy your first plan into Base start/end. Variance then shows how many days each task slipped.",
            f"Update % done each week. Every other tab updates by itself; add repeating work on {RECURRING}.",
        )
        for i, text in enumerate(steps):
            row = 24 + i
            num = ws.cell(row=row, column=2, value=i + 1)
            num.font = Font(name=gs.HEADING_FONT, size=12, bold=True, color="FFFFFF")
            num.fill = theme.fill(gs.TEAL)
            num.alignment = Alignment(horizontal="center", vertical="center")
            gs.note(ws, row, 3, text, size=10, colour=gs.INK)
            ws.row_dimensions[row].height = 24
        gs.section(ws, 30, 2, 9, "Timeline key")
        legend = ((31, gs.TEAL, "Planned work", ""), (32, gs.SLATE, "Completed share (from % done)", ""),
                  (33, CORAL, "Critical path: the chain of tasks that sets the end date", ""),
                  (34, gs.PANEL, "Milestone", DIAMOND), (35, gs.TODAY_TINT, "This week / today", ""))
        for row, colour, label, symbol in legend:
            cell = ws.cell(row=row, column=2, value=symbol or None)
            cell.fill = theme.fill(colour)
            cell.font = Font(name=gs.BODY_FONT, size=10, bold=True, color=gs.GOLD)
            cell.alignment = Alignment(horizontal="center")
            gs.note(ws, row, 3, label, size=10, colour=gs.INK)
        tips = ("Teal cells are for typing. White cells calculate and are locked; unprotect a tab (no password) to customize.",
                "Google Sheets: File > Make a copy. Excel and LibreOffice: open the file and save as usual. No macros.")
        for i, tip in enumerate(tips):
            gs.note(ws, 37 + i, 2, tip)
        gs.white_canvas(ws, 39, 10)
        p.protect()
        p.print_setup("A1:J39", landscape=True)

    # ------------------------------------------------------------------ Settings
    def _settings(self, ws, theme: Theme, sample: bool) -> None:
        p = SheetPainter(ws, theme)
        p.set_widths({"A": 2, "B": 24, "C": 6, "D": 24, "E": 6, "F": 20, "G": 34, "H": 6, "I": 14, "J": 14, "K": 2})
        gs.header(ws, title="Settings", subtitle="Name your phases and your team. Every dropdown updates.",
                  last_col=10, tabs=TABS, current=SETTINGS, tab_width=16)
        gs.section(ws, 7, 2, 2, "Project phases")
        phases = SAMPLE_PHASES if sample else BLANK_PHASES
        pos = p.write_table(8, 2, (Column("Phase", CellKind.INPUT),), PHASES_N,
                            lambda r, i: [phases[i] if i < len(phases) else None])
        assert pos.first_row == LIST_PHASE_FIRST
        gs.section(ws, 7, 4, 4, "Team members")
        team = SAMPLE_TEAM if sample else ()
        pos = p.write_table(8, 4, (Column("Name", CellKind.INPUT),), TEAM_N,
                            lambda r, i: [team[i] if i < len(team) else None])
        assert pos.first_row == LIST_TEAM_FIRST
        gs.section(ws, 7, 6, 7, "Fixed lists")
        fixed = (("Priority", PRIORITIES), ("Task type", (TASK, MILESTONE)), ("Repeats", EVERY),
                 ("RAID type", RAID_TYPES), ("RAID status", RAID_STATUSES))
        for i, (title, items) in enumerate(fixed):
            gs.note(ws, 8 + i, 6, title, size=9, colour=gs.MUTED, bold=True)
            gs.note(ws, 8 + i, 7, ", ".join(items), size=9, colour=gs.INK)
        gs.white_canvas(ws, LIST_TEAM_FIRST + TEAM_N + 1, 11)
        p.protect()
        p.print_setup(f"A1:K{LIST_TEAM_FIRST + TEAM_N}", landscape=True)

    # ------------------------------------------------------------------ Gantt Chart
    def _gantt(self, ws, theme: Theme, start: dt.date | None) -> None:
        p = SheetPainter(ws, theme)
        c = COLS
        last_col = LAST_WEEK_COL + 1
        widths = {"A": 2, c["num"]: 5, c["phase"]: 13, c["task"]: 30, c["owner"]: 11, c["priority"]: 9,
                  c["type"]: 10, c["dep"]: 8, c["start"]: 13, c["end"]: 13, c["workdays"]: 9, c["done"]: 8,
                  c["status"]: 12, c["bstart"]: 10, c["bend"]: 10, c["variance"]: 9, c["critical"]: 9, "R": 1.5}
        widths.update({letter: 3.8 for letter in WEEK_LETTERS})
        widths[get_column_letter(last_col)] = 2
        p.set_widths(widths)
        name = sheet_ref(HOME, PROJECT_NAME_CELL)
        gs.header(ws, title=self.name, subtitle=GANTT_SUBTITLE, last_col=LAST_WEEK_COL, tabs=TABS, current=GANTT,
                  tab_width=16)
        ws.cell(row=2, column=2).value = f'=IF({name}="","{self.name}",{name}&" · Gantt Chart")'

        count = f'COUNTIF({_rng(c["task"])},"?*")'
        wd, done, status = _rng(c["workdays"]), _rng(c["done"]), _rng(c["status"])
        gs.stat_tile(ws, 6, 2, "Tasks", f"={count}", last_col=3)
        gs.stat_tile(ws, 6, 4, "Overall progress", f'=IF(SUM({wd})=0,0,SUMPRODUCT({wd},{done})/SUM({wd}))',
                     number_format="0%")
        gs.stat_tile(ws, 6, 5, "Overdue", f'=COUNTIF({status},"Overdue")', last_col=6)
        gs.stat_tile(ws, 6, 7, "Critical", f'=COUNTIF({_rng(c["critical"])},"{CRITICAL}")', last_col=8)
        gs.stat_tile(ws, 6, 9, "Next milestone", f'=IFERROR(TEXT(SMALL({_rng(HELPER_MILESTONE)},1),"mmm d"),"-")',
                     last_col=10)
        gs.stat_tile(ws, 6, 11, "Project end", f'=IF(COUNT({_rng(c["end"])})=0,"-",TEXT(MAX({_rng(c["end"])}),"mmm d, yyyy"))',
                     last_col=13)
        gs.stat_tile(ws, 6, 14, "Days late vs plan", f'=MAX(0,SUM({_rng(c["variance"])}))', last_col=17)
        ws.row_dimensions[8].height = 10
        col = FIRST_WEEK_COL
        for colour, label, symbol in ((gs.TEAL, "Planned", ""), (gs.SLATE, "Done", ""), (CORAL, "Critical", ""),
                                      (gs.PANEL, "Milestone", DIAMOND), (gs.TODAY_TINT, "This week", "")):
            gs.swatch(ws, 7, col, colour, label, symbol=symbol)
            col += 5

        gs.section(ws, HEADER_ROW - 1, 2, 17, "Tasks")
        phases = sheet_ref(SETTINGS, f"B{LIST_PHASE_FIRST}") + f":$B${LIST_PHASE_FIRST + PHASES_N - 1}"
        team = sheet_ref(SETTINGS, f"D{LIST_TEAM_FIRST}") + f":$D${LIST_TEAM_FIRST + TEAM_N - 1}"
        columns = (
            Column("#", CellKind.CALC, INTEGER_FORMAT, "center"),
            Column("Phase", CellKind.INPUT), Column("Task", CellKind.INPUT), Column("Owner", CellKind.INPUT),
            Column("Priority", CellKind.INPUT), Column("Type", CellKind.INPUT),
            Column("Waits for #", CellKind.INPUT, INTEGER_FORMAT, "center"),
            Column("Start", CellKind.INPUT, LONG_DATE_FORMAT, "right"),
            Column("End", CellKind.INPUT, LONG_DATE_FORMAT, "right"),
            Column("Workdays", CellKind.CALC, DAYS_FORMAT, "right"),
            Column("% Done", CellKind.INPUT, PERCENT_FORMAT, "right"),
            Column("Status", CellKind.CALC),
            Column("Base start", CellKind.INPUT, "mmm d", "right"),
            Column("Base end", CellKind.INPUT, "mmm d", "right"),
            Column("Variance", CellKind.CALC, VARIANCE_FORMAT, "right"),
            Column("Critical", CellKind.CALC, None, "center"),
        )
        tasks = SAMPLE_TASKS if start else ()
        done_rng, chain = _rng(c["done"]), _rng(HELPER_CHAIN)

        def task_row(r: int, i: int):
            t = tasks[i] if i < len(tasks) else None
            begin = start + dt.timedelta(days=t.start_day) if t else None
            end = begin + dt.timedelta(days=t.days - 1) if t else None
            base_end = end - dt.timedelta(days=SAMPLE_SLIPS.get(i + 1, 0)) if t else None
            s, e, d, dep = (f"${c[k]}{r}" for k in ("start", "end", "done", "dep"))
            waiting = f'AND({dep}<>"",ISNUMBER({s}),{s}<=TODAY(),N(INDEX({done_rng},{dep}))<1)'
            return [
                i + 1,
                t.phase if t else None, t.name if t else None, t.owner if t else None,
                t.priority if t else None, t.kind if t else None, t.depends_on if t else None,
                begin, end,
                f"=IF(AND(ISNUMBER({s}),ISNUMBER({e})),NETWORKDAYS({s},{e}),0)",
                t.progress if t else None,
                (f'=IF(${c["task"]}{r}="","",IF(N({d})>=1,"Done",IF(AND(ISNUMBER({e}),{e}<TODAY()),"Overdue",'
                 f'IF({waiting},"Waiting",IF(AND(ISNUMBER({s}),{s}>TODAY()),"Not started","In progress")))))'),
                begin, base_end,
                f'=IF(AND(ISNUMBER({e}),ISNUMBER(${c["bend"]}{r})),{e}-${c["bend"]}{r},"")',
                f'=IF(AND(${c["task"]}{r}<>"",COUNTIF({chain},${c["num"]}{r})>0),"{CRITICAL}","")',
            ]

        pos = p.write_table(HEADER_ROW, 2, columns, TASK_ROWS, task_row)
        assert (pos.first_row, pos.last_row) == (FIRST_TASK, LAST_TASK)
        rows = lambda col: f"{col}{FIRST_TASK}:{col}{LAST_TASK}"   # noqa: E731
        p.dropdown(rows(c["phase"]), f"={phases}", title="Phase", message=f"Pick a phase (edit them on {SETTINGS}).")
        p.dropdown(rows(c["owner"]), f"={team}", title="Owner", message=f"Pick a team member (edit them on {SETTINGS}).")
        p.dropdown(rows(c["priority"]), f'"{",".join(PRIORITIES)}"', title="Priority", message="High, Medium or Low.")
        p.dropdown(rows(c["type"]), f'"{TASK},{MILESTONE}"', title="Type",
                   message="Task, or Milestone (a single key date, shown as a diamond).")
        p.number_rule(rows(c["dep"]), minimum=1, maximum=TASK_ROWS, whole=True,
                      message=f"Type the # of the task this one waits for (1 to {TASK_ROWS}).")
        p.date_rule(f"{c['start']}{FIRST_TASK}:{c['end']}{LAST_TASK}")
        p.date_rule(f"{c['bstart']}{FIRST_TASK}:{c['bend']}{LAST_TASK}")
        p.number_rule(rows(c["done"]), minimum=0, maximum=1, message="Enter progress from 0% to 100%.")
        st = rows(c["status"])
        p.highlight_text(st, "Done", gs.OK, fill="E3EDED")
        p.highlight_text(st, "Overdue", gs.LATE, fill=gs.LATE_TINT)
        p.highlight_text(st, "Waiting", "8A6420", fill=gs.TODAY_TINT)
        p.highlight_text(rows(c["priority"]), "High", gs.LATE)
        p.highlight_text(rows(c["critical"]), CRITICAL, "FFFFFF", fill=CORAL)
        p.highlight_above(rows(c["variance"]), 0)
        r = FIRST_TASK
        p.fill_when(rows(c["start"]), f'AND(${c["dep"]}{r}<>"",ISNUMBER(${c["start"]}{r}),'
                                      f'${c["start"]}{r}<=INDEX({_rng(c["end"])},${c["dep"]}{r}))', gs.LATE_TINT)
        self._timeline(ws, p, theme)
        self._helpers(ws)
        gs.note(ws, FOOTER_ROW, 2, FOOTER)
        gs.white_canvas(ws, FOOTER_ROW + 1, last_col)
        p.freeze(f"{WEEK_LETTERS[0]}{FIRST_TASK}")
        p.protect()
        p.print_setup(f"A1:{get_column_letter(last_col)}{FOOTER_ROW}")

    def _timeline(self, ws, p: SheetPainter, theme: Theme) -> None:
        c = COLS
        base = _project_start()
        for i, letter in enumerate(WEEK_LETTERS):
            head = ws[f"{letter}{HEADER_ROW}"]
            head.value = f"={base}-WEEKDAY({base},3)" if i == 0 else f"={WEEK_LETTERS[i - 1]}{HEADER_ROW}+7"
            head.number_format = "d"
            head.fill = theme.fill(gs.SLATE)
            head.font = Font(name=gs.BODY_FONT, size=8, bold=True, color="FFFFFF")
            head.alignment = Alignment(horizontal="center")
            month = ws[f"{letter}{HEADER_ROW - 1}"]
            prev = WEEK_LETTERS[i - 1] if i else None
            month.value = (f'=UPPER(TEXT({letter}{HEADER_ROW},"mmm"))' if i == 0 else
                           f'=IF(MONTH({letter}{HEADER_ROW})<>MONTH({prev}{HEADER_ROW}),'
                           f'UPPER(TEXT({letter}{HEADER_ROW},"mmm")),"")')
            month.font = Font(name=gs.BODY_FONT, size=7, bold=True, color=gs.TEAL)
            month.alignment = Alignment(horizontal="center", vertical="bottom", shrink_to_fit=True)
            for row in range(FIRST_TASK, LAST_TASK + 1):
                cell = ws[f"{letter}{row}"]
                week = f"{letter}${HEADER_ROW}"
                cell.value = (f'=IF(AND(${c["type"]}{row}="{MILESTONE}",ISNUMBER(${c["end"]}{row}),'
                              f'{week}<=${c["end"]}{row},{week}+6>=${c["end"]}{row}),"{DIAMOND}","")')
                cell.font = Font(name=gs.BODY_FONT, size=10, bold=True, color=gs.GOLD)
                cell.alignment = Alignment(horizontal="center", vertical="center")
                cell.fill = theme.fill("FFFFFF")
                cell.border = Border(left=Side(style="thin", color="EEF1F3"), bottom=Side(style="thin", color=gs.RULE))
        first, r = WEEK_LETTERS[0], FIRST_TASK
        area = f"{first}{FIRST_TASK}:{WEEK_LETTERS[-1]}{LAST_TASK}"
        week = f"{first}${HEADER_ROW}"
        s, e, d, t, cr = (f"${c[k]}{r}" for k in ("start", "end", "done", "type", "critical"))
        dated = f'ISNUMBER({s}),ISNUMBER({e}),{t}<>"{MILESTONE}"'
        overlaps = f"{week}<={e},{week}+6>={s}"
        done_until = f"{s}+({e}-{s}+1)*N({d})-1"
        p.fill_when(area, f"AND({dated},{overlaps},{week}<={done_until})", gs.SLATE)
        p.fill_when(area, f'AND({dated},{overlaps},{cr}="{CRITICAL}")', CORAL)
        p.fill_when(area, f"AND({dated},{overlaps})", gs.TEAL)
        p.fill_when(area, f"AND(TODAY()>={week},TODAY()<{week}+7)", gs.TODAY_TINT)
        p.fill_when(f"{first}{HEADER_ROW}:{WEEK_LETTERS[-1]}{HEADER_ROW}",
                    f"AND(TODAY()>={first}${HEADER_ROW},TODAY()<{first}${HEADER_ROW}+7)", gs.GOLD)

    def _helpers(self, ws) -> None:
        """Hidden keys that let other tabs list tasks without array formulas."""
        c = COLS
        titles = {HELPER_MILESTONE: "Milestone key", HELPER_LATE: "Late key", HELPER_MS_DATE: "Milestone date",
                  HELPER_WEEK: "Week key", HELPER_CHAIN: "Critical chain",
                  **{col: f"Kanban {status}" for status, col in KANBAN_HELPERS.items()}}
        for col, title in titles.items():
            ws[f"{col}{HEADER_ROW}"] = title
            ws.column_dimensions[col].hidden = True
        wk = _week_start()
        num, end, dep = _rng(c["num"]), _rng(c["end"]), _rng(c["dep"])
        for i, row in enumerate(range(FIRST_TASK, LAST_TASK + 1)):
            n, s, e, t = (f"${c[k]}{row}" for k in ("num", "start", "end", "type"))
            ws[f"{HELPER_MILESTONE}{row}"] = (f'=IF(AND({t}="{MILESTONE}",ISNUMBER({e}),{e}>=TODAY(),'
                                              f'N(${c["done"]}{row})<1),{e}+ROW()/100000,"")')
            ws[f"{HELPER_LATE}{row}"] = f'=IF(${c["status"]}{row}="Overdue",{e}+ROW()/100000,"")'
            ws[f"{HELPER_MS_DATE}{row}"] = f'=IF(AND({t}="{MILESTONE}",ISNUMBER({e})),{e},"")'
            ws[f"{HELPER_WEEK}{row}"] = f'=IF(AND(ISNUMBER({s}),ISNUMBER({e}),{s}<={wk}+6,{e}>={wk}),{n},"")'
            for status, col in KANBAN_HELPERS.items():
                ws[f"{col}{row}"] = f'=IF(${c["status"]}{row}="{status}",{n},"")'
            if i < CHAIN_ROWS:                     # walk back from the task that ends last, via "Waits for #"
                prev = f"{HELPER_CHAIN}{row - 1}"
                ws[f"{HELPER_CHAIN}{row}"] = (
                    f'=IF(COUNT({end})=0,"",INDEX({num},MATCH(MAX({end}),{end},0)))' if i == 0 else
                    f'=IF({prev}="","",IF(N(INDEX({dep},{prev}))=0,"",INDEX({dep},{prev})))')

    # ------------------------------------------------------------------ Kanban Board
    def _kanban(self, ws, theme: Theme) -> None:
        """Five status columns; each card spans two narrow columns, so the tab bar is as wide as the board."""
        p = SheetPainter(ws, theme)
        widths = {"A": 2}
        cols = {}
        for j, status in enumerate(STATUSES):
            idx, card, card2, gap = (get_column_letter(2 + j * 4 + k) for k in range(4))
            widths.update({idx: 2, card: 15.5, card2: 15.5, gap: 2})
            cols[status] = (idx, card, card2)
        p.set_widths(widths)
        last_col = 1 + len(STATUSES) * 4
        gs.header(ws, title="Kanban Board", subtitle="Every task as a card, sorted by status. Change status on the Gantt Chart.",
                  last_col=last_col, tabs=TABS, current=KANBAN, nav_col=3, tab_width=16)
        colours = {"Not started": "8FA39A", "In progress": gs.TEAL, "Waiting": "C9962F", "Overdue": gs.LATE, "Done": gs.SLATE}
        first = 9
        task, owner, end = _rng(COLS["task"], GANTT), _rng(COLS["owner"], GANTT), _rng(COLS["end"], GANTT)
        for status, (idx, card, card2) in cols.items():
            key = _rng(KANBAN_HELPERS[status], GANTT)
            ws.merge_cells(f"{card}7:{card2}7")
            head = ws[f"{card}7"]
            head.value = f'="{status.upper()}  ("&COUNT({key})&")"'
            head.font = Font(name=gs.HEADING_FONT, size=11, bold=True, color="FFFFFF")
            head.fill = theme.fill(colours[status])
            ws[f"{card2}7"].fill = theme.fill(colours[status])
            head.alignment = Alignment(horizontal="center", vertical="center")
            ws.column_dimensions[idx].hidden = True
            for k in range(KANBAN_ROWS):
                row = first + k
                ws[f"{idx}{row}"] = f'=IFERROR(SMALL({key},{k + 1}),"")'
                i = f"${idx}{row}"
                ws.merge_cells(f"{card}{row}:{card2}{row}")
                cell = ws[f"{card}{row}"]
                pad = '"   "'
                cell.value = (f'=IF({i}="","",{pad}&INDEX({task},{i})&CHAR(10)&{pad}&IF(INDEX({owner},{i})="","",'
                              f'INDEX({owner},{i})&"  ·  ")&IF(ISNUMBER(INDEX({end},{i})),"due "&'
                              f'TEXT(INDEX({end},{i}),"mmm d"),""))')
                cell.font = Font(name=gs.BODY_FONT, size=9, color=gs.INK)
                cell.alignment = Alignment(wrap_text=True, vertical="center", indent=2)
                cell.border = Border(left=Side(style="thick", color=colours[status]),
                                     bottom=Side(style="medium", color="FFFFFF"))
            p.fill_when(f"{card}{first}:{card2}{first + KANBAN_ROWS - 1}", f'${card}{first}<>""', gs.PANEL)
        for k in range(KANBAN_ROWS):
            ws.row_dimensions[first + k].height = 38
        ws.row_dimensions[7].height = 28
        ws.row_dimensions[8].height = 6
        gs.white_canvas(ws, first + KANBAN_ROWS, last_col + 1)
        p.freeze("A9")
        p.protect()
        p.print_setup(f"A1:{get_column_letter(last_col)}{first + KANBAN_ROWS - 1}")

    # ------------------------------------------------------------------ Weekly View
    def _weekly(self, ws, theme: Theme) -> None:
        p = SheetPainter(ws, theme)
        day_cols = [get_column_letter(10 + i) for i in range(7)]          # J..P
        widths = {"A": 2, "B": 3, "C": 5, "D": 30, "E": 11, "F": 11, "G": 11, "H": 9, "I": 12, "Q": 2}
        widths.update({col: 9 for col in day_cols})
        p.set_widths(widths)
        gs.header(ws, title="Weekly View", subtitle="Pick any week: its tasks day by day, plus the recurring tasks due.",
                  last_col=16, tabs=TABS, current=WEEKLY, nav_col=3, tab_width=16)
        gs.note(ws, 7, 3, "Week of:", size=10, colour=gs.INK, bold=True)
        _input(ws, theme, WEEK_PICK, number_format=LONG_DATE_FORMAT)
        p.date_rule(WEEK_PICK)
        pick = f"IF(ISNUMBER({WEEK_PICK}),{WEEK_PICK},TODAY())"
        ws["H7"] = f"={pick}-WEEKDAY({pick},3)"
        ws["H7"].number_format = "mmm d"
        ws["H7"].font = Font(name=gs.BODY_FONT, size=10, bold=True, color=gs.SLATE)
        ws["E7"] = '="Blank = this week. Showing "&TEXT(H7,"mmm d")&" - "&TEXT(H7+6,"mmm d")'
        ws["E7"].font = Font(name=gs.BODY_FONT, size=9, color=gs.MUTED)
        gs.section(ws, 9, 3, 16, "Tasks this week")
        head_row, first = 10, 11
        _head_cells(ws, theme, head_row, 2, ("", "#", "Task", "Owner", "Start", "End", "% Done", "Status"), gs.SLATE)
        for i, col in enumerate(day_cols):
            cell = ws[f"{col}{head_row}"]
            cell.value = f'=TEXT($H$7+{i},"ddd d")'
            cell.font = Font(name=gs.BODY_FONT, size=9, bold=True, color="FFFFFF")
            cell.fill = theme.fill(gs.SLATE)
            cell.alignment = Alignment(horizontal="center")
        G = lambda col: _rng(COLS[col], GANTT)                    # noqa: E731
        key = _rng(HELPER_WEEK, GANTT)
        for k in range(WEEK_ROWS):
            r = first + k
            ws[f"B{r}"] = f'=IFERROR(SMALL({key},{k + 1}),"")'
            for col, src, fmt in (("C", None, INTEGER_FORMAT), ("D", "task", None), ("E", "owner", None),
                                  ("F", "start", "mmm d"), ("G", "end", "mmm d"), ("H", "done", PERCENT_FORMAT),
                                  ("I", "status", None)):
                _body_cell(ws[f"{col}{r}"], f'=IF($B{r}="","",$B{r})' if src is None else
                           f'=IF($B{r}="","",INDEX({G(src)},$B{r}))', fmt)
            for col in day_cols:
                ws[f"{col}{r}"].border = Border(left=Side(style="thin", color="EEF1F3"), bottom=Side(style="thin", color=gs.RULE))
        ws.column_dimensions["B"].hidden = True
        area = f"{day_cols[0]}{first}:{day_cols[-1]}{first + WEEK_ROWS - 1}"
        day = f"($H$7+COLUMN()-COLUMN(${day_cols[0]}${first}))"
        p.fill_when(area, f'AND($F{first}<>"",{day}>=$F{first},{day}<=$G{first},$I{first}="Done")', gs.SLATE)
        p.fill_when(area, f'AND($F{first}<>"",{day}>=$F{first},{day}<=$G{first})', gs.TEAL)
        p.fill_when(area, f"{day}=TODAY()", gs.TODAY_TINT)
        p.highlight_text(f"I{first}:I{first + WEEK_ROWS - 1}", "Overdue", gs.LATE)
        rec = first + WEEK_ROWS + 1
        gs.section(ws, rec, 3, 16, "Recurring tasks due this week")
        R = lambda col: f"'{RECURRING}'!${col}${REC_FIRST}:${col}${REC_LAST}"   # noqa: E731
        _head_cells(ws, theme, rec + 1, 2, ("", "#", "Task", "Owner", "Repeats", "Next due"), gs.TEAL)
        for k in range(12):
            r = rec + 2 + k
            ws[f"B{r}"] = f'=IFERROR(SMALL({R("L")},{k + 1}),"")'
            for col, src, fmt in (("C", None, INTEGER_FORMAT), ("D", "C", None), ("E", "D", None), ("F", "E", None),
                                  ("G", "J", "ddd mmm d")):
                _body_cell(ws[f"{col}{r}"], f'=IF($B{r}="","",$B{r})' if src is None else
                           f'=IF($B{r}="","",INDEX({R(src)},$B{r}))', fmt)
        last = rec + 13
        gs.white_canvas(ws, last + 1, 17)
        p.freeze(f"A{first}")
        p.protect()
        p.print_setup(f"A1:Q{last}")

    # ------------------------------------------------------------------ Monthly Calendar
    def _monthly(self, ws, theme: Theme) -> None:
        p = SheetPainter(ws, theme)
        days = [get_column_letter(3 + i) for i in range(7)]               # C..I
        widths = {"A": 2, "B": 3, "J": 2}
        widths.update({col: 24 for col in days})
        p.set_widths(widths)
        gs.header(ws, title="Monthly Calendar", subtitle="Pick any month: active tasks, due dates and milestones per day.",
                  last_col=9, tabs=TABS, current=MONTHLY, nav_col=3, tab_width=16)
        gs.note(ws, 7, 3, "Month:", size=10, colour=gs.INK, bold=True)
        _input(ws, theme, MONTH_PICK, number_format="mmmm yyyy")
        p.date_rule(MONTH_PICK)
        pick = f"IF(ISNUMBER({MONTH_PICK}),{MONTH_PICK},TODAY())"
        ws.merge_cells("H7:I7")
        ws["H7"] = f"=DATE(YEAR({pick}),MONTH({pick}),1)"
        ws["H7"].number_format = "mmmm yyyy"
        ws["H7"].font = Font(name=gs.HEADING_FONT, size=16, bold=True, color=gs.SLATE)
        ws["E7"] = "Blank = this month. Any date in the month works."
        ws["E7"].font = Font(name=gs.BODY_FONT, size=9, color=gs.MUTED)
        for i, col in enumerate(days):
            cell = ws[f"{col}9"]
            cell.value = WEEKDAY_NAMES[i].upper()
            cell.font = Font(name=gs.BODY_FONT, size=9, bold=True, color="FFFFFF")
            cell.fill = theme.fill(gs.SLATE)
            cell.alignment = Alignment(horizontal="center")
        G = lambda col: _rng(COLS[col], GANTT)                    # noqa: E731
        start, end, task, kind, msd = G("start"), G("end"), G("task"), G("type"), _rng(HELPER_MS_DATE, GANTT)
        thin = Side(style="thin", color=gs.RULE)
        # Hidden helper block: for each of the 42 grid days, the numbers of the tasks active that day
        for k in range(42):
            col = get_column_letter(MONTH_HELPER_COL + k)
            ws.column_dimensions[col].hidden = True
            w, i = divmod(k, 7)
            day = f"${days[i]}${10 + w * 2}"
            for t in range(TASK_ROWS):
                src = FIRST_TASK + t
                s_, e_ = f"'{GANTT}'!${COLS['start']}${src}", f"'{GANTT}'!${COLS['end']}${src}"
                ws[f"{col}{MONTH_HELPER_ROW + t}"] = (f'=IF(AND(ISNUMBER({s_}),ISNUMBER({e_}),{s_}<={day},{e_}>={day}),'
                                                      f'{t + 1},"")')
        for w in range(6):
            date_row, info_row = 10 + w * 2, 11 + w * 2
            ws.row_dimensions[date_row].height = 18
            ws.row_dimensions[info_row].height = 80
            for i, col in enumerate(days):
                d = ws[f"{col}{date_row}"]
                d.value = ("=$H$7-WEEKDAY($H$7,3)" if (w, i) == (0, 0) else
                           f"={days[i - 1]}{date_row}+1" if i else f"={days[-1]}{date_row - 2}+1")
                d.number_format = "d"
                d.font = Font(name=gs.HEADING_FONT, size=11, bold=True, color=gs.SLATE)
                d.alignment = Alignment(horizontal="left", indent=1)
                d.border = Border(left=thin, right=thin, top=thin)
                x = f"{col}{date_row}"
                hcol = get_column_letter(MONTH_HELPER_COL + w * 7 + i)
                hr = f"${hcol}${MONTH_HELPER_ROW}:${hcol}${MONTH_HELPER_ROW + TASK_ROWS - 1}"

                def name(k: int) -> str:
                    n = f"SMALL({hr},{k})"
                    return f'IF(INDEX({kind},{n})="{MILESTONE}","{DIAMOND} ","")&INDEX({task},{n})'

                info = ws[f"{col}{info_row}"]
                info.value = (f'=IF(MONTH({x})<>MONTH($H$7),"",IFERROR({name(1)},"")&IFERROR(CHAR(10)&{name(2)},"")'
                              f'&IFERROR(CHAR(10)&{name(3)},"")&IF(COUNT({hr})>3,CHAR(10)&"+"&(COUNT({hr})-3)&" more",""))')
                info.font = Font(name=gs.BODY_FONT, size=10, color=gs.INK)
                info.alignment = Alignment(wrap_text=True, vertical="top", indent=1)
                info.border = Border(left=thin, right=thin, bottom=thin)
            grid = f"C{date_row}:I{info_row}"
            top = f"C${date_row}"
            p.fill_when(grid, f"MONTH({top})<>MONTH($H$7)", "F4F6F7")
            p.fill_when(grid, f"{top}=TODAY()", gs.TODAY_TINT)
            p.fill_when(grid, f"COUNTIF({msd},{top})>0", "FBF3DF")
        gs.white_canvas(ws, 22, 10)
        p.protect()
        p.print_setup("A1:J21")

    # ------------------------------------------------------------------ Daily View
    def _daily(self, ws, theme: Theme) -> None:
        p = SheetPainter(ws, theme)
        last_col = DAILY_FIRST_DAY_COL + DAYS
        widths = {"A": 2, "B": 5, "C": 28, "D": 10, "E": 11, "F": 11, "G": 1.5}
        widths.update({letter: 2.4 for letter in DAY_LETTERS})
        widths[get_column_letter(last_col)] = 2
        p.set_widths(widths)
        gs.header(ws, title="Daily View", subtitle=f"{DAYS // 7} weeks day by day: weekends shaded, today in gold.",
                  last_col=last_col - 1, tabs=TABS, current=DAILY, tab_width=16)
        gs.note(ws, 7, 3, "Start the view on (any date; blank = project start):", size=9, colour=gs.INK, bold=True)
        _input(ws, theme, DAILY_START_CELL, number_format=LONG_DATE_FORMAT)
        p.date_rule(DAILY_START_CELL)
        chosen = f"IF(ISNUMBER({DAILY_START_ABS}),{DAILY_START_ABS},{_project_start()})"
        view = f"{chosen}-WEEKDAY({chosen},3)"                   # always starts on a Monday
        g = lambda col: f"'{GANTT}'!${col}"                     # noqa: E731
        columns = (Column("#", CellKind.CALC, INTEGER_FORMAT, "center"), Column("Task", CellKind.CALC),
                   Column("Owner", CellKind.CALC), Column("Start", CellKind.CALC, "mmm d", "right"),
                   Column("End", CellKind.CALC, "mmm d", "right"))

        def row(r: int, i: int):
            src = FIRST_TASK + i
            return [i + 1, f'=IF({g("D")}{src}="","",{g("D")}{src})', f'=IF({g("E")}{src}="","",{g("E")}{src})',
                    f'=IF(ISNUMBER({g("I")}{src}),{g("I")}{src},"")', f'=IF(ISNUMBER({g("J")}{src}),{g("J")}{src},"")']

        pos = p.write_table(HEADER_ROW, 2, columns, TASK_ROWS, row)
        assert pos.first_row == FIRST_TASK
        for i, letter in enumerate(DAY_LETTERS):
            head = ws[f"{letter}{HEADER_ROW}"]
            head.value = f"={view}" if i == 0 else f"={DAY_LETTERS[i - 1]}{HEADER_ROW}+1"
            head.number_format = "d"
            head.fill = theme.fill(gs.SLATE)
            head.font = Font(name=gs.BODY_FONT, size=7, bold=True, color="FFFFFF")
            head.alignment = Alignment(horizontal="center")
            wd = ws[f"{letter}{HEADER_ROW - 1}"]
            wd.value = f'=LEFT(TEXT({letter}{HEADER_ROW},"ddd"),1)'
            wd.font = Font(name=gs.BODY_FONT, size=7, color=gs.MUTED)
            wd.alignment = Alignment(horizontal="center")
            if i % 7 == 0:                                  # one merged block per week (Mon..Sun)
                block_end = DAY_LETTERS[i + 6]
                ws.merge_cells(f"{letter}{HEADER_ROW - 2}:{block_end}{HEADER_ROW - 2}")
                month = ws[f"{letter}{HEADER_ROW - 2}"]
                s_, e_ = f"{letter}{HEADER_ROW}", f"{block_end}{HEADER_ROW}"
                month.value = (f'=UPPER(TEXT({s_},"mmm"))' if i == 0 else       # the week where a month begins
                               f'=IF(DAY({e_})<=7,UPPER(TEXT({e_},"mmm")),"")')
                month.font = Font(name=gs.BODY_FONT, size=8, bold=True, color=gs.TEAL)
                month.alignment = Alignment(horizontal="left", vertical="bottom")
                month.border = Border(left=Side(style="thin", color=gs.RULE))
            for r in range(FIRST_TASK, LAST_TASK + 1):
                ws[f"{letter}{r}"].border = Border(left=Side(style="thin", color="EEF1F3"),
                                                   bottom=Side(style="thin", color=gs.RULE))
        first, r = DAY_LETTERS[0], FIRST_TASK
        area = f"{first}{FIRST_TASK}:{DAY_LETTERS[-1]}{LAST_TASK}"
        day = f"{first}${HEADER_ROW}"
        src = f"'{GANTT}'!"
        s, e = f"$E{r}", f"$F{r}"
        dated = f"ISNUMBER({s}),ISNUMBER({e})"
        milestone = f'INDEX({src}${COLS["type"]}${FIRST_TASK}:${COLS["type"]}${LAST_TASK},$B{r})="{MILESTONE}"'
        pct = f'N(INDEX({src}${COLS["done"]}${FIRST_TASK}:${COLS["done"]}${LAST_TASK},$B{r}))'
        p.fill_when(area, f"AND({dated},{day}={e},{milestone})", gs.GOLD)
        p.fill_when(area, f"AND({dated},{day}>={s},{day}<={s}+({e}-{s}+1)*{pct}-1)", gs.SLATE)
        p.fill_when(area, f"AND({dated},{day}>={s},{day}<={e})", gs.TEAL)
        p.fill_when(area, f"{day}=TODAY()", gs.TODAY_TINT)
        p.fill_when(area, f"WEEKDAY({day},2)>5", gs.PANEL)
        p.fill_when(f"{first}{HEADER_ROW}:{DAY_LETTERS[-1]}{HEADER_ROW}", f"{first}${HEADER_ROW}=TODAY()", gs.GOLD)
        gs.white_canvas(ws, LAST_TASK + 1, last_col)
        p.freeze(f"{DAY_LETTERS[0]}{FIRST_TASK}")
        p.protect()
        p.print_setup(f"A1:{get_column_letter(last_col)}{LAST_TASK}")

    # ------------------------------------------------------------------ Dashboard
    def _dashboard(self, ws, theme: Theme) -> None:
        p = SheetPainter(ws, theme)
        widths = {letter: 14 for letter in "BCDEFGHIJKLM"}
        widths.update({"A": 2, "N": 2})
        p.set_widths(widths)
        gs.header(ws, title="Project Dashboard", subtitle="Where the project stands today.", last_col=13,
                  tabs=TABS, current=DASHBOARD, tab_width=14)
        c = COLS
        G = lambda col: _rng(col, GANTT)                         # noqa: E731
        count = f'COUNTIF({G(c["task"])},"?*")'
        tiles = (("Tasks", f"={count}", None),
                 ("Progress", f'=IF(SUM({G(c["workdays"])})=0,0,SUMPRODUCT({G(c["workdays"])},{G(c["done"])})/'
                              f'SUM({G(c["workdays"])}))', "0%"),
                 ("Done", f'=COUNTIF({G(c["status"])},"Done")', None),
                 ("Overdue", f'=COUNTIF({G(c["status"])},"Overdue")', None),
                 ("Critical", f'=COUNTIF({G(c["critical"])},"{CRITICAL}")', None),
                 ("Milestones", f'=COUNTIFS({G(c["type"])},"{MILESTONE}",{G(c["done"])},">=1")&" of "&'
                                f'COUNTIF({G(c["type"])},"{MILESTONE}")', None),
                 ("Days late vs plan", f'=MAX(0,SUM({G(c["variance"])}))', None),
                 ("Days left", f'=IF(COUNT({G(c["end"])})=0,"-",MAX(0,MAX({G(c["end"])})-TODAY()))', None))
        for (label, formula, fmt), col in zip(tiles, (2, 3, 4, 5, 6, 7, 9, 11)):
            gs.stat_tile(ws, 6, col, label, formula, number_format=fmt, last_col={7: 8, 9: 10, 11: 13}.get(col))
        p.highlight_above("E7", 0)

        # Data tables under the charts -----------------------------------------------------------
        tables_top = 63
        gs.section(ws, tables_top, 2, 4, "Tasks by status")
        st = p.write_table(tables_top + 1, 2, (Column("Status", CellKind.LABEL, span=2),
                                               Column("Tasks", CellKind.CALC, INTEGER_FORMAT, "right")),
                           len(STATUSES), lambda r, i: [STATUSES[i], f'=COUNTIF({G(c["status"])},"{STATUSES[i]}")'])
        gs.section(ws, tables_top, 6, 7, "Tasks by priority")
        pr = p.write_table(tables_top + 1, 6, (Column("Priority", CellKind.LABEL),
                                               Column("Tasks", CellKind.CALC, INTEGER_FORMAT, "right")),
                           len(PRIORITIES), lambda r, i: [PRIORITIES[i],
                                                          f'=COUNTIFS({G(c["priority"])},"{PRIORITIES[i]}",{G(c["task"])},"?*")'])
        gs.section(ws, tables_top, 12, 13, "Workdays")
        wk = p.write_table(tables_top + 1, 12, (Column("Work", CellKind.LABEL), Column("Days", CellKind.CALC, INTEGER_FORMAT, "right")), 2,
                           lambda r, i: [("Done", "Left")[i],
                                         f'=SUMPRODUCT({G(c["workdays"])},{G(c["done"])})' if i == 0 else
                                         f'=MAX(0,SUM({G(c["workdays"])})-SUMPRODUCT({G(c["workdays"])},{G(c["done"])}))'])
        gs.section(ws, tables_top, 9, 10, "Finishing per month")
        ps = _project_start()
        month0 = f"DATE(YEAR({ps}),MONTH({ps}),1)"
        mo = p.write_table(tables_top + 1, 9, (Column("Month", CellKind.LABEL),
                                               Column("Tasks", CellKind.CALC, INTEGER_FORMAT, "right")), 8,
                           lambda r, i: [f'=TEXT(EDATE({month0},{i}),"mmm yy")',
                                         f'=COUNTIFS({G(c["end"])},">="&EDATE({month0},{i}),{G(c["end"])},"<"&EDATE({month0},{i + 1}))'])
        low = tables_top + 12
        gs.section(ws, low, 2, 5, "Workload by owner")
        team_ref = lambda i: sheet_ref(SETTINGS, f"D{LIST_TEAM_FIRST + i}")   # noqa: E731
        wl = p.write_table(low + 1, 2, (Column("Owner", CellKind.LABEL), Column("Tasks", CellKind.CALC, INTEGER_FORMAT, "right"),
                                        Column("Workdays", CellKind.CALC, INTEGER_FORMAT, "right"),
                                        Column("Late", CellKind.CALC, INTEGER_FORMAT, "right")),
                           TEAM_N, lambda r, i: [
                               f'=IF({team_ref(i)}="","",{team_ref(i)})',
                               f'=IF({team_ref(i)}="",0,COUNTIFS({G(c["owner"])},{team_ref(i)},{G(c["task"])},"?*"))',
                               f'=IF({team_ref(i)}="",0,SUMIF({G(c["owner"])},{team_ref(i)},{G(c["workdays"])}))',
                               f'=IF({team_ref(i)}="",0,COUNTIFS({G(c["owner"])},{team_ref(i)},{G(c["status"])},"Overdue"))'])
        p.highlight_above(f"E{wl.first_row}:E{wl.last_row}", 0)
        gs.section(ws, low, 7, 10, "Phases: progress and variance")
        phase_ref = lambda i: sheet_ref(SETTINGS, f"B{LIST_PHASE_FIRST + i}")   # noqa: E731

        def phase_row(r: int, i: int):
            ph = phase_ref(i)
            match = f'({G(c["phase"])}={ph})*({ph}<>"")'
            return [f'=IF({ph}="","",{ph})',
                    f'=IF(SUMPRODUCT({match}*{G(c["workdays"])})=0,0,'
                    f'SUMPRODUCT({match}*{G(c["workdays"])}*{G(c["done"])})/SUMPRODUCT({match}*{G(c["workdays"])}))',
                    f'=IF({ph}="",0,SUMIF({G(c["phase"])},{ph},{G(c["variance"])}))']

        ph = p.write_table(low + 1, 7, (Column("Phase", CellKind.LABEL, span=2), Column("Done", CellKind.CALC, PERCENT_FORMAT, "right"),
                                        Column("Days late", CellKind.CALC, VARIANCE_FORMAT, "right")),
                           PHASES_N, phase_row)
        gs.section(ws, low, 12, 13, "Late tasks")

        def pick(key_col: str, k: int, value_col: str) -> str:
            key = f"SMALL({_rng(key_col, GANTT)},{k})"
            return f'=IFERROR(INDEX({G(value_col)},MATCH({key},{_rng(key_col, GANTT)},0)),"")'

        lt = p.write_table(low + 1, 12, (Column("Task", CellKind.CALC), Column("Due", CellKind.CALC, "mmm d", "right")), 6,
                           lambda r, i: [pick(HELPER_LATE, i + 1, c["task"]), pick(HELPER_LATE, i + 1, c["end"])])
        p.fill_when(f"L{lt.first_row}:M{lt.last_row}", f'$L{lt.first_row}<>""', gs.LATE_TINT, stop=False)
        ms_top = lt.last_row + 2
        gs.section(ws, ms_top, 12, 13, "Next milestones")
        p.write_table(ms_top + 1, 12, (Column("Milestone", CellKind.CALC), Column("Date", CellKind.CALC, "mmm d", "right")), 4,
                      lambda r, i: [pick(HELPER_MILESTONE, i + 1, c["task"]), pick(HELPER_MILESTONE, i + 1, c["end"])])

        # Six charts in two rows of three ---------------------------------------------------------
        def ref(col: int, table) -> Reference:
            return Reference(ws, min_col=col, min_row=table.first_row, max_row=table.last_row)

        phase_bar = column_chart(theme, ref(7, ph), [SeriesSpec("Done", ref(9, ph), gs.SLATE)], horizontal=True,
                                 value_format="0%")
        phase_bar.y_axis.scaling.min, phase_bar.y_axis.scaling.max = 0, 1
        charts = (
            ("Status mix", doughnut_chart(theme, ref(2, st), ref(4, st), ("8FA39A", gs.TEAL, "C9962F", gs.LATE, gs.SLATE),
                                          point_count=len(STATUSES), title="Tasks")),
            ("Tasks by priority", column_chart(theme, ref(6, pr), [SeriesSpec("Tasks", ref(7, pr), CORAL)], value_format="0")),
            ("Finishing per month", column_chart(theme, ref(9, mo), [SeriesSpec("Tasks", ref(10, mo), gs.TEAL)], value_format="0")),
            ("Workdays by owner", column_chart(theme, ref(2, wl), [SeriesSpec("Workdays", ref(4, wl), gs.TEAL)],
                                               horizontal=True, value_format="0")),
            ("Phase progress", phase_bar),
            ("Days late by phase", column_chart(theme, ref(7, ph), [SeriesSpec("Days late", ref(10, ph), "C9962F")],
                                                horizontal=True, value_format="0")),
        )
        charts += (
            ("Workdays done vs left", doughnut_chart(theme, ref(12, wk), ref(13, wk), (gs.SLATE, "A9BBAF"), point_count=2,
                                                     title="Workdays")),
            ("Tasks by owner", column_chart(theme, ref(2, wl), [SeriesSpec("Tasks", ref(3, wl), gs.SLATE)], value_format="0")),
            ("Overdue by owner", column_chart(theme, ref(2, wl), [SeriesSpec("Late", ref(5, wl), gs.LATE)], value_format="0")),
        )
        assert len(charts) == CHARTS
        spans = ((2, 5), (6, 9), (10, 13))
        for i, (title, chart) in enumerate(charts):
            top = 9 + (i // 3) * 18
            first, last = spans[i % 3]
            gs.section(ws, top, first, last, title)
            place_chart(ws, chart, first, top + 1, last, top + 16)
        last_row = max(ph.last_row, wl.last_row, ms_top + 5) + 1
        gs.white_canvas(ws, last_row, 14)
        p.protect()
        p.print_setup(f"A1:N{last_row}")

    # ------------------------------------------------------------------ Recurring Tasks
    def _recurring(self, ws, theme: Theme, start: dt.date | None) -> None:
        p = SheetPainter(ws, theme)
        p.set_widths({"A": 2, "B": 5, "C": 30, "D": 12, "E": 11, "F": 11, "G": 11, "H": 13, "I": 13, "J": 15, "K": 11,
                      "L": 4, "M": 2})
        gs.header(ws, title="Recurring Tasks", subtitle="Meetings, reports and checks that repeat: see the next due date.",
                  last_col=11, tabs=TABS, current=RECURRING, nav_col=3, tab_width=16)
        gs.note(ws, 7, 3, "Daily: every day.  Weekly: pick the weekday.  Monthly: type the day of the month.  "
                          "'This week' follows the week picked on the Weekly View.")
        gs.section(ws, 9, 2, 11, "Recurring tasks")
        columns = (Column("#", CellKind.CALC, INTEGER_FORMAT, "center"), Column("Task", CellKind.INPUT),
                   Column("Owner", CellKind.INPUT), Column("Repeats", CellKind.INPUT), Column("Weekday", CellKind.INPUT),
                   Column("Day of month", CellKind.INPUT, INTEGER_FORMAT, "center"),
                   Column("From", CellKind.INPUT, LONG_DATE_FORMAT, "right"),
                   Column("Until", CellKind.INPUT, LONG_DATE_FORMAT, "right"),
                   Column("Next due", CellKind.CALC, "ddd mmm d", "right"), Column("This week", CellKind.CALC, None, "center"))
        items = SAMPLE_RECURRING if start else ()
        wk = _week_start()
        we = f"({wk}+6)"
        names = '{"Mon","Tue","Wed","Thu","Fri","Sat","Sun"}'

        def month_day(date: str, r: int) -> str:
            return f"DATE(YEAR({date}),MONTH({date}),MIN(G{r},DAY(EOMONTH({date},0))))"

        def rec_row(r: int, i: int):
            it = items[i] if i < len(items) else None
            base = f"MAX(N(H{r}),TODAY())"
            weekly = f"{base}+MOD(MATCH(F{r},{names},0)-WEEKDAY({base},2),7)"
            next_m = f"DATE(YEAR(EDATE({base},1)),MONTH(EDATE({base},1)),MIN(G{r},DAY(EOMONTH({base},1))))"
            monthly = f"IF({month_day(base, r)}>={base},{month_day(base, r)},{next_m})"
            nxt = (f'=IFERROR(IF(OR(C{r}="",E{r}=""),"",IF(E{r}="Daily",{base},IF(E{r}="Weekly",IF(F{r}="","",{weekly}),'
                   f'IF(E{r}="Monthly",IF(G{r}="","",{monthly}),"")))),"")')
            in_m = (f"OR(AND({month_day(wk, r)}>={wk},{month_day(wk, r)}<={we}),"
                    f"AND({month_day(we, r)}>={wk},{month_day(we, r)}<={we}))")
            active = f'AND(N(H{r})<={we},OR(NOT(ISNUMBER(I{r})),I{r}>={wk}))'
            this_week = (f'=IFERROR(IF(OR(C{r}="",E{r}=""),"",IF(AND({active},IF(E{r}="Monthly",IF(G{r}="",FALSE,{in_m}),'
                         f'IF(E{r}="Weekly",F{r}<>"",TRUE))),"Yes","")),"")')
            return [i + 1, it.name if it else None, it.owner if it else None, it.every if it else None,
                    (it.weekday or None) if it else None, it.day if it else None, start if it else None, None,
                    nxt, this_week]

        pos = p.write_table(10, 2, columns, RECURRING_ROWS, rec_row)
        assert (pos.first_row, pos.last_row) == (REC_FIRST, REC_LAST)
        rows = lambda col: f"{col}{REC_FIRST}:{col}{REC_LAST}"   # noqa: E731
        team = sheet_ref(SETTINGS, f"D{LIST_TEAM_FIRST}") + f":$D${LIST_TEAM_FIRST + TEAM_N - 1}"
        p.dropdown(rows("D"), f"={team}", title="Owner", message=f"Pick a team member (edit them on {SETTINGS}).")
        p.dropdown(rows("E"), f'"{",".join(EVERY)}"', title="Repeats", message="Daily, Weekly or Monthly.")
        p.dropdown(rows("F"), f'"{",".join(WEEKDAY_NAMES)}"', title="Weekday", message="For weekly tasks: Mon to Sun.")
        p.number_rule(rows("G"), minimum=1, maximum=31, whole=True, message="For monthly tasks: a day from 1 to 31.")
        p.date_rule(f"H{REC_FIRST}:I{REC_LAST}")
        p.highlight_text(rows("K"), "Yes", gs.OK, fill="E3EDED")
        for r in range(REC_FIRST, REC_LAST + 1):                  # hidden key for the Weekly View list
            ws[f"L{r}"] = f'=IF(K{r}="Yes",B{r},"")'
        ws.column_dimensions["L"].hidden = True
        gs.white_canvas(ws, REC_LAST + 1, 13)
        p.freeze(f"A{REC_FIRST}")
        p.protect()
        p.print_setup(f"A1:M{REC_LAST}")

    # ------------------------------------------------------------------ RAID Log
    def _raid(self, ws, theme: Theme, start: dt.date | None) -> None:
        p = SheetPainter(ws, theme)
        p.set_widths({"A": 2, "B": 5, "C": 12, "D": 34, "E": 11, "F": 10, "G": 11, "H": 10, "I": 34, "J": 14,
                      "K": 12, "L": 2})
        gs.header(ws, title="RAID Log", subtitle="Risks, assumptions, issues and decisions: who owns them and what happens next.",
                  last_col=11, tabs=TABS, current=RAID, nav_col=3, tab_width=16)
        first, last = 11, 10 + RAID_ROWS
        rng = lambda col: f"${col}${first}:${col}${last}"        # noqa: E731
        gs.stat_tile(ws, 6, 3, "Open risks", f'=COUNTIFS({rng("C")},"Risk",{rng("K")},"<>Closed")')
        gs.stat_tile(ws, 6, 4, "Open issues", f'=COUNTIFS({rng("C")},"Issue",{rng("K")},"<>Closed")')
        gs.stat_tile(ws, 6, 5, "High score", f'=COUNTIFS({rng("H")},">=6",{rng("K")},"<>Closed")', last_col=6)
        gs.stat_tile(ws, 6, 7, "Decisions", f'=COUNTIF({rng("C")},"Decision")')
        gs.stat_tile(ws, 6, 9, "Score", '="Impact x likelihood: 1 (low) to 9 (high)"')
        ws.cell(row=7, column=9).font = Font(name=gs.BODY_FONT, size=10, bold=True, color=gs.SLATE)
        gs.section(ws, 9, 2, 11, "Log")
        team = sheet_ref(SETTINGS, f"D{LIST_TEAM_FIRST}") + f":$D${LIST_TEAM_FIRST + TEAM_N - 1}"
        levels = '"Low,Medium,High"'
        columns = (Column("#", CellKind.CALC, INTEGER_FORMAT, "center"), Column("Type", CellKind.INPUT),
                   Column("Item", CellKind.INPUT), Column("Owner", CellKind.INPUT), Column("Impact", CellKind.INPUT),
                   Column("Likelihood", CellKind.INPUT), Column("Score", CellKind.CALC, INTEGER_FORMAT, "center"),
                   Column("Next step", CellKind.INPUT), Column("Due", CellKind.INPUT, LONG_DATE_FORMAT, "right"),
                   Column("Status", CellKind.INPUT))
        items = SAMPLE_RAID if start else ()

        def raid_row(r: int, i: int):
            it = items[i] if i < len(items) else None
            score = (f'=IF(OR(F{r}="",G{r}=""),"",MATCH(F{r},{{"Low","Medium","High"}},0)*'
                     f'MATCH(G{r},{{"Low","Medium","High"}},0))')
            return [i + 1, it.kind if it else None, it.text if it else None, it.owner if it else None,
                    it.impact if it else None, it.likelihood if it else None, score, it.action if it else None,
                    start + dt.timedelta(days=it.due_day) if it else None, it.status if it else None]

        pos = p.write_table(10, 2, columns, RAID_ROWS, raid_row)
        assert pos.first_row == first
        rows = lambda col: f"{col}{first}:{col}{last}"           # noqa: E731
        p.dropdown(rows("C"), f'"{",".join(RAID_TYPES)}"', title="Type", message="Risk, Assumption, Issue or Decision.")
        p.dropdown(rows("E"), f"={team}", title="Owner", message=f"Pick a team member (edit them on {SETTINGS}).")
        p.dropdown(rows("F"), levels, title="Impact", message="Low, Medium or High.")
        p.dropdown(rows("G"), levels, title="Likelihood", message="Low, Medium or High.")
        p.dropdown(rows("K"), f'"{",".join(RAID_STATUSES)}"', title="Status", message="Open, In progress or Closed.")
        p.date_rule(rows("J"))
        for r in range(first, last + 1):
            ws.row_dimensions[r].height = 30
            for col in "DI":
                ws[f"{col}{r}"].alignment = Alignment(wrap_text=True, vertical="center")
        p.fill_when(rows("H"), f'AND(ISNUMBER($H{first}),$H{first}>=6)', gs.LATE_TINT)
        p.fill_when(rows("H"), f'AND(ISNUMBER($H{first}),$H{first}>=3)', gs.TODAY_TINT)
        p.fill_when(rows("H"), f'ISNUMBER($H{first})', "E3EDED")
        p.highlight_text(rows("K"), "Closed", gs.OK)
        gs.white_canvas(ws, last + 1, 12)
        p.freeze(f"A{first}")
        p.protect()
        p.print_setup(f"A1:L{last}")


def _create(keyword: str):
    from bot.generators.package import SpreadsheetBuilder
    from bot.generators.products.gantt_listing import listing_content
    return SpreadsheetBuilder("gantt-chart", GanttProduct(), listing_content)


register(Archetype("gantt-chart", "xlsx", "Gantt chart / project timeline spreadsheet",
                   lambda t: "gantt" in t or {"project", "timeline"} <= t, _create,
                   core_words=frozenset({"gantt", "project"}),
                   vocabulary=frozenset({"gantt", "chart", "project", "timeline", "tracker", "plan", "planner",
                                         "schedule", "management", "task", "spreadsheet", "kanban"}),
                   tag_ideas=("gantt chart", "project timeline", "project tracker", "project planner",
                              "timeline template", "task tracker", "project schedule", "gantt template",
                              "project management", "kanban board", "critical path", "gantt excel",
                              "project dashboard", "raid log")))
