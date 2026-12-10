"""Junk Journal Illusion Pockets: the owner's art (assets/junk-journal-illusion-pockets-printable), prepared.

* pocket-<name>: one object on white with every opening painted flat bright green (#00FF00). The green becomes the
  window: the FRONT piece is the object with the window cut out (printed white, with a dashed cut line), the BACK
  piece is the object with the window filled by the inside paper (inside-1 / inside-2) and a soft inner shadow, so
  an insert slid between the two pieces looks as if it sits inside the object. The outer cut line, the window cut
  lines and the glue band (sides and bottom, never the top: that is where inserts slide in) are traced as
  polygons (inches on the printed piece) for the template's vector lines.
* ephemera-1..4: 12 painted pieces each on white, cut out one by one (reading order) with a traced cut line.
  Pieces the owner's art check failed are left out (EXCLUDE, with the reason).
* paper-1/2: journaling card papers; inside-1/2: the pocket insides.

`pocket_problems` is the art check (also in the report): one flat bright green, at most MAX_OPENINGS openings a
buyer can cut by hand, and no image reused for two pockets. Prepared files are cached by the sources' size + date.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

from bot.config import PROJECT_ROOT

ART_FOLDER = "junk-journal-illusion-pockets-printable"
ASSETS = PROJECT_ROOT / "assets" / ART_FOLDER
CACHE = PROJECT_ROOT / ".cache" / "pockets"
POCKETS = ("apothecary", "bookcase", "cabinet", "birdcage", "greenhouse", "trunk", "shopfront", "hatbox")
SHEETS = ("ephemera-1", "ephemera-2", "ephemera-3", "ephemera-4")
# Pieces left out of a sheet: {sheet: {index: reason}} (Nov 30, 2026: the compass with letters, since redone)
EXCLUDE: dict[str, dict[int, str]] = {}
MAX_OPENINGS = 4             # windows a buyer can cut by hand with scissors or a craft knife
MIN_OPENING = 0.012          # of the object's area: smaller green specks are paint, not openings
DARK_GREEN_MAX = 0.03        # a second (darker) green over 3 % of the green: the window would not cut cleanly
WHITE_DIST = 26.0            # background: closer than this to white
CUT_OFFSET = 0.045           # in: the outer cut line sits this far outside the painted edge
GLUE_BAND = 0.2              # in: the glue band along the sides and bottom of the back piece
DPI = 300
ASSEMBLED_PX = 1300          # the assembled preview (cover, how-to, demo spread): at most 5 in tall in print
PAPER_PX = 1100              # journaling-card papers: cards are at most 3.6 in wide
MAX_PIECE_PX = 2000          # long side of a prepared piece (the tallest, 7.4 in, still prints at 250+ dpi)


class ArtError(RuntimeError):
    pass


def source(key: str) -> Path:
    for f in sorted(ASSETS.glob(f"{key}.*")):
        if f.suffix.lower() in (".png", ".jpg", ".jpeg", ".webp"):
            return f
    raise ArtError(f"Missing art {key} in {ASSETS} (save it as {key}.png or {key}.jpg).")


def _rgb(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB"), np.uint8)


def green_masks(arr: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """(bright flat green, any other green) as 0/255 masks."""
    r, g, b = (arr[..., i].astype(int) for i in range(3))
    bright = (g > 170) & (r < 130) & (b < 130)
    greenish = (g > r + 45) & (g > b + 45)
    return bright.astype(np.uint8) * 255, (greenish & ~bright).astype(np.uint8) * 255


def object_mask(arr: np.ndarray) -> np.ndarray:
    """The painted object (with its openings): everything not connected to the white page around it."""
    dist = np.sqrt(((255.0 - arr.astype(np.float32)) ** 2).sum(axis=2))
    ink = (dist > WHITE_DIST).astype(np.uint8) * 255
    ink = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    h, w = ink.shape
    flood = ink.copy()
    ff = np.zeros((h + 2, w + 2), np.uint8)
    for seed in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        if flood[seed[1], seed[0]] == 0:
            cv2.floodFill(flood, ff, seed, 128)
    obj = (flood != 128).astype(np.uint8) * 255
    n, lab, stats, _ = cv2.connectedComponentsWithStats(obj)
    if n < 2:
        raise ArtError("No object found on the white page.")
    keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    return (lab == keep).astype(np.uint8) * 255


def openings(green: np.ndarray, obj_area: int) -> list[np.ndarray]:
    """The window masks: green areas big enough to be openings (paint specks are ignored)."""
    clean = cv2.morphologyEx(green, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(clean)
    return [(lab == i).astype(np.uint8) * 255 for i in range(1, n)
            if stats[i, cv2.CC_STAT_AREA] >= MIN_OPENING * obj_area]


def _digest(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def pocket_problems(name: str) -> list[str]:
    """Why a pocket image cannot be printed as a two-piece pocket (empty: it can)."""
    key = f"pocket-{name}"
    try:
        path = source(key)
    except ArtError as exc:
        return [str(exc)]
    problems = []
    for other in POCKETS[:POCKETS.index(name)]:          # the later file of a pair is the copy
        try:
            if _digest(source(f"pocket-{other}")) == _digest(path):
                problems.append(f"{path.name} is the same image as pocket-{other}")
        except ArtError:
            pass
    arr = _rgb(path)
    bright, other_green = green_masks(arr)
    if bright.sum() == 0:
        return problems + [f"{path.name} has no bright green opening"]
    if other_green.sum() > DARK_GREEN_MAX * bright.sum():
        problems.append(f"{path.name}: part of the opening is a second, darker green (not one flat green)")
    obj = object_mask(arr)
    found = openings(bright, int((obj > 0).sum()))
    if len(found) > MAX_OPENINGS:
        problems.append(f"{path.name}: {len(found)} separate openings (max {MAX_OPENINGS} a buyer can cut by hand)")
    return problems


def good_pockets() -> list[str]:
    return [p for p in POCKETS if not pocket_problems(p)]


def _fingerprint(keys: list[str]) -> str:
    h = hashlib.sha1()
    for key in keys:
        f = source(key)
        h.update(f"{f.name}:{f.stat().st_size}:{f.stat().st_mtime_ns}".encode())
    h.update(f"{WHITE_DIST}{MIN_OPENING}{CUT_OFFSET}{GLUE_BAND}{MAX_PIECE_PX}{EXCLUDE}{ASSEMBLED_PX}{PAPER_PX}v8".encode())
    return h.hexdigest()[:12]


def _polys(mask: np.ndarray, scale: float, eps: float = 1.2) -> list[list[list[float]]]:
    """Outer contours of a mask, simplified, in inches."""
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    out = []
    for c in contours:
        if cv2.contourArea(c) < 50:
            continue
        c = cv2.approxPolyDP(c, eps, True)
        out.append([[round(float(x) * scale, 4), round(float(y) * scale, 4)] for x, y in c.reshape(-1, 2)])
    return out


def _tile(texture: np.ndarray, h: int, w: int) -> np.ndarray:
    th, tw = texture.shape[:2]
    reps = (h // th + 1, w // tw + 1, 1)
    return np.tile(texture, reps)[:h, :w]


@dataclass(frozen=True)
class Piece:
    name: str
    front: Path                   # JPEG on white, window white
    back: Path                    # JPEG on white, window = inside paper
    assembled: Path               # PNG preview: back + insert + front (cover and listing images)
    w: float                      # inches at print size
    h: float
    outer: list                   # cut line polygon(s), inches
    windows: list                 # window cut line polygons, inches
    glue: list                    # glue band polygons, inches
    slot_w: float                 # inner width between the glue bands at the window (inches): inserts fit below it
    pad: float                    # inches between the piece's box and its painted image (room for the cut line)


def prepare_pocket(name: str, inside: str, height_in: float, folder: Path) -> Piece:
    """Front, back and assembled preview of one pocket printed `height_in` tall (or narrower if wide)."""
    arr = _rgb(source(f"pocket-{name}"))
    obj = object_mask(arr)
    bright, _ = green_masks(arr)
    wins = openings(bright, int((obj > 0).sum()))
    if not wins:
        raise ArtError(f"pocket-{name}: no opening")
    window = np.zeros_like(obj)
    for wmask in wins:
        window |= wmask
    window = cv2.dilate(window, np.ones((5, 5), np.uint8))           # takes the anti-aliased green fringe too
    # green too small to cut (filigree, transom panes): printed as the lining on both pieces, like glass you see into
    lining = cv2.dilate(bright, np.ones((5, 5), np.uint8)) & cv2.bitwise_not(window)
    ys, xs = np.where(obj > 0)
    pad = 12
    y0, y1, x0, x1 = max(0, ys.min() - pad), ys.max() + pad + 1, max(0, xs.min() - pad), xs.max() + pad + 1
    arr, obj, window = arr[y0:y1, x0:x1], obj[y0:y1, x0:x1], window[y0:y1, x0:x1] & obj[y0:y1, x0:x1]
    lining = lining[y0:y1, x0:x1] & obj
    h, w = obj.shape
    scale = min(MAX_PIECE_PX / max(h, w), 1.0)
    if scale < 1:
        size = (round(w * scale), round(h * scale))
        arr = cv2.resize(arr, size, interpolation=cv2.INTER_AREA)
        obj = (cv2.resize(obj, size, interpolation=cv2.INTER_AREA) > 127).astype(np.uint8) * 255
        window = (cv2.resize(window, size, interpolation=cv2.INTER_AREA) > 127).astype(np.uint8) * 255
        lining = (cv2.resize(lining, size, interpolation=cv2.INTER_AREA) > 127).astype(np.uint8) * 255
        h, w = obj.shape
    # despill: frame pixels next to the window lose their green cast
    a = arr.astype(np.int32)
    a[..., 1] = np.minimum(a[..., 1], np.maximum(a[..., 0], a[..., 2]) + 12)
    white = np.full_like(a, 255)
    keep = (obj > 0) & (window == 0)
    tex = _rgb(source(inside))
    tex = cv2.resize(tex, (w, round(tex.shape[0] * w / tex.shape[1])), interpolation=cv2.INTER_AREA)
    inside_px = _tile(tex, h, w).astype(np.float32)
    a = np.where(lining[..., None] > 0, inside_px * 0.82, a)
    front = np.where(keep[..., None], a, white).astype(np.uint8)
    shade = cv2.distanceTransform((window > 0).astype(np.uint8), cv2.DIST_L2, 5)
    shade = 0.62 + 0.38 * np.clip(shade / (0.05 * max(h, w)), 0, 1)                   # inner shadow at the edge
    back = np.where(window[..., None] > 0, inside_px * shade[..., None], front).astype(np.uint8)
    px_per_in = h / height_in
    if w / px_per_in > height_in * 0.95:                                               # wide pieces: limit the width
        px_per_in = w / (height_in * 0.95)
    inch = 1.0 / px_per_in
    off = max(2, round(CUT_OFFSET * px_per_in))
    outer = cv2.dilate(obj, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * off + 1, 2 * off + 1)))
    band = max(3, round(GLUE_BAND * px_per_in))
    inner = cv2.erode(obj, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * band + 1, 2 * band + 1)))
    top = int(np.where(window > 0)[0].min()) if window.any() else 0
    glue = ((obj > 0) & (inner == 0)).astype(np.uint8) * 255
    glue[:top, :] = 0                                                 # never above the window top: inserts go in there
    glue &= cv2.bitwise_not(cv2.dilate(window, np.ones((band, band), np.uint8)))
    rows = np.where(window.any(axis=1))[0]
    mid = rows[len(rows) // 2] if len(rows) else h // 2
    inside_cols = np.where(inner[mid] > 0)[0]
    slot_w = (inside_cols.max() - inside_cols.min()) * inch if len(inside_cols) else 0.0
    folder.mkdir(parents=True, exist_ok=True)
    fpath, bpath = folder / f"{name}-front.jpg", folder / f"{name}-back.jpg"
    Image.fromarray(front).save(fpath, "JPEG", quality=84, subsampling=1)
    Image.fromarray(back).save(bpath, "JPEG", quality=84, subsampling=1)
    pad_px = off + 2
    pw, ph = (w + 2 * pad_px) * inch, (h + 2 * pad_px) * inch
    shift = lambda polys: [[[x + pad_px * inch, y + pad_px * inch] for x, y in p] for p in polys]   # noqa: E731
    obj_alpha = np.where(keep, 255, 0).astype(np.uint8)
    assembled = folder / f"{name}-assembled.png"
    _assemble(back, front, obj_alpha, obj, window, assembled)
    return Piece(name, fpath, bpath, assembled, round(pw, 3), round(ph, 3),
                 shift(_polys(outer, inch)), shift(_polys(window, inch)), shift(_polys(glue, inch, eps=2.0)),
                 round(slot_w, 3), round(pad_px * inch, 4))


def _assemble(back: np.ndarray, front: np.ndarray, front_alpha: np.ndarray, obj: np.ndarray, window: np.ndarray,
              out: Path, insert: np.ndarray | None = None) -> None:
    """The finished pocket: the back, an insert peeking through the window, then the front on top."""
    img = back.copy()
    if insert is not None and window.any():
        ys, xs = np.where(window > 0)
        wy0, wy1, wx0, wx1 = ys.min(), ys.max(), xs.min(), xs.max()
        ih, iw = insert.shape[:2]
        s = 0.8 * min((wx1 - wx0) / iw, (wy1 - wy0) / ih)
        ins = cv2.resize(insert, (max(1, int(iw * s)), max(1, int(ih * s))), interpolation=cv2.INTER_AREA)
        oy, ox = wy1 - ins.shape[0] + int(0.12 * (wy1 - wy0)), (wx0 + wx1 - ins.shape[1]) // 2
        oy = min(oy, img.shape[0] - ins.shape[0])
        region = img[oy:oy + ins.shape[0], ox:ox + ins.shape[1]]
        alpha = ins[..., 3:4] / 255.0
        region[:] = (region * (1 - alpha) + ins[..., :3] * alpha).astype(np.uint8)
    rgb = np.where(front_alpha[..., None] > 0, front, img)
    Image.fromarray(np.dstack([rgb, obj]).astype(np.uint8), "RGBA").save(out)
    flat = Image.fromarray(np.where(obj[..., None] > 0, rgb, 255).astype(np.uint8))   # on white, for the PDF
    flat.thumbnail((ASSEMBLED_PX, ASSEMBLED_PX), Image.LANCZOS)              # it prints at most 5 in tall
    flat.save(out.with_suffix(".jpg"), "JPEG", quality=85, subsampling=1)


@dataclass(frozen=True)
class Item:
    sheet: str
    index: int
    path: Path                     # JPEG on white
    w: float                       # inches at 2.0 in on the long side
    h: float
    outline: list                  # traced cut line, inches


ITEM_LONG = 1.8                    # in: the long side of a printed ephemera piece (fits every pocket slot)


def cut_items(sheet: str, folder: Path) -> list[Item]:
    arr = _rgb(source(sheet))
    dist = np.sqrt(((255.0 - arr.astype(np.float32)) ** 2).sum(axis=2))
    ink = (dist > WHITE_DIST).astype(np.uint8) * 255
    ink = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (21, 21)))
    contours, _ = cv2.findContours(ink, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    H, W = ink.shape
    blobs = []
    for c in contours:
        if cv2.contourArea(c) < 0.004 * H * W:
            continue
        x, y, bw, bh = cv2.boundingRect(c)
        mask = np.zeros_like(ink)
        cv2.drawContours(mask, [c], -1, 255, cv2.FILLED)
        blobs.append((x, y, bw, bh, mask))
    blobs.sort(key=lambda b: b[1] + b[3] / 2)
    rows: list[list] = []
    for b in blobs:
        cy = b[1] + b[3] / 2
        if rows and abs(cy - rows[-1][0]) < H * 0.08:
            rows[-1][1].append(b)
        else:
            rows.append([cy, [b]])
    ordered = [b for _cy, row in rows for b in sorted(row, key=lambda b: b[0])]
    skip = EXCLUDE.get(sheet, {})
    folder.mkdir(parents=True, exist_ok=True)
    items = []
    for i, (x, y, bw, bh, mask) in enumerate(ordered):
        if i in skip:
            continue
        pad = 26
        y0, y1, x0, x1 = max(0, y - pad), min(H, y + bh + pad), max(0, x - pad), min(W, x + bw + pad)
        crop, m = arr[y0:y1, x0:x1], mask[y0:y1, x0:x1]
        piece = np.where(m[..., None] > 0, crop, 255).astype(np.uint8)
        path = folder / f"{sheet}-{i:02d}.jpg"
        Image.fromarray(piece).save(path, "JPEG", quality=88, subsampling=0)
        inch = ITEM_LONG / max(piece.shape[:2])
        off = max(2, round(CUT_OFFSET / inch))
        outline = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * off + 1, 2 * off + 1)))
        items.append(Item(sheet, i, path, round(piece.shape[1] * inch, 3), round(piece.shape[0] * inch, 3),
                          _polys(outline, inch, eps=1.5)))
    return items


def item_rgba(item: Item) -> np.ndarray:
    """An ephemera piece as RGBA (white removed), for the assembled previews."""
    arr = _rgb(item.path).astype(np.float32)
    dist = np.sqrt(((255.0 - arr) ** 2).sum(axis=2))
    alpha = np.clip((dist - 8) / 20, 0, 1) * 255
    return np.dstack([arr, alpha]).astype(np.uint8)


def prepare(pocket_height: float = 4.4) -> dict:
    """Every good pocket (front, back, assembled with an insert) and every ephemera piece, cached."""
    pockets = good_pockets()
    keys = [f"pocket-{p}" for p in pockets] + list(SHEETS) + ["inside-1", "inside-2", "paper-1", "paper-2"]
    folder = CACHE / _fingerprint(keys)
    manifest = folder / "manifest.json"
    if manifest.is_file():
        data = json.loads(manifest.read_text(encoding="utf-8"))
        if data.get("height") == pocket_height:
            return _load(data)
    items = [it for s in SHEETS for it in cut_items(s, folder)]
    pieces = []
    for i, name in enumerate(pockets):
        piece = prepare_pocket(name, "inside-1" if i % 2 == 0 else "inside-2", pocket_height, folder)
        pieces.append(piece)                     # the assembled preview shows a real insert from the kit
        _reassemble(piece, items[(i * 7) % len(items)])
    data = {"height": pocket_height, "pockets": [p.__dict__ | {"front": str(p.front), "back": str(p.back),
                                                                "assembled": str(p.assembled)} for p in pieces],
            "items": [it.__dict__ | {"path": str(it.path)} for it in items],
            "papers": {k: str(_small_paper(k, folder)) for k in ("paper-1", "paper-2", "inside-1", "inside-2")}}
    manifest.write_text(json.dumps(data), encoding="utf-8")
    return _load(data)


def _small_paper(key: str, folder: Path) -> Path:
    """A paper at the size it prints (cards and tags), so the PDF stays under Etsy's 20 MB."""
    out = folder / f"{key}.jpg"
    with Image.open(source(key)) as im:
        im = im.convert("RGB")
        im.thumbnail((PAPER_PX, PAPER_PX * 2), Image.LANCZOS)
        im.save(out, "JPEG", quality=84, subsampling=1)
    return out


def _reassemble(piece: Piece, item: Item) -> None:
    back = _rgb(piece.back)
    front = _rgb(piece.front)
    diff = np.abs(back.astype(int) - front.astype(int)).sum(axis=2)
    window = (diff > 10).astype(np.uint8) * 255
    obj = (np.sqrt(((255.0 - back.astype(np.float32)) ** 2).sum(axis=2)) > 8).astype(np.uint8) * 255
    obj = cv2.morphologyEx(obj, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)) | window
    front_alpha = ((obj > 0) & (window == 0)).astype(np.uint8) * 255
    _assemble(back, front, front_alpha, obj, window, piece.assembled, insert=item_rgba(item))


def _load(data: dict) -> dict:
    pockets = [Piece(**{**p, "front": Path(p["front"]), "back": Path(p["back"]), "assembled": Path(p["assembled"])})
               for p in data["pockets"]]
    items = [Item(**{**i, "path": Path(i["path"])}) for i in data["items"]]
    return {"pockets": pockets, "items": items, "papers": {k: Path(v) for k, v in data["papers"].items()}}
