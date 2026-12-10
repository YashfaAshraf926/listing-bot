"""Bill Tracker sheet: monthly bills with due day and amount, a paid tick for
each month (Jan-Dec), and paid / still-to-pay totals.

Ticks are a one-item dropdown (the ✓ mark) rather than native checkboxes,
because xlsx checkboxes do not carry over between Excel, Google Sheets and
LibreOffice; a dropdown works the same in all three.
"""
from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from typing import Sequence

from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from bot.generators.sheets import WorkbookLinks
from bot.generators.xlsx_styles import INTEGER_FORMAT, MONEY_FORMAT, MONEY_WHOLE_FORMAT, CellKind, Theme
from bot.generators.xlsx_widgets import Column, SheetPainter, money_text, percent_text, sheet_ref

SHEET_NAME = "Bill Tracker"
SUBTITLE = "Tick each bill as you pay it. Monthly and yearly totals update for you."
BILL_ROWS = 15
PAID_MARK = "✓"          # ✓
_HEADER_ROW = 10
FIRST_ROW = _HEADER_ROW + 1                 # 11
LAST_ROW = FIRST_ROW + BILL_ROWS - 1        # 25
PAID_ROW = LAST_ROW + 1                     # 26
UNPAID_ROW = PAID_ROW + 1                   # 27
FIRST_MONTH_COL = 5                         # E (January) .. P (December)
MONTH_LETTERS = tuple(get_column_letter(FIRST_MONTH_COL + m) for m in range(12))


@dataclass(frozen=True)
class Bill:
    name: str
    due_day: int
    amount: float
    paid_months: frozenset[int] = field(default_factory=frozenset)   # 1..12


@dataclass(frozen=True)
class BillLayout:
    paid_this_year: str      # numeric
    still_to_pay: str        # numeric
    paid_share: str          # fraction 0..1 (by amount)


def build_bill_tracker(ws: Worksheet, theme: Theme, links: WorkbookLinks,
                       bills: Sequence[Bill] = ()) -> BillLayout:
    """Fill `ws` with the Bill Tracker tab. `bills` pre-fills rows (sample file)."""
    if len(bills) > BILL_ROWS:
        raise ValueError(f"At most {BILL_ROWS} bills fit on the sheet, got {len(bills)}")
    p = SheetPainter(ws, theme)
    brand = theme.brand
    last_col = FIRST_MONTH_COL + 12 + 1           # after the 12 months: Paid (count), Paid ($)
    p.paint_canvas(UNPAID_ROW + 2, last_col + 1)
    widths = {"A": 3, "B": 24, "C": 9, "D": 13}
    widths.update({letter: 6.5 for letter in MONTH_LETTERS})
    widths.update({get_column_letter(last_col - 1): 9, get_column_letter(last_col): 15,
                   get_column_letter(last_col + 1): 3})
    p.set_widths(widths)
    p.set_heights({1: 14, 5: 14, 8: 14})
    p.title_band(2, 2, last_col, SHEET_NAME, SUBTITLE, tag=links.brand_tag)

    paid_col = get_column_letter(last_col)
    amounts = f"$D${FIRST_ROW}:$D${LAST_ROW}"
    year_due = f"SUM({amounts})*12"
    paid_total = f"${paid_col}${PAID_ROW}"
    p.kpi_card(6, 2, 4, "Bills per month", money_text(f"SUM({amounts})", links.currency))
    p.kpi_card(6, 5, 9, "Paid this year", money_text(paid_total, links.currency))
    p.kpi_card(6, 10, 14, "Still to pay", money_text(f"${paid_col}${UNPAID_ROW}", links.currency))
    p.kpi_card(6, 15, last_col, "Paid so far", percent_text(f"IF({year_due}=0,0,{paid_total}/({year_due}))"))

    p.section_heading(9, 2, last_col, "Monthly bills")
    columns = (
        Column("Bill", CellKind.INPUT),
        Column("Due Day", CellKind.INPUT, INTEGER_FORMAT, "center"),
        Column(links.money_header("Amount"), CellKind.INPUT, MONEY_FORMAT, "right"),
        # Money format applies to the totals rows; ticks are text and unaffected
        *(Column(calendar.month_abbr[m], CellKind.INPUT, MONEY_WHOLE_FORMAT, "center") for m in range(1, 13)),
        Column("Paid", CellKind.CALC, '0"/12";0"/12";"-"', "center"),
        Column(links.money_header("Paid"), CellKind.CALC, MONEY_FORMAT, "right"),
    )
    if 2 + len(columns) - 1 != last_col:      # table starts in column B
        raise AssertionError("Bill Tracker column layout is inconsistent")
    first_month, last_month = MONTH_LETTERS[0], MONTH_LETTERS[-1]

    def bill_row(r: int, i: int):
        bill = bills[i] if i < len(bills) else None
        ticks = [PAID_MARK if bill and m in bill.paid_months else None for m in range(1, 13)]
        months = f"${first_month}{r}:${last_month}{r}"
        return [
            bill.name if bill else None,
            bill.due_day if bill else None,
            bill.amount if bill else None,
            *ticks,
            f'=IF($B{r}="",0,COUNTIF({months},"{PAID_MARK}"))',
            f'=N($D{r})*COUNTIF({months},"{PAID_MARK}")',
        ]

    pos = p.write_table(_HEADER_ROW, 2, columns, BILL_ROWS, bill_row,
                        lambda r, t: _paid_row(t))
    assert (pos.first_row, pos.total_row) == (FIRST_ROW, PAID_ROW)
    unpaid = ["Still to pay", "", "",
              *(f"=SUM({amounts})-{m}{PAID_ROW}" for m in MONTH_LETTERS),
              "", f"={year_due}-{paid_total}"]
    p.write_summary_row(UNPAID_ROW, 2, columns, unpaid)

    ticks_range = f"{first_month}{FIRST_ROW}:{last_month}{LAST_ROW}"
    p.dropdown(ticks_range, f'"{PAID_MARK}"', title="Paid",
               message=f"Choose {PAID_MARK} from the list to mark this bill as paid (or clear the cell).")
    p.highlight_text(ticks_range, PAID_MARK, brand.positive, fill=brand.primary_tint)
    p.number_rule(f"C{FIRST_ROW}:C{LAST_ROW}", minimum=1, maximum=31, whole=True,
                  message="Enter the day of the month the bill is due (1-31).")
    p.number_rule(f"D{FIRST_ROW}:D{LAST_ROW}")

    p.freeze(f"A{FIRST_ROW}")
    p.protect()
    p.print_setup(f"A1:{get_column_letter(last_col + 1)}{UNPAID_ROW + 1}")
    paid = sheet_ref(SHEET_NAME, f"{paid_col}{PAID_ROW}")
    still = sheet_ref(SHEET_NAME, f"{paid_col}{UNPAID_ROW}")
    return BillLayout(paid_this_year=paid, still_to_pay=still,
                      paid_share=f"IF(({paid}+{still})=0,0,{paid}/({paid}+{still}))")


def _paid_row(position) -> list[str]:
    amounts = f"$D${FIRST_ROW}:$D${LAST_ROW}"
    paid_per_month = [f'=SUMIF({m}{FIRST_ROW}:{m}{LAST_ROW},"{PAID_MARK}",{amounts})' for m in MONTH_LETTERS]
    return ["Paid", "", "", *paid_per_month, "", f"=SUM({position.range(16)})"]
