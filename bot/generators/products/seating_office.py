"""Seating Chart Suite: Google Slides decks (.pptx, converted to Google Slides on upload).

Each slide is one page of the seating_design model at its exact size: the cream paper as the slide
background, frames as shapes (the arch as a closed freeform), crop marks as lines, the owner's florals as
pictures and every text block as its own editable text box (one paragraph per line, exact line spacing).
Fonts are named by their Google Fonts family, so Google Slides shows them directly.
"""
from __future__ import annotations

import math
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Emu, Inches, Pt

from bot.generators.products import seating_content as sc
from bot.generators.products import seating_design as sd

EMU_IN = 914400
TEXT_PAD = 0.05                    # in on each side, so a slightly longer edit does not wrap at once
ARC_STEPS = 64
ALIGN = {"center": PP_ALIGN.CENTER, "left": PP_ALIGN.LEFT, "right": PP_ALIGN.RIGHT}
# Natural line height of each font ((ascender - descender + line gap) / em, hhea). Google Slides turns
# spacing into a multiple of this height, even exact point spacing (measured: 1.2 exact drew 1.2 x 1.211),
# so the decks give spacing as a percentage: leading / natural lands exactly on the print PDF's leading.
NATURAL = {"serif": 1.211, "script": 1.248}


def _rgb(hex_: str) -> RGBColor:
    return RGBColor.from_string(hex_.upper())


def _line(shape, color: str, weight_pt: float, dash: bool = False) -> None:
    shape.line.color.rgb = _rgb(color)
    shape.line.width = Pt(weight_pt)
    if dash:
        shape.line.dash_style = MSO_LINE_DASH_STYLE.DASH


def _frame(slide, f: sd.Frame) -> None:
    for inset, weight, color in ((0.0, f.weight, f.color), (f.gap, f.inner, f.inner_color)):
        x, y, w, h = f.x + inset, f.y + inset, f.w - 2 * inset, f.h - 2 * inset
        if f.shape == "rect":
            shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        else:                                       # straight sides + a half circle on top, closed at the bottom
            r = w / 2
            pts = [(x, y + h), (x, y + r)]
            pts += [(x + r - r * math.cos(math.pi * i / ARC_STEPS), y + r - r * math.sin(math.pi * i / ARC_STEPS))
                    for i in range(1, ARC_STEPS)]
            pts += [(x + w, y + r), (x + w, y + h)]
            builder = slide.shapes.build_freeform(Inches(pts[0][0]), Inches(pts[0][1]), scale=1.0)
            builder.add_line_segments([(Inches(px), Inches(py)) for px, py in pts[1:]], close=True)
            shape = builder.convert_to_shape()
        shape.name = "frame"
        shape.shadow.inherit = False
        shape.fill.background()
        _line(shape, color, weight)


def _box(t: sd.Text, page_w: float) -> tuple[float, float]:
    """(x, w) of the text box. Centered one-line texts (headlines, names, table numbers) get extra room on
    both sides, so a font that renders a little wider in Google Slides never wraps them."""
    if t.align == "center" and len(t.lines) == 1:
        extra = min(t.w * 0.25, t.x - 0.1, page_w - (t.x + t.w) - 0.1)
        if extra > TEXT_PAD:
            return t.x - extra, t.w + 2 * extra
    return t.x - TEXT_PAD, t.w + 2 * TEXT_PAD


def _text(slide, t: sd.Text, page_w: float) -> None:
    x, w = _box(t, page_w)
    box = slide.shapes.add_textbox(Inches(x), Inches(t.y), Inches(w), Inches(t.h))
    box.name = t.role
    if t.rotate:
        box.rotation = 180
    tf = box.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = MSO_ANCHOR.TOP
    family = sc.FONTS[t.font][0]
    for i, line in enumerate(t.lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = ALIGN[t.align]
        p.line_spacing = round(t.leading / NATURAL[t.font], 4)
        p.space_before = p.space_after = Pt(0)
        run = p.add_run()
        run.text = line.upper() if t.caps else line
        f = run.font
        f.name = family
        f.size = Pt(t.size)
        f.bold = t.variant == "bold"
        f.italic = t.variant == "italic"
        f.color.rgb = _rgb(t.color)
        if t.tracking:
            run._r.get_or_add_rPr().set("spc", str(int(round(t.tracking * t.size * 100))))


def _slide(prs, page: sd.Chart, art: dict[str, Path]) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[6])            # blank
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = _rgb(sc.PAPER)
    for f in page.frames:
        _frame(slide, f)
    for ln in page.lines:
        c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(ln.x1), Inches(ln.y1), Inches(ln.x2), Inches(ln.y2))
        c.name = "mark"
        _line(c, ln.color, ln.weight, ln.dash)
    for a in page.art:
        pic = slide.shapes.add_picture(str(art[a.name]), Inches(a.x), Inches(a.y), Inches(a.w), Inches(a.h))
        pic.name = f"florals ({a.name})"
    for t in page.texts:
        _text(slide, t, page.w)


def write_deck(path: Path, pages: list[sd.Chart], art: dict[str, Path]) -> int:
    """One deck: every page the same size (Google Slides has one page size per deck). Returns the slide count."""
    sizes = {(round(p.w, 4), round(p.h, 4)) for p in pages}
    if len(sizes) != 1:
        raise ValueError(f"{path.name}: one page size per deck, got {sorted(sizes)}")
    w, h = sizes.pop()
    prs = Presentation()
    prs.slide_width, prs.slide_height = Emu(round(w * EMU_IN)), Emu(round(h * EMU_IN))
    for page in pages:
        _slide(prs, page, art)
    path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(path)
    return len(pages)
