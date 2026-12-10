"""Savings Goals sheet: up to 8 goals with progress bars and the monthly
amount needed to hit each target date."""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import Sequence

from openpyxl.worksheet.worksheet import Worksheet

from bot.generators.sheets import WorkbookLinks
from bot.generators.xlsx_styles import (
    INTEGER_FORMAT, LONG_DATE_FORMAT, MONEY_FORMAT, PERCENT_FORMAT, CellKind, Theme,
)
from bot.generators.xlsx_widgets import Column, SheetPainter, money_text, percent_text, progress_bar, sheet_ref

SHEET_NAME = "Savings Goals"
GOAL_ROWS = 8
SUBTITLE = f"Set up to {GOAL_ROWS} goals and see exactly how much to put aside each month."
_HEADER_ROW = 10
FIRST_ROW = _HEADER_ROW + 1                 # 11
LAST_ROW = FIRST_ROW + GOAL_ROWS - 1        # 18
TOTAL_ROW = LAST_ROW + 1                    # 19
STATUS_REACHED = "Reached"
STATUS_OVERDUE = "Overdue"
STATUS_ACTIVE = "In progress"


@dataclass(frozen=True)
class Goal:
    name: str
    target: float
    saved: float
    target_date: dt.date


@dataclass(frozen=True)
class GoalsLayout:
    """Cells other tabs (e.g. the Dashboard) link to. Numeric unless noted."""

    total_target: str
    total_saved: str
    overall_progress: str       # fraction 0..1
    reached_text: str           # text, e.g. "2 of 6 reached"


def build_savings_goals(ws: Worksheet, theme: Theme, links: WorkbookLinks,
                        goals: Sequence[Goal] = (), *, yearly_savings_ref: str | None = None) -> GoalsLayout:
    """Fill `ws` with the Savings Goals tab. `goals` pre-fills rows (sample file)."""
    if len(goals) > GOAL_ROWS:
        raise ValueError(f"At most {GOAL_ROWS} savings goals fit on the sheet, got {len(goals)}")
    p = SheetPainter(ws, theme)
    brand = theme.brand
    p.paint_canvas(TOTAL_ROW + 3, 12)
    p.set_widths({"A": 3, "B": 26, "C": 14, "D": 14, "E": 14, "F": 11, "G": 24, "H": 15,
                  "I": 11, "J": 15, "K": 13, "L": 3})
    p.set_heights({1: 14, 5: 14, 8: 14})
    p.title_band(2, 2, 11, SHEET_NAME, SUBTITLE, tag=links.brand_tag)

    t = TOTAL_ROW
    p.kpi_card(6, 2, 2, "Total target", money_text(f"$C${t}", links.currency))
    p.kpi_card(6, 3, 4, "Saved so far", money_text(f"$D${t}", links.currency))
    p.kpi_card(6, 5, 7, "Overall progress", percent_text(f"$F${t}"))
    p.kpi_card(6, 8, 9, "Goals reached", f"=$K${t}")
    p.kpi_card(6, 10, 11, "Needed per month", money_text(f"$J${t}", links.currency))

    p.section_heading(9, 2, 11, "Your goals")
    columns = (
        Column("Goal", CellKind.INPUT),
        Column(links.money_header("Target"), CellKind.INPUT, MONEY_FORMAT, "right"),
        Column(links.money_header("Saved"), CellKind.INPUT, MONEY_FORMAT, "right"),
        Column(links.money_header("Remaining"), CellKind.CALC, MONEY_FORMAT, "right"),
        Column("Progress", CellKind.CALC, PERCENT_FORMAT, "right"),
        Column("", CellKind.PROGRESS),
        Column("Target Date", CellKind.INPUT, LONG_DATE_FORMAT, "left"),
        Column("Months Left", CellKind.CALC, INTEGER_FORMAT, "right"),
        Column(links.money_header("Per Month"), CellKind.CALC, MONEY_FORMAT, "right"),
        Column("Status", CellKind.CALC),
    )

    def goal_row(r: int, i: int):
        goal = goals[i] if i < len(goals) else None
        has_target = f"N($C{r})>0"
        return [
            goal.name if goal else None,
            goal.target if goal else None,
            goal.saved if goal else None,
            f"=IF({has_target},MAX(0,$C{r}-N($D{r})),0)",
            f"=IF({has_target},MIN(1,N($D{r})/$C{r}),0)",
            progress_bar(f"$F{r}"),
            goal.target_date if goal else None,
            f'=IF(OR(NOT({has_target}),$H{r}=""),"",IF($H{r}<=TODAY(),0,DATEDIF(TODAY(),$H{r},"m")))',
            f'=IF($I{r}="","",IF($E{r}=0,0,IF($I{r}<1,$E{r},$E{r}/$I{r})))',
            (f'=IF(NOT({has_target}),"",IF(N($D{r})>=$C{r},"{STATUS_REACHED}",'
             f'IF(AND($H{r}<>"",$H{r}<TODAY()),"{STATUS_OVERDUE}","{STATUS_ACTIVE}")))'),
        ]

    def total_row(r: int, pos):
        return [
            "Total", f"=SUM({pos.range(1)})", f"=SUM({pos.range(2)})", f"=SUM({pos.range(3)})",
            f"=IF(N($C{r})>0,MIN(1,$D{r}/$C{r}),0)", progress_bar(f"$F{r}"), "", "",
            f"=SUM({pos.range(8)})",
            f'=COUNTIF({pos.range(9)},"{STATUS_REACHED}")&" of "&COUNTIF({pos.range(1)},">0")&" reached"',
        ]

    pos = p.write_table(_HEADER_ROW, 2, columns, GOAL_ROWS, goal_row, total_row)
    assert (pos.first_row, pos.total_row) == (FIRST_ROW, TOTAL_ROW)
    p.number_rule(f"C{FIRST_ROW}:D{LAST_ROW}")
    p.date_rule(f"H{FIRST_ROW}:H{LAST_ROW}")
    p.highlight_text(f"K{FIRST_ROW}:K{LAST_ROW}", STATUS_REACHED, brand.positive, fill=brand.primary_tint)
    p.highlight_text(f"K{FIRST_ROW}:K{LAST_ROW}", STATUS_OVERDUE, brand.negative)

    note_row = TOTAL_ROW + 2
    if yearly_savings_ref:
        note = (f'="This year you have saved "&{links.currency}&TEXT(MAX(0,{yearly_savings_ref}),"#,##0")'
                f'&" (see Dashboard). Add it to your goals above as you set money aside."')
    else:
        note = "Update 'Saved' whenever you put money aside."
    p.text_block(note_row, 2, 11, note, size=9, italic=True, colour=brand.muted, height=20)

    p.freeze(f"A{FIRST_ROW}")
    p.protect()
    p.print_setup(f"A1:L{note_row + 1}")
    return GoalsLayout(
        total_target=sheet_ref(SHEET_NAME, f"C{t}"), total_saved=sheet_ref(SHEET_NAME, f"D{t}"),
        overall_progress=sheet_ref(SHEET_NAME, f"F{t}"), reached_text=sheet_ref(SHEET_NAME, f"K{t}"),
    )
