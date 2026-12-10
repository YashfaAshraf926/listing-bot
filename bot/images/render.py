"""Render listing-image templates to PNG with Playwright (headless Chromium).

Pages are laid out on a 1500 CSS px square and captured at device scale 2,
giving 3000 x 3000 px images. Each headline's size, text and colours are
measured in the browser, so readability is enforced, not assumed.
"""
from __future__ import annotations

import logging
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Mapping

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape

from bot.templating import BrandEnvironment
from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

from bot.colours import contrast_ratio, hex_to_rgb
from bot.config import AppConfig
from bot.images.content import MAX_HEADLINE_WORDS
from bot.images.mockup import DeviceSprites
from bot.images.plan import ImageSpec, ListingImageError
from bot.images.renders import Render

log = logging.getLogger(__name__)

TEMPLATES_DIR = Path(__file__).parent / "templates"
CANVAS_CSS_PX = 1500
SCALE = 2                               # -> 3000 x 3000 px
MIN_HEADLINE_PX = 140                   # PRD 9.1, measured on the 3000 px image
MIN_HEADLINE_CONTRAST = 4.5             # WCAG AA for text
MIN_SCREEN_RATIO = 2.0                  # screen/card images >= 2x their on-screen pixels (crisp text)
MIN_ART_RATIO = 0.65                    # decorative watercolor art (soft by nature): e.g. a 2048 px frame across 3000 px
# Quality Gate (owner, PERMANENT, all 10 images of every brand-style listing), measured on a 300 px copy:
GATE_IMAGES = 10
# Richness (Rule 13, owner Dec 1, 2026), for listings marked `rich` on images 01-02: calibrated on top sellers'
# thumbnails (rich collage: 2% plain, 4% deep color) against our pale previews (30-35% plain)
MAX_PLAIN_SHARE = 0.10                  # flat white/cream area (10 px cells at 300 px) <= 10% of the image
MIN_DEEP_SHARE = 0.03                   # deep theme color or gold (saturation and value >= 0.35) >= 3% of the pixels
MIN_BUNDLE_PAGES = 8                    # bundle thumbnails (and image 02) show at least 8 real pages
MIN_PRODUCT_SHARE = 0.75                # the product (pages, cards, photo, callouts) covers >= 75% of the frame
MAX_EMPTY_SHARE = 0.15                  # no empty (flat, product-free) area larger than 15% of the image
MIN_KEY_TEXT_CSS = 28                   # key texts >= 28 px on the 1500 canvas = 5.6 px at 300 px
GATE_PX, GATE_CELL = 300, 5
FRAME_MARGIN = 72                       # the frame: inside the brand margins, between the title block and the footer

_HEADLINE_JS = """() => Array.from(document.querySelectorAll('[data-headline]')).map(el => {
  const r = el.getBoundingClientRect(); const cs = getComputedStyle(el);
  return {text: el.innerText, font_px: parseFloat(cs.fontSize), colour: cs.color, background: el.dataset.bg,
          box: [r.x, r.y, r.width, r.height]};
})"""
# Load every brand face explicitly (browsers load fonts lazily), wait for all
# images, then confirm no face fell back to a system font.
# Pixels available per on-screen pixel for every product image in the page
# (object-fit aware). Pre-rendered device sprites are measured separately.
# Decorative art (class "art", e.g. watercolor sprays) is measured separately: it needs native
# resolution on the final image, not the 2x that keeps product text crisp.
_RATIO_JS = """(art) => Array.from(document.images).filter(img => !img.classList.contains('dev-sprite')
    && img.classList.contains('art') === art).map(img => {
  const r = img.getBoundingClientRect(); const fit = getComputedStyle(img).objectFit;
  const aspect = img.naturalWidth / img.naturalHeight;
  const drawn = fit === 'cover' ? Math.max(r.width, r.height * aspect)
              : fit === 'contain' ? Math.min(r.width, r.height * aspect) : r.width;
  return img.naturalWidth / (drawn * %d);
})""" % SCALE
_GATE_JS = """() => {
  const box = el => { const r = el.getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; };
  const tb = document.querySelector('header.tb'), ft = document.querySelector('footer.footer');
  const product = [...document.querySelectorAll('.paper, .shot, .mock, .panel, .card, .stand, .bubble, .lens, .note, .tile, .col, .spec, .file, .dev-sprite, .row')]
    .filter(el => el.getBoundingClientRect().width > 0 && getComputedStyle(el).display !== 'none').map(box);
  const keys = [...document.querySelectorAll('[data-key], .badge, .seal b, .seal span, .chip, .cap, .note b')]
    .filter(el => el.getBoundingClientRect().width > 0 && el.innerText.trim())
    .map(el => ({text: el.innerText.trim().slice(0, 40), px: parseFloat(getComputedStyle(el).fontSize)}));
  const tr = tb ? tb.getBoundingClientRect() : null, low = !!tr && tr.top > 750;   // a title band at the bottom
  return {brand: !!(tb && ft), top: tr && !low ? tr.bottom : 0,
          bottom: Math.min(ft ? ft.getBoundingClientRect().top : 1500, low ? tr.top : 1500), product, keys,
          pages: [...document.querySelectorAll('.paper')].filter(el => el.getBoundingClientRect().width > 0).length};
}"""
_READY_JS = """async () => {
  const faces = ['700 40px Display', '400 40px Display', '400 40px Sans', '700 40px Sans'];
  const loaded = await Promise.all(faces.map(f => document.fonts.load(f)));
  await document.fonts.ready;
  await Promise.all(Array.from(document.images).map(img => img.decode()));
  return loaded.every(list => list.length > 0) && faces.every(f => document.fonts.check(f));
}"""


