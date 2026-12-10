"""Bridal Shower Games Bundle: the owner's 16 art files (assets/bridal-shower-games), prepared for the pages.

* <theme>-frame (3:4, champagne / blush / blue): the bow-and-pearl watercolor frame behind every page.
* <theme>-cover (3:4): a champagne glass with a satin bow and pearls on the left, an empty ivory panel on the right
  (the cover title sits in it).
* <theme>:header: the frame's top edge (bows and pearls), the header of the 5 x 7 sign cards.
* coquette-motifs (4 x 3): 12 motifs, cut out (white removed, soft alpha edge), shared by the 3 themes.
* bingo-icons (4 x 4) + bingo-icons-2 (3 x 5): 25 bridal items, cut out for the emoji quiz and picture bingo.
* champagne-cover is also cut out (the glass, bow, pearls and roses on transparent): the thumbnail's hero.
* collage-backdrop, title-band, video-backdrop, m1-m4: used as they are by the listing images and the video.

The cutting reuses the baby shower art tools (grid sheets split by their white gutters). Prepared files are cached
by the source files' size and date. assets/baby-shower-games is never read here.
"""
from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image

from bot.config import PROJECT_ROOT
from bot.generators.products import bridal_content as rc
import cv2
import numpy as np
from PIL import ImageFilter

from bot.generators.products.babyshower_art import (INK, PAD, PAGE_ART_PX, ArtError, _save_png, grid_cut, paper_tone, silhouette,
                                                    source)

ASSETS = PROJECT_ROOT / "assets" / rc.ART_FOLDER
CACHE = PROJECT_ROOT / ".cache" / "bridal"
VERSION = "v6"
RING_ICONS = frozenset({"ring"})      # the ring keeps its hole as a silhouette
HEADER_STRIP = 0.3          # top part of a frame used as the 5 x 7 sign header
SHEETS = {"coquette-motifs": (3, 4), "bingo-icons": (4, 4)}
LOOSE_SHEETS = ("bingo-icons-2",)        # drawings not on a clean grid: cut one by one (blob_cut)
CUTOUT_BOX = (0.0, 0.12, 0.555, 0.93)    # champagne-cover: the glass, bow, pearls and roses (fractions of the art)
LISTING_ART = ("collage-backdrop", "title-band", "video-backdrop", "m1", "m2", "m3", "m4", "giftbox-scene")
ALL_ART = (tuple(f"{t.key}-{kind}" for t in rc.THEMES for kind in ("frame", "cover")) + tuple(SHEETS) + LOOSE_SHEETS
           + LISTING_ART)


def missing(folder: Path = ASSETS) -> list[str]:
    """The owner's art files that are not in the folder (all 15 are needed)."""
    out = []
    for key in ALL_ART:
        try:
            source(key, folder)
        except ArtError:
            out.append(key)
    return out


def _fingerprint(folder: Path) -> str:
    h = hashlib.sha1(VERSION.encode())
    for key in (*SHEETS, *LOOSE_SHEETS, *(f"{t.key}-{kind}" for t in rc.THEMES for kind in ("frame", "cover"))):
        f = source(key, folder)
        h.update(f"{f.name}:{f.stat().st_size}:{f.stat().st_mtime_ns}".encode())
    return h.hexdigest()[:12]


