"""Listing images for the Junk Journal Illusion Pockets ("Curiosity Shop"), in the Brand Style (accent:
deep teal).

Benchmark: a top-selling illusion pockets kit. Ours: new curiosity-shop art (the owner's), two-piece pockets with traced
cut, window and glue lines, ephemera inserts and journaling cards, US Letter + A4. Every count is read from the
prepared art (pockets_art), so the images and the text only claim what the files hold.
"""
from __future__ import annotations

from functools import lru_cache

from bot.generators.products import pockets as pk
from bot.generators.products import pockets_art as pa
from bot.generators.xlsx_gen import Variant
from bot.images import brand
from bot.images.content import DesignedListing, Feature, ImageSlot, RenderTarget, Shot, VideoDetail
from bot.images.photo_mockup import Placement, PhotoScene

IDENTITY = brand.identity(accent="4F8580", accent_deep="2E5E5A")      # brand deep teal
ART = pa.ART_FOLDER
# m1: the open journal's two blank pages (TL, TR, BR, BL; 2048 px photo, measured)
SPREAD_CORNERS = (((305, 447), (1010, 447), (1017, 1550), (302, 1557)),
                  ((1032, 440), (1745, 440), (1745, 1550), (1032, 1550)))


@lru_cache(maxsize=1)
def n() -> dict[str, int]:
    c = pk.counts(pa.prepare())
    return {**c, "pages": pk.page_count(), "pieces": c["pockets"] + c["inserts"] + c["cards"]}


def etsy_title() -> str:
    c = n()
    return (f"Junk Journal Illusion Pockets Printable, Curiosity Shop Ephemera, {c['pockets']} Two-Piece Pockets, "
            f"{c['inserts']} Inserts, Journaling Cards, Tags, Letter A4")


ETSY_TAGS = ("illusion pockets", "junk journal pocket", "vintage ephemera", "junk journal kit", "printable ephemera",
             "journal inserts", "scrapbook pockets", "journaling cards", "interactive journal", "junk journal tags",
             "curiosity shop", "printable pockets", "vintage junk journal")


def etsy_description() -> str:
    c = n()
    return f"""These junk journal illusion pockets printable pieces turn a page into a little curiosity shop: an insert slides into each pocket and shows through its window as if it sits inside.

WHAT IS INCLUDED ({c['pages']} pages, US Letter and A4)
- {c['pockets']} illusion pockets, each a front with a window + a back with a vintage lining: {", ".join(pk.NAMES[p.name] for p in pa.prepare()["pockets"])}
- {c['inserts']} painted ephemera inserts: botanicals, butterflies, keys, tickets, letters, books, tea tins and more
- {c['journaling cards']} journaling cards (lined, grid and dot), {c['tags']} tags and {c['fold cards']} fold-out cards
- Dashed cut lines, window cut lines and a shaded glue band on every piece
- A step-by-step how-to page

HOW IT WORKS
1. Print at 100% on card stock.
2. Cut out the front and the back, then the window.
3. Glue the front onto the back on the shaded band (sides and bottom) and slide your inserts in from the top.

This is a digital download. No physical item will be shipped."""


def page(key: str, width: int, name: str | None = None, box: tuple | None = None,
         anchors: tuple[str, ...] = ()) -> RenderTarget:
    return RenderTarget(name or f"page_{key}", Variant.SAMPLE, pk.marker(key), width, trim=False, box=box,
                        anchors=anchors)


SIG_ANCHORS = ("Cut out both pieces", "Cut the window", "sides and bottom. Keep the top open.", "Slide in an insert")


def tiles() -> tuple[tuple[str, str], ...]:
    c = n()
    out = [("cover", "Cover"), ("howto", "How-To Guide")]
    for pg in pk.pages(pa.prepare()):
        if pg["kind"] == "pockets":
            k = len(pg["pockets"])
            out.append((pg["key"], f"Pocket {pg['first']}" if k == 1 else f"Pockets {pg['first']}-{pg['first'] + k - 1}"))
    out += [(f"ephemera-{i + 1}", f"Ephemera {i + 1}") for i in range(c["sheets"])]
    out += [("cards", "Journaling Cards"), ("tags", "Tags + Fold Cards")]
    return tuple(out[:9])                     # 3 even rows of 3 (the page count is in the subtitle)


