"""Savings Goals, Debt Payoff and Bill Tracker: structure and input rules."""
import datetime as dt

import pytest
from openpyxl import Workbook

from bot.colours import worst_adjacent_separation
from bot.generators.sheets import WorkbookLinks, bill_tracker, debt_payoff, net_worth, savings_goals
from bot.generators.xlsx_styles import Theme

LINKS = WorkbookLinks(currency="'Start Here'!$D$7", year="'Start Here'!$D$8", brand_tag="MY SHOP")


def _validations(ws):
    return {str(dv.sqref): dv for dv in ws.data_validations.dataValidation}


def _unlocked(ws, cell):
    return ws[cell].protection.locked is False


@pytest.fixture
def theme(config):
    return Theme.from_config(config)


def test_goals_inputs_unlocked_and_calculations_locked(theme):
    ws = Workbook().active
    savings_goals.build_savings_goals(ws, theme, LINKS)
    first, last = savings_goals.FIRST_ROW, savings_goals.LAST_ROW
    for col in "BCDH":
        assert _unlocked(ws, f"{col}{first}") and _unlocked(ws, f"{col}{last}")
    for col in "EFGIJK":
        assert not _unlocked(ws, f"{col}{first}")
    assert ws.protection.sheet
    assert f"H{first}:H{last}" in _validations(ws)


def test_goals_progress_bar_is_clamped(theme):
    ws = Workbook().active
    savings_goals.build_savings_goals(ws, theme, LINKS)
    bar = ws[f"G{savings_goals.FIRST_ROW}"].value
    assert bar.startswith('=REPT("█",') and "MAX(0,MIN(1," in bar


def test_too_many_goals_rejected(theme):
    goals = [savings_goals.Goal(f"g{i}", 100, 10, dt.date(2030, 1, 1)) for i in range(savings_goals.GOAL_ROWS + 1)]
    with pytest.raises(ValueError, match="At most"):
        savings_goals.build_savings_goals(Workbook().active, theme, LINKS, goals)


def test_debt_strategy_dropdown_and_hidden_sort_keys(theme):
    ws = Workbook().active
    debt_payoff.build_debt_payoff(ws, theme, LINKS)
    validations = _validations(ws)
    assert validations[debt_payoff.STRATEGY_CELL].formula1 == f'"{debt_payoff.SNOWBALL},{debt_payoff.AVALANCHE}"'
    assert ws[debt_payoff.STRATEGY_CELL].value == debt_payoff.SNOWBALL
    assert _unlocked(ws, debt_payoff.STRATEGY_CELL) and _unlocked(ws, debt_payoff.START_CELL)
    assert ws.column_dimensions[debt_payoff.KEY_COLUMN].hidden
    for row in (debt_payoff.FIRST_ROW, debt_payoff.LAST_ROW):
        assert ws[f"{debt_payoff.KEY_COLUMN}{row}"].value.startswith("=IF(")
        for col in "BCDEF":
            assert _unlocked(ws, f"{col}{row}")
        for col in "GHI":
            assert not _unlocked(ws, f"{col}{row}")


def test_debt_rejects_unknown_strategy_and_too_many_debts(theme):
    with pytest.raises(ValueError, match="strategy"):
        debt_payoff.build_debt_payoff(Workbook().active, theme, LINKS, strategy="Random")
    debts = [debt_payoff.Debt(f"d{i}", 100, 0.1, 10) for i in range(debt_payoff.DEBT_ROWS + 1)]
    with pytest.raises(ValueError, match="At most"):
        debt_payoff.build_debt_payoff(Workbook().active, theme, LINKS, debts)


