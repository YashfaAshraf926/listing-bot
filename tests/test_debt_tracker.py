"""Debt Payoff Tracker: sample data, workbook structure and (integration) the payoff math against Python."""
from __future__ import annotations

import dataclasses
import re

import pytest
from openpyxl import load_workbook

from bot.generators.products import debt_tracker as wbk
from bot.generators.products import debt_tracker_data as dd
from bot.generators.products import debt_tracker_suite as suite
from bot.generators.products import match_archetype


@pytest.fixture(scope="module")
def sample():
    return dd.build_sample()


@pytest.fixture(scope="module")
def sample_wb(sample):
    return wbk.build(dd.THEMES[0], sample=sample, year=2027)


def test_keyword_maps_to_the_debt_tracker():
    archetype, _, _ = match_archetype("debt payoff tracker")
    assert archetype is not None and archetype.key == "debt-payoff-tracker"


def test_sample_log_matches_the_plan(sample):
    balances = dd.current_balances(sample)
    sim = dd.simulate(list(sample.debts), [d.balance for d in sample.debts], dd.SNOWBALL, dd.SAMPLE_EXTRA,
                      months=dd.SAMPLE_MONTHS_LOGGED, bonus=dd.SAMPLE_BONUS)
    for got, expected in zip(balances, sim["rows"][-1]["balances"]):
        assert got == pytest.approx(expected, abs=0.05)
    paid_off = [d.name for d, b in zip(sample.debts, balances) if b == 0]
    assert len(paid_off) >= 3                                  # the sample shows real wins
    notes = {p.debt for p in sample.log if p.note == "Paid off!"}
    assert notes == set(paid_off)
    assert all(p.date.year == 2026 and p.date.month <= 11 for p in sample.log)


def test_snowball_rolls_freed_minimums_on():
    debts = [dd.Debt("A", "Other", 300, 0.0, 100, 1), dd.Debt("B", "Other", 1000, 0.0, 100, 1)]
    sim = dd.simulate(debts, [300, 1000], dd.SNOWBALL, 0)
    assert sim["rows"][2]["balances"][0] == 0                  # A gone in month 3
    assert sim["rows"][3]["pay"][1] == pytest.approx(200)     # then B gets both minimums
    assert sim["months_with_balance"] == 6                    # 1300 at 200/month = 6.5 months


def test_avalanche_and_custom_orders():
    debts = [dd.Debt("Low", "Other", 500, 0.05, 50, 1, custom_order=2),
             dd.Debt("High", "Other", 5000, 0.25, 50, 1, custom_order=1)]
    assert dd.order_keys(debts, [500, 5000], dd.SNOWBALL) == [0, 1]
    assert dd.order_keys(debts, [500, 5000], dd.AVALANCHE) == [1, 0]
    assert dd.order_keys(debts, [500, 5000], dd.CUSTOM) == [1, 0]


def test_workbook_tabs_and_capacity(sample_wb):
    assert sample_wb.sheetnames == [wbk.START, wbk.DASH, wbk.DEBTS, wbk.LOG, wbk.PLAN, wbk.SCHED, wbk.CALC]
    debts = sample_wb[wbk.DEBTS]
    assert debts[f"B{wbk.A.debt_last}"].value == dd.MAX_DEBTS == 30
    assert debts[f"L{wbk.A.debt_last}"].value.startswith("=")     # row 30 calculates too
    assert sample_wb[wbk.LOG][f"F{wbk.A.log_last}"].value.startswith("=")
    assert sample_wb[wbk.SCHED][f"B{6 + dd.MAX_MONTHS}"].value == dd.MAX_MONTHS
    assert len(sample_wb[wbk.DASH]._charts) == dd.MAX_DEBTS + 2   # a donut per debt + progress bar + balance chart


