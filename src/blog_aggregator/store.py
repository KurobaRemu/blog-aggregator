"""SQLite 持久化：条目与每源抓取记录。"""

import json
import sqlite3
from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING

from blog_aggregator.models import Entry

if TYPE_CHECKING:
    from blog_aggregator.catalog import Source

SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS entries (
    url TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    published_at TEXT NOT NULL DEFAULT '',
    source_id TEXT NOT NULL,
    first_seen_at TEXT NOT NULL,
    backfill INTEGER NOT NULL CHECK (backfill IN (0, 1)),
    summary TEXT,
    categories_json TEXT,
    filter_reason TEXT
);

CREATE INDEX IF NOT EXISTS idx_entries_source_id ON entries(source_id);
CREATE INDEX IF NOT EXISTS idx_entries_first_seen_at ON entries(first_seen_at);
CREATE INDEX IF NOT EXISTS idx_entries_source_first_seen
    ON entries(source_id, first_seen_at);

CREATE TABLE IF NOT EXISTS source_runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source_id TEXT NOT NULL,
    fetched_at TEXT NOT NULL,
    ok INTEGER NOT NULL CHECK (ok IN (0, 1)),
    error TEXT,
    added_count INTEGER NOT NULL,
    fetched_count INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_source_runs_source_id ON source_runs(source_id);
CREATE INDEX IF NOT EXISTS idx_source_runs_fetched_at ON source_runs(fetched_at);
"""

UPSERT_ENTRY = """
INSERT INTO entries (
    url, title, published_at, source_id, first_seen_at, backfill,
    summary, categories_json, filter_reason
) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
ON CONFLICT(url) DO UPDATE SET
    title = excluded.title,
    published_at = CASE
        WHEN excluded.published_at <> '' THEN excluded.published_at
        ELSE entries.published_at
    END,
    summary = COALESCE(excluded.summary, entries.summary),
    categories_json = COALESCE(excluded.categories_json, entries.categories_json),
    filter_reason = COALESCE(entries.filter_reason, excluded.filter_reason)
"""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


@dataclass(frozen=True)
class SourceRun:
    id: int
    source_id: str
    fetched_at: str
    ok: bool
    error: str | None
    added_count: int
    fetched_count: int


class Store:
    """一个连接对应一个 SQLite 文件；写操作都在调用线程内完成。"""

    def __init__(self, path: str | Path):
        self.path = str(path)
        if self.path != ":memory:":
            self.path = str(Path(self.path).expanduser())
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA busy_timeout = 5000")
        try:
            self._initialize()
        except Exception:
            self.conn.close()
            raise

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        self.close()

    def close(self) -> None:
        self.conn.close()

    def _initialize(self) -> None:
        with self.conn:
            version = self.conn.execute("PRAGMA user_version").fetchone()[0]
            if version > SCHEMA_VERSION:
                raise RuntimeError(
                    f"数据库 schema 版本 {version} 高于当前支持的 {SCHEMA_VERSION}"
                )
            self.conn.executescript(SCHEMA)
            if version < SCHEMA_VERSION:
                self.conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")

    def has_entries_for_source(self, source_id: str) -> bool:
        row = self.conn.execute(
            "SELECT 1 FROM entries WHERE source_id = ? LIMIT 1", (source_id,)
        ).fetchone()
        return row is not None

    def save_source_result(
        self,
        source_id: str,
        entries: Sequence[Entry],
        *,
        fetched_at: str,
        error: str | None = None,
    ) -> SourceRun:
        """原子地写入一次抓取结果。

        首次入库的判定只看该源在 entries 里是否已有行：一个源首次成功抓取
        但返回 0 条时，之后第一批真正入库的条目仍会被标为 backfill=1。
        """
        with self.conn:
            if error is not None:
                added_count = 0
                fetched_count = 0
            else:
                fetched_count = len(entries)
                added_count = self._upsert_entries(source_id, entries, fetched_at)
            cursor = self.conn.execute(
                """
                INSERT INTO source_runs (
                    source_id, fetched_at, ok, error, added_count, fetched_count
                ) VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    source_id,
                    fetched_at,
                    0 if error is not None else 1,
                    error,
                    added_count,
                    fetched_count,
                ),
            )
            run_id = int(cursor.lastrowid)
        return SourceRun(
            id=run_id,
            source_id=source_id,
            fetched_at=fetched_at,
            ok=error is None,
            error=error,
            added_count=added_count,
            fetched_count=fetched_count,
        )

    def _upsert_entries(
        self, source_id: str, entries: Sequence[Entry], first_seen_at: str
    ) -> int:
        backfill = 0 if self.has_entries_for_source(source_id) else 1
        before = self._entry_count()
        rows = [
            (
                entry.url,
                entry.title,
                entry.published_at,
                source_id,
                first_seen_at,
                backfill,
                entry.summary or None,
                (
                    json.dumps(list(entry.categories), ensure_ascii=False)
                    if entry.categories
                    else None
                ),
                entry.filter_reason,
            )
            for entry in entries
        ]
        if rows:
            self.conn.executemany(UPSERT_ENTRY, rows)
        return self._entry_count() - before

    def _entry_count(self) -> int:
        return int(self.conn.execute("SELECT COUNT(*) FROM entries").fetchone()[0])

    def entries(self) -> list[sqlite3.Row]:
        return list(
            self.conn.execute(
                "SELECT * FROM entries ORDER BY first_seen_at, url"
            ).fetchall()
        )

    def entry_urls(self) -> list[str]:
        return [
            row[0]
            for row in self.conn.execute("SELECT url FROM entries")
        ]

    def insert_historical_entry(
        self,
        *,
        url: str,
        title: str,
        published_at: str,
        source_id: str,
        first_seen_at: str,
    ) -> bool:
        """插入一条历史回填。已有 URL 保持原样，包括 backfill 和 first_seen_at。

        新行固定 backfill=1、filter_reason 为空。调用方必须传入文章页或
        原始 feed 上的真实 published_at，这样后续 judge 能入队，又会按
        发布时间排在新文章后面。
        """
        with self.conn:
            cursor = self.conn.execute(
                """
                INSERT INTO entries (
                    url, title, published_at, source_id, first_seen_at,
                    backfill, summary, categories_json, filter_reason
                ) VALUES (?, ?, ?, ?, ?, 1, NULL, NULL, NULL)
                ON CONFLICT(url) DO NOTHING
                """,
                (url, title, published_at, source_id, first_seen_at),
            )
        return cursor.rowcount > 0

    def judge_candidates(
        self,
        sources: Sequence["Source"] | None = None,
        *,
        judged_urls: Collection[str] = (),
    ) -> list[sqlite3.Row]:
        """返回未过滤、未判定且允许参与 LLM 判定的条目。

        `judge_backfill=False` 的新导入源会保留首抓存量用于展示，但这些
        `backfill=1` 行不会进入判定队列。
        """
        if sources is None:
            from blog_aggregator.catalog import SOURCES

            sources = SOURCES
        source_by_id = {source.id: source for source in sources}
        judged = set(judged_urls)
        candidates: list[sqlite3.Row] = []
        for row in self.entries():
            if row["filter_reason"] is not None or row["url"] in judged:
                continue
            source = source_by_id.get(row["source_id"])
            if row["backfill"] and (
                source is None or not source.judge_backfill
            ):
                continue
            candidates.append(row)
        return candidates

    def source_runs(self) -> list[sqlite3.Row]:
        return list(
            self.conn.execute("SELECT * FROM source_runs ORDER BY id").fetchall()
        )
