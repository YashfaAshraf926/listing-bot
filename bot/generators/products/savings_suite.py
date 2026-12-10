"""Savings Challenge Printable Bundle: 30 savings challenges + planning pages + a Google Sheets tracker.

* Printable PDF in US Letter, A4 and A5 (cash binder size), Blank and Sample (savings_design decides every
  page; the template is printables/savings/bundle.html). Clickable contents page, every page links back.
* Savings-Challenge-Tracker.xlsx (savings_sheets): converted to Google Sheets on upload; the buyer gets a
  /copy link in the Thank You PDF. Cells color in as the buyer ticks them; a dashboard sums every challenge.

Etsy download (5 files, each under 20 MB): Thank-You-For-Purchase.pdf (with the Sheets link), the three
print PDFs (US Letter, A4, A5) and the tracker as .xlsx (for Excel users).
"""
from __future__ import annotations

import logging
import shutil
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from bot.templating import BrandEnvironment

from bot.config import AppConfig
from bot.generators.hero import HeroImage, render_pdf_images
from bot.generators.package import SourceFiles
from bot.generators.pdf_gen import FONTS_DIR, TEMPLATES_DIR, PdfError, PdfRenderer
from bot.generators.products import Archetype, register
from bot.generators.products import savings_content as sc
from bot.generators.products import savings_design as sd
from bot.layout import ProductFolder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)

STEM = sc.STEM
THANK_YOU_FILE = "Thank-You-For-Purchase.pdf"
TRACKER = f"{STEM}-Tracker.xlsx"
TRACKER_SAMPLE = f"{STEM}-Tracker-Sample.xlsx"
ETSY_MAX_MB = 20
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
          "November", "December")
SAMPLE_MONTHS_FILLED = 8                 # the Sample year is filled through August


def print_name(paper: sc.Paper, sample: bool = False) -> str:
    label = {"letter": "US-Letter", "a4": "A4", "a5": "A5"}[paper.key]
    return f"{STEM}-{'Sample-' if sample else ''}{label}.pdf"


BUYER_FILES = (THANK_YOU_FILE, *(print_name(p) for p in sc.PAPERS), TRACKER)


def goal_label(c: sc.Challenge) -> str:
    return sc.money(c.goal, short=c.goal % 100 == 0)


def saved(c: sc.Challenge) -> int:
    """Sample: the amount colored in so far."""
    done = sc.sample_done(c)
    return sum(a for i, a in enumerate(c.amounts) if i in done)


def per_week(keys: tuple[str, ...]) -> tuple[str, str]:
    goals = sorted(sc.BY_KEY[k].goal for k in keys)
    lo, hi = goals[0], goals[-1]
    week = lambda cents: sc.money(round(cents / 52 / 100) * 100)       # noqa: E731
    return f"{sc.money(lo, short=lo % 100 == 0)} – {sc.money(hi, short=hi % 100 == 0)}", f"{week(lo)} – {week(hi)}"


PICKS = (("Just starting", "$100 · $250", ("low100", "low250")),
         ("Tight budget", "52 Week Low · Half Envelopes", ("low52", "lowenv")),
         ("Steady saver", "52 Week · $1,000 · 100 Envelope", ("week52", "save1k", "env100")),
         ("Big goal", "$5,000 · $10,000 · House", ("save5k", "save10k", "house")),
         ("Life goals", "Christmas · Vacation · Wedding", ("christmas", "vacation", "wedding")))


def guide() -> dict:
    picks = []
    for budget, names, keys in PICKS:
        goal, week = per_week(keys)
        picks.append((budget, names, goal, week))
    return dict(
        steps=(("1", "Choose", "Pick a challenge that fits your budget, or run a classic and a life goal side by side."),
               ("2", "Print", "Print the pages you need at 100% (Actual size). A5 pages fit A5 cash binders."),
               ("3", "Color as you save", "Each time you set money aside, color in that amount, in any order."),
               ("4", "Track", "Write it in your Savings Log and color the progress bar every 10%.")),
        picks=picks,
        printing=("US Letter, A4 and A5 files: pick your paper size.", "Choose “Actual size” or 100% in the print window.",
                  "Colored pencils and highlighters will not bleed through.",
                  "Print a fresh copy whenever you start again."),
        tips=("Save on payday, before you spend.", "Keep each challenge's cash in its own envelope or account.",
              "Missed a week? Color two amounts next time.", "Put the page where you will see it every day."),
    )


