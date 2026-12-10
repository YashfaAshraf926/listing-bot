"""Christmas Train Activity Book listing images 02-10 and the listing video, in the approved thumbnail's style.

Same 1500 px grid (drawn at 3000 px), night sky + wood table background, deep red ribbon banner with the white/gold
storybook title, gold details and the shop-name footer of image 01 (train_listing.py). One message per image:
  02 what's inside: 8 real pages (one per activity type) and the 9 sections with their true page counts;
  03 color + black & white: the same page in both versions, side by side.
Every picture is a real page of our PDFs (pymupdf renders); every number comes from train_content.

    python -m bot.generators.products.train_gallery "output/Christmas Train Activity Book"
"""
from __future__ import annotations

from bot.config import brand_name

import logging
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from bot.generators.products import train_content as tc
from bot.generators.products import train_listing as th
from bot.generators.products.wreath_gallery import Sheet, _scaled
from bot.layout import ProductFolder

log = logging.getLogger(__name__)

S, SIZE, MARGIN = th.S, th.SIZE, th.MARGIN
TOP = 300                     # the product area starts under the title block
FOOT_TOP = 1436
BANNER = (180, 40, 1320)
TITLE_PX = 92                 # Rule 3: titles of images 02-10 are 92 px on the 1500 grid
# image 02: one real page per activity type, with its label
INSIDE = (("letter-k1", "Letter to Santa"), ("wordsearch-23", "Word Search"), ("crossword", "Crossword"),
          ("addition", "Math"), ("reading-23", "Reading"), ("maze", "Maze"), ("bingo-1", "Bingo"),
          ("coloring-1", "Coloring"))
VERSION_PAGE = "i-spy"        # image 03: a page full of picture icons shows the difference best


def _page(pdf: Path, key: str, width: float) -> Image.Image:
    """A whole real PDF page (RGBA), ``width`` design px wide, with a hairline edge."""
    import pymupdf as fitz
    from bot.generators.products.train_suite import page_number
    with fitz.open(pdf) as doc:
        page = doc[page_number(key) - 1]
        pix = page.get_pixmap(dpi=round(width * S / (page.rect.width / 72)))
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("RGBA")
    ImageDraw.Draw(img).rectangle((0, 0, img.width - 1, img.height - 1), outline=(205, 195, 182), width=2)
    return _scaled(img, width)


def _frame(title: str, script: str) -> Sheet:
    """Background, the red ribbon title banner, the gold script line and the footer of every image."""
    sh = Sheet(th._background())
    x0, y0, x1 = BANNER
    px = th._fit(title, th.SERIF, TITLE_PX, x1 - x0 - 120)
    y1 = y0 + 22 + px + 26
    th._banner(sh.img, x0, y0, x1, y1)
    th._title_line(sh.img, SIZE / 2, y0 + 22 + px * 0.55, title, th._font(th.SERIF, px), 5)
    d = sh.draw
    for sx in (x0 + 44, x1 - 44):
        th._star(d, sx, y0 + 22 + px * 0.55, 18, th.GOLD)
    sh.keys.append({"text": title, "px": px})
    cy, spx = y1 + 48, 40
    glow = Image.new("RGBA", sh.img.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).text(th._xy(SIZE / 2 + 3, cy + 5), script, font=th._font(th.SCRIPT, spx),
                              fill=(0, 0, 0, 230), anchor="mm", stroke_width=5 * S, stroke_fill=(0, 0, 0, 230))
    sh.img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(5 * S)))
    sh.text(SIZE / 2, cy, script, spx, (250, 222, 150), "mm", th.SCRIPT)
    d = sh.draw
    d.rectangle(th._xy(0, FOOT_TOP, SIZE, SIZE), fill=th.RED_DEEP)
    d.rectangle(th._xy(0, FOOT_TOP, SIZE, FOOT_TOP + 4), fill=th.GOLD)
    sh.text(SIZE / 2, (FOOT_TOP + SIZE) / 2 + 2, " ".join(brand_name().upper()), 28, th.GOLD, "mm")
    return sh


def _pill(sh: Sheet, cx: float, cy: float, text: str, px: float = 32) -> tuple[float, float, float, float]:
    return sh.pill(cx, cy, text, px, fill=th.RED_DEEP, ink=th.TITLE_CREAM, outline=th.GOLD)


def section_counts() -> list[tuple[str, int]]:
    return [(s.name, sum(p.section == s.key for p in tc.PAGES)) for s in tc.SECTIONS]


