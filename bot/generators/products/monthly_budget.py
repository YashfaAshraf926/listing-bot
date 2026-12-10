"""Monthly Budget Spreadsheet: Start Here, Categories, 12 month tabs, Savings Goals,
Debt Payoff, Bill Tracker and Dashboard.

Data flow (all live formulas):
  Start Here (currency, year)  ->  every tab
  Categories (names, typical amounts)  ->  month tabs (defaults)
  Month tabs (income + expense log)  ->  Dashboard (year totals + charts)
  Savings Goals, Debt Payoff, Bill Tracker  ->  Dashboard (goals, debt & bills cards)
"""
from __future__ import annotations

import calendar

from openpyxl import Workbook
from openpyxl.chart import Reference
from openpyxl.formatting.rule import FormulaRule

from bot.generators.products.monthly_budget_data import (
    EXPENSE_CATEGORIES, INCOME_SOURCES, BudgetSample, MonthSample, build_sample,
)
from bot.generators.sheets import WorkbookLinks
from bot.generators.sheets import bill_tracker as bills_sheet
from bot.generators.sheets import net_worth as net_worth_sheet
from bot.generators.sheets import debt_payoff as debt_sheet
from bot.generators.sheets import savings_goals as goals_sheet
from bot.generators.xlsx_charts import SeriesSpec, area_chart, column_chart, doughnut_chart, place_chart
from bot.generators.xlsx_gen import BuildContext
from bot.generators.xlsx_styles import (
    MONEY_FORMAT, MONEY_WHOLE_FORMAT, PERCENT_FORMAT, SHORT_DATE_FORMAT, CellKind, Theme,
)
from bot.generators.xlsx_widgets import (
    UNLOCKED, Column, SheetPainter, money_text, percent_text, progress_bar, safe_ratio, sheet_ref,
)

START = "Start Here"
CATEGORIES = "Categories"
DASHBOARD = "Dashboard"
MONTHS = tuple(calendar.month_name[m] for m in range(1, 13))

N_INCOME = len(INCOME_SOURCES)
N_EXPENSE = len(EXPENSE_CATEGORIES)
LOG_ROWS = 60
BULLET = "\u2022"
MIDDLE_DOT = "\u00b7"
START_SUBTITLE = "Plan every month, track every expense, and see your whole year at a glance."
MONTH_SUBTITLE = "Plan, track and review this month's money."


class Cells:
    """Fixed cell addresses shared by formulas across tabs (and by the tests)."""

    # Start Here
    currency = "D7"
    year = "D8"
    # Categories
    cat_income_first = 8                      # rows 8..13
    cat_expense_first = 18                    # rows 18..32
    # Month tab
    m_budget_first = 11                       # category rows 11..25
    m_budget_total = 11 + N_EXPENSE           # 26
    m_hint_row = m_budget_total + 1           # 27
    m_income_header = m_hint_row + 3          # 30
    m_income_first = m_income_header + 1      # 31..36
    m_income_total = m_income_first + N_INCOME  # 37
    m_log_first = 11                          # log rows 11..70
    m_log_last = 11 + LOG_ROWS - 1            # 70
    m_log_total = m_log_last + 1              # 71
    # Dashboard
    # Chart rows; headings sit just above. The top row is 18 rows tall so Google
    # Sheets has room to list all 15 doughnut legend entries (14 rows showed 12).
    d_charts = ((10, 27), (30, 43))
    d_extras_heading = 45                     # goals, debt & bills cards: rows 46..48
    d_table_header = 52
    d_month_first = 53                        # 53..64
    d_month_total = 65
    d_cat_first = 53                          # 53..67
    d_cat_total = 53 + N_EXPENSE              # 68


C = Cells()


def _currency() -> str:
    return sheet_ref(START, C.currency)


def _year() -> str:
    return sheet_ref(START, C.year)


def _money_header(label: str) -> str:
    return f'="{label} ("&{_currency()}&")"'


