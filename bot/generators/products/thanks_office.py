"""Thank You Suite: the editable files, drawn from the same faces as the print PDFs.

* Google Slides (.pptx, converted to Slides on upload): one deck per paper size; each slide is one print
  sheet with every card at its exact size and crop marks. Every word is its own text box.
* Word (.docx): one file per card size, with the free fonts embedded (Playfair excepted, see embed_fonts) (Google Docs allows one page size per document), the three styles
  one after another. Text flows as centered paragraphs at the model's positions; art and frames are
  pictures placed behind the text at fixed page positions.
Fonts are named by their Google Fonts family, so Google Slides and Google Docs use them directly.
"""
from __future__ import annotations

from bot.config import brand_name

import copy
import io
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Emu, Inches, Pt, RGBColor
from pptx import Presentation
from pptx.dml.color import RGBColor as PptColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.util import Emu as PEmu
from pptx.util import Inches as PInches
from pptx.util import Pt as PPt

from bot.generators.pdf_gen import FONTS_DIR
from bot.generators.products import thanks_design as d
from bot.generators.products.thanks_content import FONTS, ITEMS, STYLES, Words

EMU_IN = 914400


class PngArt:
    """PNG files for art and frames (rendered by the browser), keyed by what they show."""

    def __init__(self, browser, folder: Path, svg_for):
        self.browser, self.folder, self.svg_for = browser, folder, svg_for
        self.folder.mkdir(parents=True, exist_ok=True)
        self.cache: dict[tuple, Path] = {}

    def _shot(self, key: tuple, html: str, w_in: float, h_in: float) -> Path:
        if key in self.cache:
            return self.cache[key]
        path = self.folder / ("art_" + "_".join(str(k).replace(".", "p") for k in key if k is not None) + ".png")
        page = self.browser.new_page(viewport={"width": max(1, round(w_in * 96)), "height": max(1, round(h_in * 96))},
                                     device_scale_factor=4)
        try:
            page.set_content(f"<html><body style='margin:0;background:transparent'>{html}</body></html>")
            page.screenshot(path=str(path), omit_background=True, full_page=False)
        finally:
            page.close()
        self.cache[key] = path
        return path

    def art(self, el: d.Art, w_in: float, h_in: float) -> Path:
        html = (f"<div style='width:{w_in}in;height:{h_in}in'>"
                f"{self.svg_for(el.name, el.color, el.color2).replace('<svg ', '<svg width=\"100%\" height=\"100%\" ')}</div>")
        return self._shot(("a", el.name, el.color, el.color2, round(w_in, 3)), html, w_in, h_in)

    def frame(self, fr: d.Frame | None, w_in: float, h_in: float, bg: str = "FFFFFF") -> Path:
        """The card's background color and frame (either may be absent) as one picture."""
        if fr is None:
            html = f"<div style='width:{w_in}in;height:{h_in}in;background:#{bg}'></div>"
            return self._shot(("bg", bg, w_in, h_in), html, w_in, h_in)
        inner = ""
        if fr.double:
            inner = (f"<div style='position:absolute;left:{fr.inset + 0.05}in;top:{fr.inset + 0.05}in;"
                     f"right:{fr.inset + 0.05}in;bottom:{fr.inset + 0.05}in;border:{fr.weight * 0.6}pt solid #{fr.color}'></div>")
        html = (f"<div style='position:relative;width:{w_in}in;height:{h_in}in;background:#{bg}'>"
                f"<div style='position:absolute;left:{fr.inset}in;top:{fr.inset}in;right:{fr.inset}in;bottom:{fr.inset}in;"
                f"border:{fr.weight}pt solid #{fr.color}'></div>{inner}</div>")
        return self._shot(("f", fr.inset, fr.color, fr.double, bg, w_in, h_in), html, w_in, h_in)


def family(font: str) -> str:
    return FONTS[font][0]


# --- Google Slides (.pptx) ---------------------------------------------------------------------------

