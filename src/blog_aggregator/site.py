"""从 SQLite 生成纯静态站点：首页、按源、按标签与按分类浏览页。"""

from __future__ import annotations

import html
import hashlib
import json
import re
import sqlite3
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from itertools import groupby
from pathlib import Path
from urllib.parse import urlparse

from blog_aggregator.catalog import SOURCES, Source
from blog_aggregator.store import Store
from blog_aggregator.verdicts import Verdict, load_verdicts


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
    tag_pages: int = 0
    category_pages: int = 0


@dataclass(frozen=True)
class BrowsePage:
    name: str
    page_name: str
    entries: tuple[EntryRecord, ...]


@dataclass(frozen=True)
class SiteLinks:
    stylesheet: str
    home_href: str
    sources_href: str
    tags_href: str
    categories_href: str
    tag_href: str
    category_href: str


ROOT_LINKS = SiteLinks(
    stylesheet="./style.css",
    home_href="./index.html",
    sources_href="./sources/index.html",
    tags_href="./tags/index.html",
    categories_href="./categories/index.html",
    tag_href="./tags/",
    category_href="./categories/",
)

SOURCES_LINKS = SiteLinks(
    stylesheet="../style.css",
    home_href="../index.html",
    sources_href="./index.html",
    tags_href="../tags/index.html",
    categories_href="../categories/index.html",
    tag_href="../tags/",
    category_href="../categories/",
)

TAGS_LINKS = SiteLinks(
    stylesheet="../style.css",
    home_href="../index.html",
    sources_href="../sources/index.html",
    tags_href="./index.html",
    categories_href="../categories/index.html",
    tag_href="./",
    category_href="../categories/",
)

CATEGORIES_LINKS = SiteLinks(
    stylesheet="../style.css",
    home_href="../index.html",
    sources_href="../sources/index.html",
    tags_href="../tags/index.html",
    categories_href="./index.html",
    tag_href="../tags/",
    category_href="./",
)

INDEX_HEAD_LIMIT = 30
SLUG_MAX_LENGTH = 48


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


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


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
    return str(name).strip().casefold()


def _unique_names(names: Sequence[str]) -> list[str]:
    seen: set[str] = set()
    unique: list[str] = []
    for name in names:
        key = _normalize_name(name)
        if not key or key in seen:
            continue
        seen.add(key)
        unique.append(name)
    return unique


def _slug_base(name: str) -> str:
    if name.isascii():
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        if slug and len(slug) <= SLUG_MAX_LENGTH:
            return slug
    digest = hashlib.sha256(name.encode("utf-8")).hexdigest()[:10]
    return f"n-{digest}"