def test_bill_ticks_dropdown_and_layout(theme):
    ws = Workbook().active
    bill_tracker.build_bill_tracker(ws, theme, LINKS)
    first, last = bill_tracker.FIRST_ROW, bill_tracker.LAST_ROW
    ticks = f"E{first}:P{last}"
    assert _validations(ws)[ticks].formula1 == f'"{bill_tracker.PAID_MARK}"'
    assert [ws[f"{m}{bill_tracker.FIRST_ROW - 1}"].value for m in bill_tracker.MONTH_LETTERS][0] == "Jan"
    assert ws[f"P{first - 1}"].value == "Dec"
    assert ws[f"Q{first - 1}"].value == "Paid"
    assert ws[f"R{bill_tracker.PAID_ROW}"].value.startswith("=SUM(")
    assert ws[f"B{bill_tracker.UNPAID_ROW}"].value == "Still to pay"
    for col in "BCDEP":
        assert _unlocked(ws, f"{col}{first}")
    assert not _unlocked(ws, f"Q{first}") and not _unlocked(ws, f"R{first}")


def test_sample_bills_mark_paid_months(theme):
    ws = Workbook().active
    bills = [bill_tracker.Bill("Rent", 1, 1000, frozenset({1, 2}))]
    bill_tracker.build_bill_tracker(ws, theme, LINKS, bills)
    row = bill_tracker.FIRST_ROW
    assert ws[f"E{row}"].value == bill_tracker.PAID_MARK
    assert ws[f"F{row}"].value == bill_tracker.PAID_MARK
    assert ws[f"G{row}"].value is None


def test_doughnut_palette_neighbours_are_distinguishable(config):
    """Every neighbouring slice (incl. last->first) differs clearly in normal and
    colour-blind vision; 15 = the floor recommended for categorical palettes."""
    palette = config.brand.chart_palette
    assert len(palette) >= 15
    assert len(set(palette)) == len(palette)
    assert worst_adjacent_separation(palette) >= 15


# --- Net Worth ---------------------------------------------------------------------------------

def test_net_worth_inputs_unlocked_formulas_locked(theme):
    ws = Workbook().active
    net_worth.build_net_worth(ws, theme, LINKS)
    nw = net_worth
    for row in (nw.ASSET_FIRST, nw.ASSET_LAST, nw.LIABILITY_FIRST, nw.LIABILITY_LAST):
        assert _unlocked(ws, f"B{row}") and _unlocked(ws, f"C{row}") and _unlocked(ws, f"N{row}")
    for cell in (f"C{nw.ASSET_TOTAL}", f"N{nw.LIABILITY_TOTAL}", f"C{nw.NET_ROW}", f"N{nw.FILLED_ROW}"):
        assert not _unlocked(ws, cell) and str(ws[cell].value).startswith("=")
    assert ws.row_dimensions[nw.FILLED_ROW].hidden            # helper row is not shown
    assert ws.protection.sheet and len(ws._charts) == 1


def test_net_worth_blank_has_guidance_names_and_no_balances(theme):
    ws = Workbook().active
    net_worth.build_net_worth(ws, theme, LINKS)
    assert ws[f"B{net_worth.ASSET_FIRST}"].value == net_worth.BLANK_ASSETS[0]
    assert ws[f"B{net_worth.LIABILITY_FIRST}"].value == net_worth.BLANK_LIABILITIES[0]
    assert all(ws.cell(row=r, column=c).value is None
               for r in range(net_worth.ASSET_FIRST, net_worth.ASSET_LAST + 1) for c in range(3, 15))


def test_net_worth_sample_debts_follow_the_payoff_plan():
    from bot.generators.products.monthly_budget_data import SAMPLE_DEBTS, build_sample
    sample = build_sample(2027, 7)
    card = next(a for a in sample.liabilities if a.name == "Credit card")
    debt = next(d for d in SAMPLE_DEBTS if d.name == "Credit card")
    assert card.balances[0] == pytest.approx(debt.balance * (1 + debt.rate / 12) - debt.minimum - debt.extra, abs=0.01)
    assert list(card.balances) == sorted(card.balances, reverse=True)          # paid down every month
    assert all(len(a.balances) == 12 for a in (*sample.assets, *sample.liabilities))
