"""Photo mockups: our real card designs "printed" onto blank cards in the owner's photos.

For each blank area the owner's photo shows (a card, a sign, a laptop screen):
1. Detect it: grow a region from a seed point over the smooth, bright paper (the edge shadow and the
   texture of the table stop it), clean the mask, and fit its four corners (perspective included).
2. Map the design onto those corners with a homography. The design keeps its true proportions (fit inside
   the card with a small margin), never stretched.
3. Blend: paper is "printed" by multiplying the design's ink into the photo, so the paper texture, the
   light, the shadows and the deckled edges of the real photo stay; anything covering the card (a thumb)
   stays on top, because only the detected paper pixels are printed. Screens are replaced (light emitted).
The photo is scaled to the output size first, so the designs are drawn at full output resolution (sharp).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

log = logging.getLogger(__name__)


class PhotoMockupError(Exception):
    """A blank area could not be found or used."""


@dataclass(frozen=True)
class Placement:
    seed: tuple[float, float]          # a point inside the blank area (fractions of the original photo)
    render: str                        # name of the design render to place
    mode: str = "print"                # print (multiply into paper) | screen (replace)
    paper: str = "FFFFFF"              # the design's own paper color (hex), removed before printing
    margin: float = 0.035              # space kept free inside the card edge (fraction of its short side)
    min_area: float = 0.004            # smallest acceptable area (fraction of the photo)
    roi: tuple[float, float, float, float] | None = None   # loose search box (fractions), for cards that
                                       # touch a same-colored surface along a faint edge
    stretch: bool = False              # map the design's corners onto the card's corners (a card seen at a
                                       # steep angle looks shorter than it is: its true shape is the design's)
    corners: tuple[tuple[float, float], ...] | None = None   # measured TL, TR, BR, BL (fractions of the
                                       # original photo): used as-is when detection would snap to a nearby edge
                                       # (a page lying on a same-colored binder); nothing may cover that card
    occluded: bool = False             # with corners: a hand or pen covers part of the page (it stays on
                                       # top) and stray marks on the blank paper are painted out (clear_paper)
    keep: tuple[tuple[float, float], ...] | None = None      # occluded: a polygon (fractions) always kept on top
                                       # (a pen: its color is not skin, so it would count as a mark)
    keep_top: float = 0.0              # occluded: also keep on top what the automatic paper detection leaves out in
                                       # this top share of the page (a clipboard clip), traced from the photo


@dataclass(frozen=True)
class PhotoScene:
    name: str                          # render name of the result (used by image templates)
    photo: str                         # file in assets/thankyou (or another assets folder)
    placements: tuple[Placement, ...]
    crop: tuple[float, float, float] = (0.0, 0.0, 1.0)   # square crop: left, top, size (fractions)
    size: int = 3000


@dataclass(frozen=True)
class Found:
    quad: np.ndarray                   # 4 x 2 float32: TL, TR, BR, BL (output pixels)
    mask: np.ndarray                   # uint8 0/255, the paper pixels


def _order(pts: np.ndarray) -> np.ndarray:
    pts = pts.reshape(-1, 2).astype(np.float32)
    s, d = pts.sum(1), np.diff(pts, axis=1).ravel()
    return np.array([pts[np.argmin(s)], pts[np.argmin(d)], pts[np.argmax(s)], pts[np.argmax(d)]], np.float32)


def snap_edges(gray: np.ndarray, quad: np.ndarray, reach: float = 0.06) -> np.ndarray:
    """Slide each side of `quad` (parallel) to the strongest straight edge within `reach` of its length,
    so the corners sit on the paper's real edge (its shadow line), not where a region happened to stop."""
    gx = cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(gray, cv2.CV_32F, 0, 1, ksize=3)
    h, w = gray.shape
    centre = quad.mean(axis=0)
    lines = []
    for i in range(4):
        a, b = quad[i], quad[(i + 1) % 4]
        direction = (b - a) / max(np.linalg.norm(b - a), 1e-6)
        normal = np.array([-direction[1], direction[0]], np.float32)
        if np.dot((a + b) / 2 - centre, normal) < 0:
            normal = -normal                                  # pointing out of the card
        t = np.linspace(0.15, 0.85, 120)[:, None]
        length = np.linalg.norm(b - a)
        best, best_d = -1.0, 0.0
        for d in np.linspace(-reach * length, reach * length, 61):
            pts = a + (b - a) * t + normal * d
            xs, ys = np.clip(pts[:, 0].astype(int), 0, w - 1), np.clip(pts[:, 1].astype(int), 0, h - 1)
            g = np.abs(gx[ys, xs] * normal[0] + gy[ys, xs] * normal[1])
            score = float(np.median(g))                      # a straight edge is strong along its whole length
            if score > best:
                best, best_d = score, float(d)
        lines.append((a + normal * best_d, direction))
    out = []
    for i in range(4):                                       # corner i = side i-1 x side i
        (p1, d1), (p2, d2) = lines[i - 1], lines[i]
        m = np.array([d1, -d2]).T
        if abs(np.linalg.det(m)) < 1e-6:
            return quad
        t1 = np.linalg.solve(m, p2 - p1)[0]
        out.append(p1 + d1 * t1)
    return np.array(out, np.float32)


