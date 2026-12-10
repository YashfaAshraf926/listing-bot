"""Brand Style for listing images: one layout system for every listing (references/brand_style.md).

Every product uses the same cream base, fonts, title position and sizes, badge and seal shapes, margins,
footer and 10-image sequence. Only the product content and ONE accent color change per product.
The templates live in bot/images/templates/brand/ (one file per slot); `identity()` gives a product its
Identity with the fixed brand values and its accent; the board (references/brand_style_board.png) is
rendered from the same tokens:

    python -m bot.images.brand board
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass
from pathlib import Path

from bot.config import PROJECT_ROOT
from bot.images.content import FontFace, Identity

# --- fixed brand tokens (never change per product) ---------------------------------------------------------
PAPER = "F6F0E6"            # brand cream base
PAPER_LIGHT = "FBF8F2"
INK = "2A2622"
MUTED = "6E675E"
GOLD = "B7892F"             # brand gold: hairlines, seal ring, badge edge
WASH = 0.24                 # stage tint: this share of the accent over the cream
CANVAS = 1500               # CSS px (rendered at 2x = 3000 x 3000)
MARGIN = 72                 # outer margin, CSS px
DISPLAY = (FontFace("ListingSerif-Regular.ttf", 400), FontFace("ListingSerif-SemiBold.ttf", 700),
           FontFace("ListingSerif-MediumItalic.ttf", 700, "italic"))
SANS = (FontFace("Jost-Regular.ttf", 400), FontFace("Jost-Medium.ttf", 500), FontFace("Jost-SemiBold.ttf", 700))
TYPE = {                    # CSS px on the 1500 canvas
    "kicker": 24, "title_thumb": 128, "title": 92, "subtitle_thumb": 32, "subtitle": 30,
    "badge": 30, "seal_number": 104, "seal_label": 28, "label": 28, "footer": 19,
}
TEMPLATE_DIR = "brand"


@dataclass(frozen=True)
class SlotSpec:
    number: int
    template: str
    role: str
    layout: str


# The fixed 10-image sequence: every listing follows this order and these layouts.
SEQUENCE = (
    SlotSpec(1, "cover", "Thumbnail", "Kicker + big title + subtitle top-center; product large on the stage "
             "(fanned pages or a device); seal top-right; 1-2 badges bottom-left."),
    SlotSpec(2, "included", "Everything included", "Title block; a grid of real page tiles with captions on the "
             "stage; a gold count chip top-right of the stage."),
    SlotSpec(3, "signature", "The signature feature", "Title block; one real page large on the left of the stage; "
             "3-4 numbered callout cards on the right, lines to real elements."),
    SlotSpec(4, "device", "The digital part", "Title block; the digital version on a laptop/tablet (or the "
             "editable file) with 3 feature chips under it."),
    SlotSpec(5, "showcase", "Inside pages", "Title block; 3 real pages side by side, each with a caption."),
    SlotSpec(6, "versions", "Versions and sizes", "Title block; the same page in each size/color/version in a "
             "row, labeled chips under each."),
    SlotSpec(7, "steps", "How it works", "Title block; 3 numbered columns, each a real mini render + 1 line."),
    SlotSpec(8, "closeup", "Close-up detail", "Title block; a sharp macro crop of the filled Sample in a "
             "round lens over the page, 2 notes."),
    SlotSpec(9, "specs", "Print and use", "Title block; a clean spec table: sizes, paper, apps, pages."),
    SlotSpec(10, "files", "What you get", "Title block; one row per download file with icon, name and "
             "what it holds; an 'Instant download' badge."),
)


def _mix(a: str, b: str, t: float) -> str:
    """Hex color a blended into b (t = share of a)."""
    pa = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    pb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    return "".join(f"{round(x * t + y * (1 - t)):02X}" for x, y in zip(pa, pb))


def identity(accent: str, accent_deep: str, video_background: str | None = None) -> Identity:
    """A product's Identity: the fixed brand plus its one accent (deep = text/badge shade of the accent)."""
    return Identity(key=TEMPLATE_DIR, accent=accent, accent_deep=accent_deep, ink=INK, paper=PAPER,
                    wash=_mix(accent, PAPER, WASH), line=_mix(accent, PAPER, 0.38), display=DISPLAY, sans=SANS,
                    video_background=video_background or accent_deep)


# --- the style board ---------------------------------------------------------------------------------------

ACCENT_EXAMPLES = (("Sage", "6F8B71", "3E5A46"), ("Terracotta", "B86F52", "7A4030"), ("Dusty blue", "6E8AA6", "3D5670"),
                   ("Plum", "8A6585", "573F55"), ("Forest", "4F7A5A", "1F3D2B"))


