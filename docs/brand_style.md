# Brand Style Guide: listing images

One layout system for every listing in your shop. Every listing looks like the same shop: the base, fonts,
title position and sizes, badges, seal, margins, footer and image order never change. **Only the product
content and ONE accent color change per product.**

- Board: render it with `.venv/Scripts/python -m bot.images.brand board --examples "<product>\02 Listing Images"`
- Code: tokens and the sequence in `bot/images/brand.py`; templates in `bot/images/templates/brand/`
  (`_base.html` + one file per slot). A product calls `brand.identity(accent, accent_deep)` and fills the 10 slots.

## 1. What makes a shop read as one brand

Common patterns among successful digital-download shops:
- the same background on every image;
- the title always in the same spot (top-center), with a one-line subtitle;
- one display serif plus one clean sans, nothing else;
- small stacked badges at the bottom-left of the thumbnail;
- large, centered real mockups with wide, even margins;
- the same image order in every listing.

## 2. The default style (change it to make it yours)

- a warm **cream** base;
- a tinted **stage** panel under the product;
- **Title Case** serif titles (Listing Serif, a renamed Playfair Display);
- gold-edged **accent badges**;
- a **seal** for the hero number;
- a gold-ruled footer with your shop name (`BRAND_NAME` in `.env`);
- one product **accent**.

### Canvas
- 3000 x 3000 px (laid out on a 1500 px canvas, rendered at 2x).
- **Margins:** 72 px (of 1500) on every side. Nothing touches the edges.

### Colors
| Token | Value | Use |
|---|---|---|
| Cream (fixed) | `#F6F0E6` | base of every image, with a soft light glow at the top |
| Ink (fixed) | `#2A2622` | titles, callout lines |
| Gold (fixed) | `#B7892F` | hairlines, seal ring, badge edge, subtitle separators, footer rules |
| Accent (per product) | e.g. sage `#6F8B71` | the one product color |
| Accent deep (per product) | e.g. `#3E5A46` | kicker, badges, seal, numbers, footer word |
| Stage tint (derived) | 24% accent over cream | the stage panel |

The accent comes from the brand palette, one per product: sage, terracotta, dusty blue, plum, forest
(see the board).

### Type (px on the 1500 canvas)
| Element | Font | Size | Style |
|---|---|---|---|
| Kicker | Jost SemiBold | 24 | uppercase, 7 px tracking, accent deep |
| Title, cover (01) | Playfair Display SemiBold | 128 | Title Case, 1 line (max 2), ink |
| Title, images 02-10 | Playfair Display SemiBold | 92 | Title Case, 1 line, ink |
| Subtitle | Jost Medium | 32 (cover) / 30 | 1 line, parts split by a gold `·` |
| Badge | Jost SemiBold | 27 | uppercase, 3 px tracking |
| Seal | Playfair 104 + Jost 21 | | number + uppercase label |
| Callout | Playfair 34 + Jost 23 | | title + one line |
| Caption | Jost SemiBold | 22 | under tiles and pages |
| Footer | Jost SemiBold | 19 | your shop name (`BRAND_NAME`), uppercase, 14 px tracking |

### Fixed positions
- **Title block:** top-center, starting 62 px from the top: kicker, title, subtitle. The same on all 10 images.
- **Stage:** a rounded panel (40 px corners) from 72 to 1428 px across, starting 400 px from the top on the cover
  and 330 px on the others, ending 128 px from the bottom. The product always sits on it.
- **Seal (cover only):** a 250 px circle in accent deep with a cream and gold ring, at the top-right, overlapping
  the stage corner. It holds the one hero number (e.g. "30 CHALLENGES").
- **Badges (cover; image 10 may use one):** at most 2, stacked at the bottom-left, 44 px from the left and 150 px
  from the bottom. Accent deep with a 9 px gold left edge and 10 px corners. Never over product text.
- **Footer:** gold rule, your shop name in capitals, gold rule, centered, 48 px from the bottom.
- **Mockups:** real renders only. Printed pages are white paper with a soft two-layer shadow; a fan is at most
  ±6°. Digital parts go on a clean laptop or tablet. Callouts are numbered cream cards with a 2.5 px ink line
  ending in an accent dot, and they point at real elements.

## 3. The fixed 10-image sequence

| # | Template | Shows | Layout |
|---|---|---|---|
| 01 | `cover` | Thumbnail | Big title; the product large on the stage (3 fanned pages or a device); seal top-right; 1-2 badges bottom-left |
| 02 | `included` | Everything included | A grid of real page tiles with captions; a gold count chip at the stage's top edge |
| 03 | `signature` | The signature feature | One real page large on the left; 3-4 numbered callout cards on the right, lined to real elements |
| 04 | `device` | The digital part | The digital or editable version on a laptop or tablet; 3 feature chips under it |
| 05 | `showcase` | Inside pages | 3 real pages side by side, each captioned |
| 06 | `versions` | Versions and sizes | The same page in each size, color or version in a row, with labeled chips |
| 07 | `steps` | How it works | 3 numbered columns, each a real mini render plus one line |
| 08 | `closeup` | Close-up detail | A sharp macro crop of the filled Sample in a round lens, with 2 notes |
| 09 | `specs` | Print and use | A clean spec table: sizes, paper, apps, page count |
| 10 | `files` | What you get | One row per download file (icon, name, contents) plus an "Instant download" badge |

Rules for all 10 images:
- one message per image;
- the title readable at 300 px;
- only true claims, checked against the files;
- nothing clipped;
- no empty zones on the stage;
- the same wording style (Title Case titles, short subtitles split by `·`).

## 4. Check before "done"

- Put the new 01-03 next to the previous brand listing: same title spot, sizes, badges, footer and order.
  Only the accent and content should differ.
- The thumbnail at 300 px against the keyword's benchmark (`bot.daily thumb-compare`).
