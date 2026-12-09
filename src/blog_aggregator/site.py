"""从 SQLite 生成静态阅读站的数据面，并由 Astro 输出 HTML。"""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlparse

from blog_aggregator.catalog import SOURCES, Source
from blog_aggregator.i18n import (
    DOMAIN_META,
    FRESHNESS_STATUS_KEYS,
    domain_meta,
    is_chinese_title,
    t,
)
from blog_aggregator.syndication import (
    MIME_JSON,
    published_day,
    syndication_header_specs,
    write_syndication,
)
from blog_aggregator.store import Store
from blog_aggregator.taxonomy import (
    CANONICAL_GROUPS,
    CANONICAL_TAGS,
    TAG_LABELS_EN,
    TAG_SLUGS,
    normalize_topics,
)
from blog_aggregator.verdicts import Verdict, load_verdicts

INITIAL_FEED_LIMIT = 60
ICONS_DIR = Path(__file__).resolve().parent / "assets" / "icons"


@dataclass(frozen=True)
class EntryRecord:
    url: str
    title: str
    published_at: str
    source_id: str
    first_seen_at: str
    backfill: bool
    summary: str | None
    categories: tuple[str, ...]
    filter_reason: str | None

    @classmethod
    def from_row(cls, row: sqlite3.Row) -> "EntryRecord":
        categories: tuple[str, ...] = ()
        raw_categories = row["categories_json"]
        if raw_categories:
            try:
                parsed = json.loads(raw_categories)
            except (TypeError, ValueError):
                parsed = None
            if isinstance(parsed, list):
                categories = tuple(str(item) for item in parsed)
        return cls(
            url=row["url"],
            title=row["title"],
            published_at=row["published_at"],
            source_id=row["source_id"],
            first_seen_at=row["first_seen_at"],
            backfill=bool(row["backfill"]),
            summary=row["summary"],
            categories=categories,
            filter_reason=row["filter_reason"],
        )


@dataclass(frozen=True)
class SourceInfo:
    id: str
    name: str
    feed_url: str | None
    homepage_url: str | None
    source_type: str = "company"
    has_icon: bool = False
    kind: str = "feed"
    has_upstream_feed: bool = False


@dataclass(frozen=True)
class FreshnessMetrics:
    status: str
    latest_age_days: int | None = None
    entries_90d: int = 0
    average_interval_days: float | None = None
    detail: str = ""


@dataclass(frozen=True)
class SourceView:
    info: SourceInfo
    page_name: str
    entries: tuple[EntryRecord, ...]
    visible_entries: tuple[EntryRecord, ...]
    filtered_entries: tuple[EntryRecord, ...]
    latest_published_at: str
    last_ok_at: str | None
    last_error: str | None
    last_error_at: str | None
    freshness: FreshnessMetrics | None = None


@dataclass(frozen=True)
class BuildResult:
    out_dir: Path
    home_entries: int
    source_pages: int
    browse_entries: int = 0
    tag_count: int = 0
    category_count: int = 0


@dataclass(frozen=True)
class SiteLinks:
    index_json: str
    icons_prefix: str
    home_href: str
    sources_href: str
    subscribe_href: str
    feed_query_href: str
    feed_rss: str
    feed_atom: str
    feed_json: str


HTML_CACHE_CONTROL = "public, max-age=300, stale-while-revalidate=3600"
ENTRIES_CACHE_CONTROL = "public, max-age=1800, stale-while-revalidate=86400"
HASHED_ASSET_CACHE_CONTROL = "public, max-age=31536000, immutable"
ICON_CACHE_CONTROL = "public, max-age=604800, stale-while-revalidate=2592000"
# 日期归档可被后来的存量补录改写，所以是 1 小时，不是 immutable。
ARCHIVE_CACHE_CONTROL = "public, max-age=3600, stale-while-revalidate=86400"

# 这些路径两两不会命中同一 URL。`/sources/*` 的 `*` 含空匹配，因此同时覆盖
# `/sources/`、`/sources/index.html` 和来源页；再单列前两个会把 Cache-Control 拼成两条。
# Pages 会把 `/browse.html` 重定向到 `/browse`，所以无扩展名路径也要单独列出。
_HTML_CACHE_PATHS = (
    "/",
    "/index.html",
    "/browse",
    "/browse.html",
    "/en/",
    "/en/index.html",
    "/en/browse",
    "/en/browse.html",
    "/sources/*",
    "/en/sources/*",
    # 无尾斜杠会 308 到目录。单独列出，避免这条重定向不带缓存头。
    "/sources",
    "/en",
    "/404.html",
)

