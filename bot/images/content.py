"""What a product tells the listing-image system: which real renders to take
from its files, and the verified facts and wording to show.

Products fill these dataclasses; the layout templates stay product-agnostic.
Every fact here must come from the generated file (numbers are built from
the same constants that build the workbook), so images never invent features.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from bot.generators.xlsx_gen import Variant

MAX_HEADLINE_WORDS = 8


@dataclass(frozen=True)
class RenderTarget:
    """A real render of one sheet (or part of it), made with LibreOffice."""

    name: str
    variant: Variant | str            # Sample / Blank, or a SourceFiles.previews key
    marker: str                       # text that appears only on that sheet
    width_px: int = 3000
    crop_from: str | None = None      # top edge: just above this heading
    crop_above: str | None = None     # bottom edge: just above this heading
    crop_x_from: str | None = None    # left edge: just left of this heading
    crop_x_until: str | None = None   # right edge: just right of this text (first occurrence)
    x_until_pad_pt: float = 6         # space kept right of crop_x_until (e.g. the rest of its column)
    crop_until: str | None = None     # bottom edge: just below the last occurrence of this text
    until_pad_pt: float = 6           # space kept below crop_until (to the row's bottom border)
    from_gap_pt: float = 8            # space kept above crop_from (3 = start inside a table header)
    aspect: float | None = None       # viewport: keep the top of the crop at this width/height
    trim: bool = True                 # remove white margins (keep them for whole printed pages)
    box: tuple[float, float, float, float] | None = None   # sub-area (x0, y0, x1, y1) as page fractions
    anchors: tuple[str, ...] = ()     # texts whose positions callouts can point at
    clean_edges: bool = False         # move top/bottom edges into line gaps (never cut a text line)
    pad_pt: float | None = None       # fit the crop to its content plus this padding (documents)
    pad_bottom_pt: float | None = None  # padding below the content (default: pad_pt)


@dataclass(frozen=True)
class Shot:
    """A labelled preview of one render."""

    render: str
    title: str
    caption: str = ""
    color: str | None = None          # label color (e.g. a color theme's own color); None = brand


@dataclass(frozen=True)
class Feature:
    icon: str                         # name of an icon macro in partials/icons.html
    title: str
    text: str = ""


@dataclass(frozen=True)
class Callout:
    anchor: str                       # an anchor text of the zoom render
    text: str
    dx: float | None = None           # marker distance right of the anchor (fraction); None = default
    dy: float = 0.0                   # with dx: marker distance below the anchor's middle (fraction)
    from_left: bool = False           # with dx: measure dx from the anchor's left edge (same spot in every cell)


@dataclass(frozen=True)
class VideoDetail:
    """A close-up video shot from a real render."""

    render: str
    motion: str                        # "pan" or "zoom"
    focus: tuple[float, float] = (0.5, 0.5)


SCREEN, PAPER = "screen", "paper"


@dataclass(frozen=True)
class ListingContent:
    title: str                        # main keyword title, e.g. "Monthly Budget Spreadsheet"
    format_kicker: str                # e.g. "Excel & Google Sheets Template"
    renders: tuple[RenderTarget, ...]
    hero_render: str                  # the main screen (thumbnail laptop)
    highlights: tuple[str, ...]       # 2-3 short verified highlights for the thumbnail
    included: tuple[Shot, ...]
    included_note: str
    features_render: str              # tablet screen on "why you'll love it"
    features: tuple[Feature, ...]
    scene_headline: str
    scene_laptop_render: str
    scene_phone_render: str
    steps: tuple[Feature, ...]        # exactly 3
    steps_preview_render: str
    zoom_headline: str
    zoom_render: str
    callouts: tuple[Callout, ...]
    compare_headline: str
    sample_render: str
    blank_render: str
    details_headline: str
    details: tuple[Shot, ...]
    compat_headline: str
    apps: tuple[str, ...]
    compat_note: str
    device_renders: tuple[str, str, str]   # laptop, tablet, phone
    edit_headline: str
    editable: tuple[str, ...]
    edit_flow: tuple[str, ...]
    edit_render: str
    edit_render_note: str
    video_details: tuple[VideoDetail, VideoDetail]
    # How the product is shown: on devices (screen) or as printed pages (paper)
    mockup: str = SCREEN
    # Small kicker lines above headlines (defaults suit spreadsheets)
    zoom_kicker: str = "Live dashboard"
    compare_kicker: str = "Two versions in every download"
    sample_caption: str = "Filled with a realistic example year"
    blank_caption: str = "Clean and ready for your own numbers"
    details_kicker: str = "Built-in planners"
    compat_kicker: str = "Use it your way"
    edit_kicker: str = "Fully editable"
    edit_flow_icons: tuple[str, str, str] = ("link", "copy", "edit")
    # Icons that depend on the product type (spreadsheet defaults)
    app_icon: str = "sheet"           # next to each app name on the compatibility image
    edit_note_icon: str | None = None  # None = the input-cell color swatch (spreadsheets only)

    def render_names(self) -> set[str]:
        return {r.name for r in self.renders}


# --- Designed listings: each product has its own look, layouts, order and headlines -------------
# (CLAUDE.md Rule 3 "Unique Listing Identity"). Classic products keep ListingContent above.

@dataclass(frozen=True)
class FontFace:
    file: str                         # file in assets/fonts
    weight: int | str = 400           # e.g. 400, or a range "100 700" for a variable font
    style: str = "normal"


@dataclass(frozen=True)
class Identity:
    """A product's own visual identity on its listing images."""

    key: str                          # its template folder: bot/images/templates/<key>/
    accent: str                       # hex, from the brand palette
    accent_deep: str
    ink: str
    paper: str                        # main background
    wash: str                         # secondary background / scene color
    line: str
    display: tuple[FontFace, ...]     # headline faces ("Display": needs weights 400 and 700)
    sans: tuple[FontFace, ...]        # label faces ("Sans": needs weights 400 and 700)
    video_background: str | None = None   # hex behind the video's shots; None = the brand's primary color


