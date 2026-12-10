"""Real renders of the Debt Payoff Tracker files for listing images 02-10 (never redrawn).

LibreOffice exports each Sample workbook to PDF (one page per tab); we rasterise the tabs, or the parts we need,
at high resolution. The bonus PDF pages are rasterised straight from the delivered PDFs.
"""
from __future__ import annotations

import logging
from pathlib import Path

import pymupdf as fitz

from bot.generators.hero import SINGLE_PAGE_PDF, HeroImage, render_sheet_images
from bot.generators.products import debt_tracker as wbk
from bot.generators.products import debt_tracker_data as dd
from bot.generators.products import debt_tracker_suite as suite
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

# tab -> text found only on it
TAB_MARKERS = {"start": "HOW TO USE IT", "debts": "My Debts", "log": "Logged so far", "plan": "EXTRA PAYMENT CALCULATOR",
               "schedule": "Payment Schedule"}


def _page(pdf: fitz.Document, marker: str) -> fitz.Page:
    pages = [p for p in pdf if marker in p.get_text()]
    if len(pages) != 1:
        raise ValueError(f"Expected one tab with '{marker}', found {len(pages)}")
    return pages[0]


def _below(page: fitz.Page, text: str, rows_pt: float, last: bool = False) -> float:
    hits = page.search_for(text)
    if not hits:
        raise ValueError(f"'{text}' not found on the page")
    return hits[-1 if last else 0].y1 + rows_pt


def _centre(page: fitz.Page, text: str) -> float:
    r = page.search_for(text)[0]
    return (r.x0 + r.x1) / 2


def _save(page: fitz.Page, clip: fitz.Rect, out: Path, width_px: int) -> Path:
    zoom = width_px / clip.width
    page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), clip=clip).save(str(out))
    return out


def build_renders(folder: Path, office: LibreOffice) -> dict[str, Path]:
    work = folder / "_work" / "img"
    work.mkdir(parents=True, exist_ok=True)
    files = suite.DebtTrackerBuilder().files(folder)
    out: dict[str, Path] = {}
    # dashboards (top part) in every theme
    for t in dd.THEMES:
        path = work / f"dash_{t.key}.png"
        render_sheet_images(files[f"sample_{t.key}"], marker=wbk.HERO_MARKER, office=office, canvas_colour=dd.CLOUD,
                            images=[HeroImage(path, 3600, crop_above=wbk.HERO_CROP)])
        out[f"dash_{t.key}"] = path
    # the Glacier Blue Sample's tabs
    pdf_path = office.convert(files["sample_glacier"], work, SINGLE_PAGE_PDF)
    with fitz.open(pdf_path) as pdf:
        p = _page(pdf, TAB_MARKERS["debts"])
        out["debts"] = _save(p, fitz.Rect(0, 0, p.rect.width, _below(p, "Total", 12, last=True)), work / "debts.png", 3000)
        p = _page(pdf, TAB_MARKERS["plan"])
        out["plan"] = _save(p, fitz.Rect(0, 0, p.rect.width, _below(p, "Paying $", 14)), work / "plan.png", 2600)
        out["plan_inputs"] = _save(p, fitz.Rect(0, 0, p.rect.width, _below(p, "Extra payment each month", 10)),
                                   work / "plan_inputs.png", 2600)
        p = _page(pdf, TAB_MARKERS["schedule"])
        column = _centre(p, "Car Loan") - _centre(p, "Visa Card")
        right = _centre(p, "Mastercard") + column / 2 + 1
        out["schedule"] = _save(p, fitz.Rect(0, 0, right, _below(p, "Jun 2027", 5)), work / "schedule.png", 2600)
        p = _page(pdf, TAB_MARKERS["log"])
        out["log"] = _save(p, fitz.Rect(0, 0, p.rect.width, _below(p, "Jan 26, 2026", 5)), work / "log.png", 2000)
        p = _page(pdf, TAB_MARKERS["start"])
        out["start"] = _save(p, fitz.Rect(0, 0, p.rect.width, p.rect.height), work / "start.png", 2000)
        p = _page(pdf, TAB_MARKERS["debts"])
        out["debts_top"] = _save(p, fitz.Rect(0, 0, p.search_for("Payoff month")[0].x1 + 70, _below(p, "Car Loan", 46)),
                                 work / "debts_top.png", 2400)
    # bonus PDF pages (US Letter), every theme
    for t in dd.THEMES:
        with fitz.open(files[f"pdf_{t.key}_letter"]) as pdf:
            for i, page in enumerate(pdf):
                path = work / f"pdf_{t.key}_{i + 1}.png"
                page.get_pixmap(dpi=170).save(str(path))
                out[f"pdf_{t.key}_{i + 1}"] = path
    log.info("Listing renders: %d files in %s", len(out), work)
    return out
