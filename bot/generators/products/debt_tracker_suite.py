"""Debt Payoff Tracker: spreadsheet (Excel + Google Sheets) in 3 color themes + bonus printable PDF.

Source files (01 Source Files):
  Blank/  Debt Payoff Tracker - <Theme>.xlsx                         x3 (Glacier Blue, Butter Yellow, Soft Coral)
          Debt Payoff Coloring Trackers - <Theme> - <Paper>.pdf       x6 (US Letter + A4)
  Sample/ Debt Payoff Tracker - <Theme> - Sample.xlsx                x3
          Debt Payoff Tracker - Dashboard.png                         the Sample dashboard, high resolution
Hero (04 Hero Images): the Glacier Blue Sample dashboard (hero.png 16:10 crop, hero_full.png whole tab).

Every workbook is recalculated by LibreOffice and must have zero formula errors.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from markupsafe import Markup
from PIL import Image

from bot.config import AppConfig, PROJECT_ROOT
from bot.generators.hero import HeroImage, render_sheet_images
from bot.generators.package import FormulaCheckError, SourceFiles
from bot.generators.pdf_gen import A4, LETTER, PaperSize, PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import debt_tracker as wbk
from bot.generators.products import debt_tracker_data as dd
from bot.generators.xlsx_gen import save_workbook
from bot.generators.xlsx_cache import recalc_and_cache
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

NAME = wbk.PRODUCT_NAME
ART_DIR = PROJECT_ROOT / "assets" / "debt-payoff-tracker"
PAPERS = (LETTER, A4)
PDF_STEM = "Debt Payoff Coloring Trackers"
DASHBOARD_PNG = f"{NAME} - Sample Dashboard.png"
# The Etsy download (Rule 6): the Thank You PDF (the Google Sheets /copy links) + 3 ZIPs, Etsy-safe names
EXCEL_ZIP = "Debt-Payoff-Tracker-Spreadsheets.zip"
PDF_ZIPS = {"letter": "Debt-Payoff-Coloring-Trackers-US-Letter.zip", "a4": "Debt-Payoff-Coloring-Trackers-A4.zip"}
ETSY_MAX_BYTES = 20 * 1000 * 1000
ICONS = {"piggy": (0, 0), "jar": (0, 1), "coins": (0, 2), "key": (0, 3), "padlock": (1, 0), "card": (1, 1),
         "house": (1, 2), "car": (1, 3), "cap": (2, 0), "calendar": (2, 1), "sprout": (2, 2), "trophy": (2, 3)}
_ICON_ROWS = ((270, 647), (848, 1212), (1387, 1715))           # finance-motifs.jpg grid (2048 px)
_ICON_COLS = ((121, 506), (624, 970), (1097, 1431), (1542, 1924))


@dataclass(frozen=True)
class PdfTheme:
    key: str
    art: str
    accent: str
    deep: str
    tint: str


PDF_THEMES = {
    "glacier": PdfTheme("glacier", "blue-corners.jpg", "7FA3CC", "46658C", "E9F0F8"),
    "butter": PdfTheme("butter", "yellow-corners.jpg", "E9C24A", "9A7A1E", "FBF5DC"),
    "coral": PdfTheme("coral", "coral-corners.jpg", "EE9A85", "C25F4A", "FCEBE6"),
}


def xlsx_name(theme: dd.Theme, sample: bool = False) -> str:
    return f"{NAME} - {theme.name}{' - Sample' if sample else ''}.xlsx"


def pdf_name(theme: dd.Theme, paper: PaperSize) -> str:
    return f"{PDF_STEM} - {theme.name} - {paper.label}.pdf"


# --- printables ------------------------------------------------------------------------------------
def thermometer(segments: int, t: PdfTheme, width: int = 250) -> Markup:
    """A tall thermometer with `segments` sections to color, % marks on the left and amount lines on the right."""
    top, bottom, x1, x2 = 16, 520, 62, 116
    cx, r = (x1 + x2) / 2, 42
    h = (bottom - top) / segments
    parts = [f'<svg viewBox="0 0 {width} 600" preserveAspectRatio="xMidYMid meet" xmlns="http://www.w3.org/2000/svg">',
             f'<rect x="{x1}" y="{top}" width="{x2 - x1}" height="{bottom - top + 20}" rx="24" fill="#fff" '
             f'stroke="#{t.deep}" stroke-width="2.6"/>',
             f'<circle cx="{cx}" cy="{bottom + 36}" r="{r}" fill="#{t.accent}" stroke="#{t.deep}" stroke-width="2.6"/>',
             f'<rect x="{x1 + 1.3}" y="{bottom - 2}" width="{x2 - x1 - 2.6}" height="22" fill="#{t.accent}"/>']
    for k in range(1, segments):
        y = bottom - k * h
        parts.append(f'<line x1="{x1}" y1="{y:.1f}" x2="{x2}" y2="{y:.1f}" stroke="#{t.accent}" stroke-width="1.6"/>')
    for k in range(segments):
        y_mid = bottom - (k + 0.5) * h
        pct = round(100 * (k + 1) / segments)
        parts.append(f'<text x="{x1 - 8}" y="{y_mid + 4:.1f}" font-family="Sans" font-size="13.5" fill="#6B7385" '
                     f'text-anchor="end">{pct}%</text>')
        parts.append(f'<line x1="{x2 + 10}" y1="{y_mid + 5:.1f}" x2="{width - 4}" y2="{y_mid + 5:.1f}" stroke="#C9D0DB" '
                     f'stroke-width="1.3"/>')
    parts.append("</svg>")
    return Markup("".join(parts))


def pages(t: PdfTheme, paper: PaperSize) -> list[dict]:
    a4 = paper is A4
    return [
        {"kind": "thermo1", "marker": "page-thermometer", "title": "Debt Payoff Thermometer",
         "sub": "One debt, twenty sections. Color one in each time you pay that amount.",
         "svgs": [thermometer(20, t, 236)], "record_rows": 13 if a4 else 11},
        {"kind": "thermo2", "marker": "page-thermometer-two", "title": "Two Debt Thermometers",
         "sub": "Track two debts side by side, twenty sections each.",
         "svgs": [thermometer(20, t, 214), thermometer(20, t, 214)]},
        {"kind": "circles", "marker": "page-circles-50", "title": "Pay It Off in 50 Circles",
         "sub": "Decide what each circle is worth, then color one in with every payment.",
         "count": 50, "cols": 10, "size": 39 if a4 else 40, "record_rows": 7 if a4 else 5},
        {"kind": "circles", "marker": "page-circles-100", "title": "Pay It Off in 100 Circles",
         "sub": "One hundred small wins to debt free.", "count": 100, "cols": 10, "size": 38 if a4 else 37,
         "record_rows": 0},
        {"kind": "monthly", "marker": "page-monthly-checklist", "title": "Monthly Debt Payment Checklist",
         "sub": "Every debt, every due date, every payment, on one page.", "rows": 12, "row_h": 27 if a4 else 24},
        {"kind": "yearly", "marker": "page-yearly-checklist", "title": "Yearly Payment Checklist",
         "sub": "Tick each month's payment for every debt, all year long.", "rows": 16 if a4 else 15,
         "row_h": 28 if a4 else 27},
    ]


def icon_files(work: Path) -> dict[str, str]:
    """Crop the owner's motif sheet into single icons (PNG, white kept: pages blend them with multiply)."""
    work.mkdir(parents=True, exist_ok=True)
    sheet = Image.open(ART_DIR / "finance-motifs.jpg").convert("RGB")
    out = {}
    for name, (r, c) in ICONS.items():
        path = work / f"icon-{name}.png"
        if not path.exists():
            (y1, y2), (x1, x2) = _ICON_ROWS[r], _ICON_COLS[c]
            sheet.crop((x1 - 12, y1 - 12, x2 + 12, y2 + 12)).save(path)
        out[name] = path.resolve().as_uri()
    return out