@dataclass(frozen=True)
class Headline:
    text: str
    font_px: float                       # on the final 3000 px image
    colour: tuple[int, int, int]
    background: tuple[int, int, int]
    box: tuple[float, float, float, float]   # x, y, w, h on the final image

    @property
    def words(self) -> int:
        return len(self.text.split())

    @property
    def contrast(self) -> float:
        return contrast_ratio(self.colour, self.background)


@dataclass(frozen=True)
class RenderedImage:
    path: Path
    template: str
    headlines: tuple[Headline, ...]
    min_screen_ratio: float          # lowest source/on-screen pixel ratio of any product image

    def as_dict(self) -> dict[str, Any]:
        return {"file": self.path.name, "template": self.template,
                "min_screen_ratio": round(self.min_screen_ratio, 2),
                "headlines": [asdict(h) | {"contrast": round(h.contrast, 2)} for h in self.headlines]}


def _parse_css_rgb(value: str) -> tuple[int, int, int]:
    numbers = re.findall(r"[\d.]+", value)
    if len(numbers) < 3:
        raise ListingImageError(f"Unexpected CSS colour '{value}'")
    return tuple(int(float(n)) for n in numbers[:3])  # type: ignore[return-value]


def check_headline(headline: Headline, file_name: str) -> None:
    """Headline rules from PRD 9.1: short, big and high-contrast."""
    if headline.words > MAX_HEADLINE_WORDS:
        raise ListingImageError(f"{file_name}: headline has {headline.words} words (max {MAX_HEADLINE_WORDS}).")
    if headline.font_px < MIN_HEADLINE_PX:
        raise ListingImageError(f"{file_name}: headline is {headline.font_px:.0f}px (min {MIN_HEADLINE_PX}px).")
    if headline.contrast < MIN_HEADLINE_CONTRAST:
        raise ListingImageError(f"{file_name}: headline contrast {headline.contrast:.1f} is below "
                                f"{MIN_HEADLINE_CONTRAST}.")


