"""Debt Payoff Tracker workbook (Excel + Google Sheets): its own "Clean Slate" design system.

Tabs: Start Here (how to use + settings), Dashboard, Debts (up to 30), Payment Log, Payoff Plan
(method + extra payment calculator), Schedule (month by month, per debt) and Calc (the payoff math).

Everything is live formulas that work the same in Excel and Google Sheets (no macros, no array formulas):
  Payment Log  ->  Debts (paid, interest charged, current balance, % paid)
  Debts + Payoff Plan (method, extra)  ->  Calc: two month-by-month simulations, 360 months x 30 debts
      A = your plan (with the extra payment), B = the same plan without the extra
  Calc  ->  Payoff Plan (debt-free date, interest, savings), Schedule, Debts (payoff month), Dashboard
The method is explained in debt_tracker_data (the same simulation in Python, used by the tests).
"""
from __future__ import annotations

from bot.config import brand_name

import datetime as dt
from dataclasses import dataclass

from openpyxl import Workbook
from openpyxl.chart import BarChart, DoughnutChart, Reference, Series
from openpyxl.chart.layout import Layout, ManualLayout
from openpyxl.chart.series import DataPoint
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.chart.text import RichText
from openpyxl.drawing.line import LineProperties
from openpyxl.drawing.spreadsheet_drawing import AnchorMarker, TwoCellAnchor
from openpyxl.drawing.text import CharacterProperties, Font as DrawingFont, Paragraph, ParagraphProperties
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Protection, Side
from openpyxl.utils import get_column_letter as col
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.hyperlink import Hyperlink
from openpyxl.worksheet.worksheet import Worksheet

from bot.generators.products import debt_tracker_data as dd
from bot.generators.products.debt_tracker_data import (
    CARD, CLOUD, CORAL, GLACIER, GOLD, INK, LINE, MUTED, TRACK, BUTTER, MAX_DEBTS, MAX_MONTHS, Theme,
)

FONT = "Arial"
PRODUCT_NAME = "Debt Payoff Tracker"
START, DASH, DEBTS, LOG, PLAN, SCHED, CALC = (
    "Start Here", "Dashboard", "Debts", "Payment Log", "Payoff Plan", "Schedule", "Calc")
HERO_MARKER = "Overall payoff progress"
HERO_CROP = "All your debts"

MONEY = '#,##0.00;-#,##0.00;"-"'
MONEY0 = '#,##0;-#,##0;"-"'
RATE = '0.00%;-0.00%;"-"'
PCT = '0%;-0%;"-"'
DATE = "mmm d, yyyy"
MONTH = "mmm yyyy"
LOG_ROWS = 400


# --- cell addresses shared across tabs ------------------------------------------------------------
class A:
    currency = f"'{START}'!$D$8"
    start = f"'{START}'!$D$9"
    method = f"'{PLAN}'!$D$7"
    extra = f"'{PLAN}'!$D$8"
    debt_first, debt_last = 8, 8 + MAX_DEBTS - 1           # Debts rows 8..37
    debt_total = debt_last + 2                              # 39
    log_first, log_last = 8, 8 + LOG_ROWS - 1               # Payment Log rows
    # Calc
    c_start, c_budget_a, c_budget_b, c_months_a, c_months_b, c_int_a, c_int_b = (
        f"{CALC}!$B${r}" for r in range(2, 9))
    m0 = 9                                                  # month 0 (balances now)
    m1, m_last = 10, 10 + MAX_MONTHS - 1                    # months 1..360
    sim_base = (4, 4 + 68)                                  # first column of sim A and sim B


def dr(column: str, absolute: bool = True) -> str:
    """A whole Debts column range, e.g. Debts!$L$8:$L$37."""
    d = "$" if absolute else ""
    return f"{DEBTS}!{d}{column}{d}{A.debt_first}:{d}{column}{d}{A.debt_last}"


def lr(column: str) -> str:
    return f"'{LOG}'!${column}${A.log_first}:${column}${A.log_last}"


@dataclass(frozen=True)
class Sim:
    """Column letters of one simulation block on Calc."""
    base: int

    def after(self, i: int) -> str:          # i = 0..29
        return col(self.base + i)

    def bal(self, i: int) -> str:
        return col(self.base + 31 + i)

    @property
    def owe(self) -> str:
        return col(self.base + 62)

    @property
    def aft(self) -> str:
        return col(self.base + 63)

    @property
    def left(self) -> str:
        return col(self.base + 64)

    @property
    def tot(self) -> str:
        return col(self.base + 65)

    @property
    def int(self) -> str:
        return col(self.base + 66)


SIM_A, SIM_B = Sim(A.sim_base[0]), Sim(A.sim_base[1])
HELPER_COL = A.sim_base[1] + 70                             # chart helpers on Calc, right of the sims


# --- styling ---------------------------------------------------------------------------------------
def fill(colour: str) -> PatternFill:
    return PatternFill("solid", start_color=colour, end_color=colour)


def font(size: float = 10, *, bold: bool = False, colour: str = INK, italic: bool = False) -> Font:
    return Font(name=FONT, size=size, bold=bold, color=colour, italic=italic)


def align(h: str = "left", v: str = "center", *, wrap: bool = False, indent: int = 0) -> Alignment:
    return Alignment(horizontal=h, vertical=v, wrap_text=wrap, indent=indent)


THIN = Side(style="thin", color=LINE)
UNLOCKED = Protection(locked=False)


def text_on(colour: str) -> str:
    """Ink or white, whichever reads better on `colour`."""
    r, g, b = (int(colour[i:i + 2], 16) / 255 for i in (0, 2, 4))
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    return INK if lum > 0.55 else "FFFFFF"


