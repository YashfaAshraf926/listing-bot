"""Savings Challenge Tracker (xlsx, opened in Google Sheets or Excel): color-in challenges + a live dashboard.

Every challenge tab is a grid of amount rows, each with a tick row under it. Choosing ✓ in the tick cell
under an amount colors that amount in (conditional formatting) and adds it to the tab's total (SUMIF per
row); the Dashboard sums every tab, draws the progress bars and two charts. "My Challenge" takes the
buyer's own amounts. Amounts come from savings_content, so they match the printable pages.

Formulas use only functions that behave the same in Google Sheets, Excel and LibreOffice (SUMIF, COUNTIF,
COUNTA, REPT, IFERROR, MIN, MAX, ROUND), and the build recalculates the file to prove zero errors.
"""
from __future__ import annotations

from bot.config import brand_name

import logging
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, DoughnutChart, Reference
from openpyxl.chart.label import DataLabelList
from openpyxl.chart.series import DataPoint
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from bot.generators.products import savings_content as sc
from bot.generators.xlsx_gen import GeneratorError
from bot.generators.xlsx_cache import recalc_and_cache
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

TICK = "✓"
SERIF, SANS = "Playfair Display", "Jost"
MONEY = '"$"#,##0'
MONEY_C = '"$"#,##0.00'
FIRST_COL = 2                       # column B: grids start here
HEAD_ROWS = 9                       # rows above every grid

# (tab name, challenge key, columns per grid row)
TABS = (("100 Envelope", "env100", 10), ("52 Week", "week52", 13), ("365 Day Penny", "day365", 15),
        ("$1,000", "save1k", 10), ("$5,000", "save5k", 10), ("$10,000", "save10k", 10),
        ("Emergency Fund", "emergency", 10), ("Vacation Fund", "vacation", 10), ("Christmas Fund", "christmas", 8),
        ("House Down Payment", "house", 10), ("Debt Payoff", "debt", 10))
CUSTOM_TAB, CUSTOM_CELLS, CUSTOM_COLS = "My Challenge", 60, 10
CUSTOM_SAMPLE = tuple(c * 100 for c in (20, 25, 30, 40, 50) * 12)

fill = lambda hex_: PatternFill("solid", start_color=hex_, end_color=hex_)          # noqa: E731
thin = Side(style="thin", color=sc.SAGE_LINE)
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
CENTER = Alignment(horizontal="center", vertical="center")
LEFT = Alignment(horizontal="left", vertical="center", indent=1)


def tab_ref(name: str) -> str:
    return "'" + name.replace("'", "''") + "'"