def test_formulas_are_clean(sample_wb):
    """No Python values leaked into formulas, and only functions that Excel and Google Sheets share."""
    allowed = {"IF", "SUM", "SUMIF", "SUMIFS", "SUMPRODUCT", "COUNT", "COUNTIF", "MAX", "MIN", "N", "AND", "OR",
               "NOT", "EDATE", "EOMONTH", "DATE", "YEAR", "MONTH", "TEXT", "INDEX", "MATCH", "ISNA", "ROW",
               "NPER", "ROUND", "ROUNDUP", "TODAY"}
    for ws in sample_wb:
        for row in ws.iter_rows():
            for cell in row:
                v = cell.value
                if not (isinstance(v, str) and v.startswith("=")):
                    continue
                assert not re.search(r"\b(True|False|None)\b|[{}]", v), f"{ws.title}!{cell.coordinate}: {v[:80]}"
                used = set(re.findall(r"([A-Z][A-Z0-9.]*)\(", re.sub(r'"[^"]*"', '""', v)))
                assert used <= allowed, f"{ws.title}!{cell.coordinate} uses {used - allowed}"


def test_inputs_and_dropdowns(sample_wb):
    plan = sample_wb[wbk.PLAN]
    lists = [dv.formula1 for dv in plan.data_validations.dataValidation]
    assert '"Snowball,Avalanche,Custom"' in lists
    start = sample_wb[wbk.START]
    currency = [dv for dv in start.data_validations.dataValidation if "D8" in str(dv.sqref)][0]
    assert currency.showErrorMessage is False                 # any symbol can be typed
    log_lists = [dv.formula1 for dv in sample_wb[wbk.LOG].data_validations.dataValidation]
    assert any(f and "Debts!$C$8:$C$37" in f for f in log_lists)


def test_three_themes_and_file_names(tmp_path):
    assert [t.name for t in dd.THEMES] == ["Glacier Blue", "Butter Yellow", "Soft Coral"]
    files = suite.DebtTrackerBuilder().files(tmp_path)
    names = sorted(p.name for p in files.values())
    assert len(names) == 3 * 2 + 3 * 2 + 1
    assert "Debt Payoff Tracker - Soft Coral - Sample.xlsx" in names
    assert "Debt Payoff Coloring Trackers - Butter Yellow - A4.pdf" in names


def test_thermometer_has_every_section():
    svg = str(suite.thermometer(20, suite.PDF_THEMES["glacier"]))
    assert svg.count("%</text>") == 20 and ">100%<" in svg and ">5%<" in svg


# --- integration: LibreOffice recalculates the workbook ----------------------------------------------------
def _recalc(tmp_path, office, wb, name):
    from bot.generators.xlsx_gen import save_workbook
    from bot.generators.xlsx_verify import check_formula_errors, recalculated_copy
    path = tmp_path / f"{name}.xlsx"
    save_workbook(wb, path)
    assert check_formula_errors(path, office) == []
    return load_workbook(recalculated_copy(path, tmp_path / f"calc_{name}", office), data_only=True)


@pytest.mark.integration
@pytest.mark.parametrize("method", [dd.SNOWBALL, dd.AVALANCHE, dd.CUSTOM])
def test_payoff_math_matches_python(tmp_path, office, method):
    s = dd.build_sample()
    debts = tuple(dataclasses.replace(d, custom_order=len(s.debts) - i) for i, d in enumerate(s.debts))
    s = dataclasses.replace(s, method=method, debts=debts)
    values = _recalc(tmp_path, office, wbk.build(dd.THEMES[1], sample=s, year=2027), method)
    calc = values[wbk.CALC]
    balances = dd.current_balances(s)
    with_extra = dd.simulate(list(debts), balances, method, s.extra)
    without = dd.simulate(list(debts), balances, method, 0)
    assert calc["B5"].value == with_extra["months_with_balance"]
    assert calc["B6"].value == without["months_with_balance"]
    assert calc["B7"].value == pytest.approx(with_extra["interest"], abs=0.05)
    assert calc["B8"].value == pytest.approx(without["interest"], abs=0.05)
    debts_ws = values[wbk.DEBTS]
    order = [debts_ws[f"W{wbk.A.debt_first + i}"].value for i in range(len(debts))]
    active = [i for i in range(len(debts)) if balances[i] > 0.005]
    assert sorted(active, key=lambda i: order[i]) == with_extra["order"]