class Painter:
    def __init__(self, ws: Worksheet, theme: Theme):
        self.ws, self.t = ws, theme

    def widths(self, widths: dict[str, float]) -> None:
        for letter, w in widths.items():
            self.ws.column_dimensions[letter].width = w

    def heights(self, heights: dict[int, float]) -> None:
        for row, h in heights.items():
            self.ws.row_dimensions[row].height = h

    def canvas(self, rows: int, cols: int, colour: str = CLOUD) -> None:
        f = fill(colour)
        for r in range(1, rows + 1):
            for c in range(1, cols + 1):
                self.ws.cell(r, c).fill = f
        self.ws.sheet_view.showGridLines = False

    def box(self, r1: int, c1: int, r2: int, c2: int, *, colour: str = CARD, border: bool = True) -> None:
        f = fill(colour)
        for r in range(r1, r2 + 1):
            for c in range(c1, c2 + 1):
                cell = self.ws.cell(r, c)
                cell.fill = f
                if border:
                    cell.border = Border(top=THIN if r == r1 else None, bottom=THIN if r == r2 else None,
                                         left=THIN if c == c1 else None, right=THIN if c == c2 else None)

    def put(self, r: int, c: int, value, *, c2: int | None = None, r2: int | None = None,
            f: Font | None = None, a: Alignment | None = None, fmt: str | None = None, bg: str | None = None):
        cell = self.ws.cell(r, c, value)
        if c2 and c2 > c or r2 and r2 > r:
            self.ws.merge_cells(start_row=r, start_column=c, end_row=r2 or r, end_column=c2 or c)
        cell.font = f or font()
        cell.alignment = a or align()
        if fmt:
            cell.number_format = fmt
        if bg:
            for rr in range(r, (r2 or r) + 1):
                for cc in range(c, (c2 or c) + 1):
                    self.ws.cell(rr, cc).fill = fill(bg)
        return cell

    def band(self, row: int, c1: int, c2: int, title: str, right: str | None = None, *, split: int | None = None,
             height: float = 34) -> None:
        """The theme's title band: a title on the left, optional text (or formula) on the right."""
        t = self.t
        self.ws.row_dimensions[row].height = height
        end_left = split - 1 if split else c2
        self.put(row, c1, title, c2=end_left, f=font(16, bold=True, colour=t.band_text), a=align(indent=1),
                 bg=t.band)
        if split:
            self.put(row, split, right, c2=c2, f=font(11, bold=True, colour=t.band_text), a=align("right", indent=1),
                     bg=t.band)

    def subtitle(self, row: int, c1: int, c2: int, text: str) -> None:
        self.put(row, c1, text, c2=c2, f=font(10, colour=MUTED), a=align(indent=1))

    def header_row(self, row: int, c1: int, labels: list, *, height: float = 30) -> None:
        self.ws.row_dimensions[row].height = height
        for i, label in enumerate(labels):
            cell = self.put(row, c1 + i, label, f=font(10, bold=True, colour=text_on(self.t.band)),
                            a=align("center", wrap=True), bg=self.t.band)
            cell.border = Border(right=Side(style="thin", color=CARD))

    def input(self, cell, fmt: str | None = None) -> None:
        cell.fill = fill(self.t.tint)
        cell.protection = UNLOCKED
        cell.border = Border(bottom=THIN, right=Side(style="thin", color=CARD))
        if fmt:
            cell.number_format = fmt

    def calc(self, cell, fmt: str | None = None, *, bold: bool = False) -> None:
        cell.fill = fill(CARD)
        cell.border = Border(bottom=THIN)
        cell.font = font(10, bold=bold)
        if fmt:
            cell.number_format = fmt

    def dropdown(self, rng: str, source: str, *, strict: bool = True, prompt: str = "") -> None:
        dv = DataValidation(type="list", formula1=source, allow_blank=True, showDropDown=False)
        dv.showErrorMessage = strict
        if strict:
            dv.errorTitle, dv.error = "Pick from the list", "Please choose one of the options in the list."
        if prompt:
            dv.promptTitle, dv.prompt, dv.showInputMessage = "Tip", prompt, True
        self.ws.add_data_validation(dv)
        dv.add(rng)

    def number_rule(self, rng: str, minimum: float = 0, maximum: float | None = None, whole: bool = False) -> None:
        kind = "whole" if whole else "decimal"
        if maximum is None:
            dv = DataValidation(type=kind, operator="greaterThanOrEqual", formula1=str(minimum), allow_blank=True)
        else:
            dv = DataValidation(type=kind, operator="between", formula1=str(minimum), formula2=str(maximum),
                                allow_blank=True)
        dv.showErrorMessage = True
        dv.errorTitle, dv.error = "Check the number", "Please enter a number (no currency symbol)."
        self.ws.add_data_validation(dv)
        dv.add(rng)


# --- charts ------------------------------------------------------------------------------------------
def _rich(size: float, colour: str = MUTED, bold: bool = False) -> RichText:
    props = CharacterProperties(latin=DrawingFont(typeface=FONT), sz=int(size * 100), b=bold, solidFill=colour)
    return RichText(p=[Paragraph(pPr=ParagraphProperties(defRPr=props), endParaRPr=props)])


def _plain(chart) -> None:
    chart.title = None
    chart.legend = None
    chart.roundedCorners = False
    chart.graphical_properties = GraphicalProperties(noFill=True, ln=LineProperties(noFill=True))
    chart.plot_area.graphicalProperties = GraphicalProperties(noFill=True, ln=LineProperties(noFill=True))


def place(ws: Worksheet, chart, c1: int, r1: int, c2: int, r2: int) -> None:
    chart.anchor = TwoCellAnchor(editAs="twoCell", _from=AnchorMarker(col=c1 - 1, row=r1 - 1),
                                 to=AnchorMarker(col=c2, row=r2))
    ws.add_chart(chart)


def donut(values: Reference, labels: Reference, colour: str) -> DoughnutChart:
    chart = DoughnutChart(holeSize=62)
    chart.varyColors = True
    chart.firstSliceAng = 0
    _plain(chart)
    s = Series(values, title="Paid")
    s.dPt = [DataPoint(idx=i, spPr=GraphicalProperties(solidFill=c, ln=LineProperties(solidFill=CARD, w=6350)))
             for i, c in enumerate((colour, TRACK, TRACK))]
    chart.series.append(s)
    chart.set_categories(labels)
    chart.plot_area.layout = Layout(manualLayout=ManualLayout(x=0.12, y=0.04, w=0.76, h=0.92,
                                                              xMode="edge", yMode="edge"))
    return chart


def progress_chart(paid: Reference, rest: Reference, colour: str) -> BarChart:
    chart = BarChart()
    chart.type, chart.grouping, chart.overlap, chart.gapWidth = "bar", "percentStacked", 100, 8
    _plain(chart)
    for ref, c, name in ((paid, colour, "Paid"), (rest, TRACK, "Remaining")):
        s = Series(ref, title=name)
        s.graphicalProperties = GraphicalProperties(solidFill=c, ln=LineProperties(noFill=True))
        chart.series.append(s)
    for axis in (chart.x_axis, chart.y_axis):
        axis.delete = True
        axis.majorGridlines = None
    chart.plot_area.layout = Layout(manualLayout=ManualLayout(x=0, y=0, w=1, h=1, xMode="edge", yMode="edge"))
    return chart


def balance_chart(values: Reference, labels: Reference, points: int) -> BarChart:
    chart = BarChart()
    chart.type, chart.grouping, chart.gapWidth = "col", "clustered", 45
    _plain(chart)
    s = Series(values, title="Balance")
    s.graphicalProperties = GraphicalProperties(solidFill=GLACIER, ln=LineProperties(noFill=True))
    s.dPt = [DataPoint(idx=i, spPr=GraphicalProperties(solidFill="A9C4E2", ln=LineProperties(noFill=True)))
             for i in range(1, points, 2)]
    chart.series.append(s)
    chart.set_categories(labels)
    cat, val = chart.x_axis, chart.y_axis
    for axis in (cat, val):
        axis.delete = False
        axis.majorTickMark = axis.minorTickMark = "none"
        axis.txPr = _rich(8)
        axis.title = None
    cat.spPr = GraphicalProperties(ln=LineProperties(solidFill=LINE, w=9525))
    cat.majorGridlines = None
    cat.tickLblSkip = 3
    val.spPr = GraphicalProperties(ln=LineProperties(noFill=True))
    val.number_format = '[=0]0;[<1]"";#,##0'      # an empty plan shows 0 only, never "1, 1"
    from openpyxl.chart.axis import ChartLines
    val.majorGridlines = ChartLines(spPr=GraphicalProperties(ln=LineProperties(solidFill=LINE, w=6350)))
    return chart


# --- the workbook -------------------------------------------------------------------------------------
def money_text(expr: str) -> str:
    return f'{A.currency}&TEXT({expr},"#,##0")'


def build(theme: Theme, *, sample: dd.Sample | None, year: int) -> Workbook:
    wb = Workbook()
    wb.remove(wb.active)
    sheets = {name: wb.create_sheet(name) for name in (START, DASH, DEBTS, LOG, PLAN, SCHED, CALC)}
    tab = {START: theme.band, DASH: theme.tab, DEBTS: CORAL, LOG: BUTTER, PLAN: GLACIER, SCHED: GOLD, CALC: "B8BFCC"}
    for name, ws in sheets.items():
        ws.sheet_properties.tabColor = tab[name]
    _start_here(sheets[START], theme, sample, year)
    _debts(sheets[DEBTS], theme, sample)
    _log(sheets[LOG], theme, sample)
    _plan(sheets[PLAN], theme, sample)
    _calc(sheets[CALC], theme)
    _schedule(sheets[SCHED], theme)
    _dashboard(sheets[DASH], theme)
    wb.active = 0
    wb.properties.title = f"{PRODUCT_NAME} ({theme.name})"
    wb.properties.creator = brand_name()
    return wb


