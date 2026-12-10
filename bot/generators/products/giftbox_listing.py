"""Listing images for the Printable Gift Box Templates, in the Brand Style (accent: forest).

Benchmark: a top-selling gift box template bundle. Ours: print-ready true-size
dielines (no Canva needed) with SVG cut files and matching tags, printed onto the owner's photos
(assets/printable-gift-box-template m1-m4). Every number comes from giftbox_content / giftbox_suite.
"""
from __future__ import annotations

from bot.generators.products import giftbox_content as gc
from bot.generators.products import giftbox_suite as gs
from bot.generators.xlsx_gen import Variant
from bot.images import brand
from bot.images.content import DesignedListing, Feature, ImageSlot, RenderTarget, Shot, VideoDetail
from bot.images.photo_mockup import Placement, PhotoScene

IDENTITY = brand.identity(accent="4F7A5A", accent_deep="1F3D2B")      # brand forest
ART = "printable-gift-box-template"


def _px(*points: tuple[int, int]) -> tuple[tuple[float, float], ...]:
    """Points measured on the 2048 px photo, as fractions."""
    return tuple((x / 2048, y / 2048) for x, y in points)


def page(key: str, width: int, name: str) -> RenderTarget:
    return RenderTarget(name, Variant.SAMPLE, gs.marker(key), width, trim=False)


def face(style: str, pattern: str, width: int, name: str) -> RenderTarget:
    """The front face (with its gift label) of a template page of the US Letter Sample."""
    return RenderTarget(name, Variant.SAMPLE, gs.marker(f"{style}-{pattern}"), width, trim=False,
                        box=gs.face_box(style, gc.LETTER))


# m1: three blank white boxes (front faces measured TL, TR, BR, BL). The cube's dieline is turned 90 degrees
# on its page, so its face render is sideways: its corners go in as (BL, TL, TR, BR) to stand it upright.
M1_FACES = (("mini", "tartan", _px((328, 1090), (720, 1090), (720, 1480), (330, 1480))),
            ("cube", "pine", _px((788, 1482), (788, 975), (1283, 975), (1283, 1482))),
            ("tall", "stars", _px((1360, 635), (1752, 635), (1750, 1482), (1352, 1482))))
COVER_CROP = (0.07, 0.14, 0.86)
COVER_OFFSET = 200
# m4: three blank sheets; the gift box and pine (left) and the scissors (right) stay on top.
M4_SHEETS = (("lid-buffalo", _px((82, 615), (678, 614), (678, 1432), (82, 1432)),
              _px((0, 300), (205, 300), (385, 545), (300, 640), (215, 700), (215, 760), (200, 960), (165, 1000),
                  (178, 1345), (0, 1345))),                    # gift box, then the pine sprig and cones (traced tight)
             ("pillow-gingham", _px((724, 614), (1321, 614), (1321, 1432), (724, 1432)), None),
             ("mini-peppermint", _px((1368, 614), (1966, 614), (1966, 1432), (1368, 1432)),
              _px((1985, 1225), (2048, 1205), (2048, 1460), (1830, 1460), (1850, 1405))))
SHEETS_OFFSET = 140
# m2: the sheet, measured (detection runs into the ruler's shadow and overshoots the right edge by 79 px)
M2_SHEET = _px((525, 358), (1518, 358), (1518, 1688), (528, 1688))
M3_FACE = _px((604, 583), (1447, 584), (1437, 1400), (619, 1477))
TILES = (("cube-tartan", "Cube Box"), ("mini-gingham", "Mini Cube"), ("tall-snow", "Tall Box"),
         ("pillow-dots", "Pillow Box"), ("gable-stars", "Gable Box"),
         ("lid-buffalo", "Lid Box"), ("cube-pine", "Pine Sprigs"), ("tall-stripe", "Terracotta Stripe"),
         ("mini-kraft", "Kraft Speckle"), ("pillow-scallop", "Plum Scallop"),
         ("gable-herringbone", "Herringbone"), ("tall-plain", "Plain Outline"), ("tags", "Gift Tags"),
         ("contents", "Clickable Contents"), ("guide", "How-To Guide"))


