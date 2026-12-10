# Listing Bot

Made by Yashfa Ashraf.

> **Not affiliated with Etsy.** "Etsy" is a trademark of Etsy, Inc. This is an independent, free tool that
> uses the official Etsy Open API with your own key. It never logs in to Etsy and never publishes for you.

---

## Beginner guide

### What the bot does (in 5 lines)

1. You give it a keyword and a competitor's Etsy link.
2. It studies the top listings through the official Etsy API and writes art prompts for Gemini.
3. You make the art in Gemini and save it in the `assets` folder.
4. It builds the product files (PDF, Word, Google Sheets/Slides), 10 listing images, a video, a title, 13 tags and a description.
5. You check everything and upload it to Etsy yourself.

### Checklist: what you need

- [ ] A **Windows or Mac computer** (the scheduled "daily" scripts are Windows-only; everything else works on both)
- [ ] **Cursor** (free code editor): https://cursor.com
- [ ] A **paid Claude plan with Claude Code** (Pro or Max): https://claude.com/product/claude-code
- [ ] **Python 3.12**: https://www.python.org/downloads/ (on Windows, tick "Add Python to PATH")
- [ ] **Git**: https://git-scm.com/downloads
- [ ] A free **GitHub account**: https://github.com
- [ ] An **Etsy seller account** and **your own Etsy API key**: https://www.etsy.com/developers (create an app, wait for approval)
- [ ] A free **Gemini account** for art: https://gemini.google.com
- [ ] A free **eHunt account** for sales proof: https://ehunt.ai
- [ ] Optional: **LibreOffice** (free, for Word/Excel/PDF checks) and **ffmpeg** (free, for the listing video)

### Setup, step by step

1. **Download the bot.** Open a terminal (Windows: "Command Prompt" or "PowerShell"; Mac: "Terminal") and type:
   ```
   git clone https://github.com/YashfaAshraf926/listing-bot.git
   cd listing-bot
   ```
   (No Git? On the GitHub page click **Code → Download ZIP** and unzip it.)
2. **Open it in Cursor.** Cursor → **File → Open Folder** → choose the `listing-bot` folder.
3. **Install the requirements.** In Cursor open **Terminal → New Terminal** and type:

   Windows:
   ```
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   .venv\Scripts\python -m playwright install chromium
   ```
   Mac:
   ```
   python3 -m venv .venv
   .venv/bin/python -m pip install -r requirements.txt
   .venv/bin/python -m playwright install chromium
   ```
4. **Fill in your `.env` file.** Copy `.env.example` and name the copy `.env`. Open it and paste your own
   Etsy keys after `ETSY_API_KEYSTRING=` and `ETSY_SHARED_SECRET=`, and your shop name after `BRAND_NAME=`
   (it appears in the footers and seals of your images and files). Leave the rest empty for now.
   Your `.env` stays on your computer. Never send it to anyone.
5. **Run the first test.**

   Windows: `.venv\Scripts\python -m pytest -q tests/test_layout.py`

   Mac: `.venv/bin/python -m pytest -q tests/test_layout.py`

   You should see a line ending in **passed**. To run every test (a few minutes), leave out `tests/test_layout.py`.
6. **Start Claude Code** in Cursor (the Claude Code extension, or type `claude` in the terminal). It reads
   `CLAUDE.md`, the bot's rule book, by itself.

### Your daily workflow

1. **Give the keyword and competitor link.** In Claude Code, type:
   `Daily listing: recipe binder printable | https://www.etsy.com/listing/...`
2. **The bot researches and gives you art prompts.** It studies the top listings through the Etsy API and
   writes a design plan and ready-to-paste Gemini prompts, with the exact file names and folder.
   If it asks for numbers only you can see (Etsy search numbers, eHunt sales), look them up and paste them.