def listing_content() -> DesignedListing:
    c = n()
    spread = [page(k, 1600, f"spread_{k}", box=pk.DEMO_BOX) for k in ("demo-left", "demo-right")]
    tile_list = tiles()
    tile_renders = [page(k, 1000, f"tile_{k}") for k, _cap in tile_list]
    sig = page("howto", 2900, "sig_howto", anchors=SIG_ANCHORS)
    pocket_page = page("pockets-1", 2600, "close_pockets")
    lens = page("pockets-1", 6000, "lens_pockets")
    flat = [page(k, 1500, f"flat_{k}") for k in ("pockets-1", "ephemera-1", "cards")]
    inside = [page(k, 1800, f"inside_{k}") for k in ("ephemera-3", "cards", "tags")]
    steps = [page("pockets-2", 1800, "step_cut"), page("howto", 1800, "step_glue"), page("demo-left", 1800, "step_fill",
                                                                                         box=pk.DEMO_BOX)]
    spec = page("cover", 2200, "spec_cover")
    photos = (
        PhotoScene("photo_spread", f"{ART}/m1.jpg",
                   tuple(Placement((sum(x for x, _ in cc) / 4 / 2048, sum(y for _, y in cc) / 4 / 2048), f"spread_{k}",
                                   margin=0.0, stretch=True, corners=tuple((x / 2048, y / 2048) for x, y in cc))
                         for k, cc in zip(("demo-left", "demo-right"), SPREAD_CORNERS)),
                   crop=(0.14, 0.15, 0.71)),
        PhotoScene("photo_sheets", f"{ART}/m3.jpg",
                   tuple(Placement(s, f"flat_{k}", margin=0.0, stretch=True)
                         for k, s in zip(("pockets-1", "ephemera-1", "cards"), ((0.198, 0.5), (0.499, 0.5), (0.8, 0.5)))),
                   crop=(0.127, 0.0, 1.0)),
    )
    total = c["pockets"] + c["inserts"] + c["cards"]
    slots = (
        ImageSlot("Junk_Journal_Illusion_Pockets", "cover", "Illusion Pockets", "Curiosity shop junk journal kit",
                  (("subtitle", (f"{c['pockets']} pockets", f"{c['inserts']} inserts", f"{c['cards']} cards + tags")),
                   ("photo", ("photo_spread", 170)),
                   ("renders", ("photo_spread",)),
                   ("seal", (str(total), "Pieces")),
                   ("badges", ("Print · Cut · Glue", "US Letter + A4")))),
        ImageSlot("Everything_Included", "included", "Everything Included", "The kit",
                  (("subtitle", (f"{c['pages']} pages", "pockets, inserts, cards", "how-to guide")),
                   ("tiles", tuple((f"tile_{k}", cap) for k, cap in tile_list)),
                   ("renders", tuple(f"tile_{k}" for k, _cap in tile_list)),
                   ("cols", 3), ("tile_width", 198),
                   ("chip", f"{c['pockets']} pockets · {c['inserts']} inserts · {c['cards']} cards + tags · US Letter + A4"))),
        ImageSlot("Easy_To_Make", "signature", "Easy to Make", "The details",
                  (("subtitle", ("Step-by-step guide", "cut and glue lines on every piece")),
                   ("render", "sig_howto"), ("page_width", 655),
                   ("anchor_render", "sig_howto"), ("anchor_texts", SIG_ANCHORS),
                   ("notes", (("Dashed cut lines", "Around every piece", "Cut out both pieces"),
                              ("Window cut line", "In red on each front", "Cut the window"),
                              ("Shaded glue band", "Sides and bottom only", "sides and bottom. Keep the top open."),
                              ("Slide in inserts", "From the open top", "Slide in an insert"))),
                   ("renders", ("sig_howto",)))),
        ImageSlot("Print_Cut_Collect", "device", "Print, Cut, Collect", "Instant download",
                  (("subtitle", ("Print at home", "on card stock")),
                   ("photo", ("photo_sheets", 1300, -322, -182)), ("panel_width", 700), ("renders", ("photo_sheets",)),
                   ("apps", "Any PDF reader · US Letter + A4"),
                   ("features", (("Real-size pieces", "Print at 100%"),
                                 ("Traced cut lines", "Window + outline"),
                                 ("Glue band marked", "Top stays open"))))),
        ImageSlot("Inserts_And_Cards", "showcase", "Inserts and Cards", "Inside the kit",
                  (("subtitle", (f"{c['inserts']} painted inserts", f"{c['cards']} cards + tags")),
                   ("pages", (("inside_ephemera-3", "Painted Ephemera", "Cut on the dashed line"),
                              ("inside_cards", "Journaling Cards", "Lined, grid and dot"),
                              ("inside_tags", "Tags + Fold Cards", "Fold on the dotted line"))),
                   ("page_width", 430), ("top", 540), ("raise", 52),
                   ("renders", tuple(f"inside_{k}" for k in ("ephemera-3", "cards", "tags"))))),
        ImageSlot("Two_Piece_Pockets", "versions", "Two-Piece Pockets", "How they work",
                  (("subtitle", ("A front with a window", "a back with a lining")),
                   ("photo", ("photo_sheets", 240)), ("renders", ("photo_sheets",)),
                   ("labels", ((72 + 0.5 * 1356, "Print, cut, glue", "Inserts slide in from the top"),)),
                   ("label_top", 1262))),
        ImageSlot("How_It_Works", "steps", "Cut, Glue, Fill", "How it works",
                  (("subtitle", ("About 10 minutes a pocket", "no special tools")),
                   ("steps", (("step_cut", "Cut", "Front, back, window"),
                              ("step_glue", "Glue", "Sides and bottom"),
                              ("step_fill", "Fill", "Slide in your inserts"))),
                   ("render_height", 470), ("render_max_width", 356),
                   ("renders", ("step_cut", "step_glue", "step_fill")))),
        ImageSlot("Close_Up", "closeup", "Painted Details", "Close-up",
                  (("subtitle", ("Vintage curiosity-shop art", "real-size pieces")),
                   ("render", "close_pockets"), ("lens_render", "lens_pockets"), ("page_width", 590),
                   ("zoom", (0.55, 0.08, 0.95, 0.38)), ("lens", 560),
                   ("notes", (("Lined backs", "Vintage wallpaper inside"),
                              ("Traced cut lines", "Window and outline"))),
                   ("renders", ("close_pockets", "lens_pockets")))),
        ImageSlot("Kit_Details", "specs", "Kit Details", "The details",
                  (("subtitle", ("Instant download", "print as often as you like")),
                   ("render", "spec_cover"), ("page_width", 520),
                   ("rows", (("Pockets", f"{c['pockets']}, front + back"),
                             ("Inserts", f"{c['inserts']} painted pieces"),
                             ("Cards + tags", f"{c['cards']}"),
                             ("Pages", f"{c['pages']} per size"),
                             ("Paper", "US Letter + A4"),
                             ("Guide", "Step-by-step how-to"))),
                   ("renders", ("spec_cover",)))),
        ImageSlot("What_You_Get", "files", "Your Download", "What you get",
                  (("subtitle", (f"{len(pk.PAPERS)} files", "instant download")),
                   ("files", tuple(("PDF", pk.print_name(p), f"All {c['pages']} pages, {p.label}") for p in pk.PAPERS)),
                   ("badges", ("Instant Download",)))),
    )
    return DesignedListing(
        title=pk.PRODUCT_NAME,
        format_kicker="Printable PDF, US Letter + A4",
        renders=(*spread, *tile_renders, sig, pocket_page, lens, *flat, *inside, *steps, spec),
        photos=photos,
        identity=IDENTITY,
        slots=slots,
        video_details=(VideoDetail("sig_howto", "zoom", (0.5, 0.3)), VideoDetail("tile_pockets-1", "pan", (0.5, 0.5))),
        highlights=(f"{c['pockets']} pockets", f"{c['inserts']} inserts", f"{c['cards']} cards"),
        features=(
            Feature("pages", f"{c['pockets']} pockets", "Illusion pockets (front + back) with traced cut lines."),
            Feature("list", f"{c['inserts']} inserts", "Painted vintage ephemera to slide in."),
            Feature("printer", "US Letter + A4", "Print at home on card stock."),
        ),
        included=tuple(Shot(f"tile_{k}", cap) for k, cap in tile_list[:3]),
        steps=(Feature("printer", "Print", "On card stock."),
               Feature("edit", "Cut + glue", "Front, back, window."),
               Feature("list", "Fill", "Slide in inserts.")),
        apps=("PDF",),
        compat_note="Printable PDF, US Letter + A4  ·  Instant download",
        format_words="Printable PDF",
        sizes="US Letter and A4.",
    )


def listing_facts() -> dict[str, int]:
    c = n()
    return {"pockets": c["pockets"], "two-piece pockets": c["pockets"], "inserts": c["inserts"],
            "ephemera inserts": c["inserts"], "painted inserts": c["inserts"], "pages": c["pages"],
            "journaling cards": c["journaling cards"], "tags": c["tags"], "fold cards": c["fold cards"],
            "fold-out cards": c["fold cards"], "pieces": c["pockets"] + c["inserts"] + c["cards"],
            "files": len(pk.PAPERS)}
