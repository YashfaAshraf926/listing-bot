"""Listing images for the Funeral Planner ("Sage Ledger" identity, CLAUDE.md Rule 3).

Modeled on what sells for "funeral planner" / "end of life planner" (references/funeral planner/
analysis.md; benchmark: a top seller for the keyword): the real pages shown large, a big title and a page
count badge. Ours are calm and premium instead of gray Canva grids: cream and sage, Cormorant Garamond
with Figtree, real renders of our PDFs (the filled example where content helps), and each image has its own
layout. Every number comes from the generator (funeral.py / funeral_content.py).
"""
from __future__ import annotations

from bot.generators.products import funeral as fu
from bot.generators.products import funeral_content as fc
from bot.generators.xlsx_gen import Variant
from bot.images.content import (
    DesignedListing, Feature, FontFace, Identity, ImageSlot, RenderTarget, Shot, VideoDetail,
)

SAMPLE, BLANK = Variant.SAMPLE, Variant.BLANK

# Text found on exactly one page of the file it is taken from
M_COVER = fu.EDITION                     # only on the front cover (options show "Cover option n of 11")
M_WISHES = "The big decisions, at a glance."
M_30 = "A checklist for my family. Go slowly; ask for help."
M_NOTIFY = "Organizations to contact, with date and reference number."
M_PASSWORD = "How to use this section safely."
M_SOCIAL = "Memorialize, delete or hand over each account."
M_LETTER = "Write freely."
M_MEDICAL = "The one page to hand to a doctor or paramedic."
M_CARE = "So the people caring for me know what matters to me."
M_SERVICE = "Readings, music and the people who take part."
M_OBIT = "Facts to get right in the obituary."
M_CONTENTS = "T E N T S \u00b7 1 O F 2"   # contents page 1 (its letter-spaced kicker, as the PDF stores it)
M_BANK = "Checking, savings, CDs and money market accounts."
M_DOCS = "Tick what you have and say exactly where it is."
COVER_PX = 1700                          # cover renders (>= 4x their widest on-screen box, tilted in the fan)

IDENTITY = Identity(
    key="funeral",
    accent="56755F",            # sage (brand palette: calm green)
    accent_deep="3E5A47",
    ink="2C3430",
    paper="F5F1E7",             # warm cream
    wash="E6EDE4",              # pale sage
    line="D9D3C9",              # warm gray
    display=(FontFace("CormorantGaramond-Medium.ttf", 400), FontFace("CormorantGaramond-SemiBold.ttf", 700)),
    sans=(FontFace("Figtree-Regular.ttf", 400), FontFace("Figtree-SemiBold.ttf", 600),
          FontFace("Figtree-ExtraBold.ttf", 700)),
    video_background="3E5A47",
)


def _file(key: str) -> str:
    """Render source: one of the extra PDFs, by its file stem (see images.package)."""
    return fu.VERSIONS[key].file_name.removesuffix(".pdf")


def cover_marker(i: int) -> str:
    """Text found only on cover option i (of fu.COVER_OPTIONS)."""
    return f"Cover option {i} of {fu.COVER_OPTIONS}"


def _zoom(name: str, marker: str, bottom: float, width: int = 3600) -> RenderTarget:
    """The filled top of a sample page (down to `bottom`, a page fraction), never cutting a text line."""
    return RenderTarget(name, SAMPLE, marker, width, trim=False, box=(0, 0, 1, bottom), clean_edges=True)


def _card(name: str, marker: str, bottom: float, width: int = 3600) -> RenderTarget:
    """Like _zoom, minus the page's blank margins (every column stays): for page cards that must stay readable."""
    return RenderTarget(name, SAMPLE, marker, width, trim=False, box=(0.05, 0.035, 0.95, bottom), clean_edges=True)


def section_tiles() -> tuple[tuple[str, str, int], ...]:
    """(icon, title, pages incl. divider) for every section, as in the PDF."""
    return tuple((s.icon, s.title.replace(" and Funeral Arrangements", " & Funeral"), s.page_count + 1)
                 for s in fc.SECTIONS)


def section_pages(key: str) -> int:
    return next(s.page_count for s in fc.SECTIONS if s.key == key)