def _build_browse_index(
    memberships: Sequence[tuple[EntryRecord, str]],
) -> tuple[tuple[BrowsePage, ...], dict[str, str]]:
    spellings: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    grouped: dict[str, dict[str, EntryRecord]] = defaultdict(dict)
    order: dict[str, int] = {}
    for entry, name in memberships:
        key = _normalize_name(name)
        if not key:
            continue
        if entry.url not in grouped[key]:
            grouped[key][entry.url] = entry
            spellings[key][name] += 1
        order.setdefault(key, len(order))
    keys = sorted(
        grouped,
        key=lambda key: (-len(grouped[key]), order[key], key),
    )
    used: set[str] = set()
    pages: list[BrowsePage] = []
    name_map: dict[str, str] = {}
    for key in keys:
        display = max(
            spellings[key],
            key=lambda spelling: (spellings[key][spelling], spelling),
        )
        base = _slug_base(key)
        candidate = base
        suffix = 2
        while candidate in used:
            candidate = f"{base}-{suffix}"
            suffix += 1
        used.add(candidate)
        name_map[key] = f"{candidate}.html"
        pages.append(
            BrowsePage(
                name=display,
                page_name=name_map[key],
                entries=tuple(
                    sorted(
                        grouped[key].values(),
                        key=lambda entry: (
                            entry.first_seen_at,
                            entry.published_at,
                            entry.url,
                        ),
                        reverse=True,
                    )
                ),
            )
        )
    return tuple(pages), name_map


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
    entries_90d = sum(
        1 for moment in published if cutoff <= moment <= now
    )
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
            (
                average_interval_days == 0
                and latest_age_days > 0
            )
            or (
                average_interval_days > 0
                and latest_age_days > 3 * average_interval_days
            )
        )
    ):
        status = "疑似停更"
    elif published and (
        entries_90d == 0
        or (
            average_interval_days is not None
            and average_interval_days >= 30
        )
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


def _average_interval_days(
    published: Sequence[datetime],
) -> float | None:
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


def _source_infos(
    entry_source_ids: set[str],
    sources: Sequence[Source] = SOURCES,
) -> list[SourceInfo]:
    infos: list[SourceInfo] = []
    configured_ids: set[str] = set()
    for source in sources:
        infos.append(
            SourceInfo(
                id=source.id,
                name=source.name,
                feed_url=safe_href(source.url),
                homepage_url=safe_href(source.link_base),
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
            )
        )
    return infos


def _sort_by_url(entries: Sequence[EntryRecord]) -> list[EntryRecord]:
    return sorted(entries, key=lambda entry: entry.url)


def sort_home_entries(entries: Sequence[EntryRecord]) -> list[EntryRecord]:
    """first_seen_at DESC，其次 published_at DESC，最后 url ASC。"""
    ordered = _sort_by_url(entries)
    ordered.sort(key=lambda entry: entry.published_at, reverse=True)
    ordered.sort(key=lambda entry: entry.first_seen_at, reverse=True)
    return ordered


def sort_source_entries(entries: Sequence[EntryRecord]) -> list[EntryRecord]:
    """published_at DESC，其次 first_seen_at DESC，最后 url ASC。"""
    ordered = _sort_by_url(entries)
    ordered.sort(key=lambda entry: entry.first_seen_at, reverse=True)
    ordered.sort(key=lambda entry: entry.published_at, reverse=True)
    return ordered


def _is_dropped(entry: EntryRecord, verdicts: dict[str, Verdict]) -> bool:
    verdict = verdicts.get(entry.url)
    return verdict is not None and verdict.verdict == "drop"


def _is_kept_visible(entry: EntryRecord, verdicts: dict[str, Verdict]) -> bool:
    return entry.filter_reason is None and not _is_dropped(entry, verdicts)


def _is_filtered(entry: EntryRecord, verdicts: dict[str, Verdict]) -> bool:
    return entry.filter_reason is not None or _is_dropped(entry, verdicts)


def _source_view(
    info: SourceInfo,
    page_name: str,
    entries: Sequence[EntryRecord],
    runs: Sequence[sqlite3.Row],
    verdicts: dict[str, Verdict],
    now: datetime | None = None,
) -> SourceView:
    ordered = sort_source_entries(entries)
    visible = tuple(entry for entry in ordered if _is_kept_visible(entry, verdicts))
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


def build_site(
    db_path: str | Path,
    out_dir: str | Path,
    *,
    verdicts_path: str | Path | None = None,
    sources: Sequence[Source] | None = None,
    now: datetime | None = None,
) -> BuildResult:
    """读取 db_path，把完整静态站点写入 out_dir。"""
    out = Path(out_dir).expanduser()
    sources_dir = out / "sources"
    sources_dir.mkdir(parents=True, exist_ok=True)
    tags_dir = out / "tags"
    tags_dir.mkdir(parents=True, exist_ok=True)
    categories_dir = out / "categories"
    categories_dir.mkdir(parents=True, exist_ok=True)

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
    source_infos = _source_infos(
        set(entries_by_source) | set(runs_by_source),
        catalog_sources,
    )
    page_names = _source_page_names([info.id for info in source_infos])
    freshness_now = now or datetime.now(timezone.utc)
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

    home_entries = sort_home_entries(
        [
            entry
            for entry in entries
            if not entry.backfill and _is_kept_visible(entry, verdicts)
        ]
    )
    days = tuple(
        (day, tuple(group))
        for day, group in groupby(
            home_entries, key=lambda entry: entry.first_seen_at[:10]
        )
    )
    tag_memberships = [
        (entry, topic)
        for entry in entries
        if (verdict := verdicts.get(entry.url)) is not None
        and verdict.verdict == "keep"
        for topic in verdict.topics
    ]
    category_memberships = [
        (entry, category)
        for entry in entries
        if _is_kept_visible(entry, verdicts)
        for category in entry.categories
    ]
    tag_pages, tag_names = _build_browse_index(tag_memberships)
    category_pages, category_names = _build_browse_index(
        category_memberships
    )
    source_page_by_id = {view.info.id: view.page_name for view in views}
    source_info_by_id = {view.info.id: view.info for view in views}

    (out / "style.css").write_text(STYLE_CSS, encoding="utf-8")
    (out / "index.html").write_text(
        _render_home(days, views, verdicts, tag_names), encoding="utf-8"
    )
    (sources_dir / "index.html").write_text(
        _render_sources_index(views, links=SOURCES_LINKS), encoding="utf-8"
    )
    for view in views:
        (sources_dir / view.page_name).write_text(
            _render_source_page(view, verdicts, tag_names),
            encoding="utf-8",
        )
    (tags_dir / "index.html").write_text(
        _render_browse_index(tag_pages, kind="tags"),
        encoding="utf-8",
    )
    (categories_dir / "index.html").write_text(
        _render_browse_index(category_pages, kind="categories"),
        encoding="utf-8",
    )
    for page in tag_pages:
        (tags_dir / page.page_name).write_text(
            _render_browse_page(
                page,
                "tags",
                verdicts,
                tag_names,
                category_names,
                source_info_by_id,
                source_page_by_id,
            ),
            encoding="utf-8",
        )
    for page in category_pages:
        (categories_dir / page.page_name).write_text(
            _render_browse_page(
                page,
                "categories",
                verdicts,
                tag_names,
                category_names,
                source_info_by_id,
                source_page_by_id,
            ),
            encoding="utf-8",
        )

    return BuildResult(
        out_dir=out,
        home_entries=len(home_entries),
        source_pages=len(views),
        tag_pages=len(tag_pages),
        category_pages=len(category_pages),
    )


def _layout(
    *,
    title: str,
    links: SiteLinks,
    active: str,
    main_html: str,
) -> str:
    home_active = (
        ' class="active" aria-current="page"' if active == "home" else ""
    )
    sources_active = (
        ' class="active" aria-current="page"' if active == "sources" else ""
    )
    tags_active = (
        ' class="active" aria-current="page"' if active == "tags" else ""
    )
    categories_active = (
        ' class="active" aria-current="page"'
        if active == "categories"
        else ""
    )
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(title)}</title>
<link rel="stylesheet" href="{_esc(links.stylesheet)}">
</head>
<body>
<header class="site-header">
  <div class="wrap">
    <a class="site-title" href="{_esc(links.home_href)}">工程博客聚合</a>
    <nav class="nav" aria-label="主导航">
      <a{home_active} href="{_esc(links.home_href)}">首页</a>
      <a{sources_active} href="{_esc(links.sources_href)}">按源浏览</a>
      <a{tags_active} href="{_esc(links.tags_href)}">按标签检索</a>
      <a{categories_active} href="{_esc(links.categories_href)}">按分类筛选</a>
    </nav>
  </div>