def _ppt_text(slide, t: d.Text, x: float, y: float, w: float, h: float, rotate: bool) -> None:
    pad = 0.06                                     # a little room so a longer edit does not jump lines at once
    box = slide.shapes.add_textbox(PInches(x - pad), PInches(y), PInches(w + 2 * pad), PInches(max(h, 0.05)))
    box.name = t.role
    if rotate:
        box.rotation = 180
    tf = box.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.word_wrap = True
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    for i, line in enumerate(t.lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.CENTER
        p.line_spacing = PPt(t.size * t.leading)
        run = p.add_run()
        run.text = line
        f = run.font
        f.name = family(t.font)
        f.size = PPt(t.size)
        f.italic = t.variant == "italic"
        f.color.rgb = PptColor.from_string(t.color)
        if t.tracking:
            run._r.get_or_add_rPr().set("spc", str(int(t.tracking * t.size * 100)))


def _ppt_rect(slide, x, y, w, h, fill: str | None, line: str | None = None, weight: float = 0.75, name: str = ""):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, PInches(x), PInches(y), PInches(w), PInches(h))
    shape.name = name or "shape"
    shape.shadow.inherit = False
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = PptColor.from_string(fill)
    else:
        shape.fill.background()
    if line:
        shape.line.color.rgb = PptColor.from_string(line)
        shape.line.width = PPt(weight)
    else:
        shape.line.fill.background()
    return shape


def _ppt_face(slide, face: d.Face, ox: float, oy: float, rotate: bool, pngs: PngArt) -> None:
    if face.style.bg.upper() != "FFFFFF":
        _ppt_rect(slide, ox, oy, face.w, face.h, face.style.bg, name="card background")
    if face.frame:
        fr = face.frame
        _ppt_rect(slide, ox + fr.inset, oy + fr.inset, face.w - 2 * fr.inset, face.h - 2 * fr.inset, None, fr.color,
                  fr.weight, name="frame")
        if fr.double:
            i = fr.inset + 0.05
            _ppt_rect(slide, ox + i, oy + i, face.w - 2 * i, face.h - 2 * i, None, fr.color, fr.weight * 0.6,
                      name="frame")
    for p in face.placed:
        q = d.rotated(p, face) if rotate else p
        x, y = ox + q.x, oy + q.y
        e = p.el
        if isinstance(e, d.Text):
            _ppt_text(slide, e, x, y, q.w, q.h, rotate)
        elif isinstance(e, d.Art):
            pic = slide.shapes.add_picture(str(pngs.art(e, p.w, p.h)), PInches(x), PInches(y), PInches(q.w),
                                           PInches(q.h))
            pic.name = e.name
            if rotate:
                pic.rotation = 180
            if e.label:
                _ppt_text(slide, e.label, x, y, q.w, q.h * 0.9 if not rotate else q.h * 0.9, rotate)
        else:
            weight_in = e.weight / d.PT
            if e.double:
                _ppt_rect(slide, x, y, q.w, weight_in, e.color, name="line")
                _ppt_rect(slide, x, y + weight_in * 3, q.w, weight_in, e.color, name="line")
            else:
                _ppt_rect(slide, x, y, q.w, max(weight_in, 0.006), e.color, name="write-in line" if e.write_in else "line")


def _ppt_note(slide, text: str, x: float, y: float, w: float, size: float = 9, color: str = "6B635C",
              font: str = "jost", bold_font: str | None = None) -> None:
    box = slide.shapes.add_textbox(PInches(x), PInches(y), PInches(w), PInches(size * 1.5 / 72))
    tf = box.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = text
    run.font.name = family(font)
    run.font.size = PPt(size)
    run.font.color.rgb = PptColor.from_string(color)


