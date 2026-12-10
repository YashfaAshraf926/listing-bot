# Listing Bot: rules for every product, every session

_Not affiliated with Etsy. "The owner" below means you, the shop owner using this bot._

These are the owner's permanent rules. They apply to every product type
(spreadsheets, Word documents, PDF printables) and to every future session.

## Priority

The owner's focus is 100% professional **source files** and **listing images**.
The owner writes titles, descriptions and prices. Keep `listing_ideas.md` basic;
don't spend effort improving it.

## Rule 1: Quality standard

Work as a senior product designer and senior Etsy listing designer whose
products are best-sellers. The bar: "a top-10 Etsy seller would be proud to
sell this".

### Source files (every page or tab)

1. Clear grid, consistent margins, nothing touching the edges. Pages are filled
   with balanced content: no big empty areas, no half-height sidebars or blocks.
2. At most 2 font families, a clear hierarchy, consistent sizes and spacing.
   Body text at least 10 pt in documents. No widows or orphans, no overflow, no
   cut words.
3. Consistent vertical rhythm. Letters and documents follow real
   business-format spacing.
4. Realistic sample data. The blank version has helpful guidance text. Every
   feature claimed in the images exists in the file.
5. Match or beat what top sellers include for this product type (pages,
   versions, sizes, color themes, guides). List them and check ours against
   them.
6. Test the real file:
   - xlsx: zero formula errors and it works in Google Sheets.
   - docx: it converts cleanly to Google Docs.
   - PDF: A4 and US Letter, fonts embedded, print-safe margins.
7. Brand: mature and premium, never childish.

### Listing images (all 10)

1. One clear message per image, a big headline readable at 300 px wide, and a
   layout clearly different from the others.
2. Real renders, sharp (rendered at 2x or more), never blurry, never cut
   mid-line, with padding inside every card or frame.
3. Callouts, badges and labels never cover product text.
4. Icons and wording match the product type. Never reuse wording from another
   product.
5. Consistent margins and alignment, a balanced composition, no big empty
   zones, nothing touching the edges.
6. Only true claims, checked against the actual file.

### Quality Gate (PERMANENT, every listing)

All 10 images of every brand-style listing (Rule 3) are checked on a 300 px copy (`bot/images/render.py: quality_gate`; the build stops
on a failure):
- the product (pages, cards, photo, callouts) covers at least 75% of the frame (inside the 72 px margins, between
  the title block and the footer);
- no empty (flat, product-free) area is larger than 15% of the image;
- every key text (headline, subtitle, badges, seal, chip, captions, callout titles) is at least 28 px on the
  1500 px canvas (5.6 px at 300 px).

Look at the 300 px render (`thumbnail_vs_benchmark.png`) before showing the owner.

### Mandatory self-review before "done"

Render every page and all 10 images, and look at each one at full size and at
300 px. Check for:
- empty space
- clipping or overflow
- overlaps
- elements touching the edges
- alignment
- blur
- wrong icons or wording
- an unbalanced layout
- false claims

Fix, re-render and repeat until there are zero issues. Write `qa_report.md` in
the product folder. Only then report to the owner.

## Rule 2: Folder structure (all existing and future products)