# Pages whose card content runs past the card (page boxes clip, so the page count alone cannot catch it)
OVERFLOW_JS = """() => [...document.querySelectorAll('.card')].map((card, i) => {
  const edge = card.getBoundingClientRect().bottom + 0.5;
  return [...card.querySelectorAll('*')].some(e => e.getBoundingClientRect().bottom > edge) ? i + 1 : null;
}).filter(x => x)"""


def build_pdfs(config: AppConfig, out_dir: Path, work: Path) -> list[Path]:
    icons = icon_files(work / "art")
    made = []
    with PdfRenderer(config.brand) as renderer:
        for theme in dd.THEMES:
            t = PDF_THEMES[theme.key]
            for paper in PAPERS:
                path = out_dir / pdf_name(theme, paper)
                pp = pages(t, paper)
                renderer.render("printables/debt/bonus.html", path, paper=paper, landscape=False, pages=len(pp),
                                prepare=OVERFLOW_JS,
                                title=f"{PDF_STEM} ({theme.name}, {paper.label})", page_list=pp, t=t,
                                art=(ART_DIR / t.art).resolve().as_uri(), icons=icons)
                if renderer.prepared:
                    raise PdfError(f"{path.name}: content runs past the card on page(s) {renderer.prepared}")
                made.append(path)
                log.info("Built %s (%.1f MB)", path.name, path.stat().st_size / 1e6)
    return made