@pytest.mark.integration
def test_blank_file_has_guidance_and_no_errors(tmp_path, office):
    values = _recalc(tmp_path, office, wbk.build(dd.THEMES[2], sample=None, year=2027), "blank")
    dash = values[wbk.DASH]
    assert dash.cell(2, wbk.unit(8)).value == "Debt-free date: add your debts"
    assert values[wbk.PLAN]["C12"].value == "Add your debts"


def test_dashboard_shows_the_whole_sum(sample_wb):
    dash = sample_wb[wbk.DASH]
    labels = [dash.cell(5, wbk.unit(u)).value for u, _ in wbk.KPI_SPANS]
    assert labels == ["STARTING DEBT", "+ INTEREST & FEES", "− TOTAL PAID", "= REMAINING", "PROGRESS"]


@pytest.mark.integration
def test_saved_file_has_cached_values_and_the_sum_adds_up(tmp_path, office):
    from bot.generators.xlsx_cache import recalc_and_cache
    from bot.generators.xlsx_gen import save_workbook
    path = tmp_path / "cached.xlsx"
    save_workbook(wbk.build(dd.THEMES[0], sample=dd.build_sample(), year=2027), path)
    assert recalc_and_cache(path, office) == []
    cached = load_workbook(path, data_only=True)            # our own file, no recalculation
    money = lambda u: float(cached[wbk.DASH].cell(6, wbk.unit(u)).value.replace("$", "").replace(",", ""))
    start, interest, paid, remaining = (money(u) for u, _ in wbk.KPI_SPANS[:4])
    assert start + interest - paid == pytest.approx(remaining, abs=1)
    assert cached[wbk.CALC]["B5"].value == dd.simulate(
        list(dd.SAMPLE_DEBTS), dd.current_balances(dd.build_sample()), dd.SNOWBALL, dd.SAMPLE_EXTRA)["months_with_balance"]
    log_months = [cached[wbk.DASH].cell(r, wbk.unit(8)).value for r in range(21, 33, 2)]
    assert log_months[0] > log_months[-1]                    # newest first
    assert log_months[0].month == 11 and log_months[0].year == 2026
    formulas = load_workbook(path)                           # formulas are still there for Excel / Sheets
    assert str(formulas[wbk.DASH].cell(6, wbk.unit(1)).value).startswith("=")
    assert formulas[wbk.START]["C" + str([r for r in range(20, 40) if formulas[wbk.START][f"C{r}"].value == wbk.DASH][0])].hyperlink


# --- listing images 02-10 and the Etsy download -------------------------------------------------------------------
def test_listing_numbers_match_the_workbook():
    """Image 03's numbers: Snowball equals the Sample workbook's plan (debt-free Jun 2029, $6,681 interest, the
    Payoff Plan cards); Avalanche costs less interest; Custom follows the example order."""
    from bot.generators.products import debt_tracker_gallery as gallery
    res = gallery.method_results()
    snow, aval, custom = res[dd.SNOWBALL], res[dd.AVALANCHE], res[dd.CUSTOM]
    assert (snow.debt_free, snow.interest) == ("Jun 2029", 6681)
    assert aval.interest < snow.interest and aval.first[0] == "Visa Card"     # 24.99% APR, highest active
    assert custom.first[:2] == ("Family Loan", "Car Loan")


def test_buyer_files_are_etsy_safe(tmp_path):
    files = suite.DebtTrackerBuilder().buyer_files(tmp_path)
    assert len(files) + 1 <= 5                                  # + the Thank You PDF
    assert all(re.fullmatch(r"[A-Za-z0-9.-]+", p.name) for p in files)


def test_thank_you_page_has_a_button_per_color():
    builder = suite.DebtTrackerBuilder()
    links = {label: f"https://docs.google.com/spreadsheets/d/{i}/copy"
             for i, label in enumerate(builder.theme_blanks(suite.PROJECT_ROOT))}
    page = builder.thank_you_page(links)
    assert [b.label for b in page.buttons] == [t.name for t in dd.THEMES]
    assert [b.url for b in page.buttons] == list(links.values())
