"""Pipeline stage 5: build the source files for one keyword.

Every product type implements ProductBuilder and writes into the standard
product folder (bot/layout.py): output/<Product Name>/01 Source Files/Blank and
/Sample, 04 Hero Images/hero.png + hero_full.png. Spreadsheets refuse to finish
if any formula evaluates to an error.
Documents (docx) and printables (pdf) have their own builders.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Mapping, Protocol

from bot.config import AppConfig
from bot.generators.hero import HeroImage, render_sheet_images
from bot.generators.xlsx_gen import (
    GeneratorError, SpreadsheetProduct, Variant, generate_spreadsheet_files, output_file_name,
)
from bot.generators.xlsx_cache import recalc_and_cache
from bot.generators.xlsx_verify import FormulaError
from bot.images.content import ListingContent
from bot.layout import ProductFolder, product_folder
from bot.libreoffice import LibreOffice

log = logging.getLogger(__name__)



@dataclass(frozen=True)
class SourceFiles:
    folder: Path
    blank: Path         # the buyer's file (for PDFs: the US Letter version)
    sample: Path        # same file with realistic example content
    hero: Path          # landscape hero image (16:10)
    hero_full: Path     # the whole hero page
    extras: tuple[Path, ...] = ()   # other deliverables, e.g. A4 versions of PDF printables
    previews: Mapping[str, Path] = field(default_factory=dict)   # render-only files (e.g. other color themes)

    @property
    def deliverables(self) -> tuple[Path, ...]:
        return (self.blank, self.sample, *self.extras)


class ProductBuilder(Protocol):
    """One product type (archetype) for one keyword: builds its files and describes its listing."""

    archetype: str
    name: str                    # e.g. "Monthly Budget Spreadsheet" (file names, Drive folder)
    format: str                  # xlsx | docx | pdf

    def build(self, config: AppConfig, folder: Path, office: LibreOffice) -> SourceFiles: ...

    def expected(self, folder: Path) -> SourceFiles: ...

    def listing_content(self, year: int) -> ListingContent: ...


class FormulaCheckError(GeneratorError):
    """At least one formula evaluates to an error."""

    def __init__(self, errors: list[FormulaError]):
        self.errors = errors
        shown = "\n  ".join(str(e) for e in errors[:10])
        more = f"\n  ...and {len(errors) - 10} more" if len(errors) > 10 else ""
        super().__init__(f"{len(errors)} formula error(s) found:\n  {shown}{more}")


class SpreadsheetBuilder:
    """Adapter: a SpreadsheetProduct (xlsx) + its listing content."""

    format = "xlsx"

    def __init__(self, archetype: str, product: SpreadsheetProduct,
                 listing: Callable[[int], ListingContent]):
        self.archetype = archetype
        self.spreadsheet = product
        self.name = product.name
        self._listing = listing

    def listing_content(self, year: int) -> ListingContent:
        return self._listing(year)

    def expected(self, folder: Path) -> SourceFiles:
        layout = ProductFolder(folder)
        return SourceFiles(folder, layout.blank_dir / output_file_name(self.spreadsheet, Variant.BLANK),
                           layout.sample_dir / output_file_name(self.spreadsheet, Variant.SAMPLE),
                           layout.hero, layout.hero_full)

    def build(self, config: AppConfig, folder: Path, office: LibreOffice) -> SourceFiles:
        layout = ProductFolder(folder).create()
        paths = generate_spreadsheet_files(self.spreadsheet, config,
                                           {Variant.BLANK: layout.blank_dir, Variant.SAMPLE: layout.sample_dir})
        errors: list[FormulaError] = []
        for path in paths.values():
            errors.extend(recalc_and_cache(path, office))   # values cached for previews
        if errors:
            raise FormulaCheckError(errors)
        # Heroes show the Sample file: same layout as Blank, with data so the charts are visible
        hero, hero_full = render_sheet_images(
            paths[Variant.SAMPLE], marker=self.spreadsheet.hero_marker, office=office,
            canvas_colour=config.brand.canvas,
            images=[
                HeroImage(layout.hero, config.hero.width_px,
                          crop_above=self.spreadsheet.hero_crop_marker, aspect=config.hero.aspect),
                HeroImage(layout.hero_full, config.hero.full_width_px),
            ],
        )
        return SourceFiles(folder, paths[Variant.BLANK], paths[Variant.SAMPLE], hero, hero_full)


def product_root(keyword: str, config: AppConfig, output_root: Path | None = None) -> Path:
    """The product's output folder, named after the product: output/<Product Name>/ (see bot/layout.py)."""
    from bot.generators.products import find_entry
    return product_folder(find_entry(keyword).name, output_root or config.resolve(config.paths.output_dir)).root


def build_source_files(keyword: str, config: AppConfig, output_root: Path | None = None) -> SourceFiles:
    from bot.generators.products import find_entry
    builder = find_entry(keyword)                   # validates the keyword first
    office = LibreOffice.from_config(config)        # fail fast before building
    folder = ProductFolder(product_root(keyword, config, output_root)).create().root
    return builder.build(config, folder, office)