class _Tab:
    """One challenge tab: where its grid is and which cells hold its totals."""

    def __init__(self, name: str, amounts: tuple[int, ...], cols: int, title: str, in_cents: bool = False):
        self.name, self.amounts, self.cols, self.title, self.in_cents = name, amounts, cols, title, in_cents
        self.rows = -(-len(amounts) // cols)

    @property
    def helper_col(self) -> int:
        return FIRST_COL + self.cols + 1          # one empty column, then the per-row totals (hidden)

    def amount_row(self, r: int) -> int:
        return HEAD_ROWS + 1 + 2 * r

    @property
    def saved(self) -> str:
        return f"{tab_ref(self.name)}!$C$5"

    @property
    def goal(self) -> str:
        return f"{tab_ref(self.name)}!$C$4"

    @property
    def done(self) -> str:
        return f"{tab_ref(self.name)}!$G$4"

    @property
    def cells(self) -> str:
        return f"{tab_ref(self.name)}!$G$5"


def _style_title(ws, title: str, subtitle: str, width_cols: int) -> None:
    ws.sheet_view.showGridLines = False
    ws.row_dimensions[1].height = 10
    ws.row_dimensions[2].height = 34
    ws["B2"] = title
    ws["B2"].font = Font(name=SERIF, size=20, bold=True, color=sc.SAGE_DEEP)
    ws["B3"] = subtitle
    ws["B3"].font = Font(name=SANS, size=10, color=sc.MUTED)
    for c in range(2, 2 + width_cols):
        ws.cell(row=3, column=c).border = Border(bottom=Side(style="medium", color=sc.GOLD))


def _label(ws, ref: str, text: str) -> None:
    ws[ref] = text
    ws[ref].font = Font(name=SANS, size=9, bold=True, color=sc.MUTED)
    ws[ref].alignment = Alignment(vertical="center")


def _value(ws, ref: str, value, fmt: str = MONEY, big: bool = True) -> None:
    ws[ref] = value
    ws[ref].font = Font(name=SERIF if big else SANS, size=14 if big else 10, bold=True, color=sc.SAGE_DEEP)
    ws[ref].number_format = fmt
    ws[ref].alignment = Alignment(horizontal="left", vertical="center")


def _challenge_tab(wb: Workbook, tab: _Tab, ticks: set[int], blurb: str, editable: bool) -> None:
    ws = wb.create_sheet(tab.name)
    ws.sheet_properties.tabColor = sc.SAGE
    _style_title(ws, tab.title, blurb, tab.cols)
    fmt = '0"¢"' if tab.in_cents else MONEY
    money_fmt = MONEY_C if tab.in_cents or any(a % 100 for a in tab.amounts) else MONEY
    hc = tab.helper_col
    hl = get_column_letter(hc)
    first, last = tab.amount_row(0), tab.amount_row(tab.rows - 1)
    _label(ws, "B4", "GOAL")
    _label(ws, "B5", "SAVED")
    _label(ws, "B6", "LEFT")
    _label(ws, "E4", "COLORED IN")
    _label(ws, "E5", "AMOUNTS")
    _label(ws, "E6", "PROGRESS")
    lo, hi = get_column_letter(FIRST_COL), get_column_letter(FIRST_COL + tab.cols - 1)
    if editable:                                 # the buyer's own amounts: the goal follows them
        goal = f"=SUM({get_column_letter(hc + 1)}{first}:{get_column_letter(hc + 1)}{last})"
    else:                                        # tick rows hold text, which SUM skips
        goal = f"=SUM({lo}{first}:{hi}{last + 1})" + ("/100" if tab.in_cents else "")
    _value(ws, "C4", goal, money_fmt)
    _value(ws, "C5", f"=SUM({hl}{first}:{hl}{last})", money_fmt)
    _value(ws, "C6", "=MAX(0,C4-C5)", money_fmt)
    _value(ws, "G4", f'=COUNTIF({lo}{first + 1}:{hi}{last + 1},"{TICK}")', "0", big=False)
    _value(ws, "G5", f"=COUNT({lo}{first}:{hi}{last + 1})" if not editable else len(tab.amounts), "0", big=False)
    ws["G6"] = '=IFERROR(REPT("█",ROUND(MIN(1,C5/C4)*20,0))&REPT("░",20-ROUND(MIN(1,C5/C4)*20,0))&"  "&TEXT(MIN(1,C5/C4),"0%"),"")'
    ws["G6"].font = Font(name=SANS, size=10, color=sc.SAGE)
    for r in (4, 5, 6):
        ws.row_dimensions[r].height = 22
    ws["B8"] = f"Choose {TICK} in the small box under an amount when you save it: the amount colors in." + (
        " Type your own amounts in the white boxes." if editable else "")
    ws["B8"].font = Font(name=SANS, size=9, italic=True, color=sc.MUTED)

    dv = DataValidation(type="list", formula1=f'"{TICK}"', allow_blank=True, showErrorMessage=True,
                        errorTitle="Tick box", error=f"Choose {TICK} from the list, or leave it empty.")
    ws.add_data_validation(dv)
    for r in range(tab.rows):
        ar = tab.amount_row(r)
        ws.row_dimensions[ar].height = 26
        ws.row_dimensions[ar + 1].height = 15
        for c in range(tab.cols):
            k = r * tab.cols + c
            if k >= len(tab.amounts):
                break
            col = FIRST_COL + c
            a = ws.cell(row=ar, column=col, value=(tab.amounts[k] if tab.in_cents else tab.amounts[k] / 100)
                        if (tab.amounts[k] or not editable) else None)
            a.number_format = fmt if tab.in_cents else money_fmt
            a.font = Font(name=SANS, size=10, bold=True, color=sc.SAGE_DEEP)
            a.alignment = CENTER
            a.border = BOX
            a.fill = fill("FFFFFF")
            t = ws.cell(row=ar + 1, column=col, value=TICK if k in ticks else None)
            t.font = Font(name=SANS, size=8, color=sc.SAGE_DEEP)
            t.alignment = CENTER
            t.fill = fill(sc.SAGE_TINT)
            dv.add(t.coordinate)
        scale = "/100" if tab.in_cents else ""
        ws.cell(row=ar, column=hc, value=f'=SUMIF({lo}{ar + 1}:{hi}{ar + 1},"{TICK}",{lo}{ar}:{hi}{ar}){scale}')
        if editable:
            ws.cell(row=ar, column=hc + 1, value=f"=SUM({lo}{ar}:{hi}{ar})")
    ws.column_dimensions[get_column_letter(hc)].hidden = True
    ws.column_dimensions[get_column_letter(hc + 1)].hidden = True
    grid, top_left, below = f"{lo}{first}:{hi}{last}", f"{lo}{first}", f"{lo}{first + 1}"
    # an amount row colors in when the cell under it holds the tick (relative formula, applied to every cell)
    rule = FormulaRule(formula=[f'AND(ISNUMBER({top_left}),{below}="{TICK}")'],
                       fill=fill(sc.SAGE_DEEP), font=Font(color="FFFFFF", bold=True))
    ws.conditional_formatting.add(grid, rule)
    ws.column_dimensions["A"].width = 3
    width = 11 if tab.cols <= 10 else 9
    for c in range(tab.cols):
        ws.column_dimensions[get_column_letter(FIRST_COL + c)].width = width
    ws.freeze_panes = f"A{HEAD_ROWS}"


def _dashboard(wb: Workbook, tabs: list[_Tab]) -> None:
    ws = wb.create_sheet("Dashboard", 1)
    ws.sheet_properties.tabColor = sc.GOLD
    _style_title(ws, "Savings Dashboard", "Every challenge in one place. It updates as you tick amounts.", 8)
    ws.column_dimensions["A"].width = 3
    for col, w in zip("BCDEFGH", (31, 14, 14, 14, 9, 30, 12)):
        ws.column_dimensions[col].width = w
    # summary cards
    first, last = 10, 9 + len(tabs)
    cards = (("B", "B", "TOTAL SAVED", f"=SUM(D{first}:D{last})"), ("C", "E", "TOTAL GOAL", f"=SUM(C{first}:C{last})"),
             ("G", "H", "OVERALL", f'=IFERROR(SUM(D{first}:D{last})/SUM(C{first}:C{last}),0)'))
    for col, end, label, formula in cards:
        _label(ws, f"{col}5", label)
        _value(ws, f"{col}6", formula, "0%" if label == "OVERALL" else MONEY)
        if end != col:
            ws.merge_cells(f"{col}5:{end}5")
            ws.merge_cells(f"{col}6:{end}6")
        for r in (5, 6):
            ws[f"{col}{r}"].fill = fill(sc.SAGE_TINT)
    ws.row_dimensions[6].height = 30
    headers = ("Challenge", "Goal", "Saved", "Left", "Done", "Progress", "Amounts")
    for i, h in enumerate(headers):
        cell = ws.cell(row=9, column=2 + i, value=h)
        cell.font = Font(name=SANS, size=9, bold=True, color="FFFFFF")
        cell.fill = fill(sc.SAGE_DEEP)
        cell.alignment = CENTER if i else LEFT
    for i, tab in enumerate(tabs):
        r = first + i
        ws.row_dimensions[r].height = 21
        name = ws.cell(row=r, column=2, value=tab.title)
        name.hyperlink = f"#{tab_ref(tab.name)}!A1"
        name.font = Font(name=SANS, size=10, color=sc.SAGE_DEEP, underline="single")
        name.alignment = LEFT
        ws.cell(row=r, column=3, value=f"={tab.goal}")
        ws.cell(row=r, column=4, value=f"={tab.saved}")
        ws.cell(row=r, column=5, value=f"=MAX(0,C{r}-D{r})")
        ws.cell(row=r, column=6, value=f"=IFERROR(MIN(1,D{r}/C{r}),0)")
        ws.cell(row=r, column=7, value=f'=REPT("█",ROUND(F{r}*20,0))&REPT("░",20-ROUND(F{r}*20,0))')
        ws.cell(row=r, column=8, value=f'={tab.done}&" of "&{tab.cells}')
        for c in range(2, 9):
            cell = ws.cell(row=r, column=c)
            cell.border = Border(bottom=thin)
            if c > 2:
                cell.font = Font(name=SANS, size=10, color=sc.SAGE if c == 7 else sc.INK)
                cell.alignment = CENTER
            if c in (3, 4, 5):
                cell.number_format = MONEY_C
            if i % 2:
                cell.fill = fill("F7F9F6")
        ws.cell(row=r, column=6).number_format = "0%"
    total = last + 1
    ws.cell(row=total, column=2, value="Total").font = Font(name=SANS, size=10, bold=True, color=sc.SAGE_DEEP)
    for c, f in ((3, f"=SUM(C{first}:C{last})"), (4, f"=SUM(D{first}:D{last})"), (5, f"=SUM(E{first}:E{last})")):
        cell = ws.cell(row=total, column=c, value=f)
        cell.number_format = MONEY_C
        cell.font = Font(name=SANS, size=10, bold=True, color=sc.SAGE_DEEP)
        cell.alignment = CENTER
        cell.border = Border(top=Side(style="medium", color=sc.GOLD))
    ws.cell(row=total, column=2).border = Border(top=Side(style="medium", color=sc.GOLD))
    # charts: saved vs left per challenge, and the overall split
    bar = BarChart()
    bar.type, bar.grouping, bar.overlap = "bar", "stacked", 100
    bar.title = "Saved and left, per challenge"
    bar.add_data(Reference(ws, min_col=4, max_col=5, min_row=9, max_row=last), titles_from_data=True)
    bar.set_categories(Reference(ws, min_col=2, min_row=first, max_row=last))
    bar.series[0].graphicalProperties.solidFill = sc.SAGE_DEEP
    bar.series[1].graphicalProperties.solidFill = "D9E3D8"
    bar.y_axis.numFmt = MONEY
    bar.x_axis.scaling.orientation = "maxMin"
    bar.height, bar.width = 9.5, 17
    bar.legend.position = "b"
    ws.add_chart(bar, f"B{total + 3}")
    pie = DoughnutChart()
    pie.title = "All challenges"
    pie.add_data(Reference(ws, min_col=4, max_col=5, min_row=total, max_row=total), from_rows=True)
    pie.set_categories(Reference(ws, min_col=4, max_col=5, min_row=9, max_row=9))
    pie.series[0].data_points = []
    for idx, color in enumerate((sc.SAGE_DEEP, "D9E3D8")):
        pt = DataPoint(idx=idx)
        pt.graphicalProperties.solidFill = color
        pie.series[0].data_points.append(pt)
    pie.dataLabels = DataLabelList()
    pie.dataLabels.showPercent = True
    pie.dataLabels.showVal = pie.dataLabels.showSerName = pie.dataLabels.showCatName = False
    pie.dataLabels.showLegendKey = False
    pie.height, pie.width = 9.5, 9
    pie.legend.position = "b"
    ws.add_chart(pie, f"G{total + 3}")
    ws.freeze_panes = "A4"


def _start_here(wb: Workbook, tabs: list[_Tab]) -> None:
    ws = wb.active
    ws.title = "Start Here"
    ws.sheet_properties.tabColor = sc.SAGE_DEEP
    _style_title(ws, "Savings Challenge Tracker", "Color in your savings: in Google Sheets or Excel.", 3)
    ws.column_dimensions["A"].width = 3
    ws.column_dimensions["B"].width = 6
    ws.column_dimensions["C"].width = 100
    steps = (("1", "In Google Sheets: File > Make a copy (your copy is private and fully editable)."),
             ("2", f"Open a challenge tab. Under each amount there is a small box: choose {TICK} when you save it."),
             ("3", "The amount colors in and the tab's Saved, Left and progress bar update."),
             ("4", "The Dashboard adds up every challenge and shows your overall progress and charts."),
             ("5", "My Challenge: type your own 60 amounts in the white boxes and tick them the same way."),
             ("6", f"Made a mistake? Select the {TICK} box and press Delete."))
    for i, (n, text) in enumerate(steps):
        r = 5 + i * 2
        ws.row_dimensions[r].height = 26
        ws.cell(row=r, column=2, value=n).font = Font(name=SERIF, size=14, bold=True, color="FFFFFF")
        ws.cell(row=r, column=2).fill = fill(sc.SAGE_DEEP)
        ws.cell(row=r, column=2).alignment = CENTER
        ws.cell(row=r, column=3, value=text).font = Font(name=SANS, size=11, color=sc.INK)
        ws.cell(row=r, column=3).alignment = LEFT
    r = 5 + len(steps) * 2 + 1
    ws.cell(row=r, column=2, value="Your challenges").font = Font(name=SERIF, size=13, bold=True, color=sc.SAGE_DEEP)
    for i, tab in enumerate(tabs):
        cell = ws.cell(row=r + 1 + i, column=3, value=f"{tab.title}  ·  goal {sc.money(sum(tab.amounts), short=False)}"
                       if tab.name != CUSTOM_TAB else f"{tab.title}  ·  your own amounts")
        cell.hyperlink = f"#{tab_ref(tab.name)}!A1"
        cell.font = Font(name=SANS, size=10, color=sc.SAGE_DEEP, underline="single")
    ws.cell(row=r + 2 + len(tabs), column=3,
            value="The printable pages (US Letter, A4, A5) are in your Etsy download.").font = Font(
        name=SANS, size=9, italic=True, color=sc.MUTED)


def tabs() -> list[_Tab]:
    out = []
    for name, key, cols in TABS:
        c = sc.BY_KEY[key]
        out.append(_Tab(name, c.amounts, cols, c.title, c.in_cents))
    return out


def build(out: Path, *, sample: bool, office_app: LibreOffice | None = None) -> Path:
    """Write the tracker (Blank: no ticks; Sample: the same 40% colored in as the printable Sample)."""
    wb = Workbook()
    all_tabs = tabs()
    custom = _Tab(CUSTOM_TAB, CUSTOM_SAMPLE if sample else (0,) * CUSTOM_CELLS, CUSTOM_COLS, "My Challenge")
    _start_here(wb, all_tabs + [custom])
    for tab, (_name, key, _cols) in zip(all_tabs, TABS):
        c = sc.BY_KEY[key]
        _challenge_tab(wb, tab, sc.sample_done(c) if sample else set(), c.blurb, editable=False)
    _challenge_tab(wb, custom, set(range(0, CUSTOM_CELLS, 3)) if sample else set(),
                   "Your own amounts: type them in the white boxes.", editable=True)
    _dashboard(wb, all_tabs + [custom])
    wb.properties.title = "Savings Challenge Tracker"
    wb.properties.creator = brand_name()
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    if office_app is not None:
        errors = recalc_and_cache(out, office_app)
        if errors:
            raise GeneratorError(f"{out.name}: {len(errors)} formula errors, first: {errors[0]}")
    log.info("Built %s", out.name)
    return out