def _feed_hrefs(lang: str, scope: str) -> tuple[str, str, str]:
    """RSS、Atom、JSON Feed 的相对地址。"""
    if scope == "root":
        prefix = "./" if lang == "zh" else "../"
    else:
        prefix = "../" if lang == "zh" else "../../"
    return (
        f"{prefix}feed/rss/{lang}.xml",
        f"{prefix}feed/atom/{lang}.xml",
        f"{prefix}feed/json/{lang}.json",
    )


def links_for(lang: str, scope: str) -> SiteLinks:
    """同一语言目录内的相对链接。英文站比中文站多一层 `en/`。"""
    feed_rss, feed_atom, feed_json = _feed_hrefs(lang, scope)
    if scope == "root":
        prefix = "./" if lang == "zh" else "../"
        return SiteLinks(
            index_json=f"{prefix}data/entries.json",
            icons_prefix=f"{prefix}icons/",
            home_href="./",
            sources_href="./sources/",
            subscribe_href="./subscribe/",
            feed_query_href="./?",
            feed_rss=feed_rss,
            feed_atom=feed_atom,
            feed_json=feed_json,
        )
    prefix = "../" if lang == "zh" else "../../"
    if scope == "subscribe":
        return SiteLinks(
            index_json=f"{prefix}data/entries.json",
            icons_prefix=f"{prefix}icons/",
            home_href="../",
            sources_href="../sources/",
            subscribe_href="./",
            feed_query_href="../?",
            feed_rss=feed_rss,
            feed_atom=feed_atom,
            feed_json=feed_json,
        )
    return SiteLinks(
        index_json=f"{prefix}data/entries.json",
        icons_prefix=f"{prefix}icons/",
        home_href="../",
        sources_href="./",
        subscribe_href="../subscribe/",
        feed_query_href="../?",
        feed_rss=feed_rss,
        feed_atom=feed_atom,
        feed_json=feed_json,
    )


def render_headers() -> str:
    """生成 Cloudflare Pages `_headers`。每条 URL 最多命中一条 Cache-Control。"""
    lines = [
        "# HTML。目录 URL、无扩展名路径与 .html 是不同请求。",
        "# /sources/* 覆盖 /sources/、/sources/index.html 与各来源页。",
        "# 规则互不重叠，避免同一 URL 拼上多条 Cache-Control。",
    ]

    def add(path: str, value: str, content_type: str | None = None) -> None:
        lines.append(path)
        lines.append(f"  Cache-Control: {value}")
        if content_type:
            lines.append(f"  Content-Type: {content_type}")
        lines.append("")

    for path in _HTML_CACHE_PATHS:
        add(path, HTML_CACHE_CONTROL)
    lines.append("# 文章索引。精确路径，404 不会命中。")
    add("/data/entries.json", ENTRIES_CACHE_CONTROL, MIME_JSON)
    lines.append(
        "# Astro 内容哈希资源。一条 /_astro/* 覆盖全部 chunk，不写逐文件规则。"
    )
    add("/_astro/*", HASHED_ASSET_CACHE_CONTROL)
    lines.append("# 自托管图标")
    add("/icons/*", ICON_CACHE_CONTROL)
    lines.append("# 订阅流、摘要与归档。路径与上面的规则不重叠，也不写 CORS。")
    cache_slots = {
        "live": HTML_CACHE_CONTROL,
        "archive": ARCHIVE_CACHE_CONTROL,
    }
    for path, slot, content_type in syndication_header_specs():
        add(path, cache_slots[slot], content_type)
    return "\n".join(lines)

def safe_href(url: str | None) -> str | None:
    """只允许 http/https 绝对链接；其余协议返回 None。"""
    if not url:
        return None
    value = url.strip()
    if not value:
        return None
    parsed = urlparse(value)
    if parsed.scheme.lower() not in {"http", "https"}:
        return None
    if not parsed.netloc:
        return None
    return value

def _host_of(info: SourceInfo) -> str:
    for candidate in (info.homepage_url, info.feed_url):
        if not candidate:
            continue
        host = urlparse(candidate).netloc.lower()
        if host.startswith("www."):
            host = host[4:]
        if host:
            return host
    return ""