# Start Here ---------------------------------------------------------------------------------------------
STEPS = (
    ("Settings", "Pick your currency symbol and the month your plan starts (Your settings, above)."),
    ("Debts", "List each debt: name, type, starting balance, APR and minimum payment (up to 30 debts)."),
    ("Payoff Plan", "Choose Snowball, Avalanche or Custom and type the extra amount you can pay each month."),
    ("Payment Log", "Each time you pay, add a row: date, debt, amount and any interest or fees charged."),
    ("Dashboard", "Watch your balances, donuts, progress bar and debt-free date update on their own."),
    ("Schedule", "See exactly what to pay on every debt, month by month, until you are debt free."),
)
METHOD_NOTES = (
    ("Snowball", "Smallest balance first. Quick wins keep you motivated."),
    ("Avalanche", "Highest APR first. You pay the least interest overall."),
    ("Custom", "Your own order: number your debts 1, 2, 3... in the Custom order column on Debts."),
)
TABS = (
    (DASH, "Your progress at a glance"),
    (DEBTS, "Your debt list (up to 30)"),
    (LOG, "Record every payment"),
    (PLAN, "Method, extra payment calculator, payoff order"),
    (SCHED, "Month-by-month payments per debt"),
    (CALC, "The payoff math (automatic, no need to edit)"),
)


def _start_here(ws: Worksheet, t: Theme, sample: dd.Sample | None, year: int) -> None:
    p = Painter(ws, t)
    p.canvas(44, 8)
    p.widths({"A": 3, "B": 6, "C": 24, "D": 22, "E": 22, "F": 30, "G": 3, "H": 3})
    p.heights({1: 14, 3: 22, 4: 10, 6: 24, 10: 14, 12: 24})
    p.band(2, 2, 6, "Debt Payoff Tracker")
    p.subtitle(3, 2, 6, "List your debts, choose a payoff method and see your debt-free date. Start here.")
    p.put(6, 2, "YOUR SETTINGS", c2=6, f=font(11, bold=True, colour=t.band if t.band_text == "FFFFFF" else INK))
    p.box(7, 2, 10, 6)
    p.put(7, 3, "Setting", f=font(10, bold=True, colour=MUTED), bg=CARD)
    p.put(7, 4, "Your choice", f=font(10, bold=True, colour=MUTED), bg=CARD)
    p.put(7, 5, "How it is used", c2=6, f=font(10, bold=True, colour=MUTED), bg=CARD)
    p.put(8, 3, "Currency symbol", f=font(10, bold=True), bg=CARD)
    cur = p.put(8, 4, sample.currency if sample else "$", f=font(12, bold=True), a=align("center"))
    p.input(cur)
    p.put(8, 5, "Shown on every amount. Pick one or type your own.", c2=6, f=font(10, colour=MUTED), bg=CARD)
    p.put(9, 3, "Plan start month", f=font(10, bold=True), bg=CARD)
    start = p.put(9, 4, sample.start if sample else dt.date(year, 1, 1), f=font(12, bold=True), a=align("center"),
                  fmt=MONTH)
    p.input(start, MONTH)
    p.put(9, 5, "The month of your first logged payment.", c2=6, f=font(10, colour=MUTED), bg=CARD)
    p.dropdown("D8", '"' + ",".join(dd.CURRENCIES) + '"', strict=False,
               prompt="Pick a symbol from the list or type your own (for example Fr. or Ksh).")
    dv = DataValidation(type="date", operator="greaterThan", formula1="1", allow_blank=False)
    dv.showErrorMessage, dv.errorTitle, dv.error = True, "Enter a date", "Type a date, for example 1/1/2027."
    ws.add_data_validation(dv)
    dv.add("D9")

    p.put(12, 2, "HOW TO USE IT", c2=6, f=font(11, bold=True, colour=t.band if t.band_text == "FFFFFF" else INK))
    row = 13
    for n, (title, text) in enumerate(STEPS, 1):
        ws.row_dimensions[row].height = 30
        p.box(row, 2, row, 6)
        p.put(row, 2, n, f=font(12, bold=True, colour=text_on(t.band)), a=align("center"), bg=t.band)
        p.put(row, 3, title, f=font(10, bold=True), bg=CARD, a=align(indent=1))
        p.put(row, 4, text, c2=6, f=font(10), a=align(wrap=True), bg=CARD)
        row += 1
    row += 1
    p.put(row, 2, "PAYOFF METHODS", c2=6, f=font(11, bold=True, colour=t.band if t.band_text == "FFFFFF" else INK))
    ws.row_dimensions[row].height = 24
    row += 1
    for (name, text), colour in zip(METHOD_NOTES, (BUTTER, GLACIER, CORAL)):
        ws.row_dimensions[row].height = 26
        p.box(row, 2, row, 6)
        p.put(row, 2, name, c2=3, f=font(10, bold=True, colour=text_on(colour)), a=align("center"), bg=colour)
        p.put(row, 4, text, c2=6, f=font(10), a=align(wrap=True, indent=1), bg=CARD)
        row += 1
    row += 1
    p.put(row, 2, "THE TABS (click to open)", c2=6,
          f=font(11, bold=True, colour=t.band if t.band_text == "FFFFFF" else INK))
    ws.row_dimensions[row].height = 24
    row += 1
    for name, text in TABS:
        ws.row_dimensions[row].height = 22
        p.box(row, 2, row, 6)
        link = p.put(row, 3, name, f=Font(name=FONT, size=10, bold=True, color="3E6A9E", underline="single"),
                     bg=CARD, a=align(indent=1))
        link.hyperlink = Hyperlink(ref=link.coordinate, location=f"'{name}'!A1", display=name)
        p.put(row, 4, text, c2=6, f=font(10, colour=MUTED), bg=CARD)
        row += 1
    row += 1
    tips = ("Tips: type amounts as plain numbers (no symbol). Enter APR as a percent, e.g. 24.99%. "
            "Tinted cells are yours to fill; white cells calculate on their own. In Google Sheets use "
            "File > Make a copy first; in Excel keep the file as .xlsx.")
    ws.row_dimensions[row].height = 44
    p.put(row, 2, tips, c2=6, f=font(10, colour=MUTED, italic=True), a=align(wrap=True, v="top"))
    ws.print_area = f"A1:H{row + 1}"
    ws.page_setup.orientation = "portrait"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


# Debts ---------------------------------------------------------------------------------------------------
DEBT_COLUMNS = (   # letter, header, width, kind
    ("B", "#", 5, "num"), ("C", "Debt name", 24, "in"), ("D", "Type", 17, "in"), ("E", "Starting balance", 14, "in"),
    ("F", "APR %", 10, "in"), ("G", "Minimum payment", 13, "in"), ("H", "Custom order", 10, "in"),
    ("I", "Due day", 8, "in"), ("J", "Paid so far", 13, "calc"), ("K", "Interest & fees", 13, "calc"),
    ("L", "Current balance", 14, "calc"), ("M", "% paid", 9, "calc"), ("N", "Payoff order", 10, "calc"),
    ("O", "Payoff month", 13, "calc"), ("P", "Interest (plan)", 13, "calc"),
)
HELPERS = ("R", "S", "T", "U", "V", "W")      # key, active, min-only interest, min-only months, never flag, rank


