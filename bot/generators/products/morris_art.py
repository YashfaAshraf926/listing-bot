"""William Morris Junk Journal: the papers, made from the owner's 8 patterns (assets/william-morris-junk-journal).

* original: the pattern cropped to 8.5 x 11 in (portrait) from the owner's square file;
* colorway: the same pattern recolored like a block print in another ink set (its tones mapped onto a
  shadow / mid / light gradient), so it reads as a real alternative colorway, not a filter;
* detail: a closer crop, for a large-scale version of the motif;
* aged: warmer, slightly faded, darker edges and soft foxing; faded: a third of the pattern on cream, to write on;
* solid: each colorway as a deep woven linen and a soft watercolor wash;
* plain: parchment, ledger, grid, dot grid, kraft, cream linen, music staff and tea stained papers, drawn here
  (seeded, so every build is identical).

Full papers are 8.5 x 11 in at PAPER_DPI (300). Small copies (SMALL_PX) go inside the ephemera PDF; preview
copies (PREVIEW_PX) are what the listing images print onto the owner's photos.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from bot.config import PROJECT_ROOT
from bot.generators.products import morris_content as mc

ASSETS = PROJECT_ROOT / "assets" / mc.ART_FOLDER
CACHE = PROJECT_ROOT / ".cache" / "morris"
PAPER_PX = (round(mc.PAPER_W_IN * mc.PAPER_DPI), round(mc.PAPER_H_IN * mc.PAPER_DPI))
SMALL_PX = 900                     # inside the ephemera PDF
PREVIEW_PX = 1500                  # the papers preview the listing images print onto the photos
THUMB_PX = 160                     # the paper index swatches (104 of them: kept tiny)
DETAIL_ZOOM = 0.72                 # the detail paper shows 72 % of the original crop's width
JPEG_QUALITY = 76
SMOOTH_KINDS = ("solid", "plain")  # flat color papers: JPEG blocks show on them unless they get grain + quality
SMOOTH_QUALITY = {"solid": 88, "plain": 84}   # the flat washes need 88; textures pass at 84 (ZIP 2 < 20 MB)
GRAIN = 3.4                        # fine paper grain (level steps): hides JPEG blocks and banding
MAX_BLOCKINESS = 1.6               # block-edge vs inner contrast; clean papers measure about 1.1
SMALL_QUALITY = 76


class ArtError(RuntimeError):
    pass


def source(key: str) -> Path:
    """The owner's file for p1..p8, saved as .png or .jpg (also 'p1.png.jpg')."""
    for f in sorted(ASSETS.glob(f"{key}.*")):
        if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            return f
    raise ArtError(f"Missing pattern {key} in {ASSETS} (save it as {key}.png or {key}.jpg).")


def _portrait(im: Image.Image, zoom: float = 1.0) -> Image.Image:
    """Center crop to the 8.5 x 11 proportion (zoom < 1 crops closer) and resize to the paper size."""
    w, h = im.size
    ratio = mc.PAPER_W_IN / mc.PAPER_H_IN
    cw, ch = (h * ratio, h) if w / h > ratio else (w, w / ratio)
    cw, ch = cw * zoom, ch * zoom
    box = ((w - cw) / 2, (h - ch) / 2, (w + cw) / 2, (h + ch) / 2)
    out = im.crop(tuple(round(v) for v in box)).resize(PAPER_PX, Image.LANCZOS)
    return out.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))


def _hex(c: str) -> np.ndarray:
    return np.array([int(c[i:i + 2], 16) for i in (0, 2, 4)], np.float32)


def recolor(im: Image.Image, cw: mc.Colorway) -> Image.Image:
    """Map the pattern's tones onto the colorway's shadow -> mid -> light gradient (2 % tone stretch)."""
    lum = np.asarray(im.convert("L"), np.float32)
    lo, hi = np.percentile(lum, (2, 98))
    t = np.clip((lum - lo) / max(hi - lo, 1.0), 0.0, 1.0)[..., None]
    shadow, mid, light = _hex(cw.shadow), _hex(cw.mid), _hex(cw.light)
    low = shadow + (mid - shadow) * np.clip(t * 2, 0, 1)
    high = mid + (light - mid) * np.clip(t * 2 - 1, 0, 1)
    rgb = np.where(t < 0.5, low, high)
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