_UNSAFE_FILENAME_CHARS = re.compile(r"[^A-Za-z0-9._-]+")


def _page_stem(source_id: str) -> str:
    stem = _UNSAFE_FILENAME_CHARS.sub("-", source_id).strip(".-")
    return stem or "source"


def _source_page_names(source_ids: Sequence[str]) -> dict[str, str]:
    """为每个 source_id 生成安全的 <source_id>.html 文件名。"""
    names: dict[str, str] = {}
    used: set[str] = set()
    for source_id in source_ids:
        base = _page_stem(source_id)
        candidate = base
        suffix = 2
        while candidate in used:
            candidate = f"{base}-{suffix}"
            suffix += 1
        used.add(candidate)
        names[source_id] = f"{candidate}.html"
    return names


def _normalize_name(name: object) -> str:
    return " ".join(str(name).strip().split()).casefold()


def _build_name_table(
    memberships: Sequence[tuple[EntryRecord, str]],
) -> tuple[list[list[object]], dict[str, int]]:
    """建立紧凑词典：[[展示名, 条目数], ...]，返回归一名称到下标。"""
    spellings: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    counts: dict[str, int] = defaultdict(int)
    seen: dict[str, set[str]] = defaultdict(set)
    for entry, name in memberships:
        cleaned = " ".join(str(name).strip().split())
        key = cleaned.casefold()
        if not key or key in seen[entry.url]:
            continue
        seen[entry.url].add(key)
        counts[key] += 1
        spellings[key][cleaned] += 1
    keys = sorted(counts, key=lambda key: (-counts[key], key))
    table: list[list[object]] = []
    index: dict[str, int] = {}
    for position, key in enumerate(keys):
        display = max(
            spellings[key],
            key=lambda spelling: (spellings[key][spelling], spelling),
        )
        table.append([display, counts[key]])
        index[key] = position
    return table, index


def compute_freshness_metrics(
    entries: Sequence[EntryRecord],
    runs: Sequence[sqlite3.Row],
    *,
    now: datetime | None = None,
) -> FreshnessMetrics:
    """按最近文章与最近抓取记录计算源健康状态。"""
    if now is None:
        now = datetime.now(timezone.utc)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    else:
        now = now.astimezone(timezone.utc)

    published = sorted(
        moment
        for entry in entries
        if (moment := _parse_published_at(entry.published_at)) is not None
    )
    latest_age_days: int | None = None
    if published:
        latest_age_days = max(0, (now - published[-1]).days)
    cutoff = now - timedelta(days=90)
    entries_90d = sum(1 for moment in published if cutoff <= moment <= now)
    average_interval_days = _average_interval_days(published)

    ordered_runs = sorted(
        runs,
        key=lambda run: (
            str(_row_value(run, "fetched_at") or ""),
            int(_row_value(run, "id") or 0),
        ),
        reverse=True,
    )
    latest_run = ordered_runs[0] if ordered_runs else None
    last_three = ordered_runs[:3]
    three_consecutive_failures = (
        len(last_three) == 3
        and all(not _run_ok(run) for run in last_three)
    )
    latest_zero_entries = (
        latest_run is not None
        and _run_ok(latest_run)
        and int(_row_value(latest_run, "fetched_count") or 0) == 0
    )

    if three_consecutive_failures or latest_zero_entries:
        status = "入口失效"
    elif (
        latest_age_days is not None
        and latest_age_days >= 60
        and average_interval_days is not None
        and (
            (average_interval_days == 0 and latest_age_days > 0)
            or (
                average_interval_days > 0
                and latest_age_days > 3 * average_interval_days
            )
        )
    ):
        status = "疑似停更"
    elif published and (
        entries_90d == 0
        or (average_interval_days is not None and average_interval_days >= 30)
        or (
            latest_age_days is not None
            and latest_age_days >= 45
            and average_interval_days is None
        )
    ):
        status = "低频"
    else:
        status = "正常"

    if latest_age_days is None:
        detail = f"近90天 {entries_90d} 篇 · 无带日期条目"
    else:
        average = _format_average(average_interval_days)
        detail = (
            f"距今 {latest_age_days} 天 · 近90天 {entries_90d} 篇 · "
            f"平均 {average} 天/篇"
        )
    return FreshnessMetrics(
        status=status,
        latest_age_days=latest_age_days,
        entries_90d=entries_90d,
        average_interval_days=average_interval_days,
        detail=detail,
    )