def _debts(ws: Worksheet, t: Theme, sample: dd.Sample | None) -> None:
    p = Painter(ws, t)
    p.canvas(A.debt_total + 4, 17)
    p.widths({"A": 3, **{c[0]: c[2] for c in DEBT_COLUMNS}, "Q": 3})
    for h in HELPERS:
        ws.column_dimensions[h].hidden = True
    p.heights({1: 14, 3: 20, 4: 8, 5: 20, 6: 8})
    p.band(2, 2, 16, "My Debts", f'="Total owed now: "&{money_text(f"SUM($L${A.debt_first}:$L${A.debt_last})")}',
           split=12)
    p.subtitle(3, 2, 16, "Tinted columns are yours to fill. Paid, interest and balances come from the Payment Log.")
    ws.merge_cells("B5:P5")
    note = ws["B5"]
    note.value = (f'="Amounts in "&{A.currency}&". APR = yearly interest rate (0% if none). '
                  f'Custom order is used only when the Payoff Plan method is Custom."')
    note.font, note.alignment = font(10, colour=MUTED, italic=True), align(indent=1)
    hdr = []
    for letter, label, _, _ in DEBT_COLUMNS:
        if label in ("Starting balance", "Minimum payment", "Paid so far", "Interest & fees", "Current balance",
                     "Interest (plan)"):
            label = f'="{label} ("&{A.currency}&")"'
        hdr.append(label)
    p.header_row(7, 2, hdr, height=34)
    debts = list(sample.debts) if sample else []
    log_c, log_d, log_e = lr("C"), lr("D"), lr("E")
    for i in range(MAX_DEBTS):
        r = A.debt_first + i
        ws.row_dimensions[r].height = 20
        d = debts[i] if i < len(debts) else None
        p.calc(p.put(r, 2, i + 1, a=align("center"), f=font(10, colour=MUTED)))
        ws.cell(r, 2).font = font(10, colour=MUTED)
        values = {"C": d.name if d else None, "D": d.kind if d else None, "E": d.balance if d else None,
                  "F": d.apr if d else None, "G": d.minimum if d else None,
                  "H": d.custom_order if d else None, "I": d.due_day if d else None}
        fmts = {"E": MONEY, "F": RATE, "G": MONEY, "H": "0", "I": "0"}
        for letter, v in values.items():
            cell = ws[f"{letter}{r}"]
            cell.value = v
            cell.font = font(10)
            cell.alignment = align("left" if letter in "CD" else "right" if letter in "EFG" else "center",
                                   indent=1 if letter in "CD" else 0)
            p.input(cell, fmts.get(letter))
        f = {
            "J": f'=IF(C{r}="","",SUMIF({log_c},C{r},{log_d}))',
            "K": f'=IF(C{r}="","",SUMIF({log_c},C{r},{log_e}))',
            "L": f'=IF(C{r}="","",MAX(0,N(E{r})+K{r}-J{r}))',
            "M": f'=IF(C{r}="","",IF(J{r}+L{r}=0,0,J{r}/(J{r}+L{r})))',
            "N": f'=IF(C{r}="","",IF(S{r}=1,W{r},"Done"))',
            "O": (f'=IF(C{r}="","",IF(S{r}=0,"Paid off",IF(COUNTIF({CALC}!{SIM_A.bal(i)}{A.m1}:{SIM_A.bal(i)}{A.m_last},'
                  f'">0.005")>={MAX_MONTHS},"30+ years",EDATE({A.c_start},COUNTIF({CALC}!{SIM_A.bal(i)}{A.m1}:'
                  f'{SIM_A.bal(i)}{A.m_last},">0.005")))))'),
            "P": f'=IF(S{r}=0,"",SUM({CALC}!{SIM_A.bal(i)}{A.m0}:{SIM_A.bal(i)}{A.m_last - 1})*N(F{r})/12)',
            # hidden helpers
            "S": f'=IF(AND(C{r}<>"",N(L{r})>0.005),1,0)',
            "R": (f'=IF(S{r}=1,IF({A.method}="Avalanche",-N(F{r})*1000000+L{r}/1000000,'
                  f'IF({A.method}="Custom",IF(H{r}="",1000,N(H{r}))+L{r}/1000000000,L{r})),0)'),
            "W": (f'=IF(S{r}=1,SUMPRODUCT($S${A.debt_first}:$S${A.debt_last}*($R${A.debt_first}:$R${A.debt_last}<R{r}))'
                  f'+SUMPRODUCT($S${A.debt_first}:$S${A.debt_last}*($R${A.debt_first}:$R${A.debt_last}=R{r})'
                  f'*(ROW($R${A.debt_first}:$R${A.debt_last})<{r}))+1,{100 + i})'),
            "V": f'=IF(AND(S{r}=1,N(G{r})<=N(L{r})*N(F{r})/12+0.005),1,0)',
            "T": f'=IF(OR(S{r}=0,V{r}=1),0,IF(N(F{r})=0,0,NPER(F{r}/12,-G{r},L{r})*G{r}-L{r}))',
            "U": f'=IF(OR(S{r}=0,V{r}=1),0,IF(N(F{r})=0,L{r}/G{r},NPER(F{r}/12,-G{r},L{r})))',
        }
        fmt = {"J": MONEY, "K": MONEY, "L": MONEY, "M": PCT, "N": "0", "O": MONTH, "P": MONEY}
        for letter, formula in f.items():
            cell = ws[f"{letter}{r}"]
            cell.value = formula
            if letter in fmt:
                p.calc(cell, fmt[letter], bold=letter == "L")
                cell.alignment = align("center" if letter in "MNO" else "right")
    tr = A.debt_total
    ws.row_dimensions[tr].height = 24
    p.put(tr, 2, "Total", c2=4, f=font(10, bold=True, colour=text_on(t.band)), a=align(indent=1), bg=t.band)
    for letter in "EGJKLP":
        cell = p.put(tr, ord(letter) - 64, f"=SUM({letter}{A.debt_first}:{letter}{A.debt_last})",
                     f=font(10, bold=True), a=align("right"), fmt=MONEY, bg=t.tint)
    for letter in "FHIMNO":
        ws[f"{letter}{tr}"].fill = fill(t.tint)
    ws[f"M{tr}"] = f"=IF(J{tr}+L{tr}=0,0,J{tr}/(J{tr}+L{tr}))"
    ws[f"M{tr}"].number_format, ws[f"M{tr}"].font = PCT, font(10, bold=True)
    ws[f"M{tr}"].alignment = align("center")
    ws.conditional_formatting.add(f"O{A.debt_first}:O{A.debt_last}", FormulaRule(
        formula=[f'O{A.debt_first}="Paid off"'], font=Font(bold=True, color="9A7A2E"), fill=fill("FBF3D3")))
    ws.conditional_formatting.add(f"N{A.debt_first}:N{A.debt_last}", FormulaRule(
        formula=[f"N{A.debt_first}=1"], font=Font(bold=True, color=INK), fill=fill(BUTTER)))
    p.dropdown(f"D{A.debt_first}:D{A.debt_last}", '"' + ",".join(dd.DEBT_TYPES) + '"', strict=False)
    p.number_rule(f"E{A.debt_first}:E{A.debt_last}")
    p.number_rule(f"G{A.debt_first}:G{A.debt_last}")
    p.number_rule(f"F{A.debt_first}:F{A.debt_last}", 0, 1)
    p.number_rule(f"H{A.debt_first}:H{A.debt_last}", 1, MAX_DEBTS, whole=True)
    p.number_rule(f"I{A.debt_first}:I{A.debt_last}", 1, 31, whole=True)
    ws.freeze_panes = f"D{A.debt_first}"
    _print(ws, f"A1:Q{tr + 1}", landscape=True)


def _print(ws: Worksheet, area: str, *, landscape: bool) -> None:
    ws.print_area = area
    ws.page_setup.orientation = "landscape" if landscape else "portrait"
    ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True


