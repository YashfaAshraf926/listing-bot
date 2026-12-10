"""Listing images for the Wedding Thank You Card & Menu Template Suite ("Linen Table" identity, Rule 3).

Modeled on what sells for "thankyou note template" (references/thankyou note template/analysis.md;
benchmark: a top seller for the keyword): styled lifestyle flat-lays of the cards on a set table. Ours are
code-drawn scenes (linen, plate, napkin, cutlery, envelope with a wax seal, eucalyptus) with our real card
renders, plus what the benchmark lacks on its first image: a big title and two badges. Champagne bronze on
warm linen with blush, Cormorant Garamond headlines + Jost labels: unlike the Funeral (sage), Calendar
(rose), Budget and Resume looks. Every number comes from thanks_content / thanks_design.
"""
from __future__ import annotations

from bot.generators.products import thanks_content as tc
from bot.generators.products import thanks_design as d
from bot.generators.xlsx_gen import Variant
from bot.images.photo_mockup import Placement, PhotoScene
from bot.generators.products import thanks_suite as ts
from bot.images.content import (
    DesignedListing, Feature, FontFace, Identity, ImageSlot, RenderTarget, ScreenRender, Shot, VideoDetail,
)

PROOFS = "proofs-sample"
GUIDE_STEM = "Thank-You-Wording-and-Guide"             # the guide PDF (an extra source, by file stem)
SHEETS = Variant.SAMPLE                                  # the Sample print PDF (US Letter)

IDENTITY = Identity(
    key="thanks",
    accent="9C7B57",            # champagne bronze (brand palette: warm metallic)
    accent_deep="6E5238",
    ink="2B2622",
    paper="F4EEE6",             # warm linen
    wash="F3E3DC",              # blush
    line="E2D6C8",
    display=(FontFace("CormorantGaramond-Medium.ttf", 400), FontFace("CormorantGaramond-SemiBold.ttf", 700)),
    sans=(FontFace("Jost-Regular.ttf", 400), FontFace("Jost-Medium.ttf", 500), FontFace("Jost-SemiBold.ttf", 700)),
    video_background="6E5238",
)


def face(style: str, key: str, width: int = 1800) -> RenderTarget:
    """One card face of the filled example (the proofs file: every face on its own page)."""
    return RenderTarget(f"{style}_{key}", PROOFS, f"zvproof {style} {key}", width, trim=False)


def sheet(style: str, item: str, title: str, width: int = 2600) -> RenderTarget:
    """A whole print sheet of the filled example, found by its page number in the PDF."""
    sheets = d.all_sheets(tc.SAMPLE, d.LETTER)
    page = next(sh for sh in sheets if sh.style.key == style and sh.item_key == item and sh.title == title)
    return RenderTarget(f"sheet_{style}_{item}_{page.number}", SHEETS, f"zvsheet {style} {page.anchor}", max(width, 3600),
                        trim=False)


# The slide editor on image 03 (px in the 1500 px canvas; see thanks/slides.html)
SLIDE_X, SLIDE_Y, SLIDE_H = 607.7, 441.0, 622.0


def headline_box(style: str = "botanical") -> tuple[float, float, float, float]:
    """Where the first menu's "Dinner" sits on the US Letter menu sheet (page fractions), from the layout model."""
    sh = next(x for x in d.all_sheets(tc.SAMPLE, d.LETTER) if x.style.key == style and x.item_key == "menu")
    slot = sh.slots[0]
    p = next(p for p in slot.face.placed if getattr(p.el, "role", "") == "headline")
    inset = p.h * 0.12                     # the line box is taller than the glyphs: hug the word, clear "MENU"
    return ((slot.x + p.x + 0.3) / sh.w, (slot.y + p.y + inset) / sh.h,
            (slot.x + p.x + p.w - 0.3) / sh.w, (slot.y + p.y + p.h - inset) / sh.h)


SIZES_PPI = 64                                      # image 08: every card at this one scale (px per inch)


def sizes_layout() -> tuple:
    """Image 08: (render, label, size, width in inches, x, y) per card, two bottom-aligned rows at one scale."""
    items = {i.key: i for i in tc.ITEMS}
    rows = ((("botanical_sign", "sign"), ("botanical_menu-front", "menu"), ("botanical_card57", "card57")),
            (("botanical_note46", "note46"), ("botanical_a2-front", "a2"), ("botanical_place-1", "place")))
    out, gap = [], 40
    for row, bottom in zip(rows, (930, 1330)):
        widths = [items[k].face_w * SIZES_PPI for _n, k in row]
        x = (1500 - sum(widths) - gap * (len(row) - 1)) / 2
        for (name, key), w in zip(row, widths):
            item = items[key]
            label = {"menu": "Dinner Menu", "a2": "Folded Card (front)"}.get(key, item.name)
            out.append((name, label, item.size.replace(" folded", ""), item.face_w, round(x),
                        round(bottom - item.face_h * SIZES_PPI)))
            x += w + gap
    return tuple(out)


