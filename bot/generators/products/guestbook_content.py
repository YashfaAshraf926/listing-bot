"""Baby Shower Guest Book Printable: an ABC coloring guest book (Baby's First ABC Book) in the same 3 themes as the
Baby Shower Games Bundle (one source of truth).

Guests color one big outline letter each, write what it stands for and a wish (or draw something), and sign it;
the pages become the baby's first ABC book. In 3 color themes (Sage Botanical, Blush Bow, Dusty Blue Clouds) and
2 paper sizes (US Letter, A4), with an editable Google Slides deck per theme and size (baby's name, date, signs).

The theme colors, fonts and art are the games bundle's (babyshower_content / babyshower_art): the two products
make a matching set.
"""
from __future__ import annotations

from dataclasses import dataclass

from bot.generators.products import babyshower_content as bc

PRODUCT_NAME = "Baby Shower Guest Book"
STEM = "Baby-Shower-Guest-Book"
ART_FOLDER = bc.ART_FOLDER          # the games bundle's art and photos (a matching set)
THEMES, BY_THEME, PAPERS, LETTER, A4 = bc.THEMES, bc.BY_THEME, bc.PAPERS, bc.LETTER, bc.A4
CARD57 = bc.Paper("5x7", "5 x 7 in", 5.0, 7.0)
CARD46 = bc.Paper("4x6", "4 x 6 in", 4.0, 6.0)
PRINT_PAPERS = (LETTER, A4, CARD57, CARD46)       # print PDFs; the Google Slides decks: PAPERS (US Letter + A4)
SMALL = frozenset({"5x7", "4x6"})                 # mini books: the same pages, scaled; no signs (they are 8x10 / 5x7)
INK, MUTED = bc.INK, bc.MUTED
FONTS = {**bc.FONTS, "letter": "Rubik-Bold.ttf"}        # Rubik Bold: round, open outline letters to color
SLIDES_FONTS = bc.SLIDES_FONTS
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
CARD_W, CARD_H = bc.CARD_W, bc.CARD_H
SIGN_W, SIGN_H = bc.SIGN_W, bc.SIGN_H

# "A is for ..." examples (sample file, listing images): baby words for every letter
EXAMPLES = dict(zip(LETTERS, (
    "Adventure", "Bedtime stories", "Cuddles", "Daydreams", "Every little giggle", "First steps", "Grandma's hugs",
    "Happy feet", "Imagination", "Jumping in puddles", "Kisses", "Lullabies", "Moonlight", "Naps", "Our love",
    "Peekaboo", "Quiet mornings", "Rainbows", "Sunshine", "Teddy bears", "Umbrella walks", "Very loved",
    "Wonder", "eXtra snuggles", "Yummy snacks", "Zoo trips")))
SAMPLE_WISHES = ("May every day be full of adventure", "and every night end with a story.")
SAMPLE = dict(baby="Baby Carter", date="June 14, 2027", guest="Aunt Rose")


@dataclass(frozen=True)
class Page:
    key: str
    kind: str            # cover | title | how | sign | signs57 | write | draw | wishes | end
    title: str
    letter: str = ""
    part: int = 0
    tint: int = 0

    @property
    def marker(self) -> str:
        return f"ZVGB:{self.key}:"


def _pages() -> tuple[Page, ...]:
    pages = [Page("cover", "cover", "Cover"), Page("title", "title", "Title Page"), Page("how", "how", "How to Use"),
             Page("sign", "sign", "Guest Book Sign, 8 x 10 in"), Page("signs57", "signs57", "Signs, 5 x 7 in")]
    pages += [Page(f"write-{ch}", "write", f"{ch}: Color and Write", ch, tint=i % 7) for i, ch in enumerate(LETTERS)]
    pages += [Page(f"draw-{ch}", "draw", f"{ch}: Color and Draw", ch, tint=(i + 3) % 7) for i, ch in enumerate(LETTERS)]
    pages += [Page(f"wishes-{i + 1}", "wishes", "Wishes for Baby", part=i, tint=i) for i in range(4)]
    pages += [Page("end", "end", "The End")]
    return tuple(pages)


PAGES = _pages()
BY_PAGE = {p.key: p for p in PAGES}
PAGE_COUNT = len(PAGES)
SIGN_KINDS = frozenset({"sign", "signs57"})


def pages_for(paper) -> tuple[Page, ...]:
    """The pages of one paper size: the mini books (5 x 7, 4 x 6 in) leave out the signs."""
    return tuple(p for p in PAGES if not (paper.key in SMALL and p.kind in SIGN_KINDS))
LETTER_PAGES = sum(1 for p in PAGES if p.kind in ("write", "draw"))
SIGN_COUNT = 3                      # one 8 x 10 in + two 5 x 7 in
WISH_PAGES = sum(1 for p in PAGES if p.kind == "wishes")


def page_number(key: str, paper=None) -> int:
    pages = pages_for(paper) if paper else PAGES
    return next(i for i, p in enumerate(pages, start=1) if p.key == key)


HOW_TO = (("1", "Personalize", "Open your Google Slides copy (link in the Thank You PDF) and type the baby's name and "
                               "the date on the cover, title page and signs. Free, no Canva needed."),
          ("2", "Print", "Print the letter pages you like (color and write, or color and draw) at 100% on 24 to "
                         "32 lb paper or card stock. Print the sign and set out crayons or colored pencils."),
          ("3", "Color and sign", "Each guest picks a letter, colors it in, fills in what the letter is for and "
                                  "signs the page."),
          ("4", "Make the book", "Put the pages in order behind the cover and title page, then hole-punch them for a "
                                 "binder or bind them at a print shop: the baby's first ABC book."))
