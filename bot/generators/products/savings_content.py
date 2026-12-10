"""Savings Challenge Bundle: every challenge, tracker page, paper size and sample entry (one source of truth).

The printable PDFs, the Google Sheets tracker and the listing images all read these constants, so every
count and amount shown in the images is the one in the files.

Amounts are stored in cents. Each challenge's amounts add up exactly to its goal (tests check it); the
grid order is a fixed shuffle (seeded), the way color-in challenges mix their amounts.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

PRODUCT_NAME = "Savings Challenge Printable Bundle"
STEM = "Savings-Challenge"

# --- design system (Rule 4: the bundle's own look) ------------------------------------------------------
SAGE = "6F8B71"            # accent: calm sage
SAGE_DEEP = "3E5A46"       # headings, filled cells
SAGE_TINT = "EDF2EC"       # grid panels (light: little ink)
SAGE_LINE = "B9C9B9"
GOLD = "B7892F"            # brand gold: rules, goal seals
GOLD_TINT = "F5ECD8"
INK = "2A2F2B"
MUTED = "6B716C"
PAPER = "FFFDF8"           # warm white page (prints clean on any paper)
HAND = "34465F"            # sample "handwriting" ink (blue-black pen)
FONTS = {"serif": {"semibold": "ListingSerif-SemiBold.ttf", "regular": "ListingSerif-Regular.ttf",
                   "italic": "ListingSerif-Italic.ttf"},
         "sans": {"regular": "Jost-Regular.ttf", "medium": "Jost-Medium.ttf", "semibold": "Jost-SemiBold.ttf"},
         "hand": {"regular": "PlaywriteUSTrad-Regular.ttf"}}


@dataclass(frozen=True)
class Pastel:
    """One challenge's soft accent: panel tint, cell line, progress fill, deep shade (titles, colored-in cells)."""
    name: str
    tint: str
    line: str
    fill: str
    deep: str

    @property
    def css(self) -> str:
        return f"--tint: #{self.tint}; --line: #{self.line}; --sage: #{self.fill}; --deep: #{self.deep};"


PASTELS = (Pastel("blush", "FCEDEE", "EFC3C8", "E8A1AA", "B0566A"),
           Pastel("peach", "FEF1E7", "F5CDB0", "F2AE82", "B4643A"),
           Pastel("butter", "FFF8DF", "F3E1A0", "EFCF62", "93731A"),
           Pastel("mint", "E9F6EF", "B4E0CA", "86CBA9", "2F7D5B"),
           Pastel("lilac", "F2ECF9", "D3C2EA", "B79DDC", "6E5096"),
           Pastel("sky", "E8F2FB", "B6D5EF", "86B8E2", "336E9F"))
PASTEL = {p.name: p for p in PASTELS}


def pastel(i: int) -> Pastel:
    return PASTELS[i % len(PASTELS)]


@dataclass(frozen=True)
class Paper:
    key: str
    label: str
    w: float               # inches
    h: float
    margin: float          # print-safe margin, inches
    scale: float           # type scale (A5 is a cash-binder page: slightly smaller type)
    min_cell: float        # smallest color-in cell, pt (A5: 0.39 in, still easy to color)


LETTER = Paper("letter", "US Letter", 8.5, 11, 0.6, 1.0, 33)
A4 = Paper("a4", "A4", 8.27, 11.69, 0.6, 1.0, 33)
A5 = Paper("a5", "A5", 5.83, 8.27, 0.42, 0.78, 28)
PAPERS = (LETTER, A4, A5)
MIN_AMOUNT_PT = 8.5


# --- challenges -----------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Challenge:
    key: str
    title: str
    group: str
    icon: str              # line icon (printables/savings/icons.html)
    shape: str             # circle | envelope | tile | coin (calm shapes, never childish)
    amounts: tuple[int, ...]   # cents, in grid order; 0 = blank cell (buyer writes the amount)
    blurb: str             # one line under the title
    unit: str = "amount"   # what one cell is: envelope, week, day, payment ...
    fields: tuple[str, ...] = ("Start date", "Target date", "Saving for")
    custom: bool = False   # blank amounts: the buyer writes their own
    in_cents: bool = False # cell labels in cents (365 day penny challenge: 1¢ ... 365¢)

    @property
    def short(self) -> str:
        """Title for the contents list (its group already says "challenge")."""
        return self.title.replace(" Savings Challenge", "").replace(" Challenge", "").replace(":", " ·")

    def label(self, cents: int) -> str:
        if not cents:
            return ""
        return f"{cents}¢" if self.in_cents else money(cents)

    @property
    def goal(self) -> int:
        return sum(self.amounts)

    @property
    def cells(self) -> int:
        return len(self.amounts)


