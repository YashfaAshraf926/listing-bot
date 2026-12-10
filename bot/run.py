"""Command line entry point.

    python -m bot.run --keyword "printable calendar"                 # one product, all stages
    python -m bot.run --keyword "printable calendar" --stage files   # files | media | drive
    python -m bot.run --batch 1 --limit 3                            # next 3 products of batch 1
    python -m bot.run --batch 1 --limit 3 --dry-run                  # show the plan only

Stages: 5 (source files), 8 (listing images + video), 10 (listing ideas),
6-7 (Google Drive + Thank You PDF).
"""
from __future__ import annotations

import argparse
import logging
import sys

from bot.auth_google import GoogleAuthError
from bot.config import ConfigError, PROJECT_ROOT, load_config
from bot.drive import DriveError
from bot.generators.docx_gen import DocxError
from bot.generators.hero import HeroRenderError
from bot.generators.pdf_gen import PdfError
from bot.generators.products import UnknownProductError
from bot.generators.xlsx_gen import GeneratorError
from bot.ideas import IdeasError
from bot.images.plan import ListingImageError
from bot.keywords import KeywordError
from bot.libreoffice import LibreOfficeError
from bot.logging_setup import setup_logging
from bot.pipeline import STAGES, build_product, open_db, plan_batch, record_manual
from bot.thankyou import ThankYouError
from bot.video import VideoError

log = logging.getLogger("bot.run")

# Problems the owner can fix: show the message only, no traceback
EXPECTED_ERRORS = (ConfigError, KeywordError, UnknownProductError, LibreOfficeError, GeneratorError,
                   HeroRenderError, ListingImageError, VideoError, GoogleAuthError, DriveError, ThankYouError,
                   DocxError, PdfError, IdeasError, FileNotFoundError, ValueError)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m bot.run",
                                     description="Build product packages from keywords.")
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--keyword", help='one keyword, e.g. "printable calendar"')
    which.add_argument("--batch", type=int, choices=range(1, 6), metavar="1-5",
                       help="take the next keywords of this batch from the keyword sheet")
    parser.add_argument("--limit", type=int, default=1, help="with --batch: how many products to build (default 1)")
    parser.add_argument("--dry-run", action="store_true", help="with --batch: show the plan, build nothing")
    parser.add_argument("--stage", choices=STAGES, default="all",
                        help="with --keyword: all (default), files, media or drive")
    parser.add_argument("--verbose", action="store_true", help="show debug detail on screen")
    return parser.parse_args(argv)


def _report(result) -> None:
    log.info("Done: %s -> %s", result.keyword, result.folder)
    for path in result.outputs:
        log.info("  - %s", path.relative_to(result.folder))
    if result.buyer_link:
        log.info("  Buyer link: %s", result.buyer_link)
        log.info("  Drive folder: %s", result.drive_folder)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logs_dir = PROJECT_ROOT / "logs"
    try:
        config = load_config()
        logs_dir = config.resolve(config.paths.logs_dir)
    except ConfigError as exc:
        setup_logging(logs_dir, verbose=args.verbose)
        log.error("Config problem: %s", exc)
        return 2
    log_file = setup_logging(logs_dir, verbose=args.verbose)

    try:
        db = open_db(config)
        if args.keyword:
            log.info("Building '%s' (stage: %s)...", args.keyword, args.stage)
            _report(build_product(args.keyword, config, stage=args.stage, db=db))
            return 0

        plan = plan_batch(config, args.batch, args.limit, db)
        log.info("Batch %d plan (next %d product%s):", args.batch, args.limit, "" if args.limit == 1 else "s")
        for item in plan:
            label = "BUILD " if item.status == "build" else "manual"
            log.info("  %s  %-34s %-5s %s", label, item.group.keyword, item.format, item.reason)
        if args.dry_run:
            log.info("Dry run: nothing was built or recorded.")
            return 0
        record_manual(db, plan)
        failures = 0
        for item in (p for p in plan if p.status == "build"):
            try:
                log.info("Building '%s'...", item.group.keyword)
                _report(build_product(item.group.keyword, config, db=db))
            except EXPECTED_ERRORS as exc:
                failures += 1
                log.error("Failed '%s': %s (status: failed; it will be retried next run)", item.group.keyword, exc)
                log.debug("Details", exc_info=True)
        return 2 if failures else 0
    except EXPECTED_ERRORS as exc:
        log.error("Stopped: %s", exc)
        log.debug("Details", exc_info=True)
        return 2
    except Exception:  # noqa: BLE001 - last-resort guard so the owner gets a clear message
        log.exception("Unexpected error")
        print(f"Something unexpected went wrong. Details are in {log_file}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
