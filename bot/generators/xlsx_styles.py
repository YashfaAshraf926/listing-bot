"""Brand theme for spreadsheets: fonts, fills, borders and number formats.

All colours come from config.yaml (brand section), so every spreadsheet
product (budgets, trackers, planners) shares one consistent look.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

from bot.config import AppConfig, BrandConfig

# Number formats: zero shows as a dash so blank templates look clean, not "0.00"
MONEY_FORMAT = '#,##0.00;-#,##0.00;"-"'
MONEY_WHOLE_FORMAT = '#,##0;-#,##0;"-"'
PERCENT_FORMAT = '0%;-0%;"-"'
RATE_FORMAT = '0.00%;-0.00%;"-"'
SHORT_DATE_FORMAT = "mmm d"
LONG_DATE_FORMAT = "mmm d, yyyy"
MONTH_YEAR_FORMAT = "mmm yyyy"
INTEGER_FORMAT = '0;-0;"-"'
PROGRESS_SEGMENTS = 20          # characters in a full progress bar


class CellKind(Enum):
    """What a table cell is for; decides its look and whether it is locked."""

    INPUT = "input"    # buyer types here (unlocked, peach tint)
    CALC = "calc"      # formula or fixed label (locked, white)
    LABEL = "label"    # row label inside a table (locked, white, medium weight)
    TOTAL = "total"    # totals row (locked, green tint, bold)
    PROGRESS = "progress"  # text progress bar (locked, green blocks on a tinted track)


@dataclass(frozen=True)
class Theme:
    brand: BrandConfig
    font_name: str

    @classmethod
    def from_config(cls, config: AppConfig) -> "Theme":
        return cls(brand=config.brand, font_name=config.typography.font)

    # --- primitives -------------------------------------------------------
    def font(self, size: float = 10, *, bold: bool = False, italic: bool = False,
             colour: str | None = None) -> Font:
        return Font(name=self.font_name, size=size, bold=bold, italic=italic,
                    color=colour or self.brand.ink)

    @staticmethod
    def highlight_font(colour: str) -> Font:
        """Font for conditional formats: colour and bold only (Excel ignores or
        rejects name/size there)."""
        return Font(bold=True, color=colour)

    @staticmethod
    def fill(colour: str) -> PatternFill:
        return PatternFill(fill_type="solid", start_color=colour, end_color=colour)

    def side(self, colour: str | None = None, style: str = "thin") -> Side:
        return Side(style=style, color=colour or self.brand.border)

    @staticmethod
    def align(horizontal: str = "left", vertical: str = "center", *, wrap: bool = False,
              indent: int = 0) -> Alignment:
        return Alignment(horizontal=horizontal, vertical=vertical, wrap_text=wrap, indent=indent)

    # --- table cell looks ---------------------------------------------------
    def cell_fill(self, kind: CellKind) -> PatternFill:
        colours = {
            CellKind.INPUT: self.brand.input_fill,
            CellKind.CALC: self.brand.surface,
            CellKind.LABEL: self.brand.surface,
            CellKind.TOTAL: self.brand.primary_tint,
            CellKind.PROGRESS: self.brand.primary_tint,
        }
        return self.fill(colours[kind])

    def cell_font(self, kind: CellKind) -> Font:
        if kind is CellKind.TOTAL:
            return self.font(10, bold=True, colour=self.brand.primary)
        if kind is CellKind.PROGRESS:
            return self.font(8, colour=self.brand.primary)
        return self.font(10)

    def cell_border(self, kind: CellKind) -> Border:
        if kind is CellKind.TOTAL:
            return Border(top=self.side(self.brand.primary, "thin"),
                          bottom=self.side(self.brand.primary, "thin"))
        return Border(bottom=self.side())