def _parse_published_at(value: str) -> datetime | None:
    text = (value or "").strip()
    if not text:
        return None
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        moment = datetime.fromisoformat(text)
    except ValueError:
        return None
    if moment.tzinfo is None:
        return moment.replace(tzinfo=timezone.utc)
    return moment.astimezone(timezone.utc)


def _average_interval_days(published: Sequence[datetime]) -> float | None:
    if len(published) < 2:
        return None
    distinct = sorted(set(published))
    if len(distinct) < 2:
        return 0.0
    elapsed = (distinct[-1] - distinct[0]).total_seconds() / 86400
    return elapsed / (len(distinct) - 1)


def _row_value(row: object, key: str) -> object:
    try:
        return row[key]  # type: ignore[index]
    except (KeyError, IndexError, TypeError):
        return getattr(row, key, None)


def _run_ok(row: object) -> bool:
    return bool(int(_row_value(row, "ok") or 0))


def _format_average(value: float | None) -> str:
    if value is None:
        return "—"
    rounded = round(value)
    if abs(value - rounded) < 0.05:
        return str(int(rounded))
    return f"{value:.1f}"


def _available_icon_ids(icons_dir: Path = ICONS_DIR) -> set[str]:
    if not icons_dir.is_dir():
        return set()
    return {path.stem for path in icons_dir.glob("*.png") if path.is_file()}


def _copy_site_icons(
    out_dir: Path,
    source_ids: Sequence[str],
    icons_dir: Path = ICONS_DIR,
) -> set[str]:
    target = out_dir / "icons"
    if not icons_dir.is_dir():
        if target.is_dir():
            shutil.rmtree(target)
        return set()
    wanted = {sid for sid in source_ids if (icons_dir / f"{sid}.png").is_file()}
    if not wanted:
        if target.is_dir():
            shutil.rmtree(target)
        return set()
    target.mkdir(parents=True, exist_ok=True)
    for existing in target.glob("*.png"):
        if existing.stem not in wanted:
            existing.unlink()
    for sid in sorted(wanted):
        src = icons_dir / f"{sid}.png"
        dst = target / f"{sid}.png"
        if not dst.is_file() or dst.read_bytes() != src.read_bytes():
            shutil.copyfile(src, dst)
    return wanted

def _looks_like_api(url: str) -> bool:
    """列表 JSON 接口不是读者能打开的主页，也不能冒充 RSS。"""
    parsed = urlparse(url)
    path = parsed.path.lower()
    if "/api/" in f"/{path.strip('/')}/" or path.endswith(".json"):
        return True
    query = parsed.query.lower()
    return any(
        token in query
        for token in ("pagenum=", "pageno=", "pagesize=", "page_size=")
    )


def _looks_like_xml_feed(url: str) -> bool:
    """自定义解析器偶发指向真实 XML（例如 METR 的 feed.xml）。"""
    if _looks_like_api(url):
        return False
    path = urlparse(url).path.lower().rstrip("/")
    if not path:
        return False
    name = path.rsplit("/", 1)[-1]
    if name.endswith((".xml", ".rss", ".atom")):
        return True
    return name in {"feed", "rss", "atom", "rdf"}


def _public_source_endpoints(source: Source) -> tuple[str | None, str | None, bool]:
    """返回 (feed_url, homepage_url, has_upstream_feed)。

    只有 kind=feed，或 URL 本身是 RSS/Atom XML 时，才填充 feed_url。
    网页列表可以当主页；JSON API 不当主页，也不当 Feed。
    """
    raw = safe_href(source.url)
    homepage = safe_href(source.link_base)
    upstream = source.kind == "feed" or (
        raw is not None and _looks_like_xml_feed(raw)
    )
    feed = raw if upstream else None
    if homepage is None and raw and not upstream and not _looks_like_api(raw):
        if raw.lower().rstrip("/").endswith(".md"):
            parent = raw.rsplit("/", 1)[0]
            homepage = f"{parent}/" if parent else None
        else:
            homepage = raw
    return feed, homepage, bool(feed)


