"""Turn a product's ListingContent + real renders into the image plan.

PRD 9.3 fixes the image types and their order; each slot uses a different
layout template. Geometry that depends on render sizes (callout positions,
stacked card offsets) is computed here, so templates stay simple.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping

from PIL import Image

from bot.images.content import MAX_HEADLINE_WORDS, Callout, DesignedListing, ListingContent
from bot.images.renders import Render


class ListingImageError(Exception):
    """A listing image cannot be planned or rendered to standard."""


@dataclass(frozen=True)
class Slot:
    number: int
    name: str          # used in the file name
    template: str


SLOTS: tuple[Slot, ...] = (
    Slot(1, "Main_Thumbnail", "thumbnail_hero"),
    Slot(2, "Whats_Included", "included_grid"),
    Slot(3, "Key_Features", "features_split"),
    Slot(4, "Lifestyle_Mockup", "scene_desk"),
    Slot(5, "How_It_Works", "steps_flow"),
    Slot(6, "Feature_Zoom", "zoom_callouts"),
    Slot(7, "Sample_vs_Blank", "compare_pair"),
    Slot(8, "Detail_Pages", "detail_stack"),
    Slot(9, "Compatibility", "compat_devices"),
    Slot(10, "Editable", "edit_flow"),
)
ALLOWED_COUNTS = (5, 10)          # PRD: 10 images, or only 01-05
MAX_IMAGES = 20                   # Etsy's photo limit per listing (images 11+ are a product's extra_slots)

# Layout constants shared with the templates (CSS px on the 1500 px canvas)
ZOOM_TOP, ZOOM_WIDTH, ZOOM_LEGEND_GAP = 380, 1320, 56
ZOOM_AREA_TOP, ZOOM_AREA_BOTTOM, ZOOM_LEGEND_H = 360, 1400, 90
DETAIL_TOP, DETAIL_MAX_WIDTH, DETAIL_MIN_WIDTH, DETAIL_GAP, DETAIL_BOTTOM_LIMIT = 372, 1180, 760, 104, 1380
ZOOM_PAD, DETAIL_PAD = 26, 18     # inner padding of zoom/detail cards, in the render's own page colour
CALLOUT_OFFSET = 0.08             # marker sits right of the label it explains, clear of its value
CALLOUT_MAX_X = 0.955
MARKER_PX = 84                    # callout marker diameter incl. its white ring (CSS px)
INK_LUMA, EMPTY_INK = 115, 0.004  # text-dark pixels count as ink (gold rules and tints do not)


@dataclass(frozen=True)
class ImageSpec:
    slot: Slot
    context: dict[str, Any] = field(default_factory=dict)

    @property
    def file_name(self) -> str:
        return f"{self.slot.number:02d}_{self.slot.name}.png"


def _check_headline(text: str) -> None:
    words = len(text.split())
    if words > MAX_HEADLINE_WORDS:
        raise ListingImageError(f"Headline '{text}' has {words} words (max {MAX_HEADLINE_WORDS}).")


def _ink(image: Image.Image | None, x: float, y: float, rx: float, ry: float) -> float:
    """Share of dark (text) pixels under a marker centred at (x, y) (fractions of the image)."""
    if image is None:
        return 0.0
    # Only pixels of the render itself count (a marker may overhang into the card's padding)
    box = (max(0, round((x - rx) * image.width)), max(0, round((y - ry) * image.height)),
           min(image.width, round((x + rx) * image.width)), min(image.height, round((y + ry) * image.height)))
    if box[2] <= box[0] or box[3] <= box[1]:
        return 0.0
    histogram = image.crop(box).histogram()
    total = sum(histogram) or 1
    return sum(histogram[:INK_LUMA]) / total


def edge_colour(render: Render) -> str:
    """The render's page colour (most common colour along its border), so card padding matches it."""
    if not (render.path and Path(render.path).is_file()):
        return "#FFFFFF"
    with Image.open(render.path) as source:
        image = source.convert("RGB")
        image.thumbnail((400, 400))
    w, h = image.size
    border = [image.getpixel((x, y)) for x in range(w) for y in (0, h - 1)] + \
             [image.getpixel((x, y)) for y in range(h) for x in (0, w - 1)]
    r, g, b = max(set(border), key=border.count)
    return f"#{r:02X}{g:02X}{b:02X}"