def _mix(key: str, parts: list[tuple[int, int]]) -> tuple[int, ...]:
    """(dollar amount, count) pairs -> cents in a fixed shuffled order."""
    cells = [d * 100 for d, n in parts for _ in range(n)]
    random.Random(key).shuffle(cells)
    return tuple(cells)


def _dollars(seq) -> tuple[int, ...]:
    return tuple(d * 100 for d in seq)


GROUPS = ("Classic Challenges", "Money Goals", "Life Goals", "Low Income Friendly", "Trackers & Create Your Own")

CHALLENGES: tuple[Challenge, ...] = (
    # Classic
    Challenge("env100", "100 Envelope Challenge", GROUPS[0], "envelope", "envelope", _dollars(range(1, 101)),
              "Number 100 envelopes $1 to $100 and fill one at a time.", "envelope"),
    Challenge("env50", "50 Envelope Challenge", GROUPS[0], "envelope", "envelope", _dollars(range(1, 51)),
              "The shorter envelope challenge: $1 to $50.", "envelope"),
    Challenge("week52", "52 Week Challenge", GROUPS[0], "calendar", "tile", _dollars(range(1, 53)),
              "Save $1 in week 1, $2 in week 2 ... $52 in week 52.", "week"),
    Challenge("week52r", "52 Week Reverse Challenge", GROUPS[0], "calendar", "tile", _dollars(range(52, 0, -1)),
              "Start with $52 while motivation is high, end with $1.", "week"),
    Challenge("week26", "26 Week Challenge", GROUPS[0], "calendar", "tile", _dollars(range(5, 131, 5)),
              "One amount every payday for six months: $5 to $130.", "payday"),
    Challenge("day365", "365 Day Penny Challenge", GROUPS[0], "coins", "tile", tuple(range(1, 366)),
              "1 cent on day 1, 2 cents on day 2 ... $3.65 on day 365.", "day", in_cents=True),
    Challenge("month12", "12 Month Challenge", GROUPS[0], "calendar", "circle",
              _dollars((50, 75, 100, 125, 150, 100, 75, 100, 125, 150, 75, 75)),
              "One amount a month for a calm, steady year.", "month"),
    # Money goals
    Challenge("save1k", "$1,000 Savings Challenge", GROUPS[1], "coins", "circle",
              _mix("save1k", [(5, 9), (10, 9), (15, 9), (20, 6), (25, 4), (30, 5), (40, 4), (50, 4)]),
              "50 amounts from $5 to $50."),
    Challenge("save2k", "$2,000 Savings Challenge", GROUPS[1], "coins", "circle",
              _mix("save2k", [(10, 10), (20, 8), (25, 8), (30, 10), (40, 10), (50, 6), (60, 4), (75, 4)]),
              "60 amounts from $10 to $75."),
    Challenge("save5k", "$5,000 Savings Challenge", GROUPS[1], "coins", "circle",
              _mix("save5k", [(10, 9), (20, 11), (25, 10), (30, 10), (40, 11), (50, 16), (75, 16), (100, 17)]),
              "100 amounts from $10 to $100."),
    Challenge("save10k", "$10,000 Savings Challenge", GROUPS[1], "coins", "circle",
              _mix("save10k", [(25, 16), (50, 15), (75, 15), (100, 13), (125, 15), (150, 13), (200, 13)]),
              "100 amounts from $25 to $200."),
    Challenge("save500", "$500 Savings Challenge", GROUPS[1], "coins", "circle",
              _mix("save500", [(5, 12), (10, 11), (15, 7), (20, 5), (25, 5)]),
              "40 amounts from $5 to $25."),
    # Life goals
    Challenge("emergency", "Emergency Fund Challenge", GROUPS[2], "shield", "tile",
              _mix("emergency", [(20, 7), (25, 8), (30, 7), (40, 8), (50, 8), (60, 8), (75, 6), (100, 8)]),
              "A $3,000 cushion for the unexpected.", fields=("Start date", "Target date", "Kept at")),
    Challenge("vacation", "Vacation Fund Challenge", GROUPS[2], "plane", "circle",
              _mix("vacation", [(10, 8), (20, 8), (25, 8), (30, 8), (40, 8), (50, 6), (75, 8), (100, 6)]),
              "Save $2,500 for the trip, paid in cash.", fields=("Start date", "Trip date", "Destination")),
    Challenge("house", "House Down Payment Challenge", GROUPS[2], "house", "tile",
              _mix("house", [(100, 20), (150, 20), (200, 20), (250, 20), (300, 20)]),
              "100 steps to a $20,000 down payment.", fields=("Start date", "Target date", "Dream home")),
    Challenge("christmas", "Christmas Fund Challenge", GROUPS[2], "gift", "circle",
              _mix("christmas", [(5, 8), (10, 7), (15, 8), (20, 8), (25, 4), (30, 5), (40, 4), (50, 4)]),
              "$1,000 for gifts, food and travel: no December debt.", fields=("Start date", "By", "Gift list total")),
    Challenge("car", "Car Fund Challenge", GROUPS[2], "car", "tile",
              _mix("car", [(10, 9), (20, 11), (25, 10), (30, 10), (40, 11), (50, 16), (75, 16), (100, 17)]),
              "$5,000 toward a car, repairs or a bigger down payment."),
    Challenge("wedding", "Wedding Fund Challenge", GROUPS[2], "rings", "circle",
              _mix("wedding", [(25, 12), (50, 12), (75, 12), (100, 12), (125, 12), (150, 10), (200, 10)]),
              "$8,000 for the big day.", fields=("Start date", "Wedding date", "Venue")),
    Challenge("baby", "Baby Fund Challenge", GROUPS[2], "heart", "circle",
              _mix("baby", [(10, 10), (20, 8), (25, 8), (30, 10), (40, 10), (50, 6), (60, 4), (75, 4)]),
              "$2,000 for the nursery and the first months.", fields=("Start date", "Due date", "Saving for")),
    Challenge("birthday", "Birthday Fund Challenge", GROUPS[2], "gift", "circle",
              _mix("birthday", [(5, 10), (10, 10), (15, 10)]),
              "$300 for birthdays and celebrations all year."),
    Challenge("school", "Back to School Fund", GROUPS[2], "book", "tile",
              _mix("school", [(5, 12), (10, 11), (15, 7), (20, 5), (25, 5)]),
              "$500 for supplies, clothes and fees."),
    Challenge("pet", "Pet Fund Challenge", GROUPS[2], "paw", "circle",
              _mix("pet", [(5, 9), (10, 8), (15, 9), (20, 6), (25, 4), (30, 4)]),
              "$600 for vet visits and care.", fields=("Start date", "Target date", "Pet's name")),
    # Low income
    Challenge("low100", "$100 Savings Challenge", GROUPS[3], "coins", "circle",
              _mix("low100", [(1, 5), (2, 5), (4, 5), (5, 5), (8, 5)]),
              "Small steps: 25 amounts from $1 to $8."),
    Challenge("low250", "$250 Savings Challenge", GROUPS[3], "coins", "circle",
              _mix("low250", [(2, 5), (5, 9), (10, 9), (15, 7)]),
              "30 amounts from $2 to $15."),
    Challenge("lowenv", "100 Envelope Challenge: Half Size", GROUPS[3], "envelope", "envelope",
              tuple(range(50, 5001, 50)), "The 100 envelopes at half the amounts: 50 cents to $50.", "envelope"),
    Challenge("low52", "52 Week Challenge: Low Income", GROUPS[3], "calendar", "tile", tuple(range(50, 2601, 50)),
              "50 cents more each week: $0.50 to $26.", "week"),
    # Trackers + create your own
    Challenge("debt", "Debt Payoff Tracker", GROUPS[4], "chain", "tile", _dollars([100] * 50),
              "Color one box for every $100 paid off.", "payment",
              fields=("Debt", "Starting balance", "Interest rate")),
    Challenge("own50", "Create Your Own: 50", GROUPS[4], "pencil", "circle", (0,) * 50,
              "Write your own amounts in the 50 circles.", custom=True,
              fields=("Saving for", "Goal amount", "Target date")),
    Challenge("own100", "Create Your Own: 100", GROUPS[4], "pencil", "tile", (0,) * 100,
              "Write your own amounts in the 100 boxes.", custom=True,
              fields=("Saving for", "Goal amount", "Target date")),
)
BY_KEY = {c.key: c for c in CHALLENGES}
CHALLENGE_COUNT = len(CHALLENGES) + 1          # + the No-Spend Month (its own page type)
NO_SPEND = "No-Spend Month Challenge"