def _source_infos(
    entry_source_ids: set[str],
    sources: Sequence[Source] = SOURCES,
    available_icons: set[str] | None = None,
) -> list[SourceInfo]:
    icon_ids = available_icons if available_icons is not None else _available_icon_ids()
    infos: list[SourceInfo] = []
    configured_ids: set[str] = set()
    for source in sources:
        feed_url, homepage_url, has_upstream_feed = _public_source_endpoints(source)
        infos.append(
            SourceInfo(
                id=source.id,
                name=source.name,
                feed_url=feed_url,
                homepage_url=homepage_url,
                source_type=source.source_type,
                has_icon=source.id in icon_ids,
                kind=source.kind,
                has_upstream_feed=has_upstream_feed,
            )
        )
        configured_ids.add(source.id)
    for source_id in sorted(entry_source_ids - configured_ids):
        infos.append(
            SourceInfo(
                id=source_id,
                name=source_id,
                feed_url=None,
                homepage_url=None,
                source_type="company",
                has_icon=source_id in icon_ids,
                kind="unknown",
                has_upstream_feed=False,
            )
        )
    return infos


def _sort_by_url(entries: Sequence[EntryRecord]) -> list[EntryRecord]:
    return sorted(entries, key=lambda entry: entry.url)


def sort_home_entries(entries: Sequence[EntryRecord]) -> list[EntryRecord]:
    """published_at DESC（空日期置末），其次 first_seen_at DESC，最后 url ASC。"""
    ordered = _sort_by_url(entries)
    ordered.sort(key=lambda entry: entry.first_seen_at, reverse=True)
    ordered.sort(key=lambda entry: entry.published_at, reverse=True)
    return ordered


def sort_source_entries(entries: Sequence[EntryRecord]) -> list[EntryRecord]:
    """published_at DESC，其次 first_seen_at DESC，最后 url ASC。"""
    ordered = _sort_by_url(entries)
    ordered.sort(key=lambda entry: entry.first_seen_at, reverse=True)
    ordered.sort(key=lambda entry: entry.published_at, reverse=True)
    return ordered


def sort_browse_entries(entries: Sequence[EntryRecord]) -> list[EntryRecord]:
    """发布时间 DESC，缺省退回 first_seen_at，最后 url ASC。"""
    ordered = _sort_by_url(entries)
    ordered.sort(key=lambda entry: entry.first_seen_at, reverse=True)
    ordered.sort(
        key=lambda entry: entry.published_at or entry.first_seen_at,
        reverse=True,
    )
    return ordered


def _is_dropped(entry: EntryRecord, verdicts: dict[str, Verdict]) -> bool:
    verdict = verdicts.get(entry.url)
    return verdict is not None and verdict.verdict == "drop"


def _is_kept_visible(entry: EntryRecord, verdicts: dict[str, Verdict]) -> bool:
    return entry.filter_reason is None and not _is_dropped(entry, verdicts)


def _is_filtered(entry: EntryRecord, verdicts: dict[str, Verdict]) -> bool:
    return entry.filter_reason is not None or _is_dropped(entry, verdicts)


def _entry_topics(
    entry: EntryRecord, verdicts: dict[str, Verdict]
) -> tuple[str, ...]:
    verdict = verdicts.get(entry.url)
    if verdict is None or verdict.verdict != "keep":
        return ()
    return normalize_topics(verdict.topics)


def _source_view(
    info: SourceInfo,
    page_name: str,
    entries: Sequence[EntryRecord],
    runs: Sequence[sqlite3.Row],
    verdicts: dict[str, Verdict],
    now: datetime | None = None,
) -> SourceView:
    ordered = sort_source_entries(entries)
    visible = tuple(
        entry for entry in ordered if _is_kept_visible(entry, verdicts)
    )
    filtered = tuple(entry for entry in ordered if _is_filtered(entry, verdicts))

    latest_published_at = max(
        (entry.published_at for entry in entries if entry.published_at),
        default="",
    )
    last_ok_at: str | None = None
    last_error: str | None = None
    last_error_at: str | None = None
    ok_runs = [run for run in runs if run["ok"]]
    if ok_runs:
        latest_ok = max(
            ok_runs, key=lambda run: (run["fetched_at"], run["id"])
        )
        last_ok_at = latest_ok["fetched_at"]
    failed_runs = [run for run in runs if not run["ok"] and run["error"]]
    if failed_runs:
        latest_failed = max(
            failed_runs, key=lambda run: (run["fetched_at"], run["id"])
        )
        last_error = latest_failed["error"]
        last_error_at = latest_failed["fetched_at"]

    return SourceView(
        info=info,
        page_name=page_name,
        entries=tuple(ordered),
        visible_entries=visible,
        filtered_entries=filtered,
        latest_published_at=latest_published_at,
        last_ok_at=last_ok_at,
        last_error=last_error,
        last_error_at=last_error_at,
        freshness=compute_freshness_metrics(entries, runs, now=now),
    )