# --- 02 what's inside -----------------------------------------------------------------------------------------
def img_inside(color: Path, bw: Path) -> Sheet:
    sh = _frame(f"{tc.PAGE_COUNT} Pages Inside", "Write · Solve · Read · Play · Color")
    cols, gap, w = 4, 40, 300.0
    left = SIZE / 2 - (cols * w + (cols - 1) * gap) / 2
    y = TOP - 4
    for row in range(2):
        tallest = 0.0
        for col in range(cols):
            key, label = INSIDE[row * cols + col]
            page = _page(color, key, w)
            x = left + col * (w + gap)
            box = sh.paste(page, x, y, shadow=7)
            tallest = max(tallest, box[3] - box[1])
            _pill(sh, x + w / 2, box[3] + 34, label, 28)        # under the page: never over its text
        y += tallest + 82
    # the 9 sections with their true page counts, in two rows of chips on a cream card
    counts = section_counts()
    y0, y1 = y - 8, FOOT_TOP - 26
    sh.card(MARGIN, y0, SIZE - MARGIN, y1, fill=th.CREAM, radius=22, outline=th.GOLD)
    rows = (counts[:5], counts[5:])
    for r, chips in enumerate(rows):
        cy = y0 + (y1 - y0) * (0.3 + 0.4 * r)
        texts = [f"{name} {n}" for name, n in chips]
        widths = [sh.width(t, 30) + 54 for t in texts]
        x = SIZE / 2 - (sum(widths) + 18 * (len(widths) - 1)) / 2
        for t, wd in zip(texts, widths):
            sh.pill(x + wd / 2, cy, t, 30, fill=th.WHITE, ink=th.RED_DEEP, outline=th.GOLD)
            x += wd + 18
    return sh


# --- 03 color + black & white ---------------------------------------------------------------------------------
def img_versions(color: Path, bw: Path) -> Sheet:
    sh = _frame("Color + Black & White", "Every activity page in both versions")
    gap = 44
    w = (SIZE - 2 * MARGIN - gap) / 2 - 20
    for i, (pdf, label, angle) in enumerate(((color, "COLOR", 1.6), (bw, "BLACK & WHITE", -1.6))):
        page = _page(pdf, VERSION_PAGE, w)
        cx = SIZE / 2 + (-1 if i == 0 else 1) * (w / 2 + gap / 2 + 10)
        _pill(sh, cx, TOP + 14, label, 36)                     # the label above, the page below it
        sh.center(page, cx, TOP + 62 + page.height / S / 2, shadow=10, angle=angle)
    papers = " + ".join(p.label for p in tc.PAPERS)
    _pill(sh, SIZE / 2, FOOT_TOP - 74, f"{len(tc.VERSIONS) * len(tc.PAPERS)} PDFs  ·  {papers}  ·  "
                                       f"{tc.PAGE_COUNT} pages each", 34)
    return sh


def _card(sh: Sheet, box: tuple[float, float, float, float], fill=None, radius: float = 26) -> None:
    sh.card(*box, fill=fill or th.CREAM, radius=radius, outline=th.GOLD)


def _level_count(level: str) -> int:
    return sum(p.level == level for p in tc.PAGES)


def _fan(sh: Sheet, pdf: Path, keys: tuple[str, ...], cx: float, top: float, w: float, spread: float,
         angles: tuple[float, ...]) -> tuple[float, float, float, float]:
    """Pages fanned back to front around cx; returns the union of their boxes."""
    boxes = []
    n = len(keys)
    for i, (key, a) in enumerate(zip(keys, angles)):
        page = _page(pdf, key, w)
        x = cx + (i - (n - 1) / 2) * spread
        boxes.append(sh.center(page, x, top + page.height / S / 2, shadow=9, angle=a))
    return (min(b[0] for b in boxes), min(b[1] for b in boxes), max(b[2] for b in boxes), max(b[3] for b in boxes))