def months(sample: bool) -> list[dict]:
    plan = sc.YEAR_GOAL // 12
    out, total = [], 0
    notes = ("Payday transfers", "", "Tax refund half", "", "", "Sold the old desk", "Bonus month", "")
    for i, name in enumerate(MONTHS):
        filled = sample and i < SAMPLE_MONTHS_FILLED
        got = sc.SAMPLE_MONTHS[i] if filled else 0
        total += got
        out.append(dict(name=name, short=name[:3], planned=sc.money(plan) if sample else "",
                        saved=sc.money(got) if filled else "", total=sc.money(total) if filled else "",
                        note=notes[i] if filled else "", fill=min(10, round(got / plan * 10)) if filled else 0))
    return out


def sample_rows() -> dict:
    goals = []
    for name, why, cents, by in sc.SAMPLE_GOALS:
        months_left = {"Dec 2027": 12, "Jul 2027": 7, "Jun 2029": 30, "Mar 2027": 3}[by]
        goals.append((name, why, sc.money(cents), by, sc.money(round(cents / months_left / 100) * 100),
                      sc.money(round(cents / (months_left * 4.33) / 100) * 100)))
    total, log_rows = 0, []
    for day, what, cents in sc.SAMPLE_LOG:
        total += cents
        log_rows.append((day, what, sc.money(cents, short=False), sc.money(total, short=False)))
    sinking = []
    dues = ("Mar 2027", "Dec 2027", "Feb 2027", "Aug 2027", "Any time", "Any time")
    for (name, goal, fill), due in zip(sc.SINKING_FUNDS, dues):
        step = goal // 10
        sinking.append((name, sc.money(goal), fill, due,
                        (f"Jan 4  +{sc.money(step)}", f"Feb 1  +{sc.money(step)}")))
    return dict(goals=goals, log_rows=log_rows, sinking=sinking)


def cover_minis() -> list[dict]:
    out = []
    for key in ("env100", "week52", "save10k", "emergency", "vacation", "christmas"):
        c = sc.BY_KEY[key]
        done = sc.sample_done(c)
        cells = [i in done for i in range(min(c.cells, 40))]
        out.append(dict(title=c.title.replace(" Savings Challenge", "").replace(" Challenge", ""),
                        shape=c.shape, cols=8, cells=cells, goal=goal_label(c)))
    return out