def place_callouts(callouts: tuple[Callout, ...], render: Render,
                   card_width: float = ZOOM_WIDTH - 2 * ZOOM_PAD) -> list[tuple[float, float]]:
    """Marker centres (fractions of the render) that sit next to their anchor in empty space.

    The default spot is just right of the anchor; if that covers text, nearby spots
    (left, further right, above, below) are tried and the emptiest wins. Markers
    stay on the card (they may overhang into its padding) and apart from each other; an explicit
    Callout.dx (with its dy) keeps its spot, e.g. inside the calendar day the label belongs to.
    """
    zoom_h = card_width / render.aspect
    rx, ry = MARKER_PX / 2 / card_width, MARKER_PX / 2 / zoom_h
    gray = None                       # no image (plans made from render metadata only): default spots
    if render.path and Path(render.path).is_file():
        with Image.open(render.path) as source:
            gray = source.convert("L")
            gray.thumbnail((1600, 1600))
    placed: list[tuple[float, float]] = []
    for callout in callouts:
        if callout.anchor not in render.anchors:
            raise ListingImageError(f"Callout anchor '{callout.anchor}' missing from render '{render.name}'.")
        x0, y0, x1, y1 = render.anchors[callout.anchor]
        yc, xc = (y0 + y1) / 2, (x0 + x1) / 2
        edge = x0 if callout.from_left and callout.dx is not None else x1
        default = (min(CALLOUT_MAX_X, edge + (CALLOUT_OFFSET if callout.dx is None else callout.dx)),
                   yc if callout.dx is None else yc + callout.dy)
        candidates = [default]
        if callout.dx is None:
            for d in (0.03, 0.05, 0.08, 0.12, 0.16):
                candidates += [(x1 + rx + d, yc), (x0 - rx - d, yc)]
            for d in (0.4, 1.0):
                candidates += [(xc, y0 - ry - d * ry), (xc, y1 + ry + d * ry)]

        def usable(point):
            x, y = point
            # centre on the render; the marker may overhang into the card padding (ZOOM_PAD)
            inside = 0.02 <= x <= 0.98 and 0.02 <= y <= 0.98
            apart = all(((x - px) / rx) ** 2 + ((y - py) / ry) ** 2 > 2.4 ** 2 for px, py in placed)
            return inside and apart

        options = [p for p in candidates if usable(p)]
        if callout.dx is not None or not options or _ink(gray, *default, rx, ry) <= EMPTY_INK:
            best = default            # an explicit offset, or the default spot is already empty
        else:
            best = min(options, key=lambda p: (round(_ink(gray, *p, rx, ry), 3), options.index(p)))
        placed.append(best)
    return placed


def _zoom_context(content: ListingContent, renders: Mapping[str, Render]) -> dict[str, Any]:
    render = renders[content.zoom_render]
    points = [{"x": round(x * 100, 2), "y": round(y * 100, 2), "text": callout.text}
              for callout, (x, y) in zip(content.callouts, place_callouts(content.callouts, render))]
    # Centre the zoom card + legend in the space under the headline
    zoom_h = round((ZOOM_WIDTH - 2 * ZOOM_PAD) / render.aspect) + 2 * ZOOM_PAD
    block = zoom_h + ZOOM_LEGEND_GAP + ZOOM_LEGEND_H
    zoom_top = max(ZOOM_TOP, round((ZOOM_AREA_TOP + ZOOM_AREA_BOTTOM - block) / 2))
    return {"callouts": points, "legend_top": zoom_top + zoom_h + ZOOM_LEGEND_GAP, "zoom_top": zoom_top,
            "zoom_pad": ZOOM_PAD, "zoom_bg": edge_colour(render)}


def _details_context(content: ListingContent, renders: Mapping[str, Render]) -> dict[str, Any]:
    """Stack the detail crops as wide as possible while all of them still fit."""
    n = len(content.details)
    available = DETAIL_BOTTOM_LIMIT - DETAIL_TOP - DETAIL_GAP * (n - 1) - 2 * DETAIL_PAD * n
    inverse = sum(1 / renders[s.render].aspect for s in content.details)
    width = min(DETAIL_MAX_WIDTH, int(available / inverse + 2 * DETAIL_PAD))
    if width < DETAIL_MIN_WIDTH:
        raise ListingImageError("Detail page crops are too tall to fit on one image; use shorter crops.")
    items, top = [], 0
    for shot in content.details:
        render = renders[shot.render]
        items.append({"shot": shot, "top": top, "bg": edge_colour(render)})
        top += round((width - 2 * DETAIL_PAD) / render.aspect) + 2 * DETAIL_PAD + DETAIL_GAP
    return {"details": items, "detail_width": width, "detail_top": DETAIL_TOP, "detail_pad": DETAIL_PAD}


