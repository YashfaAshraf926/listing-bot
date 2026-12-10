"""Baby Shower Guest Book: a colorable line-art picture for every letter (A is for Apple ... Z is for Zeppelin).

Each picture is drawn in code as clean outlines in a 100 x 100 box (coloring-book style: round joins, white inside),
so guests color it with the big letter. Every shape carries the soft crayon color it gets in the Sample file (the
listing images show a page already colored); the buyer's files print them white.
"""
from __future__ import annotations

# (shape without fill/stroke, sample crayon color) per letter; shapes are SVG elements in a 100 x 100 box
PINK, BUTTER, SAGE, BLUE, PEACH, LILAC, CREAM, BROWN = ("F4B6B9", "F9D9A0", "B9D8B0", "A9C6E4", "F7C9A8", "CDBDE3",
                                                        "FBF1DC", "D9BFA0")
WHITE = None          # stays white even in the sample (eyes, highlights)

PICTURES: dict[str, tuple[str, tuple[tuple[str, str | None], ...]]] = {
    "A": ("Apple", (
        ('<path d="M50 30 C35 18 12 26 14 50 C16 74 34 92 50 84 C66 92 84 74 86 50 C88 26 65 18 50 30 Z"/>', PINK),
        ('<path d="M50 30 C50 20 53 12 58 8"/>', None),
        ('<path d="M54 18 C62 8 76 8 80 14 C72 22 62 22 54 18 Z"/>', SAGE))),
    "B": ("Balloon", (
        ('<ellipse cx="50" cy="38" rx="26" ry="31"/>', BLUE),
        ('<path d="M45 72 L55 72 L50 66 Z"/>', BLUE),
        ('<path d="M50 72 C44 80 58 86 50 96"/>', None),
        ('<path d="M38 26 C40 20 45 16 50 15"/>', None))),
    "C": ("Cloud", (
        ('<path d="M24 70 C10 70 8 50 22 48 C20 32 40 26 48 38 C54 24 76 26 76 42 C92 42 94 70 78 70 Z"/>', BLUE),
        ('<path d="M30 84 l-3 8 M48 84 l-3 8 M66 84 l-3 8"/>', None))),
    "D": ("Duck", (
        ('<path d="M18 62 C18 48 32 46 44 52 C46 40 50 30 62 30 C74 30 78 42 72 50 C86 50 88 66 78 74 C66 84 30 84 18 62 Z"/>', BUTTER),
        ('<path d="M72 38 L86 36 L78 44 Z"/>', PEACH),
        ('<circle cx="64" cy="38" r="2.6"/>', None),
        ('<path d="M38 62 C46 70 58 68 62 60"/>', None))),
    "E": ("Egg", (
        ('<path d="M50 10 C70 10 80 40 78 56 C76 72 64 80 50 80 C36 80 24 72 22 56 C20 40 30 10 50 10 Z"/>', CREAM),
        ('<path d="M30 70 L70 70 L66 92 L34 92 Z"/>', BLUE),
        ('<path d="M34 46 l8 -6 l8 6 l8 -6 l8 6"/>', None))),
    "F": ("Flower", (
        ('<path d="M50 60 C48 74 50 84 50 96"/>', None),
        ('<path d="M50 82 C40 72 28 74 26 80 C34 86 44 86 50 82 Z"/>', SAGE),
        ('<path d="M50 76 C60 66 72 68 74 74 C66 80 56 80 50 76 Z"/>', SAGE),
        *((f'<circle cx="{50 + 16 * dx:.1f}" cy="{36 + 16 * dy:.1f}" r="11"/>', PINK)
          for dx, dy in ((1, 0), (0.5, 0.87), (-0.5, 0.87), (-1, 0), (-0.5, -0.87), (0.5, -0.87))),
        ('<circle cx="50" cy="36" r="9"/>', BUTTER))),
    "G": ("Gift", (
        ('<rect x="20" y="44" width="60" height="46" rx="3"/>', LILAC),
        ('<rect x="15" y="32" width="70" height="14" rx="3"/>', LILAC),
        ('<rect x="45" y="32" width="10" height="58"/>', PINK),
        ('<path d="M50 32 C38 14 22 20 30 30 C34 34 44 34 50 32 Z"/>', PINK),
        ('<path d="M50 32 C62 14 78 20 70 30 C66 34 56 34 50 32 Z"/>', PINK))),
    "H": ("Heart", (
        ('<path d="M50 88 C20 66 8 46 16 30 C24 14 44 16 50 30 C56 16 76 14 84 30 C92 46 80 66 50 88 Z"/>', PINK),
        ('<path d="M28 34 C30 28 34 25 39 24"/>', None))),
    "I": ("Ice Cream", (
        ('<path d="M32 48 L68 48 L50 94 Z"/>', BROWN),
        ('<path d="M38 56 L60 78 M48 52 L64 68 M62 54 L42 76 M54 50 L38 66"/>', None),
        ('<circle cx="40" cy="42" r="13"/>', PINK),
        ('<circle cx="60" cy="42" r="13"/>', SAGE),
        ('<circle cx="50" cy="26" r="13"/>', BUTTER))),
    "J": ("Jam Jar", (
        ('<rect x="26" y="30" width="48" height="60" rx="10"/>', PINK),
        ('<rect x="30" y="18" width="40" height="13" rx="3"/>', BUTTER),
        ('<rect x="34" y="48" width="32" height="24" rx="4"/>', CREAM),
        ('<path d="M42 60 C42 56 48 56 50 60 C52 56 58 56 58 60 C58 64 50 68 50 68 C50 68 42 64 42 60 Z"/>', PINK))),
    "K": ("Kite", (
        ('<path d="M50 8 L80 40 L50 76 L20 40 Z"/>', BLUE),
        ('<path d="M50 8 L50 76 M20 40 L80 40"/>', None),
        ('<path d="M50 76 C42 84 58 88 50 96"/>', None),
        ('<path d="M44 84 L50 80 L44 76 Z M56 92 L50 88 L56 84 Z"/>', PINK))),
    "L": ("Leaf", (
        ('<path d="M20 80 C14 44 40 14 84 14 C84 56 58 84 20 80 Z"/>', SAGE),
        ('<path d="M20 80 L76 22 M38 62 L36 44 M50 50 L48 32 M62 38 L60 24 M38 62 L56 62 M50 50 L66 50"/>', None),
        ('<path d="M20 80 L10 92"/>', None))),
    "M": ("Moon", (
        ('<path d="M60 12 C34 14 18 34 18 54 C18 78 40 92 62 88 C42 82 32 66 32 50 C32 32 44 18 60 12 Z"/>', BUTTER),
        ('<path d="M74 30 l3 7 7 3 -7 3 -3 7 -3 -7 -7 -3 7 -3 Z"/>', BUTTER),
        ('<path d="M70 62 l2 5 5 2 -5 2 -2 5 -2 -5 -5 -2 5 -2 Z"/>', BUTTER))),
    "N": ("Nest", (
        ('<ellipse cx="38" cy="46" rx="9" ry="12"/>', BLUE),
        ('<ellipse cx="54" cy="44" rx="9" ry="12"/>', BLUE),
        ('<ellipse cx="66" cy="50" rx="8" ry="11"/>', BLUE),
        ('<path d="M14 52 C18 80 82 80 86 52 C70 60 30 60 14 52 Z"/>', BROWN),
        ('<path d="M22 64 C40 70 60 70 78 64 M28 72 C44 76 56 76 72 72"/>', None))),
    "O": ("Owl", (
        ('<path d="M26 26 L34 34 C42 28 58 28 66 34 L74 26 L76 70 C76 86 64 94 50 94 C36 94 24 86 24 70 Z"/>', BROWN),
        ('<circle cx="40" cy="48" r="11"/>', CREAM),
        ('<circle cx="60" cy="48" r="11"/>', CREAM),
        ('<circle cx="40" cy="48" r="4"/>', None),
        ('<circle cx="60" cy="48" r="4"/>', None),
        ('<path d="M46 60 L54 60 L50 68 Z"/>', PEACH),
        ('<path d="M34 76 C42 80 58 80 66 76"/>', None))),
    "P": ("Pear", (
        ('<path d="M50 22 C40 22 38 38 34 48 C24 60 24 90 50 90 C76 90 76 60 66 48 C62 38 60 22 50 22 Z"/>', SAGE),
        ('<path d="M50 22 C50 16 52 10 56 6"/>', None),
        ('<path d="M54 14 C60 6 72 8 74 12 C68 18 60 18 54 14 Z"/>', SAGE))),
    "Q": ("Quilt", (
        ('<rect x="14" y="14" width="72" height="72" rx="4"/>', CREAM),
        *((f'<rect x="{20 + 21 * c}" y="{20 + 21 * r}" width="18" height="18" rx="2"/>',
           (PINK, BLUE, SAGE, BUTTER, LILAC, PEACH, BLUE, PINK, SAGE)[r * 3 + c]) for r in range(3) for c in range(3)))),
    "R": ("Rainbow", (
        ('<path d="M10 74 A40 40 0 0 1 90 74 L80 74 A30 30 0 0 0 20 74 Z"/>', PINK),
        ('<path d="M20 74 A30 30 0 0 1 80 74 L70 74 A20 20 0 0 0 30 74 Z"/>', BUTTER),
        ('<path d="M30 74 A20 20 0 0 1 70 74 L60 74 A10 10 0 0 0 40 74 Z"/>', BLUE),
        ('<path d="M4 80 C4 70 14 68 18 72 C22 64 34 68 32 78 C34 86 4 88 4 80 Z"/>', CREAM),
        ('<path d="M68 78 C66 68 78 64 82 72 C86 68 96 70 96 80 C96 88 68 86 68 78 Z"/>', CREAM))),
    "S": ("Star", (
        ('<path d="M50 10 L61 38 L90 38 L66 56 L75 86 L50 68 L25 86 L34 56 L10 38 L39 38 Z"/>', BUTTER),
        ('<path d="M84 12 l2 5 5 2 -5 2 -2 5 -2 -5 -5 -2 5 -2 Z"/>', BUTTER),
        ('<path d="M14 72 l2 4 4 2 -4 2 -2 4 -2 -4 -4 -2 4 -2 Z"/>', BUTTER))),
    "T": ("Tree", (
        ('<rect x="44" y="60" width="12" height="32" rx="2"/>', BROWN),
        ('<path d="M50 8 C70 8 84 24 80 42 C88 52 78 68 64 66 C58 74 42 74 36 66 C22 68 12 52 20 42 C16 24 30 8 50 8 Z"/>', SAGE),
        ('<circle cx="38" cy="36" r="4"/>', PINK), ('<circle cx="60" cy="28" r="4"/>', PINK),
        ('<circle cx="64" cy="52" r="4"/>', PINK))),
    "U": ("Umbrella", (
        ('<path d="M10 50 C12 24 34 12 50 12 C66 12 88 24 90 50 C84 44 76 44 70 50 C64 44 56 44 50 50 C44 44 36 44 30 50 C24 44 16 44 10 50 Z"/>', LILAC),
        ('<path d="M50 50 L50 84 C50 94 36 94 36 84"/>', None),
        ('<path d="M50 12 C42 22 40 36 40 47 M50 12 C58 22 60 36 60 47"/>', None))),
    "V": ("Vase", (
        ('<path d="M36 52 L64 52 C64 62 72 68 72 80 C72 92 60 94 50 94 C40 94 28 92 28 80 C28 68 36 62 36 52 Z"/>', BLUE),
        ('<path d="M42 52 C40 38 36 30 32 24 M58 52 C60 38 64 30 68 24 M50 52 L50 20"/>', None),
        ('<path d="M24 22 C24 12 32 8 32 8 C32 8 40 12 40 22 C40 28 24 28 24 22 Z"/>', PINK),
        ('<path d="M60 22 C60 12 68 8 68 8 C68 8 76 12 76 22 C76 28 60 28 60 22 Z"/>', PEACH),
        ('<path d="M42 16 C42 6 50 2 50 2 C50 2 58 6 58 16 C58 22 42 22 42 16 Z"/>', BUTTER))),
    "W": ("Whale", (
        ('<path d="M12 60 C12 40 34 34 52 38 C70 42 78 52 80 60 C86 52 92 48 96 50 C92 56 92 64 96 72 C90 72 84 70 80 66 C76 80 54 86 36 84 C20 82 12 72 12 60 Z"/>', BLUE),
        ('<circle cx="30" cy="54" r="3"/>', None),
        ('<path d="M20 68 C34 74 50 74 62 68"/>', None),
        ('<path d="M44 32 C42 22 36 18 30 18 M44 32 C46 22 52 18 58 18 M44 32 L44 20"/>', None))),
    "X": ("Xylophone", (
        *((f'<rect x="{14 + 15 * i}" y="{22 + 5 * i}" width="12" height="{64 - 10 * i}" rx="3"/>',
           (PINK, PEACH, BUTTER, SAGE, BLUE)[i]) for i in range(5)),
        ('<path d="M44 14 L70 4 M56 18 L82 8"/>', None),
        ('<circle cx="72" cy="4" r="4"/>', PINK), ('<circle cx="84" cy="8" r="4"/>', BLUE))),
    "Y": ("Yarn", (
        ('<circle cx="46" cy="52" r="30"/>', PINK),
        ('<path d="M20 40 C34 48 56 48 72 38 M18 56 C34 66 60 66 76 54 M26 74 C40 80 58 78 68 72 M34 24 C40 40 44 62 42 82"/>', None),
        ('<path d="M74 66 C84 74 82 88 92 92"/>', None),
        ('<path d="M62 8 L90 36 M76 6 L96 26"/>', None))),
    "Z": ("Zeppelin", (
        ('<path d="M10 40 C10 26 34 18 56 18 C78 18 90 28 90 40 C90 52 78 62 56 62 C34 62 10 54 10 40 Z"/>', LILAC),
        ('<path d="M10 40 L2 26 L14 30 Z M10 40 L2 54 L14 50 Z"/>', PINK),
        ('<rect x="40" y="66" width="24" height="12" rx="4"/>', BUTTER),
        ('<path d="M44 62 L44 66 M60 62 L60 66 M24 40 L80 40"/>', None))),
}


def picture_svg(letter: str, size_in: float, stroke: str, colored: bool = False) -> str:
    """The letter's picture as an inline SVG (size_in square): outlines in `stroke`, white inside, or each shape
    in its crayon color when `colored` (the Sample file)."""
    _word, shapes = PICTURES[letter]
    parts = []
    for shape, color in shapes:
        fill = f"#{color}" if (colored and color) else ("#fff" if color else "none")
        parts.append(shape.replace("/>", f' fill="{fill}"/>', 1))
    return (f'<svg width="{size_in}in" height="{size_in}in" viewBox="-4 -4 108 108" style="flex: none; display: block;">'
            f'<g stroke="{stroke}" stroke-width="2.6" stroke-linejoin="round" stroke-linecap="round">'
            f'{"".join(parts)}</g></svg>')


def word(letter: str) -> str:
    return PICTURES[letter][0]
