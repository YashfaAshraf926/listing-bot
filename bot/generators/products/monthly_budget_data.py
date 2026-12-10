"""Content for the Monthly Budget Spreadsheet: default categories and the
realistic example household used in the Sample file.

Sample data is generated from a fixed seed, so the Sample file is identical
on every run (stable tests, stable hero image).
"""
from __future__ import annotations

import datetime as dt
import random
from dataclasses import dataclass, field

from bot.generators.sheets.bill_tracker import Bill
from bot.generators.sheets.debt_payoff import SNOWBALL, Debt
from bot.generators.sheets.net_worth import Account
from bot.generators.sheets.savings_goals import Goal

INCOME_SOURCES: tuple[str, ...] = (
    "Salary", "Side Income", "Bonus", "Interest & Dividends", "Refunds & Benefits", "Other Income",
)

EXPENSE_CATEGORIES: tuple[str, ...] = (
    "Housing", "Utilities", "Groceries", "Transportation", "Insurance", "Health & Wellness",
    "Debt Payments", "Dining Out", "Entertainment", "Shopping", "Personal Care",
    "Subscriptions", "Gifts & Giving", "Travel", "Miscellaneous",
)

# Typical monthly amounts for the example household
SAMPLE_INCOME_TYPICAL: dict[str, float] = {"Salary": 4850, "Side Income": 600, "Interest & Dividends": 25}
SAMPLE_BUDGETS: dict[str, float] = {
    "Housing": 1650, "Utilities": 260, "Groceries": 620, "Transportation": 240, "Insurance": 205,
    "Health & Wellness": 110, "Debt Payments": 555, "Dining Out": 200, "Entertainment": 110,
    "Shopping": 180, "Personal Care": 75, "Subscriptions": 45, "Gifts & Giving": 80,
    "Travel": 150, "Miscellaneous": 80,
}

_NOTES = (
    "Set up an automatic transfer to savings on payday.",
    "Valentine's dinner kept to the dining budget. Utilities high from the cold snap.",
    "Annual bonus received: half to the emergency fund, half to the car loan.",
    "Tax refund arrived. Car service done; next one due in October.",
    "Concert tickets were a planned treat. Groceries came in under budget.",
    "Quiet month: no big costs. Started meal prepping on Sundays.",
    "Summer trip: flights and hotel booked with points where possible.",
    "Back to normal after the trip. Canceled one unused subscription.",
    "Sold the old sofa online. Dentist check-up done.",
    "Utilities rising: switched to an energy-saving thermostat schedule.",
    "Holiday travel booked early. Black Friday shopping stayed on the list.",
    "Holiday gifts went over plan, covered by the year-end bonus.",
)


@dataclass(frozen=True)
class Expense:
    day: dt.date
    category: str
    description: str
    amount: float


@dataclass(frozen=True)
class MonthSample:
    income_actual: dict[str, float]
    income_expected_overrides: dict[str, float]
    expenses: tuple[Expense, ...]
    notes: str


@dataclass(frozen=True)
class BudgetSample:
    income_typical: dict[str, float]
    budgets: dict[str, float]
    months: tuple[MonthSample, ...] = field(default_factory=tuple)
    goals: tuple[Goal, ...] = ()
    debts: tuple[Debt, ...] = ()
    debt_strategy: str = SNOWBALL
    bills: tuple[Bill, ...] = ()
    assets: tuple[Account, ...] = ()
    liabilities: tuple[Account, ...] = ()


# Debts match the "Debt Payments" lines in the monthly logs (150 + 285 + 120)
SAMPLE_DEBTS = (
    Debt("Credit card", 2450, 0.219, 75, 75),
    Debt("Car loan", 12800, 0.064, 285),
    Debt("Student loan", 16200, 0.045, 120),
)

# (name, due day, amount); amounts match the recurring lines in the monthly logs
_SAMPLE_BILLS = (
    ("Rent", 1, 1650), ("Music streaming", 1, 11.99), ("Gym membership", 2, 45),
    ("Video streaming", 3, 15.49), ("Electricity", 5, 115), ("Water & sewer", 8, 45),
    ("Cloud storage", 9, 2.99), ("Car insurance", 10, 128), ("Renters insurance", 10, 19),
    ("Life insurance", 10, 38), ("Home internet", 12, 65), ("Car loan", 15, 285),
    ("Mobile phone", 18, 55), ("Student loan", 20, 120), ("Credit card", 22, 150),
)
_SAMPLE_PAID_THROUGH_DAY = 12     # December: bills due after the 12th are still to pay


