"""OPML 清单导入：去重、并发探测、写回 TOML 并生成结构化报告。"""

from __future__ import annotations

import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

import httpx

from blog_aggregator.catalog import (
    Source,
    default_sources_path,
    load_sources,
    save_sources,
)
from blog_aggregator.feed import EmptyFeedError, parse_feed
from blog_aggregator.net import client
from blog_aggregator.textutil import clean_text

FAILURE_REASONS = (
    "http_status",
    "timeout",
    "request_error",
    "parse_error",
    "empty_feed",
    "duplicate",
)
MAX_WORKERS = 64


class OpmlImportError(ValueError):
    """OPML 无法读取或解析。"""


@dataclass(frozen=True)
class OpmlFeed:
    feed_url: str
    title: str = ""
    html_url: str = ""


@dataclass(frozen=True)
class ImportCandidate:
    feed_url: str
    normalized_url: str
    title: str
    html_url: str
    source_id: str
    name: str
    duplicate_of: str | None = None
    duplicate_scope: str | None = None


@dataclass(frozen=True)
class ProbeResult:
    ok: bool
    reason: str | None = None
    detail: str = ""
    entry_count: int = 0


@dataclass(frozen=True)
class ImportOutcome:
    candidate: ImportCandidate
    imported: bool
    reason: str | None = None
    detail: str = ""
    entry_count: int = 0