def prepare(folder: Path = ASSETS, cache: Path = CACHE) -> dict[str, Path]:
    """Every prepared art file by name: "<theme>:<motif>" (the 12 shared motifs), "<theme>:frame",
    "<theme>:coverart", "<theme>:header", "icon:<key>" and "sil:<theme>:<key>" (silhouette game)."""
    out_dir = cache / _fingerprint(folder)
    names: dict[str, Path] = {}
    for t in rc.THEMES:
        names.update({f"{t.key}:{m}": out_dir / f"motif_{m}.png" for m in t.motifs})
        names[f"{t.key}:frame"] = out_dir / f"{t.key}_frame.jpg"
        names[f"{t.key}:coverart"] = out_dir / f"{t.key}_coverart.jpg"
        names[f"{t.key}:header"] = out_dir / f"{t.key}_header.jpg"
    names.update({f"icon:{k}": out_dir / f"icon_{k}.png" for k, _ in rc.ICONS})
    names.update({f"sil:{t.key}:{k}": out_dir / f"sil_{t.key}_{k}.png" for t in rc.THEMES for k in rc.SILHOUETTES})
    names["champagne:cutout"] = out_dir / "champagne_cutout.png"
    if all(p.is_file() for p in names.values()):
        return names
    out_dir.mkdir(parents=True, exist_ok=True)
    with Image.open(source("coquette-motifs", folder)) as im:
        motifs = grid_cut(im, *SHEETS["coquette-motifs"])
    if len(motifs) != len(rc.MOTIFS):
        raise ArtError(f"coquette-motifs should hold {len(rc.MOTIFS)} motifs; found {len(motifs)}.")
    for img, m in zip(motifs, rc.MOTIFS):
        _save_png(img, out_dir / f"motif_{m}.png")
    first = rc.ICONS[:len(rc.ICONS) - len(rc.ICONS_2)]
    with Image.open(source("bingo-icons", folder)) as im:
        icons = grid_cut(im, *SHEETS["bingo-icons"])
    if len(icons) != len(first):
        raise ArtError(f"bingo-icons should hold {len(first)} items; found {len(icons)}.")
    for img, (k, _) in zip(icons, first):
        _save_png(img, names[f"icon:{k}"])
    with Image.open(source("bingo-icons-2", folder)) as im:
        more = blob_cut(im, [c for c, _k, _n in rc.ICONS_2])
    for img, (_c, k, _name) in zip(more, rc.ICONS_2):
        _save_png(img, names[f"icon:{k}"])
    for k in rc.SILHOUETTES:                # the silhouette game: each picture as one flat theme color
        with Image.open(names[f"icon:{k}"]) as im:
            icon = im.convert("RGBA")
        for t in rc.THEMES:
            _save_png(silhouette(icon, t.accent, k in RING_ICONS), names[f"sil:{t.key}:{k}"])
    with Image.open(source("champagne-cover", folder)) as im:
        cutout(im).save(names["champagne:cutout"])
    for t in rc.THEMES:
        for kind, name in (("frame", "frame"), ("cover", "coverart")):
            with Image.open(source(f"{t.key}-{kind}", folder)) as im:
                art = im.convert("RGB")
                art.thumbnail((PAGE_ART_PX, PAGE_ART_PX), Image.Resampling.LANCZOS)
                art.save(names[f"{t.key}:{name}"], "JPEG", quality=90, subsampling=0)
                if kind == "frame":                 # the frame's top edge: the header of the 5 x 7 sign cards
                    art.crop((0, 0, art.width, round(art.height * HEADER_STRIP))).save(
                        names[f"{t.key}:header"], "JPEG", quality=90, subsampling=0)
    return names


