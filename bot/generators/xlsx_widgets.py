"""Reusable spreadsheet building blocks: title bands, KPI cards, tables,
dropdowns, conditional highlights, protection and print setup.

Products compose these instead of styling cells by hand, so every
spreadsheet product looks and behaves the same way.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable, Sequence

from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Border, Protection
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.worksheet import Worksheet

from bot.generators.xlsx_styles import PROGRESS_SEGMENTS, CellKind, Theme

UNLOCKED = Protection(locked=False)
FULL_BLOCK = "█"   # in Arial (WGL4), so bars render without font fallback
_PLAIN_SHEET_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_LOOKS_LIKE_CELL = re.compile(r"^[A-Za-z]{1,3}[0-9]+$")


# --- formula helpers --------------------------------------------------------

def sheet_ref(sheet: str, cell: str, *, absolute: bool = True) -> str:
    """Cross-sheet reference like 'Start Here'!$C$9 (quotes only when needed)."""
    if absolute:
        col = "".join(ch for ch in cell if ch.isalpha())
        row = "".join(ch for ch in cell if ch.isdigit())
        cell = f"${col}${row}"
    if _PLAIN_SHEET_NAME.match(sheet) and not _LOOKS_LIKE_CELL.match(sheet):
        name = sheet
    else:
        name = "'" + sheet.replace("'", "''") + "'"
    return f"{name}!{cell}"


def money_text(expression: str, currency_ref: str) -> str:
    """Formula showing an amount with the buyer's chosen currency symbol, e.g. -$1,250."""
    return (f'=IF(({expression})<0,"-","")&{currency_ref}'
            f'&TEXT(ABS({expression}),"#,##0")')


def percent_text(expression: str) -> str:
    return f'=TEXT({expression},"0%")'


def progress_bar(fraction: str, segments: int = PROGRESS_SEGMENTS) -> str:
    """Text progress bar (full blocks, in Arial) that works in Excel, Google
    Sheets and LibreOffice alike; `fraction` is clamped to 0..1."""
    return f'=REPT("{FULL_BLOCK}",ROUND(MAX(0,MIN(1,N({fraction})))*{segments},0))'


def safe_ratio(numerator: str, denominator: str) -> str:
    """Division that returns 0 instead of #DIV/0! when the denominator is empty/zero."""
    return f"IF(N({denominator})=0,0,{numerator}/{denominator})"


# --- table description ------------------------------------------------------

@dataclass(frozen=True)
class Column:
    header: str                       # plain text or a formula starting with "="
    kind: CellKind
    number_format: str | None = None
    horizontal: str = "left"
    span: int = 1                     # how many grid columns this column covers (merged)


@dataclass(frozen=True)
class TablePosition:
    header_row: int
    first_row: int
    last_row: int
    total_row: int | None
    column_letters: tuple[str, ...]   # first grid column of each table column

    def range(self, column_index: int, *, absolute: bool = True) -> str:
        letter = self.column_letters[column_index]
        if absolute:
            return f"${letter}${self.first_row}:${letter}${self.last_row}"
        return f"{letter}{self.first_row}:{letter}{self.last_row}"

    def cell(self, column_index: int, row: int) -> str:
        return f"{self.column_letters[column_index]}{row}"


RowBuilder = Callable[[int, int], Sequence[Any]]   # (excel_row, index) -> values per column