def check_lines_do_not_cross(notes: tuple, anchors: Mapping[str, tuple[float, float]]) -> None:
    """Callout lines run from each target to its card, cards stacked in the notes' order: two lines cross when a
    later card's target sits above an earlier card's target (a permanent layout check)."""
    ys = [anchors[n[2]][1] for n in notes]
    for i, (a, b) in enumerate(zip(ys, ys[1:])):
        if b < a:
            raise ListingImageError(f"Callout lines {i + 1} and {i + 2} would cross: order the notes by the "
                                    "height of their targets.")


def _plan_designed(content: DesignedListing, renders: Mapping[str, Render], count: int) -> list[ImageSpec]:
    """A designed product's own images, in its own order (CLAUDE.md Rule 3)."""
    draft = len(content.slots) == 1                  # Rule 13: a new design's draft thumbnail (image 01) only
    if len(content.slots) != 10 and not draft:
        raise ListingImageError(f"A designed listing needs exactly 10 images, got {len(content.slots)}.")
    extras = tuple(getattr(content, "extra_slots", ()))
    if len(content.slots) + len(extras) > MAX_IMAGES:
        raise ListingImageError(f"Etsy takes at most {MAX_IMAGES} listing photos, got {len(content.slots) + len(extras)}.")
    every = (*content.slots, *extras)
    if not draft and (len({s.name for s in every}) != len(every) or len({s.template for s in every}) != len(every)):
        raise ListingImageError("Every image needs its own name and its own layout template.")
    shown = every if count >= 10 and not draft else content.slots[:count]     # images 11+ only with the full set
    specs = []
    for number, slot in enumerate(shown, start=1):
        _check_headline(slot.headline)
        missing = slot.render_names() - set(renders)
        if missing:
            raise ListingImageError(f"Image {number} ({slot.name}) needs renders: {', '.join(sorted(missing))}")
        context: dict[str, Any] = {"s": slot, "d": slot.values, "identity": content.identity}
        values = slot.values
        if "callouts" in values:                     # markers placed in empty space next to their labels
            render = renders[values["callout_render"]]
            card = values.get("card_width", ZOOM_WIDTH - 2 * ZOOM_PAD)
            context["points"] = [{"x": round(x * 100, 2), "y": round(y * 100, 2), "text": c.text}
                                 for c, (x, y) in zip(values["callouts"],
                                                      place_callouts(values["callouts"], render, card))]
        if "anchor_render" in values:                # positions of real texts (e.g. where to show a tap)
            render = renders[values["anchor_render"]]
            context["anchors"] = {text: render.anchor_centre(text) for text in values["anchor_texts"]}
            context["anchor_boxes"] = {text: render.anchors[text] for text in values["anchor_texts"]}
            notes = values.get("notes", ())
            if notes and all(len(n) == 3 for n in notes):
                # callout cards follow their targets top to bottom, so no two lines ever cross
                ordered = tuple(sorted(notes, key=lambda n: context["anchors"][n[2]][1]))
                check_lines_do_not_cross(ordered, context["anchors"])
                context["d"] = {**values, "notes": ordered}
        specs.append(ImageSpec(Slot(number, slot.name, f"{content.identity.key}/{slot.template}"), context))
    return specs


def plan_images(content: ListingContent | DesignedListing, renders: Mapping[str, Render],
                count: int = 10) -> list[ImageSpec]:
    """The ordered image plan, validated against the available renders.

    Classic products use the shared PRD 9.3 slots; designed products bring their own.
    """
    if count not in ALLOWED_COUNTS:
        raise ListingImageError(f"Image count must be one of {ALLOWED_COUNTS}, got {count}.")
    if isinstance(content, DesignedListing):
        return _plan_designed(content, renders, count)
    missing = content.render_names() - set(renders)
    if missing:
        raise ListingImageError(f"Renders missing: {', '.join(sorted(missing))}")
    if len(content.steps) != 3:
        raise ListingImageError("'How it works' needs exactly 3 steps.")
    for headline in (content.title, content.scene_headline, content.zoom_headline, content.compare_headline,
                     content.details_headline, content.compat_headline, content.edit_headline):
        _check_headline(headline)

    extra = {
        6: _zoom_context(content, renders),
        8: _details_context(content, renders),
        10: {"flow_icons": list(content.edit_flow_icons)},
    }
    return [ImageSpec(slot, extra.get(slot.number, {})) for slot in SLOTS[:count]]
