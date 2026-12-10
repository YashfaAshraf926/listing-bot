"""START HERE.txt: a plain-English guide at the top of every product folder.

It names the product, its keyword data (KD, monthly searches), its status, and
what each folder contains, listing the real files found there.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from pathlib import Path

from bot.thankyou import OUTPUT_NAME as THANK_YOU_NAME
from bot.layout import (
    BLANK_DIR, BUYER_DIR, HERO_DIR, IMAGES_DIR, NOTES_DIR, SAMPLE_DIR, SOURCE_DIR, START_HERE_NAME, VIDEO_DIR,
    WORK_DIR, ProductFolder,
)

FORMATS = {
    "xlsx": "Spreadsheet: Excel (.xlsx) + Google Sheets",
    "docx": "Document: Word (.docx) + Google Docs",
    "pdf": "Printable: PDF (US Letter + A4)",
    "suite": "Card suite: Google Slides + Word (.docx) + print-ready PDFs (US Letter + A4)",
}
STATUS_MEANING = {
    "done": "finished: files, listing images, video and Google Drive upload are complete",
    "drive": "uploading to Google Drive",
    "ideas": "files, images and video are made; not uploaded to Google Drive yet",
    "media": "files are made; listing images and video are in progress",
    "files": "source files are being made",
    "failed": "the last run stopped with an error (see logs/bot.log)",
    "manual": "not built by the bot",
    "skipped": "skipped (risk flag)",
    "queued": "waiting to be built",
}
FOLDERS = (
    (f"{SOURCE_DIR}\\{BLANK_DIR}", "The files buyers get: every size, version and color, ready to fill in."),
    (f"{SOURCE_DIR}\\{SAMPLE_DIR}", "The same files filled with realistic example content (used for the images)."),
    (IMAGES_DIR, "The final Etsy listing images, in upload order{size}."),
    (VIDEO_DIR, "The Etsy listing video."),
    (HERO_DIR, "Large product renders: hero.png (16:10) and hero_full.png (the whole page)."),
    (BUYER_DIR, "The file(s) to upload to Etsy as the digital download: the Thank You PDF with the buyer link, "
                "or (products sold as direct downloads) the product PDFs themselves."),
    (NOTES_DIR, "links.txt (Google Drive links), listing_ideas.md (title and tag ideas), "
                "qa_report.md (quality review)."),
    (WORK_DIR, "The bot's working files (renders and checks). You can ignore this folder."),
)


@dataclass(frozen=True)
class KeywordFacts:
    keyword: str
    kd: float | None
    searches: int | None
    related: int = 0                 # other keywords in the same group (they become tags)


def _image_size(folder: Path) -> str:
    """", W x H px" of the folder's first PNG (listing images are square or 4:3), or "" when there is none."""
    first = min(folder.glob("*.png"), default=None) if folder.is_dir() else None
    if first is None:
        return ""
    from PIL import Image
    try:
        with Image.open(first) as im:
            return f", {im.width} x {im.height} px"
    except OSError:                                   # not a readable image yet: leave the size out
        return ""


def _number(value) -> str:
    if value is None:
        return "not in the keyword sheet"
    return f"{value:,.0f}" if isinstance(value, (int, float)) else str(value)


def render_start_here(layout: ProductFolder, *, product_name: str, fmt: str, facts: KeywordFacts, status: str,
                      today: dt.date | None = None) -> str:
    today = today or dt.date.today()
    lines = [
        product_name.upper(),
        "=" * len(product_name),
        "",
        f"Product:          {product_name}",
        f"Type:             {FORMATS.get(fmt, fmt)}",
        f"Keyword:          {facts.keyword}",
        f"KD:               {_number(facts.kd)}",
        f"Monthly searches: {_number(facts.searches)}",
    ]
    if facts.related:
        lines.append(f"Related keywords: {facts.related} more in the same group (used as tag ideas)")
    lines += [
        f"Status:           {status} ({STATUS_MEANING.get(status, status)})",
        f"Updated:          {today:%B} {today.day}, {today.year}",
        "",
        "WHAT EACH FOLDER CONTAINS",
        "-------------------------",
    ]
    for relative, meaning in FOLDERS:
        lines += ["", f"{relative}\\", f"  {meaning.format(size=_image_size(layout.root / relative))}"]
        folder = layout.root / relative
        if relative != WORK_DIR and folder.is_dir():
            files = sorted(p.name for p in folder.iterdir() if p.is_file())
            lines += [f"  - {name}" for name in files] or ["  (empty for now)"]
    lines += [
        "",
        "HOW TO LIST IT",
        "--------------",
    ]
    thank_you = (layout.buyer_dir / THANK_YOU_NAME).is_file()
    buyer_count = sum(1 for p in layout.buyer_dir.iterdir() if p.is_file()) if layout.buyer_dir.is_dir() else 0
    if thank_you and buyer_count == 1:
        download = f"2. Add the Thank You PDF from \"{BUYER_DIR}\" as the digital file buyers download."
    else:
        download = (f"2. Add every file in \"{BUYER_DIR}\" ({buyer_count} files) as the digital files buyers "
                    "download (Etsy allows 5).")
    lines += [
        f"1. Upload the 10 images from \"{IMAGES_DIR}\" in order, and the video from \"{VIDEO_DIR}\".",
        download,
        f"3. Read \"{NOTES_DIR}\\qa_report.md\" for what was checked, and \"{NOTES_DIR}\\listing_ideas.md\" "
        "for title and tag ideas.",
        "",
    ]
    return "\n".join(lines)


def write_start_here(layout: ProductFolder, **kwargs) -> Path:
    path = layout.root / START_HERE_NAME
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_start_here(layout, **kwargs), encoding="utf-8")
    return path