def _sample_bills() -> tuple[Bill, ...]:
    bills = []
    for name, day, amount in _SAMPLE_BILLS:
        paid = set(range(1, 12))
        if day <= _SAMPLE_PAID_THROUGH_DAY:
            paid.add(12)
        bills.append(Bill(name, day, amount, frozenset(paid)))
    return tuple(bills)


def _sample_goals(year: int) -> tuple[Goal, ...]:
    return (
        Goal("Emergency fund", 10000, 6400, dt.date(year + 1, 12, 31)),
        Goal("Summer vacation", 3000, 3000, dt.date(year, 6, 30)),
        Goal("New car down payment", 6000, 1850, dt.date(year + 1, 9, 1)),
        Goal("Home deposit", 25000, 4200, dt.date(year + 3, 6, 1)),
        Goal("New laptop", 1600, 950, dt.date(year + 1, 3, 31)),
        Goal("Holiday gifts", 800, 520, dt.date(year + 1, 11, 30)),
    )


class _MonthBuilder:
    """Collects one month's expenses with a seeded random source."""

    def __init__(self, year: int, month: int, rng: random.Random):
        self.year, self.month, self.rng = year, month, rng
        self.items: list[Expense] = []

    def add(self, day: int, category: str, description: str, amount: float) -> None:
        if category not in EXPENSE_CATEGORIES:
            raise ValueError(f"Unknown sample category: {category}")
        last_day = (dt.date(self.year + self.month // 12, self.month % 12 + 1, 1) - dt.timedelta(days=1)).day
        self.items.append(Expense(dt.date(self.year, self.month, min(day, last_day)),
                                  category, description, round(amount, 2)))

    def between(self, low: float, high: float) -> float:
        return round(self.rng.uniform(low, high), 2)


def _month_expenses(b: _MonthBuilder) -> None:
    m = b.month
    winter = m in (1, 2, 12)
    summer = m in (7, 8)
    b.add(1, "Housing", "Rent", 1650)
    b.add(5, "Utilities", "Electricity bill", b.between(150, 175) if winter else b.between(120, 140) if summer else b.between(88, 110))
    b.add(8, "Utilities", "Water & sewer", b.between(41, 49))
    b.add(12, "Utilities", "Home internet", 65)
    b.add(18, "Utilities", "Mobile phone plan", 55)
    for day, label in zip((3, 9, 15, 22, 28), ("Weekly grocery shop", "Farmers market", "Weekly grocery shop", "Grocery top-up", "Bulk store run")):
        b.add(day, "Groceries", label, b.between(86, 148))
    for day in (6, 16, 26):
        b.add(day, "Transportation", "Fuel", b.between(42, 58))
    b.add(19, "Transportation", "Parking", 12)
    if m == 4:
        b.add(23, "Transportation", "Car service", 165)
    if m == 10:
        b.add(21, "Transportation", "Oil change & inspection", 89)
    b.add(10, "Insurance", "Car insurance", 128)
    b.add(10, "Insurance", "Renters insurance", 19)
    b.add(10, "Insurance", "Life insurance", 38)
    b.add(2, "Health & Wellness", "Gym membership", 45)
    b.add(14, "Health & Wellness", "Pharmacy", b.between(16, 34))
    if m in (3, 9):
        b.add(24, "Health & Wellness", "Dentist check-up", 95)
    b.add(15, "Debt Payments", "Car loan payment", 285)
    b.add(20, "Debt Payments", "Student loan payment", 120)
    b.add(22, "Debt Payments", "Credit card payment", 150)
    dining = ("Coffee with friends", "Takeout night", "Lunch out", "Dinner date", "Weekend brunch")
    for i in range(3 + b.rng.randint(0, 2)):
        b.add(4 + i * 6, "Dining Out", dining[i], b.between(18, 62))
    if m == 2:
        b.add(14, "Dining Out", "Valentine's dinner", 96)
    fun = ("Cinema tickets", "Bowling night", "Museum visit", "Board game cafe")
    b.add(11, "Entertainment", fun[m % len(fun)], b.between(26, 44))
    if m == 5:
        b.add(17, "Entertainment", "Concert tickets", 118)
    shop = ("Clothing", "Home essentials", "Online order", "Kitchen restock")
    for i in range(2 + b.rng.randint(0, 1)):
        b.add(7 + i * 9, "Shopping", shop[(m + i) % len(shop)], b.between(24, 88))
    if m == 11:
        b.add(27, "Shopping", "Black Friday: winter coat", 145)
    if m % 2 == 1:
        b.add(13, "Personal Care", "Haircut", 45)
    b.add(21, "Personal Care", "Toiletries", b.between(17, 29))
    b.add(1, "Subscriptions", "Music streaming", 11.99)
    b.add(3, "Subscriptions", "Video streaming", 15.49)
    b.add(9, "Subscriptions", "Cloud storage", 2.99)
    if m <= 8:
        b.add(17, "Subscriptions", "News app", 9.99)
    b.add(25, "Gifts & Giving", "Monthly donation", 25)
    if m in (3, 6, 9):
        b.add(19, "Gifts & Giving", "Birthday gift", b.between(38, 70))
    if m == 12:
        b.add(12, "Gifts & Giving", "Holiday gifts", 385)
    if m == 7:
        b.add(2, "Travel", "Summer trip: flights", 640)
        b.add(3, "Travel", "Summer trip: hotel", 520)
    elif m == 4:
        b.add(26, "Travel", "Weekend getaway", 260)
    elif m == 11:
        b.add(24, "Travel", "Holiday travel", 210)
    misc = ("Postage", "Household repair", "Bank fee", "Dry cleaning")
    b.add(27, "Miscellaneous", misc[m % len(misc)], b.between(9, 48))


def _month_income(month: int, rng: random.Random) -> tuple[dict[str, float], dict[str, float]]:
    actual = {"Salary": 4850.0, "Side Income": round(rng.uniform(380, 860), 2),
              "Interest & Dividends": round(rng.uniform(21, 31), 2)}
    expected: dict[str, float] = {}
    if month == 3:
        expected["Bonus"], actual["Bonus"] = 1200, 1200
    if month == 12:
        expected["Bonus"], actual["Bonus"] = 1500, 1650
    if month == 4:
        actual["Refunds & Benefits"] = 640
    if month == 9:
        actual["Other Income"] = 180
    return actual, expected


def _debt_balances(debt: Debt) -> tuple[float, ...]:
    """Month-end balances for a year of payments (interest added monthly), matching Debt Payoff."""
    balance, balances = debt.balance, []
    for _ in range(12):
        balance = max(0.0, balance * (1 + debt.rate / 12) - (debt.minimum + debt.extra))
        balances.append(round(balance, 2))
    return tuple(balances)


def _sample_net_worth(rng: random.Random) -> tuple[tuple[Account, ...], tuple[Account, ...]]:
    """Assets that grow with steady saving and investing; debts that shrink with the payoff plan."""
    def grow(start: float, monthly: float, rate: float = 0.0, wobble: float = 0.0) -> tuple[float, ...]:
        value, values = start, []
        for _ in range(12):
            value = value * (1 + rate / 12) + monthly + (rng.uniform(-wobble, wobble) if wobble else 0)
            values.append(round(value, 2))
        return tuple(values)

    assets = (
        Account("Checking account", grow(3200, 0, wobble=450)),
        Account("Savings account", grow(4800, 260, rate=0.04)),
        Account("Emergency fund", grow(6400, 300, rate=0.04)),
        Account("401(k)", grow(28500, 650, rate=0.06, wobble=300)),
        Account("Roth IRA", grow(9200, 500, rate=0.06, wobble=150)),
        Account("Car value", grow(18500, -150)),
    )
    liabilities = tuple(Account(debt.name, _debt_balances(debt)) for debt in SAMPLE_DEBTS)
    return assets, liabilities


def build_sample(year: int, seed: int) -> BudgetSample:
    """Twelve months of believable household data for `year`."""
    months = []
    for month in range(1, 13):
        rng = random.Random(seed * 100 + month)
        builder = _MonthBuilder(year, month, rng)
        _month_expenses(builder)
        actual, expected = _month_income(month, rng)
        expenses = tuple(sorted(builder.items, key=lambda e: (e.day, e.category)))
        months.append(MonthSample(actual, expected, expenses, _NOTES[month - 1]))
    assets, liabilities = _sample_net_worth(random.Random(seed * 100 + 99))
    return BudgetSample(dict(SAMPLE_INCOME_TYPICAL), dict(SAMPLE_BUDGETS), tuple(months),
                        goals=_sample_goals(year), debts=SAMPLE_DEBTS, bills=_sample_bills(),
                        assets=assets, liabilities=liabilities)
