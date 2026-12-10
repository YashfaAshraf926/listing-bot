"""The output folder of one product (owner's standard, see CLAUDE.md "Folder structure").

output/<Product Name>/
  01 Source Files/Blank/    every blank file (US Letter + A4, every version and color)
  01 Source Files/Sample/   every filled sample file
  02 Listing Images/        the final 10 (01_Main_Thumbnail.png ... 10_Editable.png), plus optional 11-20 extras
  03 Video/                 Listing_Video.mp4
  04 Hero Images/           hero.png, hero_full.png
  05 Buyer Download/        the Etsy upload set: max 5 files under 20 MB, Etsy-safe names (Thank-You-For-Purchase.pdf, ZIPs) (the file the buyer downloads on Etsy)
  06 Notes/                 links.txt, listing_ideas.md, qa_report.md
  START HERE.txt            plain-English guide: product, keyword, KD, searches, status, folders
  _work/                    the bot's intermediate files (renders, previews, checks)
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

SOURCE_DIR = "01 Source Files"
BLANK_DIR = "Blank"
SAMPLE_DIR = "Sample"
IMAGES_DIR = "02 Listing Images"
VIDEO_DIR = "03 Video"
HERO_DIR = "04 Hero Images"
BUYER_DIR = "05 Buyer Download"
NOTES_DIR = "06 Notes"
WORK_DIR = "_work"

VIDEO_NAME = "Listing_Video.mp4"
HERO_NAME = "hero.png"
HERO_FULL_NAME = "hero_full.png"
START_HERE_NAME = "START HERE.txt"
LINKS_NAME = "links.txt"
QA_REPORT_NAME = "qa_report.md"
IMAGE_PATTERN = "[0-9][0-9]_*.png"            # 01_Main_Thumbnail.png ... 10_Editable.png

_UNSAFE = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


class LayoutError(ValueError):
    """A product name cannot be used as a folder name."""


def folder_name(product_name: str) -> str:
    """The product's folder name: its name in Title Case, e.g. 'Resume & Cover Letter Template'."""
    name = " ".join(product_name.split())
    if not name or _UNSAFE.search(name) or name.endswith(".") or len(name) > 120:
        raise LayoutError(f"'{product_name}' cannot be used as a folder name.")
    return name


@dataclass(frozen=True)
class ProductFolder:
    root: Path

    @property
    def blank_dir(self) -> Path:
        return self.root / SOURCE_DIR / BLANK_DIR

    @property
    def sample_dir(self) -> Path:
        return self.root / SOURCE_DIR / SAMPLE_DIR

    @property
    def images_dir(self) -> Path:
        return self.root / IMAGES_DIR

    @property
    def video(self) -> Path:
        return self.root / VIDEO_DIR / VIDEO_NAME

    @property
    def hero(self) -> Path:
        return self.root / HERO_DIR / HERO_NAME

    @property
    def hero_full(self) -> Path:
        return self.root / HERO_DIR / HERO_FULL_NAME

    @property
    def buyer_dir(self) -> Path:
        return self.root / BUYER_DIR

    @property
    def notes_dir(self) -> Path:
        return self.root / NOTES_DIR

    @property
    def work(self) -> Path:
        return self.root / WORK_DIR

    def create(self) -> "ProductFolder":
        for path in (self.blank_dir, self.sample_dir, self.images_dir, self.video.parent, self.hero.parent,
                     self.buyer_dir, self.notes_dir, self.work):
            path.mkdir(parents=True, exist_ok=True)
        return self

    def listing_images(self) -> list[Path]:
        return sorted(self.images_dir.glob(IMAGE_PATTERN))


def product_folder(product_name: str, output_root: Path) -> ProductFolder:
    return ProductFolder(output_root / folder_name(product_name))
