from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed

from blog_aggregator.catalog import SOURCES, Source, collect_source
from blog_aggregator.models import Entry

MAX_WORKERS = 64


def dedup(entries: list[Entry]) -> list[Entry]:
    seen: set[str] = set()
    unique: list[Entry] = []
    for entry in entries:
        if not entry.title or not entry.url or entry.url in seen:
            continue
        seen.add(entry.url)
        unique.append(entry)
    return unique


def sort_entries(entries: list[Entry]) -> list[Entry]:
    dated = [entry for entry in entries if entry.published_at]
    undated = [entry for entry in entries if not entry.published_at]
    dated.sort(key=lambda entry: entry.published_at, reverse=True)
    undated.sort(key=lambda entry: (entry.source, entry.url))
    return dated + undated


def merge_results(
    results: list[tuple[Source, list[Entry] | Exception]],
    sources: Sequence[Source] = SOURCES,
) -> tuple[list[Entry], list[str]]:
    by_id: dict[str, list[Entry]] = {}
    error_by_id: dict[str, str] = {}
    for source, result in results:
        if isinstance(result, Exception):
            detail = str(result).strip().replace("\n", " ")
            if len(detail) > 300:
                detail = detail[:300] + "..."
            error_by_id[source.id] = f"{source.name}: {detail}"
        else:
            by_id[source.id] = result
    ordered: list[Entry] = []
    for source in sources:
        ordered.extend(by_id.get(source.id, []))
    errors = [
        error_by_id[source.id]
        for source in sources
        if source.id in error_by_id
    ]
    return sort_entries(dedup(ordered)), errors


def aggregate(
    *,
    sources: Sequence[Source] | None = None,
    max_workers: int = 16,
) -> tuple[list[Entry], list[str]]:
    ordered_sources = tuple(SOURCES if sources is None else sources)
    if not ordered_sources:
        return [], []
    results: list[tuple[Source, list[Entry] | Exception]] = []
    worker_count = max(
        1, min(max_workers, len(ordered_sources), MAX_WORKERS)
    )
    with ThreadPoolExecutor(max_workers=worker_count) as pool:
        futures = {
            pool.submit(collect_source, source): source
            for source in ordered_sources
        }
        for future in as_completed(futures):
            source = futures[future]
            try:
                results.append((source, future.result()))
            except Exception as exc:
                results.append((source, exc))
    return merge_results(results, ordered_sources)