def listing_content() -> DesignedListing:
    n, styles, patterns = gc.TEMPLATE_COUNT, len(gc.STYLES), len(gc.PRINTED)
    faces = [face(s, p, 1200, f"face_{s}") for s, p, _c in M1_FACES]
    sheets = [page(k, 2000, f"sheet_{k}") for k, _c, _keep in M4_SHEETS]
    tiles = [page(k, 1500, f"tile_{k}") for k, _cap in TILES]
    hand = face("mini", "tartan", 1800, "hand_face")          # upright (the cube page is turned)
    flat = page("cube-snow", 2200, "flat_page")
    inside = [page(k, 1800, f"inside_{k}") for k in ("contents", "guide", "tags")]
    lens = page("gable-stars", 6400, "lens_gable")             # the same page as the close-up
    close = page("gable-stars", 2400, "close_gable")
    spec_page = page("pillow-stripe", 2400, "spec_pillow")
    photos = (PhotoScene("photo_cover", f"{ART}/m1.png.jpg",
                         tuple(Placement((0.5, 0.5), f"face_{s}", margin=0.0, stretch=True, corners=c)
                               for s, _p, c in M1_FACES), crop=COVER_CROP),
              PhotoScene("photo_sheets", f"{ART}/m4.png.jpg",
                         tuple(Placement((0.5, 0.5), f"sheet_{k}", margin=0.0, stretch=True, corners=c,
                                         occluded=keep is not None, keep=keep)
                               for k, c, keep in M4_SHEETS)),
              PhotoScene("photo_flat", f"{ART}/m2.png.jpg",
                         (Placement((0.5, 0.5), "flat_page", margin=0.0, stretch=True, corners=M2_SHEET),)),
              PhotoScene("photo_hand", f"{ART}/m3.png.jpg",
                         (Placement((0.5, 0.5), "hand_face", margin=0.0, stretch=True, corners=M3_FACE),)))
    slots = (
        ImageSlot("Gift_Box_Templates", "cover", "Gift Box Templates", "Printable PDF · SVG cut files",
                  (("subtitle", (f"{styles} box styles", f"{patterns} patterns", "matching gift tags")),
                   ("photo", ("photo_cover", COVER_OFFSET)),
                   ("renders", ("photo_cover",)),
                   ("seal", (str(n), "Templates")),
                   ("badges", ("Letter + A4 + SVG", "Christmas & Everyday")))),
        ImageSlot("Everything_Included", "included", f"{n} Templates Included", "Everything included",
                  (("subtitle", (f"{styles} styles", f"{patterns} patterns + plain", "gift tags", "guide")),
                   ("tiles", tuple((f"tile_{k}", cap) for k, cap in TILES)),
                   ("renders", tuple(f"tile_{k}" for k, _cap in TILES)),
                   ("cols", 5), ("tile_width", 196),
                   ("chip", f"{gs.page_count()} pages · US Letter + A4"))),
        ImageSlot("Print_Cut_Fold", "signature", "Print, Cut and Fold", "Ready to print",
                  (("subtitle", ("True-size templates", "cut + fold lines marked")),
                   ("photo", ("photo_sheets", SHEETS_OFFSET)),
                   ("renders", ("photo_sheets",)),
                   ("notes", (("Print at 100%", "Cardstock, US Letter or A4"),
                              ("Cut + score", "Solid = cut, dashed = fold"),
                              ("Glue + give", "Gift label on the front"))))),
        ImageSlot("Made_To_Give", "device", "Made to Give", "Gift-ready",
                  (("subtitle", ("A label on every box",)),
                   ("photo", ("photo_hand", 1500, -400, -230)), ("panel_width", 700), ("renders", ("photo_hand",)),
                   ("apps", "Home printer · cardstock"),
                   ("features", (("Gift label", "For ___ / From ___"), ("Matching tags", "One for every pattern"),
                                 ("SVG cut files", "Cricut and Silhouette"))))),
        ImageSlot("Inside_The_PDF", "showcase", "Contents, Guide and Tags", "Inside the PDF",
                  (("subtitle", ("Tap a swatch", "jump to the template")),
                   ("pages", (("inside_contents", "Clickable Contents", "A swatch for every template"),
                              ("inside_guide", "How-To Guide", "Sizes, paper, tips"),
                              ("inside_tags", "Gift Tags", f"{patterns} matching tags"))),
                   ("page_width", 430), ("top", 540), ("raise", 52),
                   ("renders", ("inside_contents", "inside_guide", "inside_tags")))),
        ImageSlot("Box_Styles", "versions", "True-Size Templates", "Print and fold",
                  (("subtitle", (f"{styles} box styles", "cut + fold lines marked")),
                   ("photo", ("photo_flat", 170)), ("renders", ("photo_flat",)),
                   ("labels", ((72 + 0.9 * 1356, "Cube Box", gc.BY_STYLE["cube"].size),)),   # beside the sheet
                   ("label_top", 1150))),
        ImageSlot("How_It_Works", "steps", "Print, Fold, Give", "How it works",
                  (("subtitle", ("Print", "cut", "fold", "glue")),
                   ("steps", (("inside_contents", "Pick a box", "Tap a swatch"),
                              ("tile_cube-tartan", "Print + cut", "On cardstock"),
                              ("hand_face", "Fold + give", "Label on the front"))),
                   ("render_height", 470), ("render_max_width", 356),
                   ("renders", ("inside_contents", "tile_cube-tartan", "hand_face")))),
        ImageSlot("Close_Up", "closeup", "Crisp Fold Lines", "Close-up",
                  (("subtitle", ("Solid cut lines", "dashed folds")),
                   ("render", "close_gable"), ("lens_render", "lens_gable"), ("page_width", 560),
                   ("zoom", (0.1, 0.1, 0.5, 0.4)), ("lens", 560),
                   ("notes", (("True size", "Print at 100%"), ("Glue areas marked", "No guessing"))),
                   ("renders", ("close_gable", "lens_gable")))),
        ImageSlot("Print_And_Use", "specs", "Print at Home", "Sizes and details",
                  (("subtitle", ("Instant download", "print as often as you like")),
                   ("render", "spec_pillow"), ("page_width", 520),
                   ("rows", (("Templates", f"{n} ({styles} styles x {len(gc.PATTERNS)})"),
                             ("Patterns", f"{patterns} + plain outline"),
                             ("Paper", "US Letter + A4"),
                             ("Pages", f"{gs.page_count()} per PDF"),
                             ("Cut files", f"{styles} SVG (Cricut, Silhouette)"),
                             ("Printing", "Home printer, 100% scale"))),
                   ("renders", ("spec_pillow",)))),
        ImageSlot("What_You_Get", "files", "Your Download", "What you get",
                  (("subtitle", (f"{len(gs.BUYER_FILES)} files", "instant download")),
                   ("files", (*(("PDF", gs.print_name(p), f"All {gs.page_count()} pages, {p.label}") for p in gc.PAPERS),
                              ("ZIP", gs.SVG_ZIP, f"{styles} SVG cut files"))),
                   ("badges", ("Instant Download",)))),
    )
    return DesignedListing(
        title="Printable Gift Box Templates",
        format_kicker="Printable PDF · SVG cut files",
        renders=(*faces, *sheets, *tiles, hand, flat, *inside, lens, close, spec_page),
        photos=photos,
        identity=IDENTITY,
        slots=slots,
        video_details=(VideoDetail("tile_cube-tartan", "zoom", (0.5, 0.5)),
                       VideoDetail("inside_contents", "pan", (0.5, 0.5))),
        highlights=(f"{n} gift box templates", f"{styles} box styles", "SVG cut files"),
        features=(
            Feature("pages", f"{n} templates", f"{styles} box styles x {patterns} patterns + a plain outline."),
            Feature("printer", "US Letter + A4", "True size, cut and fold lines marked."),
            Feature("list", "Tags + SVG", "Matching gift tags and Cricut / Silhouette cut files."),
        ),
        included=tuple(Shot(f"tile_{k}", cap) for k, cap in TILES[:3]),
        steps=(Feature("printer", "Print", "Print on cardstock at 100%."),
               Feature("edit", "Cut + fold", "Cut the outline, score the dashed lines."),
               Feature("list", "Give", "Glue, fill and add the tag.")),
        apps=("PDF", "SVG"),
        compat_note="Printable PDF + SVG  ·  Instant download",
    )