# Payment Log --------------------------------------------------------------------------------------------
def _log(ws: Worksheet, t: Theme, sample: dd.Sample | None) -> None:
    p = Painter(ws, t)
    p.canvas(A.log_last + 2, 8)
    p.widths({"A": 3, "B": 15, "C": 26, "D": 15, "E": 17, "F": 17, "G": 30, "H": 3})
    p.heights({1: 14, 3: 20, 4: 8, 5: 20, 6: 8})
    p.band(2, 2, 7, "Payment Log", f'="Logged so far: "&{money_text(f"SUM(D{A.log_first}:D{A.log_last})")}', split=5)
    p.subtitle(3, 2, 7, "Add a row for every payment. Balances on Debts and the Dashboard update on their own.")
    ws.merge_cells("B5:G5")
    ws["B5"] = ('Pick the debt from the list. Add interest or fees from your statement (optional) so the '
                'balance matches your lender.')
    ws["B5"].font, ws["B5"].alignment = font(10, colour=MUTED, italic=True), align(indent=1)
    p.header_row(7, 2, ["Date", "Debt", f'="Payment ("&{A.currency}&")"',
                        f'="Interest & fees ("&{A.currency}&")"', f'="Balance after ("&{A.currency}&")"', "Note"],
                 height=34)
    names = dr("C")
    starts = dr("E")
    log = sample.log if sample else []
    for i in range(LOG_ROWS):
        r = A.log_first + i
        e = log[i] if i < len(log) else None
        cells = {"B": e.date if e else None, "C": e.debt if e else None, "D": e.amount if e else None,
                 "E": (e.charged or None) if e else None, "G": e.note if e and e.note else None}
        for letter, v in cells.items():
            cell = ws[f"{letter}{r}"]
            cell.value = v
            cell.font = font(10)
            cell.alignment = align("right" if letter in "DE" else "center" if letter == "B" else "left",
                                   indent=1 if letter in "CG" else 0)
            p.input(cell, {"B": DATE, "D": MONEY, "E": MONEY}.get(letter))
        f = ws[f"F{r}"]
        f.value = (f'=IF(OR(C{r}="",ISNA(MATCH(C{r},{names},0))),"",'
                   f'MAX(0,INDEX({starts},MATCH(C{r},{names},0))+SUMIF(C${A.log_first}:C{r},C{r},E${A.log_first}:E{r})'
                   f'-SUMIF(C${A.log_first}:C{r},C{r},D${A.log_first}:D{r})))')
        p.calc(f, MONEY)
        f.alignment = align("right")
    p.dropdown(f"C{A.log_first}:C{A.log_last}", f"={names}",
               prompt="Pick the debt (the names come from the Debts tab).")
    p.number_rule(f"D{A.log_first}:E{A.log_last}")
    dv = DataValidation(type="date", operator="greaterThan", formula1="1", allow_blank=True)
    dv.showErrorMessage, dv.errorTitle, dv.error = True, "Enter a date", "Type a date, for example 1/15/2027."
    ws.add_data_validation(dv)
    dv.add(f"B{A.log_first}:B{A.log_last}")
    ws.conditional_formatting.add(f"G{A.log_first}:G{A.log_last}", FormulaRule(
        formula=[f'G{A.log_first}="Paid off!"'], font=Font(bold=True, color="9A7A2E"), fill=fill("FBF3D3")))
    ws.freeze_panes = f"B{A.log_first}"
    _print(ws, f"A1:H{A.log_first + max(60, len(log) + 10)}", landscape=False)


# Payoff Plan ----------------------------------------------------------------------------------------------
def _plan(ws: Worksheet, t: Theme, sample: dd.Sample | None) -> None:
    p = Painter(ws, t)
    p.canvas(52 + MAX_DEBTS, 9)
    p.widths({"A": 3, "B": 6, "C": 26, "D": 20, "E": 18, "F": 18, "G": 18, "H": 18, "I": 3})
    p.heights({1: 14, 3: 20, 4: 8, 5: 22})
    p.band(2, 2, 8, "Payoff Plan", f'="Method: "&{A.method}', split=6)
    p.subtitle(3, 2, 8, "Choose your method and your extra payment. Everything below updates on its own.")
    p.put(5, 2, "YOUR PLAN", c2=8, f=font(11, bold=True, colour=INK))
    p.box(6, 2, 8, 8)
    p.put(7, 3, "Payoff method", f=font(10, bold=True), bg=CARD, a=align(indent=1))
    m = p.put(7, 4, sample.method if sample else dd.SNOWBALL, f=font(12, bold=True), a=align("center"))
    p.input(m)
    p.dropdown("D7", '"Snowball,Avalanche,Custom"')
    p.put(7, 5, "Snowball: smallest balance first. Avalanche: highest APR first. Custom: your order (Debts tab).",
          c2=8, f=font(10, colour=MUTED), a=align(wrap=True), bg=CARD)
    p.put(8, 3, "Extra payment each month", f=font(10, bold=True), bg=CARD, a=align(indent=1))
    x = p.put(8, 4, sample.extra if sample else None, f=font(12, bold=True), a=align("center"), fmt=MONEY)
    p.input(x, MONEY)
    p.number_rule("D8")
    p.put(8, 5, f'="On top of all minimums, in "&{A.currency}&". Freed-up minimums roll to the next debt."',
          c2=8, f=font(10, colour=MUTED), a=align(wrap=True), bg=CARD)
    p.heights({6: 8, 7: 30, 8: 30})

    has = f"SUM({dr('L')})>0.005"
    never = f"SUM({dr('V')})"
    cards = (
        ("DEBT-FREE DATE", f'=IF(NOT({has}),"Add your debts",IF({A.c_months_a}>={MAX_MONTHS},"Over 30 years",'
                           f'TEXT(EDATE({A.c_start},{A.c_months_a}),"mmmm yyyy")))', BUTTER),
        ("MONTHS TO GO", f'=IF(NOT({has}),"-",IF({A.c_months_a}>={MAX_MONTHS},"360+",{A.c_months_a}+1))', GLACIER),
        ("TOTAL INTEREST (PLAN)", f'=IF(NOT({has}),"-",{money_text(A.c_int_a)})', CORAL),
        ("INTEREST SAVED VS MINIMUMS",
         f'=IF(NOT({has}),"-",IF({never}>0,"See note",{money_text(f"MAX(0,SUM({dr("T")})-{A.c_int_a})")}))', GOLD),
    )
    p.heights({10: 5, 11: 20, 12: 32, 13: 8})
    spans = ((3, 3), (4, 4), (5, 6), (7, 8))          # four cards over C, D, E:F, G:H
    for (label, formula, colour), (c1, c2) in zip(cards, spans):
        p.box(10, c1, 13, c2)
        for c in range(c1, c2 + 1):
            ws.cell(10, c).fill = fill(colour)
        p.put(11, c1, label, c2=c2, f=font(9, bold=True, colour=MUTED), a=align(indent=1), bg=CARD)
        p.put(12, c1, formula, c2=c2, f=font(16, bold=True), a=align(indent=1), bg=CARD)
    ws.row_dimensions[14].height = 30
    p.put(14, 3, (f'=IF(NOT({has}),"",IF({never}>0,"Note: paying only the minimum would never clear "&{never}&'
                  f'" debt(s) (the minimum is below the monthly interest), so there is no minimum-only date to '
                  f'compare with.","Paying only minimums would take "&ROUNDUP(MAX({dr("U")}),0)&" months. Your plan '
                  f'saves "&MAX(0,ROUNDUP(MAX({dr("U")}),0)-{A.c_months_a}-1)&" months."))'),
          c2=8, f=font(10, colour=MUTED, italic=True), a=align(wrap=True, indent=1))

    # Extra payment calculator
    p.put(16, 2, "EXTRA PAYMENT CALCULATOR", c2=8, f=font(11, bold=True))
    ws.row_dimensions[16].height = 24
    p.header_row(17, 3, ["", None, "Without extra", "With your extra", None, "You save"], height=24)
    ws.merge_cells("F17:G17")
    rows = (
        ("Debt-free date", f'=IF(NOT({has}),"-",IF({A.c_months_b}>={MAX_MONTHS},"Over 30 years",EDATE({A.c_start},{A.c_months_b})))',
         f'=IF(NOT({has}),"-",IF({A.c_months_a}>={MAX_MONTHS},"Over 30 years",EDATE({A.c_start},{A.c_months_a})))',
         f'=IF(NOT({has}),"-",IF(OR({A.c_months_a}>={MAX_MONTHS},{A.c_months_b}>={MAX_MONTHS}),"-",'
         f'({A.c_months_b}-{A.c_months_a})&" months sooner"))', MONTH),
        ("Months of payments", f'=IF(NOT({has}),"-",{A.c_months_b}+1)', f'=IF(NOT({has}),"-",{A.c_months_a}+1)',
         f'=IF(NOT({has}),"-",{A.c_months_b}-{A.c_months_a})', "0"),
        ("Total interest", f'=IF(NOT({has}),"-",{A.c_int_b})', f'=IF(NOT({has}),"-",{A.c_int_a})',
         f'=IF(NOT({has}),"-",{A.c_int_b}-{A.c_int_a})', MONEY),
        ("Monthly payment (all debts)", f"={A.c_budget_b}", f"={A.c_budget_a}", f"=N({A.extra})", MONEY),
    )
    for k, (label, without, with_, save, fmt) in enumerate(rows):
        r = 18 + k
        ws.row_dimensions[r].height = 24
        p.box(r, 3, r, 8)
        p.put(r, 3, label, f=font(10, bold=True), bg=CARD, a=align(indent=1))
        p.put(r, 4, None, bg=CARD)
        p.put(r, 5, without, f=font(10), a=align("center"), fmt=fmt, bg=CARD)
        p.put(r, 6, with_, c2=7, f=font(10, bold=True), a=align("center"), fmt=fmt, bg=CARD)
        p.put(r, 8, save, f=font(10, bold=True, colour="3E6A9E"), a=align("center"), fmt=fmt, bg=t.tint)
    ws.merge_cells("C17:D17")
    for r in range(18, 22):
        ws.merge_cells(f"C{r}:D{r}")
    ws.row_dimensions[22].height = 30
    p.put(22, 3, (f'=IF(OR(NOT({has}),N({A.extra})=0),"Type an extra amount above to see how much sooner you are '
                  f'debt free.","Paying "&{money_text(f"N({A.extra})")}&" extra a month makes you debt free "&'
                  f'({A.c_months_b}-{A.c_months_a})&" months sooner and saves "&{money_text(f"{A.c_int_b}-{A.c_int_a}")}'
                  f'&" in interest.")'),
          c2=8, f=font(10, bold=True, colour="3E6A9E"), a=align(wrap=True, indent=1))

    # payoff order
    top = 24
    p.put(top, 2, "YOUR PAYOFF ORDER", c2=8, f=font(11, bold=True))
    ws.row_dimensions[top].height = 24
    p.header_row(top + 1, 2, ["#", "Debt", f'="Balance now ("&{A.currency}&")"', "APR %",
                              f'="Minimum ("&{A.currency}&")"', "Payoff month", f'="Interest ("&{A.currency}&")"'],
                 height=30)
    rank = dr("W")
    for k in range(MAX_DEBTS):
        r = top + 2 + k
        ws.row_dimensions[r].height = 20
        match = f"MATCH({k + 1},{rank},0)"
        cells = (
            (2, f'=IF(ISNA({match}),"",{k + 1})', "0", "center"),
            (3, f'=IF(ISNA({match}),"",INDEX({dr("C")},{match}))', None, "left"),
            (4, f'=IF(ISNA({match}),"",INDEX({dr("L")},{match}))', MONEY, "right"),
            (5, f'=IF(ISNA({match}),"",INDEX({dr("F")},{match}))', RATE, "center"),
            (6, f'=IF(ISNA({match}),"",INDEX({dr("G")},{match}))', MONEY, "right"),
            (7, f'=IF(ISNA({match}),"",INDEX({dr("O")},{match}))', MONTH, "center"),
            (8, f'=IF(ISNA({match}),"",INDEX({dr("P")},{match}))', MONEY, "right"),
        )
        for c, formula, fmt, h in cells:
            cell = ws.cell(r, c, formula)
            p.calc(cell, fmt, bold=c == 3)
            cell.alignment = align(h, indent=1 if h == "left" else 0)
    ws.conditional_formatting.add(f"B{top + 2}:H{top + 2}", FormulaRule(
        formula=[f'$B${top + 2}=1'], fill=fill("FBF3D3"), font=Font(bold=True, color=INK)))
    _print(ws, f"A1:I{top + 2 + MAX_DEBTS}", landscape=False)