# --- 04 two levels ---------------------------------------------------------------------------------------------
def img_levels(color: Path, bw: Path) -> Sheet:
    sh = _frame("Two Levels in One Book", "K-1 and grades 2-3, side by side")
    gap, bottom = 30, 1262
    cw = (SIZE - 2 * MARGIN - gap) / 2
    levels = (("K-1", 1, "picture clues · big letters", ("wordsearch-k1", "trace", "letter-k1"), "K-1"),
              ("Grades 2-3", 2, "longer words · reading · bigger numbers", ("wordsearch-23", "clocks", "letter-23"),
               "2-3"))
    for i, (name, stars, note, keys, level) in enumerate(levels):
        x0 = MARGIN + i * (cw + gap)
        _card(sh, (x0, TOP, x0 + cw, bottom), fill=(250, 241, 226))
        px = 60
        tw = sh.width(name, px, th.SERIF)
        sw = stars * 44 + 14
        left = x0 + cw / 2 - (tw + sw) / 2
        for k in range(stars):                                   # drawn stars (the serif font has no star glyph)
            th._star(sh.draw, left + 20 + k * 44, TOP + 62, 21, th.GOLD_DEEP)
        sh.text(left + sw, TOP + 26, name, px, th.RED_DEEP, "la", th.SERIF)
        sh.text(x0 + cw / 2, TOP + 112, note, 30, th.NAVY, "mt")
        _fan(sh, color, keys, x0 + cw / 2, TOP + 172, 430, 92, (-6.0, 5.0, 0.0))
        _pill(sh, x0 + cw / 2, bottom - 52, f"{_level_count(level)} leveled pages", 32)
    _pill(sh, SIZE / 2, (bottom + FOOT_TOP) / 2 - 4, f"+ {_level_count('K-3')} pages for every child, K-3", 36)
    return sh


# --- 05 coloring + posters --------------------------------------------------------------------------------------
def img_coloring(color: Path, bw: Path) -> Sheet:
    from bot.generators.products import train_props as tpr
    sh = _frame("Coloring Pages + Posters", "Bold line art to color, art posters to hang")
    sh.center(_page(color, "coloring-2", 400), 300, 760, shadow=10, angle=7)
    sh.center(_page(color, "coloring-1", 430), 395, 820, shadow=10, angle=-4)
    sh.center(_page(color, "poster-2", 400), 1200, 760, shadow=10, angle=-7)
    sh.center(_page(color, "coloring-3", 430), 1105, 820, shadow=10, angle=4)
    sh.center(_page(color, "poster-1", 560), SIZE / 2, 820, shadow=14, angle=0)
    for k, (c, y, a) in enumerate((((196, 40, 40), 1250, -8), ((40, 120, 70), 1272, -4), ((40, 80, 170), 1294, 0))):
        sh.center(tpr.pencil(c, 520 * S, 30 * S), 330 + k * 20, y, shadow=4, product=False, angle=a)
    sh.center(tpr.crayon((235, 190, 40), 300 * S, 40 * S), 1180, 1280, shadow=4, product=False, angle=10)
    _pill(sh, 330, 1360, "3 coloring pages", 32)
    _pill(sh, SIZE / 2, 1360, "2 art posters", 32)
    _pill(sh, 1170, 1360, "+ color-your-own cover", 32)
    return sh


# --- 06 games + crafts ------------------------------------------------------------------------------------------
def img_games(color: Path, bw: Path) -> Sheet:
    sh = _frame("Games + Crafts", "Bingo, a conductor headband, tickets and more")
    spots = (("tickets", 300, 548, -5), ("headband", 750, 540, 3), ("bingo-1", 1200, 548, 5),
             ("gift-tags", 300, 1052, 4), ("bingo-2", 750, 1046, -3), ("bookmarks", 1200, 1052, -4))
    labels = {"tickets": "Golden Tickets", "headband": "Headband Craft", "bingo-1": "Train Bingo",
              "gift-tags": "Gift Tags", "bingo-2": "Calling Cards", "bookmarks": "Bookmarks"}
    boxes = [(key, cx, sh.center(_page(color, key, 330), cx, cy, shadow=10, angle=a)) for key, cx, cy, a in spots]
    for key, cx, box in boxes:                                       # labels last: never hidden under a page
        _pill(sh, cx, box[3] + 8, labels[key], 30)
    return sh


# --- 07 how it works --------------------------------------------------------------------------------------------
def img_steps(color: Path, bw: Path) -> Sheet:
    sh = _frame("How It Works", "Instant download, print as many as you need")
    steps = (("cover", color, "Download the 4 PDFs", "Color + black & white, US Letter + A4"),
             ("guide", color, "Print at home or school", "Every page or just the stops you choose"),
             ("crossword", color, "Write, solve, read and color", "Two levels: K-1 and grades 2-3"),
             ("certificate", color, "Check answers, award the certificate", "3 answer-key pages included"))
    row_h = (FOOT_TOP - 26 - TOP) / 4
    for i, (key, pdf, head, note) in enumerate(steps):
        y0 = TOP + i * row_h
        _card(sh, (MARGIN, y0, SIZE - MARGIN, y0 + row_h - 18), radius=22)
        sh.badge(MARGIN + 70, y0 + (row_h - 18) / 2, 44, str(i + 1), 46, fill=th.RED_DEEP)
        page = _page(pdf, key, (row_h - 48) / 1.294)
        sh.paste(page, SIZE - MARGIN - 40 - page.width / S, y0 + 15, shadow=5, angle=0)
        sh.text(MARGIN + 140, y0 + (row_h - 18) / 2 - 30, head, 46, th.RED_DEEP, "lm")
        sh.text(MARGIN + 140, y0 + (row_h - 18) / 2 + 30, note, 32, th.NAVY, "lm")
    return sh


