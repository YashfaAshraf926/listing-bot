"""Pipeline stages 6-7: Google Drive upload, buyer /copy link, Thank You PDF, links.txt.

Drive layout: <Drive root folder>/<Product Name>/ with the same folders as the
local product folder (bot/layout.py):
  01 Source Files/Blank/    Google Sheet/Doc blanks, shared "anyone with the link: viewer"
                            (/copy links); for printables the folder itself is shared view-only
  01 Source Files/Sample/   the sample (as a Google file for Sheets/Docs)
  02 Listing Images/, 03 Video/, 04 Hero Images/, 05 Buyer Download/, 06 Notes/, START HERE.txt
Files from older bot versions are moved into place (IDs and buyer links stay
the same), and the bot's own files that are no longer part of the product are
moved to the Drive trash.
"""
from __future__ import annotations

import re

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import pymupdf as fitz
import requests

from bot.auth_google import get_credentials
from bot.config import AppConfig
from bot.drive import (
    DOC_MIME, FOLDER_MIME, SHEET_MIME, SLIDES_MIME, Drive, DriveError, doc_copy_url, folder_url, sheet_copy_url,
    slides_copy_url,
)
from bot.generators.package import SourceFiles
from bot.generators.products import find_entry
from bot.libreoffice import LibreOffice
from bot.thankyou import OUTPUT_NAME as THANK_YOU_NAME
from bot.thankyou import make_thank_you_pdf
from bot.layout import (
    BLANK_DIR, IMAGES_DIR, LINKS_NAME, QA_REPORT_NAME, SOURCE_DIR, START_HERE_NAME, VIDEO_NAME, WORK_DIR,
    ProductFolder,
)

log = logging.getLogger(__name__)

DEFAULT_ROOT_FOLDER = "Listing Bot Products"
LINKS_FILE_NAME = LINKS_NAME
THANK_YOU_MASTER = "Thank_You_For_Purchase.pdf"
_LINK_TIMEOUT_S = 30


@dataclass(frozen=True)
class PublishResult:
    folder_url: str
    sheet_url: str
    copy_url: str
    thank_you_pdf: Path | None     # None for direct-download products (their PDFs are the Etsy files)
    links_file: Path
    uploaded: tuple[str, ...]


ETSY_MAX_FILES, ETSY_MAX_MB = 5, 20


def etsy_safe_name(name: str) -> str:
    """'Cursive Writing - Large (A4).pdf' -> 'Cursive-Writing-Large-A4.pdf' (letters, numbers, hyphens, periods)."""
    stem, dot, ext = name.rpartition(".")
    clean = re.sub(r"[^A-Za-z0-9]+", "-", stem if dot else name).strip("-")
    return f"{clean}.{ext}" if dot else clean


def copy_buyer_files(files, buyer_dir: Path) -> list[Path]:
    """A printable-only product without its own buyer_files: its Blank files are the Etsy download, copied into
    05 Buyer Download under Etsy-safe names and checked against Etsy's limits."""
    import shutil
    files = [p for p in files if p.is_file()]
    if not files:
        raise DriveError("No blank files to sell. Run the files stage first.")
    too_big = [p.name for p in files if p.stat().st_size >= ETSY_MAX_MB * 1e6]
    if len(files) > ETSY_MAX_FILES or too_big:
        raise DriveError(f"The Etsy download must be at most {ETSY_MAX_FILES} files, each under {ETSY_MAX_MB} MB "
                         f"({len(files)} files; too big: {', '.join(too_big) or 'none'}). Bundle them into ZIPs "
                         f"(the product's buyer_files) and run again.")
    buyer_dir.mkdir(parents=True, exist_ok=True)
    out = []
    for path in files:
        target = buyer_dir / etsy_safe_name(path.name)
        shutil.copy2(path, target)
        out.append(target)
    return out


