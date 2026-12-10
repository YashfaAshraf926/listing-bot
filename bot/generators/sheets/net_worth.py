"""Net Worth sheet: what you own and owe, month by month, with a net worth trend chart.

Accounts are rows; the 12 months are columns. Totals, net worth per month and
the summary cards are formulas that work in Excel, Google Sheets and
LibreOffice (no array formulas).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from openpyxl.chart import Reference
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from bot.generators.sheets import WorkbookLinks
from bot.generators.xlsx_charts import SeriesSpec, area_chart, place_chart
from bot.generators.xlsx_styles import MONEY_FORMAT, CellKind, Theme
from bot.generators.xlsx_widgets import Column, SheetPainter, money_text, sheet_ref

SHEET_NAME = "Net Worth"
ASSET_ROWS = 8
LIABILITY_ROWS = 6
MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
SUBTITLE = "Track what you own and what you owe each month, and watch your net worth grow."
FIRST_MONTH_COL = 3                                   # C
LAST_MONTH_COL = FIRST_MONTH_COL + len(MONTHS) - 1    # N
_ASSET_HEADER = 10
ASSET_FIRST = _ASSET_HEADER + 1
ASSET_LAST = ASSET_FIRST + ASSET_ROWS - 1
ASSET_TOTAL = ASSET_LAST + 1
_LIABILITY_HEADING = ASSET_TOTAL + 2
_LIABILITY_HEADER = _LIABILITY_HEADING + 1
LIABILITY_FIRST = _LIABILITY_HEADER + 1
LIABILITY_LAST = LIABILITY_FIRST + LIABILITY_ROWS - 1
LIABILITY_TOTAL = LIABILITY_LAST + 1
_NET_HEADING = LIABILITY_TOTAL + 2
NET_HEADER = _NET_HEADING + 1
NET_ROW = NET_HEADER + 1
FILLED_ROW = NET_ROW + 1                              # helper: month number if the month has any balance
_CHART_HEADING = FILLED_ROW + 2
CHART_FIRST, CHART_LAST = _CHART_HEADING + 1, _CHART_HEADING + 16

BLANK_ASSETS = ("Checking account", "Savings account", "Emergency fund", "Retirement (401(k) / IRA)",
                "Investments", "Home value", "Car value", "Other")
BLANK_LIABILITIES = ("Credit card", "Car loan", "Student loan", "Mortgage", "Personal loan", "Other")


@dataclass(frozen=True)
class Account:
    name: str
    balances: tuple[float | None, ...]       # Jan..Dec; None = not filled in yet


@dataclass(frozen=True)
class NetWorthLayout:
    latest_net_worth: str


def _month_letters() -> list[str]:
    return [get_column_letter(c) for c in range(FIRST_MONTH_COL, LAST_MONTH_COL + 1)]


def build_net_worth(ws: Worksheet, theme: Theme, links: WorkbookLinks, assets: Sequence[Account] = (),
                    liabilities: Sequence[Account] = ()) -> NetWorthLayout:
    """Fill `ws` with the Net Worth tab. Sample files pass balances; blank files get account names only."""
    if len(assets) > ASSET_ROWS or len(liabilities) > LIABILITY_ROWS:
        raise ValueError(f"At most {ASSET_ROWS} assets and {LIABILITY_ROWS} liabilities fit on the sheet.")
    p = SheetPainter(ws, theme)
    brand = theme.brand
    last_col = LAST_MONTH_COL + 1
    p.paint_canvas(CHART_LAST + 2, last_col)
    widths = {"A": 3, "B": 28, get_column_letter(last_col): 3}
    widths.update({letter: 11 for letter in _month_letters()})
    p.set_widths(widths)
    p.set_heights({1: 14, 5: 14, 8: 14})
    p.title_band(2, 2, LAST_MONTH_COL, SHEET_NAME, SUBTITLE, tag=links.brand_tag)

    letters = _month_letters()
    filled = f"$C${FILLED_ROW}:${letters[-1]}${FILLED_ROW}"
    latest = f"MAX({filled})"
    first = f'IFERROR(SMALL({filled},COUNTIF({filled},0)+1),0)'
    net_range = f"$C${NET_ROW}:${letters[-1]}${NET_ROW}"
    latest_net = f"IF({latest}=0,0,INDEX({net_range},1,{latest}))"
    p.kpi_card(6, 2, 2, "Net worth (latest)", money_text(latest_net, links.currency))
    p.kpi_card(6, 3, 5, "Assets (latest)", money_text(
        f"IF({latest}=0,0,INDEX($C${ASSET_TOTAL}:${letters[-1]}${ASSET_TOTAL},1,{latest}))", links.currency))
    p.kpi_card(6, 6, 8, "Debts (latest)", money_text(
        f"IF({latest}=0,0,INDEX($C${LIABILITY_TOTAL}:${letters[-1]}${LIABILITY_TOTAL},1,{latest}))",
        links.currency))
    p.kpi_card(6, 9, 11, "Change this year", money_text(
        f"IF({latest}=0,0,{latest_net}-INDEX({net_range},1,{first}))", links.currency))
    p.kpi_card(6, 12, LAST_MONTH_COL, "Months tracked", f'=COUNTIF({filled},">0")&" of 12"')

    def table(header_row: int, label: str, rows: int, accounts: Sequence[Account], blank_names: Sequence[str]):
        columns = (Column(label, CellKind.INPUT),
                   *(Column(month, CellKind.INPUT, MONEY_FORMAT, "right") for month in MONTHS))

        def row(r: int, i: int):
            if accounts:
                account = accounts[i] if i < len(accounts) else None
                name = account.name if account else None
                values = list(account.balances) if account else [None] * 12
            else:
                name, values = (blank_names[i] if i < len(blank_names) else None), [None] * 12
            return [name, *values]

        def total(r: int, pos):
            return ["Total", *(f"=SUM({pos.range(k + 1)})" for k in range(12))]

        return p.write_table(header_row, 2, columns, rows, row, total)

    p.section_heading(_ASSET_HEADER - 1, 2, LAST_MONTH_COL, "What you own (assets)")
    assets_pos = table(_ASSET_HEADER, links.money_header("Asset"), ASSET_ROWS, assets, BLANK_ASSETS)
    p.section_heading(_LIABILITY_HEADING, 2, LAST_MONTH_COL, "What you owe (debts)")
    debts_pos = table(_LIABILITY_HEADER, links.money_header("Debt"), LIABILITY_ROWS, liabilities,
                      BLANK_LIABILITIES)
    assert (assets_pos.total_row, debts_pos.total_row) == (ASSET_TOTAL, LIABILITY_TOTAL)
    p.number_rule(f"C{ASSET_FIRST}:{letters[-1]}{ASSET_LAST}")
    p.number_rule(f"C{LIABILITY_FIRST}:{letters[-1]}{LIABILITY_LAST}")

    p.section_heading(_NET_HEADING, 2, LAST_MONTH_COL, "Net worth by month")

    def net_row(r: int, i: int):
        cells = []
        for k, letter in enumerate(letters):
            has_data = (f"COUNT({letter}{ASSET_FIRST}:{letter}{ASSET_LAST},"
                        f"{letter}{LIABILITY_FIRST}:{letter}{LIABILITY_LAST})>0")
            cells.append(f'=IF({has_data},{letter}{ASSET_TOTAL}-{letter}{LIABILITY_TOTAL},"")')
        return [links.money_header("Net worth"), *cells]

    net_columns = (Column("Month", CellKind.LABEL),
                   *(Column(month, CellKind.CALC, MONEY_FORMAT, "right") for month in MONTHS))
    net_pos = p.write_table(NET_HEADER, 2, net_columns, 1, net_row)
    assert net_pos.first_row == NET_ROW
    # Hidden helper row: the month number when that month has any balance, else 0
    # (lets the summary cards find the latest month without array formulas)
    ws.cell(row=FILLED_ROW, column=2, value="Month has balances (helper)").font = theme.font(9, colour=brand.muted)
    for k, letter in enumerate(letters):
        cell = ws[f"{letter}{FILLED_ROW}"]
        cell.value = (f"=IF(COUNT({letter}{ASSET_FIRST}:{letter}{ASSET_LAST},"
                      f"{letter}{LIABILITY_FIRST}:{letter}{LIABILITY_LAST})>0,{k + 1},0)")
        cell.font = theme.font(9, colour=brand.muted)
    ws.row_dimensions[FILLED_ROW].hidden = True

    p.section_heading(_CHART_HEADING, 2, LAST_MONTH_COL, "Net worth trend")
    categories = Reference(ws, min_col=FIRST_MONTH_COL, max_col=LAST_MONTH_COL, min_row=NET_HEADER)
    values = Reference(ws, min_col=FIRST_MONTH_COL, max_col=LAST_MONTH_COL, min_row=NET_ROW)
    chart = area_chart(theme, categories, SeriesSpec("Net worth", values, brand.primary),
                       fill_colour=brand.primary_tint)
    place_chart(ws, chart, 2, CHART_FIRST, LAST_MONTH_COL, CHART_LAST)

    p.freeze(f"C{ASSET_FIRST}")
    p.protect()
    p.print_setup(f"A1:{get_column_letter(last_col)}{CHART_LAST + 1}")
    return NetWorthLayout(latest_net_worth=sheet_ref(SHEET_NAME, f"C{NET_ROW}"))