class SheetPainter:
    """Draws branded components onto one worksheet."""

    def __init__(self, ws: Worksheet, theme: Theme):
        self.ws = ws
        self.theme = theme
        self.brand = theme.brand

    # --- grid -----------------------------------------------------------------
    def set_widths(self, widths: dict[str, float]) -> None:
        for letter, width in widths.items():
            self.ws.column_dimensions[letter].width = width

    def set_heights(self, heights: dict[int, float]) -> None:
        for row, height in heights.items():
            self.ws.row_dimensions[row].height = height

    def paint_canvas(self, last_row: int, last_col: int) -> None:
        """Fill the working area with the cream page colour and hide gridlines.

        Only cells without a fill are painted, so it is safe to call before or
        after drawing components (it never covers a title band or a card).
        """
        fill = self.theme.fill(self.brand.canvas)
        for row in self.ws.iter_rows(min_row=1, max_row=last_row, min_col=1, max_col=last_col):
            for cell in row:
                if cell.fill.fill_type is None:
                    cell.fill = fill
        self.ws.sheet_view.showGridLines = False

    def _merge(self, row: int, first_col: int, last_col: int, last_row: int | None = None) -> None:
        last_row = last_row or row
        if last_col > first_col or last_row > row:
            self.ws.merge_cells(start_row=row, start_column=first_col,
                                end_row=last_row, end_column=last_col)

    def _style_range(self, row: int, first_col: int, last_col: int, *, fill=None,
                     border: Border | None = None, last_row: int | None = None) -> None:
        for r in range(row, (last_row or row) + 1):
            for c in range(first_col, last_col + 1):
                cell = self.ws.cell(row=r, column=c)
                if fill is not None:
                    cell.fill = fill
                if border is not None:
                    cell.border = border

    # --- components ----------------------------------------------------------
    def title_band(self, row: int, first_col: int, last_col: int, title: str,
                   subtitle: str | None = None, tag: str | None = None, tag_span: int = 1) -> None:
        """Deep-green header band: big title, optional subtitle and a right-aligned tag
        (merged over `tag_span` columns when the last columns are narrow)."""
        fill = self.theme.fill(self.brand.primary)
        rows = 2 if subtitle else 1
        self._style_range(row, first_col, last_col, fill=fill, last_row=row + rows - 1)
        self.set_heights({row: 40})
        title_end = last_col - tag_span if tag else last_col
        cell = self.ws.cell(row=row, column=first_col, value=title)
        cell.font = self.theme.font(22, bold=True, colour=self.brand.surface)
        cell.alignment = self.theme.align("left", "bottom", indent=1)
        self._merge(row, first_col, title_end)
        if tag:
            tag_cell = self.ws.cell(row=row, column=title_end + 1, value=tag)
            tag_cell.font = self.theme.font(9, bold=True, colour=self.brand.accent)
            tag_cell.alignment = self.theme.align("right", "bottom", indent=1)
            self._merge(row, title_end + 1, last_col)
        if subtitle:
            self.set_heights({row + 1: 24})
            sub = self.ws.cell(row=row + 1, column=first_col, value=subtitle)
            sub.font = self.theme.font(10, colour=self.brand.soft_accent)
            sub.alignment = self.theme.align("left", "top", indent=1)
            self._merge(row + 1, first_col, last_col)
        # Thin gold rule under the band
        rule_row = row + rows
        self._style_range(rule_row, first_col, last_col, fill=self.theme.fill(self.brand.accent))
        self.set_heights({rule_row: 3})

    def section_heading(self, row: int, first_col: int, last_col: int, text: str) -> None:
        cell = self.ws.cell(row=row, column=first_col, value=text.upper())
        cell.font = self.theme.font(10, bold=True, colour=self.brand.primary)
        cell.alignment = self.theme.align("left", "bottom")
        self._style_range(row, first_col, last_col,
                          border=Border(bottom=self.theme.side(self.brand.accent, "medium")))
        self._merge(row, first_col, last_col)
        self.set_heights({row: 24})

    def kpi_card(self, row: int, first_col: int, last_col: int, label: str, value: str,
                 *, value_colour: str | None = None, footer: str | None = None,
                 footer_is_bar: bool = False) -> None:
        """White card: small caps label over a large value, gold top edge, and an
        optional third row with a short note or a progress bar."""
        last_row = row + (2 if footer else 1)
        white = self.theme.fill(self.brand.surface)
        self._style_range(row, first_col, last_col, fill=white, last_row=last_row)
        edge = self.theme.side()
        for r in range(row, last_row + 1):
            for c in range(first_col, last_col + 1):
                self.ws.cell(row=r, column=c).border = Border(
                    top=self.theme.side(self.brand.accent, "thick") if r == row else None,
                    bottom=edge if r == last_row else None,
                    left=edge if c == first_col else None,
                    right=edge if c == last_col else None)
        label_cell = self.ws.cell(row=row, column=first_col, value=label.upper())
        label_cell.font = self.theme.font(8.5, bold=True, colour=self.brand.muted)
        label_cell.alignment = self.theme.align("left", "bottom", indent=1)
        value_cell = self.ws.cell(row=row + 1, column=first_col, value=value)
        value_cell.font = self.theme.font(18, bold=True, colour=value_colour or self.brand.primary)
        value_cell.alignment = self.theme.align("left", "center", indent=1)
        self._merge(row, first_col, last_col)
        self._merge(row + 1, first_col, last_col)
        if footer:
            note = self.ws.cell(row=last_row, column=first_col, value=footer)
            if footer_is_bar:
                note.font = self.theme.font(8, colour=self.brand.accent)
                note.alignment = self.theme.align("left", "top", indent=1)
            else:
                note.font = self.theme.font(8.5, colour=self.brand.muted)
                note.alignment = self.theme.align("left", "top", indent=1)
            self._merge(last_row, first_col, last_col)
            self.set_heights({last_row: 16})

    def text_block(self, row: int, first_col: int, last_col: int, text: str, *,
                   size: float = 10, bold: bool = False, colour: str | None = None,
                   height: float | None = None, italic: bool = False) -> None:
        cell = self.ws.cell(row=row, column=first_col, value=text)
        cell.font = self.theme.font(size, bold=bold, italic=italic, colour=colour)
        cell.alignment = self.theme.align("left", "center", wrap=True)
        self._merge(row, first_col, last_col)
        if height:
            self.set_heights({row: height})

    def input_box(self, row: int, first_col: int, last_col: int, last_row: int,
                  value: Any = None) -> None:
        """A merged, unlocked area for free text (e.g. notes)."""
        fill = self.theme.fill(self.brand.input_fill)
        self._style_range(row, first_col, last_col, fill=fill, last_row=last_row)
        cell = self.ws.cell(row=row, column=first_col, value=value)
        cell.font = self.theme.font(10)
        cell.alignment = self.theme.align("left", "top", wrap=True)
        cell.protection = UNLOCKED
        self._merge(row, first_col, last_col, last_row)

    def lined_notes(self, row: int, first_col: int, last_col: int, last_row: int, value: Any = None) -> None:
        """Notes area as ruled lines (one typing row per line), so a tall notes area reads as
        a notes field rather than an empty block."""
        fill = self.theme.fill(self.brand.input_fill)
        line = Border(bottom=self.theme.side(self.brand.border))
        for r in range(row, last_row + 1):
            self._style_range(r, first_col, last_col, fill=fill, border=line)
            cell = self.ws.cell(row=r, column=first_col, value=value if r == row else None)
            cell.font = self.theme.font(10)
            cell.alignment = self.theme.align("left", "center", indent=1)
            cell.protection = UNLOCKED
            self._merge(r, first_col, last_col)

    def write_table(self, top_row: int, first_col: int, columns: Sequence[Column],
                    row_count: int, row_builder: RowBuilder | None = None,
                    total_builder: Callable[[int, "TablePosition"], Sequence[Any]] | None = None,
                    ) -> TablePosition:
        """Header row + `row_count` body rows (+ optional totals row)."""
        starts = self._column_starts(first_col, columns)
        letters = tuple(get_column_letter(s) for s in starts)
        first_row = top_row + 1
        last_row = top_row + row_count
        total_row = last_row + 1 if total_builder else None
        position = TablePosition(top_row, first_row, last_row, total_row, letters)

        header_fill = self.theme.fill(self.brand.primary)
        for column, start in zip(columns, starts):
            end = start + column.span - 1
            self._style_range(top_row, start, end, fill=header_fill)
            cell = self.ws.cell(row=top_row, column=start, value=column.header)
            cell.font = self.theme.font(9, bold=True, colour=self.brand.surface)
            cell.alignment = self.theme.align(column.horizontal, "center", indent=1)
            self._merge(top_row, start, end)
        self.set_heights({top_row: 22})

        for index in range(row_count):
            excel_row = first_row + index
            values = row_builder(excel_row, index) if row_builder else [None] * len(columns)
            self._write_row(excel_row, columns, starts, values, kind_override=None)
            self.set_heights({excel_row: 19})
        if total_builder and total_row:
            self._write_row(total_row, columns, starts, total_builder(total_row, position),
                            kind_override=CellKind.TOTAL)
            self.set_heights({total_row: 21})
        return position

    @staticmethod
    def _column_starts(first_col: int, columns: Sequence[Column]) -> list[int]:
        starts, c = [], first_col
        for column in columns:
            starts.append(c)
            c += column.span
        return starts

    def write_summary_row(self, excel_row: int, first_col: int, columns: Sequence[Column],
                          values: Sequence[Any]) -> None:
        """An extra totals-style row (e.g. 'Still to pay' under 'Paid')."""
        self._write_row(excel_row, columns, self._column_starts(first_col, columns), values,
                        kind_override=CellKind.TOTAL)
        self.set_heights({excel_row: 21})

    def _write_row(self, excel_row: int, columns: Sequence[Column], starts: Sequence[int],
                   values: Sequence[Any], kind_override: CellKind | None) -> None:
        if len(values) != len(columns):
            raise ValueError(f"row {excel_row}: expected {len(columns)} values, got {len(values)}")
        for column, start, value in zip(columns, starts, values):
            # Progress bars keep their look even inside a totals row
            kind = column.kind if column.kind is CellKind.PROGRESS else (kind_override or column.kind)
            end = start + column.span - 1
            self._style_range(excel_row, start, end, fill=self.theme.cell_fill(kind),
                              border=self.theme.cell_border(kind))
            cell = self.ws.cell(row=excel_row, column=start, value=value)
            cell.font = self.theme.cell_font(kind)
            cell.alignment = self.theme.align(column.horizontal, "center", indent=1)
            if column.number_format:
                cell.number_format = column.number_format
            if kind is CellKind.INPUT:
                for c in range(start, end + 1):
                    self.ws.cell(row=excel_row, column=c).protection = UNLOCKED
            self._merge(excel_row, start, end)

    # --- behaviour -------------------------------------------------------------
    def dropdown(self, cell_range: str, source: str, *, title: str, message: str) -> None:
        """List validation. `source` is a range formula ('=Categories!$B$5:$B$9') or '"a,b"'."""
        validation = DataValidation(type="list", formula1=source, allow_blank=True,
                                    showErrorMessage=True, errorStyle="stop",
                                    errorTitle=title, error=message)
        self.ws.add_data_validation(validation)
        validation.add(cell_range)

    def number_rule(self, cell_range: str, *, minimum: float = 0, whole: bool = False,
                    maximum: float | None = None, message: str = "Please enter a number.") -> None:
        if maximum is None:
            validation = DataValidation(type="whole" if whole else "decimal",
                                        operator="greaterThanOrEqual", formula1=str(minimum))
        else:
            validation = DataValidation(type="whole" if whole else "decimal", operator="between",
                                        formula1=str(minimum), formula2=str(maximum))
        validation.allow_blank = True
        validation.showErrorMessage = True
        validation.errorTitle = "Invalid entry"
        validation.error = message
        self.ws.add_data_validation(validation)
        validation.add(cell_range)

    def date_rule(self, cell_range: str) -> None:
        validation = DataValidation(type="date", operator="greaterThan", formula1="1",
                                    allow_blank=True, showErrorMessage=True,
                                    errorTitle="Invalid date",
                                    error="Please enter a date, e.g. 1/15/2027.")
        self.ws.add_data_validation(validation)
        validation.add(cell_range)

    def highlight_negative(self, cell_range: str) -> None:
        """Show values below zero in the brand's warm red."""
        font = self.theme.highlight_font(self.brand.negative)
        self.ws.conditional_formatting.add(
            cell_range, CellIsRule(operator="lessThan", formula=["0"], font=font))

    def highlight_text(self, cell_range: str, text: str, colour: str, *, fill: str | None = None) -> None:
        """Colour cells whose value equals `text` (e.g. "Reached", a paid tick)."""
        rule = CellIsRule(operator="equal", formula=[f'"{text}"'], font=self.theme.highlight_font(colour),
                          fill=self.theme.fill(fill) if fill else None)
        self.ws.conditional_formatting.add(cell_range, rule)

    def fill_when(self, cell_range: str, formula: str, colour: str, *, stop: bool = True) -> None:
        """Fill cells where `formula` (relative to the range's top-left cell) is true."""
        self.ws.conditional_formatting.add(
            cell_range, FormulaRule(formula=[formula], fill=self.theme.fill(colour), stopIfTrue=stop))

    def highlight_above(self, cell_range: str, threshold: float) -> None:
        font = self.theme.highlight_font(self.brand.negative)
        self.ws.conditional_formatting.add(
            cell_range, CellIsRule(operator="greaterThan", formula=[str(threshold)], font=font))

    def freeze(self, cell: str) -> None:
        self.ws.freeze_panes = cell

    def protect(self) -> None:
        """Lock formula cells without a password; buyers can still resize rows/columns."""
        protection = self.ws.protection
        protection.sheet = True
        protection.formatColumns = False
        protection.formatRows = False
        protection.formatCells = False

    def print_setup(self, area: str, *, landscape: bool = True) -> None:
        ws = self.ws
        ws.print_area = area
        ws.page_setup.orientation = "landscape" if landscape else "portrait"
        ws.page_setup.paperSize = ws.PAPERSIZE_LETTER
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.print_options.horizontalCentered = True
        ws.page_margins.left = ws.page_margins.right = 0.4
        ws.page_margins.top = ws.page_margins.bottom = 0.5
