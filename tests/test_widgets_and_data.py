import datetime as dt

import pytest
from openpyxl import Workbook

from bot.generators.products.monthly_budget_data import EXPENSE_CATEGORIES, INCOME_SOURCES, build_sample
from bot.generators.xlsx_styles import CellKind, Theme
from bot.generators.xlsx_widgets import Column, SheetPainter, money_text, safe_ratio, sheet_ref


def test_sheet_ref_quotes_only_when_needed():
    assert sheet_ref("Start Here", "D7") == "'Start Here'!$D$7"
    assert sheet_ref("January", "K71") == "January!$K$71"
    assert sheet_ref("January", "K71", absolute=False) == "January!K71"
    assert sheet_ref("Q1", "A1") == "'Q1'!$A$1"              # looks like a cell
    assert sheet_ref("Bob's", "A1") == "'Bob''s'!$A$1"       # apostrophe escaped


def test_safe_ratio_guards_zero_and_blank():
    assert safe_ratio("A1", "B1") == "IF(N(B1)=0,0,A1/B1)"


def test_money_text_handles_negative_sign_before_symbol():
    formula = money_text("A1", "$X$1")
    assert formula.startswith('=IF((A1)<0,"-","")&$X$1')
    assert "ABS(A1)" in formula


def test_write_table_rejects_wrong_number_of_values(config):
    ws = Workbook().active
    painter = SheetPainter(ws, Theme.from_config(config))
    with pytest.raises(ValueError, match="expected 2 values"):
        painter.write_table(1, 1, [Column("A", CellKind.CALC), Column("B", CellKind.CALC)], 1,
                            lambda r, i: ["only one"])


def test_write_table_marks_input_cells_unlocked(config):
    ws = Workbook().active
    painter = SheetPainter(ws, Theme.from_config(config))
    pos = painter.write_table(1, 1, [Column("In", CellKind.INPUT), Column("Calc", CellKind.CALC)], 2)
    assert ws.cell(row=pos.first_row, column=1).protection.locked is False
    assert ws.cell(row=pos.first_row, column=2).protection.locked is True
    assert pos.range(0) == "$A$2:$A$3"


def test_sample_data_is_deterministic_and_valid():
    first, second = build_sample(2027, 7), build_sample(2027, 7)
    assert first == second
    assert len(first.months) == 12
    for month_index, month in enumerate(first.months, start=1):
        assert 0 < len(month.expenses) <= 60
        for expense in month.expenses:
            assert expense.category in EXPENSE_CATEGORIES
            assert expense.day.year == 2027 and expense.day.month == month_index
            assert expense.amount > 0
        assert set(month.income_actual) <= set(INCOME_SOURCES)
        assert month.notes


def test_sample_dates_respect_short_months():
    sample = build_sample(2027, 1)
    february = sample.months[1]
    assert all(e.day <= dt.date(2027, 2, 28) for e in february.expenses)