</header>
<main class="wrap">
{main_html}
</main>
<footer class="site-footer">
  <div class="wrap">纯静态页面 · 无 JavaScript · 由 blog-aggregator 生成</div>
</footer>
</body>
</html>
"""


def _external_title(title: str, url: str) -> str:
    href = safe_href(url)
    if href is None:
        return (
            '<span class="entry-title entry-title-plain" '
            'title="不支持的链接协议">'
            f"{_esc(title)}</span>"
        )
    return (
        f'<a class="entry-title" href="{_esc(href)}" '
        f'rel="noopener noreferrer">{_esc(title)}</a>'
    )


def _published_html(value: str) -> str:
    if not value:
        return '<span class="published muted">—</span>'
    return (
        f'<time class="published" datetime="{_esc(value)}">'
        f"{_esc(value[:10])}</time>"
    )


def _timestamp_html(value: str | None) -> str:
    if not value:
        return '<span class="muted">—</span>'
    label = value
    if len(value) >= 16 and value[10] == "T":
        label = f"{value[:10]} {value[11:16]} UTC"
    return f'<time datetime="{_esc(value)}">{_esc(label)}</time>'


def _topics_html(
    verdict: Verdict | None,
    tag_names: dict[str, str],
    tag_href: str,
) -> str:
    if (
        verdict is None
        or verdict.verdict != "keep"
        or not verdict.topics
    ):
        return ""
    topics = "".join(
        (
            f'<a class="topic" href="{_esc(tag_href + page_name)}">'
            f"{_esc(topic)}</a>"
            if (page_name := tag_names.get(_normalize_name(topic)))
            else f'<span class="topic">{_esc(topic)}</span>'
        )
        for topic in _unique_names(verdict.topics)[:3]
    )
    return f'<span class="topics" aria-label="主题">{topics}</span>'


def _entry_list_item(
    entry: EntryRecord,
    verdict: Verdict | None,
    *,
    source_link: tuple[str, str] | None = None,
    show_backfill: bool = False,
    tag_names: dict[str, str] | None = None,
    tag_href: str = ROOT_LINKS.tag_href,
    category_names: dict[str, str] | None = None,
    category_href: str = ROOT_LINKS.category_href,
) -> str:
    badges: list[str] = []
    if show_backfill and entry.backfill:
        badges.append('<span class="badge badge-backfill">存量</span>')
    if verdict is None:
        badges.append('<span class="badge badge-pending">未判定</span>')

    meta: list[str] = []
    if source_link is not None:
        name, href = source_link
        meta.append(
            f'<a class="source-link" href="{_esc(href)}">{_esc(name)}</a>'
        )
    if category_names:
        meta.extend(
            f'<a class="category-link" href="{_esc(category_href + page_name)}">'
            f"{_esc(category)}</a>"
            for category in _unique_names(entry.categories)
            if (page_name := category_names.get(_normalize_name(category)))
        )
    meta.append(_published_html(entry.published_at))
    meta_html = '<span class="sep">·</span>'.join(meta)

    return (
        '<li class="entry">'
        f'<div class="entry-main">{_external_title(entry.title, entry.url)}'
        f'{"".join(badges)}{_topics_html(verdict, tag_names or {}, tag_href)}'
        "</div>"
        f'<div class="entry-meta">{meta_html}</div>'
        "</li>"
    )


def _filtered_entry_item(
    entry: EntryRecord, verdict: Verdict | None
) -> str:
    badges: list[str] = []
    if entry.backfill:
        badges.append('<span class="badge badge-backfill">存量</span>')
    if entry.filter_reason is not None:
        badges.append('<span class="badge badge-filtered">分类过滤</span>')
    if verdict is not None and verdict.verdict == "drop":
        badges.append('<span class="badge badge-drop">LLM drop</span>')

    reasons: list[str] = []
    if entry.filter_reason is not None:
        reasons.append(
            '<span class="reason reason-filter">分类过滤：'
            f"<code>{_esc(entry.filter_reason)}</code></span>"
        )
    if verdict is not None and verdict.verdict == "drop":
        reason = verdict.reason or "—"
        reasons.append(
            '<span class="reason reason-verdict">'
            f"LLM drop：{_esc(reason)}</span>"
        )
        details = []
        if verdict.model:
            details.append(f"模型 {verdict.model}")
        if verdict.prompt_version:
            details.append(f"prompt {verdict.prompt_version}")
        if verdict.input_source:
            details.append(f"输入 {verdict.input_source}")
        if details:
            reasons.append(
                f'<span class="verdict-meta muted">'
                f"{_esc(' · '.join(details))}</span>"
            )

    return (
        '<li class="entry entry-filtered">'
        f'<div class="entry-main">{_external_title(entry.title, entry.url)}'
        f'{"".join(badges)}</div>'
        f'<div class="entry-meta">{_published_html(entry.published_at)}</div>'
        f'<div class="entry-reasons">{"".join(reasons)}</div>'
        "</li>"
    )


def _render_home(
    days: Sequence[tuple[str, Sequence[EntryRecord]]],
    views: Sequence[SourceView],
    verdicts: dict[str, Verdict],
    tag_names: dict[str, str],
) -> str:
    info_by_id = {view.info.id: view.info for view in views}
    page_by_id = {view.info.id: view.page_name for view in views}
    parts: list[str] = [
        "<h1>最新文章</h1>",
        '<p class="lede">按首次发现时间（UTC）分日；存量、分类过滤和 '
        "LLM drop 条目只在按源浏览页出现。</p>",
    ]
    if not days:
        parts.append('<p class="empty">还没有可展示的条目。</p>')
    for day, entries in days:
        label = day or "未知日期"
        datetime_attr = f' datetime="{_esc(day)}"' if day else ""
        parts.append('<section class="day-group">')
        parts.append(
            f'<h2 class="day-heading"><time{datetime_attr}>{_esc(label)}'
            '</time><span class="tz">UTC</span></h2>'
        )
        parts.append('<ol class="entries">')
        for entry in entries:
            info = info_by_id.get(entry.source_id)
            source_name = info.name if info is not None else entry.source_id
            page_name = page_by_id.get(entry.source_id)
            source_href = (
                f"./sources/{page_name}"
                if page_name is not None
                else "../index.html"
            )
            parts.append(
                _entry_list_item(
                    entry,
                    verdicts.get(entry.url),
                    source_link=(source_name, source_href),
                    tag_names=tag_names,
                )
            )
        parts.append("</ol>")
        parts.append("</section>")

    return _layout(
        title="工程博客聚合 · 首页",
        links=ROOT_LINKS,
        active="home",
        main_html="\n".join(parts),
    )


def _freshness_html(metrics: FreshnessMetrics | None) -> str:
    if metrics is None:
        return '<span class="muted">—</span>'
    detail = (
        f' <span class="muted">{_esc(metrics.detail)}</span>'
        if metrics.detail
        else ""
    )
    return f'<span class="freshness-status">{_esc(metrics.status)}</span>{detail}'


def _error_html(view: SourceView) -> str:
    if view.last_error is None:
        return '<span class="muted">—</span>'
    at = (
        f' <span class="muted">（{_esc(view.last_error_at)}）</span>'
        if view.last_error_at
        else ""
    )
    return f'<span class="error-text">{_esc(view.last_error)}</span>{at}'


def _render_sources_index(
    views: Sequence[SourceView],
    *,
    links: SiteLinks,
) -> str:
    show_freshness = any(view.freshness is not None for view in views)
    parts: list[str] = [
        "<h1>按源浏览</h1>",
        f'<p class="lede">共 {len(views)} 个源。点击源名查看该源全部条目。</p>',
        '<div class="table-wrap">',
        '<table class="source-table">',
        "<thead><tr><th>源</th><th>最新文章</th><th>最近成功抓取</th>"
        '<th>最近错误</th><th class="num">条目数</th>'
        + ("<th>新鲜度</th>" if show_freshness else "")
        + "</tr></thead>",
        "<tbody>",
    ]
    for view in views:
        freshness_cell = (
            f'<td class="freshness">{_freshness_html(view.freshness)}</td>'
            if show_freshness
            else ""
        )
        parts.append(
            "<tr>"
            f'<td class="source-cell"><a href="./{_esc(view.page_name)}">'
            f"{_esc(view.info.name)}</a></td>"
            f"<td>{_published_html(view.latest_published_at)}</td>"
            f"<td>{_timestamp_html(view.last_ok_at)}</td>"
            f'<td class="error-cell">{_error_html(view)}</td>'
            f'<td class="num">{len(view.entries)}</td>'
            f"{freshness_cell}"
            "</tr>"
        )
    parts.extend(
        [
            "</tbody>",
            "</table>",
            "</div>",
            '<p class="note">「最近错误」显示最近一次失败抓取的原因；'
            "之后即使抓取成功也会保留展示。</p>",
        ]
    )
    return _layout(
        title="工程博客聚合 · 按源浏览",
        links=links,
        active="sources",
        main_html="\n".join(parts),
    )


def _source_links_html(info: SourceInfo) -> str:
    links: list[str] = []
    if info.homepage_url:
        links.append(
            f'<a href="{_esc(info.homepage_url)}" '
            'rel="noopener noreferrer">主页</a>'
        )
    if info.feed_url and info.feed_url != info.homepage_url:
        links.append(
            f'<a href="{_esc(info.feed_url)}" '
            'rel="noopener noreferrer">Feed / 入口</a>'
        )
    if not links:
        return '<span class="muted">—</span>'
    return '<span class="source-links">' + " · ".join(links) + "</span>"


def _render_source_page(
    view: SourceView,
    verdicts: dict[str, Verdict],
    tag_names: dict[str, str],
) -> str:
    info = view.info
    parts: list[str] = [
        '<p class="breadcrumb"><a href="../index.html">首页</a> / '
        '<a href="./index.html">按源浏览</a> / '
        f"{_esc(info.name)}</p>",
        f"<h1>{_esc(info.name)}</h1>",
        '<dl class="source-meta">',
        '<div><dt>链接</dt>'
        f"<dd>{_source_links_html(info)}</dd></div>",
        '<div><dt>最新文章</dt>'
        f"<dd>{_published_html(view.latest_published_at)}</dd></div>",
        '<div><dt>最近成功抓取</dt>'
        f"<dd>{_timestamp_html(view.last_ok_at)}</dd></div>",
        '<div><dt>最近错误</dt>'
        f'<dd class="error-cell">{_error_html(view)}</dd></div>',
        '<div><dt>条目总数</dt>'
        f'<dd class="num">{len(view.entries)}</dd></div>',
    ]
    if view.freshness is not None:
        parts.append(
            "<div><dt>新鲜度</dt>"
            f"<dd>{_freshness_html(view.freshness)}</dd></div>"
        )
    parts.extend(
        [
            "</dl>",
            '<h2 class="section-title">条目</h2>',
        ]
    )

    if view.visible_entries:
        items = "".join(
            _entry_list_item(
                entry,
                verdicts.get(entry.url),
                show_backfill=True,
                tag_names=tag_names,
                tag_href=SOURCES_LINKS.tag_href,
            )
            for entry in view.visible_entries
        )
        parts.append(f'<ol class="entries">{items}</ol>')
    else:
        parts.append('<p class="empty">暂无可见条目。</p>')

    parts.append('<details class="filtered">')
    parts.append(
        f"<summary>已过滤条目（{len(view.filtered_entries)}）</summary>"
    )
    parts.append('<div class="filtered-body">')
    if view.filtered_entries:
        items = "".join(
            _filtered_entry_item(entry, verdicts.get(entry.url))
            for entry in view.filtered_entries
        )
        parts.append(f'<ol class="entries">{items}</ol>')
    else:
        parts.append('<p class="muted">暂无已过滤条目。</p>')
    parts.append("</div>")
    parts.append("</details>")

    return _layout(
        title=f"工程博客聚合 · {info.name}",
        links=SOURCES_LINKS,
        active="sources",
        main_html="\n".join(parts),
    )


_BROWSE_META = {
    "tags": ("按标签检索", "标签"),
    "categories": ("按分类筛选", "分类"),
}


def _browse_index_items(
    pages: Sequence[BrowsePage],
    href_prefix: str,
) -> str:
    return "".join(
        '<li class="browse-item">'
        f'<a href="{_esc(href_prefix + page.page_name)}">'
        f"{_esc(page.name)}</a>"
        f'<span class="num">{len(page.entries)}</span>'
        "</li>"
        for page in pages
    )


def _browse_index_list(
    pages: Sequence[BrowsePage],
    href_prefix: str,
) -> str:
    return (
        f'<ol class="browse-list">'
        f"{_browse_index_items(pages, href_prefix)}</ol>"
    )


def _render_browse_index(
    pages: Sequence[BrowsePage],
    *,
    kind: str,
) -> str:
    title, noun = _BROWSE_META[kind]
    links = TAGS_LINKS if kind == "tags" else CATEGORIES_LINKS
    parts: list[str] = [
        f"<h1>{_esc(title)}</h1>",
        f'<p class="lede">共 {len(pages)} 个{noun}，按条目数倒序。</p>',
    ]
    href_prefix = links.tag_href if kind == "tags" else links.category_href
    if not pages:
        parts.append(f'<p class="empty">暂无{noun}。</p>')
    else:
        parts.append(
            _browse_index_list(pages[:INDEX_HEAD_LIMIT], href_prefix)
        )
        if len(pages) > INDEX_HEAD_LIMIT:
            tail = pages[INDEX_HEAD_LIMIT:]
            parts.append('<details class="browse-tail">')
            parts.append(
                f"<summary>更多{noun}（{len(tail)}）</summary>"
            )
            parts.append(_browse_index_list(tail, href_prefix))
            parts.append("</details>")
    return _layout(
        title=f"工程博客聚合 · {title}",
        links=links,
        active=kind,
        main_html="\n".join(parts),
    )


def _render_browse_page(
    page: BrowsePage,
    kind: str,
    verdicts: dict[str, Verdict],
    tag_names: dict[str, str],
    category_names: dict[str, str],
    source_infos: dict[str, SourceInfo],
    source_pages: dict[str, str],
) -> str:
    title, noun = _BROWSE_META[kind]
    links = TAGS_LINKS if kind == "tags" else CATEGORIES_LINKS
    index_href = (
        links.tags_href if kind == "tags" else links.categories_href
    )
    parts: list[str] = [
        f'<p class="breadcrumb"><a href="{_esc(links.home_href)}">首页</a> / '
        f'<a href="{_esc(index_href)}">'
        f"{_esc(title)}</a> / {_esc(page.name)}</p>",
        f"<h1>{_esc(page.name)}</h1>",
        f'<p class="lede">共 {len(page.entries)} 条目。</p>',
    ]
    if page.entries:
        items = "".join(
            _entry_list_item(
                entry,
                verdicts.get(entry.url),
                source_link=(
                    (
                        info.name
                        if (info := source_infos.get(entry.source_id))
                        else entry.source_id
                    ),
                    f"../sources/{source_pages[entry.source_id]}"
                    if entry.source_id in source_pages
                    else links.home_href,
                ),
                show_backfill=True,
                tag_names=tag_names,
                tag_href=links.tag_href,
                category_names=category_names,
                category_href=links.category_href,
            )
            for entry in page.entries
        )
        parts.append(f'<ol class="entries">{items}</ol>')
    else:
        parts.append(f'<p class="empty">暂无{noun}条目。</p>')
    return _layout(
        title=f"工程博客聚合 · {page.name}",
        links=links,
        active=kind,
        main_html="\n".join(parts),
    )


STYLE_CSS = """\
:root {
  color-scheme: light dark;
  --bg: #fbfaf7;
  --surface: #ffffff;
  --text: #1f2328;
  --muted: #667085;
  --border: #e4e7ec;
  --accent: #0b63b6;
  --pending-bg: #fff4d6;
  --pending-fg: #7a4d00;
  --backfill-bg: #eef0f3;
  --backfill-fg: #475467;
  --topic-bg: #eaf6ee;
  --topic-fg: #24653a;
  --filtered-bg: #f6f7f9;
  --error: #b42318;
}