def is_direct_download(builder, convert_to: str | None, companions: dict) -> bool:
    """Owner rule (permanent): a printable-only product (no Google file for the buyer: nothing converted, no
    companion workbook) is sold as its own files and never gets a Thank You PDF. Products with a Google file keep
    the Thank You PDF, because it carries the buyer's /copy link. Exception (owner, Nov 28, 2026): a printable that
    sells a Drive folder (folder_download, e.g. more papers than fit in 5 Etsy files) gets a Thank You PDF that
    links to its view-only Blank folder."""
    if getattr(builder, "folder_download", False):
        return False
    return bool(getattr(builder, "direct_download", False)) or (not convert_to and not companions)


def root_folder_name() -> str:
    name = os.environ.get("DRIVE_ROOT_FOLDER_NAME", "").strip() or DEFAULT_ROOT_FOLDER
    if len(name) > 100 or any(ch in name for ch in "/\\"):
        raise DriveError(f"DRIVE_ROOT_FOLDER_NAME '{name}' is not a valid folder name.")
    return name


def _get(session: requests.Session, url: str) -> requests.Response:
    try:
        return session.get(url, allow_redirects=True, timeout=_LINK_TIMEOUT_S,
                           headers={"User-Agent": "Mozilla/5.0 (link check)"})
    except requests.RequestException as exc:
        raise DriveError(f"Could not open {url}. Check the internet connection. Details: {exc}") from exc


def check_link_opens(url: str, session: requests.Session | None = None) -> int:
    """PRD 8.2/11: the buyer /copy link opens, and the sheet really is public.

    Google sends anonymous visitors of a /copy link to its sign-in page (a
    buyer must be signed in to copy), so a 200 there alone proves little.
    The same file's /edit page (or a shared folder) must also open for an
    anonymous visitor without a sign-in redirect, which only happens when shared.
    """
    session = session or requests.Session()
    copy_response = _get(session, url)
    if copy_response.status_code != 200:
        raise DriveError(f"The buyer link {url} did not open (HTTP {copy_response.status_code}).")
    view_url = url.rsplit("/copy", 1)[0] + "/edit" if url.endswith("/copy") else url
    view = _get(session, view_url)
    if view.status_code != 200 or "accounts.google.com" in view.url:
        raise DriveError("The buyer file is not visible to buyers (it asks for a sign-in). "
                         "Check its sharing is 'Anyone with the link: Viewer'.")
    return copy_response.status_code


def write_links(path: Path, view_url: str, buyer_url: str, drive_folder_url: str,
                label: str = "Google Sheet (Blank, shared view-only)",
                other_links: dict[str, str] | None = None) -> Path:
    others = "".join(f"{name}:\n{url}\n\n" for name, url in (other_links or {}).items())
    path.write_text(
        f"{label}:\n"
        f"{view_url}\n\n"
        "Buyer link (this is in the Thank You PDF):\n"
        f"{buyer_url}\n\n"
        + (f"Other versions (buyer /copy links, also in the product's guide):\n{others}" if others else "")
        + "Google Drive folder:\n"
        f"{drive_folder_url}\n",
        encoding="utf-8",
    )
    return path


GOOGLE_PDF_DIR = Path(WORK_DIR) / "google_docs"


def missing_fonts(wanted, used) -> list[str]:
    """Families not embedded in Google's PDF. Google drops spaces in embedded names
    ("Cormorant Garamond" -> "CormorantGaramond-Bold"), so compare without spaces."""
    names = [n.lower().replace(" ", "") for n in used]
    return [f for f in wanted if not any(f.lower().replace(" ", "") in n for n in names)]
DOC_FONTS = ("Georgia", "Arial")