3. **Make the art in Gemini.** Paste each prompt into Gemini, download the images and save them under the exact
   names in `assets\<product>\`. Then tell Claude Code "art is ready".
4. **The bot builds the listing.** First a draft thumbnail next to the competitor's, for your OK. After your OK:
   the source files (blank + sample, US Letter + A4), 10 listing images, the video, and the title, 13 tags
   and description. Everything is saved in `output\<Product Name>\`.
5. **Check and upload it yourself.** Open `output\<Product Name>\START HERE.txt`, check the files and images,
   and upload them to Etsy yourself. The bot never publishes anything to Etsy.

### Rules (please follow them)

- **No trademarks.** No brand, show, character or game names (for example Disney, Pictionary, Jeopardy),
  not in files, images, titles or tags. The bot checks this, but you are responsible.
- **No copying competitors.** Study them, never copy their art, photos, titles or text. Make your own,
  bigger and better.
- **Never share your keys.** Your `.env`, `credentials.json` and the `.secrets` folder are private. Never post
  them, send them on WhatsApp or upload them to GitHub (the `.gitignore` file already keeps them out).
- **Official Etsy API only.** Never use scrapers or browser bots on etsy.com. It is against Etsy's terms.
- **No AI mentions in anything buyers see**, and check every claim in your images is true.

### Sample listing images

Made with this bot (our own designs and art):

| | |
|---|---|
| ![Christmas train activity book: thumbnail](docs/images/sample-christmas-activity-book.jpg) | ![Christmas train activity book: 48 pages inside](docs/images/sample-christmas-train-48-pages.jpg) |
| ![Christmas train activity book: coloring pages and posters](docs/images/sample-christmas-train-coloring-posters.jpg) | ![Christmas wreath craft: on your door](docs/images/sample-christmas-wreath-on-your-door.jpg) |
| ![Wedding seating chart template](docs/images/sample-wedding-seating-chart.jpg) | ![Junk journal illusion pockets: thumbnail](docs/images/sample-junk-journal-illusion-pockets.jpg) |

The footer shows your own shop name (`BRAND_NAME` in `.env`); these examples use the default, "Your Shop Name".

### FAQ

**Does it publish to Etsy for me?**
No. It only reads public data through the official API. You upload every listing yourself.

**Does it cost money?**
The bot is free (MIT license). You need a paid Claude plan for Claude Code. Etsy, Gemini, eHunt, GitHub,
Python, Git, Cursor, LibreOffice and ffmpeg all have free options. The bot never uses paid APIs.

**I don't have an Etsy API key yet. Can I still try it?**
Yes. Building files from the existing product types works without keys:
`.venv\Scripts\python -m bot.run --keyword "printable calendar" --stage files`.
Research and keyword checks need your key.

**Where are my finished files?**
In `output\<Product Name>\`: `01 Source Files`, `02 Listing Images`, `03 Video`, `05 Buyer Download`
(the files to upload to Etsy) and `06 Notes`. `START HERE.txt` explains each folder.

**Can it make a product type it has never made?**
Yes. Claude Code writes a new product module following the rules in `CLAUDE.md`. That takes longer the first time.

**Do I need Google Drive?**
Only for products buyers edit in Google Sheets, Docs or Slides. Create a free Google Cloud "Desktop" OAuth key,
save it as `credentials.json` in the bot folder, and double-click `Drive Login.bat` (Windows).

**A test fails. What do I do?**
Copy the error into Claude Code and ask it to fix it. Most failures are a missing install step
(`playwright install chromium`, LibreOffice or ffmpeg).

**Can I change the brand name and colors?**
Yes. Set `BRAND_NAME` in `.env` for the name. For colors, edit `config.yaml` and the brand notes in `CLAUDE.md`
and `docs/brand_style.md`, or ask Claude Code to do it.

---

## For developers

| Path | What it is |
|---|---|
| `CLAUDE.md` | The rule book Claude Code follows (quality bar, folder layout, brand style, keyword and sales rules) |
| `bot/` | Python package: Etsy API client (`etsy.py`), research and daily system (`daily.py`, `daily_plan.py`), product generators (`generators/`), listing images (`images/`), video, Drive upload, QA and audits |
| `bot/generators/products/` | One module family per product type (`*_content.py`, `*_suite.py`, `*_listing.py`) |
| `bot/images/templates/brand/` | The shared 10-image listing layout (see `docs/brand_style.md`) |
| `tests/` | pytest suite: run `python -m pytest -q` |
| `auto/` | Windows Task Scheduler scripts for the 9 PM plan and 3 PM build (optional) |
| `config.yaml` | Brand colors, image and video sizes (no secrets) |

Main commands (Windows paths; on Mac use `.venv/bin/python`):

```
.venv\Scripts\python -m bot.run --keyword "printable calendar"          # build one product (all stages)
.venv\Scripts\python -m bot.daily research "<keyword>" --url "<URL>"    # competitor study via the Etsy API
.venv\Scripts\python -m bot.listing_media preview "<keyword>" --count 3 # thumbnail + 2 images
.venv\Scripts\python -m bot.daily etsy-files "<Product Name>"           # check Etsy's 5-file / 20 MB limits
.venv\Scripts\python -m bot.buyer_audit                                 # scan buyer files before upload
```

License: MIT (see `LICENSE`). Fonts in `assets/fonts/` keep their own SIL Open Font Licenses.