@media (prefers-color-scheme: dark) {
  :root {
    --bg: #14171a;
    --surface: #1c2126;
    --text: #e8eaed;
    --muted: #9aa4b2;
    --border: #30363d;
    --accent: #7ab7ff;
    --pending-bg: #3d2f10;
    --pending-fg: #f5c451;
    --backfill-bg: #262c33;
    --backfill-fg: #b8c0cc;
    --topic-bg: #1c3324;
    --topic-fg: #8fd3a5;
    --filtered-bg: #191d21;
    --error: #ff8b80;
  }
}

* {
  box-sizing: border-box;
}

html {
  -webkit-text-size-adjust: 100%;
}

body {
  margin: 0;
  background: var(--bg);
  color: var(--text);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC",
    "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif;
  line-height: 1.65;
}

a {
  color: var(--accent);
  text-decoration: none;
}

a:hover {
  text-decoration: underline;
}

.wrap {
  width: min(100% - 2rem, 860px);
  margin-inline: auto;
}

.site-header {
  border-bottom: 1px solid var(--border);
  background: var(--surface);
}

.site-header .wrap {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem 1.5rem;
  padding-block: 0.9rem;
}

.site-title {
  color: var(--text);
  font-weight: 700;
  letter-spacing: 0.01em;
}

.nav {
  display: flex;
  gap: 1rem;
  margin-left: auto;
  font-size: 0.95rem;
}

