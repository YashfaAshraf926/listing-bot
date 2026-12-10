"""Blueprint Slate: the Gantt Chart Template's own design system (CLAUDE.md Rule 4).

Slate + teal from the brand palette, gold for milestones and "today", cool
white canvas, Trebuchet MS headings with Arial text, a header with clickable
tab navigation, left-ruled stat tiles and ruled section labels. None of the
Budget's green title bands, gold-topped cards or cream canvas.
"""
from __future__ import annotations

from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from bot.generators.xlsx_styles import Theme

HEADING_FONT, BODY_FONT = "Trebuchet MS", "Arial"     # both ship with Excel, Google Sheets and LibreOffice

# brand palette (config chart_palette) roles for this product
SLATE, TEAL, GOLD, BLUE_SLATE = "41505A", "4F8A8B", "D9AE4E", "5E6F7A"
INK, MUTED, RULE = "26323A", "6B7880", "D5DDE1"
CANVAS, PANEL, INPUT = "FFFFFF", "F3F6F7", "E5F0F0"     # white page, cool panel, teal-tint input cells
TODAY_TINT, LATE, LATE_TINT, OK = "FBF0D5", "A3472E", "F6E3DC", "2F6B45"


THEME_COLORS = {
    "primary": SLATE, "accent": TEAL, "ink": INK, "muted": MUTED, "border": RULE, "canvas": CANVAS,
    "surface": "FFFFFF", "input_fill": INPUT, "primary_tint": "E3EDED", "accent_tint": TODAY_TINT,
    "positive": OK, "negative": LATE,
}


def gantt_theme(brand) -> Theme:
    """The shared widgets (tables, dropdowns, rules) drawn in this product's colors and fonts."""
    return Theme(brand=brand.model_copy(update=THEME_COLORS), font_name=BODY_FONT)


def _font(size: float, *, bold: bool = False, colour: str = INK, heading: bool = False, italic: bool = False) -> Font:
    return Font(name=HEADING_FONT if heading else BODY_FONT, size=size, bold=bold, italic=italic, color=colour)


def _fill(colour: str) -> PatternFill:
    return PatternFill(fill_type="solid", start_color=colour, end_color=colour)


def _width(ws, col: int) -> float:
    width = ws.column_dimensions[get_column_letter(col)].width
    return width if width else 8.43


def header(ws, *, title: str, subtitle: str, last_col: int, tabs: tuple[str, ...], current: str,
           nav_col: int = 2, tab_width: float = 14) -> None:
    """Rows 2-3 (title and subtitle start in column `nav_col`): a slate title band with a big white title; row 4: a tab bar where each tab merges
    enough columns to be at least `tab_width` wide (clickable); row 5: a teal strip."""
    for row, height in ((1, 8), (2, 38), (3, 20), (4, 24), (5, 5)):
        ws.row_dimensions[row].height = height
    for row in (2, 3):
        for c in range(2, last_col + 1):
            ws.cell(row=row, column=c).fill = _fill(SLATE)
    title_cell = ws.cell(row=2, column=nav_col, value=title)
    title_cell.font = _font(24, bold=True, colour="FFFFFF", heading=True)
    title_cell.alignment = Alignment(vertical="center", indent=1)
    sub = ws.cell(row=3, column=nav_col, value=subtitle)
    sub.font = _font(10, colour="CFE3E2")
    sub.alignment = Alignment(vertical="top", indent=1)
    col = nav_col
    for tab in tabs:
        first, width = col, 0.0
        while width < tab_width:
            width += _width(ws, col)
            col += 1
        on = tab == current
        for c in range(first, col):
            ws.cell(row=4, column=c).fill = _fill(TEAL if on else PANEL)
        ws.cell(row=4, column=col - 1).border = Border(right=Side(style="thick", color="FFFFFF"))
        if col - 1 > first:
            ws.merge_cells(start_row=4, start_column=first, end_row=4, end_column=col - 1)
        cell = ws.cell(row=4, column=first, value=tab)
        cell.hyperlink = f"#'{tab}'!A1"
        cell.font = _font(9, bold=True, colour="FFFFFF" if on else SLATE)
        cell.alignment = Alignment(horizontal="center", vertical="center")
    for c in range(2, max(last_col, col - 1) + 1):
        ws.cell(row=5, column=c).fill = _fill(TEAL)


def stat_tile(ws, row: int, col: int, label: str, value: str, *, last_col: int | None = None,
              number_format: str | None = None) -> None:
    """Two-row tile with a teal rule on the left: small caps label, big value."""
    last_col = last_col or col
    if last_col > col:
        ws.merge_cells(start_row=row, start_column=col, end_row=row, end_column=last_col)
        ws.merge_cells(start_row=row + 1, start_column=col, end_row=row + 1, end_column=last_col)
    for r in (row, row + 1):
        for c in range(col, last_col + 1):
            ws.cell(row=r, column=c).fill = _fill(PANEL)
        ws.cell(row=r, column=col).border = Border(left=Side(style="thick", color=TEAL))
    head = ws.cell(row=row, column=col, value=label.upper())
    head.font = _font(8, bold=True, colour=MUTED)
    head.alignment = Alignment(indent=1, vertical="bottom")
    cell = ws.cell(row=row + 1, column=col, value=value)
    cell.font = _font(17, bold=True, colour=SLATE, heading=True)
    cell.alignment = Alignment(indent=1, vertical="center", horizontal="left")
    if number_format:
        cell.number_format = number_format
    ws.row_dimensions[row].height = 18
    ws.row_dimensions[row + 1].height = 30


def section(ws, row: int, col: int, last_col: int, text: str, *, colour: str = "E3EFEE") -> None:
    """Section band: tinted fill with a thick teal edge on the left and slate heading text."""
    for c in range(col, last_col + 1):
        ws.cell(row=row, column=c).fill = _fill(colour)
    cell = ws.cell(row=row, column=col, value=text)
    cell.font = _font(11, bold=True, colour=SLATE, heading=True)
    cell.alignment = Alignment(vertical="center", indent=1)
    cell.border = Border(left=Side(style="thick", color=TEAL))
    ws.row_dimensions[row].height = 24


def note(ws, row: int, col: int, text: str, *, size: float = 9, colour: str = MUTED, bold: bool = False) -> None:
    cell = ws.cell(row=row, column=col, value=text)
    cell.font = _font(size, colour=colour, bold=bold)
    cell.alignment = Alignment(vertical="center")


def swatch(ws, row: int, col: int, colour: str, label: str, *, symbol: str = "") -> None:
    """Legend item: a colored cell (optionally with a symbol) and its label."""
    cell = ws.cell(row=row, column=col, value=symbol or None)
    cell.fill = _fill(colour)
    cell.font = _font(9, bold=True, colour=GOLD if symbol else INK)
    cell.alignment = Alignment(horizontal="center", vertical="center")
    note(ws, row, col + 1, label)


def white_canvas(ws, last_row: int, last_col: int) -> None:
    """Hide gridlines on a white page (the cool look; the Budget uses a cream canvas)."""
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 90
    for row in ws.iter_rows(min_row=1, max_row=last_row, min_col=1, max_col=last_col):
        for cell in row:
            if cell.fill.fill_type is None:
                cell.fill = _fill(CANVAS)