def _compute_taxonomy_counts(
    entries: Sequence[EntryRecord], verdicts: dict[str, Verdict]
) -> tuple[dict[str, int], dict[str, int]]:
    tag_counts: dict[str, int] = {tag: 0 for tag in CANONICAL_TAGS}
    domain_counts: dict[str, int] = {meta.id: 0 for meta in DOMAIN_META}
    tag_to_domain: dict[str, str] = {
        tag: domain_meta(group_zh).id
        for group_zh, group_tags in CANONICAL_GROUPS
        for tag in group_tags
    }
    for entry in entries:
        topics = _entry_topics(entry, verdicts)
        hit_domains: set[str] = set()
        for topic in topics:
            if topic in tag_counts:
                tag_counts[topic] += 1
            d_id = tag_to_domain.get(topic)
            if d_id:
                hit_domains.add(d_id)
        for d_id in hit_domains:
            domain_counts[d_id] += 1
    return tag_counts, domain_counts


def _entries_json_payload(
    entries: Sequence[EntryRecord],
    views: Sequence[SourceView],
    verdicts: dict[str, Verdict],
    tag_counts: dict[str, int],
    generated_at: str,
) -> dict[str, object]:
    source_idx = {view.info.id: i for i, view in enumerate(views)}
    tag_idx = {tag: i for i, tag in enumerate(CANONICAL_TAGS)}
    records: list[list[object]] = []
    for entry in entries:
        verdict = verdicts.get(entry.url)
        flags = 1 if entry.backfill else 0
        if verdict is None:
            flags |= 2
        elif verdict.verdict == "keep":
            flags |= 4
        orig = (entry.title or "").strip()
        chinese = is_chinese_title(orig)
        raw_zh = "" if verdict is None else (verdict.title_zh or "").strip()
        raw_en = "" if verdict is None else (verdict.title_en or "").strip()
        zh = raw_zh if (not chinese and raw_zh and raw_zh != orig) else ""
        en = raw_en if (chinese and raw_en and raw_en != orig) else ""
        t_idxs = sorted(
            tag_idx[topic]
            for topic in _entry_topics(entry, verdicts)
            if topic in tag_idx
        )
        records.append(
            [
                orig,
                zh,
                en,
                safe_href(entry.url) or "",
                published_day(
                    entry.published_at, entry.first_seen_at, generated_at
                ),
                source_idx[entry.source_id],
                t_idxs,
                flags,
            ]
        )

    domains = [
        {
            "id": domain_meta(group_zh).id,
            "zh": domain_meta(group_zh).zh,
            "en": domain_meta(group_zh).en,
            "short_zh": domain_meta(group_zh).short_zh,
            "short_en": domain_meta(group_zh).short_en,
            "tags": [tag_idx[tag] for tag in group_tags],
        }
        for group_zh, group_tags in CANONICAL_GROUPS
    ]
    return {
        "version": 3,
        "generated_at": generated_at,
        "sources": [
            [
                view.info.id,
                view.info.name,
                view.page_name,
                view.info.source_type,
                1 if view.info.has_icon else 0,
            ]
            for view in views
        ],
        "domains": domains,
        "tags": [
            [tag, TAG_LABELS_EN[tag], tag_counts[tag], TAG_SLUGS[tag]]
            for tag in CANONICAL_TAGS
        ],
        "entries": records,
    }

def _latest_data_timestamp(
    run_rows: Sequence[sqlite3.Row],
    entries: Sequence[EntryRecord],
    fallback: datetime | None,
) -> str:
    candidates = [str(run["fetched_at"]) for run in run_rows if run["fetched_at"]]
    if not candidates:
        candidates = [entry.first_seen_at for entry in entries if entry.first_seen_at]
    if candidates:
        return max(candidates)
    if fallback is not None:
        return fallback.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return ""


def _format_updated_label(iso_value: str) -> str:
    if not iso_value:
        return "—"
    if len(iso_value) >= 16 and iso_value[10] == "T":
        return f"{iso_value[:10]} {iso_value[11:16]} UTC"
    return iso_value[:10]