def write_slides(path: Path, words: Words, paper: d.PaperSpec, pngs: PngArt, caption_room) -> int:
    prs = Presentation()
    prs.slide_width, prs.slide_height = PInches(paper.w), PInches(paper.h)
    blank = prs.slide_layouts[6]
    # Slide 1: how to use this deck
    s = prs.slides.add_slide(blank)
    _ppt_note(s, "WEDDING THANK YOU SUITE  ·  " + paper.label.upper(), 0.75, 1.0, paper.w - 1.5, 10, "9C7B57")
    title = s.shapes.add_textbox(PInches(0.75), PInches(1.35), PInches(paper.w - 1.5), PInches(0.9))
    tf = title.text_frame
    tf.word_wrap = True
    run = tf.paragraphs[0].add_run()
    run.text = "Edit your cards here"
    tf.paragraphs[0].alignment = PP_ALIGN.CENTER
    run.font.name, run.font.size, run.font.italic = family("cormorant"), PPt(40), True
    run.font.color.rgb = PptColor.from_string("2B2622")
    steps = ("1.  Click File > Make a copy (if you have not yet). The copy is yours to edit.",
             "2.  Scroll to your style: slides 2-9 Modern Minimalist, 10-17 Old Money Elegance, 18-25 Soft Botanical.",
             "3.  Click any text to change it. On a sheet with several cards, change each card.",
             "4.  Delete the slides you do not need (right-click > Delete).",
             "5.  File > Download > PDF Document, then print at Actual size (100%) on cardstock.",
             "6.  Cut along the crop marks; dashed marks are fold lines.")
    box = s.shapes.add_textbox(PInches(1.0), PInches(2.6), PInches(paper.w - 2.0), PInches(4.5))
    tf = box.text_frame
    tf.word_wrap = True
    for i, line in enumerate(steps):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_after = PPt(10)
        r = p.add_run()
        r.text = line
        r.font.name, r.font.size = family("jost"), PPt(13)
        r.font.color.rgb = PptColor.from_string("3D3631")
    _ppt_note(s, "Fonts used: Pinyon Script, Jost, Cormorant Garamond and Playfair Display (free Google Fonts, "
                 "built into Google Slides).", 1.0, paper.h - 2.0, paper.w - 2.0, 11, "6B635C")
    for sh in d.all_sheets(words, paper):
        slide = prs.slides.add_slide(blank)
        for slot in sh.slots:
            _ppt_face(slide, slot.face, slot.x, slot.y, slot.rotate, pngs)
        for m in d.crop_marks(sh):
            line = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, PInches(m.x1), PInches(m.y1), PInches(m.x2),
                                              PInches(m.y2))
            line.name = "fold mark" if m.dashed else "crop mark"
            line.line.color.rgb = PptColor.from_string("3A3A3A")
            line.line.width = PPt(0.45)
            if m.dashed:
                line.line.dash_style = MSO_LINE_DASH_STYLE.DASH
        room = caption_room(sh)
        if room:
            _ppt_note(slide, f"Style {sh.style.number} · {sh.style.name}  ·  {sh.title}  ·  {sh.per_sheet} per sheet  ·  "
                             f"Print at 100%", 0.6, sh.h - (room + 0.16) / 2, sh.w - 1.2, 9)
    prs.save(path)
    return len(prs.slides)


# --- Word (.docx) ------------------------------------------------------------------------------------

def _pt_twips(pt: float) -> int:
    return int(round(pt * 20))


def _anchor_picture(run, png: Path, x: float, y: float, w: float, h: float, pic_id: int) -> None:
    """Turn the run's picture into one placed behind the text at (x, y) inches from the page corner."""
    run.add_picture(str(png), width=Inches(w), height=Inches(h))
    inline = run._r.find(".//" + qn("wp:inline"))
    graphic = copy.deepcopy(inline.find(qn("a:graphic")))
    anchor = OxmlElement("wp:anchor")
    for k, v in (("distT", "0"), ("distB", "0"), ("distL", "0"), ("distR", "0"), ("simplePos", "0"),
                 ("relativeHeight", str(1000 + pic_id)), ("behindDoc", "1"), ("locked", "1"), ("layoutInCell", "1"),
                 ("allowOverlap", "1")):
        anchor.set(k, v)
    simple = OxmlElement("wp:simplePos")
    simple.set("x", "0")
    simple.set("y", "0")
    anchor.append(simple)
    for tag, rel, val in (("wp:positionH", "page", x), ("wp:positionV", "page", y)):
        pos = OxmlElement(tag)
        pos.set("relativeFrom", rel)
        off = OxmlElement("wp:posOffset")
        off.text = str(int(val * EMU_IN))
        pos.append(off)
        anchor.append(pos)
    extent = OxmlElement("wp:extent")
    extent.set("cx", str(int(w * EMU_IN)))
    extent.set("cy", str(int(h * EMU_IN)))
    anchor.append(extent)
    eff = OxmlElement("wp:effectExtent")
    for k in ("l", "t", "r", "b"):
        eff.set(k, "0")
    anchor.append(eff)
    anchor.append(OxmlElement("wp:wrapNone"))
    doc_pr = OxmlElement("wp:docPr")
    doc_pr.set("id", str(pic_id))
    doc_pr.set("name", f"Art {pic_id}")
    anchor.append(doc_pr)
    anchor.append(OxmlElement("wp:cNvGraphicFramePr"))
    anchor.append(graphic)
    inline.getparent().replace(inline, anchor)