# Calc --------------------------------------------------------------------------------------------------------
def _calc(ws: Worksheet, t: Theme) -> None:
    ws.sheet_view.showGridLines = False
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 14
    ws["A1"] = "Payoff math (automatic, no need to edit)"
    ws["A1"].font = font(12, bold=True)
    log_dates = lr("B")
    labels = ("Plan projects from", "Monthly budget with extra", "Monthly budget without extra",
              "Months with a balance (plan)", "Months with a balance (no extra)", "Total interest (plan)",
              "Total interest (no extra)")
    formulas = (
        f"=IF(COUNT({log_dates})=0,{A.start},MAX({A.start},EOMONTH(MAX({log_dates}),0)+1))",
        f'=SUMIF({dr("C")},"<>",{dr("G")})+N({A.extra})',
        f'=SUMIF({dr("C")},"<>",{dr("G")})',
        f'=COUNTIF({SIM_A.tot}{A.m1}:{SIM_A.tot}{A.m_last},">0.005")',
        f'=COUNTIF({SIM_B.tot}{A.m1}:{SIM_B.tot}{A.m_last},">0.005")',
        f"=SUM({SIM_A.int}{A.m1}:{SIM_A.int}{A.m_last})",
        f"=SUM({SIM_B.int}{A.m1}:{SIM_B.int}{A.m_last})",
    )
    fmts = (DATE, MONEY, MONEY, "0", "0", MONEY, MONEY)
    for k, (label, formula, fmt) in enumerate(zip(labels, formulas, fmts)):
        ws.cell(2 + k, 1, label).font = font(10, colour=MUTED)
        c = ws.cell(2 + k, 2, formula)
        c.number_format, c.font = fmt, font(10, bold=True)
    ws.cell(A.m0, 1, "Month").font = font(10, bold=True)
    ws.cell(A.m0, 2, "Starts").font = font(10, bold=True)
    for m in range(1, MAX_MONTHS + 1):
        r = A.m0 + m
        ws.cell(r, 1, m)
        ws.cell(r, 2, f"=EDATE($B$2,{m - 1})").number_format = MONTH
    for sim, budget, name in ((SIM_A, "$B$3", "Plan (with extra)"), (SIM_B, "$B$4", "Without extra")):
        ws.cell(1, sim.base, name).font = font(11, bold=True)
        ws.cell(3, sim.base, "After minimums, per debt").font = font(9, colour=MUTED)
        ws.cell(3, sim.base + 31, "Balance after payment, per debt").font = font(9, colour=MUTED)
        for k, label in enumerate(("Owed (with interest)", "After minimums", "Left for focus debts",
                                   "Total balance", "Interest this month")):
            ws.cell(3, sim.base + 62 + k, label).font = font(9, colour=MUTED)
        first_after, last_after = sim.after(0), sim.after(MAX_DEBTS - 1)
        first_bal, last_bal = sim.bal(0), sim.bal(MAX_DEBTS - 1)
        for i in range(MAX_DEBTS):
            dr_row = A.debt_first + i
            for letter in (sim.after(i), sim.bal(i)):
                ws[f"{letter}4"] = f'=IF({DEBTS}!$C${dr_row}="","Debt {i + 1}",{DEBTS}!$C${dr_row})'
                ws[f"{letter}5"] = f"=N({DEBTS}!$F${dr_row})/12"
                ws[f"{letter}6"] = f"=1+{letter}5"
                ws[f"{letter}7"] = f"=N({DEBTS}!$G${dr_row})"
                ws[f"{letter}8"] = f"={DEBTS}!$W${dr_row}"
            ws[f"{sim.bal(i)}{A.m0}"] = f"=IF({DEBTS}!$S${dr_row}=1,{DEBTS}!$L${dr_row},0)"
        ws[f"{sim.tot}{A.m0}"] = f"=SUM({first_bal}{A.m0}:{last_bal}{A.m0})"
        for m in range(1, MAX_MONTHS + 1):
            r, prev = A.m0 + m, A.m0 + m - 1
            for i in range(MAX_DEBTS):
                a, b = sim.after(i), sim.bal(i)
                ws[f"{a}{r}"] = f"=MAX(0,{b}{prev}*{b}$6-{b}$7)"
                ws[f"{b}{r}"] = (f'=MAX(0,{a}{r}-MAX(0,${sim.left}{r}-SUMIF(${first_after}$8:${last_after}$8,"<"&{a}$8,'
                                 f'${first_after}{r}:${last_after}{r})))')
            ws[f"{sim.owe}{r}"] = f"=SUMPRODUCT({first_bal}{prev}:{last_bal}{prev},{first_bal}$6:{last_bal}$6)"
            ws[f"{sim.aft}{r}"] = f"=SUM({first_after}{r}:{last_after}{r})"
            ws[f"{sim.left}{r}"] = f"={budget}-({sim.owe}{r}-{sim.aft}{r})"
            ws[f"{sim.tot}{r}"] = f"=SUM({first_bal}{r}:{last_bal}{r})"
            ws[f"{sim.int}{r}"] = f"={sim.owe}{r}-{sim.tot}{prev}"
    _chart_helpers(ws)


