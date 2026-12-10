"""Month palettes for the Printable Calendar, picked to match the owner's watercolor garlands.

The art itself is the owner's (assets/calendar_art, prepared by calendar_owner_art). Each
month has its own accent, a deep shade for small text and a wash and soft tone for tints;
front and back pages use the "Garden Rose" year palette, which matches the cover frame.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class MonthTheme:
    """One month's colors (hex without '#')."""
    name: str
    accent: str            # headings, header row, holiday names
    deep: str              # small text on white (>= 4.5:1 contrast)
    wash: str              # light tint (weekend columns)
    soft: str              # stronger tint (page background mix, listing images)


THEMES: tuple[MonthTheme, ...] = (
    MonthTheme("January", "4F86B5", "2F5F8A", "EEF4FA", "E2ECF6"),     # icy blue, red berries
    MonthTheme("February", "C8506A", "9C2F49", "FCEFF2", "F9E1E7"),    # roses and hearts
    MonthTheme("March", "3F9157", "26703D", "EEF7F0", "E0F0E4"),       # clover green, gold
    MonthTheme("April", "8C67B8", "64438F", "F4F0FA", "E9E1F5"),       # tulips, pastel eggs
    MonthTheme("May", "D9644A", "AC4127", "FDF2EE", "FAE4DD"),         # peonies, watering can
    MonthTheme("June", "E0A11B", "8F6300", "FEF8E8", "FCEFC9"),        # sunflowers, lemons
    MonthTheme("July", "2F5597", "1F3D73", "F0F4FB", "E2EAF6"),        # picnic, fireworks
    MonthTheme("August", "1E98A3", "0F6B75", "EAF7F7", "D6EFEF"),      # beach, watermelon
    MonthTheme("September", "C0632D", "92461A", "FBF3EA", "F6E5D3"),   # apples, books
    MonthTheme("October", "D86A24", "A3470C", "FDF1E7", "FAE2CF"),     # pumpkins, maple
    MonthTheme("November", "A65A32", "7E3D1C", "F9F1EA", "F1E1D3"),    # harvest, pie
    MonthTheme("December", "2E7356", "1E5640", "EEF6F1", "DEEEE5"),    # pine, ornaments
)

# Front and back pages (cover, contents, goals ...): brand "Garden Rose", like the cover frame
YEAR_THEME = MonthTheme("Year", "B4475F", "8E3047", "FBF6F1", "F5E9E4")


def theme(month: int) -> MonthTheme:
    if not 1 <= month <= 12:
        raise ValueError(f"month must be 1..12, got {month}")
    return THEMES[month - 1]