def _para_spacing(p, before_in: float, line_pt: float | None) -> None:
    fmt = p.paragraph_format
    fmt.space_before = Pt(max(0.0, before_in * 72))
    fmt.space_after = Pt(0)
    if line_pt is not None:
        fmt.line_spacing_rule = WD_LINE_SPACING.EXACTLY
        fmt.line_spacing = Pt(line_pt)


def _docx_face(doc, face: d.Face, page_w: float, oy: float, first: bool, pngs: PngArt, ids: list[int],
               break_before: bool) -> None:
    """Flow one face (top at `oy` on the page) as centered paragraphs; art and frames go behind the text."""
    cursor = 0.0
    paras = []
    anchors = []
    if face.frame or face.style.bg.upper() != "FFFFFF":
        anchors.append((pngs.frame(face.frame, face.w, face.h, face.style.bg), (page_w - face.w) / 2, oy, face.w,
                        face.h))
    for p in face.placed:
        e = p.el
        x = (page_w - face.w) / 2 + p.x
        if isinstance(e, d.Art):
            anchors.append((pngs.art(e, p.w, p.h), x, oy + p.y, p.w, p.h))
            if e.label:
                paras.append((e.label, p, p.y + p.h * 0.45))
        else:
            paras.append((e, p, p.y + p.h / 2))
    out = []
    for e, p, centre in sorted(paras, key=lambda t: t[2]):
        if isinstance(e, d.Text):
            line = e.size * max(e.leading, d.NATURAL[e.font])
            h = len(e.lines) * line / 72
        else:
            line, h = 2.0, 2.0 / 72
        top = centre - h / 2
        before = top - cursor
        para = doc.add_paragraph()
        if break_before and not out:
            para.paragraph_format.page_break_before = True
        _para_spacing(para, before + (oy if not out else 0), line)
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        indent = (page_w - p.w) / 2
        para.paragraph_format.left_indent = Inches(max(0.0, indent - 0.08))
        para.paragraph_format.right_indent = Inches(max(0.0, indent - 0.08))
        if isinstance(e, d.Text):
            for i, text in enumerate(e.lines):
                run = para.add_run(text)
                if i < len(e.lines) - 1:
                    run.add_break()
                f = run.font
                f.name = family(e.font)
                run._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:hAnsi"), family(e.font))
                f.size = Pt(e.size)
                f.italic = e.variant == "italic"
                f.color.rgb = RGBColor.from_string(e.color)
                if e.tracking:
                    spacing = OxmlElement("w:spacing")
                    spacing.set(qn("w:val"), str(_pt_twips(e.tracking * e.size)))
                    run._r.get_or_add_rPr().append(spacing)
        else:                                       # a rule: a paragraph with a bottom border
            p_pr = para._p.get_or_add_pPr()
            bdr = OxmlElement("w:pBdr")
            bottom = OxmlElement("w:bottom")
            bottom.set(qn("w:val"), "double" if e.double else "single")
            bottom.set(qn("w:sz"), str(max(2, int(e.weight * 8))))
            bottom.set(qn("w:space"), "0")
            bottom.set(qn("w:color"), e.color)
            bdr.append(bottom)
            p_pr.append(bdr)
        cursor = top + h
        out.append(para)
    if not out:                                     # a face with art only still needs a paragraph to anchor to
        para = doc.add_paragraph()
        if break_before:
            para.paragraph_format.page_break_before = True
        _para_spacing(para, oy, 2)
        out.append(para)
    for png, x, y, w, h in anchors:
        ids[0] += 1
        _anchor_picture(out[0].add_run(), png, x, y, w, h, ids[0])