def detect(img: np.ndarray, seed_px: tuple[int, int], min_area: float = 0.004,
           roi_px: tuple[int, int, int, int] | None = None) -> Found:
    """The blank area around `seed_px`: its paper mask and its 4 corners."""
    h, w = img.shape[:2]
    smooth = cv2.GaussianBlur(img, (0, 0), max(1.0, w / 1500))
    # Walls: the card's edge (its shadow line) and anything far from the paper's own color
    gray = cv2.cvtColor(smooth, cv2.COLOR_RGB2GRAY)
    edges = cv2.Canny(gray, 12, 36)
    edges = cv2.dilate(edges, np.ones((3, 3), np.uint8), iterations=max(1, w // 1500))
    # Paper color: lightness may vary with the light, warmth (a, b) barely does; cream paper on white
    # marble or beige linen differs mostly in warmth, so a and b weigh much more than lightness
    lab = cv2.cvtColor(cv2.GaussianBlur(img, (0, 0), max(2.0, w / 1000)), cv2.COLOR_RGB2LAB).astype(np.float32)
    sx, sy = seed_px
    ref = np.median(lab[max(0, sy - 20):sy + 20, max(0, sx - 20):sx + 20].reshape(-1, 3), axis=0)
    diff = np.abs(lab - ref)
    far = np.sqrt((diff[..., 0] / 9) ** 2 + (diff[..., 1] / 3.0) ** 2 + (diff[..., 2] / 2.5) ** 2) > 1
    mask = np.zeros((h + 2, w + 2), np.uint8)
    mask[1:-1, 1:-1][(edges > 0) | far] = 1
    if roi_px:
        x0, y0, x1, y1 = roi_px
        outside = np.ones((h, w), bool)
        outside[y0:y1, x0:x1] = False
        mask[1:-1, 1:-1][outside] = 1
    if mask[sy + 1, sx + 1]:
        raise PhotoMockupError(f"The seed {seed_px} sits on an edge, not on blank paper.")
    flags = 8 | cv2.FLOODFILL_MASK_ONLY | (255 << 8)
    cv2.floodFill(smooth, mask, seed_px, (0, 0, 0), (4, 4, 4), (4, 4, 4), flags)
    mask[mask == 1] = 0
    region = mask[1:-1, 1:-1]
    k = max(3, w // 300) | 1
    region = cv2.morphologyEx(region, cv2.MORPH_CLOSE, np.ones((k * 3, k * 3), np.uint8))
    region = cv2.dilate(region, np.ones((3, 3), np.uint8), iterations=max(1, w // 1000))
    region = cv2.morphologyEx(region, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    contours, _ = cv2.findContours(region, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        raise PhotoMockupError(f"No blank area at {seed_px}.")
    contour = max(contours, key=cv2.contourArea)
    area = cv2.contourArea(contour)
    if area > 0.5 * h * w:
        raise PhotoMockupError(f"The area at {seed_px} leaked into the background ({area / (h * w):.0%} of the photo).")
    if area < min_area * h * w:
        raise PhotoMockupError(f"The blank area at {seed_px} is too small ({area / (h * w):.4f} of the photo).")
    hull = cv2.convexHull(contour)
    approx = cv2.approxPolyDP(hull, 0.02 * cv2.arcLength(hull, True), True)
    rect = cv2.minAreaRect(hull)
    quad = _order(approx) if len(approx) == 4 else _order(cv2.boxPoints(rect))
    quad = snap_edges(gray, quad)
    paper = np.zeros_like(region)
    cv2.drawContours(paper, [contour], -1, 255, -1)
    paper = cv2.bitwise_and(paper, region)                 # holes (a thumb over the card) stay unprinted
    hull_cover = cv2.contourArea(hull) / max(rect[1][0] * rect[1][1], 1)
    if hull_cover < 0.85:
        raise PhotoMockupError(f"The area at {seed_px} is not card-shaped (fills {hull_cover:.0%} of its box).")
    return Found(quad, paper)


def _side(a, b) -> float:
    return float(np.linalg.norm(a - b))


def place(photo: np.ndarray, found: Found, design: np.ndarray, mode: str, margin: float,
          paper_rgb: tuple[int, int, int] | None = None, stretch: bool = False) -> np.ndarray:
    """Draw `design` (RGB, its own proportions) onto the found card/screen of `photo` (RGB)."""
    tl, tr, br, bl = found.quad
    card_w = (_side(tl, tr) + _side(bl, br)) / 2
    card_h = (_side(tl, bl) + _side(tr, br)) / 2
    dh, dw = design.shape[:2]
    # Rectified canvas at the card's own proportions; the design fits inside with the margin
    scale_px = 4000 / max(card_w, card_h)
    cw, ch = int(round(card_w * scale_px)), int(round(card_h * scale_px))
    pad = margin * min(cw, ch) if mode == "print" else 0
    fit = min((cw - 2 * pad) / dw, (ch - 2 * pad) / dh)
    if mode == "screen":
        fit = max(cw / dw, ch / dh)                                  # screens: fill (crop the overflow)
    if stretch:                                                      # the card is the design, foreshortened
        cw, ch = dw, dh
        pad, fit = margin * min(dw, dh), (min(dw, dh) - 2 * margin * min(dw, dh)) / min(dw, dh)
    ow, oh = int(round(dw * fit)), int(round(dh * fit))
    resized = cv2.resize(design, (ow, oh), interpolation=cv2.INTER_AREA if fit < 1 else cv2.INTER_CUBIC)
    canvas = np.full((ch, cw, 3), 255, np.uint8)
    x0, y0 = (cw - ow) // 2, (ch - oh) // 2
    sx0, sy0 = max(0, -x0), max(0, -y0)
    cx0, cy0 = max(0, x0), max(0, y0)
    cut = resized[sy0:sy0 + ch - cy0, sx0:sx0 + cw - cx0]
    canvas[cy0:cy0 + cut.shape[0], cx0:cx0 + cut.shape[1]] = cut
    src = np.float32([[0, 0], [cw, 0], [cw, ch], [0, ch]])
    hmat = cv2.getPerspectiveTransform(src, found.quad)
    h, w = photo.shape[:2]
    warped = cv2.warpPerspective(canvas, hmat, (w, h), flags=cv2.INTER_AREA, borderValue=(255, 255, 255))
    soft = cv2.GaussianBlur(found.mask, (0, 0), 1.2).astype(np.float32)[..., None] / 255
    out = photo.astype(np.float32)
    if mode == "print":
        ink = warped.astype(np.float32) / 255
        ink = cv2.GaussianBlur(ink, (0, 0), 0.45)                    # ink sits in the paper fibers
        printed = out * (0.06 + 0.94 * ink)                         # keep a trace of paper texture in dark ink
        out = out * (1 - soft) + printed * soft
    else:
        lit = warped.astype(np.float32)
        out = out * (1 - soft) + lit * soft
    return np.clip(out, 0, 255).astype(np.uint8)


def paper_white(design: np.ndarray, bg_hex: str) -> np.ndarray:
    """The design with its paper color turned white, so only its ink is printed onto the photo's paper."""
    bg = np.array([int(bg_hex[i:i + 2], 16) for i in (0, 2, 4)], np.float32)
    return np.clip(design.astype(np.float32) / bg * 255, 0, 255).astype(np.uint8)


def clear_paper(img: np.ndarray, quad_mask: np.ndarray, keep: np.ndarray | None = None,
                occluder_share: float = 0.02) -> tuple[np.ndarray, np.ndarray]:
    """Inside a measured page (`quad_mask`), find what covers it and what is drawn on it.
    Occluders (big skin-colored blobs: the hand) and `keep` (a measured polygon: the pen) stay on top: they leave
    the print mask. Marks (any other colored pixels: marker strokes already on the blank paper) are painted out
    with the surrounding paper, so they never sit on our page's text. Shadows are plain (unsaturated) paper:
    they stay in the mask and darken our print as they darken the paper. Returns the cleaned photo and mask."""
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    hue, sat = hsv[..., 0], hsv[..., 1]
    inside = quad_mask > 0
    keep = keep if keep is not None else np.zeros_like(quad_mask)
    val = hsv[..., 2].astype(np.int16)
    # skin: warm and saturated; the warm shadow it casts on the paper is as saturated but darker (S + V lower)
    skin = (inside & (sat > 70) & (sat + val > 250) & ((hue < 25) | (hue > 160))).astype(np.uint8) * 255
    skin = cv2.morphologyEx(skin, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(skin)
    occluders = np.zeros_like(skin)
    for i in range(1, count):
        if stats[i, cv2.CC_STAT_AREA] >= occluder_share * inside.sum():
            occluders[labels == i] = 255
    occluders = cv2.morphologyEx(occluders, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)) | keep
    warm = (hue < 25) | (hue > 160)
    marks = (inside & (sat > 22) & ~warm).astype(np.uint8) * 255          # cool marker strokes; warm = shadow
    marks = cv2.dilate(marks, np.ones((7, 7), np.uint8)) & quad_mask & ~cv2.dilate(occluders, np.ones((5, 5), np.uint8))
    if marks.any():
        img = cv2.inpaint(img, marks, 9, cv2.INPAINT_TELEA)
    return img, np.where(occluders > 0, 0, quad_mask).astype(np.uint8)


def compose(scene: PhotoScene, photo_path: Path, designs: dict[str, np.ndarray], out_path: Path,
            debug_dir: Path | None = None) -> Path:
    """Render one photo scene to `out_path` (PNG, scene.size square)."""
    bgr = cv2.imread(str(photo_path))
    if bgr is None:
        raise PhotoMockupError(f"Photo not found or unreadable: {photo_path}")
    raw = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    H, W = raw.shape[:2]
    left, top, size = scene.crop
    x0, y0, side = int(left * W), int(top * H), int(size * min(W, H))
    if x0 + side > W or y0 + side > H:
        raise PhotoMockupError(f"{scene.name}: crop {scene.crop} leaves the photo.")
    img = cv2.resize(raw[y0:y0 + side, x0:x0 + side], (scene.size, scene.size), interpolation=cv2.INTER_LANCZOS4)
    for p in scene.placements:
        sx = int(round((p.seed[0] * W - x0) / side * scene.size))
        sy = int(round((p.seed[1] * H - y0) / side * scene.size))
        roi = None
        if p.roi:
            fx0, fy0, fx1, fy1 = p.roi
            roi = tuple(int(round((v * dim - off) / side * scene.size))
                        for v, dim, off in ((fx0, W, x0), (fy0, H, y0), (fx1, W, x0), (fy1, H, y0)))
        if p.corners:
            if len(p.corners) != 4:
                raise PhotoMockupError(f"{scene.name}: corners need 4 points (TL, TR, BR, BL).")
            quad = np.float32([((cx * W - x0) / side * scene.size, (cy * H - y0) / side * scene.size)
                               for cx, cy in p.corners])
            paper = np.zeros(img.shape[:2], np.uint8)
            cv2.fillConvexPoly(paper, quad.round().astype(np.int32), 255)
            if p.occluded:
                keep = np.zeros_like(paper)
                if p.keep:
                    pts = np.float32([((kx * W - x0) / side * scene.size, (ky * H - y0) / side * scene.size)
                                      for kx, ky in p.keep])
                    cv2.fillPoly(keep, [pts.round().astype(np.int32)], 255)
                if p.keep_top:
                    top_y = quad[:, 1].min() + p.keep_top * (quad[:, 1].max() - quad[:, 1].min())
                    band = np.zeros_like(paper)
                    band[:int(top_y)] = 255
                    auto = detect(img, (sx, sy), p.min_area, roi).mask
                    clip = band & paper & ~auto
                    keep |= cv2.morphologyEx(clip, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
                img, paper = clear_paper(img, paper, keep)
            found = Found(quad, paper)
        else:
            found = detect(img, (sx, sy), p.min_area, roi)
        if debug_dir:
            debug_dir.mkdir(parents=True, exist_ok=True)
            dbg = img.copy()
            cv2.polylines(dbg, [found.quad.astype(np.int32)], True, (255, 0, 0), 6)
            cv2.imwrite(str(debug_dir / f"{scene.name}_{p.render}.jpg"),
                        cv2.cvtColor(cv2.resize(dbg, (1000, 1000)), cv2.COLOR_RGB2BGR))
        design = designs[p.render]
        if p.mode == "print" and p.paper.upper() != "FFFFFF":
            design = paper_white(design, p.paper)
        img = place(img, found, design, p.mode, p.margin, stretch=p.stretch)
        log.debug("%s: placed %s at %s", scene.name, p.render, found.quad.round().tolist())
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
    return out_path