ENVELOPE_CATEGORIES = (
    "Groceries", "Gas", "Dining Out", "Entertainment", "Household", "Personal Care", "Clothing", "Gifts",
    "Kids", "Pets", "Medical", "Car Repairs", "Birthdays", "Christmas", "Vacation", "Emergency Fund",
    "Subscriptions", "Home Repairs", "Date Night", "Savings", "Coffee", "Hobbies", "School", "Fun Money",
)


def money(cents: int, *, short: bool = True) -> str:
    """$5, $1,378, $0.50, $667.95 (US style)."""
    if cents % 100 == 0 and short:
        return f"${cents // 100:,}"
    return f"${cents / 100:,.2f}"


# --- sample ("filled in") data --------------------------------------------------------------------------

SAMPLE_FIELDS = {"Start date": "Jan 4, 2027", "Target date": "Dec 31, 2027", "Saving for": "Our first home",
                 "Trip date": "Jul 14, 2027", "Destination": "Lisbon", "Kept at": "Savings account",
                 "Dream home": "3 bed, garden", "By": "Dec 1, 2027", "Gift list total": "$860",
                 "Wedding date": "Sep 18, 2027", "Venue": "Oak Hill Farm", "Due date": "Aug 2, 2027",
                 "Pet's name": "Juniper", "Debt": "Visa card", "Starting balance": "$5,000",
                 "Interest rate": "21.9%", "Goal amount": "$1,200"}