# --- 08 close-up ------------------------------------------------------------------------------------------------
def _crop(pdf: Path, key: str, box: tuple[float, float, float, float], width: float) -> Image.Image:
    """A close-up of a real page: `box` in fractions of the page, rendered sharp at `width` design px."""
    import pymupdf as fitz
    from bot.generators.products.train_suite import page_number
    with fitz.open(pdf) as doc:
        page = doc[page_number(key) - 1]
        r = page.rect
        clip = fitz.Rect(r.width * box[0], r.height * box[1], r.width * box[2], r.height * box[3])
        pix = page.get_pixmap(dpi=round(width * S / (clip.width / 72)), clip=clip)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples).convert("RGBA")
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius=22 * S, fill=255)
    img.putalpha(mask)
    ImageDraw.Draw(img).rounded_rectangle((0, 0, img.width - 1, img.height - 1), radius=22 * S, outline=th.GOLD,
                                          width=5 * S)
    return img


def img_closeup(color: Path, bw: Path) -> Sheet:
    sh = _frame("Big, Clear Pages Up Close", "Picture clues kids can read on their own")
    w = SIZE - 2 * MARGIN
    a = _crop(color, "crossword", (0.03, 0.15, 0.97, 0.612), w / 2 - 14)
    b = _crop(color, "bingo-1", (0.05, 0.155, 0.95, 0.52), w / 2 - 14)
    ya = sh.paste(a, MARGIN, TOP + 10, shadow=10)
    yb = sh.paste(b, SIZE / 2 + 14, TOP + 10, shadow=10)
    _pill(sh, (ya[0] + ya[2]) / 2, ya[3] + 40, "Picture crossword (answers filled)", 28)
    _pill(sh, (yb[0] + yb[2]) / 2, yb[3] + 40, "Train bingo cards", 28)
    c = _crop(color, "i-spy", (0.04, 0.34, 0.96, 0.92), w)
    if c.height / S > FOOT_TOP - 26 - (max(ya[3], yb[3]) + 90):
        k = (FOOT_TOP - 26 - (max(ya[3], yb[3]) + 90)) / (c.height / S)
        c = c.resize((round(c.width * k), round(c.height * k)), Image.LANCZOS)
    sh.paste(c, SIZE / 2 - c.width / S / 2, max(ya[3], yb[3]) + 90, shadow=10)
    return sh


# --- 09 guide + answer keys -------------------------------------------------------------------------------------
def img_guide(color: Path, bw: Path) -> Sheet:
    sh = _frame("Guide + Answer Keys", "Clickable contents, a plan for the day, every answer")
    g = sh.center(_page(color, "guide", 600), MARGIN + 320, (TOP + FOOT_TOP) / 2 - 30, shadow=12, angle=-2)
    _pill(sh, MARGIN + 320, g[3] + 6, "Parent & Teacher Guide", 30)
    f = _fan(sh, color, ("answers-1", "answers-2", "answers-3"), 1075, TOP + 40, 470, 70, (-6.0, 0.0, 6.0))
    _pill(sh, 1075, f[3] + 6, "3 answer-key pages", 30)
    return sh