# --- rich collage thumbnail (Rule 13, owner Dec 2, 2026) ---------------------------------------------------------
# A slim light title band (top), a big hero cover in the center, real pages filling the rest: a column of 3 on
# each side and a row of 3 under the cover (outer spots first), tilted for a hand-laid look; a slim band at the
# bottom carries the 2 badge phrases and the shop-name mark. Nothing covers product text: the seal sits on the
# cover's flower corner.
COLLAGE_BAND = 150                         # title band height (CSS px)
COLLAGE_FOOT = 84                          # bottom band height
COLLAGE_SPOTS = ((-36, 168), (1116, 168), (-36, 578), (1116, 578), (-36, 988), (1116, 988),
                 (250, 1150), (830, 1150), (540, 1170))
COLLAGE_TILT = (-3, 3, 2, -2, -2, 3, 2, -2, 0)
COLLAGE_PAGE_W = 420
COLLAGE_HERO = (370, 196, 760)             # x, y, width of the hero cover (CSS px)


def collage(hero: str, pages: tuple[str, ...], background: str, band: str, strip: tuple[str, ...],
            backdrop: Path | None = None, band_art: Path | None = None) -> dict:
    """Template data for a full-frame collage thumbnail: `pages` (8-12 render names) around one big `hero` cover on a
    theme-colored `background`, under a slim `band`-colored title band; `strip`: the badge phrases (Rule 13).
    `backdrop` (the owner's full-bleed art behind the pages) and `band_art` (the owner's title band art, sized to
    the band) replace the flat colors, which stay as their fallback."""
    if not 8 <= len(pages) <= len(COLLAGE_SPOTS):
        raise ValueError(f"A collage shows 8-{len(COLLAGE_SPOTS)} pages around the cover; got {len(pages)}.")
    spots = tuple((name, x, y, COLLAGE_PAGE_W, COLLAGE_TILT[i])
                  for i, (name, (x, y)) in enumerate(zip(pages, COLLAGE_SPOTS)))
    return {"hero": (hero, *COLLAGE_HERO), "pages": spots, "background": background, "band": band,
            "strip": strip, "band_h": COLLAGE_BAND, "foot_h": COLLAGE_FOOT,
            "backdrop": backdrop.resolve().as_uri() if backdrop else "",
            "band_art": band_art.resolve().as_uri() if band_art else ""}


def homography_css(quad, w: float, h: float) -> str:
    """CSS matrix3d that maps a w x h box (transform-origin 0 0) onto `quad` (TL, TR, BR, BL canvas points): a page
    laid exactly on a sheet in a photo, following its angle and perspective."""
    import numpy as np
    src = [(0, 0), (w, 0), (w, h), (0, h)]
    rows, rhs = [], []
    for (x, y), (u, v) in zip(src, quad):
        rows += [[x, y, 1, 0, 0, 0, -u * x, -u * y], [0, 0, 0, x, y, 1, -v * x, -v * y]]
        rhs += [u, v]
    a, b, c, d, e, f, g, k = np.linalg.solve(np.array(rows, float), np.array(rhs, float))
    m = (a, d, 0, g, b, e, 0, k, 0, 0, 1, 0, c, f, 0, 1)
    return "matrix3d(" + ", ".join(f"{v:.8g}" for v in m) + ")"


