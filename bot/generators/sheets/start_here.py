"""Reusable "Start Here" tab: settings, how-to steps, tab guide and tips."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from openpyxl.worksheet.worksheet import Worksheet

from bot.generators.xlsx_styles import CellKind, Theme
from bot.generators.xlsx_widgets import UNLOCKED, SheetPainter

SHEET_NAME = "Start Here"
_BULLET, _DOT = "•", "·"
SETTINGS_FIRST_ROW = 7


@dataclass(frozen=True)
class Setting:
    label: str
    value: Any
    hint: str
    number_format: str | None = None
    choices: Sequence[str] = ()              # dropdown values (no commas)
    date: bool = False


def build_start_here(ws: Worksheet, theme: Theme, *, title: str, subtitle: str, settings: Sequence[Setting],
                     steps: Sequence[str], tabs: Sequence[tuple[str, str]], tips: Sequence[str],
                     tag: str) -> dict[str, str]:
    """Fill `ws`; returns {setting label: cell address} for linking formulas."""
    p = SheetPainter(ws, theme)
    brand = theme.brand
    p.set_widths({"A": 3, "B": 6, "C": 30, "D": 18, "E": 40, "F": 14, "G": 3})
    p.set_heights({1: 14, 5: 14})
    p.title_band(2, 2, 6, title, subtitle, tag=tag)

    p.section_heading(6, 2, 6, "Your settings")
    cells: dict[str, str] = {}
    for i, setting in enumerate(settings):
        row = SETTINGS_FIRST_ROW + i
        p.text_block(row, 3, 3, setting.label, bold=True, height=24)
        cell = ws.cell(row=row, column=4, value=setting.value)
        cell.fill = theme.fill(brand.input_fill)
        cell.font = theme.font(11, bold=True, colour=brand.primary)
        cell.alignment = theme.align("center")
        cell.border = theme.cell_border(CellKind.INPUT)
        cell.protection = UNLOCKED
        if setting.number_format:
            cell.number_format = setting.number_format
        p.text_block(row, 5, 6, setting.hint, size=9, colour=brand.muted)
        if setting.choices:
            p.dropdown(cell.coordinate, '"' + ",".join(setting.choices) + '"', title=setting.label,
                       message=f"Please choose a {setting.label.lower()} from the list.")
        if setting.date:
            p.date_rule(cell.coordinate)
        cells[setting.label] = cell.coordinate

    row = SETTINGS_FIRST_ROW + len(settings) + 1
    p.section_heading(row, 2, 6, "How to use")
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
    for tab, purpose in tabs:
        row += 1
        p.text_block(row, 3, 3, tab, bold=True, colour=brand.primary, height=30)
        ws.cell(row=row, column=3).alignment = theme.align("left", "center", wrap=True, indent=1)
        p.text_block(row, 4, 6, purpose)

    row += 2
    p.section_heading(row, 2, 6, "Good to know")
    for tip in tips:
        row += 1
        bullet = ws.cell(row=row, column=2, value=_BULLET)
        bullet.font = theme.font(12, bold=True, colour=brand.accent)
        bullet.alignment = theme.align("center")
        p.text_block(row, 3, 6, tip, height=24)
        ws.cell(row=row, column=3).alignment = theme.align("left", "center", wrap=True, indent=1)

    row += 2
    ws.cell(row=row, column=2).fill = theme.fill(brand.input_fill)
    ws.cell(row=row, column=2).border = theme.cell_border(CellKind.INPUT)
    p.text_block(row, 3, 6, "  = a cell you can type in", size=9, colour=brand.muted, height=20)
    row += 2
    p.text_block(row, 2, 6, f"Designed by {brand.shop_name}  {_DOT}  For personal use  {_DOT}  "
                            "Thank you for your purchase!", size=9, italic=True, colour=brand.muted, height=22)
    p.paint_canvas(row + 2, 7)
    p.protect()
    p.print_setup(f"A1:G{row + 1}", landscape=False)
    return cells