.nav a {
  padding: 0.25rem 0;
  border-bottom: 2px solid transparent;
  color: var(--muted);
}

.nav a:hover,
.nav a.active {
  border-bottom-color: var(--accent);
  color: var(--text);
  text-decoration: none;
}

main {
  padding-block: 2rem 3rem;
}

h1 {
  margin: 0 0 0.4rem;
  font-size: 1.6rem;
  line-height: 1.25;
}

.section-title {
  margin: 2rem 0 0.75rem;
  font-size: 1.05rem;
}

.lede,
.note,
.muted {
  color: var(--muted);
}

.lede {
  margin-top: 0;
}

.note {
  margin-top: 0.9rem;
  font-size: 0.84rem;
}

.day-heading {
  display: flex;
  align-items: baseline;
  gap: 0.4rem;
  margin: 2rem 0 0.65rem;
  color: var(--muted);
  font-size: 0.95rem;
  font-weight: 600;
  letter-spacing: 0.04em;
}

.tz {
  font-size: 0.72rem;
  font-weight: 500;
}

.entries {
  display: grid;
  gap: 0.6rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.entry {
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--surface);
  padding: 0.8rem 0.95rem;
}

.entry-main {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: 0.45rem;
}

.entry-title {
  font-size: 1.02rem;
  font-weight: 600;
}

