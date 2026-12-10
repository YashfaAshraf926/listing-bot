"""Verify a generated workbook: recalculate every formula with LibreOffice and
report any cell that ends up as an error (#REF!, #DIV/0!, #VALUE!, ...).
"""
from __future__ import annotations

import logging
import tempfile
from dataclasses import dataclass
from pathlib import Path

from openpyxl import load_workbook
from openpyxl.workbook import Workbook

from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

ERROR_VALUES = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!", "#NULL!")


@dataclass(frozen=True)
class FormulaError:
    sheet: str
    cell: str
    value: str
    formula: str

    def __str__(self) -> str:
        return f"{self.sheet}!{self.cell} = {self.value}  (formula: {self.formula})"


def _is_error(value: object) -> bool:
    if not isinstance(value, str):
        return False
    return value in ERROR_VALUES or value.startswith("Err:") or value.startswith("#ERR")


def recalculated_copy(xlsx_path: Path, out_dir: Path, office: LibreOffice) -> Path:
    """Let LibreOffice open, recalculate and re-save the workbook (values cached)."""
    return office.convert(xlsx_path, out_dir, "xlsx")


def find_errors(original: Workbook, recalculated: Workbook) -> list[FormulaError]:
    """Compare formula cells in `original` with their computed values."""
    errors: list[FormulaError] = []
    for ws in original.worksheets:
        values_ws = recalculated[ws.title]
        for row in ws.iter_rows():
            for cell in row:
                if cell.data_type != "f":
                    continue
                value = values_ws[cell.coordinate].value
                if _is_error(value):
                    errors.append(FormulaError(ws.title, cell.coordinate, value, str(cell.value)))
    return errors


def check_formula_errors(xlsx_path: Path, office: LibreOffice) -> list[FormulaError]:
    """Recalculate `xlsx_path` and return every formula that evaluates to an error."""
    with tempfile.TemporaryDirectory(dir=xlsx_path.parent, prefix=".verify_") as tmp:
        calc_path = recalculated_copy(xlsx_path, Path(tmp), office)
        original = load_workbook(xlsx_path)
        recalculated = load_workbook(calc_path, data_only=True)
        try:
            errors = find_errors(original, recalculated)
        finally:
            recalculated.close()
            original.close()
    log.info("Formula check %s: %d error(s)", xlsx_path.name, len(errors))
    return errors
