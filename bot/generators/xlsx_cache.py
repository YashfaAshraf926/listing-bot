"""Save a workbook with every formula's calculated value cached in the file.

openpyxl writes formulas without results, so previews that do not calculate (file explorers, Drive and mail
previews, quick-look viewers) show blank cells. Here LibreOffice recalculates a copy; we check it for formula
errors and then write each computed value into OUR file next to its formula. Our file keeps everything
openpyxl wrote (styles, charts, dropdowns, conditional formats, links), which a LibreOffice re-save could change.
Excel and Google Sheets still recalculate on open.
"""
from __future__ import annotations

import datetime as dt
import logging
import os
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from lxml import etree
from openpyxl import load_workbook
from openpyxl.utils.datetime import to_excel

from bot.generators.xlsx_verify import FormulaError, find_errors, recalculated_copy
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"


def sheet_parts(archive: zipfile.ZipFile) -> dict[str, str]:
    """Sheet name -> its XML part inside the package (e.g. 'xl/worksheets/sheet3.xml')."""
    workbook = etree.fromstring(archive.read("xl/workbook.xml"))
    rels = etree.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
    targets = {r.get("Id"): r.get("Target") for r in rels.iter(f"{{{PKG_REL_NS}}}Relationship")}
    out = {}
    for sheet in workbook.iter(f"{{{NS}}}sheet"):
        target = targets[sheet.get(f"{{{REL_NS}}}id")]
        path = target.lstrip("/") if target.startswith("/") else str(PurePosixPath("xl") / target)
        out[sheet.get("name")] = path
    return out


def _cached(value) -> tuple[str | None, str]:
    """(cell type attribute, <v> text) for a computed value."""
    if isinstance(value, bool):
        return "b", "1" if value else "0"
    if isinstance(value, (int, float)):
        return None, repr(float(value)) if isinstance(value, float) else str(value)
    if isinstance(value, (dt.datetime, dt.date, dt.time)):
        return None, repr(float(to_excel(value)))
    return "str", "" if value is None else str(value)


def embed_values(xlsx: Path, values_wb) -> int:
    """Write the computed values of `values_wb` (a data_only workbook) into the formula cells of `xlsx`."""
    written = 0
    fd, tmp_name = tempfile.mkstemp(dir=xlsx.parent, prefix=".cache_", suffix=".xlsx")
    os.close(fd)
    try:
        with zipfile.ZipFile(xlsx) as src, zipfile.ZipFile(tmp_name, "w", zipfile.ZIP_DEFLATED) as dst:
            by_part = {path: name for name, path in sheet_parts(src).items()}
            for item in src.infolist():
                data = src.read(item.filename)
                if item.filename in by_part:
                    ws = values_wb[by_part[item.filename]]
                    root = etree.fromstring(data)
                    for cell in root.iter(f"{{{NS}}}c"):
                        if cell.find(f"{{{NS}}}f") is None:
                            continue
                        kind, text = _cached(ws[cell.get("r")].value)
                        if kind:
                            cell.set("t", kind)
                        elif "t" in cell.attrib:
                            del cell.attrib["t"]
                        v = cell.find(f"{{{NS}}}v")
                        if v is None:
                            v = etree.SubElement(cell, f"{{{NS}}}v")
                        v.text = text
                        written += 1
                    data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone=True)
                dst.writestr(item, data)
        os.replace(tmp_name, xlsx)            # both archives are closed here (Windows locks open files)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
    return written


def recalc_and_cache(xlsx: Path, office: LibreOffice) -> list[FormulaError]:
    """Recalculate `xlsx`; if no formula errors, cache every computed value in it. Returns the errors."""
    with tempfile.TemporaryDirectory(dir=xlsx.parent, prefix=".recalc_") as tmp:
        calc = recalculated_copy(xlsx, Path(tmp), office)
        original = load_workbook(xlsx)
        values = load_workbook(calc, data_only=True)
        try:
            errors = find_errors(original, values)
            if not errors:
                count = embed_values(xlsx, values)
                log.info("Cached %d calculated values in %s", count, xlsx.name)
        finally:
            values.close()
            original.close()
    log.info("Formula check %s: %d error(s)", xlsx.name, len(errors))
    return errors