.entry-title-plain {
  color: var(--text);
}

.entry-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.35rem;
  margin-top: 0.3rem;
  color: var(--muted);
  font-size: 0.86rem;
}

.sep {
  color: var(--muted);
}

.badge {
  display: inline-block;
  border-radius: 999px;
  padding: 0.05rem 0.5rem;
  font-size: 0.72rem;
  font-weight: 600;
  line-height: 1.5;
  white-space: nowrap;
}

.badge-pending {
  background: var(--pending-bg);
  color: var(--pending-fg);
}

.badge-backfill {
  background: var(--backfill-bg);
  color: var(--backfill-fg);
}

.badge-filtered,
.badge-drop {
  background: var(--filtered-bg);
  color: var(--muted);
}

.topics {
  display: inline-flex;
  flex-wrap: wrap;
  gap: 0.3rem;
}

.topic {
  border-radius: 999px;
  background: var(--topic-bg);
  color: var(--topic-fg);
  padding: 0.03rem 0.45rem;
  font-size: 0.73rem;
  white-space: nowrap;
}

a.topic:hover {
  text-decoration: underline;
}

.category-link {
  border-bottom: 1px dotted var(--border);
}

.browse-list {
  display: grid;
  gap: 0.45rem;
  margin: 1rem 0 0;
  padding: 0;
  list-style: none;
}