def blob_cut(sheet: Image.Image, centers: list[tuple[float, float]], join: int = 17) -> list[Image.Image]:
    """One drawing per center (x, y fractions of the sheet), for sheets without a clean grid: the paint is joined
    into shapes (gaps under `join` px closed, so a tiara's pearls stay one piece) and the shape at each center is
    cut out with a soft alpha edge."""
    arr = np.asarray(sheet.convert("RGB"), np.float32)
    dist = np.sqrt(((arr - paper_tone(arr)) ** 2).sum(axis=2))
    ink = (dist > INK).astype(np.uint8)
    joined = cv2.dilate(ink, np.ones((join, join), np.uint8))
    count, labels = cv2.connectedComponents(joined)
    alpha_full = np.clip((dist - 8) / 26, 0, 1)
    h, w = ink.shape
    out = []
    for fx, fy in centers:
        x, y = round(fx * w), round(fy * h)
        label = labels[y, x]
        if label == 0:
            ys, xs = np.nonzero(labels)
            i = int(np.argmin((ys - y) ** 2 + (xs - x) ** 2))
            label = labels[ys[i], xs[i]]
        ys, xs = np.nonzero((labels == label) & (ink > 0))
        if ys.size == 0:
            raise ArtError(f"No drawing near ({fx}, {fy}) on the icon sheet.")
        y0, y1 = max(0, ys.min() - PAD), min(h, ys.max() + 1 + PAD)
        x0, x1 = max(0, xs.min() - PAD), min(w, xs.max() + 1 + PAD)
        mine = (labels[y0:y1, x0:x1] == label)
        a = alpha_full[y0:y1, x0:x1] * mine
        a = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.0)))
        out.append(Image.fromarray(np.dstack([arr[y0:y1, x0:x1], a]).astype(np.uint8), "RGBA"))
    return out


