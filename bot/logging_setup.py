"""Logging: short messages on screen for the owner, full detail in logs/bot.log."""
from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

_OWNED = "_listing_bot_handler"   # marks handlers we add, so re-running setup replaces only ours


def setup_logging(logs_dir: Path, *, verbose: bool = False) -> Path:
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / "bot.log"
    root = logging.getLogger()
    root.setLevel(logging.DEBUG)
    for handler in [h for h in root.handlers if getattr(h, _OWNED, False)]:
        root.removeHandler(handler)
        handler.close()

    file_handler = RotatingFileHandler(log_file, maxBytes=2_000_000, backupCount=3, encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-7s %(name)s: %(message)s"))
    console = logging.StreamHandler()
    console.setLevel(logging.DEBUG if verbose else logging.INFO)
    console.setFormatter(logging.Formatter("%(message)s"))
    for handler in (file_handler, console):
        setattr(handler, _OWNED, True)
        root.addHandler(handler)
    # Third-party libraries stay quiet unless something is wrong
    for noisy in ("PIL", "fontTools"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
    return log_file
