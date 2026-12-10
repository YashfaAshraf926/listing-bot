"""New tabs, recalculated by real LibreOffice and checked against Python."""
import math
import shutil

import pytest
from openpyxl import load_workbook
from PIL import Image

from bot.generators.products.monthly_budget import DASHBOARD, START, C
from bot.generators.products.monthly_budget_data import SAMPLE_DEBTS, build_sample
from bot.generators.sheets import bill_tracker as bills
from bot.generators.sheets import debt_payoff as debt
from bot.generators.sheets import savings_goals as goals
from bot.generators.xlsx_gen import Variant
from bot.generators.xlsx_verify import check_formula_errors, recalculated_copy

pytestmark = pytest.mark.integration


# --- independent reference maths ---------------------------------------------

def _months_alone(balance, rate, payment):
    r = rate / 12
    if payment <= balance * r:
        return None
    if r == 0:
        return math.ceil(balance / payment)
    return math.ceil(-math.log(1 - r * balance / payment) / math.log(1 + r))


def _balance_after(balance, rate, payment, months):
    r = rate / 12
    if r == 0:
        return max(0.0, balance - payment * months)
    growth = (1 + r) ** months
    return max(0.0, balance * growth - payment * (growth - 1) / r)


def _rollover_plan(ordered):
    """Months to payoff per debt in plan order, with payments rolling over."""
    results, rolled, start = [], 0.0, 0
    for d in ordered:
        payment = d.minimum + d.extra
        left = _balance_after(d.balance, d.rate, payment, start) if start else d.balance
        if start == 0 or left == 0:
            months = _months_alone(d.balance, d.rate, payment)
        else:
            r = d.rate / 12
            total = payment + rolled
            months = None if total <= left * r else start + math.ceil(
                -math.log(1 - r * left / total) / math.log(1 + r) if r else left / total)
        results.append(months)
        if months is None:
            rolled, start = 0.0, 0
        else:
            rolled, start = rolled + payment, months
    return results


# --- sample file ------------------------------------------------------------------

def test_savings_goals_totals_match_sample(recalculated, config):
    wb = recalculated[Variant.SAMPLE]
    ws = wb[goals.SHEET_NAME]
    sample = build_sample(wb[START][C.year].value, config.sample_data.seed)
    target = sum(g.target for g in sample.goals)
    saved = sum(g.saved for g in sample.goals)
    t = goals.TOTAL_ROW
    assert ws[f"C{t}"].value == pytest.approx(target)
    assert ws[f"D{t}"].value == pytest.approx(saved)
    assert ws[f"F{t}"].value == pytest.approx(saved / target)
    reached = sum(1 for g in sample.goals if g.saved >= g.target)
    assert ws[f"K{t}"].value == f"{reached} of {len(sample.goals)} reached"
    for i, goal in enumerate(sample.goals):
        r = goals.FIRST_ROW + i
        assert ws[f"E{r}"].value == pytest.approx(max(0, goal.target - goal.saved))
        assert len(ws[f"G{r}"].value or "") == round(min(1, goal.saved / goal.target) * 20)
        if goal.saved >= goal.target:
            assert ws[f"K{r}"].value == goals.STATUS_REACHED


def test_debt_plan_matches_reference_maths(recalculated):
    ws = recalculated[Variant.SAMPLE][debt.SHEET_NAME]
    ordered = sorted(SAMPLE_DEBTS, key=lambda d: d.balance)        # snowball
    expected = _rollover_plan(ordered)
    for k, (d, months) in enumerate(zip(ordered, expected)):
        r = debt.PLAN_FIRST + k
        assert ws[f"C{r}"].value == d.name
        assert ws[f"H{r}"].value == months
    for i, d in enumerate(SAMPLE_DEBTS):
        row = debt.FIRST_ROW + i
        assert ws[f"H{row}"].value == ordered.index(d) + 1
    assert ws[f"C{debt.TOTAL_ROW}"].value == pytest.approx(sum(d.balance for d in SAMPLE_DEBTS))
    assert ws["F7"].value not in ("-", "Check payments")
    assert ws[f"B{debt.WARNING_ROW}"].value in (None, "")