DOCX_PAGES = {"menu": ("menu-front", "menu-back"), "card57": ("card57",), "note46": ("note46",),
              "a2": ("a2-outside", "a2-inside-page"), "place": ("place-1",), "sign": ("sign",)}


def docx_name(item_key: str) -> str:
    item = next(i for i in ITEMS if i.key == item_key)
    size = item.size.split(",")[-1].strip().replace(" in folded", "").replace(" in", "").replace(" x ", "x")
    return f"Thank-You-Suite-{item.name.replace(' + ', '-').replace(' ', '-')}-{size}.docx".replace("--", "-")


def write_word(folder: Path, words: Words, pngs: PngArt) -> list[Path]:
    """One .docx per card size; each style's pages one after another. Returns the paths."""
    folder.mkdir(parents=True, exist_ok=True)
    paths = []
    for item in ITEMS:
        doc = Document()
        doc.core_properties.title = f"Wedding Thank You Suite: {item.name}"
        doc.core_properties.author = brand_name()
        normal = doc.styles["Normal"]
        normal.font.size = Pt(10)
        normal.paragraph_format.space_after = Pt(0)
        sec = doc.sections[0]
        flat_h = {"a2": 8.5, "place": 4.0}.get(item.key, item.face_h)
        sec.page_width, sec.page_height = Inches(item.face_w), Inches(flat_h)
        sec.left_margin = sec.right_margin = sec.top_margin = sec.bottom_margin = Emu(0)
        sec.header_distance = sec.footer_distance = Emu(0)
        ids = [0]
        first = True
        for style in STYLES:
            f = d.faces(style, words)
            if item.key == "menu":
                pages = [[(f["menu-front"], 0.0)], [(f["menu-back"], 0.0)]]
            elif item.key == "a2":
                pages = [[(f["a2-front"], 4.25)], [(f["a2-inside"], 4.25)]]     # bottom halves; tops stay free
            elif item.key == "place":
                pages = [[(f["place-1"], 2.0)]]
            else:
                pages = [[(f[item.key], 0.0)]]
            for page in pages:
                for face, oy in page:
                    _docx_face(doc, face, item.face_w, oy, first, pngs, ids, break_before=not first)
                    first = False
        # The empty first paragraph python-docx starts with would add a line: remove it
        body = doc.element.body
        first_p = body.find(qn("w:p"))
        if first_p is not None and not first_p.xpath(".//w:t") and not first_p.xpath(".//wp:anchor"):
            body.remove(first_p)
        path = folder / docx_name(item.key)
        doc.save(path)
        embed_fonts(path, FONTS_DIR)
        paths.append(path)
    return paths


def docx_page_count() -> dict[str, int]:
    return {"menu": 2 * len(STYLES), "a2": 2 * len(STYLES)} | {k: len(STYLES) for k in ("card57", "note46", "place", "sign")}


# --- Fonts embedded in the Word files -----------------------------------------------------------------
# Word can carry TrueType fonts inside a .docx (obfuscated .odttf parts, ECMA-376 / [MS-ODTTF]): buyers
# using Word see the script without installing anything. Only fonts whose files keep their own family
# name are embedded (OFL allows it); Playfair Display is not (our files are a renamed derivative because of
# its Reserved Font Name), Word users install it free and Google Docs has it built in.
FONT_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/font"
ODTTF_TYPE = "application/vnd.openxmlformats-officedocument.obfuscatedFont"
EMBEDDED_FONTS = {
    "Pinyon Script": {"Regular": "PinyonScript-Regular.ttf"},
    "Jost": {"Regular": "Jost-Regular.ttf"},
    "Cormorant Garamond": {"Regular": "CormorantGaramond-Medium.ttf", "Italic": "CormorantGaramond-MediumItalic.ttf"},
}


