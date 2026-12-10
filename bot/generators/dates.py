"""Dates shared by all products."""
from __future__ import annotations

import datetime as dt

SHOPPING_SEASON_MONTH = 9          # from September on, shoppers buy for next year


def shopping_year(today: dt.date | None = None) -> int:
    """The year a planner, budget or calendar bought today is for."""
    today = today or dt.date.today()
    return today.year + 1 if today.month >= SHOPPING_SEASON_MONTH else today.year