.browse-item {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 1rem;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--surface);
  padding: 0.6rem 0.95rem;
}

.browse-item .num {
  flex: none;
}

details.browse-tail {
  margin-top: 1rem;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--surface);
}

details.browse-tail summary {
  cursor: pointer;
  padding: 0.8rem 0.95rem;
  font-weight: 600;
}

details.browse-tail .browse-list {
  margin: 0;
  padding: 0 0.95rem 0.95rem;
}

details.browse-tail .browse-item {
  background: var(--bg);
}

.table-wrap {
  overflow-x: auto;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--surface);
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.9rem;
}

th,
td {
  padding: 0.65rem 0.8rem;
  border-bottom: 1px solid var(--border);
  text-align: left;
  vertical-align: top;
  white-space: nowrap;
}

th {
  color: var(--muted);
  font-size: 0.78rem;
  font-weight: 600;
  letter-spacing: 0.05em;
}

tbody tr:last-child td {
  border-bottom: 0;
}

td.error-cell {
  min-width: 12rem;
  white-space: normal;
}

td.freshness {
  min-width: 18rem;
  white-space: normal;
}

.freshness-status {
  font-weight: 600;
}

.error-text {
  color: var(--error);
}

.num {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.source-meta {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
  gap: 0.75rem 1.5rem;
  margin: 1.25rem 0 0;
  padding: 1rem;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--surface);
}

