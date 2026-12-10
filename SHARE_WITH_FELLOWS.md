# Listing Bot: easy guide

_Made by Yashfa Ashraf._

_Not affiliated with Etsy. Free to use (MIT license)._

Link: https://github.com/YashfaAshraf926/listing-bot

## What it does

- You give it a keyword and a competitor link.
- It looks at the top listings (with the official Etsy API).
- It gives you art prompts for Gemini.
- You make the art and save it in the `assets` folder.
- It makes the product files, 10 listing pictures, a video, a title, 13 tags and a description.
- You check them and upload them to Etsy yourself.

## What it makes (examples)

| | |
|---|---|
| ![Christmas train activity book: thumbnail](docs/images/sample-christmas-activity-book.jpg) | ![Christmas train activity book: 48 pages inside](docs/images/sample-christmas-train-48-pages.jpg) |
| ![Christmas train activity book: coloring pages and posters](docs/images/sample-christmas-train-coloring-posters.jpg) | ![Christmas wreath craft: on your door](docs/images/sample-christmas-wreath-on-your-door.jpg) |
| ![Junk journal illusion pockets: thumbnail](docs/images/sample-junk-journal-illusion-pockets.jpg) | |

Your own shop name goes at the bottom of every picture.

## What you need

1. A Windows or Mac computer
2. Cursor (free): https://cursor.com
3. A paid Claude plan with Claude Code
4. Python 3.12: https://www.python.org/downloads/
5. Git: https://git-scm.com/downloads
6. A free GitHub account: https://github.com
7. An Etsy seller account and your own Etsy API key: https://www.etsy.com/developers
8. A free Gemini account: https://gemini.google.com
9. A free eHunt account: https://ehunt.ai

## Set it up (one time)

1. Open a terminal and type:
   `git clone https://github.com/YashfaAshraf926/listing-bot.git`
2. Open Cursor. Click **File → Open Folder** and pick `listing-bot`.
3. In Cursor click **Terminal → New Terminal** and type these 3 lines (Windows):
   ```
   python -m venv .venv
   .venv\Scripts\python -m pip install -r requirements.txt
   .venv\Scripts\python -m playwright install chromium
   ```
   On Mac, use `python3` in the first line and `.venv/bin/python` instead of `.venv\Scripts\python`.
4. Copy the file `.env.example`. Name the copy `.env`. Put your Etsy keys and your shop name (`BRAND_NAME=`) in it.
5. Test it: `.venv\Scripts\python -m pytest -q tests/test_layout.py`
   You should see **passed**.
6. Start Claude Code in Cursor.

## Every day

1. In Claude Code type: `Daily listing: <your keyword> | <competitor Etsy link>`
2. The bot gives you Gemini prompts. If it asks for numbers (Etsy searches or eHunt sales), look them up and paste them.
3. Make the pictures in Gemini. Save them in `assets\<product>\` with the exact names the bot gives.
4. Tell the bot "art is ready". It shows you a first thumbnail. Say OK or ask for changes.
5. After your OK it makes everything. Look in `output\<Product Name>\` and read `START HERE.txt`.
6. Check everything. Upload to Etsy yourself.

## Important rules

- No brand or character names (no Disney, no Pictionary, and so on).
- Never copy a competitor's art, photos, title or text.
- Never share your `.env` file or your keys with anyone.
- Never use scraper bots on Etsy. The bot uses only the official Etsy API.

## Help

If something does not work, copy the error into Claude Code and ask: "Please fix this."

---

## WhatsApp message (copy and paste)

```
Hi everyone! 👋 I'm sharing my free Etsy listing helper: *Listing Bot* (not affiliated with Etsy).

✅ You give it a keyword + a competitor link
✅ It researches top listings (official Etsy API) and writes Gemini art prompts
✅ You make the art in Gemini
✅ It builds the product files, 10 listing images, a video, title, 13 tags and description
✅ You check it and upload to Etsy yourself

You need: a computer, Cursor (free), a paid Claude plan with Claude Code, Python, Git, a free GitHub account, your own Etsy API key, and free Gemini + eHunt accounts.

Step-by-step guide here 👇
https://github.com/YashfaAshraf926/listing-bot

Please never share your API keys, and don't copy competitors or use brand names. Good luck with your shops! 🌿
```