class TemplateRenderer:
    """Renders ImageSpecs with one shared headless browser (use as a context manager)."""

    def __init__(self, config: AppConfig, fonts_dir: Path, work_dir: Path):
        self.config = config
        self.fonts_dir = fonts_dir
        self.work_dir = work_dir
        self.env = BrandEnvironment(loader=FileSystemLoader(TEMPLATES_DIR), undefined=StrictUndefined,
                               autoescape=select_autoescape(["html"]))
        self._playwright = None
        self._browser = None
        self._sprites: DeviceSprites | None = None

    def __enter__(self) -> "TemplateRenderer":
        try:
            self._playwright = sync_playwright().start()
            self._browser = self._playwright.chromium.launch()
            self._sprites = DeviceSprites(self._browser, self.env, self.work_dir / "sprites", self.config.brand)
            self.env.globals["device_sprite"] = self._sprites
        except PlaywrightError as exc:
            self.__exit__(None, None, None)
            raise ListingImageError(
                "Could not start the headless browser. Run: python -m playwright install chromium "
                f"(with PLAYWRIGHT_BROWSERS_PATH set as in .env). Details: {exc}"
            ) from exc
        return self

    def __exit__(self, *_exc) -> None:
        if self._browser:
            self._browser.close()
        if self._playwright:
            self._playwright.stop()
        self._browser = self._playwright = None

    def html(self, spec: ImageSpec, content, renders: Mapping[str, Render]) -> str:
        context = {
            "file_name": spec.file_name, "brand": self.config.brand, "c": content,
            "fonts": self.fonts_dir.resolve().as_uri(),
            "r": {name: {"src": r.path.resolve().as_uri(), "aspect": r.aspect} for name, r in renders.items()},
            **spec.context,
        }
        return self.env.get_template(f"{spec.slot.template}.html").render(**context)

    def render(self, spec: ImageSpec, content, renders: Mapping[str, Render], out_dir: Path) -> RenderedImage:
        if self._browser is None:
            raise RuntimeError("TemplateRenderer must be used as a context manager")
        self.work_dir.mkdir(parents=True, exist_ok=True)
        self._sprites.used.clear()
        html_path = self.work_dir / f"{Path(spec.file_name).stem}.html"
        html_path.write_text(self.html(spec, content, renders), encoding="utf-8")
        out_path = out_dir / spec.file_name
        page = self._browser.new_page(viewport={"width": CANVAS_CSS_PX, "height": CANVAS_CSS_PX},
                                      device_scale_factor=SCALE)
        try:
            page.goto(html_path.resolve().as_uri(), wait_until="load")
            if not page.evaluate(_READY_JS):
                raise ListingImageError(f"{spec.file_name}: brand fonts did not load.")
            raw = page.evaluate(_HEADLINE_JS)
            ratios = page.evaluate(_RATIO_JS, False) + [s.screen_ratio for s in self._sprites.used]
            art_ratios = page.evaluate(_RATIO_JS, True)
            layout = page.evaluate(_GATE_JS)
            page.screenshot(path=str(out_path), clip={"x": 0, "y": 0, "width": CANVAS_CSS_PX,
                                                      "height": CANVAS_CSS_PX}, type="png")
        except PlaywrightError as exc:
            raise ListingImageError(f"{spec.file_name}: rendering failed: {exc}") from exc
        finally:
            page.close()
        headlines = tuple(Headline(
            text=" ".join(h["text"].split()), font_px=h["font_px"] * SCALE, colour=_parse_css_rgb(h["colour"]),
            background=hex_to_rgb(h["background"]), box=tuple(v * SCALE for v in h["box"]),
        ) for h in raw)
        if len(headlines) != 1:
            raise ListingImageError(f"{spec.file_name}: expected exactly one headline, found {len(headlines)}.")
        for headline in headlines:
            check_headline(headline, spec.file_name)
        min_ratio = min(ratios) if ratios else float("inf")
        if min_ratio < MIN_SCREEN_RATIO:
            raise ListingImageError(f"{spec.file_name}: a product image is only {min_ratio:.1f}x its on-screen "
                                    f"size (min {MIN_SCREEN_RATIO}x); render it wider.")
        if art_ratios and min(art_ratios) < MIN_ART_RATIO:
            raise ListingImageError(f"{spec.file_name}: decorative art is shown larger than its resolution "
                                    f"({min(art_ratios):.2f}x, min {MIN_ART_RATIO}x); show it smaller.")
        gated = spec.file_name[:2].isdigit() and int(spec.file_name[:2]) <= getattr(content, "gate_images", GATE_IMAGES)
        if gated and layout["brand"]:                                                # brand-style listings (Rule 3)
            problems = quality_gate(out_path, layout)
            if getattr(content, "rich", False) and spec.file_name[:2] in ("01", "02"):
                problems += richness_gate(out_path, layout["pages"], getattr(content, "bundle", False))
            if problems:
                raise ListingImageError(f"{spec.file_name}: Quality Gate: " + "; ".join(problems))
        log.info("Listing image %s", out_path.name)
        return RenderedImage(out_path, spec.slot.template, headlines, min_ratio)