def sample_done(c: Challenge) -> set[int]:
    """Cells colored in on the Sample: about 40% of them, in a natural (not left-to-right) order."""
    idx = list(range(c.cells))
    random.Random(f"done-{c.key}").shuffle(idx)
    return set(idx[: round(c.cells * 0.4)])


SAMPLE_GOALS = (
    ("Emergency fund", "Peace of mind", 300000, "Dec 2027"),
    ("Lisbon trip", "10th anniversary", 250000, "Jul 2027"),
    ("Christmas", "Gifts in cash", 100000, "Dec 2027"),
    ("House deposit", "Our first home", 2000000, "Jun 2029"),
    ("New laptop", "Side business", 120000, "Mar 2027"),
)
SAMPLE_MONTHS = (42000, 38500, 45000, 51000, 39000, 47500, 61000, 44000, 52500, 48000, 55000, 70000)
YEAR_GOAL = 600000
SAMPLE_LOG = (("Jan 4", "100 Envelope", 2300), ("Jan 6", "Emergency fund", 5000), ("Jan 11", "52 Week", 200),
              ("Jan 15", "Payday transfer", 15000), ("Jan 18", "100 Envelope", 6700), ("Jan 22", "Sold old bike", 8500),
              ("Jan 25", "52 Week", 400), ("Jan 29", "Payday transfer", 15000), ("Feb 1", "Christmas fund", 2500),
              ("Feb 5", "Cash back", 1240), ("Feb 8", "52 Week", 500), ("Feb 12", "Payday transfer", 15000))
SINKING_FUNDS = (("Car insurance", 90000, 4), ("Holiday gifts", 60000, 6), ("Annual memberships", 24000, 7),
                 ("Back to school", 30000, 3), ("Home repairs", 100000, 2), ("Vet and pets", 40000, 5))
NO_SPEND_DONE = {1, 2, 3, 5, 6, 8, 9, 10, 12, 13, 14, 15, 16, 19, 20, 21}


@dataclass(frozen=True)
class Words:
    sample: bool
    name: str = ""

    def field(self, label: str) -> str:
        return SAMPLE_FIELDS.get(label, "") if self.sample else ""


BLANK = Words(False)
SAMPLE = Words(True)