@dataclass(frozen=True)
class ImportReport:
    opml_source: str
    sources_path: Path
    outcomes: tuple[ImportOutcome, ...]
    imported_sources: tuple[Source, ...]

    @property
    def passed_count(self) -> int:
        return len(self.imported_sources)

    @property
    def failed_count(self) -> int:
        return len(self.outcomes) - self.passed_count

    @property
    def failure_reasons(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for outcome in self.outcomes:
            if outcome.imported:
                continue
            reason = outcome.reason or "unknown"
            counts[reason] = counts.get(reason, 0) + 1
        return counts

    def summary(self) -> dict:
        return {
            "opml": self.opml_source,
            "sources": str(self.sources_path),
            "total": len(self.outcomes),
            "passed": self.passed_count,
            "failed": self.failed_count,
            "imported": [source.id for source in self.imported_sources],
            "failure_reasons": self.failure_reasons,
        }

    def as_dict(self) -> dict:
        document = self.summary()
        document["candidates"] = [
            {
                "source_id": outcome.candidate.source_id or None,
                "name": outcome.candidate.name,
                "feed_url": outcome.candidate.feed_url,
                "html_url": outcome.candidate.html_url or None,
                "status": "imported" if outcome.imported else "failed",
                "reason": outcome.reason,
                "detail": outcome.detail,
                "entry_count": outcome.entry_count,
            }
            for outcome in self.outcomes
        ]
        return document

    def markdown(self) -> str:
        lines = [
            "# OPML 导入报告",
            "",
            f"- 清单：`{self.opml_source}`",
            f"- 写入：`{self.sources_path}`",
            f"- 总数：{len(self.outcomes)}",
            f"- 通过：{self.passed_count}",
            f"- 失败：{self.failed_count}",
            "- 失败原因分布："
            + (
                "、".join(
                    f"`{reason}` {count}"
                    for reason, count in self.failure_reasons.items()
                )
                or "无"
            ),
            "",
            "| 状态 | 源 | Feed | 条数 | 原因 / 详情 |",
            "| --- | --- | --- | ---: | --- |",
        ]
        for outcome in self.outcomes:
            status = "通过" if outcome.imported else "失败"
            reason = outcome.reason or ""
            detail = (
                f"{reason}: {outcome.detail}"
                if reason and outcome.detail
                else reason or outcome.detail
            )
            lines.append(
                "| "
                + " | ".join(
                    (
                        status,
                        _markdown_cell(outcome.candidate.name),
                        _markdown_cell(outcome.candidate.feed_url),
                        str(outcome.entry_count),
                        _markdown_cell(detail or "—"),
                    )
                )
                + " |"
            )
        return "\n".join(lines) + "\n"

    def write_report(self, path: str | Path) -> None:
        report_path = Path(path).expanduser()
        report_path.parent.mkdir(parents=True, exist_ok=True)
        if report_path.suffix.casefold() == ".json":
            report_path.write_text(
                json.dumps(self.as_dict(), ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        else:
            report_path.write_text(self.markdown(), encoding="utf-8")


def _markdown_cell(value: str) -> str:
    return value.replace("\\", "\\\\").replace("|", "\\|").replace("\n", " ")


def _local_name(name: str) -> str:
    return name.rsplit("}", 1)[-1].casefold()


def parse_opml(document: bytes | str) -> list[OpmlFeed]:
    """按文档顺序提取所有带 xmlUrl 的 outline。"""
    try:
        root = ET.fromstring(document)
    except ET.ParseError as exc:
        raise OpmlImportError(f"OPML XML 无效: {exc}") from exc

    feeds: list[OpmlFeed] = []
    for element in root.iter():
        if _local_name(element.tag) != "outline":
            continue
        attributes = {
            _local_name(str(key)): (value or "").strip()
            for key, value in element.attrib.items()
        }
        feed_url = attributes.get("xmlurl", "")
        if not feed_url:
            continue
        title = clean_text(
            attributes.get("title") or attributes.get("text") or ""
        )
        feeds.append(
            OpmlFeed(
                feed_url=feed_url,
                title=title,
                html_url=attributes.get("htmlurl", ""),
            )
        )
    return feeds


def read_opml(source: str | Path) -> bytes:
    """读取本地路径或 http(s) URL。"""
    value = str(source).strip()
    parsed = _split_url(value)
    if parsed is not None and parsed.scheme.casefold() in {"http", "https"}:
        try:
            with client(timeout=20.0) as http:
                response = http.get(value)
        except httpx.TimeoutException as exc:
            raise OpmlImportError(f"读取 OPML 超时: {value}") from exc
        except httpx.RequestError as exc:
            raise OpmlImportError(f"读取 OPML 失败: {value}: {exc}") from exc
        if response.status_code != 200:
            raise OpmlImportError(
                f"读取 OPML 失败: HTTP {response.status_code} {value}"
            )
        return response.content
    try:
        return Path(value).expanduser().read_bytes()
    except OSError as exc:
        raise OpmlImportError(f"读取 OPML 失败: {value}: {exc}") from exc


def normalize_feed_url(url: str) -> str:
    """统一 scheme/host 大小写、去空白并移除 path 末尾斜杠。"""
    value = url.strip()
    if not value:
        return ""
    parsed = _split_url(value)
    if parsed is None or not parsed.scheme or not parsed.netloc:
        return value.rstrip("/")
    path = parsed.path.rstrip("/")
    query = f"?{parsed.query}" if parsed.query else ""
    return f"{parsed.scheme.casefold()}://{parsed.netloc.casefold()}{path}{query}"


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text.casefold()).strip("-")
    return slug[:80].strip("-")


def _split_url(value: str):
    try:
        return urlsplit(value)
    except ValueError:
        return None


def _url_origin(url: str) -> str:
    parsed = _split_url(url.strip())
    if parsed is None or not parsed.scheme or not parsed.netloc:
        return ""
    return f"{parsed.scheme}://{parsed.netloc}/"


def _homepage_url(feed_url: str, html_url: str) -> str:
    parsed = _split_url(html_url.strip())
    if (
        parsed is not None
        and parsed.scheme.casefold() in {"http", "https"}
        and parsed.netloc
    ):
        return html_url.strip()
    return _url_origin(feed_url)


def _fallback_host_slug(url: str) -> str:
    parsed = _split_url(url.strip())
    if parsed is None:
        return slugify(url)
    host = parsed.hostname or ""
    if host:
        return slugify(host)
    return slugify(url)


def _unique_name(
    preferred: str, host_slug: str, used_names: set[str]
) -> str:
    base = preferred or host_slug or "Imported Feed"
    candidate = base
    if candidate.casefold() in used_names and host_slug:
        candidate = f"{base} ({host_slug})"
    suffix = 2
    while candidate.casefold() in used_names:
        candidate = f"{base} {suffix}"
        suffix += 1
    used_names.add(candidate.casefold())
    return candidate


def _unique_source_id(base: str, used_ids: set[str]) -> str:
    root = base or "imported-feed"
    candidate = root
    suffix = 2
    while candidate in used_ids:
        candidate = f"{root}-{suffix}"
        suffix += 1
    used_ids.add(candidate)
    return candidate


def prepare_candidates(
    feeds: Sequence[OpmlFeed], existing_sources: Sequence[Source]
) -> tuple[ImportCandidate, ...]:
    existing_by_url = {
        normalize_feed_url(source.url): source.id
        for source in existing_sources
    }
    used_ids = {source.id for source in existing_sources}
    used_names = {source.name.casefold() for source in existing_sources}
    seen_urls: dict[str, str] = {}
    candidates: list[ImportCandidate] = []

    for feed in feeds:
        normalized = normalize_feed_url(feed.feed_url)
        if not normalized:
            continue
        existing_id = existing_by_url.get(normalized)
        if existing_id is not None:
            candidates.append(
                ImportCandidate(
                    feed_url=feed.feed_url,
                    normalized_url=normalized,
                    title=feed.title,
                    html_url=feed.html_url,
                    source_id="",
                    name=feed.title or existing_id,
                    duplicate_of=existing_id,
                    duplicate_scope="sources.toml",
                )
            )
            continue
        if normalized in seen_urls:
            candidates.append(
                ImportCandidate(
                    feed_url=feed.feed_url,
                    normalized_url=normalized,
                    title=feed.title,
                    html_url=feed.html_url,
                    source_id="",
                    name=feed.title or seen_urls[normalized],
                    duplicate_of=seen_urls[normalized],
                    duplicate_scope="opml",
                )
            )
            continue

        host_slug = _fallback_host_slug(feed.feed_url)
        preferred_name = feed.title or host_slug or feed.feed_url
        name = _unique_name(preferred_name, host_slug, used_names)
        source_id = _unique_source_id(slugify(name) or host_slug, used_ids)
        seen_urls[normalized] = source_id
        candidates.append(
            ImportCandidate(
                feed_url=feed.feed_url,
                normalized_url=normalized,
                title=feed.title,
                html_url=feed.html_url,
                source_id=source_id,
                name=name,
            )
        )
    return tuple(candidates)


def _trim_detail(detail: str) -> str:
    value = detail.strip().replace("\n", " ")
    return value if len(value) <= 300 else value[:300] + "..."


def probe_feed(
    candidate: ImportCandidate | OpmlFeed | str,
    *,
    http: httpx.Client | None = None,
    timeout: float = 20.0,
) -> ProbeResult:
    """默认探测器：HTTP 200、feed 可解析且至少有 1 条。"""
    if isinstance(candidate, ImportCandidate):
        feed_url = candidate.feed_url
        title = candidate.name
        html_url = candidate.html_url
    elif isinstance(candidate, OpmlFeed):
        feed_url = candidate.feed_url
        title = candidate.title
        html_url = candidate.html_url
    else:
        feed_url = str(candidate)
        title = ""
        html_url = ""

    if http is None:
        with client(timeout=timeout) as owned:
            return probe_feed(
                candidate, http=owned, timeout=timeout
            )

    try:
        response = http.get(feed_url)
    except ValueError as exc:
        return ProbeResult(False, "request_error", _trim_detail(str(exc)))
    except httpx.TimeoutException as exc:
        return ProbeResult(False, "timeout", _trim_detail(str(exc)))
    except httpx.RequestError as exc:
        return ProbeResult(False, "request_error", _trim_detail(str(exc)))

    if response.status_code != 200:
        return ProbeResult(
            False,
            "http_status",
            f"HTTP {response.status_code}",
        )

    link_base = _homepage_url(feed_url, html_url)
    try:
        entries = parse_feed(
            response.content,
            source_name=title or feed_url,
            link_base=link_base,
        )
    except EmptyFeedError as exc:
        return ProbeResult(False, "empty_feed", _trim_detail(str(exc)))
    except RuntimeError as exc:
        return ProbeResult(False, "parse_error", _trim_detail(str(exc)))
    except Exception as exc:
        return ProbeResult(False, "parse_error", _trim_detail(str(exc)))

    if not entries:
        return ProbeResult(False, "empty_feed", "feed 没有条目")
    return ProbeResult(True, entry_count=len(entries))


def _normalize_probe_result(result: ProbeResult | bool) -> ProbeResult:
    if isinstance(result, ProbeResult):
        return result
    if result is True:
        return ProbeResult(True)
    if result is False:
        return ProbeResult(False, "request_error", "prober returned false")
    raise TypeError(f"prober 返回值不支持: {type(result)!r}")


def _probe_candidates(
    candidates: Sequence[ImportCandidate],
    prober: Callable[[ImportCandidate], ProbeResult | bool],
    max_workers: int,
) -> list[ImportOutcome]:
    if not candidates:
        return []
    worker_count = max(1, min(max_workers, len(candidates), MAX_WORKERS))
    results: dict[int, ImportOutcome] = {}
    by_index = {index: candidate for index, candidate in enumerate(candidates)}
    with ThreadPoolExecutor(max_workers=worker_count) as pool:
        futures = {
            pool.submit(prober, candidate): index
            for index, candidate in by_index.items()
        }
        for future in as_completed(futures):
            index = futures[future]
            candidate = by_index[index]
            try:
                result = _normalize_probe_result(future.result())
            except httpx.TimeoutException as exc:
                result = ProbeResult(False, "timeout", _trim_detail(str(exc)))
            except (TimeoutError, httpx.RequestError) as exc:
                result = ProbeResult(
                    False, "request_error", _trim_detail(str(exc))
                )
            except Exception as exc:
                result = ProbeResult(
                    False, "request_error", _trim_detail(str(exc))
                )
            results[index] = ImportOutcome(
                candidate=candidate,
                imported=result.ok,
                reason=None if result.ok else (result.reason or "unknown"),
                detail=_trim_detail(result.detail),
                entry_count=result.entry_count,
            )
    return [results[index] for index in range(len(candidates))]


def import_opml(
    source: str | Path,
    *,
    sources_path: str | Path | None = None,
    report_path: str | Path | None = None,
    max_workers: int = 16,
    prober: Callable[[ImportCandidate], ProbeResult | bool] | None = None,
) -> ImportReport:
    """导入 OPML；只把探测通过的 feed 追加到 sources.toml。"""
    config_path = Path(
        sources_path if sources_path is not None else default_sources_path()
    ).expanduser()
    existing_sources = (
        load_sources(config_path) if config_path.is_file() else ()
    )
    feeds = parse_opml(read_opml(source))
    candidates = prepare_candidates(feeds, existing_sources)
    duplicate_outcomes = [
        ImportOutcome(
            candidate=candidate,
            imported=False,
            reason="duplicate",
            detail=(
                f"已在 sources.toml 中: {candidate.duplicate_of}"
                if candidate.duplicate_scope == "sources.toml"
                else f"OPML 内重复: {candidate.duplicate_of}"
            ),
        )
        for candidate in candidates
        if candidate.duplicate_of is not None
    ]
    pending = [
        candidate for candidate in candidates if candidate.duplicate_of is None
    ]

    if prober is None:
        with client(timeout=20.0) as http:
            probed = _probe_candidates(
                pending,
                lambda candidate: probe_feed(candidate, http=http),
                max_workers,
            )
    else:
        probed = _probe_candidates(pending, prober, max_workers)

    outcomes_by_candidate = {
        id(outcome.candidate): outcome for outcome in duplicate_outcomes + probed
    }
    outcomes = tuple(
        outcomes_by_candidate[id(candidate)] for candidate in candidates
    )
    imported_sources: list[Source] = []
    for outcome in outcomes:
        if not outcome.imported:
            continue
        candidate = outcome.candidate
        imported_sources.append(
            Source(
                id=candidate.source_id,
                name=candidate.name,
                kind="feed",
                url=candidate.feed_url,
                link_base=_homepage_url(
                    candidate.feed_url, candidate.html_url
                ),
                judge_backfill=False,
            )
        )

    if imported_sources:
        save_sources(
            config_path, tuple(existing_sources) + tuple(imported_sources)
        )

    report = ImportReport(
        opml_source=str(source),
        sources_path=config_path,
        outcomes=outcomes,
        imported_sources=tuple(imported_sources),
    )
    if report_path is not None:
        report.write_report(report_path)
    return report
