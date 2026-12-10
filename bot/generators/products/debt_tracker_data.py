"""Debt Payoff Tracker: color themes, sample debts and a reference payoff simulation.

The simulation here is the same month-by-month method the workbook runs in formulas (hidden Calc tab):
  * the monthly budget is every listed debt's minimum payment plus the extra payment, and it stays the
    same when a debt is paid off (its minimum rolls on to the next debt: the snowball/avalanche method);
  * each month every debt gets interest (APR / 12), then its minimum (or what is left of it), then the
    rest of the budget goes to the debts in payoff order (Snowball: smallest balance first, Avalanche:
    highest APR first, Custom: the buyer's own order).
It builds the sample file's payment log (so the sample's balances are real) and lets the tests check the
workbook's numbers against an independent calculation.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field

MAX_DEBTS = 30
MAX_MONTHS = 360
SNOWBALL, AVALANCHE, CUSTOM = "Snowball", "Avalanche", "Custom"
METHODS = (SNOWBALL, AVALANCHE, CUSTOM)
DEBT_TYPES = ("Credit card", "Car loan", "Student loan", "Medical", "Personal loan", "Mortgage",
              "Store card", "Buy now pay later", "Family loan", "Other")
CURRENCIES = ("$", "€", "£", "¥", "₹", "C$", "A$", "NZ$", "CHF", "R", "R$", "₱", "₩", "₦", "kr", "zł",
              "AED", "S$", "HK$", "MX$", "₺", "₪", "฿")


@dataclass(frozen=True)
class Theme:
    key: str
    name: str             # buyer-facing, e.g. "Glacier Blue"
    band: str             # header band
    band_text: str
    tint: str             # light wash of the band (table headers, input cells)
    accent: str           # progress bar and highlights
    tab: str              # sheet tab colour


# Clean Slate palette: cloud white, glacier blue, butter yellow, soft coral, gold
CLOUD = "F7F8FA"
CARD = "FFFFFF"
INK = "1F2532"
MUTED = "6B7385"
LINE = "E3E7EE"
TRACK = "ECEFF4"
GOLD = "C9A55C"
INPUT = "FFFDF4"
GLACIER, BUTTER, CORAL = "7FA3CC", "F2CF63", "EE9A85"
SLOT_COLOURS = ("EE9A85", "7FA3CC", "F2CF63", "C9A55C", "5D7FA8", "F5B99A")   # one per donut, repeating

THEMES = (
    Theme("glacier", "Glacier Blue", "46658C", "FFFFFF", "E4ECF5", "F2CF63", "7FA3CC"),
    Theme("butter", "Butter Yellow", "F2CF63", "1F2532", "FBF3D3", "7FA3CC", "F2CF63"),
    Theme("coral", "Soft Coral", "D9735E", "FFFFFF", "FBE5DF", "F2CF63", "EE9A85"),
)
THEME_BY_KEY = {t.key: t for t in THEMES}


@dataclass(frozen=True)
class Debt:
    name: str
    kind: str
    balance: float
    apr: float            # fraction, 0.2499 = 24.99%
    minimum: float
    due_day: int
    custom_order: int | None = None


@dataclass(frozen=True)
class Payment:
    date: dt.date
    debt: str
    amount: float
    charged: float        # interest and fees added that month
    note: str = ""


@dataclass
class Sample:
    start: dt.date
    method: str
    extra: float
    currency: str
    debts: tuple[Debt, ...]
    log: list[Payment] = field(default_factory=list)


SAMPLE_DEBTS = (
    Debt("Visa Card", "Credit card", 4850, 0.2499, 145, 12),
    Debt("Car Loan", "Car loan", 14200, 0.069, 365, 5),
    Debt("Student Loan", "Student loan", 18500, 0.055, 210, 20),
    Debt("Medical Bill", "Medical", 1850, 0.0, 75, 15),
    Debt("Personal Loan", "Personal loan", 6400, 0.119, 210, 8),
    Debt("Store Card", "Store card", 1240, 0.2899, 45, 22),
    Debt("Mastercard", "Credit card", 7600, 0.2149, 190, 18),
    Debt("Rewards Card", "Credit card", 2980, 0.1999, 85, 26),
    Debt("Private Student Loan", "Student loan", 9300, 0.078, 135, 20),
    Debt("Buy Now Pay Later", "Buy now pay later", 600, 0.0, 50, 3),
    Debt("Sofa Financing", "Other", 2400, 0.0, 100, 10),
    Debt("Family Loan", "Family loan", 3000, 0.0, 100, 1),
)
SAMPLE_START = dt.date(2026, 1, 1)
SAMPLE_MONTHS_LOGGED = 11          # January to November 2026; the plan projects from December
SAMPLE_EXTRA = 300.0
SAMPLE_BONUS = {2: 250.0, 3: 650.0, 6: 150.0, 10: 400.0}   # Mar side gig, Apr tax refund, Jul, Nov bonus


def order_keys(debts: list[Debt], balances: list[float], method: str) -> list[int]:
    """Indexes of the debts with a balance, in payoff order (ties keep the list order)."""
    active = [i for i in range(len(debts)) if balances[i] > 0.005]
    if method == SNOWBALL:
        key = lambda i: (balances[i], i)
    elif method == AVALANCHE:
        key = lambda i: (-debts[i].apr, balances[i], i)
    elif method == CUSTOM:
        key = lambda i: (debts[i].custom_order if debts[i].custom_order is not None else 1000, balances[i], i)
    else:
        raise ValueError(f"Unknown payoff method '{method}'")
    return sorted(active, key=key)


def simulate(debts: list[Debt], balances: list[float], method: str, extra: float,
             months: int = MAX_MONTHS, bonus: dict[int, float] | None = None) -> dict:
    """Month-by-month payoff; returns per-month payments, interest and balances.

    `bonus` adds one-off extra payments by month index (0 = the first month), e.g. a tax refund.
    """
    order = order_keys(debts, balances, method)
    budget = sum(d.minimum for d in debts) + extra
    bal = list(balances)
    rows = []
    for month in range(months):
        owe = [b * (1 + d.apr / 12) for b, d in zip(bal, debts)]
        after = [max(0.0, o - d.minimum) for o, d in zip(owe, debts)]
        left = budget + (bonus or {}).get(month, 0.0) - (sum(owe) - sum(after))
        new = list(after)
        for i in order:
            take = min(after[i], max(0.0, left))
            new[i] = after[i] - take
            left -= take
        interest = sum(o - b for o, b in zip(owe, bal))
        pay = [o - n for o, n in zip(owe, new)]
        rows.append({"pay": pay, "interest": interest, "balances": new, "total": sum(new)})
        bal = new
    paying = sum(1 for r in rows if r["total"] > 0.005)
    return {"rows": rows, "months_with_balance": paying,
            "interest": sum(r["interest"] for r in rows), "order": order}


def build_sample() -> Sample:
    """Twelve debts paid with the Snowball method from January to November 2026 (with a payment log)."""
    debts = list(SAMPLE_DEBTS)
    sim = simulate(debts, [d.balance for d in debts], SNOWBALL, SAMPLE_EXTRA, months=SAMPLE_MONTHS_LOGGED,
                   bonus=SAMPLE_BONUS)
    log: list[Payment] = []
    running = [float(d.balance) for d in debts]          # the balance in cents, as the log adds it up
    for m, row in enumerate(sim["rows"]):
        month = dt.date(SAMPLE_START.year, SAMPLE_START.month + m, 1)
        for i, d in enumerate(debts):
            if running[i] <= 0.005 or row["pay"][i] <= 0.005:
                continue
            charged = round(running[i] * d.apr / 12, 2)
            paid_off = row["balances"][i] <= 0.005
            amount = round(running[i] + charged, 2) if paid_off else round(row["pay"][i], 2)
            note = "Paid off!" if paid_off else ("Extra payment" if amount > d.minimum + 0.005 else "")
            log.append(Payment(month.replace(day=d.due_day), d.name, amount, charged, note))
            running[i] = round(running[i] + charged - amount, 2)
    log.sort(key=lambda p: (p.date, p.debt))
    return Sample(SAMPLE_START, SNOWBALL, SAMPLE_EXTRA, "$", tuple(debts), log)


def current_balances(sample: Sample) -> list[float]:
    """Each debt's balance after the payment log (starting balance + interest charged - payments)."""
    out = []
    for d in sample.debts:
        paid = sum(p.amount for p in sample.log if p.debt == d.name)
        charged = sum(p.charged for p in sample.log if p.debt == d.name)
        out.append(max(0.0, d.balance + charged - paid))
    return out
