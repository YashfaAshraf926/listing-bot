"""Listing-image content for the Monthly Budget Spreadsheet.

Every number is built from the constants that build the workbook (and the
tests compare them with the generated file), so the images only claim what
the file really contains.
"""
from __future__ import annotations

from bot.generators.products import monthly_budget as mb
from bot.generators.products.monthly_budget_data import SAMPLE_DEBTS
from bot.generators.sheets import bill_tracker, debt_payoff, net_worth, savings_goals
from bot.generators.xlsx_gen import Variant
from bot.images.content import Callout, Feature, ListingContent, RenderTarget, Shot, VideoDetail

SAMPLE, BLANK = Variant.SAMPLE, Variant.BLANK
DASHBOARD_CHARTS = 4

# Screen shapes (width / height) of the mockups and preview cards
LAPTOP, TABLET, TILE = 16 / 10, 4 / 3, 1.44
# Screen renders are wide enough to be >= 2x their largest on-screen size
SCREEN_PX = 5000
ROW_PT = 19                    # table row height on the sheets (points)


def sheet_names() -> tuple[str, ...]:
    """Tabs in the workbook, in order (checked against the real file by tests)."""
    return (mb.START, mb.CATEGORIES, *mb.MONTHS, savings_goals.SHEET_NAME,
            debt_payoff.SHEET_NAME, bill_tracker.SHEET_NAME, net_worth.SHEET_NAME, mb.DASHBOARD)


