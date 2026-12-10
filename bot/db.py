"""Product status database (SQLite): one row per keyword group.

Statuses: queued -> files -> media -> drive -> ideas -> done, or manual
(out of scope / no generator yet), skipped (risk flag) and failed (with reason).
Only done and skipped are final. Manual groups are re-checked on every run,
so they get built as soon as a matching product design is added.
"""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator

STATUSES = ("queued", "files", "media", "drive", "ideas", "done", "manual", "skipped", "failed")
FINISHED = ("done", "skipped")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS products (
    group_key  TEXT PRIMARY KEY,
    keyword    TEXT NOT NULL,
    variants   TEXT NOT NULL DEFAULT '[]',
    format     TEXT,
    product    TEXT,
    slug       TEXT,
    status     TEXT NOT NULL,
    reason     TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL
)
"""


@dataclass(frozen=True)
class ProductRecord:
    group_key: str
    keyword: str
    variants: list[str]
    format: str | None
    product: str | None
    slug: str | None
    status: str
    reason: str
    updated_at: str


class ProductDB:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute(_SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        connection = sqlite3.connect(self.path)
        try:
            yield connection
            connection.commit()
        finally:
            connection.close()

    def get(self, group_key: str) -> ProductRecord | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM products WHERE group_key = ?", (group_key,)).fetchone()
        if not row:
            return None
        values = list(row)
        values[2] = json.loads(values[2])
        return ProductRecord(*values)

    def set_status(self, group_key: str, status: str, *, keyword: str, variants: list[str] | None = None,
                   format: str | None = None, product: str | None = None, slug: str | None = None,
                   reason: str = "") -> None:
        if status not in STATUSES:
            raise ValueError(f"Unknown status '{status}'")
        now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
        existing = self.get(group_key)
        variants_json = json.dumps(variants if variants is not None else (existing.variants if existing else []))
        with self._connect() as db:
            db.execute(
                """INSERT INTO products (group_key, keyword, variants, format, product, slug, status, reason, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(group_key) DO UPDATE SET keyword = excluded.keyword, variants = excluded.variants,
                     format = COALESCE(excluded.format, products.format),
                     product = COALESCE(excluded.product, products.product),
                     slug = COALESCE(excluded.slug, products.slug),
                     status = excluded.status, reason = excluded.reason, updated_at = excluded.updated_at""",
                (group_key, keyword, variants_json, format, product, slug, status, reason, now))

    def all(self) -> list[ProductRecord]:
        with self._connect() as db:
            keys = [r[0] for r in db.execute("SELECT group_key FROM products ORDER BY updated_at")]
        return [self.get(k) for k in keys]

    def is_finished(self, group_key: str) -> bool:
        record = self.get(group_key)
        return bool(record and record.status in FINISHED)