.source-meta dt {
  color: var(--muted);
  font-size: 0.78rem;
  letter-spacing: 0.04em;
}

.source-meta dd {
  margin: 0.1rem 0 0;
}

.breadcrumb {
  margin: 0 0 0.5rem;
  color: var(--muted);
  font-size: 0.85rem;
}

details.filtered {
  margin-top: 2rem;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--surface);
}

details.filtered summary {
  cursor: pointer;
  padding: 0.8rem 0.95rem;
  font-weight: 600;
}

.filtered-body {
  padding: 0 0.95rem 0.95rem;
}

.entry-filtered {
  background: var(--filtered-bg);
}

.entry-reasons {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
  margin-top: 0.35rem;
  color: var(--muted);
  font-size: 0.84rem;
}

.reason {
  overflow-wrap: anywhere;
}

.entry-title,
.entry-meta,
.entry-reasons {
  overflow-wrap: anywhere;
}

.empty {
  color: var(--muted);
}

.site-footer {
  border-top: 1px solid var(--border);
  padding-block: 1.25rem;
  color: var(--muted);
  font-size: 0.82rem;
}

@media (max-width: 640px) {
  .wrap {
    width: min(100% - 1.25rem, 860px);
  }

  main {
    padding-block: 1.25rem 2rem;
  }

  .entry {
    padding: 0.7rem 0.8rem;
  }

  th,
  td {
    padding: 0.55rem 0.6rem;
  }
}
"""
