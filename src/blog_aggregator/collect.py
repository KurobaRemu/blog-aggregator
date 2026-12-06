"""抓取全部源并写入 SQLite，单个源失败不影响其他源。"""

from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path

from blog_aggregator.catalog import SOURCES, Source, collect_source
from blog_aggregator.dates import iso_to_utc
from blog_aggregator.models import Entry
from blog_aggregator.store import SourceRun, Store, utc_now_iso


@dataclass(frozen=True)
class SourceResult:
    source: Source
    run: SourceRun


@dataclass(frozen=True)
class CollectReport:
    results: tuple[SourceResult, ...]

    @property
    def runs(self) -> tuple[SourceRun, ...]:
        return tuple(result.run for result in self.results)

    @property
    def added_count(self) -> int:
        return sum(run.added_count for run in self.runs)

    @property
    def fetched_count(self) -> int:
        return sum(run.fetched_count for run in self.runs)

    @property
    def failures(self) -> tuple[SourceResult, ...]:
        return tuple(result for result in self.results if not result.run.ok)


def normalize_fetched_at(value: str | None = None) -> str:
    if value is None:
        return utc_now_iso()
    return iso_to_utc(value)


def run_collect(
    db_path: str | Path,
    *,
    sources: Sequence[Source] = SOURCES,
    fetcher: Callable[[Source], list[Entry]] | None = None,
    now: str | None = None,
    max_workers: int = 8,
) -> CollectReport:
    """抓取 sources 并 upsert 到 db_path。

    fetcher 和 now 可注入，便于离线测试；默认 fetcher 会访问网络。
    """
    fetched_at = normalize_fetched_at(now)
    fetch_source = collect_source if fetcher is None else fetcher
    ordered_sources = tuple(sources)
    if not ordered_sources:
        with Store(db_path):
            return CollectReport(())

    results_by_id: dict[str, SourceResult] = {}
    worker_count = max(1, min(max_workers, len(ordered_sources)))
    with Store(db_path) as store:
        with ThreadPoolExecutor(max_workers=worker_count) as pool:
            futures = {
                pool.submit(fetch_source, source): source
                for source in ordered_sources
            }
            for future in as_completed(futures):
                source = futures[future]
                try:
                    entries = list(future.result())
                except Exception as exc:
                    run = store.save_source_result(
                        source.id,
                        (),
                        fetched_at=fetched_at,
                        error=_error_detail(exc),
                    )
                else:
                    run = store.save_source_result(
                        source.id,
                        entries,
                        fetched_at=fetched_at,
                    )
                results_by_id[source.id] = SourceResult(source=source, run=run)

    return CollectReport(
        results=tuple(results_by_id[source.id] for source in ordered_sources)
    )


def _error_detail(exc: BaseException) -> str:
    detail = str(exc).strip().replace("\n", " ")
    if not detail:
        detail = exc.__class__.__name__
    return detail if len(detail) <= 300 else detail[:300] + "..."