def check_google_doc(drive: Drive, meta: dict, expected_pages: int, out_dir: Path) -> Path:
    """Google's own PDF of a converted doc must have the same page count as the Word file
    (no overflow from different font metrics) and keep the template's fonts."""
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = out_dir / f"{meta['name']}.pdf"
    pdf_path.write_bytes(drive.export_pdf(meta["id"], meta["name"]))
    with fitz.open(pdf_path) as pdf:
        pages = len(pdf)
        fonts = {font[3] for page in pdf for font in page.get_fonts()}
    if pages != expected_pages:
        raise DriveError(f"'{meta['name']}' has {pages} pages in Google Docs instead of {expected_pages}; "
                         f"a page overflows after conversion. See {pdf_path}.")
    missing = missing_fonts(DOC_FONTS, fonts)
    if missing:
        raise DriveError(f"'{meta['name']}' lost the font(s) {', '.join(missing)} in Google Docs. See {pdf_path}.")
    log.info("Google Docs conversion OK: %s (%d pages)", meta["name"], pages)
    return pdf_path


SLIDES_FONTS = ("Pinyon", "Jost", "Cormorant", "Playfair")


TOO_LARGE_TO_EXPORT = "too large to be exported"     # Google's 10 MB export limit (exportSizeLimitExceeded)


def _squash(text: str) -> str:
    return " ".join(text.split()).lower()


def deck_texts(pptx_path: Path) -> list[str]:
    """Every text box's text in our .pptx (the editable fields Google must keep)."""
    from pptx import Presentation
    deck = Presentation(str(pptx_path))
    return [sh.text_frame.text for slide in deck.slides for sh in slide.shapes
            if sh.has_text_frame and sh.text_frame.text.strip()]


def check_google_slides_text(drive: Drive, meta: dict, source: Path, out_dir: Path) -> Path:
    """A deck too large for Google's PDF export (full-page art on every slide): its text export must hold every
    text box of our .pptx, so no editable field was lost in the conversion."""
    txt_path = out_dir / f"{meta['name']}.txt"
    text = drive.export_text(meta["id"], meta["name"])
    txt_path.write_text(text, encoding="utf-8")
    have = _squash(text)
    wanted = deck_texts(source)
    missing = [t for t in wanted if _squash(t) not in have]
    if missing:
        raise DriveError(f"'{meta['name']}' lost {len(missing)} of {len(wanted)} text boxes in Google Slides "
                         f"(e.g. {missing[0][:40]!r}). See {txt_path}.")
    log.info("Google Slides conversion OK (text check: too large for a PDF export): %s (%d text boxes)",
             meta["name"], len(wanted))
    return txt_path


def check_google_slides(drive: Drive, meta: dict, expected_pages: int, out_dir: Path,
                        fonts: tuple[str, ...] = SLIDES_FONTS, source: Path | None = None) -> Path:
    """Google's own PDF of a converted deck: every slide is there and the fonts survived the conversion. A deck over
    Google's export limit (`source`: our .pptx) is checked through its text export instead."""
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = out_dir / f"{meta['name']}.pdf"
    try:
        pdf_bytes = drive.export_pdf(meta["id"], meta["name"])
    except DriveError as exc:
        if TOO_LARGE_TO_EXPORT not in str(exc) or source is None:
            raise
        return check_google_slides_text(drive, meta, source, out_dir)
    pdf_path.write_bytes(pdf_bytes)
    with fitz.open(pdf_path) as pdf:
        pages = len(pdf)
        used = {font[3] for page in pdf for font in page.get_fonts()}
    if pages != expected_pages:
        raise DriveError(f"'{meta['name']}' has {pages} slides in Google Slides instead of {expected_pages}. "
                         f"See {pdf_path}.")
    missing = missing_fonts(fonts, used)
    if missing:
        raise DriveError(f"'{meta['name']}' lost the font(s) {', '.join(missing)} in Google Slides. See {pdf_path}.")
    log.info("Google Slides conversion OK: %s (%d slides)", meta["name"], pages)
    return pdf_path


def drive_from_config(interactive: bool | None = None) -> Drive:
    """Drive client. Unattended runs (LISTING_BOT_UNATTENDED=1) never open a browser: they fail fast instead."""
    if interactive is None:
        interactive = os.environ.get("LISTING_BOT_UNATTENDED") != "1"

    def provider(force_new_sign_in: bool):
        if force_new_sign_in:
            from bot.auth_google import TOKEN_PATH
            TOKEN_PATH.unlink(missing_ok=True)
        return get_credentials(interactive=interactive)
    return Drive(provider)


