"""End-to-end checks with real LibreOffice: the files the buyer gets."""
import shutil

import pytest
from openpyxl import Workbook, load_workbook
from PIL import Image, ImageStat

from bot.generators.products.monthly_budget import CATEGORIES, DASHBOARD, MONTHS, START, C, N_EXPENSE
from bot.generators.products.monthly_budget_data import build_sample
from bot.generators.sheets import bill_tracker, debt_payoff, net_worth, savings_goals
from bot.generators.xlsx_gen import Variant
from bot.generators.xlsx_verify import ERROR_VALUES, check_formula_errors, recalculated_copy
from bot.layout import ProductFolder

pytestmark = pytest.mark.integration


def _all_values(wb):
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                yield ws.title, cell.coordinate, cell.value


def test_output_files_exist_with_exact_names(package):
    layout = ProductFolder(package.folder)
    assert package.folder.name == "Monthly Budget Spreadsheet"          # Title Case product name
    assert package.blank == layout.blank_dir / "Monthly Budget Spreadsheet - Blank.xlsx"
    assert package.sample == layout.sample_dir / "Monthly Budget Spreadsheet - Sample.xlsx"
    assert package.hero == layout.hero and package.hero.parent.name == "04 Hero Images"
    leftovers = [p.name for p in package.folder.rglob(".*")]
    assert leftovers == []      # temp files cleaned up


@pytest.mark.parametrize("variant", list(Variant))
def test_files_open_and_recalculate_without_errors(recalculated, variant):
    wb = recalculated[variant]
    assert wb.sheetnames == [START, CATEGORIES, *MONTHS, savings_goals.SHEET_NAME,
                             debt_payoff.SHEET_NAME, bill_tracker.SHEET_NAME, net_worth.SHEET_NAME, DASHBOARD]
    errors = [(s, c, v) for s, c, v in _all_values(wb)
              if isinstance(v, str) and (v in ERROR_VALUES or v.startswith("Err:"))]
    assert errors == []


def test_net_worth_cards_calculate(recalculated, config):
    from bot.generators.products.monthly_budget_data import build_sample
    nw = net_worth
    sample_ws = recalculated[Variant.SAMPLE][nw.SHEET_NAME]
    year = recalculated[Variant.SAMPLE][START][C.year].value
    sample = build_sample(year, config.sample_data.seed)
    december = sum(a.balances[11] for a in sample.assets) - sum(a.balances[11] for a in sample.liabilities)
    january = sum(a.balances[0] for a in sample.assets) - sum(a.balances[0] for a in sample.liabilities)
    assert sample_ws[f"N{nw.NET_ROW}"].value == pytest.approx(december, abs=0.01)
    assert sample_ws["B7"].value == f"${december:,.0f}"                       # Net worth (latest)
    assert sample_ws["I7"].value == f"${december - january:,.0f}"            # Change this year
    assert sample_ws["L7"].value == "12 of 12"
    blank_ws = recalculated[Variant.BLANK][nw.SHEET_NAME]
    assert blank_ws["B7"].value == "$0" and blank_ws["L7"].value == "0 of 12"
    assert blank_ws[f"C{nw.NET_ROW}"].value in (None, "")


def test_blank_file_shows_clean_zero_state(recalculated):
    wb = recalculated[Variant.BLANK]
    dash = wb[DASHBOARD]
    assert dash["B7"].value == "$0"            # Total income card
    assert dash["L7"].value == "0%"            # Savings rate card, no #DIV/0!
    assert dash[f"C{C.d_month_total}"].value == 0
    assert wb["January"][f"B{C.m_hint_row}"].value in (None, "")


def test_sample_totals_match_the_sample_data(recalculated, config, package):
    wb = recalculated[Variant.SAMPLE]
    year = wb[START][C.year].value
    sample = build_sample(year, config.sample_data.seed)
    income = sum(sum(m.income_actual.values()) for m in sample.months)
    expenses = sum(e.amount for m in sample.months for e in m.expenses)
    dash = wb[DASHBOARD]
    assert dash[f"C{C.d_month_total}"].value == pytest.approx(income, abs=0.01)
    assert dash[f"D{C.d_month_total}"].value == pytest.approx(expenses, abs=0.01)
    assert dash[f"E{C.d_month_total}"].value == pytest.approx(income - expenses, abs=0.01)
    # Every logged expense has a category, so category actuals add up to all expenses
    category_sum = sum(dash[f"L{r}"].value for r in range(C.d_cat_first, C.d_cat_first + N_EXPENSE))
    assert category_sum == pytest.approx(expenses, abs=0.01)
    assert dash["B7"].value == f"${income:,.0f}"


def test_currency_and_year_settings_update_every_tab(package, office, tmp_path):
    # openpyxl drops charts on re-save; fine here, we only check formulas
    copy = tmp_path / "settings.xlsx"
    shutil.copy(package.sample, copy)
    wb = load_workbook(copy)
    wb[START][C.currency] = "€"
    wb[START][C.year] = 2031
    wb.save(copy)
    calc = load_workbook(recalculated_copy(copy, tmp_path / "out", office), data_only=True)
    assert calc["January"]["B2"].value == "January 2031"
    assert calc[DASHBOARD]["B2"].value == "2031 Budget Dashboard"
    assert calc[DASHBOARD]["B7"].value.startswith("€")
    assert calc["March"]["C10"].value == "Budget (€)"


def test_checker_catches_a_real_formula_error(office, tmp_path):
    """Proves the zero-error result is meaningful: a broken formula is detected."""
    wb = Workbook()
    wb.active["A1"] = 0
    wb.active["A2"] = "=10/A1"
    wb.active["A3"] = "=SUM(A1:A1)"
    path = tmp_path / "broken.xlsx"
    wb.save(path)
    errors = check_formula_errors(path, office)
    assert [(e.cell, e.value) for e in errors] == [("A2", "#DIV/0!")]


def test_hero_is_one_high_res_dashboard_image(package, config):
    with Image.open(package.hero) as image:
        assert image.format == "PNG"
        assert image.width == config.hero.width_px >= 3000
        assert 0.6 < image.height / image.width < 1.6          # one dashboard, not a long collage
        assert image.info.get("dpi", (0, 0))[0] == pytest.approx(300, abs=1)
        rgb = image.convert("RGB")
        # Framed evenly in the page colour
        canvas = tuple(int(config.brand.canvas[i:i + 2], 16) for i in (0, 2, 4))
        w, h = rgb.size
        for xy in ((2, h // 2), (w - 3, h // 2), (w // 2, 2), (w // 2, h - 3)):
            assert rgb.getpixel(xy) == canvas
        # Real content, not an empty page: brand green appears and the image has contrast
        small = rgb.resize((w // 10, h // 10))
        primary = tuple(int(config.brand.primary[i:i + 2], 16) for i in (0, 2, 4))
        colours = {colour for _count, colour in small.getcolors(maxcolors=small.width * small.height)}
        assert primary in colours
        assert max(ImageStat.Stat(rgb).stddev) > 30