def obfuscate(font: bytes, guid: str) -> bytes:
    """[MS-ODTTF]: XOR the first 32 bytes with the GUID's bytes in reverse order."""
    hexdigits = guid.strip("{}").replace("-", "")
    key = bytes(int(hexdigits[i:i + 2], 16) for i in range(30, -1, -2))
    head = bytes(b ^ key[i % 16] for i, b in enumerate(font[:32]))
    return head + font[32:]


def font_bytes(path: Path, family: str, style: str) -> bytes:
    """The font with its family name set to what the Word file asks for (e.g. "Jost", not "Jost Regular"),
    so Word and LibreOffice match it. Allowed by the OFL for fonts without a Reserved Font Name."""
    import io as _io

    from fontTools.ttLib import TTFont
    font = TTFont(path)
    names = font["name"]
    full = family if style == "Regular" else f"{family} {style}"
    for record in list(names.names):
        if record.nameID in (16, 17, 21, 22):
            names.removeNames(nameID=record.nameID)
    for name_id, value in ((1, family), (2, style), (4, full), (6, full.replace(" ", "") + ("" if "-" in full else ""))):
        names.setName(value, name_id, 3, 1, 0x409)
        names.setName(value, name_id, 1, 0, 0)
    font["OS/2"].fsSelection = (font["OS/2"].fsSelection & ~0b1100001) | (0b1 if style == "Italic" else 0b1000000)
    font["head"].macStyle = 0b10 if style == "Italic" else 0
    font["OS/2"].usWeightClass = 400                 # the files are the "Regular" of their family here
    if "STAT" in font:                               # variable-font metadata: LibreOffice rejects it in static files
        del font["STAT"]
    out = _io.BytesIO()
    font.save(out)
    return out.getvalue()


def embed_fonts(docx: Path, fonts_dir: Path, families: dict[str, dict[str, str]] = EMBEDDED_FONTS) -> None:
    """Add the fonts to a saved .docx (font table, relationships, content type, settings)."""
    import re
    import uuid
    import zipfile

    with zipfile.ZipFile(docx) as z:
        parts = {name: z.read(name) for name in z.namelist()}
    table = parts["word/fontTable.xml"].decode("utf-8")
    rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    n = 0
    for family, styles in families.items():
        embeds = []
        for style, file in styles.items():
            n += 1
            guid = "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, f"listing-bot/{family}/{style}")).upper() + "}"
            parts[f"word/fonts/font{n}.odttf"] = obfuscate(font_bytes(fonts_dir / file, family, style), guid)
            rels.append(f'<Relationship Id="rIdF{n}" Type="{FONT_REL}" Target="fonts/font{n}.odttf"/>')
            embeds.append(f'<w:embed{style} r:id="rIdF{n}" w:fontKey="{guid}"/>')
        entry = f'<w:font w:name="{family}">{"".join(embeds)}</w:font>'
        existing = re.search(rf'<w:font w:name="{re.escape(family)}"\s*(/>|>.*?</w:font>)', table, flags=re.S)
        table = table.replace(existing.group(0), entry) if existing else table.replace("</w:fonts>", entry + "</w:fonts>")
    if 'xmlns:r=' not in table.split(">", 2)[1]:
        table = table.replace("<w:fonts ", '<w:fonts xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" ', 1)
    parts["word/fontTable.xml"] = table.encode("utf-8")
    parts["word/_rels/fontTable.xml.rels"] = ("".join(rels) + "</Relationships>").encode("utf-8")
    types = parts["[Content_Types].xml"].decode("utf-8")
    if 'Extension="odttf"' not in types:
        types = types.replace("</Types>", f'<Default Extension="odttf" ContentType="{ODTTF_TYPE}"/></Types>')
    parts["[Content_Types].xml"] = types.encode("utf-8")
    settings = parts["word/settings.xml"].decode("utf-8")
    if "embedTrueTypeFonts" not in settings:
        settings = re.sub(r"(<w:settings[^>]*>)", r"\1<w:embedTrueTypeFonts/>", settings, count=1)
    parts["word/settings.xml"] = settings.encode("utf-8")
    tmp = docx.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in parts.items():
            z.writestr(name, data)
    tmp.replace(docx)