class MonthlyBudgetProduct:
    name = "Monthly Budget Spreadsheet"
    hero_sheet = DASHBOARD
    hero_marker = "Your year at a glance"
    hero_crop_marker = "Goals, debt & bills"   # hero.png shows everything above this heading

    def build(self, ctx: BuildContext) -> Workbook:
        sample = build_sample(ctx.year, ctx.seed) if ctx.is_sample else None
        wb = Workbook()
        wb.remove(wb.active)
        theme = ctx.theme
        self._start_here(wb.create_sheet(START), theme, ctx)
        self._categories(wb.create_sheet(CATEGORIES), theme, sample)
        for index, month in enumerate(MONTHS):
            month_sample = sample.months[index] if sample else None
            self._month(wb.create_sheet(month), theme, month, month_sample)
        links = WorkbookLinks(currency=_currency(), year=_year(), brand_tag=brand_tag(theme))
        goals = goals_sheet.build_savings_goals(
            wb.create_sheet(goals_sheet.SHEET_NAME), theme, links, sample.goals if sample else (),
            yearly_savings_ref=sheet_ref(DASHBOARD, f"E{C.d_month_total}"))
        debt = debt_sheet.build_debt_payoff(
            wb.create_sheet(debt_sheet.SHEET_NAME), theme, links, sample.debts if sample else (),
            strategy=sample.debt_strategy if sample else debt_sheet.SNOWBALL)
        bills = bills_sheet.build_bill_tracker(
            wb.create_sheet(bills_sheet.SHEET_NAME), theme, links, sample.bills if sample else ())
        net_worth_sheet.build_net_worth(wb.create_sheet(net_worth_sheet.SHEET_NAME), theme, links,
                                        sample.assets if sample else (), sample.liabilities if sample else ())
        self._dashboard(wb.create_sheet(DASHBOARD), theme, goals, debt, bills)
        wb.active = 0
        for ws in wb.worksheets:
            ws.sheet_properties.tabColor = theme.brand.primary
        wb[DASHBOARD].sheet_properties.tabColor = theme.brand.accent
        wb[START].sheet_properties.tabColor = theme.brand.accent
        return wb

    # ------------------------------------------------------------------ Start Here
    def _start_here(self, ws, theme: Theme, ctx: BuildContext) -> None:
        p = SheetPainter(ws, theme)
        brand = theme.brand
        p.set_widths({"A": 3, "B": 6, "C": 30, "D": 16, "E": 40, "F": 14, "G": 3})
        p.set_heights({1: 14, 5: 14})
        p.title_band(2, 2, 6, self.name, START_SUBTITLE, tag=brand_tag(theme))

        p.section_heading(6, 2, 6, "Your settings")
        settings = (
            (C.currency, ctx.currency, "Currency symbol", "Pick from the list. Every total and card updates."),
            (C.year, ctx.year, "Budget year", "Shown on each month tab and the Dashboard."),
        )
        for address, value, label, hint in settings:
            row = ws[address].row
            p.text_block(row, 3, 3, label, bold=True, height=24)
            cell = ws[address]
            cell.value = value
            cell.fill = theme.fill(brand.input_fill)
            cell.font = theme.font(11, bold=True, colour=brand.primary)
            cell.alignment = theme.align("center")
            cell.border = theme.cell_border(CellKind.INPUT)
            cell.protection = UNLOCKED
            p.text_block(row, 5, 6, hint, size=9, colour=brand.muted)
        choices = ",".join(ctx.currency_choices)
        p.dropdown(C.currency, f'"{choices}"', title="Currency",
                   message="Please choose a currency symbol from the list.")
        p.number_rule(C.year, minimum=2000, maximum=2100, whole=True,
                      message="Please enter a year between 2000 and 2100.")

        row = ws[C.year].row + 2
        p.section_heading(row, 2, 6, "How to use")
        steps = (
            "Set your currency and year above.",
            "Open Categories: rename any income source or expense category and enter your typical monthly amounts.",
            "Each month, enter the income you received and log every expense with its date, category and amount.",
            "Check Budget vs Actual on each month tab. Amounts over budget turn red automatically.",
            "Use Savings Goals, Debt Payoff, Bill Tracker and Net Worth to plan goals, clear debt, pay bills on time "
            "and watch your net worth grow.",
            "Open the Dashboard to see your yearly totals, savings rate and charts update as you go.",
        )
        for i, text in enumerate(steps):
            row += 1
            badge = ws.cell(row=row, column=2, value=i + 1)
            badge.fill = theme.fill(brand.primary)
            badge.font = theme.font(11, bold=True, colour=brand.surface)
            badge.alignment = theme.align("center")
            p.text_block(row, 3, 6, text, height=30)
            ws.cell(row=row, column=3).alignment = theme.align("left", "center", wrap=True, indent=1)

        row += 2
        p.section_heading(row, 2, 6, "What's inside")
        tabs = (
            (CATEGORIES, "Your income sources and expense categories with typical monthly amounts."),
            ("January to December", "One tab per month: income, budget vs actual, a 60-row expense log, "
                                    "a spending chart and notes."),
            (goals_sheet.SHEET_NAME, f"Up to {goals_sheet.GOAL_ROWS} goals with progress bars, target dates "
                                     "and the amount to save each month."),
            (debt_sheet.SHEET_NAME, f"Up to {debt_sheet.DEBT_ROWS} debts, snowball or avalanche order and "
                                    "your estimated debt-free date."),
            (bills_sheet.SHEET_NAME, f"Up to {bills_sheet.BILL_ROWS} monthly bills with due days and a paid "
                                     "tick for every month."),
            (net_worth_sheet.SHEET_NAME, f"Up to {net_worth_sheet.ASSET_ROWS} assets and "
                                         f"{net_worth_sheet.LIABILITY_ROWS} debts, month by month, with your "
                                         "net worth trend."),
            (DASHBOARD, "Your full year: income, expenses, savings rate, four live charts, plus goals, "
                        "debt and bills at a glance."),
        )
        for tab, purpose in tabs:
            row += 1
            p.text_block(row, 3, 3, tab, bold=True, colour=brand.primary, height=30)
            ws.cell(row=row, column=3).alignment = theme.align("left", "center", wrap=True, indent=1)
            p.text_block(row, 4, 6, purpose)

        row += 2
        p.section_heading(row, 2, 6, "Good to know")
        tips = (
            "Peach cells are for typing. White cells calculate automatically and are locked so formulas stay safe.",
            "Want to customize a formula? Unprotect the tab (Excel: Review > Unprotect Sheet). There is no password.",
            "Google Sheets: use File > Make a copy. Excel and LibreOffice: open the file and save as usual.",
            "Every tab is set up to print neatly, fitted to the page width.",
        )
        for tip in tips:
            row += 1
            bullet = ws.cell(row=row, column=2, value=BULLET)
            bullet.font = theme.font(12, bold=True, colour=brand.accent)
            bullet.alignment = theme.align("center")
            p.text_block(row, 3, 6, tip, height=24)
            ws.cell(row=row, column=3).alignment = theme.align("left", "center", wrap=True, indent=1)

        row += 2
        ws.cell(row=row, column=2).fill = theme.fill(brand.input_fill)
        ws.cell(row=row, column=2).border = theme.cell_border(CellKind.INPUT)
        p.text_block(row, 3, 6, "  = a cell you can type in", size=9, colour=brand.muted, height=20)

        row += 2
        p.text_block(row, 2, 6, f"Designed by {brand.shop_name}  {MIDDLE_DOT}  For personal use  {MIDDLE_DOT}  "
                                "Thank you for your purchase!", size=9, italic=True, colour=brand.muted, height=22)
        p.paint_canvas(row + 2, 7)
        p.protect()
        p.print_setup(f"A1:G{row + 1}", landscape=False)

    # ------------------------------------------------------------------ Categories
    def _categories(self, ws, theme: Theme, sample: BudgetSample | None) -> None:
        p = SheetPainter(ws, theme)
        p.paint_canvas(36, 6)
        p.set_widths({"A": 3, "B": 32, "C": 22, "D": 22, "E": 3, "F": 3})
        p.set_heights({1: 14, 5: 14})
        p.title_band(2, 2, 4, "Categories & Budgets",
                     "Rename anything and set typical amounts. Every month tab updates.",
                     tag=None)

        p.section_heading(6, 2, 4, "Income sources")
        income_cols = (
            Column("Source", CellKind.INPUT),
            Column(_money_header("Typical / Month"), CellKind.INPUT, MONEY_FORMAT, "right"),
            Column(_money_header("Per Year"), CellKind.CALC, MONEY_FORMAT, "right"),
        )
        typical = sample.income_typical if sample else {}

        def income_row(r: int, i: int):
            source = INCOME_SOURCES[i]
            return [source, typical.get(source), f"=N(C{r})*12"]

        pos = p.write_table(7, 2, income_cols, N_INCOME, income_row,
                            lambda r, t: ["Total", f"=SUM({t.range(1)})", f"=SUM({t.range(2)})"])
        assert pos.first_row == C.cat_income_first

        p.section_heading(16, 2, 4, "Expense categories")
        expense_cols = (
            Column("Category", CellKind.INPUT),
            Column(_money_header("Monthly Budget"), CellKind.INPUT, MONEY_FORMAT, "right"),
            Column(_money_header("Yearly Budget"), CellKind.CALC, MONEY_FORMAT, "right"),
        )
        budgets = sample.budgets if sample else {}

        def expense_row(r: int, i: int):
            category = EXPENSE_CATEGORIES[i]
            return [category, budgets.get(category), f"=N(C{r})*12"]

        pos = p.write_table(17, 2, expense_cols, N_EXPENSE, expense_row,
                            lambda r, t: ["Total", f"=SUM({t.range(1)})", f"=SUM({t.range(2)})"])
        assert pos.first_row == C.cat_expense_first
        p.number_rule(f"C{C.cat_income_first}:C{C.cat_income_first + N_INCOME - 1}")
        p.number_rule(f"C{C.cat_expense_first}:C{C.cat_expense_first + N_EXPENSE - 1}")
        p.freeze("A6")
        p.protect()
        p.print_setup("A1:E35", landscape=False)

    # ------------------------------------------------------------------ Month tab
    def _month(self, ws, theme: Theme, month: str, sample: MonthSample | None) -> None:
        p = SheetPainter(ws, theme)
        brand = theme.brand
        last_row = C.m_log_total + 1
        p.paint_canvas(last_row, 12)
        p.set_widths({"A": 3, "B": 24, "C": 15, "D": 15, "E": 15, "F": 12, "G": 3,
                      "H": 11, "I": 22, "J": 30, "K": 15, "L": 3})
        p.set_heights({1: 14, 5: 14, 8: 14, C.m_hint_row + 1: 8})
        p.title_band(2, 2, 11, f'="{month} "&{_year()}',
                     MONTH_SUBTITLE, tag=brand_tag(theme))

        income_total = f"$D${C.m_income_total}"
        expense_total = f"$K${C.m_log_total}"
        budget_total = f"$C${C.m_budget_total}"
        cur = _currency()
        net = f"{income_total}-{expense_total}"
        p.kpi_card(6, 2, 2, "Income", money_text(income_total, cur))
        p.kpi_card(6, 3, 4, "Expenses", money_text(expense_total, cur))
        p.kpi_card(6, 5, 6, "Net savings", money_text(net, cur))
        p.kpi_card(6, 8, 9, "Left to spend", money_text(f"{budget_total}-{expense_total}", cur))
        p.kpi_card(6, 10, 11, "Savings rate", percent_text(safe_ratio(f"({net})", income_total)))
        self._red_when(ws, theme, "E7:F7", f"({net})<0")
        self._red_when(ws, theme, "H7:I7", f"({budget_total}-{expense_total})<0")

        # Budget vs actual by category (left)
        p.section_heading(9, 2, 6, "Budget vs actual")
        log_amounts = f"$K${C.m_log_first}:$K${C.m_log_last}"
        log_categories = f"$I${C.m_log_first}:$I${C.m_log_last}"
        budget_cols = (
            Column("Category", CellKind.LABEL),
            Column(_money_header("Budget"), CellKind.INPUT, MONEY_FORMAT, "right"),
            Column(_money_header("Actual"), CellKind.CALC, MONEY_FORMAT, "right"),
            Column(_money_header("Remaining"), CellKind.CALC, MONEY_FORMAT, "right"),
            Column("% Used", CellKind.CALC, PERCENT_FORMAT, "right"),
        )

        def budget_row(r: int, i: int):
            cat = sheet_ref(CATEGORIES, f"B{C.cat_expense_first + i}")
            budget = sheet_ref(CATEGORIES, f"C{C.cat_expense_first + i}")
            return [
                f'=IF({cat}="","",{cat})',
                f"=N({budget})",
                f'=IF($B{r}="",0,SUMIFS({log_amounts},{log_categories},$B{r}))',
                f"=N(C{r})-D{r}",
                f"={safe_ratio(f'D{r}', f'C{r}')}",
            ]

        def budget_total_row(r: int, t):
            return ["Total", f"=SUM({t.range(1)})", f"=SUM({log_amounts})",
                    f"=C{r}-D{r}", f"={safe_ratio(f'D{r}', f'C{r}')}"]

        bt = p.write_table(10, 2, budget_cols, N_EXPENSE, budget_row, budget_total_row)
        assert bt.first_row == C.m_budget_first and bt.total_row == C.m_budget_total
        p.highlight_negative(f"E{bt.first_row}:E{bt.total_row}")
        p.highlight_above(f"F{bt.first_row}:F{bt.total_row}", 1)
        p.number_rule(f"C{bt.first_row}:C{bt.last_row}")
        uncategorised = f"ROUND({expense_total}-SUM($D${bt.first_row}:$D${bt.last_row}),2)"
        hint = (f'=IF({uncategorised}>0,"Note: "&{cur}&TEXT({uncategorised},"#,##0.00")'
                f'&" in the log has no matching category. Pick one from the list.","")')
        p.text_block(C.m_hint_row, 2, 6, hint, size=9, italic=True, colour=brand.negative, height=18)

        # Income (left, below)
        p.section_heading(C.m_income_header - 1, 2, 6, "Income")
        income_cols = (
            Column("Source", CellKind.LABEL),
            Column(_money_header("Expected"), CellKind.INPUT, MONEY_FORMAT, "right"),
            Column(_money_header("Actual"), CellKind.INPUT, MONEY_FORMAT, "right"),
            Column(_money_header("Difference"), CellKind.CALC, MONEY_FORMAT, "right"),
            Column("% Received", CellKind.CALC, PERCENT_FORMAT, "right"),
        )

        def income_row(r: int, i: int):
            source_name = INCOME_SOURCES[i]
            src = sheet_ref(CATEGORIES, f"B{C.cat_income_first + i}")
            typical = sheet_ref(CATEGORIES, f"C{C.cat_income_first + i}")
            expected = f"=N({typical})"
            actual = None
            if sample:
                if source_name in sample.income_expected_overrides:
                    expected = sample.income_expected_overrides[source_name]
                actual = sample.income_actual.get(source_name)
            return [f'=IF({src}="","",{src})', expected, actual,
                    f"=N(D{r})-N(C{r})", f"={safe_ratio(f'N(D{r})', f'C{r}')}"]

        def income_total_row(r: int, t):
            return ["Total", f"=SUM({t.range(1)})", f"=SUM({t.range(2)})",
                    f"=D{r}-C{r}", f"={safe_ratio(f'D{r}', f'C{r}')}"]

        it = p.write_table(C.m_income_header, 2, income_cols, N_INCOME, income_row, income_total_row)
        assert it.total_row == C.m_income_total
        p.highlight_negative(f"E{it.first_row}:E{it.total_row}")
        p.number_rule(f"C{it.first_row}:D{it.last_row}")

        # Spending chart + notes (left, bottom)
        chart_heading = C.m_income_total + 2
        p.section_heading(chart_heading, 2, 6, "Where your money went")
        chart_first, chart_last = chart_heading + 1, chart_heading + 18
        chart = doughnut_chart(
            theme,
            Reference(ws, min_col=2, min_row=bt.first_row, max_row=bt.last_row),
            Reference(ws, min_col=4, min_row=bt.first_row, max_row=bt.last_row),
            brand.chart_palette, point_count=N_EXPENSE, title="Actual spending")
        place_chart(ws, chart, 2, chart_first, 6, chart_last)
        notes_heading = chart_last + 2
        p.section_heading(notes_heading, 2, 6, "Notes")
        p.lined_notes(notes_heading + 1, 2, 6, C.m_log_total, sample.notes if sample else None)

        # Expense log (right)
        p.section_heading(9, 8, 11, "Expense log")
        log_cols = (
            Column("Date", CellKind.INPUT, SHORT_DATE_FORMAT, "left"),
            Column("Category", CellKind.INPUT),
            Column("Description", CellKind.INPUT),
            Column(_money_header("Amount"), CellKind.INPUT, MONEY_FORMAT, "right"),
        )
        expenses = sample.expenses if sample else ()

        def log_row(r: int, i: int):
            if i < len(expenses):
                e = expenses[i]
                return [e.day, e.category, e.description, e.amount]
            return [None, None, None, None]

        def log_total_row(r: int, t):
            return ["Total", "", f'=COUNT({t.range(3)})&" transactions"', f"=SUM({t.range(3)})"]

        if len(expenses) > LOG_ROWS:
            raise ValueError(f"{month}: {len(expenses)} sample expenses exceed the {LOG_ROWS}-row log")
        lt = p.write_table(10, 8, log_cols, LOG_ROWS, log_row, log_total_row)
        assert lt.first_row == C.m_log_first and lt.total_row == C.m_log_total
        category_list = sheet_ref(CATEGORIES, f"B{C.cat_expense_first}") + ":" + \
            f"$B${C.cat_expense_first + N_EXPENSE - 1}"
        p.dropdown(lt.range(1, absolute=False), f"={category_list}", title="Category",
                   message="Please pick a category from the list (edit the list on the Categories tab).")
        p.date_rule(lt.range(0, absolute=False))
        p.number_rule(lt.range(3, absolute=False), message="Please enter the amount as a positive number.")

        p.freeze("A11")
        p.protect()
        p.print_setup(f"A1:L{last_row}")

    # ------------------------------------------------------------------ Dashboard
    def _dashboard(self, ws, theme: Theme, goals: goals_sheet.GoalsLayout,
                   debt: debt_sheet.DebtLayout, bills: bills_sheet.BillLayout) -> None:
        p = SheetPainter(ws, theme)
        brand = theme.brand
        last_row = C.d_cat_total + 1
        p.paint_canvas(last_row, 15)
        # Wide columns give the dashboard a ~16:10 shape, so hero.png fills its frame
        widths = {letter: 16 for letter in "BCDEFGIJKLMN"}
        widths.update({"A": 3, "H": 3, "O": 3})
        p.set_widths(widths)
        # Thin spacer rows above each section heading
        spacers = (C.d_charts[0][0] - 2, C.d_charts[1][0] - 2, C.d_extras_heading - 1, C.d_table_header - 2)
        p.set_heights({1: 14, 5: 14, **{row: 10 for row in spacers}})
        p.title_band(2, 2, 14, f'={_year()}&" Budget Dashboard"',
                     f"{self.hero_marker}: income, spending and savings in one view.",
                     tag=brand_tag(theme))

        cur = _currency()
        mt = C.d_month_total
        p.kpi_card(6, 2, 4, "Total income", money_text(f"$C${mt}", cur))
        p.kpi_card(6, 5, 7, "Total expenses", money_text(f"$D${mt}", cur))
        p.kpi_card(6, 9, 11, "Net savings", money_text(f"$E${mt}", cur))
        p.kpi_card(6, 12, 14, "Savings rate", percent_text(safe_ratio(f"$E${mt}", f"$C${mt}")))
        self._red_when(ws, theme, "I7:K7", f"$E${mt}<0")

        mtab, ctab = self._dashboard_tables(p)
        self._dashboard_charts(p, ws, theme, mtab, ctab)

        # Goals, debt & bills strip (linked to their tabs)
        row = C.d_extras_heading
        p.section_heading(row, 2, 14, self.hero_crop_marker)
        cards = row + 1
        p.kpi_card(cards, 2, 4, "Goals progress", percent_text(goals.overall_progress),
                   footer=progress_bar(goals.overall_progress), footer_is_bar=True)
        p.kpi_card(cards, 5, 7, "Saved toward goals", money_text(goals.total_saved, cur),
                   footer=f'="of "&{cur}&TEXT({goals.total_target},"#,##0")&" target  {MIDDLE_DOT}  "&{goals.reached_text}')
        p.kpi_card(cards, 9, 11, "Debt-free by", f"={debt.debt_free_text}",
                   footer=f'={cur}&TEXT({debt.total_balance},"#,##0")&" owed  {MIDDLE_DOT}  "&{debt.strategy}&" plan"')
        p.kpi_card(cards, 12, 14, "Bills paid this year", percent_text(bills.paid_share),
                   footer=progress_bar(bills.paid_share), footer_is_bar=True)

        p.protect()
        p.print_setup(f"A1:O{last_row}")

    def _dashboard_tables(self, p: SheetPainter):
        """Monthly and category summary tables; they also feed the charts."""
        p.section_heading(C.d_table_header - 1, 2, 7, "Monthly summary")
        month_cols = (
            Column("Month", CellKind.LABEL),
            Column(_money_header("Income"), CellKind.CALC, MONEY_WHOLE_FORMAT, "right"),
            Column(_money_header("Expenses"), CellKind.CALC, MONEY_WHOLE_FORMAT, "right"),
            Column(_money_header("Net"), CellKind.CALC, MONEY_WHOLE_FORMAT, "right"),
            Column("Saved %", CellKind.CALC, PERCENT_FORMAT, "right"),
            Column(_money_header("Total Saved"), CellKind.CALC, MONEY_WHOLE_FORMAT, "right"),
        )

        def month_row(r: int, i: int):
            m = MONTHS[i]
            return [m[:3], f"={sheet_ref(m, f'D{C.m_income_total}')}",
                    f"={sheet_ref(m, f'K{C.m_log_total}')}", f"=C{r}-D{r}",
                    f"={safe_ratio(f'E{r}', f'C{r}')}", f"=SUM($E${C.d_month_first}:E{r})"]

        def month_total(r: int, t):
            return ["Year", f"=SUM({t.range(1)})", f"=SUM({t.range(2)})", f"=SUM({t.range(3)})",
                    f"={safe_ratio(f'E{r}', f'C{r}')}", f"=G{t.last_row}"]

        mtab = p.write_table(C.d_table_header, 2, month_cols, 12, month_row, month_total)
        assert mtab.total_row == C.d_month_total
        p.highlight_negative(f"E{mtab.first_row}:E{mtab.total_row}")
        p.highlight_negative(f"G{mtab.first_row}:G{mtab.total_row}")

        p.section_heading(C.d_table_header - 1, 9, 14, "Category summary")
        cat_cols = (
            Column("Category", CellKind.LABEL, span=2),
            Column(_money_header("Budget"), CellKind.CALC, MONEY_WHOLE_FORMAT, "right"),
            Column(_money_header("Actual"), CellKind.CALC, MONEY_WHOLE_FORMAT, "right"),
            Column(_money_header("Remaining"), CellKind.CALC, MONEY_WHOLE_FORMAT, "right"),
            Column("% Used", CellKind.CALC, PERCENT_FORMAT, "right"),
        )

        def across_months(column: str, row: int) -> str:
            return "=" + "+".join(sheet_ref(m, f"{column}{row}") for m in MONTHS)

        def cat_row(r: int, i: int):
            cat = sheet_ref(CATEGORIES, f"B{C.cat_expense_first + i}")
            month_row_no = C.m_budget_first + i
            return [f'=IF({cat}="","",{cat})', across_months("C", month_row_no),
                    across_months("D", month_row_no), f"=K{r}-L{r}", f"={safe_ratio(f'L{r}', f'K{r}')}"]

        def cat_total(r: int, t):
            return ["Total", f"=SUM({t.range(1)})", f"=$D${C.d_month_total}",
                    f"=K{r}-L{r}", f"={safe_ratio(f'L{r}', f'K{r}')}"]

        ctab = p.write_table(C.d_table_header, 9, cat_cols, N_EXPENSE, cat_row, cat_total)
        assert ctab.total_row == C.d_cat_total
        p.highlight_negative(f"M{ctab.first_row}:M{ctab.total_row}")
        p.highlight_above(f"N{ctab.first_row}:N{ctab.total_row}", 1)
        return mtab, ctab

    @staticmethod
    def _dashboard_charts(p: SheetPainter, ws, theme: Theme, mtab, ctab) -> None:
        brand = theme.brand
        months_ref = Reference(ws, min_col=2, min_row=mtab.first_row, max_row=mtab.last_row)
        cats_ref = Reference(ws, min_col=9, min_row=ctab.first_row, max_row=ctab.last_row)

        def col_ref(col: int, table) -> Reference:
            return Reference(ws, min_col=col, min_row=table.first_row, max_row=table.last_row)

        (top_first, top_last), (bottom_first, bottom_last) = C.d_charts
        p.section_heading(top_first - 1, 2, 7, "Income vs expenses")
        place_chart(ws, column_chart(theme, months_ref, [
            SeriesSpec("Income", col_ref(3, mtab), brand.primary),
            SeriesSpec("Expenses", col_ref(4, mtab), brand.accent),
        ]), 2, top_first, 7, top_last)

        p.section_heading(top_first - 1, 9, 14, "Spending by category")
        place_chart(ws, doughnut_chart(theme, cats_ref, col_ref(12, ctab), brand.chart_palette,
                                       point_count=N_EXPENSE, title="Actual spending"),
                    9, top_first, 14, top_last)

        p.section_heading(bottom_first - 1, 2, 7, "Savings growth")
        place_chart(ws, area_chart(theme, months_ref, SeriesSpec("Total saved", col_ref(7, mtab), brand.primary),
                                   fill_colour=brand.primary_tint), 2, bottom_first, 7, bottom_last)

        p.section_heading(bottom_first - 1, 9, 14, "Budget vs actual by category")
        # Listed Actual-first: the top-to-bottom category axis reverses series order,
        # so each pair (and the legend) reads Budget then Actual
        place_chart(ws, column_chart(theme, cats_ref, [
            SeriesSpec("Actual", col_ref(12, ctab), brand.primary),
            SeriesSpec("Budget", col_ref(11, ctab), brand.muted_series),
        ], horizontal=True), 9, bottom_first, 14, bottom_last)

    @staticmethod
    def _red_when(ws, theme: Theme, cell_range: str, condition: str) -> None:
        """Turn a KPI value red when `condition` (a formula) is true."""
        font = theme.highlight_font(theme.brand.negative)
        ws.conditional_formatting.add(cell_range, FormulaRule(formula=[condition], font=font))


def brand_tag(theme: Theme) -> str:
    return theme.brand.shop_name.upper()