# --- 10 what you get --------------------------------------------------------------------------------------------
def img_files(color: Path, bw: Path) -> Sheet:
    from bot.generators.products import train_suite as ts
    sh = _frame("What You Get", "Instant digital download, no physical item is shipped")
    gap = 26
    cw = (SIZE - 2 * MARGIN - gap) / 2
    ch = (FOOT_TOP - 26 - TOP - 110 - gap) / 2
    for i, (paper, bwv) in enumerate(((tc.PAPERS[0], False), (tc.PAPERS[1], False), (tc.PAPERS[0], True),
                                      (tc.PAPERS[1], True))):
        x0 = MARGIN + (i % 2) * (cw + gap)
        y0 = TOP + (i // 2) * (ch + gap)
        _card(sh, (x0, y0, x0 + cw, y0 + ch), radius=22)
        page = _page(bw if bwv else color, "cover-color-me" if bwv else "cover", (ch - 50) / 1.294)
        sh.paste(page, x0 + 26, y0 + 25, shadow=5)
        tx = x0 + 26 + page.width / S + 30
        sh.text(tx, y0 + 60, "PDF", 34, th.GOLD_DEEP, "la")
        label = "Black & White" if bwv else "Color"
        px = 46
        while sh.width(label, px) > x0 + cw - 24 - tx:
            px -= 2
        sh.text(tx, y0 + 110, label, px, th.RED_DEEP, "la")
        sh.text(tx, y0 + 175, paper.label, 40, th.NAVY, "la")
        sh.text(tx, y0 + 235, f"{tc.PAGE_COUNT} pages", 34, th.NAVY, "la")
        assert ts.print_name(paper, bwv) in ts.BUYER_FILES
    _pill(sh, SIZE / 2, FOOT_TOP - 80, "4 PDFs  ·  print at home or school  ·  K-3", 36)
    return sh


IMAGES = (("02_Whats_Inside", img_inside), ("03_Color_And_Black_White", img_versions),
          ("04_Two_Levels", img_levels), ("05_Coloring_And_Posters", img_coloring), ("06_Games_And_Crafts", img_games),
          ("07_How_It_Works", img_steps), ("08_Close_Up", img_closeup), ("09_Guide_And_Answer_Keys", img_guide),
          ("10_What_You_Get", img_files))
VIDEO_IMAGES = (1, 2, 3, 4, 5, 6, 9)
VIDEO_BACKGROUND = "80161E"


def build_listing_video(folder: Path, config) -> Path:
    from bot.video import ShotSource, build_video
    layout = ProductFolder(folder)
    by_number = {int(p.name[:2]): p for p in layout.listing_images()}
    missing = [n for n in VIDEO_IMAGES if n not in by_number]
    if missing:
        raise ValueError(f"Listing images missing for the video: {missing}")
    return build_video([ShotSource(by_number[n]) for n in VIDEO_IMAGES], layout.video, config.video,
                       background=VIDEO_BACKGROUND)



def build_gallery(folder: Path, only: tuple[str, ...] = ()) -> dict[str, dict]:
    """Render the images into 02 Listing Images (3000 px) with a 300 px copy in _work/gallery; every image must pass
    the Quality Gate. Returns {name: gate numbers}."""
    from bot.generators.products import train_suite as ts
    from bot.images.render import gate_measure, quality_gate
    layout = ProductFolder(folder)
    color = layout.sample_dir / ts.print_name(tc.PAPERS[0], False, True)
    bw = layout.blank_dir / ts.print_name(tc.PAPERS[0], True, False)
    for pdf in (color, bw):
        if not pdf.is_file():
            raise FileNotFoundError(f"Build the PDFs first: {pdf}")
    work = folder / "_work" / "gallery"
    work.mkdir(parents=True, exist_ok=True)
    layout.images_dir.mkdir(parents=True, exist_ok=True)
    results, problems = {}, []
    for name, build in IMAGES:
        if only and not any(name.startswith(o) for o in only):
            continue
        sh = build(color, bw)
        out = layout.images_dir / f"{name}.png"
        sh.img.convert("RGB").save(out)
        gate = {"top": TOP - 20, "bottom": FOOT_TOP, "keys": sh.keys,
                "product": [(max(MARGIN, b[0]), b[1], min(SIZE - MARGIN, b[2]), b[3]) for b in sh.boxes]}
        results[name] = gate_measure(out, gate)
        problems += [f"{name}: {p}" for p in quality_gate(out, gate)]
        Image.open(out).resize((300, 300), Image.LANCZOS).save(work / f"{name}_300.png")
        log.info("%s %s", name, results[name])
    if problems:
        raise ValueError("Listing images Quality Gate:\n" + "\n".join(problems))
    return results


def main(argv: list[str] | None = None) -> int:
    import argparse
    parser = argparse.ArgumentParser(description="Christmas Train Activity Book: listing images 02-03")
    parser.add_argument("folder", type=Path)
    parser.add_argument("--only", nargs="*", default=(), help="image name prefixes, e.g. 02")
    parser.add_argument("--video", action="store_true")
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    for name, m in build_gallery(args.folder, tuple(args.only)).items():
        print(name, round(m["product_share"], 2), round(m["largest_empty"], 2), m["smallest_key_text"])
    if args.video:
        from bot.config import load_config
        print(build_listing_video(args.folder, load_config()))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
