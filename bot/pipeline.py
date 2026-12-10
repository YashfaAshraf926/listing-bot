"""Run the pipeline for one keyword or for the next keywords of a batch.

Per product: files (stage 5) -> listing images + video (stage 8) ->
listing ideas (stage 9) -> Google Drive + Thank You PDF (stages 6-7).
Progress and outcomes are stored in the product database (bot.db).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from bot.catalog import KeywordGroup, build_groups, group_key, read_rows, related_rows
from bot.config import AppConfig
from bot.db import ProductDB
from bot.generators.package import SourceFiles, build_source_files, product_root
from bot.generators.products import find_entry, match_archetype
from bot.ideas import write_listing_ideas
from bot.images.package import listing_year
from bot.layout import ProductFolder, folder_name
from bot.listing_media import build_listing_media, existing_source_files
from bot.product_notes import KeywordFacts, write_start_here
from bot.publish import publish_package

log = logging.getLogger(__name__)

STAGES = ("all", "files", "media", "drive")
KEYWORD_SHEET = "Etsy_Keyword_Screening.xlsx"
DB_NAME = "bot.db"


@dataclass(frozen=True)
class PlannedGroup:
    group: KeywordGroup
    format: str
    archetype: str | None
    status: str                  # "build" or "manual"
    reason: str


@dataclass(frozen=True)
class ProductResult:
    keyword: str
    folder: Path
    files: SourceFiles
    outputs: tuple[Path, ...]
    buyer_link: str | None = None
    drive_folder: str | None = None


def open_db(config: AppConfig) -> ProductDB:
    return ProductDB(config.resolve(config.paths.data_dir) / DB_NAME)


def load_sheet(config: AppConfig):
    rows = read_rows(config.resolve(config.paths.data_dir) / KEYWORD_SHEET)
    return rows, build_groups(rows)


def build_product(keyword: str, config: AppConfig, *, stage: str = "all", db: ProductDB | None = None,
                  output_root: Path | None = None) -> ProductResult:
    """Run the stages for one keyword; the database records progress and failures."""
    if stage not in STAGES:
        raise ValueError(f"Unknown stage '{stage}'")
    builder = find_entry(keyword)                                   # validates keyword + product type
    rows, groups = load_sheet(config)
    group = next((g for g in groups if g.key == group_key(keyword)), None)
    key = group.key if group else group_key(keyword)
    record = dict(keyword=group.keyword if group else keyword, variants=group.variants if group else [keyword],
                  format=builder.format, product=builder.name, slug=folder_name(builder.name))

    previous = db.get(key) if db else None
    already_done = bool(previous and previous.status == "done")

    def mark(status: str, reason: str = "") -> None:
        if db:
            db.set_status(key, status, reason=reason, **record)

    try:
        if stage in ("all", "files"):
            mark("files")
            files = build_source_files(keyword, config, output_root)
        else:
            files = existing_source_files(keyword, config, output_root)
        outputs: list[Path] = [*files.deliverables, files.hero, files.hero_full]
        buyer_link = drive_folder = None
        if stage in ("all", "media"):
            mark("media")
            media = build_listing_media(keyword, config, files)
            outputs += [*media.images.paths, media.video]
        ideas = None
        if stage in ("all", "media", "drive"):
            mark("ideas")
            archetype, _, _ = match_archetype(keyword)
            related = related_rows(rows, group, core=archetype.core_words, vocabulary=archetype.vocabulary) \
                if group else []
            ideas = write_listing_ideas(ProductFolder(files.folder).create().notes_dir, keyword=record["keyword"], group=group, related=related,
                                        content=builder.listing_content(listing_year(config)), fmt=builder.format,
                                        product_name=builder.name, product_tags=archetype.tag_ideas)
            outputs.append(ideas)
        if stage in ("all", "drive"):
            mark("drive")
            published = publish_package(keyword, config, files, extra_files=(ideas,) if ideas else ())
            outputs += [p for p in (published.thank_you_pdf, published.links_file) if p]
            buyer_link, drive_folder = published.copy_url, published.folder_url
        # A partial re-run of a finished product keeps it "done"
        final = "done" if stage == "all" or already_done else STAGES_DONE[stage]
        mark(final)
    except Exception as exc:
        mark("failed", str(exc)[:500])
        _try_start_here(keyword, config, "failed", group, output_root)
        raise
    write_product_start_here(keyword, config, final, group=group, output_root=output_root)
    if final == "done" and output_root is None:     # finished: queue row done, plan lock cleared for the 9 PM task
        from bot.daily_plan import mark_done
        for line in mark_done(record["keyword"]):
            log.info("Done: %s", line)
    return ProductResult(record["keyword"], files.folder, files, tuple(outputs), buyer_link, drive_folder)


def keyword_facts(keyword: str, group: KeywordGroup | None) -> KeywordFacts:
    if group is None:
        return KeywordFacts(keyword, None, None)
    lead = group.lead
    return KeywordFacts(group.keyword, lead.kd, lead.searches, related=len(group.rows) - 1)


def write_product_start_here(keyword: str, config: AppConfig, status: str, *, group: KeywordGroup | None = None,
                             output_root: Path | None = None) -> Path:
    """START HERE.txt in the product folder (product, keyword data, status, folder contents)."""
    builder = find_entry(keyword)
    if group is None:
        _, groups = load_sheet(config)
        group = next((g for g in groups if g.key == group_key(keyword)), None)
    layout = ProductFolder(product_root(keyword, config, output_root))
    return write_start_here(layout, product_name=builder.name, fmt=getattr(builder, "type_label", builder.format),
                            facts=keyword_facts(keyword, group), status=status)


def _try_start_here(keyword, config, status, group, output_root) -> None:
    """After a failure, update START HERE.txt if the folder exists; never hide the original error."""
    try:
        if product_root(keyword, config, output_root).is_dir():
            write_product_start_here(keyword, config, status, group=group, output_root=output_root)
    except Exception:                                               # noqa: BLE001 - best effort only
        log.exception("Could not update START HERE.txt after a failure")


# A partial run leaves the product at the last stage it completed. The drive stage is the last
# one and refuses to run unless the files, images and video exist, so finishing it means "done".
STAGES_DONE = {"files": "files", "media": "ideas", "drive": "done"}


def plan_batch(config: AppConfig, batch: int, limit: int, db: ProductDB) -> list[PlannedGroup]:
    """Next groups of a batch (PRD 3.1 order), deciding build vs manual, until `limit` builds."""
    if limit < 1:
        raise ValueError("limit must be at least 1")
    _, groups = load_sheet(config)
    planned: list[PlannedGroup] = []
    products_taken = {r.product for r in db.all() if r.status not in ("failed", "manual", "skipped") and r.product}
    builds = 0
    for group in groups:
        if group.batch_number != batch or builds >= limit:
            continue
        if group.risky:
            db.set_status(group.key, "skipped", keyword=group.keyword, variants=group.variants,
                          reason="risk flag in the keyword sheet")
            continue
        if db.is_finished(group.key):
            continue
        archetype, fmt, reason = match_archetype(group.keyword)
        if archetype is None:
            planned.append(PlannedGroup(group, fmt, None, "manual", reason))
            continue
        name = archetype.create(group.keyword).name
        if name in products_taken:
            planned.append(PlannedGroup(group, fmt, archetype.key, "manual",
                                        f"same product as '{name}' (use these keywords as its tags)"))
            continue
        products_taken.add(name)
        planned.append(PlannedGroup(group, fmt, archetype.key, "build", reason))
        builds += 1
    return planned


def record_manual(db: ProductDB, plan: list[PlannedGroup]) -> None:
    for item in plan:
        if item.status == "manual":
            db.set_status(item.group.key, "manual", keyword=item.group.keyword, variants=item.group.variants,
                          format=item.format, reason=item.reason)