def helper(c: int) -> str:
    return col(HELPER_COL + c)


DONUT_ROW = 12            # Calc helper rows 12..41: one per debt (paid, remaining, empty ring)
BAL_ROW = 50              # Calc helper rows 50..73: balance-by-month points
BAL_POINTS = 24
PROGRESS_ROW = 8


def _chart_helpers(ws: Worksheet) -> None:
    h0, h1, h2, h3 = (helper(i) for i in range(4))
    ws[f"{h0}1"] = "Dashboard chart data (automatic)"
    ws[f"{h0}1"].font = font(11, bold=True)
    paid, rest = f"SUM({dr('J')})", f"SUM({dr('L')})"
    ws[f"{h0}{PROGRESS_ROW - 1}"], ws[f"{h1}{PROGRESS_ROW - 1}"] = "Paid", "Remaining"
    ws[f"{h0}{PROGRESS_ROW}"] = f"=IF({paid}+{rest}=0,0,{paid}/({paid}+{rest}))"
    ws[f"{h1}{PROGRESS_ROW}"] = f"=1-{h0}{PROGRESS_ROW}"
    for c, label in enumerate(("Paid", "Remaining", "Empty")):
        ws[f"{helper(c + 1)}{DONUT_ROW - 1}"] = label
    for i in range(MAX_DEBTS):
        r, d = DONUT_ROW + i, A.debt_first + i
        ws[f"{h0}{r}"] = f'=IF({DEBTS}!$C${d}="","Debt {i + 1}",{DEBTS}!$C${d})'
        ws[f"{h1}{r}"] = f"=N({DEBTS}!$J${d})"
        ws[f"{h2}{r}"] = f"=N({DEBTS}!$L${d})"
        ws[f"{h3}{r}"] = f"=IF({h1}{r}+{h2}{r}=0,1,0)"
    ws[f"{h0}{BAL_ROW - 2}"] = "Step (months)"
    ws[f"{h1}{BAL_ROW - 2}"] = f"=MAX(1,({A.c_months_a}+1)/{BAL_POINTS - 1})"
    ws[f"{h0}{BAL_ROW - 1}"], ws[f"{h1}{BAL_ROW - 1}"], ws[f"{h2}{BAL_ROW - 1}"] = "Label", "Balance", "Month #"
    for j in range(BAL_POINTS):
        r = BAL_ROW + j
        ws[f"{h2}{r}"] = f"=MIN({MAX_MONTHS},ROUND({j}*${h1}${BAL_ROW - 2},0))"
        ws[f"{h0}{r}"] = f'=IF({h2}{r}=0,"Now",TEXT(EDATE($B$2,{h2}{r}-1),"mmm yy"))'
        ws[f"{h1}{r}"] = f"=INDEX(${SIM_A.tot}${A.m0}:${SIM_A.tot}${A.m_last},{h2}{r}+1)"


# Schedule --------------------------------------------------------------------------------------------------
def _schedule(ws: Worksheet, t: Theme) -> None:
    p = Painter(ws, t)
    first, top = 7, 6
    last = first + MAX_MONTHS - 1
    ncols = 6 + MAX_DEBTS
    p.canvas(6, ncols + 1)
    widths = {"A": 3, "B": 6, "C": 12, "D": 14, "E": 13, "F": 15}
    widths.update({col(7 + i): 14 for i in range(MAX_DEBTS)})
    p.widths(widths)
    p.heights({1: 14, 3: 20, 4: 8, 5: 8})
    p.band(2, 2, 12, "Payment Schedule",
           f'="Debt free: "&IF(SUM({dr("L")})<=0.005,"-",IF({A.c_months_a}>={MAX_MONTHS},"30+ years",'
           f'TEXT(EDATE({A.c_start},{A.c_months_a}),"mmm yyyy")))', split=9)
    p.subtitle(3, 2, 12, "What to pay on each debt, every month, with your method and extra payment. "
                         "The rows stop on your debt-free month.")
    hdr = ["#", "Month", f'="Total paid ("&{A.currency}&")"', f'="Interest ("&{A.currency}&")"',
           f'="Balance left ("&{A.currency}&")"']
    hdr += [f'=IF({DEBTS}!$C${A.debt_first + i}="","Debt {i + 1}",{DEBTS}!$C${A.debt_first + i})'
            for i in range(MAX_DEBTS)]
    p.header_row(top, 2, hdr, height=34)
    show_last = f"{A.c_months_a}+1"
    has = f"{CALC}!${SIM_A.tot}${A.m0}>0.005"
    white, band = fill(CARD), fill("FAFBFD")
    for m in range(1, MAX_MONTHS + 1):
        r = first + m - 1
        cr, prev = A.m0 + m, A.m0 + m - 1
        gate = f"OR(NOT({has}),$B{r}>{show_last})"
        row_fill = band if m % 2 == 0 else white
        values = [m, f'=IF({gate},"",{CALC}!$B${cr})',
                  f'=IF({gate},"",SUM(G{r}:{col(6 + MAX_DEBTS)}{r}))',
                  f'=IF({gate},"",{CALC}!${SIM_A.int}${cr})',
                  f'=IF({gate},"",{CALC}!${SIM_A.tot}${cr})']
        values += [f'=IF({gate},"",{CALC}!{SIM_A.bal(i)}{prev}*{CALC}!{SIM_A.bal(i)}$6-{CALC}!{SIM_A.bal(i)}{cr})'
                   for i in range(MAX_DEBTS)]
        for k, v in enumerate(values):
            cell = ws.cell(r, 2 + k, v)
            cell.fill = row_fill
            cell.border = Border(bottom=THIN)
            if k == 0:
                cell.font, cell.alignment = font(10, colour=MUTED), align("center")
            elif k == 1:
                cell.font, cell.number_format, cell.alignment = font(10, bold=True), MONTH, align("center")
            else:
                cell.font = font(10, bold=k in (2, 4))
                cell.number_format = MONEY
                cell.alignment = align("right")
    ws.freeze_panes = f"D{first}"
    _print(ws, f"A1:{col(ncols + 1)}{first + 60}", landscape=True)


# Dashboard -------------------------------------------------------------------------------------------------
UNITS = 12
UNIT_W, GAP_W = 11.5, 1.6


def unit(u: int) -> int:
    """Column index of grid unit u (1..12)."""
    return 2 + (u - 1) * 2


KPI_COLOURS = (GLACIER, CORAL, GOLD, "5D7FA8", BUTTER)
KPI_SPANS = ((1, 3), (4, 5), (6, 7), (8, 10), (11, 12))   # units: the sum reads left to right
SLOTS_PER_ROW = 6
SLOT_ROWS = 7              # header, 5 chart rows, % row