def listing_content(year: int) -> ListingContent:
    product = mb.MonthlyBudgetProduct
    january = f"{mb.MONTHS[0]} {year}"          # month-tab title, unique to January's page
    last_debt = max(SAMPLE_DEBTS, key=lambda d: d.balance).name     # last row of the snowball plan
    goals_marker, debt_marker, bills_marker = (savings_goals.SUBTITLE, debt_payoff.SUBTITLE,
                                               bill_tracker.SUBTITLE)
    renders = (
        # Dashboard: only on the thumbnail (01) and in the zoom (06), plus its preview card
        RenderTarget("dashboard", SAMPLE, product.hero_marker, SCREEN_PX, crop_above=product.hero_crop_marker),
        RenderTarget("dashboard_zoom", SAMPLE, product.hero_marker, 5400, crop_from="NET SAVINGS",
                     crop_x_from="SPENDING BY CATEGORY", crop_above="SAVINGS GROWTH",
                     anchors=("NET SAVINGS", "SAVINGS RATE", "Housing")),
        # Month tab
        RenderTarget("january", SAMPLE, january, SCREEN_PX, crop_above="WHERE YOUR MONEY WENT"),
        RenderTarget("january_blank", BLANK, january, SCREEN_PX, crop_above="WHERE YOUR MONEY WENT"),
        RenderTarget("january_tablet", SAMPLE, january, SCREEN_PX, aspect=TABLET),
        RenderTarget("january_laptop", SAMPLE, january, SCREEN_PX, aspect=LAPTOP),
        # Savings Goals, Debt Payoff, Bill Tracker
        RenderTarget("goals", SAMPLE, goals_marker, SCREEN_PX),
        RenderTarget("goals_table", SAMPLE, goals_marker, SCREEN_PX, crop_from="Target Date", from_gap_pt=3,
                     crop_above="This year you have saved"),
        RenderTarget("debt_tile", SAMPLE, debt_marker, SCREEN_PX, aspect=TILE),
        RenderTarget("debt_laptop", SAMPLE, debt_marker, SCREEN_PX, aspect=LAPTOP),
        RenderTarget("debt_tablet", SAMPLE, debt_marker, SCREEN_PX, aspect=TABLET),
        # Plan: header + filled rows + 2 empty rows (ends on a row border)
        RenderTarget("debt_plan", SAMPLE, debt_marker, SCREEN_PX, crop_from="Own Payment", from_gap_pt=3,
                     crop_until=last_debt, until_pad_pt=4 + 2 * ROW_PT),
        RenderTarget("bills", SAMPLE, bills_marker, SCREEN_PX),
        # Complete table down to the "Still to pay" total row
        RenderTarget("bills_table", SAMPLE, bills_marker, SCREEN_PX, crop_from="Due Day", from_gap_pt=3,
                     crop_until="Still to pay"),
        # Start Here
        RenderTarget("start_here_tile", SAMPLE, mb.START_SUBTITLE, SCREEN_PX, aspect=TILE),
        RenderTarget("net_worth_tile", SAMPLE, net_worth.SUBTITLE, SCREEN_PX, aspect=TILE),
        RenderTarget("start_here_laptop", SAMPLE, mb.START_SUBTITLE, SCREEN_PX, aspect=LAPTOP),
        RenderTarget("settings", SAMPLE, mb.START_SUBTITLE, 3200, crop_from="YOUR SETTINGS",
                     crop_above="WHAT'S INSIDE"),
    )
    n_months, n_categories = len(mb.MONTHS), mb.N_EXPENSE
    return ListingContent(
        title=product.name,
        format_kicker="Excel & Google Sheets Template",
        renders=renders,
        hero_render="dashboard",
        highlights=(f"{n_months} monthly budget tabs", "Auto-updating dashboard",
                    "Savings, debt & bill trackers"),
        included=(
            Shot("dashboard", "Yearly Dashboard", f"KPIs + {DASHBOARD_CHARTS} live charts"),
            Shot("january", f"{n_months} Monthly Tabs", "Budget vs actual + expense log"),
            Shot("goals", "Savings Goals", f"Up to {savings_goals.GOAL_ROWS} goals"),
            Shot("debt_tile", "Debt Payoff", "Snowball or avalanche"),
            Shot("bills", "Bill Tracker", f"Up to {bill_tracker.BILL_ROWS} bills"),
            Shot("net_worth_tile", "Net Worth", "Assets, debts + monthly trend"),
        ),
        included_note=f"{len(sheet_names())} tabs  ·  Blank + Sample versions  ·  .xlsx file",
        features_render="january_tablet",
        features=(
            Feature("calculator", "Formulas do the math", "Totals, budgets and savings rate update as you type."),
            Feature("chart", f"{DASHBOARD_CHARTS} live dashboard charts",
                    "Income, spending, savings growth, budget vs actual."),
            Feature("alert", "Overspending in red", "See at a glance which categories are over budget."),
            Feature("target", "Goals, debt & bills",
                    "Progress bars, snowball or avalanche, monthly bill ticks."),
        ),
        scene_headline="Your Money, Beautifully Organized",
        scene_laptop_render="debt_laptop",
        scene_phone_render="bills",
        steps=(
            Feature("download", "Purchase & Download", "Instant digital download after purchase."),
            Feature("file", "Open Your File", "In Excel, or make your own copy in Google Sheets."),
            Feature("edit", "Start Budgeting", "Type in the peach cells. Everything else is automatic."),
        ),
        steps_preview_render="start_here_laptop",
        zoom_headline="See Where Your Money Goes",
        zoom_render="dashboard_zoom",
        callouts=(
            Callout("NET SAVINGS", "Net savings, calculated for you"),
            Callout("SAVINGS RATE", "Savings rate updates live"),
            Callout("Housing", f"{n_categories} spending categories, color-coded"),
        ),
        compare_headline="Sample + Blank Versions Included",
        sample_render="january",
        blank_render="january_blank",
        details_headline="Goals, Debt & Bills Built In",
        details=(
            Shot("goals_table", "Savings Goals", "Progress bars + monthly amount needed"),
            Shot("debt_plan", "Debt Payoff", "Snowball or avalanche payoff plan"),
            Shot("bills_table", "Bill Tracker", "Tick each bill as you pay it"),
        ),
        compat_headline="Works in Excel & Google Sheets",
        apps=("Microsoft Excel", "Google Sheets", "LibreOffice Calc"),
        compat_note=".xlsx file  ·  Instant download  ·  Print-ready tabs",
        device_renders=("january_laptop", "debt_tablet", "goals"),
        edit_headline="Easy to Make It Your Own",
        editable=("Choose your currency symbol", "Set your budget year",
                  f"Rename all {n_categories} spending categories", "Set monthly budgets and income",
                  "Add your goals, debts and bills"),
        edit_flow=("Click the link in your PDF", "Make your own copy", "Edit in Google Sheets"),
        edit_render="settings",
        edit_render_note="Peach cells are for typing",
        video_details=(VideoDetail("dashboard", "pan"), VideoDetail("goals", "zoom", (0.42, 0.62))),
    )