def banner(pages: tuple[tuple[str, int, int, int, float], ...], backdrop: Path, band: str, *, band_h: int = 270,
           title_px: int = 108, sub_px: int = 50, band_alpha: float = 0.9,
           props: tuple[tuple[Path, int, int, int], ...] = (), seal: tuple | None = None,
           quads: tuple[tuple[str, tuple], ...] = (), aspect: float = 8.5 / 11, band_bottom: bool = False,
           band_bg: str = "", mock: tuple[int, int, int, int] | None = None, overlays: tuple = (),
           scene: str = "") -> dict:
    """Template data for a Rule 15 "banner" thumbnail (built on a model with this layout): the owner's photo full
    bleed, a pale `band`-colored title band across the top (title + one subtitle line), and 2-4 large printed
    pages fanned edge to edge below it, bleeding off the bottom. `pages`: (render name, x, y, width, tilt) back to
    front. `props`: the owner's cut-out art over the scene, (png, x, y, height), never over product text; `seal`:
    an optional round seal (big text, small text, center x, center y, diameter) on a page corner. `quads`: pages laid
    on sheets in the photo instead, (render name, (TL, TR, BR, BL) canvas points), back to front, `aspect` = page
    width / height. `band_bottom`: the title band at the bottom (when the photo's top must stay clear), `band_bg` its
    CSS background (default: the band color). `mock`: (x0, y0, x1, y1) the part of the photo that is a product
    mockup (e.g. the gift box holding our pages): measured as product by the Quality Gate, like any photo mockup.
    `overlays`: polygons (canvas points) of the photo drawn again over the pages (a lid or a box wall in front of
    them), so the pages sit inside the scene. `scene`: a photo scene render (our pages already warped onto the
    photo's sheets) used as the backdrop instead of `backdrop`; it holds the pages itself."""
    if not scene and not 2 <= len(pages) + len(quads) <= 4:
        raise ValueError(f"A banner thumbnail shows 2-4 large pages; got {len(pages) + len(quads)}.")
    for name, quad in quads:
        if len(quad) != 4:
            raise ValueError(f"{name}: a page quad needs 4 corners (TL, TR, BR, BL).")
    qw = 1000.0
    qh = round(qw / aspect, 1)
    if not scene and not backdrop.is_file():
        raise FileNotFoundError(f"Banner backdrop missing: {backdrop}")
    r, g, b = (int(band[i:i + 2], 16) for i in (0, 2, 4))
    for png, *_ in props:
        if not Path(png).is_file():
            raise FileNotFoundError(f"Banner prop missing: {png}")
    return {"props": tuple((Path(png).resolve().as_uri(), x, y, h) for png, x, y, h in props), "seal": seal,
            "pages": tuple(pages), "backdrop": "" if scene else backdrop.resolve().as_uri(), "scene": scene,
            "band": band,
            "band_rgba": f"rgba({r},{g},{b},{band_alpha})", "band_h": band_h, "title_px": title_px, "sub_px": sub_px,
            "quads": tuple((name, qw, qh, homography_css(quad, qw, qh)) for name, quad in quads),
            "mock": mock, "overlays": tuple(", ".join(f"{x}px {y}px" for x, y in poly) for poly in overlays),
            "band_bottom": band_bottom, "band_bg": band_bg or f"rgba({r},{g},{b},{band_alpha})"}


RICH_BAND = 300                           # title band height on images 02-10 (kicker, title, subtitle)


def rich(slots: tuple, frame: Path, wash: str, band: str, *, band_img: Path | None = None,
         frames: dict[str, Path] | None = None) -> tuple:
    """Images 02-10 in the rich style: every slot after the cover gets the product's watercolor `frame` as its
    background (`wash`: its center color) and the slim `band`-colored title and footer bands (Rule 13).
    `band_img`: the owner's painted title band behind the title; `frames`: another background per slot name."""
    def data(name: str) -> dict:
        return {"frame": ((frames or {}).get(name) or frame).resolve().as_uri(), "wash": wash, "band": band,
                "band_h": RICH_BAND, "band_img": band_img.resolve().as_uri() if band_img else ""}
    return (slots[0], *(type(s)(s.name, s.template, s.headline, s.kicker, (*s.data, ("rich", data(s.name))))
                        for s in slots[1:]))


def render_board(out: Path, examples: list[Path] = ()) -> Path:
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    from bot.templating import BrandEnvironment
    from playwright.sync_api import sync_playwright

    from bot.images.render import TEMPLATES_DIR
    env = BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), autoescape=select_autoescape(["html"]))
    html = env.get_template("brand/board.html").render(
        fonts=(PROJECT_ROOT / "assets" / "fonts").resolve().as_uri(), paper=PAPER, ink=INK, muted=MUTED, gold=GOLD,
        type=TYPE, margin=MARGIN, sequence=SEQUENCE, accents=[(n, a, d, _mix(a, PAPER, WASH)) for n, a, d in ACCENT_EXAMPLES],
        accent=ACCENT_EXAMPLES[0][1], deep=ACCENT_EXAMPLES[0][2], wash=_mix(ACCENT_EXAMPLES[0][1], PAPER, WASH),
        line=_mix(ACCENT_EXAMPLES[0][1], PAPER, 0.38), examples=[e.resolve().as_uri() for e in examples])
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".html")
    tmp.write_text(html, encoding="utf-8")
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 2400, "height": 1500}, device_scale_factor=1.5)
            page.goto(tmp.resolve().as_uri(), wait_until="load")
            page.evaluate("document.fonts.ready")
            page.screenshot(path=str(out), full_page=True)
        finally:
            browser.close()
    tmp.unlink()
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m bot.images.brand")
    parser.add_argument("cmd", choices=("board",))
    parser.add_argument("--examples", default="", help="a product's 02 Listing Images folder: its first 3 images")
    args = parser.parse_args(argv)
    from bot.config import load_config
    load_config()                                # .env: where the headless browser is installed
    examples = sorted(Path(args.examples).glob("0[1-3]_*.png")) if args.examples else []
    print(render_board(PROJECT_ROOT / "references" / "brand_style_board.png", examples))
    return 0


if __name__ == "__main__":
    sys.exit(main())