def _dashboard(ws: Worksheet, t: Theme) -> None:
    p = Painter(ws, t)
    last_col = unit(UNITS) + 1
    widths = {"A": 2.5}
    for u in range(1, UNITS + 1):
        widths[col(unit(u))] = UNIT_W
        if u < UNITS:
            widths[col(unit(u) + 1)] = GAP_W
    widths[col(last_col)] = 2.5
    p.widths(widths)
    x1, x2 = unit(1), unit(UNITS)
    calc = f"{CALC}!"

    # header band
    ws.row_dimensions[1].height = 10
    p.band(2, x1, x2, "DEBT PAYOFF TRACKER",
           (f'=IF(SUM({dr("L")})<=0.005,"Debt-free date: add your debts",IF({A.c_months_a}>={MAX_MONTHS},'
            f'"Debt-free date: over 30 years","Debt-free date: "&TEXT(EDATE({A.c_start},{A.c_months_a}),"mmm yyyy")))'),
           split=unit(8), height=32)
    ws.row_dimensions[3].height = 9

    # KPI cards: Starting debt + Interest & fees - Paid = Remaining, then Progress
    kpis = (("STARTING DEBT", f"={money_text(f'SUM({dr("E")})')}"),
            ("+ INTEREST & FEES", f"={money_text(f'SUM({dr("K")})')}"),
            ("− TOTAL PAID", f"={money_text(f'SUM({dr("J")})')}"),
            ("= REMAINING", f"={money_text(f'SUM({dr("L")})')}"),
            ("PROGRESS", f'=TEXT({calc}{helper(0)}{PROGRESS_ROW},"0%")'))
    for row, h in ((4, 4), (5, 17), (6, 27), (7, 5)):
        ws.row_dimensions[row].height = h
    for (label, formula), colour, (u1, u2) in zip(kpis, KPI_COLOURS, KPI_SPANS):
        c1, c2 = unit(u1), unit(u2)
        p.box(4, c1, 7, c2)
        for c in range(c1, c2 + 1):
            ws.cell(4, c).fill = fill(colour)
            ws.cell(4, c).border = Border()
        cell = p.put(5, c1, label, c2=c2, f=font(9, colour=MUTED), a=align(indent=1, v="bottom"), bg=CARD)
        cell.data_type = "s"                       # "= REMAINING" is a label, not a formula
        p.put(6, c1, formula, c2=c2, f=font(18, bold=True), a=align(indent=1), bg=CARD)
    ws.row_dimensions[8].height = 9

    # overall progress
    ws.row_dimensions[9].height = 16
    p.put(9, x1, HERO_MARKER, c2=unit(9), f=font(10, bold=True), a=align(v="bottom"))
    p.put(9, unit(10), f'=TEXT({calc}{helper(0)}{PROGRESS_ROW},"0%")&" paid"', c2=x2, f=font(10, bold=True),
          a=align("right", v="bottom"))
    ws.row_dimensions[10].height = 16
    cref = ws.parent[CALC] if CALC in ws.parent.sheetnames else None
    paid = Reference(cref, min_col=HELPER_COL, min_row=PROGRESS_ROW)
    rest = Reference(cref, min_col=HELPER_COL + 1, min_row=PROGRESS_ROW)
    place(ws, progress_chart(paid, rest, t.accent), x1, 10, x2, 10)
    ws.row_dimensions[11].height = 10

    # donut cards
    def slot_block(top: int, first_slot: int) -> int:
        ws.row_dimensions[top].height = 18
        for r in range(top + 1, top + 6):
            ws.row_dimensions[r].height = 15
        ws.row_dimensions[top + 6].height = 17
        for s in range(SLOTS_PER_ROW):
            k = first_slot + s
            c1, c2 = unit(2 * s + 1), unit(2 * s + 2)
            colour = dd.SLOT_COLOURS[k % len(dd.SLOT_COLOURS)]
            p.box(top, c1, top + 6, c2)
            p.put(top, c1, f"={calc}{helper(0)}{DONUT_ROW + k}", c2=c2,
                  f=font(9, bold=True, colour=text_on(colour)), a=align(indent=1), bg=colour)
            d = A.debt_first + k
            p.put(top + 6, c1, f'=IF({DEBTS}!$C${d}="","Add a debt",TEXT(N({DEBTS}!$M${d}),"0%")&" paid")',
                  c2=c2, f=font(10, bold=True), a=align("center", v="top"), bg=CARD)
            values = Reference(cref, min_col=HELPER_COL + 1, max_col=HELPER_COL + 3, min_row=DONUT_ROW + k)
            labels = Reference(cref, min_col=HELPER_COL + 1, max_col=HELPER_COL + 3, min_row=DONUT_ROW - 1)
            place(ws, donut(values, labels, colour), c1, top + 1, c2, top + 5)
        return top + SLOT_ROWS

    row = slot_block(12, 0)
    ws.row_dimensions[row].height = 10
    row += 1

    # balance by month + payment log
    sec = row
    ws.row_dimensions[sec].height = 22
    left2, right1 = unit(7), unit(8)
    p.box(sec, x1, sec + 12, left2)
    p.box(sec, right1, sec + 12, x2)
    p.put(sec, x1, "Balance by month", c2=left2, f=font(10, bold=True), a=align(indent=1), bg=CARD)
    p.put(sec, right1, "Payment log: last 6 months", c2=unit(10), f=font(10, bold=True), a=align(indent=1), bg=CARD)
    p.put(sec, unit(11), "Paid", c2=x2, f=font(9, colour=MUTED), a=align("right", indent=1), bg=CARD)
    for r in range(sec + 1, sec + 13):
        ws.row_dimensions[r].height = 14
    vals = Reference(cref, min_col=HELPER_COL + 1, min_row=BAL_ROW, max_row=BAL_ROW + BAL_POINTS - 1)
    labs = Reference(cref, min_col=HELPER_COL, min_row=BAL_ROW, max_row=BAL_ROW + BAL_POINTS - 1)
    place(ws, balance_chart(vals, labs, BAL_POINTS), x1, sec + 1, left2, sec + 12)
    dates, amounts = lr("B"), lr("D")
    anchor = f"IF(COUNT({dates})=0,TODAY(),MAX({dates}))"   # the latest logged month (or this month), newest first
    for j in range(6):
        r = sec + 1 + 2 * j
        month = f"DATE(YEAR({anchor}),MONTH({anchor})-{j},1)"
        zebra = "F5F7FA" if j % 2 else CARD
        p.put(r, right1, f"={month}", c2=unit(10) + 1, r2=r + 1, f=font(10), a=align(indent=1), fmt=MONTH, bg=zebra)
        total = f'SUMIFS({amounts},{dates},">="&{month},{dates},"<"&EDATE({month},1))'
        p.put(r, unit(11), f"={money_text(total)}",
              c2=x2, r2=r + 1, f=font(10, bold=True, colour="3E6A9E"), a=align("right", indent=1), bg=zebra)
    row = sec + 13
    ws.row_dimensions[row].height = 14
    row += 1

    # the other 24 debts
    ws.row_dimensions[row].height = 24
    p.put(row, x1, HERO_CROP, c2=unit(8), f=font(12, bold=True), a=align(v="bottom"))
    p.put(row, unit(9), "In the order of your Debts list", c2=x2, f=font(9, colour=MUTED),
          a=align("right", v="bottom"))
    row += 1
    ws.row_dimensions[row].height = 8
    row += 1
    for first_slot in range(SLOTS_PER_ROW, MAX_DEBTS, SLOTS_PER_ROW):
        row = slot_block(row, first_slot)
        ws.row_dimensions[row].height = 10
        row += 1
    p_last = row
    # canvas behind everything not painted yet
    for r in range(1, p_last + 2):
        for c in range(1, last_col + 1):
            cell = ws.cell(r, c)
            if cell.fill is None or cell.fill.fill_type is None:
                cell.fill = fill(CLOUD)
    ws.sheet_view.showGridLines = False
    _print(ws, f"A1:{col(last_col)}{p_last}", landscape=False)