def listing_content() -> DesignedListing:
    pages = fu.PAGES
    files = tuple(v.file_name for v in fu.VERSIONS.values())
    letters = next(p.copies for s in fc.SECTIONS for p in s.pages if p.id == "letter")
    renders = (
        # The 12 real covers: the front cover + the 11 cover options printed at the back
        RenderTarget("cov00", BLANK, M_COVER, 2000, trim=False),
        *(RenderTarget(f"cov{i:02d}", BLANK, cover_marker(i), COVER_PX, trim=False)
          for i in range(1, fu.COVER_OPTIONS + 1)),
        # Device screens: the top of a page, cut to the screen's shape
        RenderTarget("lap_wishes", SAMPLE, M_WISHES, 3800, trim=False, aspect=16 / 10),
        RenderTarget("lap_contents", _file("digital"), M_CONTENTS, 4000, trim=False, aspect=16 / 10),
        RenderTarget("tab_contents", _file("digital"), M_CONTENTS, 2800, trim=False, aspect=4 / 3),
        RenderTarget("tab_medical", SAMPLE, M_MEDICAL, 3800, trim=False, aspect=4 / 3),
        # Whole printed pages (binder, desk stack)
        RenderTarget("wishes_s", SAMPLE, M_WISHES, 3000, trim=False),
        RenderTarget("bank_s", SAMPLE, M_BANK, 1800, trim=False),
        RenderTarget("docs_s", SAMPLE, M_DOCS, 1800, trim=False),
        # Zoomed crops: only the filled top part of a page, large enough to read
        _zoom("wishes_z", M_WISHES, 0.36),
        _zoom("service_z", M_SERVICE, 0.40, 3200),
        _zoom("obit_z", M_OBIT, 0.41, 3200),
        _zoom("first30_z", M_30, 0.40, 4000),
        _zoom("notify_z", M_NOTIFY, 0.38, 4000),
        _zoom("password_z", M_PASSWORD, 0.46),
        _zoom("care_z", M_CARE, 0.37, 3400),
        _zoom("letter_z", M_LETTER, 0.37, 5000),
        _card("wishes_card", M_WISHES, 0.50),         # 05: the filled page, incl. "In my own words"
        _card("social_card", M_SOCIAL, 0.70),         # 07: the whole Social Media Wishes table, all 5 columns
        _card("password_card", M_PASSWORD, 0.70),
    )
    tiles = section_tiles()
    covers = tuple(f"cov{i:02d}" for i in range(fu.COVER_OPTIONS + 1))
    slots = (
        ImageSlot("Funeral_Planner", "thumb", "Funeral Planner", "End of Life Planner",
                  (("laptop_render", "lap_wishes"), ("tablet_render", "tab_contents"),
                   ("paper_renders", ("bank_s", "docs_s")),
                   ("fan_renders", ("cov04", "cov01", "cov00", "cov06", "cov09")),
                   ("pages", str(pages)), ("pills", ("Printable + Fillable PDF", f"{len(tiles)} Sections")))),
        ImageSlot("Cover_Options", "covers", f"{len(covers)} Cover Options",
                  f"{len(fc.COVER_TITLES)} titles in {len(fc.COVER_STYLES)} styles",
                  (("cover_renders", covers), ("styles", tuple(s.title() for s in fc.COVER_STYLES)))),
        ImageSlot("Twenty_Sections", "sections", f"{len(tiles)} Sections, {pages} Pages", "Everything in one place",
                  (("tiles", tiles),)),
        ImageSlot("Funeral_Wishes", "wishes", "Your Funeral Wishes, Written Down",
                  f"{section_pages('funeral')} funeral and final wishes pages",
                  (("binder_render", "wishes_s"), ("zoom_render", "obit_z"), ("small_render", "service_z"),
                   ("count", section_pages("funeral")), ("count_label", "funeral and final wishes pages"),
                   ("points", (("lily", "Service, burial or cremation"), ("list", "Music, readings and speakers"),
                               ("pencil", "Obituary and memorial"))))),
        ImageSlot("Type_Or_Tap", "digital", "Type It or Tap It", "Fillable digital PDF",
                  (("laptop_render", "lap_contents"), ("page_render", "wishes_card"),
                   ("page_label", "Filled example: My Funeral Wishes"),
                   ("points", (("pencil", "Type on every line"), ("list", "Clickable contents"),
                               ("folder", "Side tabs to all 20 sections"), ("info", "Free Adobe Acrobat Reader"))))),
        ImageSlot("First_30_Days", "family", "A Clear Plan for Your Family", "For the people you leave behind",
                  (("top_render", "first30_z"), ("bottom_render", "notify_z"),
                   ("captions", (("clipboard", "The First 30 Days", "Step by step checklist"),
                                 ("envelope", "Who to Notify", "Dates and reference numbers"))))),
        ImageSlot("Password_Hints", "digital_life", "Your Digital Life, Handled", "Password hints + digital legacy",
                  (("social_render", "social_card"), ("zoom_render", "password_card"),
                   ("labels", (("cloud", "Social media wishes"), ("lock", "Password hints"))),
                   ("note", "Hints, not passwords: the section opens with a short safety note."))),
        ImageSlot("Medical_Care", "medical", "Medical and Care Wishes",
                  f"{section_pages('medical')} medical + {section_pages('care')} care pages",
                  (("tablet_render", "tab_medical"), ("zoom_render", "care_z"),
                   ("chips", (("heart", "Medications and doctors"), ("shield", "Healthcare agent"),
                              ("hand", "Comfort and care wishes"), ("badge", "Emergency wallet cards"))))),
        ImageSlot("Letters", "letters", "Letters to Loved Ones", f"{letters} letter pages",
                  (("render", "letter_z"),
                   ("quote", "Words for the people you love, written while you can."))),
        ImageSlot("Five_Files", "files", "Five Files, Instant Download", "What you get",
                  (("files", (("Printable PDF", files[0], f"{pages} pages, US Letter"),
                              ("Printable PDF", files[1], f"{pages} pages, A4"),
                              ("Printable PDF", files[2], f"{pages} pages, A5 planner size"),
                              ("Fillable PDF", files[3], "Type on screen, tap the side tabs"),
                              ("Filled example", files[4], f"{fu.SAMPLE_PAGE_COUNT} pages to learn from"))),
                   ("render", "cov00"),
                   ("legal", "Not a legal document and not legal advice."))),
    )
    return DesignedListing(
        title="Funeral Planner",
        format_kicker="Printable + Fillable PDF",
        renders=renders,
        identity=IDENTITY,
        slots=slots,
        video_details=(VideoDetail("wishes_z", "zoom", (0.5, 0.4)), VideoDetail("lap_contents", "pan", (0.5, 0.4))),
        highlights=(f"{pages} pages", f"{len(tiles)} sections", "Printable + fillable PDF"),
        features=(
            Feature("pages", f"{pages} pages, {len(tiles)} sections",
                    "Personal, medical, financial, property, documents, funeral wishes and more."),
            Feature("check", "Checklists for your family", "The First 30 Days, Who to Notify and a funeral checklist."),
            Feature("link", "Fillable and clickable", "Type on every line; side tabs and contents links."),
            Feature("target", "Calm, premium design", "Sage and cream, clean serif titles, line icons."),
        ),
        included=(
            Shot("cov00", "Cover", "Name, dates, where the will is"),
            Shot("bank_s", "Bank accounts", "Every account and where it is"),
            Shot("tab_medical", "Medical and care", "Doctors, medications, wishes"),
            Shot("wishes_s", "Funeral wishes", "Service, burial, music"),
            Shot("password_z", "Password hints", "With a safety note"),
            Shot("first30_z", "For my family", "First 30 days, who to notify"),
            Shot("letter_z", "Letters", "To the people I love"),
        ),
        steps=(
            Feature("download", "Download", "Five PDFs, instantly after purchase."),
            Feature("pages", "Choose", "Print at US Letter, A4 or A5, or type in the fillable PDF."),
            Feature("printer", "Fill it in", "One section at a time; keep it somewhere safe."),
        ),
        apps=("US Letter", "A4", "A5", "Adobe Acrobat Reader", "GoodNotes"),
        compat_note=f"PDF  ·  {pages} portrait pages  ·  Instant download",
    )