def cutout(cover: Image.Image, box: tuple[float, float, float, float] = CUTOUT_BOX) -> Image.Image:
    """The cover's art without its paper: alpha from each pixel's distance to the paper tone (steep, so the pale
    glass is solid on a photo), loose sparkle dots dropped, cropped to the art."""
    im = cover.convert("RGB")
    w, h = im.size
    im = im.crop((round(box[0] * w), round(box[1] * h), round(box[2] * w), round(box[3] * h)))
    arr = np.asarray(im, np.float32)
    dist = np.sqrt(((arr - paper_tone(arr)) ** 2).sum(axis=2))
    # a steep alpha: the pale glass reads as solid on a photo (nothing behind shows through), the paper is clear;
    # loose sparkle dots are dropped
    alpha = np.clip((dist - 4) / 9, 0, 1)
    count, labels, stats, _c = cv2.connectedComponentsWithStats((alpha > 0.1).astype(np.uint8))
    small = np.isin(labels, [i for i in range(1, count) if stats[i, cv2.CC_STAT_AREA] < 350])
    alpha[small] = 0
    a = Image.fromarray((alpha * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
    out = Image.fromarray(arr.astype(np.uint8), "RGB").convert("RGBA")
    out.putalpha(a)
    bbox = out.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox()
    if not bbox:
        raise ArtError("champagne-cover: no art found to cut out.")
    return out.crop(bbox)


BAND_CROP = (248, 533)              # rows of title-band.png that hold the pearl-edged ribbon (measured Dec 3)
BAND_END = 300                      # width of each bow end (px of the source)


def title_band(width: int, height: int, folder: Path = ASSETS, cache: Path = CACHE) -> Path:
    """The owner's ribbon title band at `width` x `height` px: the two bow ends kept at their shape and the plain
    pearl-edged middle repeated between them (never stretched, so the pearls stay round)."""
    src = source("title-band", folder)
    out = cache / f"band_{width}x{height}_{src.stat().st_size}_{src.stat().st_mtime_ns}.jpg"
    if out.is_file():
        return out
    with Image.open(src) as im:
        strip = im.convert("RGB")
        strip = strip.crop((0, BAND_CROP[0], strip.width, BAND_CROP[1]))
    k = height / strip.height
    strip = strip.resize((round(strip.width * k), height), Image.Resampling.LANCZOS)
    end = round(BAND_END * k)
    if width < 2 * end + 1:
        raise ArtError(f"A title band {width} px wide is too narrow for the two bows.")
    left, right = strip.crop((0, 0, end, height)), strip.crop((strip.width - end, 0, strip.width, height))
    middle = strip.crop((end, 0, strip.width - end, height))
    band = Image.new("RGB", (width, height))
    x = end
    while x < width - end:
        band.paste(middle, (x, 0))
        x += middle.width
    band.paste(left, (0, 0))
    band.paste(right, (width - end, 0))
    cache.mkdir(parents=True, exist_ok=True)
    band.save(out, "JPEG", quality=92, subsampling=0)
    return out


# Where each of the owner's 17 files is used (owner, Dec 3: every file must be used). "now": in the draft pages or
# the thumbnail, listing images 02-10 or the video; "after OK": planned for images built only after the owner approves
# the thumbnail (Rule 13).
ASSET_USAGE = {
    "champagne-cover": ("now", "Cover page of the Champagne Gold files; its cut-out glass (glass, bow, pearls, roses) "
                               "stands beside the easel photo of image 09"),
    "blush-cover": ("now", "Cover page of the Blush Pink files"),
    "blue-cover": ("now", "Cover page of the Dusty Blue files"),
    "champagne-frame": ("now", "Thin bow-and-pearl border of every Champagne Gold page (also the 8 x 10 sign and the "
                               "5 x 7 sign headers); the middle page (Picture Bingo) on thumbnail 01"),
    "blush-frame": ("now", "Thin bow-and-pearl border of every Blush Pink page and signs; the front page (Bride or "
                           "Groom) on thumbnail 01"),
    "blue-frame": ("now", "Thin bow-and-pearl border of every Dusty Blue page and signs; the back left page "
                          "(Trivia) on thumbnail 01"),
    "coquette-motifs": ("now", "Satin bow over a pearl strand above every game title, bow-and-pearl clusters in the "
                               "top corners of every game page, contents/guide/answer-key page motifs, the FREE square "
                               "of picture bingo, the sign motifs"),
    "bingo-icons": ("now", "16 pictures: the Wedding Emoji Quiz and Bridal Picture Bingo (12 cards + call sheet)"),
    "bingo-icons-2": ("now", "9 more pictures (macaron tower, robe, rose petals, tiara, hand mirror, pearl clutch, "
                             "cupcake, champagne bucket, ring dish): Bridal Picture Bingo cards and call sheet"),
    "giftbox-scene": ("now", "Thumbnail 01: the full background (zoomed 115%, lid bow fully visible) with the 3 pages "
                             "laid on its 3 sheets and the 60 GAMES seal on the lid"),
    "m1": ("now", "Photo mockup of image 04 (Print and Play): the A4 Who Knows the Bride Best page printed on the "
                  "sheet on marble, the satin bow kept on top"),
    "title-band": ("now", "The pearl ribbon band behind the title of images 02-10"),
    "collage-backdrop": ("now", "Background of image 02 (what's included); the 3 color variants are laid on it in "
                                "image 06"),
    "m2": ("now", "Photo mockup in image 07 (step 2, Print): Would She Rather printed on the left sheet, close up"),
    "m3": ("now", "Photo mockup in image 07 (step 3, Play): a Marriage Advice card printed on the gold tray"),
    "m4": ("now", "Photo mockup of image 09 (sizes and details): the 5 x 7 Welcome sign on the easel"),
    "video-backdrop": ("now", "Background of the listing video (its painted borders at the frame edges)"),
}


def source_ok(name: str) -> bool:
    try:
        source(name, ASSETS)
        return True
    except ArtError:
        return False


def asset_usage_md() -> str:
    """asset_usage.md: every owner file and exactly where it is used."""
    rows = [f"| {i} | `{source(name, ASSETS).name if source_ok(name) else name}` | {ASSET_USAGE[name][0]} | {ASSET_USAGE[name][1]} |"
            for i, name in enumerate(ALL_ART, 1)]
    now = sum(1 for v in ASSET_USAGE.values() if v[0] == "now")
    return "\n".join([
        "# Bridal Shower Games Bundle: where each art file is used",
        "",
        f"All {len(ALL_ART)} files in `assets/{rc.ART_FOLDER}/`; {now} are in use in the pages, the 10 listing "
        f"images and the video" + ("." if now == len(ALL_ART) else f"; {len(ALL_ART) - now} are planned (after OK)."),
        "",
        "| # | File | Status | Where it is used |",
        "|---|---|---|---|",
        *rows, ""])