@dataclass(frozen=True)
class FormatPlan:
    """How a format is delivered to buyers (always view-only, never edit access)."""

    convert_to: str | None           # Google file type for Blank/Sample, None = upload as-is
    copy_url: Callable[[str], str] | None
    link_label: str


FORMATS = {
    "xlsx": FormatPlan(SHEET_MIME, sheet_copy_url, "Google Sheet (Blank, shared view-only)"),
    "docx": FormatPlan(DOC_MIME, doc_copy_url, "Google Doc (Blank, shared view-only)"),
    "pdf": FormatPlan(None, None, "Buyer download folder (shared view-only)"),
    # Card suites: the editable decks become Google Slides (US Letter first: the Thank You PDF links to it)
    "suite": FormatPlan(SLIDES_MIME, slides_copy_url, "Google Slides deck (shared view-only)"),
}


# Earlier versions of the bot used these Drive names; on the next upload they are moved
# (never re-created), so file IDs and buyer links stay the same.
LEGACY_FOLDERS = {"images": (IMAGES_DIR,), "Buyer files": (SOURCE_DIR, BLANK_DIR)}
LEGACY_RENAMES = {"Etsy_Listing_Video.mp4": VIDEO_NAME}


class DriveTree:
    """The product's Drive folder, mirroring the local folder structure (bot/layout.py)."""

    def __init__(self, drive: Drive, product_id: str):
        self.drive, self.product_id = drive, product_id
        self._ids: dict[tuple[str, ...], str] = {(): product_id}

    def folder(self, *parts: str) -> str:
        parts = tuple(parts)
        if parts not in self._ids:
            self._ids[parts] = self.drive.ensure_folder(parts[-1], self.folder(*parts[:-1]))
        return self._ids[parts]

    def folder_for(self, path: Path, root: Path) -> str:
        return self.folder(*path.parent.relative_to(root).parts)

    def adopt_legacy(self, places: dict[str, tuple[str, ...]]) -> None:
        """Move what older versions put elsewhere into the new structure, keeping every file ID.

        places: Drive name -> folder parts where that file belongs now.
        """
        drive, root = self.drive, self.product_id
        for old, parts in LEGACY_FOLDERS.items():
            found = drive.find(old, root, FOLDER_MIME)
            if found and not drive.find(parts[-1], self.folder(*parts[:-1]), FOLDER_MIME):
                drive.move(found["id"], old, to_parent=self.folder(*parts[:-1]), from_parent=root,
                           new_name=parts[-1])
                self._ids[parts] = found["id"]
        for meta in drive.list_files(root):
            name = LEGACY_RENAMES.get(meta["name"], meta["name"])
            if name in places and places[name]:
                drive.move(meta["id"], meta["name"], to_parent=self.folder(*places[name]), from_parent=root,
                           new_name=name if name != meta["name"] else None)

    def trash_stale(self, uploaded: dict[str, set[str]]) -> None:
        """In every folder the bot filled, trash the bot's own files that are not part of this upload."""
        for folder_id, names in uploaded.items():
            for meta in self.drive.list_files(folder_id):
                if meta["name"] not in names:
                    self.drive.trash(meta["id"], meta["name"])