One folder per product, named after the product in Title Case, for example
`output\Resume & Cover Letter Template\`:

```
01 Source Files\Blank\    all blank files: US Letter + A4, every version and color
01 Source Files\Sample\   all filled sample files
02 Listing Images\        only the final 10, numbered in upload order: 01_<name>.png ... 10_<name>.png
03 Video\                 Listing_Video.mp4
04 Hero Images\           hero.png, hero_full.png
05 Buyer Download\        Thank You For Purchase.pdf (the file the buyer downloads on Etsy)
06 Notes\                 links.txt, listing_ideas.md, qa_report.md
START HERE.txt            plain-English guide (see below)
_work\                    the bot's intermediate files (renders, previews, checks)
```

`START HERE.txt` is in every product folder. In plain English it gives:
- the product name and type
- the keyword, KD and monthly searches
- the status
- what each folder contains, listing the real files

The pipeline rewrites it at the end of every run, including failed runs.

Google Drive mirrors the same structure (`Listing Bot Products\<Product Name>\...`):
- Uploads move files from older layouts into place instead of re-creating them,
  so buyer `/copy` links and shared-folder links never change.
- For printables, `01 Source Files\Blank` is the buyer's shared view-only folder.

The structure is defined once in `bot/layout.py`. Every builder and stage uses
it, and `tests/test_layout.py` checks every product type against it.

## Rule 3: Brand Style (PERMANENT; replaces "Unique Listing Identity")

All listings must look like the same brand. Only the product content and ONE accent color change.
The guide is `docs/brand_style.md`; render the board with `python -m bot.images.brand board`.

- **One layout system:** use `bot/images/brand.py` (`brand.identity(accent, accent_deep)`) and the shared
  templates in `bot/images/templates/brand/`. Never write per-product image templates or a new identity.
- **Fixed for every listing:**
  - the cream base `#F6F0E6`, the tinted stage and gold details;
  - Playfair Display titles + Jost labels;
  - the title block at the top-center, at the same sizes (cover 128 px, others 92 px, on the 1500 canvas);
  - the seal (cover, top-right);
  - badges (max 2, stacked bottom-left, never over product text);
  - 72 px margins;
  - the footer with the shop name (`BRAND_NAME` in `.env`).
- **Per product:** one accent from the brand palette (sage, terracotta, dusty blue, plum, forest…),
  its deep shade, and the content (real renders, true numbers).
- **Fixed 10-image sequence:** 01 cover, 02 included, 03 signature, 04 device, 05 showcase, 06 versions,
  07 steps, 08 closeup, 09 specs, 10 files. Same order and layouts for every listing.
- **Check before "done":** put the new 01-03 next to the previous brand listing and confirm the same title
  spot, sizes, badges, footer and order. Note the result in `qa_report.md`.
- Products built before this rule keep their images until they are rebuilt.

## Rule 4: Unique Source File Design

Every product's source file must look as if a top Etsy best-seller of that
product type designed it, and must be clearly unique compared with our other
products.

- **Study first:** before designing, study what the best-selling Etsy products
  of this type include and how they are laid out (structure, pages or tabs,
  features, navigation, extras). Our file must match or beat that.
- **Own design system:** each product gets
  - its own layout style;
  - its own header style;
  - its own accent color within the brand palette;
  - its own typography pairing.

  Don't reuse the Budget's or Resume's header bands, cards or page structure
  unless the product type truly needs them.
- **Premium touches:** add what top sellers of this type use, for example:
  - a cover or start page;
  - clear navigation (clickable tab links or an index);
  - an instructions page;
  - consistent icons;
  - print-ready pages;
  - thoughtful extras (notes, trackers, summaries).
- **Realistic sample data** for the product's real buyer, for example project
  tasks for a Gantt chart, or holidays and events for a calendar.
- **Top-seller comparison:** `qa_report.md` includes a table with the columns
  feature / typical top seller / ours. Every row must be equal or better.

## Rule 5: No AI mentions (PERMANENT)

Never mention AI, "AI-generated", Gemini, or any AI tool (ChatGPT, Midjourney, Claude, …)
in anything a buyer sees:
- source files (every page, tab, sheet, deck and file property);
- listing images and the video;
- the Thank You PDF and guides;
- descriptions, titles, tags and FAQ text in `listing_ideas.md`;
- file names, and Drive names buyers see.

`bot/language.py: ai_mentions()` is the check: `bot/ideas.py` refuses to write
`listing_ideas.md` with a mention, and `tests/test_no_ai_mentions.py` scans every
generator, template and existing `listing_ideas.md`. Owner-only notes (reports, art prompts
for the owner) are not buyer-facing.