def gate_measure(png: Path, layout: Mapping[str, Any]) -> dict[str, Any]:
    """The Quality Gate numbers of one rendered image, from a 300 px copy (what a buyer sees in search) and the
    page layout: the product's share of the frame (inside the 72 px margins, between the title block and the
    footer), the largest empty
    area (flat cells outside the product, 4-connected) as a share of the image, and the smallest key text."""
    import numpy as np
    from PIL import Image

    k = GATE_PX / CANVAS_CSS_PX
    with Image.open(png) as im:
        lum = np.asarray(im.convert("L").resize((GATE_PX, GATE_PX), Image.LANCZOS), np.float32)
    top, bottom = layout["top"], layout["bottom"]
    frame_h = max(1.0, bottom - top)
    boxes = [(max(0, x0), max(top, y0), min(CANVAS_CSS_PX, x1), min(bottom, y1)) for x0, y0, x1, y1 in layout["product"]]
    boxes = [b for b in boxes if b[2] > b[0] and b[3] > b[1]]
    if boxes:
        ux0, uy0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
        ux1, uy1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
        share = (ux1 - ux0) * (uy1 - uy0) / ((CANVAS_CSS_PX - 2 * FRAME_MARGIN) * frame_h)
    else:
        share = 0.0
    n = GATE_PX // GATE_CELL
    cells = lum[:n * GATE_CELL, :n * GATE_CELL].reshape(n, GATE_CELL, n, GATE_CELL).transpose(0, 2, 1, 3).reshape(n, n, -1)
    flat = (cells.std(axis=2) < 1.6) & (np.ptp(cells, axis=2) < 8)
    inside = np.zeros((n, n), bool)
    for x0, y0, x1, y1 in layout["product"]:
        c0, r0 = int(x0 * k // GATE_CELL), int(y0 * k // GATE_CELL)
        c1, r1 = int(np.ceil(x1 * k / GATE_CELL)), int(np.ceil(y1 * k / GATE_CELL))
        inside[max(0, r0):max(0, r1), max(0, c0):max(0, c1)] = True
    rows = np.arange(n)[:, None] * GATE_CELL / k
    in_frame = (rows >= top) & (rows + GATE_CELL / k <= bottom)
    empty = flat & ~inside & in_frame
    largest, seen = 0, np.zeros_like(empty)
    for r in range(n):
        for c in range(n):
            if empty[r, c] and not seen[r, c]:
                stack, size = [(r, c)], 0
                seen[r, c] = True
                while stack:
                    y, x = stack.pop()
                    size += 1
                    for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                        if 0 <= yy < n and 0 <= xx < n and empty[yy, xx] and not seen[yy, xx]:
                            seen[yy, xx] = True
                            stack.append((yy, xx))
                largest = max(largest, size)
    keys = layout["keys"]
    smallest = min(keys, key=lambda t: t["px"]) if keys else {"text": "", "px": float("inf")}
    return {"product_share": round(share, 3), "largest_empty": round(largest / (n * n), 3),
            "smallest_key_text": smallest}


def richness_measure(png: Path) -> dict[str, float]:
    """On a 300 px copy: the share of flat plain white/cream cells and the share of deep-colored pixels."""
    import numpy as np
    from PIL import Image

    with Image.open(png) as im:
        small = im.convert("RGB").resize((GATE_PX, GATE_PX), Image.LANCZOS)
    hsv = np.asarray(small.convert("HSV"), np.float32) / 255
    sat, val = hsv[..., 1], hsv[..., 2]
    lum = np.asarray(small.convert("L"), np.float32)
    c, n = 10, GATE_PX // 10
    cut = (slice(0, n * c), slice(0, n * c))
    cells = lum[cut].reshape(n, c, n, c).transpose(0, 2, 1, 3).reshape(n, n, -1)
    cell_sat = sat[cut].reshape(n, c, n, c).mean(axis=(1, 3))
    cell_val = val[cut].reshape(n, c, n, c).mean(axis=(1, 3))
    plain = (cells.std(axis=2) < 2.5) & (cell_sat < 0.10) & (cell_val > 0.86)
    return {"plain": float(plain.mean()), "deep": float(((sat >= 0.35) & (val >= 0.35)).mean())}


def richness_gate(png: Path, pages: int, bundle: bool) -> list[str]:
    """Rule 13 richness: no plain white/cream background, a saturated theme color, and (bundles) >= 8 pages."""
    m = richness_measure(png)
    problems = []
    if m["plain"] > MAX_PLAIN_SHARE:
        problems.append(f"plain white/cream areas cover {m['plain']:.0%} (max {MAX_PLAIN_SHARE:.0%}): not rich")
    if m["deep"] < MIN_DEEP_SHARE:
        problems.append(f"deep theme color covers {m['deep']:.1%} (min {MIN_DEEP_SHARE:.0%}): too pale")
    if bundle and pages < MIN_BUNDLE_PAGES:
        problems.append(f"{pages} pages shown (a bundle shows at least {MIN_BUNDLE_PAGES})")
    return problems


def quality_gate(png: Path, layout: Mapping[str, Any]) -> list[str]:
    m = gate_measure(png, layout)
    log.info("Quality Gate %s: product %.0f%% of the frame, largest empty area %.0f%%, smallest key text %.0f px",
             png.name, m["product_share"] * 100, m["largest_empty"] * 100, m["smallest_key_text"]["px"])
    problems = []
    if m["product_share"] < MIN_PRODUCT_SHARE:
        problems.append(f"the product covers {m['product_share']:.0%} of the frame (min {MIN_PRODUCT_SHARE:.0%})")
    if m["largest_empty"] > MAX_EMPTY_SHARE:
        problems.append(f"an empty area covers {m['largest_empty']:.0%} of the image (max {MAX_EMPTY_SHARE:.0%})")
    key = m["smallest_key_text"]
    if key["px"] < MIN_KEY_TEXT_CSS:
        problems.append(f"'{key['text']}' is {key['px']:.0f} px ({key['px'] * GATE_PX / CANVAS_CSS_PX:.1f} px at "
                        f"300 px; min {MIN_KEY_TEXT_CSS})")
    return problems