# --- the builder -----------------------------------------------------------------------------------
class DebtTrackerBuilder:
    archetype = "debt-payoff-tracker"
    name = NAME
    format = "xlsx"                              # the 3 blank workbooks become view-only Google Sheets (/copy links)
    type_label = "Debt payoff tracker: spreadsheet (Excel + Google Sheets, 3 themes) + printable coloring trackers"

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        out = {}
        for theme in dd.THEMES:
            out[f"xlsx_{theme.key}"] = layout.blank_dir / xlsx_name(theme)
            out[f"sample_{theme.key}"] = layout.sample_dir / xlsx_name(theme, sample=True)
            for paper in PAPERS:
                out[f"pdf_{theme.key}_{paper.key}"] = layout.blank_dir / pdf_name(theme, paper)
        out["dashboard"] = layout.sample_dir / DASHBOARD_PNG
        return out

    def theme_blanks(self, folder: Path) -> dict[str, Path]:
        """The workbooks that become the buyer's Google Sheets copies (one per theme)."""
        f = self.files(folder)
        return {f"{NAME} ({t.name})": f[f"xlsx_{t.key}"] for t in dd.THEMES}

    def buyer_files(self, folder: Path) -> list[Path]:
        buyer = ProductFolder(folder).buyer_dir
        return [buyer / EXCEL_ZIP, *(buyer / name for name in PDF_ZIPS.values())]

    def make_buyer_zips(self, folder: Path) -> list[Path]:
        """The Etsy files besides the Thank You PDF: every workbook (3 blank + 3 sample) with the hi-res sample
        dashboard, and the coloring trackers per paper size (3 colors each)."""
        import zipfile
        f = self.files(folder)
        buyer = ProductFolder(folder).buyer_dir
        buyer.mkdir(parents=True, exist_ok=True)
        contents = {EXCEL_ZIP: [f[f"{kind}_{t.key}"] for kind in ("xlsx", "sample") for t in dd.THEMES]
                    + [f["dashboard"]]}
        for paper in PAPERS:
            contents[PDF_ZIPS[paper.key]] = [f[f"pdf_{t.key}_{paper.key}"] for t in dd.THEMES]
        out = []
        for name, files in contents.items():
            missing = [p.name for p in files if not p.is_file()]
            if missing:
                raise PdfError(f"Build the source files first; missing: {', '.join(missing)}")
            with zipfile.ZipFile(buyer / name, "w", zipfile.ZIP_DEFLATED) as z:
                for src in files:
                    z.write(src, src.name)
            if (buyer / name).stat().st_size >= ETSY_MAX_BYTES:
                raise PdfError(f"{name} is over Etsy's 20 MB limit")
            out.append(buyer / name)
        return out

    def thank_you_page(self, copy_links: dict[str, str]):
        """Page 2 of the Thank You PDF: a Google Sheets button per color theme."""
        from bot.thankyou import LinkButton, LinksPage
        labels = list(self.theme_blanks(Path(".")))
        missing = [label for label in labels if label not in copy_links]
        if missing:
            raise PdfError(f"No Google Sheets link for: {', '.join(missing)}")
        buttons = tuple(LinkButton(t.name, "Google Sheets copy", copy_links[label])
                        for t, label in zip(dd.THEMES, labels))
        accent = tuple(int(dd.THEMES[0].band[i:i + 2], 16) / 255 for i in (0, 2, 4))
        return LinksPage(title="Your Debt Payoff Tracker",
                         intro="Click a color, then “Make a copy”: your own copy opens in Google Sheets.",
                         columns=(("Pick your color", buttons),),
                         note="Excel files and the coloring trackers: in the ZIPs of your Etsy download.",
                         accent=accent)

    def expected(self, folder: Path) -> SourceFiles:
        f = self.files(folder)
        layout = ProductFolder(folder)
        main = ("xlsx_glacier", "sample_glacier")
        return SourceFiles(folder, f["xlsx_glacier"], f["sample_glacier"], layout.hero, layout.hero_full,
                           extras=tuple(p for k, p in f.items() if k not in main))

    def build(self, config: AppConfig, folder: Path, office: LibreOffice) -> SourceFiles:
        layout = ProductFolder(folder).create()
        f = self.files(folder)
        year = config.spreadsheet.default_year or 2027
        sample = dd.build_sample()
        errors = []
        for theme in dd.THEMES:
            for key, data in ((f"xlsx_{theme.key}", None), (f"sample_{theme.key}", sample)):
                save_workbook(wbk.build(theme, sample=data, year=year), f[key])
                errs = recalc_and_cache(f[key], office)   # 0 errors, values cached for previews
                log.info("%s: %d formula error(s)", f[key].name, len(errs))
                errors += errs
        if errors:
            raise FormulaCheckError(errors)
        build_pdfs(config, layout.blank_dir, folder / "_work")
        source = self.expected(folder)
        render_sheet_images(f["sample_glacier"], marker=wbk.HERO_MARKER, office=office, canvas_colour=dd.CLOUD,
                            images=[HeroImage(source.hero, config.hero.width_px, crop_above=wbk.HERO_CROP,
                                              aspect=config.hero.aspect),
                                    HeroImage(source.hero_full, config.hero.full_width_px),
                                    HeroImage(f["dashboard"], 3600, crop_above=wbk.HERO_CROP)])
        self.make_buyer_zips(folder)
        return source


register(Archetype("debt-payoff-tracker", "pdf", "debt payoff tracker (spreadsheet + printable coloring trackers)",
                   lambda t: "debt" in t and ("payoff" in t or "tracker" in t or "snowball" in t or "avalanche" in t),
                   lambda keyword: DebtTrackerBuilder(),
                   core_words=frozenset({"debt"}),
                   vocabulary=frozenset({"debt", "payoff", "tracker", "planner", "snowball", "avalanche", "free",
                                         "spreadsheet", "credit", "card", "loan", "student", "printable", "coloring",
                                         "chart", "calculator", "budget", "template", "excel", "google", "sheets"}),
                   tag_ideas=("debt payoff tracker", "debt snowball", "debt avalanche", "debt tracker",
                              "credit card payoff", "loan payoff tracker", "debt free chart", "payoff spreadsheet",
                              "debt calculator", "debt planner", "student loan payoff", "debt coloring page",
                              "budget spreadsheet"),
                   includes_spreadsheet=True))
