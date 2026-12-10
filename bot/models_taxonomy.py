"""Product MODELS for the winning-models audit: what a listing is, whether the bot can make it, what art it needs.

A model is matched from the listing title (first match wins, so skip models and specific models come first).
`make`:
- "yes": the bot builds it with its own generators (PDF / Word / Excel / Google Slides);
- "art": the bot builds it, but the product IS illustrations, so the owner makes the art first (R2 Art first);
- "no": outside what the bot makes, or a model the owner told us to skip (`skip` says why).
Every buildable model also needs the owner's photo mockup backgrounds (Rule 7): see PHOTO_ART.
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Art:
    name: str          # file name the owner saves in assets/<product>/ (any image extension is accepted)
    ratio: str         # aspect ratio for the image tool
    prompt: str        # {theme} is replaced by the idea's keyword


@dataclass(frozen=True)
class Model:
    key: str
    label: str
    pattern: str
    make: str                          # yes | art | no
    product: str = ""                  # what we build (format)
    skip: str = ""                     # why we never build it
    art: tuple[Art, ...] = ()          # illustrations the product itself needs (besides the photo mockups)
    photos: str = "paper"              # mockup photos: paper (printed sheets) | apparel (blank shirts) | wall (frames)

    def matches(self, title: str) -> bool:
        return re.search(self.pattern, title, re.IGNORECASE) is not None


_ICON_SET = ("A set of 12 elegant {theme} illustrations in soft watercolor, each one separate with generous white "
             "space around it, arranged in a 4 x 3 grid on a plain pure white background, no text, no shadows, "
             "muted pastel palette (blush, sage, butter yellow, dusty blue), premium stationery style, not cartoonish.")
_BORDER = ("A delicate watercolor {theme} border frame for a printable page, motifs only along the edges, the center "
           "70% completely empty pure white, plain white background, no text, soft pastel colors, premium stationery.")
_HERO = ("One large elegant watercolor {theme} illustration, centered, plain pure white background with wide empty "
         "margins, no text, soft pastel palette, premium boutique stationery style, not cartoonish.")

MODELS: tuple[Model, ...] = (
    Model("plr", "PLR / MRR resale bundles", r"\b(plr|mrr|resell rights|resale rights|master resell)\b", "no",
          skip="owner rule: never resale-rights bundles"),
    Model("pattern", "Crochet, knitting and sewing patterns",
          r"crochet|knit|amigurumi|sewing pattern|sewing template|embroidery|cross ?stitch|quilt|felt .*pattern|"
          r"pattern pdf|ornament pattern", "no", skip="owner rule: no crochet, knitting or sewing patterns"),
    Model("licensed", "Licensed characters and brands",
          r"grinch|whoville|nfl|disney|macy|bluey|stitch\b|taylor swift|megan moroney|barbie|pokemon|marvel|"
          r"harry potter|snoopy|peanuts|sanrio|hello kitty|star wars|mcqueen|pixar|paw patrol|cocomelon|minecraft|"
          r"super mario|sonic|nightmare before|michael jackson|squishmallow|labubu|stanley|nfl|nba|mlb|"
          r"sesame|elmo|cookie monster|furry monster", "no", skip="trademark / copyright risk"),
    Model("mascot", "School mascot and team spirit designs",
          r"mascot|varsity|shoulder to shoulder|school spirit|team graphics|team name|football player|"
          r"basketball (?:school|team)|custom basketball|game day", "no",
          skip="school mascots and team names can be trademarks (owner)"),
    Model("stl", "3D print files (STL)", r"\bstl\b|3d print", "no", skip="not a paper or office product"),
    Model("fonts", "Font bundles", r"fonts? bundle|\d[\d,]*\+? (?:\w+ )?fonts|font family", "no",
          skip="font design is outside the bot"),
    Model("stream", "Streaming overlays and video packs",
          r"twitch|\bobs\b|overlay|streamer|reels|faceless|video template|\bvideos\b",
          "no", skip="video / streaming assets are outside the bot"),
    Model("ai", "AI tool kits and automation templates", r"ai|chatgpt|n8n|automation|workflow|prompts?",
          "no", skip="Rule 5: nothing buyer-facing may mention AI tools"),
    Model("physical", "Physical items and pre-assembled kits", r"pre-assembled|handmade|magnet set|recovery kit",
          "no", skip="physical product"),
    Model("app", "Web apps, HTML and Notion templates", r"html|web app|notion|all-in-one .*manager",
          "no", skip="software, not a printable or office file"),
    Model("website", "Wedding website / digital invitation sites", r"website|evite with music|countdown timer",
          "no", skip="needs a hosted web page (Canva sites)"),
    Model("paper", "Junk journal kits and digital papers",
          r"junk journal|digital paper|ephemera|scrapbook|seamless|pattern paper|collage sheet", "art",
          "printable PDF / JPG paper pack",
          art=tuple(Art(f"p{i}", "1:1", "A seamless repeating {theme} pattern paper in soft vintage watercolor, "
                        "edge to edge, no text, no borders, muted palette.") for i in range(1, 9))),
    Model("invitation", "Editable invitations and save the dates",
          r"invitation|invite|save the date|rsvp", "yes", "Google Slides + PDF, editable text",
          art=(Art("a1", "4:5", _BORDER), Art("a2", "1:1", _HERO))),
    Model("game", "Party and holiday games",
          r"bingo|trivia|party games?|printable games?|games? cards?|family game|scavenger|would you rather|charades|quiz|pictionary|who knows|guess|emoji|"
          r"price is right|this or that|word search|crossword|mad ?libs|icebreaker", "yes",
          "printable PDF game set (US Letter + A4) + editable Google Slides",
          art=(Art("a1", "4:3", _ICON_SET), Art("a2", "1:1", _HERO))),
    Model("classroom", "Classroom decor and teacher printables",
          r"classroom|bulletin|teacher|posters? bundle", "art", "printable PDF poster set", photos="wall",
          art=(Art("a1", "4:3", _ICON_SET), Art("a2", "4:5", _BORDER))),
    Model("decor", "Printable party and holiday decor",
          r"banner|garland|tablescape|centerpiece|paper chain|cupcake topper|backdrop|bunting|place ?card|"
          r"table number|party sign|welcome sign|decor", "art", "printable PDF decor set",
          art=(Art("a1", "4:3", _ICON_SET), Art("a2", "4:5", _BORDER), Art("a3", "1:1", _HERO))),
    Model("wrap", "Printable gift wrap and treat wrappers",
          r"geschenkverpackung|wrapper|candy bar|chocolate|schokolade|gift wrap|treat bag|mug gift", "art",
          "printable PDF wrappers with fold lines",
          art=(Art("a1", "4:3", _ICON_SET), Art("a2", "1:1", _HERO))),
    Model("craft", "Paper crafts, stencils and DIY tutorials",
          r"3d paper|paper craft|spiral ornament|stencil|miniature|dollhouse|mini books|pipe cleaner|tutorial|"
          r"step-by-step|diy kit|paint kit|illusion pocket|druckvorlage|zum basteln", "art",
          "printable PDF craft templates with step-by-step pages",
          art=(Art("a1", "4:3", _ICON_SET), Art("a2", "1:1", _HERO))),
    Model("tag", "Gift tags, labels and stickers", r"gift tag|\btags?\b|label|sticker", "art",
          "printable PDF tag / label sheets + editable Slides",
          art=(Art("a1", "4:3", _ICON_SET), Art("a2", "1:1", _HERO))),
    Model("card", "Greeting cards and photo card templates",
          r"card template|greeting card|postcard|christmas card|photo card|thank you card|holiday card|"
          r"digital card|ecard|announcement|photo book|love book", "yes", "Google Slides + PDF card templates",
          art=(Art("a1", "4:5", _BORDER), Art("a2", "1:1", _HERO))),
    Model("coloring", "Coloring pages", r"coloring|colouring", "art", "printable PDF coloring book",
          art=tuple(Art(f"c{i}", "3:4", "Black and white line art coloring page of {theme}, clean bold outlines, "
                        "no shading, no gray, pure white background, simple enough for kids, no text, "
                        "full-page composition with a 5% white margin.") for i in range(1, 13))),
    Model("kids", "Kids activities and worksheets",
          r"worksheet|activit|kids|preschool|homeschool|tracing|squishy|paper doll|craft template|learning|"
          r"busy book|flash ?cards|montessori|toddler", "yes", "printable PDF activity pack (US Letter + A4)",
          art=(Art("a1", "4:3", _ICON_SET),)),
    Model("planner", "Planners, trackers and calendars",
          r"planner|journal|tracker|budget|habit|\blog\b|calendar|checklist|savings|organizer|agenda|"
          r"spreadsheet|meal plan|workbook|recipe|notepad|memo pad", "yes", "printable PDF planner + Google Sheets / Excel where useful",
          art=(Art("a1", "4:5", _BORDER),)),
    Model("business", "Business and office templates",
          r"resume|invoice|contract|menu|price list|receipt|lease|letterhead|proposal|business card|"
          r"flyer|booking|brochure|newsletter|media kit|sop|form\b", "yes", "Word / Google Docs + PDF templates"),
    Model("social", "Social media and branding templates",
          r"social media|instagram|youtube|thumbnail template|branding kit|canva frames?|canva bundle|podcast|"
          r"bookstagram|pinterest", "yes", "Google Slides social templates (1080 x 1350 / 1080 x 1080)"),
    Model("box", "Gift box and favor box templates", r"gift box|favor box|box template|bag template|"
          r"envelope template|treat box|gift card holder|money holder", "yes", "printable PDF dielines + SVG"),
    Model("bookmark", "Printable bookmarks", r"bookmark", "art", "printable PDF bookmark sheets",
          art=(Art("a1", "4:3", _ICON_SET), Art("a2", "1:3", _HERO))),
    Model("png", "PNG designs, clipart and sublimation",
          r"\bpng\b|sublimation|tumbler|\bsvg\b|clipart|clip art|shirt design|varsity|dtf", "no",
          "PNG design bundle (300 dpi)", photos="apparel",
          skip="apparel / PNG designs need apparel mockups, not our printable format (owner)",
          art=tuple(Art(f"d{i}", "1:1", "A single {theme} design for a T-shirt print, centered, plain pure white "
                        "background, crisp edges, no mockup, no text unless part of the design.") for i in range(1, 7))),
    Model("wallart", "Wall art prints", r"wall art|art print|poster|\bprint\b|printable art", "art",
          "printable wall art in 5 ratios", photos="wall",
          art=tuple(Art(f"w{i}", "4:5", _HERO) for i in range(1, 4))),
)
OTHER = Model("other", "Other digital products", r"$^", "no", skip="no clear model")


def model_of(title: str) -> Model:
    for model in MODELS:
        if model.matches(title):
            return model
    return OTHER


# One-occasion keywords (Rule 7: build only when the occasion is 6+ weeks away). Month and day of the occasion.
SEASONS: tuple[tuple[str, int, int], ...] = (
    (r"new year", 1, 1), (r"valentine|galentine", 2, 14), (r"st\.? patrick|shamrock", 3, 17),
    (r"easter", 4, 5), (r"mother'?s day", 5, 10), (r"father'?s day", 6, 21), (r"4th of july|fourth of july", 7, 4),
    (r"back to school", 8, 15), (r"halloween|spooky", 10, 31), (r"thanksgiving|friendsgiving|turkey day", 11, 26),
    (r"christmas|xmas|santa|advent|holiday|stocking|gingerbread|elf\b|nativity|hanukkah|weihnacht|nikolaus", 12, 25),
)


def season(text: str, today: dt.date | None = None) -> tuple[str, int] | None:
    """(occasion, weeks until its next date) when `text` is a one-occasion keyword, else None."""
    today = today or dt.date.today()
    for pattern, month, day in SEASONS:
        if re.search(rf"\b(?:{pattern})", text, re.IGNORECASE):     # word start: "self care" is not "elf"
            date = dt.date(today.year, month, day)
            if date < today:
                date = dt.date(today.year + 1, month, day)
            return pattern.split("|")[0].replace("\\", "").replace("'?", "'"), (date - today).days // 7
    return None


# Repeated art files (d1-d6, c1-c12, ...) each get their own variation, so the set is varied.
VARIATIONS = ("a bold front-facing composition", "a vintage distressed style", "a rounded badge or emblem shape",
              "a playful hand-lettered feel", "a clean minimal line style", "a retro arched layout",
              "a different subject seen in action", "a cozy seasonal mood", "a symmetrical centered layout",
              "a small repeating motif cluster", "a framed scene", "a wide panoramic scene")


def varied(arts: tuple[Art, ...]) -> tuple[Art, ...]:
    """Number the files that share one prompt and give each its own variation."""
    groups: dict[str, list[Art]] = {}
    for a in arts:
        groups.setdefault(a.prompt, []).append(a)
    out = []
    for a in arts:
        same = groups[a.prompt]
        if len(same) == 1:
            out.append(a)
            continue
        k = same.index(a)
        out.append(Art(a.name, a.ratio, f"{a.prompt} Image {k + 1} of {len(same)}: {VARIATIONS[k % len(VARIATIONS)]}, "
                                         f"clearly different from the other images in the set."))
    return tuple(out)


# Photo mockup backgrounds for every listing (Rule 7): the owner's photos, our real pages placed on them.
def photo_art(theme: str, editable: bool, kind: str = "paper") -> tuple[Art, ...]:
    props = f"a few subtle props that suit a {theme} product"
    if kind == "apparel":
        return (
            Art("m1", "1:1", f"Flat lay photo of a plain blank white crewneck sweatshirt on a light oak floor, front "
                f"fully visible and smooth, no print or logo on it; {props} at the edges; soft daylight, realistic."),
            Art("m2", "1:1", "Photo from behind of a woman wearing a plain blank cream oversized sweatshirt, the back "
                "fully visible and smooth, no print, cozy bright room; soft daylight, realistic."),
            Art("m3", "1:1", f"Photo of a plain blank white T-shirt on a wooden hanger against a white wall, front "
                f"fully visible, no print; {props}; soft daylight, realistic."),
        )
    if kind == "wall":
        return (
            Art("m1", "1:1", f"Photo of a bright classroom or home wall with one large empty thin wooden frame holding "
                f"a blank pure white print, frame straight and fully visible; {props} below it; soft daylight."),
            Art("m2", "1:1", f"Photo of a gallery wall of six empty thin frames with blank pure white prints, all "
                f"straight and fully visible, neutral wall; {props}; soft daylight, realistic."),
            Art("m3", "1:1", f"Overhead photo of three blank pure white sheets of paper side by side on a light wooden "
                f"table, evenly spaced, fully visible, nothing on them; {props} in the corners; soft daylight."),
        )
    shots = [
        Art("m1", "1:1", f"Bright overhead flat lay photo on a warm light oak desk: one blank pure white US Letter "
            f"sheet of paper lying flat, fully visible, centered and large (about 55% of the frame), straight edges, "
            f"no text or marks on it, nothing covering it; {props} around the edges; soft natural window light, "
            f"realistic, high resolution, no people."),
        Art("m2", "1:1", f"Photo of a woman's hand holding a pen over a blank pure white sheet of paper on a "
            f"clipboard on a light wooden table, the sheet fully blank with no marks, the hand covering only a small "
            f"corner; {props}; soft daylight, realistic, warm and cozy."),
        Art("m3", "1:1", f"Overhead photo of three blank pure white sheets of paper side by side on a light wooden "
            f"table, evenly spaced, fully visible, no text, nothing on them; {props} in the corners; soft even "
            f"daylight, realistic, high resolution."),
    ]
    if editable:
        shots.append(Art("m4", "1:1", f"Photo of a tablet lying on a cream linen surface, its screen a plain "
                         f"blank white rectangle (no interface, no reflections), screen fully visible; {props}; "
                         f"soft light, realistic."))
    return tuple(shots)