def rows_for(paper: sc.Paper) -> dict:
    """Line counts that fill each page of this paper (zvCheck confirms nothing overflows)."""
    s = paper.scale
    _w, h = sd.usable(paper)
    log_row_h = round(22 * s, 2)
    head = 84 * s + 1.2 + 12 * s
    log_rows = int((h - head - 22 - sd.PAGE_FOOT_PT - 6) // log_row_h)
    small = paper is sc.A5
    return dict(rows_log=log_rows, log_row_h=log_row_h, rows_goals=6 if small else 8, rows_feel=5 if small else 6,
                rows_nospend=4 if small else 6, rows_fund=3 if small else 4)


def context(paper: sc.Paper, words: sc.Words, title: str) -> dict:
    pages = sd.pages(paper, words)
    cols, rows, lw, lh = sd.labels_layout(paper)
    return dict(
        title=title, pages=pages, paper=paper, words=words, sample=words.sample, product=sc.PRODUCT_NAME,
        fonts=FONTS_DIR.resolve().as_uri(), font_files=sc.FONTS, money=sc.money, goal_label=goal_label, pastels=[sc.pastel(i) for i in range(40)], title_pt=sd.title_pt,
        plan_sample=("100 Envelope Challenge", "Fridays (payday)", "$25 to $50", "Cash binder, tab 1"),
        c=dict(sage=sc.SAGE, deep=sc.SAGE_DEEP, tint=sc.SAGE_TINT, line=sc.SAGE_LINE, gold=sc.GOLD, gtint=sc.GOLD_TINT,
               ink=sc.INK, muted=sc.MUTED, paper=sc.PAPER, hand=sc.HAND),
        counts=dict(challenges=sc.CHALLENGE_COUNT), guide=guide(), months=months(words.sample),
        year_goal=sc.YEAR_GOAL, cover_minis=cover_minis(),
        sample_saved={c.key: saved(c) for c in sc.CHALLENGES},
        sample_fill={c.key: min(10, saved(c) * 10 // max(1, c.goal)) for c in sc.CHALLENGES},
        nospend_done=sc.NO_SPEND_DONE,
        nospend_sample={"Month": "March 2027", "Essentials only": "Groceries, gas, bills", "Money saved": "$412"},
        nospend_allowed=("Groceries from the list", "Gas for work", "Bills and rent", "Kids' school costs"),
        nospend_skip=("Takeout and coffee runs", "Online shopping", "New clothes", "Impulse buys"),
        labels=dict(cols=cols, rows=rows, w=round(lw, 2), h=lh),
        **sample_rows(), **rows_for(paper),
    )


def _env() -> Environment:
    return BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                       autoescape=select_autoescape(["html"]), trim_blocks=False)


def page_count(paper: sc.Paper) -> int:
    return len(sd.pages(paper, sc.BLANK))


def check_links(pdf_path: Path) -> list[str]:
    """The contents page links to every challenge and planning page; every inner page links back to it."""
    import pymupdf as fitz
    with fitz.open(pdf_path) as pdf:
        targets = [link.get("page") for link in pdf[2].get_links() if link.get("page") != 2]   # not its own footer link
        no_back = [n + 1 for n in range(3, len(pdf)) if 2 not in [link.get("page") for link in pdf[n].get_links()]]
    want = sc.CHALLENGE_COUNT + 5                   # + goals, year, sinking funds, log, labels
    errors = []
    if len(targets) != want or any(t is None or t < 0 for t in targets):
        errors.append(f"{pdf_path.name}: contents page has {len(targets)} working links, expected {want}")
    if no_back:
        errors.append(f"{pdf_path.name}: pages without a link back to the contents: {no_back[:10]}")
    return errors


class SavingsBundleBuilder:
    archetype = "savings-challenge-bundle"
    format = "pdf"
    name = sc.PRODUCT_NAME
    thank_you_name = THANK_YOU_FILE
    convert_sample = False
    type_label = "Savings challenge bundle: printable PDF (US Letter, A4, A5) + Google Sheets tracker"

    @property
    def pages(self) -> int:
        return page_count(sc.LETTER)

    def expected_pages(self, path: Path) -> int | None:
        """Page count per file: each paper size has its own (A5 splits the big grids); none for the tracker."""
        for paper in sc.PAPERS:
            if path.name in (print_name(paper), print_name(paper, sample=True)):
                return page_count(paper)
        return None

    def files(self, folder: Path) -> dict[str, Path]:
        layout = ProductFolder(folder)
        out = {}
        for paper in sc.PAPERS:
            out[f"print_{paper.key}"] = layout.blank_dir / print_name(paper)
            out[f"sample_{paper.key}"] = layout.sample_dir / print_name(paper, sample=True)
        out.update(tracker=layout.blank_dir / TRACKER, tracker_sample=layout.sample_dir / TRACKER_SAMPLE)
        return out

    def theme_blanks(self, folder: Path) -> dict[str, Path]:
        """The workbook that becomes the buyer's Google Sheets copy."""
        return {"Savings Challenge Tracker": self.files(folder)["tracker"]}

    def buyer_files(self, folder: Path) -> list[Path]:
        return [ProductFolder(folder).buyer_dir / name for name in BUYER_FILES]

    def expected(self, folder: Path) -> SourceFiles:
        f = self.files(folder)
        layout = ProductFolder(folder)
        extras = tuple(p for k, p in f.items() if k not in ("print_letter", "sample_letter"))
        return SourceFiles(folder, f["print_letter"], f["sample_letter"], layout.hero, layout.hero_full, extras=extras)

    def build(self, config: AppConfig, folder: Path, office_app: LibreOffice) -> SourceFiles:
        from bot.generators.products import savings_sheets
        from bot.generators.products.thanks_suite import print_pdf
        layout = ProductFolder(folder).create()
        f = self.files(folder)
        env = _env()
        errors: list[str] = []
        with PdfRenderer(config.brand) as renderer:
            for paper in sc.PAPERS:
                for words, key, label in ((sc.BLANK, f"print_{paper.key}", ""), (sc.SAMPLE, f"sample_{paper.key}", " (example)")):
                    ctx = context(paper, words, f"Savings Challenge Bundle{label}, {paper.label}")
                    html = env.get_template("printables/savings/bundle.html").render(**ctx)
                    errors += [f"{f[key].name}: {e}" for e in
                               print_pdf(renderer.browser, html, f[key], [(paper.w, paper.h)] * len(ctx["pages"]))]
                    log.info("Built %s (%d pages, %.1f MB)", f[key].name, len(ctx["pages"]), f[key].stat().st_size / 1e6)
                    errors += check_links(f[key])
        if errors:
            raise PdfError("Layout problems:\n  " + "\n  ".join(errors[:25]))
        savings_sheets.build(f["tracker"], sample=False, office_app=office_app)
        savings_sheets.build(f["tracker_sample"], sample=True, office_app=office_app)
        self._buyer_folder(folder, f)
        source = self.expected(folder)
        render_pdf_images(f["sample_letter"], marker=sd.Page("challenge", "env100-1").marker,
                          canvas_colour=config.brand.canvas,
                          images=[HeroImage(source.hero, config.hero.width_px, trim=False, aspect=config.hero.aspect),
                                  HeroImage(source.hero_full, config.hero.full_width_px, trim=False)])
        return source

    def _buyer_folder(self, folder: Path, f: dict[str, Path]) -> None:
        """The Etsy files (the Thank You PDF is added by the Drive stage)."""
        buyer = ProductFolder(folder).buyer_dir
        buyer.mkdir(parents=True, exist_ok=True)
        for stale in buyer.iterdir():
            if stale.is_file() and stale.name not in BUYER_FILES:
                stale.unlink()
        for key in (*(f"print_{p.key}" for p in sc.PAPERS), "tracker"):
            shutil.copy2(f[key], buyer / f[key].name)
        too_big = [p.name for p in buyer.iterdir() if p.stat().st_size > ETSY_MAX_MB * 1e6]
        if too_big:
            raise PdfError(f"Etsy files over {ETSY_MAX_MB} MB: {', '.join(too_big)}")

    def listing_content(self, year: int):
        from bot.generators.products.savings_listing import listing_content
        return listing_content()


register(Archetype("savings-challenge-bundle", "pdf", "savings challenge bundle (printable PDF + Google Sheets tracker)",
                   lambda t: "saving" in t and "challenge" in t,
                   lambda keyword: SavingsBundleBuilder(),
                   core_words=frozenset({"saving", "challenge"}),
                   vocabulary=frozenset({"savings", "challenge", "printable", "tracker", "envelope", "week", "money",
                                         "cash", "stuffing", "binder", "budget", "sinking", "funds", "no", "spend",
                                         "emergency", "fund", "christmas", "vacation", "low", "income", "debt",
                                         "payoff", "100", "52", "365", "day", "10k", "5k", "1000", "a5"}),
                   tag_ideas=("savings challenge", "savings tracker", "100 envelope", "52 week challenge",
                              "cash stuffing", "money saving", "sinking funds", "savings printable",
                              "cash envelope", "no spend challenge", "budget binder", "10k savings",
                              "debt payoff tracker"),
                   includes_spreadsheet=True))