def listing_content() -> DesignedListing:
    n_styles, n_templates = len(tc.STYLES), tc.TEMPLATE_COUNT
    renders = [face(s.key, k, 2400 if k in ("sign", "card57", "note46") else 2000)
               for s in tc.STYLES for k in ("menu-front", "menu-back", "card57", "note46", "a2-front", "place-1",
                                            "sign")]
    menu_sheet = sheet("botanical", "menu", "Dinner Menu, front")
    place_sheet = sheet("oldmoney", "place", "Place Cards (tent)")
    renders += [menu_sheet, sheet("oldmoney", "card57", "Thank You Card 5 x 7 in"), place_sheet,
                RenderTarget("guide_wordings", GUIDE_STEM, "What to write", 2400, trim=False),
                RenderTarget("guide_etiquette", GUIDE_STEM, "When to send them", 2400, trim=False)]
    styles = tuple((s.number, s.name, s.key) for s in tc.STYLES)
    by = tc.STYLE_BY_KEY
    photos = (
        # The owner's photos (assets/thankyou): blank cream cards, found and printed with our designs
        PhotoScene("photo_table", "thankyou/bg1.jpg", (
            Placement((.40, .53), "botanical_menu-front", paper=by["botanical"].bg),
            Placement((.84, .39), "minimal_card57", paper=by["minimal"].bg)), crop=(0.268, 0.07, 0.70)),
        PhotoScene("photo_envelope", "thankyou/bg2.jpg", (
            Placement((.68, .50), "oldmoney_card57", paper=by["oldmoney"].bg, roi=(.50, .24, .86, .76)),)),
        PhotoScene("photo_hand", "thankyou/bg3.jpg", (
            Placement((.50, .40), "botanical_card57", paper=by["botanical"].bg),)),
        PhotoScene("photo_place", "thankyou/bg4.jpg", (
            Placement((.50, .28), "oldmoney_place-1", paper=by["oldmoney"].bg, margin=0.06),), crop=(0.08, 0.06, 0.62)),
        PhotoScene("photo_sign", "thankyou/bg5.jpg", (
            Placement((.50, .41), "botanical_sign", paper=by["botanical"].bg, margin=0.025),), crop=(0.13, 0.06, 0.74)),
        PhotoScene("photo_laptop", "thankyou/bg6.jpg", (
            Placement((.50, .44), "screen_slides", mode="screen"),), crop=(0.17, 0.155, 0.66)),
    )
    screens = (ScreenRender("screen_slides", "thanks/screen_slides", 1600, 1000, (
        ("sheet_render", menu_sheet.name), ("select_box", headline_box()), ("font", "Playfair Display"),
        ("strip_renders", ("botanical_menu-front", "botanical_menu-back", "botanical_card57")))),)
    wording_groups = tuple(group for group, _tip, _lines in tc.WORDINGS)
    slots = (
        ImageSlot("Thank_You_Suite", "thumb", "Thank You Card & Menu", "Wedding template suite",
                  (("photo_render", "photo_table"),
                   ("badge", (str(n_templates), "Templates", f"{n_styles} Styles")),
                   ("pill", "No Canva Needed"), ("pill_sub", "Edit free in Google Slides"))),
        ImageSlot("Thank_You_Card", "card", "The Thank You Card",
                  f"5 x 7 in  ·  Style 2: {by['oldmoney'].name}",
                  (("photo_render", "photo_envelope"),
                   ("style_renders", tuple(f"{st.key}_card57" for st in tc.STYLES)),
                   ("style_names", tuple(st.name for st in tc.STYLES)))),
        ImageSlot("Thank_You_Wordings", "wordings", f"{tc.WORDING_COUNT} Thank-You Wordings", "Ready to copy and sign",
                  (("photo_render", "photo_hand"), ("groups", wording_groups),
                   ("per_group", len(tc.WORDINGS[0][2])))),
        ImageSlot("Place_Cards", "place", "Matching Place Cards", "Shown in Old Money  ·  all 3 styles included",
                  (("photo_render", "photo_place"), ("facts_top", 720),
                   ("facts", (("3.5 x 2 in", "folded tent card"), ("4", "per page, US Letter + A4"))))),
        ImageSlot("Table_Sign", "sign", "Thank You Table Sign", "Soft Botanical  \u00b7  8 x 10 in",
                  (("photo_render", "photo_sign"), ("note_head", "Fits an 8x10 frame"),
                   ("note", "Print at home or at a print shop, on cardstock or photo paper."))),
        ImageSlot("Edit_In_Google_Slides", "slides", "Edit Free in Google Slides", "No Canva account needed",
                  (("photo_render", "photo_laptop"), ("steps_top", 1304),
                   ("steps", (("copy", "Make a copy", "Free Google account"),
                              ("edit", "Click any text", "Names, menu, message"),
                              ("printer", "Download PDF", "Print at 100%"))))),
        ImageSlot("Three_Styles", "styles", f"{n_styles} Styles, {n_templates} Templates",
                  "One matching suite in each style",
                  (("styles", styles),
                   ("column_renders", tuple(f"{st.key}_{k}" for st in tc.STYLES
                                            for k in ("menu-front", "card57", "place-1"))),
                   ("item_names", ("4x9 Menu", "5x7 Card", "4x6 Note", "A2 Folded", "Place Card", "8x10 Sign")))),
        ImageSlot("Six_Designs", "sizes", "Six Designs in Every Style", "Shown to scale  \u00b7  Soft Botanical",
                  (("ppi", SIZES_PPI), ("cards", sizes_layout()))),
        ImageSlot("Print_Sheets", "print", "Print at Home, Cut to Size", "US Letter + A4 print-ready PDFs",
                  (("left_render", menu_sheet.name), ("right_render", place_sheet.name),
                   ("facts", (("Crop marks", "on every page"), ("1 to 4 cards", "per page"),
                              ("Print at 100%", "on cardstock"))))),
        ImageSlot("What_You_Get", "files", "Everything in Your Download", "5 files  \u00b7  instant download",
                  (("files", (("PDF", "7A2E3A", ts.THANK_YOU_FILE, "Your Google Slides links: edit free, no Canva"),
                              ("ZIP", "6E5238", ts.WORD_ZIP, "6 Word files, one per size, 3 styles in each"),
                              ("PDF", "9C7B57", ts.print_name(d.LETTER), f"{d.PRINT_PAGES} pages, ready to print"),
                              ("PDF", "9C7B57", ts.print_name(d.A4), "The same pages on A4"),
                              ("PDF", "7E9A80", ts.GUIDE, f"{tc.WORDING_COUNT} wordings, printing guide, gift tracker"))),
                   ("page_renders", ("guide_wordings", "guide_etiquette")),
                   ("options", ("Google Slides", "Microsoft Word", "Google Docs", "Print-ready PDF")))),
    )
    return DesignedListing(
        title="Wedding Thank You Card & Menu Template Suite",
        format_kicker="Google Slides, Word & Printable PDF",
        renders=tuple(renders),
        identity=IDENTITY,
        slots=slots,
        photos=photos,
        screens=screens,
        video_details=(VideoDetail("photo_table", "zoom", (0.33, 0.62)),
                       VideoDetail("photo_envelope", "pan", (0.68, 0.5))),
        highlights=(f"{n_templates} templates", f"{n_styles} styles", "No Canva needed"),
        features=(
            Feature("pages", f"{n_templates} templates in {n_styles} styles",
                    "Menu + thank-you back, 5x7 card, 4x6 note, A2 folded card, place card, 8x10 sign."),
            Feature("edit", "Edit free in Google Slides", "Or in Word; every word is editable, fonts are free."),
            Feature("printer", "Print-ready PDFs", "US Letter + A4 with crop marks."),
            Feature("list", f"{tc.WORDING_COUNT} thank-you wordings", "Plus a printing guide and a gift tracker."),
        ),
        included=tuple(Shot(f"{s.key}_card57", s.name) for s in tc.STYLES),
        steps=(Feature("copy", "Make a copy", "Open the link and copy the Google Slides deck."),
               Feature("edit", "Edit", "Change names, menu and message."),
               Feature("printer", "Print", "Download the PDF and print at 100%.")),
        apps=("Google Slides", "Microsoft Word", "Google Docs", "US Letter", "A4"),
        compat_note="Google Slides + Word + PDF  ·  Instant download",
    )
