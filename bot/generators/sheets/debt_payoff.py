"""Debt Payoff sheet: up to 10 debts, snowball or avalanche order, and an
estimated payoff month per debt and for the whole plan.

How the estimate works (all spreadsheet formulas, no macros):
  1. Each debt gets a sort key from the chosen strategy (snowball = smallest
     balance first, avalanche = highest rate first) and a unique payoff order.
  2. The "Payoff plan" table lists debts in that order. When a debt is paid
     off, its whole monthly payment rolls onto the next debt (the classic
     snowball/avalanche method). Months use the standard loan formulas
     NPER/FV, so interest is included.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from openpyxl.worksheet.worksheet import Worksheet

from bot.generators.sheets import WorkbookLinks
from bot.generators.xlsx_styles import (
    INTEGER_FORMAT, LONG_DATE_FORMAT, MONEY_FORMAT, MONTH_YEAR_FORMAT, RATE_FORMAT, CellKind, Theme,
)
from bot.generators.xlsx_widgets import UNLOCKED, Column, SheetPainter, money_text, sheet_ref

SHEET_NAME = "Debt Payoff"
SUBTITLE = "List your debts, pick a strategy and see your debt-free date."
DEBT_ROWS = 10
SNOWBALL, AVALANCHE = "Snowball", "Avalanche"
NEVER = "Never"

STRATEGY_CELL = "C10"
START_CELL = "C11"
_DEBT_HEADER = 14
FIRST_ROW = _DEBT_HEADER + 1                # 15
LAST_ROW = FIRST_ROW + DEBT_ROWS - 1        # 24
TOTAL_ROW = LAST_ROW + 1                    # 25
WARNING_ROW = TOTAL_ROW + 1                 # 26
_PLAN_HEADER = WARNING_ROW + 3              # 29
PLAN_FIRST = _PLAN_HEADER + 1               # 30
PLAN_LAST = PLAN_FIRST + DEBT_ROWS - 1      # 39
KEY_COLUMN = "K"                            # hidden helper column with sort keys


@dataclass(frozen=True)
class Debt:
    name: str
    balance: float
    rate: float            # APR as a fraction, e.g. 0.219
    minimum: float
    extra: float = 0.0


@dataclass(frozen=True)
class DebtLayout:
    total_balance: str      # numeric
    monthly_payment: str    # numeric
    debt_free_text: str     # text, e.g. "Aug 2028"
    strategy: str           # text


def build_debt_payoff(ws: Worksheet, theme: Theme, links: WorkbookLinks, debts: Sequence[Debt] = (),
                      *, strategy: str = SNOWBALL) -> DebtLayout:
    """Fill `ws` with the Debt Payoff tab. `debts` pre-fills rows (sample file)."""
    if len(debts) > DEBT_ROWS:
        raise ValueError(f"At most {DEBT_ROWS} debts fit on the sheet, got {len(debts)}")
    if strategy not in (SNOWBALL, AVALANCHE):
        raise ValueError(f"Unknown strategy '{strategy}'")
    p = SheetPainter(ws, theme)
    brand = theme.brand
    last_row = PLAN_LAST + 2
    p.paint_canvas(last_row, 10)
    p.set_widths({"A": 3, "B": 24, "C": 15, "D": 11, "E": 15, "F": 15, "G": 15, "H": 15, "I": 15,
                  "J": 3, KEY_COLUMN: 12})
    ws.column_dimensions[KEY_COLUMN].hidden = True
    p.set_heights({1: 14, 5: 14, 8: 14, 12: 12, WARNING_ROW + 1: 8})
    p.title_band(2, 2, 9, "Debt Payoff Planner", SUBTITLE, tag=links.brand_tag)

    strategy_ref = f"${STRATEGY_CELL[0]}${STRATEGY_CELL[1:]}"
    start_ref = f"${START_CELL[0]}${START_CELL[1:]}"
    plan_months = f"$H${PLAN_FIRST}:$H${PLAN_LAST}"
    plan_dates = f"$I${PLAN_FIRST}:$I${PLAN_LAST}"
    debt_free = (f'=IF(COUNTIF({plan_months},"{NEVER}")>0,"Check payments",'
                 f'IF(COUNT({plan_dates})=0,"-",TEXT(MAX({plan_dates}),"mmm yyyy")))')

    p.kpi_card(6, 2, 3, "Total debt", money_text(f"$C${TOTAL_ROW}", links.currency))
    p.kpi_card(6, 4, 5, "Paying per month", money_text(f"$G${TOTAL_ROW}", links.currency))
    p.kpi_card(6, 6, 7, "Debt-free by", debt_free)
    p.kpi_card(6, 8, 9, "Strategy", f"={strategy_ref}")

    # Settings: strategy dropdown + plan start month
    p.section_heading(9, 2, 9, "Your plan")
    settings = ((10, "Payoff strategy", strategy, None),
                (11, "Plan starts", f"=DATE({links.year},1,1)", LONG_DATE_FORMAT))
    for row, label, value, number_format in settings:
        p.text_block(row, 2, 2, label, bold=True, height=22)
        cell = ws.cell(row=row, column=3, value=value)
        cell.fill = theme.fill(brand.input_fill)
        cell.font = theme.font(10, bold=True, colour=brand.primary)
        cell.alignment = theme.align("center")
        cell.border = theme.cell_border(CellKind.INPUT)
        cell.protection = UNLOCKED
        if number_format:
            cell.number_format = number_format
    p.text_block(10, 4, 9, (f'=IF({strategy_ref}="{AVALANCHE}","Avalanche: highest interest rate first. '
                            f'Saves the most interest.","Snowball: smallest balance first. '
                            f'Quick wins keep you motivated.")'), size=9, colour=brand.muted)
    p.text_block(11, 4, 9, "The month you start this plan. Balances below are as of this date.",
                 size=9, colour=brand.muted)
    p.dropdown(STRATEGY_CELL, f'"{SNOWBALL},{AVALANCHE}"', title="Strategy",
               message=f"Please choose {SNOWBALL} or {AVALANCHE}.")
    p.date_rule(START_CELL)

    # Debts (input) table
    p.section_heading(_DEBT_HEADER - 1, 2, 9, "Your debts")
    columns = (
        Column("Debt", CellKind.INPUT),
        Column(links.money_header("Balance"), CellKind.INPUT, MONEY_FORMAT, "right"),
        Column("APR", CellKind.INPUT, RATE_FORMAT, "right"),
        Column(links.money_header("Minimum"), CellKind.INPUT, MONEY_FORMAT, "right"),
        Column(links.money_header("Extra"), CellKind.INPUT, MONEY_FORMAT, "right"),
        Column(links.money_header("Monthly"), CellKind.CALC, MONEY_FORMAT, "right"),
        Column("Order", CellKind.CALC, INTEGER_FORMAT, "center"),
        Column("Paid Off", CellKind.CALC, MONTH_YEAR_FORMAT, "right"),
    )
    keys = f"${KEY_COLUMN}${FIRST_ROW}:${KEY_COLUMN}${LAST_ROW}"

    def debt_row(r: int, i: int):
        debt = debts[i] if i < len(debts) else None
        inactive = f'OR($B{r}="",N($C{r})<=0)'
        # Hidden sort key: unique per row; inactive rows sort last
        key = ws[f"{KEY_COLUMN}{r}"]
        key.value = (f'=IF({inactive},1E+9+ROW(),IF({strategy_ref}="{AVALANCHE}",'
                     f'-N($D{r}),N($C{r}))+ROW()/1E+7)')
        key.font = theme.font(9, colour=brand.muted)
        return [
            debt.name if debt else None,
            debt.balance if debt else None,
            debt.rate if debt else None,
            debt.minimum if debt else None,
            (debt.extra or None) if debt else None,
            f"=N($E{r})+N($F{r})",
            f'=IF({inactive},"",COUNTIF({keys},"<"&${KEY_COLUMN}{r})+1)',
            f'=IF($H{r}="","",INDEX({plan_dates},$H{r}))',
        ]

    def total_row(r: int, pos):
        return ["Total", f"=SUM({pos.range(1)})", "", f"=SUM({pos.range(3)})", f"=SUM({pos.range(4)})",
                f"=SUM({pos.range(5)})", "", f'=IF(COUNT({plan_dates})=0,"",MAX({plan_dates}))']

    pos = p.write_table(_DEBT_HEADER, 2, columns, DEBT_ROWS, debt_row, total_row)
    assert (pos.first_row, pos.total_row) == (FIRST_ROW, TOTAL_ROW)
    p.number_rule(f"C{FIRST_ROW}:C{LAST_ROW}")
    p.number_rule(f"D{FIRST_ROW}:D{LAST_ROW}", maximum=1,
                  message="Enter the interest rate as a percentage, e.g. 19.9%.")
    p.number_rule(f"E{FIRST_ROW}:F{LAST_ROW}")
    p.text_block(WARNING_ROW, 2, 9,
                 (f'=IF(COUNTIF({plan_months},"{NEVER}")>0,"A monthly payment is lower than its interest, '
                  f'so that debt never clears. Raise the minimum or add an extra payment.","")'),
                 size=9, italic=True, colour=brand.negative, height=18)

    # Payoff plan in strategy order, with payments rolling over
    p.section_heading(_PLAN_HEADER - 1, 2, 9, "Payoff plan (in strategy order)")
    plan_columns = (
        Column("Order", CellKind.LABEL, INTEGER_FORMAT, "center"),
        Column("Debt", CellKind.CALC),
        Column(links.money_header("Balance"), CellKind.CALC, MONEY_FORMAT, "right"),
        Column("APR", CellKind.CALC, RATE_FORMAT, "right"),
        Column(links.money_header("Own Payment"), CellKind.CALC, MONEY_FORMAT, "right"),
        Column(links.money_header("Rolled Over"), CellKind.CALC, MONEY_FORMAT, "right"),
        Column("Months", CellKind.CALC, INTEGER_FORMAT, "right"),
        Column("Paid Off", CellKind.CALC, MONTH_YEAR_FORMAT, "right"),
    )
    orders = f"$H${FIRST_ROW}:$H${LAST_ROW}"

    def lookup(source_col: str, r: int, k: int) -> str:
        return f'=IF($C{r}="","",INDEX(${source_col}${FIRST_ROW}:${source_col}${LAST_ROW},MATCH({k},{orders},0)))'

    def plan_row(r: int, i: int):
        k = i + 1
        bal, rate, pay, rolled = f"N($D{r})", f"N($E{r})/12", f"N($F{r})", f"N($G{r})"
        alone = f'IF({pay}<={bal}*{rate},"{NEVER}",ROUNDUP(NPER({rate},-{pay},{bal}),0))'
        if k == 1:
            rolled_formula = f'=IF($C{r}="","",0)'
            months = f'=IF($C{r}="","",{alone})'
        else:
            prev = r - 1
            rolled_formula = f'=IF($C{r}="","",IF(ISNUMBER($H{prev}),N($G{prev})+N($F{prev}),0))'
            start = f"IF(ISNUMBER($H{prev}),$H{prev},0)"
            left = f"MAX(0,-FV({rate},{start},-{pay},{bal}))"     # balance when rollover begins
            months = (f'=IF($C{r}="","",IF(OR({start}=0,{left}=0),{alone},'
                      f'IF({pay}+{rolled}<={left}*{rate},"{NEVER}",'
                      f'{start}+ROUNDUP(NPER({rate},-({pay}+{rolled}),{left}),0))))')
        return [
            k,
            f'=IFERROR(INDEX($B${FIRST_ROW}:$B${LAST_ROW},MATCH({k},{orders},0)),"")',
            lookup("C", r, k), lookup("D", r, k), lookup("G", r, k),
            rolled_formula, months,
            f'=IF(ISNUMBER($H{r}),EDATE({start_ref},MAX(0,$H{r}-1)),IF($H{r}="{NEVER}","{NEVER}",""))',
        ]

    plan = p.write_table(_PLAN_HEADER, 2, plan_columns, DEBT_ROWS, plan_row)
    assert (plan.first_row, plan.last_row) == (PLAN_FIRST, PLAN_LAST)
    p.highlight_text(f"H{PLAN_FIRST}:I{PLAN_LAST}", NEVER, brand.negative)

    p.freeze("A6")
    p.protect()
    p.print_setup(f"A1:J{last_row}")
    return DebtLayout(
        total_balance=sheet_ref(SHEET_NAME, f"C{TOTAL_ROW}"),
        monthly_payment=sheet_ref(SHEET_NAME, f"G{TOTAL_ROW}"),
        debt_free_text=sheet_ref(SHEET_NAME, "F7"),
        strategy=sheet_ref(SHEET_NAME, STRATEGY_CELL),
    )