def publish_package(keyword: str, config: AppConfig, source: SourceFiles, *, drive: Drive | None = None,
                    link_checker=check_link_opens, extra_files: tuple[Path, ...] = ()) -> PublishResult:
    """Upload the product folder to Drive with the same structure; buyers get view-only links."""
    builder = find_entry(keyword)
    plan = FORMATS[builder.format]
    folder = source.folder
    layout = ProductFolder(folder)
    images, video = layout.listing_images(), layout.video
    missing = [p.name for p in (*source.deliverables, source.hero, video) if not p.is_file()]
    if missing or not images:
        raise DriveError(f"Files missing before upload: {', '.join(missing) or 'listing images'}. "
                         "Run the full pipeline first.")
    drive = drive or drive_from_config()

    root_id = drive.ensure_folder(root_folder_name())
    product_id = drive.ensure_folder(builder.name, root_id)
    tree = DriveTree(drive, product_id)
    blanks = builder.theme_blanks(folder) if hasattr(builder, "theme_blanks") else {"": source.blank}
    convert_sample = getattr(builder, "convert_sample", True)       # False: the sample is a PDF, upload as-is
    as_is = [p for p in (source.blank, *source.extras) if p not in blanks.values()] if plan.convert_to \
        else [source.blank, *source.extras, source.sample]
    if plan.convert_to and not convert_sample:
        as_is.append(source.sample)
    thank_you_name = getattr(builder, "thank_you_name", THANK_YOU_NAME)
    notes = [p for p in (*extra_files, layout.notes_dir / QA_REPORT_NAME) if p.is_file()]
    places = {p.name: p.parent.relative_to(folder).parts
              for p in (*as_is, source.hero, source.hero_full, video, *images, *notes,
                        layout.buyer_dir / thank_you_name, layout.notes_dir / LINKS_FILE_NAME)}
    if plan.convert_to:
        places.update({p.stem: p.parent.relative_to(folder).parts for p in (*blanks.values(), source.sample)})
    tree.adopt_legacy(places)

    uploaded: dict[str, set[str]] = {}          # Drive folder id -> names uploaded there
    uploaded_paths: list[str] = []              # e.g. "02 Listing Images/01_Main_Thumbnail.png"

    def put(path: Path, *, convert_to: str | None = None) -> dict:
        parent = tree.folder_for(path, folder)
        meta = drive.upload(path, parent, name=path.stem if convert_to else None, convert_to=convert_to)
        uploaded.setdefault(parent, set()).add(meta["name"])
        uploaded_paths.append((path.parent.relative_to(folder) / meta["name"]).as_posix())
        return meta

    # A printable's editable companion workbook (a tracker) becomes a Google Sheet with a /copy link
    companions = builder.theme_blanks(folder) if not plan.convert_to and hasattr(builder, "theme_blanks") else {}

    # 1. The buyer link: a view-only Google file with a /copy link, or a view-only download folder
    other_links: dict[str, str] = {}
    copy_links: dict[str, str] = {}
    link_label = plan.link_label
    if plan.convert_to:
        def to_google(path: Path) -> dict:
            meta = put(path, convert_to=plan.convert_to)
            drive.share_anyone_with_link(meta["id"])
            return meta

        # One shared Google file per color theme (the default theme first); others: just the blank
        metas = {key: to_google(path) for key, path in blanks.items()}
        copy_links = {key: plan.copy_url(meta["id"]) for key, meta in metas.items()}
        if len(blanks) > 1 and hasattr(builder, "relink"):
            # Each file's guide page links to the other themes: rebuild with the links, replace in place
            builder.relink(folder, copy_links, LibreOffice.from_config(config))
            metas = {key: to_google(path) for key, path in blanks.items()}
        default = next(iter(blanks))
        buyer_url, view_url = copy_links[default], metas[default]["webViewLink"]
        kind = {SLIDES_MIME: "Google Slides", SHEET_MIME: "Google Sheet"}.get(plan.convert_to, "Google Doc")
        other_links = {f"{key} ({kind})": url for key, url in copy_links.items() if key != default}
        sample = put(source.sample, convert_to=plan.convert_to) if convert_sample else None
        for extra in as_is:                           # Word / A4 files, as-is
            put(extra)
        expected_pages = getattr(builder, "pages", None)
        if plan.convert_to == SLIDES_MIME and expected_pages:
            # Suites with decks of different lengths say how many slides each has
            counts = builder.deck_slide_counts() if hasattr(builder, "deck_slide_counts") else {}
            fonts = getattr(builder, "slides_fonts", SLIDES_FONTS)
            for key, meta in metas.items():
                pptx = next(folder.rglob(f"{meta['name']}.pptx"), None)
                check_google_slides(drive, meta, counts.get(key, expected_pages), folder / GOOGLE_PDF_DIR, fonts,
                                    source=pptx)
        if plan.convert_to == DOC_MIME and expected_pages:
            for meta in (*metas.values(), *([sample] if sample else [])):
                check_google_doc(drive, meta, expected_pages, folder / GOOGLE_PDF_DIR)
    else:
        # Printables: the Blank folder itself is the buyer's view-only download folder
        for path in as_is:
            put(path)
        buyer_id = tree.folder_for(source.blank, folder)
        drive.share_anyone_with_link(buyer_id)
        buyer_url = view_url = folder_url(buyer_id)
        # ...with an editable companion workbook (a tracker): it becomes a view-only Google Sheet and its /copy
        # link is the buyer link (the Thank You PDF); the PDFs come with the Etsy download, the folder stays shared
        if companions:
            if len(companions) > 1 or any(p.suffix.lower() != ".xlsx" for p in companions.values()):
                raise DriveError("A printable product takes one companion workbook (.xlsx).")
            meta = put(next(iter(companions.values())), convert_to=SHEET_MIME)
            drive.share_anyone_with_link(meta["id"])
            other_links = {"Printable files (view-only folder)": buyer_url}
            buyer_url, view_url = sheet_copy_url(meta["id"]), meta["webViewLink"]
            link_label = "Google Sheet (tracker, shared view-only)"
    link_checker(buyer_url)

    # 2. The Etsy download: a Thank You PDF with the buyer link, or (direct-download products, owner
    #    rule) the product's own PDFs, already copied to the buyer folder by the builder
    layout.buyer_dir.mkdir(parents=True, exist_ok=True)
    if is_direct_download(builder, plan.convert_to, companions):
        thank_you = None
        stale = layout.buyer_dir / thank_you_name
        if stale.is_file():                           # left from before the rule
            stale.unlink()
        buyer_files = builder.buyer_files(folder) if hasattr(builder, "buyer_files") else             copy_buyer_files((source.blank, *source.extras), layout.buyer_dir)
        missing = [p.name for p in buyer_files if not p.is_file()]
        if missing:
            raise DriveError(f"Buyer files missing: {', '.join(missing)}. Run the files stage first.")
    else:
        master = config.resolve(config.paths.assets_dir) / THANK_YOU_MASTER
        # Several Google files (one per size): page 2 of the Thank You PDF gets a button for each
        # ...or a printable sold as a Drive folder: page 2 names what the folder holds (folder_download)
        folder_page = getattr(builder, "folder_download", False) and not copy_links
        has_page = (len(copy_links) > 1 or folder_page) and hasattr(builder, "thank_you_page")
        links_page = builder.thank_you_page(copy_links or {"folder": buyer_url}) if has_page else None
        thank_you = make_thank_you_pdf(master, layout.buyer_dir, buyer_url, thank_you_name, links_page)
        buyer_files = [thank_you]
        # Products sold as several Etsy files (a card suite) keep them all in 05 Buyer Download
        if hasattr(builder, "buyer_files"):
            buyer_files += [p for p in builder.buyer_files(folder) if p.is_file() and p.name != thank_you.name]

    # 3. Everything else, each in the folder that matches the local one
    for path in (*buyer_files, source.hero, source.hero_full, video, *images, *notes):
        put(path)
    layout.notes_dir.mkdir(parents=True, exist_ok=True)
    links = write_links(layout.notes_dir / LINKS_FILE_NAME, view_url, buyer_url, folder_url(product_id),
                        link_label, other_links)
    put(links)
    start_here = folder / START_HERE_NAME
    if start_here.is_file():
        put(start_here)
    tree.trash_stale({fid: names for fid, names in uploaded.items() if fid != product_id})
    log.info("Drive folder: %s", folder_url(product_id))
    return PublishResult(folder_url(product_id), view_url, buyer_url, thank_you, links, tuple(uploaded_paths))