@dataclass(frozen=True)
class ImageSlot:
    """One listing image: its own template, headline and the facts it shows."""

    name: str                         # file name part, e.g. "Wall_Calendar" -> 01_Wall_Calendar.png
    template: str                     # template file in the identity's folder (without .html)
    headline: str
    kicker: str = ""
    data: tuple[tuple[str, object], ...] = ()   # template data (immutable pairs)

    @property
    def values(self) -> dict:
        return dict(self.data)

    def render_names(self) -> set[str]:
        """Renders this image shows (data keys named 'render' or ending in '_render(s)')."""
        names: set[str] = set()
        for key, value in self.data:
            if key == "render" or key.endswith("_render"):
                names.add(value)                                  # type: ignore[arg-type]
            elif key == "renders" or key.endswith("_renders"):
                names.update(value)                               # type: ignore[arg-type]
        return names


@dataclass(frozen=True)
class ScreenRender:
    """An app screen drawn in HTML (e.g. an editor showing our real sheet), rendered to PNG for a photo scene."""

    name: str
    template: str                     # template in bot/images/templates (without .html)
    width: int                        # CSS px (rendered at 2x)
    height: int
    data: tuple[tuple[str, object], ...] = ()

    @property
    def values(self) -> dict:
        return dict(self.data)


@dataclass(frozen=True)
class DesignedListing:
    """Listing images for a product with its own identity (no shared layouts)."""

    title: str
    format_kicker: str
    renders: tuple[RenderTarget, ...]
    identity: Identity
    slots: tuple[ImageSlot, ...]      # exactly 10, in upload order
    video_details: tuple[VideoDetail, VideoDetail]
    # Facts used by listing_ideas.md (kept basic) and the wording checks
    highlights: tuple[str, ...]
    features: tuple[Feature, ...]
    included: tuple[Shot, ...]
    steps: tuple[Feature, ...]
    apps: tuple[str, ...]
    compat_note: str
    mockup: str = PAPER
    format_words: str = ""            # the format in titles, when the format's default is wrong for this product
    sizes: str = ""                   # the FAQ's paper-size answer, when the format's default is wrong
    photos: tuple = ()                # photo scenes (bot.images.photo_mockup.PhotoScene), made after the renders
    screens: tuple[ScreenRender, ...] = ()   # app screens, made before the photo scenes that show them
    gate_images: int = 10             # the Quality Gate checks images 1..gate_images (owner: all 10)
    rich: bool = False                # Rule 13 richness check on images 01-02 (rich collage style; new listings)
    bundle: bool = False              # with rich: the thumbnail and image 02 show at least 8 real pages
    video_backdrop: Path | None = None   # the owner's painted video background (else the identity's color)
    # owner (Dec 3, 2026): optional images 11+ after the fixed 10 (Etsy takes up to 20 photos); each has its own
    # name and its own layout template (never one of 02-10's), and the Quality Gate covers them via gate_images
    extra_slots: tuple[ImageSlot, ...] = ()

    def render_names(self) -> set[str]:
        return {r.name for r in self.renders} | {p.name for p in self.photos} | {s.name for s in self.screens}