def _noise(shape: tuple[int, int], blur: float, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    small = (max(2, round(shape[0] / blur)), max(2, round(shape[1] / blur)))
    field = Image.fromarray((rng.random(small) * 255).astype(np.uint8), "L").resize((shape[1], shape[0]),
                                                                                      Image.BICUBIC)
    return np.asarray(field, np.float32) / 255.0 - 0.5


def parchment(seed: int = 7) -> np.ndarray:
    """Aged parchment: warm cream, soft cloudy tone, fine grain and darker edges (float RGB array)."""
    h, w = PAPER_PX[1], PAPER_PX[0]
    base = _hex("F1E5C8")
    cloud = _noise((h, w), 420, seed) * 9 + _noise((h, w), 90, seed + 1) * 4
    grain = np.random.default_rng(seed + 2).normal(0, 3.2, (h, w))
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.minimum(np.minimum(xx, w - xx) / w, np.minimum(yy, h - yy) / h)
    vignette = np.clip(0.09 - edge, 0, 0.09) / 0.09 * 34
    tone = (cloud + grain - vignette)[..., None]
    warm = np.array([1.0, 0.93, 0.78], np.float32)
    return np.clip(base + tone * warm, 0, 255)


def _ink_lines(arr: np.ndarray, kind: str) -> np.ndarray:
    h, w = arr.shape[:2]
    dpi = mc.PAPER_DPI
    out = arr.copy()
    if kind == "ledger":
        blue, red = _hex("7E93A8"), _hex("B0574A")
        for y in np.arange(1.25 * dpi, h - 0.5 * dpi, 0.3125 * dpi):
            out[int(y):int(y) + 2] = out[int(y):int(y) + 2] * 0.35 + blue * 0.65
        for x in (1.0 * dpi, 1.0 * dpi + 7):
            out[:, int(x):int(x) + 2] = out[:, int(x):int(x) + 2] * 0.3 + red * 0.7
    elif kind == "grid":
        sepia = _hex("9C8A6A")
        step = 0.25 * dpi
        for y in np.arange(step, h, step):
            out[int(y)] = out[int(y)] * 0.45 + sepia * 0.55
        for x in np.arange(step, w, step):
            out[:, int(x)] = out[:, int(x)] * 0.45 + sepia * 0.55
    elif kind == "dots":
        sepia = _hex("8A775A")
        step = 0.25 * dpi
        for y in np.arange(step, h, step):
            for x in np.arange(step, w, step):
                yi, xi = int(y), int(x)
                out[yi - 2:yi + 3, xi - 2:xi + 3] = out[yi - 2:yi + 3, xi - 2:xi + 3] * 0.3 + sepia * 0.7
    return out


def _weave(h: int, w: int, seed: int, strength: float) -> np.ndarray:
    """A fine linen weave: horizontal and vertical thread noise (float, about -1..1 times strength)."""
    rng = np.random.default_rng(seed)
    rows = np.repeat(rng.normal(0, 1, (h, 1)), w, axis=1)
    cols = np.repeat(rng.normal(0, 1, (1, w)), h, axis=0)
    return (rows + cols) * strength + rng.normal(0, strength * 0.6, (h, w))


def _rgb(arr: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


def aged(im: Image.Image, seed: int) -> Image.Image:
    """The pattern on old paper: warmer, a little faded, darker toward the edges, soft foxing spots."""
    arr = np.asarray(im, np.float32)
    h, w = arr.shape[:2]
    gray = arr.mean(axis=2, keepdims=True)
    arr = arr * 0.78 + gray * 0.22                                   # a touch less saturated
    arr = arr * np.array([1.0, 0.95, 0.83]) + np.array([14, 10, 0])  # warm sepia cast
    yy, xx = np.mgrid[0:h, 0:w]
    edge = np.minimum(np.minimum(xx, w - xx) / w, np.minimum(yy, h - yy) / h)
    arr *= (1 - np.clip(0.12 - edge, 0, 0.12) / 0.12 * 0.28)[..., None]
    spots = np.clip(_noise((h, w), 60, seed) - 0.28, 0, 1) * 70
    arr -= spots[..., None] * np.array([0.35, 0.55, 0.9])
    return _rgb(arr)


def faded(im: Image.Image) -> Image.Image:
    """A soft background version to write over: the pattern at about a third of its strength on cream."""
    return _rgb(np.asarray(im, np.float32) * 0.34 + _hex("F4ECDA") * 0.66)


def solid(cw: mc.Colorway, style: str, seed: int) -> Image.Image:
    h, w = PAPER_PX[1], PAPER_PX[0]
    if style == "linen":                                             # deep: shadow + mid, woven
        base = _hex(cw.shadow) * 0.45 + _hex(cw.mid) * 0.55
        return _rgb(base + _weave(h, w, seed, 5.0)[..., None] + _noise((h, w), 300, seed)[..., None] * 18)
    base = _hex(cw.light) * 0.7 + _hex(cw.mid) * 0.3                 # wash: soft watercolor clouds
    cloud = _noise((h, w), 260, seed) * 0.5 + _noise((h, w), 70, seed + 1) * 0.25
    return _rgb(base + (cloud[..., None] * (_hex(cw.mid) - _hex(cw.light)) * 0.55))


def texture(key: str) -> Image.Image:
    h, w = PAPER_PX[1], PAPER_PX[0]
    if key == "kraft":
        fibers = _weave(h, w, 31, 3.0) + _noise((h, w), 90, 32) * 22
        return _rgb(_hex("B98E61") + fibers[..., None] * np.array([1.0, 0.85, 0.6]))
    if key == "linen":
        return _rgb(_hex("EFE6D3") + _weave(h, w, 41, 4.2)[..., None] + _noise((h, w), 400, 42)[..., None] * 8)
    arr = parchment()
    if key == "music":                                               # staves: 5 lines, no notes or text
        ink, dpi = _hex("6F6250"), mc.PAPER_DPI
        top = 1.0 * dpi
        while top + 0.55 * dpi < h - 0.8 * dpi:
            for k in range(5):
                y = int(top + k * 0.11 * dpi)
                arr[y:y + 2, int(0.75 * dpi):w - int(0.75 * dpi)] = arr[y:y + 2, int(0.75 * dpi):w - int(0.75 * dpi)] * 0.3 + ink * 0.7
            top += 0.95 * dpi
    elif key == "stained":                                           # tea rings and soft spills
        rng = np.random.default_rng(57)
        yy, xx = np.mgrid[0:h, 0:w]
        for _ in range(5):
            cx, cy, r = rng.uniform(0.15, 0.85) * w, rng.uniform(0.1, 0.9) * h, rng.uniform(0.07, 0.16) * w
            d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
            ring = np.exp(-((d - r) / (r * 0.05)) ** 2) * 38 + (d < r) * 9
            arr -= ring[..., None] * np.array([0.45, 0.7, 1.0])
    elif key != "parchment":
        arr = _ink_lines(arr, key)
    return _rgb(arr)


def make_paper(paper: mc.Paper) -> Image.Image:
    seed = paper.number * 13
    if paper.kind == "plain":
        return texture(paper.key)
    if paper.kind == "solid":
        return solid(mc.COLORWAYS[paper.colorway], paper.key.rsplit("-", 1)[1], seed)
    with Image.open(source(paper.pattern)) as im:
        im = im.convert("RGB")
        if paper.kind == "detail":
            large = _portrait(im, DETAIL_ZOOM)
            return recolor(large, mc.COLORWAYS[paper.colorway]) if paper.colorway else large
        out = _portrait(im)
    if paper.kind == "colorway":
        return recolor(out, mc.COLORWAYS[paper.colorway])
    if paper.kind == "aged":
        return aged(out, seed)
    if paper.kind == "faded":
        return faded(out)
    return out


def _fingerprint() -> str:
    h = hashlib.sha1()
    for p in mc.PATTERNS:
        f = source(p.key)
        h.update(f"{f.name}:{f.stat().st_size}:{f.stat().st_mtime_ns}".encode())
    h.update(f"{PAPER_PX}{DETAIL_ZOOM}{JPEG_QUALITY}{SMALL_PX}{PREVIEW_PX}{len(mc.PAPERS)}{GRAIN}{sorted(SMOOTH_QUALITY.items())}v3".encode())
    return h.hexdigest()[:12]


def prepare(cache: Path = CACHE) -> dict[str, dict[str, Path]]:
    """Every paper as a full JPG (print), a small JPG (ephemera PDF) and a preview JPG (listing images):
    {paper key: {"full", "small", "preview"}} (cached)."""
    folder = cache / _fingerprint()
    out: dict[str, dict[str, Path]] = {}
    for paper in mc.PAPERS:
        paths = {k: folder / k / paper.file for k in ("full", "small", "preview")}
        if not all(p.is_file() for p in paths.values()):
            for p in paths.values():
                p.parent.mkdir(parents=True, exist_ok=True)
            im = make_paper(paper)
            smooth = paper.kind in SMOOTH_KINDS                       # flat color: grain + a higher quality
            if smooth:
                im = grain(im, paper.number)
            im.save(paths["full"], "JPEG", quality=SMOOTH_QUALITY[paper.kind] if smooth else JPEG_QUALITY, optimize=True,
                    progressive=True, dpi=(mc.PAPER_DPI,) * 2, subsampling=0 if smooth else 2)
            for key, px, q in (("small", SMALL_PX, SMALL_QUALITY), ("preview", PREVIEW_PX, 84)):
                im.resize((px, round(px * PAPER_PX[1] / PAPER_PX[0])), Image.LANCZOS).save(paths[key], "JPEG",
                                                                                          quality=q, optimize=True)
        out[paper.key] = paths
    return out


def thumbs(art: dict[str, dict[str, Path]]) -> dict[str, Path]:
    """A tiny copy of every paper for the paper index, made from its small copy (cached beside it)."""
    out = {}
    for key, paths in art.items():
        thumb = paths["small"].parent.parent / "thumb" / paths["small"].name
        if not thumb.is_file():
            thumb.parent.mkdir(parents=True, exist_ok=True)
            with Image.open(paths["small"]) as im:
                im.resize((THUMB_PX, round(THUMB_PX * im.height / im.width)), Image.LANCZOS).save(thumb, "JPEG",
                                                                                                quality=82)
        out[key] = thumb
    return out


def grain(im: Image.Image, seed: int) -> Image.Image:
    """A fine, even paper grain (seeded): the real look of printed paper, and it stops JPEG blocks and banding."""
    arr = np.asarray(im, np.float32)
    noise = np.random.default_rng(seed).normal(0, GRAIN, arr.shape[:2])[..., None]
    return Image.fromarray(np.clip(arr + noise, 0, 255).astype(np.uint8), "RGB")


def blockiness(path: Path) -> float:
    """How strongly the 8 x 8 JPEG block edges show: the mean step across block borders divided by the mean step
    inside blocks (about 1.1 on clean papers; 6+ on a blocky flat wash)."""
    with Image.open(path) as im:
        a = np.asarray(im.convert("L"), np.float32)
    dx = np.abs(np.diff(a, axis=1))
    border = (np.arange(dx.shape[1]) % 8) == 7
    return float(dx[:, border].mean() / max(dx[:, ~border].mean(), 1e-3))


def quality_problems(art: dict[str, dict[str, Path]]) -> list[str]:
    """Every full-size paper checked at print resolution: size, dpi and JPEG blocks (a permanent check)."""
    problems = []
    for key, paths in art.items():
        with Image.open(paths["full"]) as im:
            if im.size != PAPER_PX:
                problems.append(f"{paths['full'].name}: {im.size} px, expected {PAPER_PX}")
            dpi = im.info.get("dpi", (0, 0))
            if round(dpi[0]) != mc.PAPER_DPI:
                problems.append(f"{paths['full'].name}: {dpi[0]:.0f} dpi, expected {mc.PAPER_DPI}")
        ratio = blockiness(paths["full"])
        if ratio > MAX_BLOCKINESS:
            problems.append(f"{paths['full'].name}: JPEG blocks show (blockiness {ratio:.2f} > {MAX_BLOCKINESS})")
    return problems
