"""Structure and behaviour of the generated workbook (no LibreOffice needed)."""
import pytest

from bot.generators.products.monthly_budget import (
    CATEGORIES, DASHBOARD, LOG_ROWS, MONTHS, START, C, N_EXPENSE, N_INCOME,
)
from bot.generators.products.monthly_budget_data import build_sample
from bot.generators.sheets import bill_tracker, debt_payoff, net_worth, savings_goals

EXTRA_SHEETS = [savings_goals.SHEET_NAME, debt_payoff.SHEET_NAME, bill_tracker.SHEET_NAME, net_worth.SHEET_NAME]
EXPECTED_SHEETS = [START, CATEGORIES, *MONTHS, *EXTRA_SHEETS, DASHBOARD]


@pytest.fixture(params=["blank", "sample"])
def wb(request, blank_wb, sample_wb):
    return blank_wb if request.param == "blank" else sample_wb


def _dropdown_sources(ws):
    return {str(dv.sqref): dv.formula1 for dv in ws.data_validations.dataValidation if dv.type == "list"}


def test_sheet_order(wb):
    assert wb.sheetnames == EXPECTED_SHEETS
    assert wb.active.title == START


def test_every_sheet_protected_without_password(wb):
    for ws in wb.worksheets:
        assert ws.protection.sheet, ws.title
        assert not ws.protection.password, ws.title


def test_only_intended_cells_are_unlocked_on_month_tabs(wb):
    """Formula cells are locked, except prefilled defaults the buyer may override."""
    overridable = {f"C{r}" for r in range(C.m_budget_first, C.m_budget_first + N_EXPENSE)}
    overridable |= {f"C{r}" for r in range(C.m_income_first, C.m_income_first + N_INCOME)}
    for month in MONTHS:
        ws = wb[month]
        for row in ws.iter_rows():
            for cell in row:
                if cell.data_type == "f" and not cell.protection.locked:
                    assert cell.coordinate in overridable, f"{month}!{cell.coordinate}"
        # Log entry cells must be typeable
        for col in "HIJK":
            assert ws[f"{col}{C.m_log_first}"].protection.locked is False
            assert ws[f"{col}{C.m_log_last}"].protection.locked is False


def test_dashboard_has_no_editable_cells(wb):
    ws = wb[DASHBOARD]
    assert all(cell.protection.locked for row in ws.iter_rows() for cell in row)


def test_settings_cells_are_editable_with_validation(wb):
    ws = wb[START]
    assert ws[C.currency].value == "$"
    assert isinstance(ws[C.year].value, int)
    assert ws[C.currency].protection.locked is False
    assert ws[C.year].protection.locked is False
    sources = _dropdown_sources(ws)
    assert any("$" in f and "€" in f for f in sources.values())


def test_month_tabs_have_category_dropdown_frozen_header_and_print_area(wb):
    for month in MONTHS:
        ws = wb[month]
        sources = _dropdown_sources(ws)
        assert f"I{C.m_log_first}:I{C.m_log_last}" in sources
        assert sources[f"I{C.m_log_first}:I{C.m_log_last}"] == (
            f"=Categories!$B${C.cat_expense_first}:$B${C.cat_expense_first + N_EXPENSE - 1}")
        assert ws.freeze_panes == "A11"
        assert ws.print_area
        assert ws.page_setup.orientation == "landscape"


def test_every_tab_has_a_green_title_band(wb, config):
    """The title band must survive the page-colour painting on every tab."""
    for ws in wb.worksheets:
        assert ws["B2"].fill.fgColor.rgb.endswith(config.brand.primary), ws.title
        assert ws["B2"].font.color.rgb.endswith("FFFFFF"), ws.title


def test_start_here_guides_every_tab(wb):
    texts = {str(c.value) for row in wb[START].iter_rows() for c in row if c.value}
    for tab in (CATEGORIES, *EXTRA_SHEETS, DASHBOARD):
        assert tab in texts, tab


def test_dashboard_links_goals_debt_and_bills(wb):
    formulas = " ".join(str(c.value) for row in wb[DASHBOARD].iter_rows() for c in row if c.data_type == "f")
    for tab in (savings_goals.SHEET_NAME, debt_payoff.SHEET_NAME, bill_tracker.SHEET_NAME):
        assert f"'{tab}'!" in formulas, tab


def test_charts_present(wb):
    assert len(wb[DASHBOARD]._charts) == 4
    for month in MONTHS:
        assert len(wb[month]._charts) == 1


def test_month_titles_follow_start_here_year(wb):
    for month in MONTHS:
        assert wb[month]["B2"].value == f"=\"{month} \"&'Start Here'!$D$8"


def test_consistent_web_safe_font(wb, config):
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if cell.value is not None:
                    assert cell.font.name == config.typography.font, f"{ws.title}!{cell.coordinate}"


def test_conditional_formats_only_set_colour_and_bold(wb):
    """Excel accepts only colour/bold/italic in conditional-format fonts."""
    for ws in wb.worksheets:
        for rng in ws.conditional_formatting:
            for rule in rng.rules:
                font = rule.dxf.font
                assert font.name is None and font.sz is None, (ws.title, rng.sqref)


def test_no_hardcoded_error_values(wb):
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                assert not (isinstance(cell.value, str) and cell.value.startswith("#")), cell.coordinate


def test_blank_has_no_user_data(blank_wb):
    for month in MONTHS:
        ws = blank_wb[month]
        for r in range(C.m_log_first, C.m_log_last + 1):
            assert all(ws[f"{col}{r}"].value is None for col in "HIJK")
        for r in range(C.m_income_first, C.m_income_first + N_INCOME):
            assert ws[f"D{r}"].value is None
    cats = blank_wb[CATEGORIES]
    for r in range(C.cat_expense_first, C.cat_expense_first + N_EXPENSE):
        assert cats[f"B{r}"].value            # category names are prefilled
        assert cats[f"C{r}"].value is None    # budgets left for the buyer


def test_sample_log_matches_sample_data(sample_wb, config):
    sample = build_sample(config.spreadsheet.default_year or sample_wb[START][C.year].value,
                          config.sample_data.seed)
    for index, month in enumerate(MONTHS):
        ws = sample_wb[month]
        expenses = sample.months[index].expenses
        assert len(expenses) <= LOG_ROWS
        logged = [ws[f"K{r}"].value for r in range(C.m_log_first, C.m_log_first + len(expenses))]
        assert logged == [e.amount for e in expenses]
