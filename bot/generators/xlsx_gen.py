"""Generic spreadsheet product generator: builds Blank + Sample .xlsx files.

A spreadsheet product only has to describe *what* goes in the workbook
(see generators/products/). This module handles the shared work: build
context, safe saving and naming.
"""
from __future__ import annotations

import logging
import os
import tempfile
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Protocol

from openpyxl import Workbook

from bot.generators.dates import shopping_year
from bot.config import AppConfig
from bot.generators.xlsx_styles import Theme

log = logging.getLogger(__name__)


class GeneratorError(Exception):
    """A product file could not be generated or saved."""


class Variant(Enum):
    BLANK = "Blank"
    SAMPLE = "Sample"


@dataclass(frozen=True)
class BuildContext:
    """Everything a product needs to build one workbook variant."""

    theme: Theme
    variant: Variant
    currency: str
    currency_choices: tuple[str, ...]
    year: int
    seed: int

    @property
    def is_sample(self) -> bool:
        return self.variant is Variant.SAMPLE


class SpreadsheetProduct(Protocol):
    name: str              # e.g. "Monthly Budget Spreadsheet" (used in file names)
    hero_sheet: str        # sheet rendered as hero.png
    hero_marker: str       # text that appears only on the hero sheet
    hero_crop_marker: str  # hero.png keeps only what is above this heading

    def build(self, ctx: BuildContext) -> Workbook: ...


def make_context(config: AppConfig, variant: Variant) -> BuildContext:
    year = config.spreadsheet.default_year or shopping_year()
    return BuildContext(
        theme=Theme.from_config(config),
        variant=variant,
        currency=config.spreadsheet.default_currency,
        currency_choices=tuple(config.spreadsheet.currency_choices),
        year=year,
        seed=config.sample_data.seed,
    )


def output_file_name(product: SpreadsheetProduct, variant: Variant) -> str:
    return f"{product.name} - {variant.value}.xlsx"


def save_workbook(workbook: Workbook, path: Path) -> None:
    """Write to a temp file first, then replace, so a crash never leaves a half file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=".tmp_", suffix=".xlsx")
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        workbook.save(tmp_path)
        os.replace(tmp_path, path)
    except PermissionError as exc:
        raise GeneratorError(
            f"Could not write '{path.name}'. If it is open in Excel or LibreOffice, close it and run again."
        ) from exc
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def generate_spreadsheet_files(product: SpreadsheetProduct, config: AppConfig,
                               out_dirs: Path | dict[Variant, Path]) -> dict[Variant, Path]:
    """Build and save the Blank and Sample workbooks (one folder, or one per variant); return their paths."""
    paths: dict[Variant, Path] = {}
    for variant in Variant:
        ctx = make_context(config, variant)
        log.info("Building %s (%s)", product.name, variant.value)
        workbook = product.build(ctx)
        out_dir = out_dirs[variant] if isinstance(out_dirs, dict) else out_dirs
        path = out_dir / output_file_name(product, variant)
        save_workbook(workbook, path)
        log.info("Saved %s", path)
        paths[variant] = path
    return paths
