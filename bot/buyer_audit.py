"""Buyer-facing audit of finished products (CLAUDE.md permanent rules).

    python -m bot.buyer_audit              # every product in output/
    python -m bot.buyer_audit "<product>"  # one product folder

Checks:
* No AI mention (bot.language.ai_mentions) in anything a buyer sees: file names, PDF text, Word / Excel /
  PowerPoint text, ZIP contents, listing_ideas.md. Owner-only notes (qa_report.md, DAILY_REPORT.md, START HERE,
  _work/) are not buyer-facing.
* No trademarked game or brand name (bot.language.trademark_names, Rule 11) in the same buyer-facing files.
* 05 Buyer Download is the Etsy upload set: at most 5 files, each under 20 MB, Etsy-safe names (letters,
  numbers, hyphens, periods).
Listing images and the video are drawn from templates and content that tests/test_no_ai_mentions.py scans.
"""
from __future__ import annotations

import argparse
import re
import sys
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import pymupdf as fitz

from bot.config import PROJECT_ROOT
from bot.language import ai_mentions, trademark_names
from bot.layout import BUYER_DIR, NOTES_DIR, START_HERE_NAME, WORK_DIR

OUTPUT = PROJECT_ROOT / "output"
ETSY_MAX_FILES, ETSY_MAX_MB = 5, 20
SAFE_NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9.-]*$")
OWNER_ONLY = {"DAILY_REPORT.md", START_HERE_NAME}
OFFICE_XML = re.compile(r"^(word/document|word/header\d*|word/footer\d*|xl/sharedStrings|xl/worksheets/sheet\d+"
                        r"|ppt/slides/slide\d+|docProps/(core|app))\.xml$")


@dataclass
class Audit:
    product: str
    ai: list[tuple[str, list[str]]] = field(default_factory=list)       # (file, mentions)
    tm: list[tuple[str, list[str]]] = field(default_factory=list)       # (file, trademarked names)
    upload: list[str] = field(default_factory=list)                     # 05 Buyer Download problems

    @property
    def ok(self) -> bool:
        return not self.ai and not self.tm and not self.upload


def buyer_facing(product: Path) -> list[Path]:
    out = []
    for path in sorted(product.rglob("*")):
        rel = path.relative_to(product).parts
        if not path.is_file() or rel[0] == WORK_DIR or path.name in OWNER_ONLY or path.name.startswith("~$"):
            continue
        if rel[0] == NOTES_DIR and path.name != "listing_ideas.md":
            continue
        out.append(path)
    return out


def _office_text(data: bytes | Path) -> str:
    with zipfile.ZipFile(data) as z:
        return " ".join(re.sub(r"<[^>]+>", " ", z.read(n).decode("utf-8", "ignore"))
                        for n in z.namelist() if OFFICE_XML.match(n))


def text_of(path: Path) -> str:
    """Every word of a buyer file (its name included)."""
    suffix = path.suffix.lower()
    words = [path.name]
    if suffix == ".pdf":
        with fitz.open(path) as pdf:
            words += [page.get_text() for page in pdf]
            words += [str(v) for v in (pdf.metadata or {}).values() if v]
    elif suffix in (".docx", ".xlsx", ".pptx"):
        words.append(_office_text(path))
    elif suffix in (".md", ".txt", ".html"):
        words.append(path.read_text(encoding="utf-8", errors="ignore"))
    elif suffix == ".zip":
        import io
        with zipfile.ZipFile(path) as z:
            for name in z.namelist():
                words.append(name)
                inner = name.lower()
                if inner.endswith(".pdf"):
                    with fitz.open(stream=z.read(name), filetype="pdf") as pdf:
                        words += [page.get_text() for page in pdf]
                elif inner.endswith((".docx", ".xlsx", ".pptx")):
                    words.append(_office_text(io.BytesIO(z.read(name))))
    return "\n".join(words)


def upload_problems(buyer: Path) -> list[str]:
    files = [p for p in buyer.iterdir() if p.is_file()] if buyer.is_dir() else []
    problems = []
    if len(files) > ETSY_MAX_FILES:
        problems.append(f"{len(files)} files (max {ETSY_MAX_FILES})")
    for p in files:
        if p.stat().st_size >= ETSY_MAX_MB * 1e6:
            problems.append(f"{p.name}: {p.stat().st_size / 1e6:.1f} MB (under {ETSY_MAX_MB} MB)")
        if not SAFE_NAME.match(p.name):
            problems.append(f"{p.name}: not an Etsy-safe name (letters, numbers, hyphens, periods)")
    return problems


def audit(product: Path) -> Audit:
    result = Audit(product.name)
    for path in buyer_facing(product):
        text = text_of(path)
        found = ai_mentions(text)
        if found:
            result.ai.append((str(path.relative_to(product)), found))
        marks = trademark_names(text)
        if marks:
            result.tm.append((str(path.relative_to(product)), marks))
    result.upload = upload_problems(product / BUYER_DIR)
    return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m bot.buyer_audit")
    parser.add_argument("product", nargs="?", default="")
    args = parser.parse_args(argv)
    products = [OUTPUT / args.product] if args.product else sorted(p for p in OUTPUT.iterdir() if p.is_dir())
    bad = 0
    for product in products:
        result = audit(product)
        bad += not result.ok
        print(f"{'✔' if result.ok else '✘'} {result.product}")
        for name, words in result.ai:
            print(f"    AI mention in {name}: {', '.join(words)}")
        for name, words in result.tm:
            print(f"    Trademarked name in {name}: {', '.join(words)} (Rule 11: use a generic name)")
        for problem in result.upload:
            print(f"    05 Buyer Download: {problem}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