def _freshness_text(metrics: FreshnessMetrics, lang: str) -> tuple[str, str]:
    if lang != "en":
        return metrics.status, metrics.detail
    status = t(lang, FRESHNESS_STATUS_KEYS[metrics.status])
    if metrics.latest_age_days is None:
        detail = t(lang, "freshness_undated", count=metrics.entries_90d)
    else:
        detail = t(
            lang,
            "freshness_dated",
            days=metrics.latest_age_days,
            count=metrics.entries_90d,
            avg=_format_average(metrics.average_interval_days),
        )
    return status, detail

def _source_top_tags(
    view: SourceView, verdicts: dict[str, Verdict], limit: int = 3
) -> tuple[str, ...]:
    counts: Counter[str] = Counter()
    for entry in view.visible_entries:
        for topic in _entry_topics(entry, verdicts):
            counts[topic] += 1
    if not counts:
        return ()
    order = {tag: i for i, tag in enumerate(CANONICAL_TAGS)}
    ranked = sorted(counts, key=lambda tag: (-counts[tag], order.get(tag, 999)))
    return tuple(ranked[:limit])

def build_site(
    db_path: str | Path,
    out_dir: str | Path,
    *,
    verdicts_path: str | Path | None = None,
    sources: Sequence[Source] | None = None,
    now: datetime | None = None,
    site_origin: str | None = None,
    web_dir: str | Path | None = None,
) -> BuildResult:
    """读取 db_path，用 Astro 写阅读页，再覆盖索引、图标、订阅产物和 `_headers`。

    `pnpm build` 非 0 退出会直接抛错。调用方不得把残缺输出同步到 site 分支。
    """
    from blog_aggregator.site_renderer import (
        build_astro_dist,
        merge_astro_dist,
        resolve_web_dir,
    )

    freshness_now = now or datetime.now(timezone.utc)
    astro_dist = build_astro_dist(
        db_path,
        resolve_web_dir(web_dir),
        verdicts_path=verdicts_path,
        sources=sources,
        now=freshness_now,
        site_origin=site_origin,
    )

    out = Path(out_dir).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    for stale_root in (out, out / "en"):
        for stale in (stale_root / "tags", stale_root / "categories"):
            if stale.is_dir():
                shutil.rmtree(stale)

    verdicts = load_verdicts(verdicts_path)
    with Store(db_path) as store:
        entry_rows = store.entries()
        run_rows = store.source_runs()

    entries = [EntryRecord.from_row(row) for row in entry_rows]
    entries_by_source: dict[str, list[EntryRecord]] = defaultdict(list)
    for entry in entries:
        entries_by_source[entry.source_id].append(entry)
    runs_by_source: dict[str, list[sqlite3.Row]] = defaultdict(list)
    for run in run_rows:
        runs_by_source[run["source_id"]].append(run)

    catalog_sources = tuple(SOURCES if sources is None else sources)
    all_source_ids = [s.id for s in catalog_sources] + sorted(
        (set(entries_by_source) | set(runs_by_source))
        - {s.id for s in catalog_sources}
    )
    source_infos = _source_infos(
        set(entries_by_source) | set(runs_by_source),
        catalog_sources,
        available_icons=_available_icon_ids(),
    )
    page_names = _source_page_names([info.id for info in source_infos])
    generated_iso = _latest_data_timestamp(run_rows, entries, now)
    views = [
        _source_view(
            info,
            page_names[info.id],
            entries_by_source.get(info.id, ()),
            runs_by_source.get(info.id, ()),
            verdicts,
            freshness_now,
        )
        for info in source_infos
    ]

    visible = [entry for entry in entries if _is_kept_visible(entry, verdicts)]
    home_entries = sort_home_entries(visible)
    tag_counts, _domain_counts = _compute_taxonomy_counts(home_entries, verdicts)
    active_tag_count = sum(1 for count in tag_counts.values() if count > 0)
    payload = _entries_json_payload(
        home_entries, views, verdicts, tag_counts, generated_iso
    )

    merge_astro_dist(astro_dist, out)
    _copy_site_icons(out, all_source_ids)
    data_dir = out / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "entries.json").write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    write_syndication(
        out,
        entries=entries,
        verdicts=verdicts,
        views=views,
        generated_at=generated_iso,
        now=freshness_now,
        origin=site_origin,
    )
    (out / "_headers").write_text(render_headers(), encoding="utf-8")

    return BuildResult(
        out_dir=out,
        home_entries=len(home_entries),
        source_pages=len(views),
        browse_entries=len(home_entries),
        tag_count=active_tag_count,
        category_count=0,
    )