def test_bill_tracker_totals_match_sample(recalculated, config):
    wb = recalculated[Variant.SAMPLE]
    ws = wb[bills.SHEET_NAME]
    sample = build_sample(wb[START][C.year].value, config.sample_data.seed)
    paid = sum(b.amount * len(b.paid_months) for b in sample.bills)
    due = sum(b.amount for b in sample.bills) * 12
    assert ws[f"R{bills.PAID_ROW}"].value == pytest.approx(paid)
    assert ws[f"R{bills.UNPAID_ROW}"].value == pytest.approx(due - paid)
    december = bills.MONTH_LETTERS[11]
    assert ws[f"{december}{bills.PAID_ROW}"].value == pytest.approx(
        sum(b.amount for b in sample.bills if 12 in b.paid_months))
    assert ws["O7"].value == f"{paid / due:.0%}"


def test_dashboard_strip_shows_linked_values(recalculated):
    wb = recalculated[Variant.SAMPLE]
    dash = wb[DASHBOARD]
    cards = C.d_extras_heading + 2            # value row of the cards
    goals_ws = wb[goals.SHEET_NAME]
    assert dash[f"B{cards}"].value == f"{goals_ws[f'F{goals.TOTAL_ROW}'].value:.0%}"
    assert dash[f"I{cards}"].value == wb[debt.SHEET_NAME]["F7"].value
    assert dash[f"L{cards}"].value == wb[bills.SHEET_NAME]["O7"].value
    assert "Snowball plan" in dash[f"I{cards + 1}"].value


def test_blank_extras_show_clean_zero_state(recalculated):
    wb = recalculated[Variant.BLANK]
    assert wb[goals.SHEET_NAME][f"K{goals.TOTAL_ROW}"].value == "0 of 0 reached"
    assert wb[debt.SHEET_NAME]["F7"].value == "-"
    assert wb[bills.SHEET_NAME]["O7"].value == "0%"
    dash = wb[DASHBOARD]
    assert dash[f"B{C.d_extras_heading + 2}"].value == "0%"


# --- edge cases: change inputs, recalculate, still zero errors -----------------------

def _recalc_copy(package, office, tmp_path, edits):
    copy = tmp_path / "edited.xlsx"
    shutil.copy(package.sample, copy)
    wb = load_workbook(copy)
    for sheet, cell, value in edits:
        wb[sheet][cell] = value
    wb.save(copy)
    errors = check_formula_errors(copy, office)
    return errors, load_workbook(recalculated_copy(copy, tmp_path / "out", office), data_only=True)


def test_avalanche_reorders_by_interest_rate(package, office, tmp_path):
    student_rate_cell = f"D{debt.FIRST_ROW + 2}"          # student loan
    errors, wb = _recalc_copy(package, office, tmp_path, [
        (debt.SHEET_NAME, debt.STRATEGY_CELL, debt.AVALANCHE),
        (debt.SHEET_NAME, student_rate_cell, 0.30),
    ])
    assert errors == []
    ws = wb[debt.SHEET_NAME]
    plan = [ws[f"C{debt.PLAN_FIRST + k}"].value for k in range(3)]
    assert plan == ["Student loan", "Credit card", "Car loan"]
    assert ws["H7"].value == debt.AVALANCHE


def test_payment_below_interest_is_flagged_not_an_error(package, office, tmp_path):
    row = debt.FIRST_ROW                                    # credit card 2,450 at 21.9%
    errors, wb = _recalc_copy(package, office, tmp_path, [
        (debt.SHEET_NAME, f"E{row}", 10), (debt.SHEET_NAME, f"F{row}", None),
    ])
    assert errors == []
    ws = wb[debt.SHEET_NAME]
    assert ws["F7"].value == "Check payments"
    assert "never clears" in ws[f"B{debt.WARNING_ROW}"].value
    assert debt.NEVER in [ws[f"H{debt.PLAN_FIRST + k}"].value for k in range(3)]


def test_hero_is_landscape_16_10_and_full_render_kept(package, config):
    with Image.open(package.hero) as hero, Image.open(package.hero_full) as full:
        assert hero.size == (config.hero.width_px, round(config.hero.width_px / config.hero.aspect))
        assert hero.width >= 3600
        assert full.width == config.hero.full_width_px
        assert full.height > hero.height * 1.3        # the full render also has the tables
    assert package.hero.name == "hero.png" and package.hero_full.name == "hero_full.png"
