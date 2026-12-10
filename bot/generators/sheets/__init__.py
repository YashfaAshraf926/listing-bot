"""Reusable, self-contained worksheet builders (savings goals, debt payoff,
bill tracker...) that any spreadsheet product can drop into its workbook."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class WorkbookLinks:
    """Absolute references to the workbook-wide settings a sheet should follow."""

    currency: str      # e.g. 'Start Here'!$D$7
    year: str          # e.g. 'Start Here'!$D$8
    brand_tag: str     # small right-aligned tag in title bands

    def money_header(self, label: str) -> str:
        """Column header that shows the chosen currency, e.g. 'Balance ($)'."""
        return f'="{label} ("&{self.currency}&")"'