Before any report, run `.venv/Scripts/python -m bot.buyer_audit` (every product in `output\`): it scans
file names, PDF, Word, Excel, PowerPoint and ZIP text and `listing_ideas.md` for AI mentions, and checks
`05 Buyer Download` (Rule 6). Fix every ✘ before reporting.

## Rule 6: The Etsy upload set and every report (PERMANENT)

- **`05 Buyer Download` is the final Etsy upload set only:**
  - at most 5 files, each under 20 MB;
  - Etsy-safe names: letters, numbers, hyphens and periods only (e.g. `Thank-You-For-Purchase.pdf`);
  - extras are bundled into logical ZIPs (e.g. one per size family).

  `bot.buyer_audit` checks all of this.
- **Printable-only products never get a Thank You PDF** (no Google file for the buyer: nothing converted to
  Docs/Sheets/Slides and no companion workbook). Their own files are the Etsy download, and image 10 lists only
  those. Products with a Google file keep the Thank You PDF (it carries the `/copy` link).
  Exception (owner): a printable whose files do not fit in 5 Etsy files sells a Drive folder: it sets
  `folder_download` and gets a Thank You PDF linking (Viewer only) to its Blank folder with ALL files.
  `bot.publish.is_direct_download` applies this; a builder without `buyer_files` sells its Blank files under
  Etsy-safe names (`copy_buyer_files`), or the Drive step stops with a clear error if they break Etsy's limits.
- **Every report** (DAILY_REPORT.md and the reply to the owner) **ends with**, in this order:
  1. the upload-ready title;
  2. the 13 tags;
  3. the price and the sale % (with the sale price);
  4. the full Etsy description (ready to paste);
  5. a section headed **UPLOAD THESE 5 FILES**, listing the files of `05 Buyer Download` with their sizes.

## Rule 7: Ideas, product models and the keyword check (PERMANENT)

- **Ideas come only from young shops that are selling:** `references\listing_queue.md`, built from the
  winning-models audit (`python -m bot.models_audit fetch` then `report` →
  `references\winning_models_audit.md`).
  - Never copy their art, titles or text.
  - Always use our brand style (Rule 3).
  - Build bigger and better than the competitor (BEAT LISTs).
- **Keywords:** nano keywords only, see Rule 8 (it replaces the old long-tail rule).
- **Look:**
  - real photo mockups: the owner's photos in `assets\<product>\`, with our real pages placed by
    `bot/images/photo_mockup.py`;
  - colorful product pages (e.g. one soft pastel per page or section). Never a plain one-color look.
- **Skip these models:** resale-rights / PLR / MRR bundles, and crochet, knitting or sewing patterns.
- **Skip trademarked names** (characters, shows, brands, e.g. "rescue pups") and ideas whose season has
  passed: remove them from the queue for good (`bot.keyword_variants.remove_ideas`, which also marks them
  used so the audit never re-adds them).
- **Keyword check before building:** the Rule 8 nano check (write the numbers in the report). If no nano
  variant passes, take the next idea in the queue.
- **Used keywords:** every built keyword is marked with `python -m bot.daily used "<keyword>"`.

## Rule 8: NANO KEYWORDS ONLY (PERMANENT; replaces the Rule 7 long-tail rule)

- **Definition:** the main keyword is a 4-6 word exact buyer phrase: product + style/format + use/size
  (e.g. "watercolor recipe card 4x6 printable"). Never a 1-3 word head term as the main keyword.
- **Nano criteria** (all must pass; `bot/keyword_variants.py: nano_check`, Etsy API, relevance order):
  - Etsy competition (result count) under 5,000, preferably under 2,000;
  - views 500+: the average total views of the first 100 results (no per-month scaling), each listing counted at
    most 15,000 so one viral listing cannot decide; calibrated within 25% of the owner's RankKW numbers
    (`tests/test_keyword_variants.py`, `tests/data/rankkw_calibration.json`);
  - favorites/views over 1% and average price over $2 (top 25 results);
  - stable: not a one-occasion keyword unless the occasion is 6+ weeks away (the API has no trend data);
  - proof it sells: at least 3 of the top 10 from a shop at most 7 months old, or from a shop with sales whose
    listing was first published in the last 7 months (the API has no per-listing sale dates: this is the proxy);
  - US/UK/CA/DE buyers: not in the API; note the owner's RankKW numbers when given.
- **Owner's rules per idea** ("notes" in `references\nano_seeds.json`, e.g. trademark limits) are copied into the
  plan and the 3 PM build prompt.
- **Per idea:** 5-8 nano variants (written in `references\nano_seeds.json`, keyed by the competitor URL; ideas
  without seeds get variants generated from the competitor's title and tags), each checked with
  `.venv/Scripts/python -m bot.daily variants "<keyword>"`. Keep the best passing one as the main keyword
  (competition under 2,000 first, then the most views) plus 2 backups. Never a phrase naming a platform we
  don't sell (Canva, PSD). Remove the idea when no variant passes.
- **Whole queue:** `.venv/Scripts/python -m bot.daily variants --queue` rewrites every open row to its main
  keyword, removes ideas with no pass (marked used) and writes `references\keyword_variants.md`. Planned
  listings are never removed. Run it after every queue refresh.
- **9 PM plan:** `plan-night` uses Rule 8 only: each idea is planned under its nano main keyword, checked by the
  nano check, with the comparison table, the title start and the 13 tags in `next_day_plan.md`.
- **Exceptions:** a planned listing with no passing nano variant gets `rule8_exception` in
  `data\next_day_plan.json`; the 3 PM run does not build it until the owner says OK (`owner_ok: true`).
- **SEO placement** (`seo()`; also for `listing_ideas.md` and every report):
  - the full nano keyword is the first words of the title;
  - 13 tags of at most 20 characters, built from the keyword's pieces (compounds such as "google docs" kept
    whole) and close nano variants;
  - the description's first line repeats the nano keyword naturally.

## Rule 9: DEMAND FIRST (PERMANENT; the main keyword rule, replaces Rule 8's 4-6 word main keyword)

- **Main keyword = a NANO keyword (owner, Dec 1, 2026):** the MOST SPECIFIC 3-4 word phrase with real Etsy
  Marketplace Insights demand:
  - searches >= 300 per month;
  - conversion High, Very high or Typical (never Low or Very low);
  - it matches the product exactly; among equally specific candidates, the best searches / results ratio.
  - Never a broad 2-word head term as the main keyword (e.g. "baby shower games", "budget planner"): head terms
    go in the tags only.
  - The title starts with the main keyword; the description's first line repeats it.
- Long 4-6 word phrases usually have 0 real searches (e.g. "botanical junk journal inserts printable" = 0,
  "galentines day party games bundle" = 0): use them only in the title and tags, never as the main keyword.
- **Tags:** the next 12 best related keywords with real Insights data, each <= 20 characters.
- **Data is saved, never re-checked:** `references\insights_data.md` (keyword | searches/mo | results | conversion |
  date | seed).
- **Where the numbers come from (Rule 12):** Marketplace Insights is an Etsy page, so the bot never opens it. The owner
  pastes the numbers in chat; when a check needs them, list the exact keywords to look up (at most 6 per round) and
  wait. Result counts may come from the official Etsy Open API.

## Rule 10: SALES PROOF (PERMANENT)

- An idea passes only if at least 3 competitor listings (<= 6 months old, Star Seller preferred) show 7-day sales >= 3
  or 30-day sales >= 10.
- **Where the numbers come from (Rule 12):** sales numbers are seen only by the owner (e.g. eHunt in their own
  browser): the bot lists the exact listings (official Etsy Open API: listing ID, title, shop, age) and the owner
  pastes the numbers. The API's own signals (listing age, shop sales, favorites) are a proxy only, never a pass.
- Save every check in `references\ehunt_data.md` (listing | shop | age | 7-day | 30-day | tags | date | source).
- **Per listing:** `references\keywords\<listing>.md`: the main keyword, the 13 tags, all related keywords, and
  copy-listing candidates: a related keyword with >= 1,000 searches and a different buyer or angle gets a copy listing
  with the same files but a new title, tags, thumbnail, image order and description (never identical; at most 2 copies).
- No browser research on Etsy (Rule 12).

## Rule 11: NO TRADEMARKED NAMES (PERMANENT)

- No trademarked game or brand name in any listing: source files, file names, listing images, video, title, tags,
  description, Thank You PDF. E.g. Pictionary, Mad Libs, Price Is Right, Scrabble, Jeopardy, Family Feud, and
  brands or characters (Disney, Winnie the Pooh, Grinch, Pampers…). Bingo, trivia, charades, word search,
  crossword and scavenger hunt are generic and fine.
- Use generic names: "Guess the Price", "Baby Emoji Quiz", "Baby Story Fill-in".
- `bot/language.py: trademark_names()` is the check: `bot/ideas.py` refuses to write `listing_ideas.md` with one,
  `bot.buyer_audit` flags it in every buyer file, and `tests/test_no_trademarks.py` scans every generator, template,
  `listing_ideas.md`, `references\next_day_plan.md` and `references\keywords\*.md`. Add new names to the list.

## Rule 12: OFFICIAL ETSY API ONLY, NO BROWSER ON ETSY (PERMANENT; owner, Dec 1, 2026)

- Etsy's API Terms (June 2025) prohibit automated systems and browser extensions from accessing or scraping Etsy data
  without Etsy's written permission.
- **Never** use the Chrome browser tools (or any browser automation, scraper or extension) on any etsy.com page: Shop
  Manager, Marketplace Insights, search, listings, shops, stats.
- Etsy data comes **only** from the official Etsy Open API (read-only, `bot/etsy.py` and the commands built on it)
  and the owner's local files.
- Data only the owner can see (Insights searches and conversion, Shop Manager stats and visits, sales from eHunt or
  similar): ask the owner to paste it, listing exactly what to look up (keyword, listing ID, which numbers), and
  note "owner-pasted" with the date where it is saved.
- Rules 9 and 10 follow this rule.

## Rule 13: DESIGN APPROVAL FIRST (PERMANENT; owner, Dec 1, 2026)

- For every new listing, before building any pages, PDFs or images 02-10, build ONLY:
  - a draft thumbnail (image 01);
  - a side-by-side with the top-selling competitor's thumbnail (competitor images through the official Etsy Open
    API only, Rule 12): `06 Notes	humbnail_vs_benchmark.png`.
- Then STOP and wait for the owner's OK.
- The owner's taste: rich, full, colorful collage thumbnails like top sellers (9-12 real pages around a hero cover),
  deep theme colors + gold, never pale, empty or plain cream/white.
- Only after the OK, build the full product (then R6 preview, images 02-03, as before).
- If the owner rejects it, change the design and show only the thumbnail again. Never rebuild a full product to show
  a design change.
- The Quality Gate's richness check (`bot/images/render.py`) must pass on the draft thumbnail.

## Rule 15: MODEL THUMBNAIL FIRST (PERMANENT; owner, Dec 3, 2026)

Before designing any thumbnail or listing image, for every listing:

1. **Top 10 (for study only, never the model by itself):** use only the official Etsy Open API (read-only; never a browser on etsy.com, Rule 12) to get the
   top 10 active listings for the exact main keyword, sorted by relevance, and download their main images:
   `.venv/Scripts/python -m bot.model_pick fetch "<keyword>"` (saves `references\<keyword>\model\`).
2. **Sales:** check their sales on ehunt.ai (within the free limits) and save the numbers in
   `references\<keyword>\model\` and `references\ehunt_data.md`. A number without proof is labeled
   **UNVERIFIED**.
3. **Pick the MODEL only from PROVEN sellers (owner, Dec 3, 2026):** the model must be a listing with proven
   sales that passed Rule 10 (7-day sales >= 3 or 30-day sales >= 10), taken from `references\ehunt_data.md` or a
   new eHunt check. NEVER pick it by API relevance, views or favorites alone. Among the proven listings, pick the
   one with the highest recent (7-day) sales. If no proven seller exists, say so and ask the owner; build nothing.
   - `.venv/Scripts/python -m bot.model_pick proven "<keyword>" <id>:<7-day>:<total>:"<source>" ...` gets each
     proven listing's main image through the official Etsy API by listing ID;
   - `.venv/Scripts/python -m bot.model_pick board "<keyword>" "<product>" <listing_id> "<reason>"` saves
     `06 Notes\model_board.png` (the proven listings with their sales, the model marked, the reason). It refuses
     a model without proven Rule 10 sales.
4. **Build our thumbnail on the model:** follow its layout, composition, text size, color mood and number of
   elements, with only our own art from `assets\<product>\`. Never copy its art, text or photos. Never use the old
   fixed template (title band at the top, scattered pages, a bottom strip) unless the model uses that layout.
5. **Compare:** save `06 Notes\model_vs_mine.png` side by side:
   `.venv/Scripts/python -m bot.model_pick compare "<keyword>" "<product>"`.
6. Then Rule 13: STOP for the owner's OK.

## DAILY SYSTEM: 2 listings per day (PERMANENT; replaces the old 3 PM reminder)

1. **9 PM, scheduled task "Listing Bot Night Plan"** (`auto\run_night.bat` →
   `.venv/Scripts/python -m bot.daily plan-night`):
   - takes the next 2 ideas from `references\listing_queue.md` under their Rule 8 nano keyword (nano check);
     if the Etsy API is unavailable (e.g. the daily limit), it plans them with the check pending and the
     3 PM run checks them before building;
   - writes `references\next_day_plan.md` with both ideas, their numbers and READY Gemini prompts for all
     art, including the photo mockup backgrounds (aspect ratio, exact file names, exact folder
     `assets\<product>\`);
   - shows the notification "Tomorrow's art list is ready".
   - a run that starts late, after midnight and before noon (the PC was off or asleep at 9 PM), plans for the same
     day and never replaces today's saved plan (`plan_day`), so the 3 PM build still finds it.
2. **The owner makes the art** and saves it under the exact names in `assets\<product>\`.
3. **3 PM, scheduled task "Listing Bot Daily Listing"** (`auto\run_daily.bat` →
   `.venv/Scripts/python -m bot.daily afternoon`): for each planned listing whose art is complete (or
   needs none), it starts Claude Code headless (the bundled `claude.exe`, limited to the allow-list in
   `.claude/settings.json`). Each run builds the product and the preview (thumbnail + 2 images), then stops.
   - Then it notifies "2 previews ready".
   - If art is missing, it notifies which files are missing and builds nothing for that listing.
   - It logs to `logs\afternoon_YYYY-MM-DD.txt`.
4. **After the owner replies OK** in chat: finish images 04-10, the video, Drive and the report.
5. **Listing finished → mark it done (PERMANENT):** as soon as a listing is finished (Drive upload done), run
   `.venv/Scripts/python -m bot.daily done "<keyword>"` (the pipeline also does it when a product reaches "done").
   It marks the keyword used, sets its row in `references\listing_queue.md` to "✔ done", removes it from
   `data\next_day_plan.json` and clears the plan lock when nothing is left, so the 9 PM task plans new ideas.
   A locked (chat-approved) plan is never replaced until every listing in it is done; the 9 PM task only rolls it
   forward to the next day (`roll_forward`).

The owner may still send `Daily listing: <keyword> | <URL>` in chat; build that the same way.

For each listing (a planned idea, or the owner's `Daily listing:` message), do the steps
below. **Never ask the owner anything during a run:** decide by these rules and write
each decision in the report.

**Command style:** run commands from the project folder without `cd` (e.g.
`.venv/Scripts/python -m bot.run ...`). Only the allow-list in `.claude/settings.json`
works without prompts.

**Owner input:** run `.venv/Scripts/python -m bot.daily set-input "<keyword>" "<URL>"`.
That writes it to `data\next_listing.txt` (line 1 = keyword, line 2 = competitor URL), so
an interrupted run can be resumed.

0. **Drive first:**
   - Run `.venv/Scripts/python -m bot.daily drive-check`. On day 6 after the last Google
     sign-in it prints "Drive login needed: double-click 'Drive Login' on your Desktop (…)" and shows a
     notification; put that line at the top of today's DAILY_REPORT.md.
   - Run `.venv/Scripts/python -m bot.daily pending-upload`. It uploads products whose Drive
     step failed on an earlier day; note the results in the report.
1. **Job:** the planned idea from `references\next_day_plan.md` (keyword + competitor URL from the
   queue; its keyword check is in the plan), or the owner's keyword, used exactly as given. The
   competitor URL is the main benchmark. If the URL can't be read (`bot.daily next` shows a
   `warning`), note it and use the top 3 by sales. Run
   `.venv/Scripts/python -m bot.daily used "<keyword>"` once you start building.
2. **Competitors (official Etsy API only, read-only; never scrape Etsy pages):**
   - Run `.venv/Scripts/python -m bot.daily research "<keyword>"`, adding `--url "<URL>"`
     when the owner gave one. It saves to `references\<keyword>\`:
     - the benchmark: the owner's listing, otherwise the top seller;
     - the top 3 by sales (shop sales, then favorites; the API has no per-listing sales);
     - all their listing images (`01.jpg` is the thumbnail);
     - `competitors.json` and an `analysis.md` skeleton.
   - Look at every photo of the benchmark and the top 3. Study the thumbnail style,
     colors, art, title text, page count, features and price.
   - Complete `analysis.md` with a BEAT LIST in two parts:
     - **features:** every feature and count to match or exceed, plus 2 extras none of
       them have;
     - **visual appeal at 300 px:** title size, product size, colors, art, badges, and
       professional look.
3. **Build:** pick the best format for the keyword. Produce:
   - source files: Blank + Sample + hero (a new product type gets its own module, design
     system and tests);
   - 10 listing images and the video;
   - Drive upload + Thank You PDF;
   - `listing_ideas.md`: 3 titles, 13 tags, a price suggestion and a full description.

   Follow every rule in this file, and these:
   - **Visual rule (most important):** buyers choose by the first image. At 300 px, our
     thumbnail (listing image 01) must be at least as bright, bold and eye-catching as the
     benchmark's:
     - a big bold title;
     - the product shown large;
     - strong colors;
     - 1-2 badges (e.g. "With US Holidays 2027").

     Professional, never childish, never copied.
   - **Colorful pages and photo mockups (Rule 7):** soft color per page or section, and listing
     images on the owner's photos from `assets\<product>\` with our real pages placed in perspective.
   - **Illustrations** (calendars, planners, kids, seasonal and similar products): use the
     owner's art from `assets\<product>\` if it exists. If not, build with code-drawn
     art and put 12 ready-to-paste Gemini prompts in the report, so the owner can make
     art for a v2.
   - **Etsy file limits:** at most 5 digital files per listing, each under 20 MB.
     - Check with `.venv/Scripts/python -m bot.daily etsy-files "<product>"` (it checks
       `05 Buyer Download`; list other files after the product name if those are
       uploaded instead).
     - If over the limit, compress or merge (e.g. a ZIP) and check again.
4. **Self-QA loop** (mandatory, at most 3 rounds):
   a. Recalculate: 0 formula errors, no "###", and no clipped text. That includes text next
      to cells holding "" formulas, which block overflow in Excel.
   b. Open and look at every image (`python -m bot.qa`, then read the renders). Fail an image
      on:
      - cut text;
      - mostly empty panels;
      - text unreadable at 400 px;
      - a claim not visibly true;
      - a layout that repeats another image.
   c. Art: zoom in on the art edges and fail on white halos or fringes. Art must never cover
      dates, text or writing space.
   d. Thumbnail vs benchmark: run
      `.venv/Scripts/python -m bot.daily thumb-compare "<product>" "<keyword>"`. It saves
      `06 Notes\thumbnail_vs_benchmark.png` at 300 px. Look at it: ours must win or tie on
      every visual-appeal row of the BEAT LIST.
   e. Both BEAT LISTs (features and visual appeal) are all ✔; `etsy-files` passes.
   f. Fix, re-render, re-check. Never write "fixed" unless it is re-verified in the file and
      in the image.
5. **Report:** write `output\<product>\DAILY_REPORT.md`.
   - Summary at the top (max 15 lines):
     - product;
     - keyword and competitor link (from the owner);
     - benchmark (shop, sales, price) and our suggested price;
     - both BEAT LISTs ✔/✘;
     - QA results, including the thumbnail comparison;
     - files to upload, with their final sizes;
     - the Drive link.
   - Below the summary:
     - the keyword check numbers (Rule 7);
     - the 12 Gemini prompts, if code-drawn art was used;
     - the ending required by Rule 6: title, 13 tags, price + sale %, the full Etsy description,
       and **UPLOAD THESE 5 FILES**.

   Then:
   - if the build succeeded, run `.venv/Scripts/python -m bot.daily clear-input`;
   - run `.venv/Scripts/python -m bot.daily notify "Listing ready: <product>"`, and commit.
6. **On failure** (API error, usage limit): finish everything else, write the problem in the
   report, and tell the owner what is left. Do not clear `data\next_listing.txt`.
   - **Expired Drive sign-in:** build everything else, then run
     `.venv/Scripts/python -m bot.daily pending-add "<keyword>"`. The next listing run
     uploads it after the owner double-clicks "Drive Login" (Desktop, or
     `Drive Login.bat` in the project folder).

**Build rules (every listing):**
- **R1 Build once:** before building anything, study the benchmark's listing images
  (official Etsy API) and write a short DESIGN PLAN in `references\<keyword>\plan.md`:
  - page look (full-page art or minimal), colors, how full the pages are;
  - thumbnail layout and text sizes;
  - the art needed.

  The plan must match or beat the benchmark's visual richness and clarity: if top sellers
  use full-page colorful art and bold numbers, we do too. Then build once and fix in at
  most 2 QA rounds. Never rebuild parts that already pass.
- **R2 Art first:** if the plan needs illustrations and `assets\<product>\` has none, do
  NOT build a weak version. Stop after the plan, write ready art prompts (with aspect
  ratio and file names) in DAILY_REPORT.md, and tell the owner the art is needed.
- **R3 Save usage:** reuse existing code, renders and assets; re-render only what changed;
  keep reports short.
- **R4 Clarity:** all text on product pages must be clearly readable when printed and at
  400 px in listing images: no thin, tiny or pale text.
- **R5 No questions:** never ask the owner anything during runs; decide by these rules.
- **R6 Preview first:** build the source files and listing images 01-03 only
  (`python -m bot.listing_media preview "<keyword>" --count 3`), write the report, commit, then STOP
  until the owner says OK. Images 04-10, the video, Drive and `listing_ideas.md` come after.

**Hard limits:**
- Never publish to Etsy.
- No paid APIs.
- Keys never appear in chat, logs or git (do not read `.env`).
- No `git push`.

## Standing rules from earlier sessions

- **Google:** OAuth with the `drive.file` scope only; never ask for the owner's
  Google password.
- **Sharing:** "Anyone with the link: Viewer" plus a `/copy` link for every
  product (PDFs: a view-only folder). Never give Editor access.
- **Language:** US English everywhere (files, images, docs).
- **Engineering:**
  - Never hardcode secrets. Use `.env` and keep `.env.example` current; never
    commit `.env`.
  - Validate inputs.
  - Handle errors with clear messages for the owner and logs for developers.
  - Clean, reusable modules: no placeholder code, no hacks.
- **Tests:** every feature has tests, run in `.venv`. Never delete a failing
  test; fix the code.
- **Git and docs:** small, focused git commits; keep `README.md` current.
  Commit products directly to `master` (no feature branches). Never push.
- **Agreements:** rental and lease agreements need a clear "not legal advice,
  laws vary by state, review with a local attorney" disclaimer, and must never
  claim "legally binding" or "valid in all states".
