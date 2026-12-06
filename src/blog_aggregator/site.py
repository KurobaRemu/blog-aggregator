"""从 SQLite 生成纯静态站点与单页筛选索引。"""

from __future__ import annotations

import html
import json
import re
import shutil
import sqlite3
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from itertools import groupby
from pathlib import Path
from urllib.parse import quote, urlparse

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
    browse_entries: int = 0
    tag_count: int = 0
    category_count: int = 0


@dataclass(frozen=True)
class SiteLinks:
    stylesheet: str
    home_href: str
    sources_href: str
    browse_href: str
    browse_query_href: str


ROOT_LINKS = SiteLinks(
    stylesheet="./style.css",
    home_href="./index.html",
    sources_href="./sources/index.html",
    browse_href="./browse.html",
    browse_query_href="./browse.html?",
)

SOURCES_LINKS = SiteLinks(
    stylesheet="../style.css",
    home_href="../index.html",
    sources_href="./index.html",
    browse_href="../browse.html",
    browse_query_href="../browse.html?",
)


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
    return " ".join(str(name).strip().split()).casefold()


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
    for stale in (out / "tags", out / "categories"):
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
    visible = [entry for entry in entries if _is_kept_visible(entry, verdicts)]
    tag_memberships = [
        (entry, topic)
        for entry in visible
        if (verdict := verdicts.get(entry.url)) is not None
        and verdict.verdict == "keep"
        for topic in verdict.topics
    ]
    category_memberships = [
        (entry, category)
        for entry in visible
        for category in entry.categories
    ]
    tags, tag_index = _build_name_table(tag_memberships)
    categories, category_index = _build_name_table(category_memberships)
    browse_entries = sort_browse_entries(visible)
    browse_index = _browse_index(
        browse_entries,
        views,
        verdicts,
        tags,
        tag_index,
        categories,
        category_index,
    )

    (out / "style.css").write_text(STYLE_CSS, encoding="utf-8")
    (out / "index.html").write_text(
        _render_home(days, views, verdicts), encoding="utf-8"
    )
    (sources_dir / "index.html").write_text(
        _render_sources_index(views, links=SOURCES_LINKS), encoding="utf-8"
    )
    for view in views:
        (sources_dir / view.page_name).write_text(
            _render_source_page(view, verdicts),
            encoding="utf-8",
        )
    (out / "browse.html").write_text(BROWSE_HTML, encoding="utf-8")
    (out / "browse.js").write_text(BROWSE_JS, encoding="utf-8")
    (out / "browse-index.json").write_text(
        json.dumps(browse_index, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    return BuildResult(
        out_dir=out,
        home_entries=len(home_entries),
        source_pages=len(views),
        browse_entries=len(browse_entries),
        tag_count=len(tags),
        category_count=len(categories),
    )


def _browse_index(
    entries: Sequence[EntryRecord],
    views: Sequence[SourceView],
    verdicts: dict[str, Verdict],
    tags: list[list[object]],
    tag_index: dict[str, int],
    categories: list[list[object]],
    category_index: dict[str, int],
) -> dict[str, object]:
    source_idx = {view.info.id: index for index, view in enumerate(views)}
    records: list[list[object]] = []
    for entry in entries:
        verdict = verdicts.get(entry.url)
        flags = 1 if entry.backfill else 0
        if verdict is None:
            flags |= 2
        elif verdict.verdict == "keep":
            flags |= 4
        tag_idxs: list[int] = []
        if verdict is not None and verdict.verdict == "keep":
            for topic in _unique_names(verdict.topics):
                position = tag_index.get(_normalize_name(topic))
                if position is not None:
                    tag_idxs.append(position)
        cat_idxs: list[int] = []
        for category in _unique_names(entry.categories):
            position = category_index.get(_normalize_name(category))
            if position is not None:
                cat_idxs.append(position)
        tag_idxs.sort()
        cat_idxs.sort()
        records.append(
            [
                entry.title,
                safe_href(entry.url) or "",
                entry.published_at[:10],
                source_idx[entry.source_id],
                flags,
                tag_idxs,
                cat_idxs,
            ]
        )
    return {
        "version": 1,
        "sources": [
            [view.info.id, view.info.name, view.page_name] for view in views
        ],
        "tags": tags,
        "categories": categories,
        "entries": records,
    }


def _layout(
    *,
    title: str,
    links: SiteLinks,
    active: str,
    main_html: str,
    footer: str = "纯静态页面 · 无 JavaScript · 由 blog-aggregator 生成",
    extra_body: str = "",
) -> str:
    home_active = (
        ' class="active" aria-current="page"' if active == "home" else ""
    )
    sources_active = (
        ' class="active" aria-current="page"' if active == "sources" else ""
    )
    browse_active = (
        ' class="active" aria-current="page"' if active == "browse" else ""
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
      <a{browse_active} href="{_esc(links.browse_href)}">筛选与搜索</a>
    </nav>
  </div>
</header>
<main class="wrap">
{main_html}
</main>
<footer class="site-footer">
  <div class="wrap">{footer}</div>
</footer>
{extra_body}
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
    query_href: str,
) -> str:
    if (
        verdict is None
        or verdict.verdict != "keep"
        or not verdict.topics
    ):
        return ""

    def topic_link(topic: str) -> str:
        href = query_href + "tag=" + quote(topic, safe="")
        return f'<a class="topic" href="{_esc(href)}">{_esc(topic)}</a>'

    topics = "".join(
        topic_link(topic) for topic in _unique_names(verdict.topics)[:3]
    )
    return f'<span class="topics" aria-label="主题">{topics}</span>'


def _entry_list_item(
    entry: EntryRecord,
    verdict: Verdict | None,
    *,
    source_link: tuple[str, str] | None = None,
    show_backfill: bool = False,
    query_href: str = ROOT_LINKS.browse_query_href,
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
    for category in _unique_names(entry.categories):
        href = query_href + "category=" + quote(category, safe="")
        meta.append(
            f'<a class="category-link" href="{_esc(href)}">'
            f"{_esc(category)}</a>"
        )
    meta.append(_published_html(entry.published_at))
    meta_html = '<span class="sep">·</span>'.join(meta)

    return (
        '<li class="entry">'
        f'<div class="entry-main">{_external_title(entry.title, entry.url)}'
        f'{"".join(badges)}{_topics_html(verdict, query_href)}'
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
                query_href=SOURCES_LINKS.browse_query_href,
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


BROWSE_HTML = _layout(
    title="工程博客聚合 · 筛选与搜索",
    links=ROOT_LINKS,
    active="browse",
    main_html="""\
<h1>筛选与搜索</h1>
<p class="lede">按关键词、标签、分类、来源、存量与判定状态组合筛选全站可见条目。</p>
<noscript><p class="empty">本页需要 JavaScript 加载索引并渲染结果；首页与按源浏览页无需 JavaScript。</p></noscript>
<form class="browse-panel" id="browse-form" autocomplete="off">
  <div class="field">
    <label for="browse-q">关键词</label>
    <input id="browse-q" name="q" type="search" placeholder="标题、来源名、标签或分类">
  </div>
  <div class="field-row">
    <div class="field">
      <label for="browse-tag">标签</label>
      <input id="browse-tag" name="tag" type="search" list="browse-tag-list" placeholder="全部标签">
      <datalist id="browse-tag-list"></datalist>
      <div class="chip-row" id="browse-tag-chips" aria-label="热门标签"></div>
    </div>
    <div class="field">
      <label for="browse-category">分类</label>
      <input id="browse-category" name="category" type="search" list="browse-category-list" placeholder="全部分类">
      <datalist id="browse-category-list"></datalist>
      <div class="chip-row" id="browse-category-chips" aria-label="热门分类"></div>
    </div>
  </div>
  <div class="field-row">
    <div class="field">
      <label for="browse-source">来源</label>
      <select id="browse-source" name="source"></select>
    </div>
    <div class="field">
      <label for="browse-status">判定状态</label>
      <select id="browse-status" name="status">
        <option value="all">全部</option>
        <option value="keep">仅 keep</option>
        <option value="pending">仅未判定</option>
      </select>
    </div>
    <div class="field field-check">
      <label for="browse-backfill"><input id="browse-backfill" name="backfill" type="checkbox" checked> 包含存量</label>
    </div>
  </div>
  <div class="browse-actions">
    <button type="button" id="browse-reset">清除筛选</button>
  </div>
</form>
<div class="browse-status" id="browse-status-bar" role="status">正在加载索引…</div>
<ol class="entries" id="browse-results"></ol>
<div class="browse-more-wrap"><button type="button" id="browse-more" hidden>加载更多</button></div>
""",
    footer="纯静态托管 · 筛选与搜索页由原生 JavaScript 驱动 · 由 blog-aggregator 生成",
    extra_body='<script src="./browse.js" defer></script>\n',
)


BROWSE_JS = r"""(function () {
  "use strict";

  var PAGE_SIZE = 100;
  var HOT_LIMIT = 12;
  var FLAG_BACKFILL = 1;
  var FLAG_PENDING = 2;
  var FLAG_KEEP = 4;
  var SAFE_URL = /^https?:\/\//i;

  var form = document.getElementById("browse-form");
  var fields = {
    q: document.getElementById("browse-q"),
    tag: document.getElementById("browse-tag"),
    category: document.getElementById("browse-category"),
    source: document.getElementById("browse-source"),
    backfill: document.getElementById("browse-backfill"),
    status: document.getElementById("browse-status")
  };
  var statusBar = document.getElementById("browse-status-bar");
  var results = document.getElementById("browse-results");
  var moreButton = document.getElementById("browse-more");
  var resetButton = document.getElementById("browse-reset");

  var sources = [];
  var tags = [];
  var categories = [];
  var entries = [];
  var searchTexts = [];
  var currentMatched = [];
  var visibleCount = 0;

  function normalize(value) {
    return String(value || "").trim().split(/\s+/).filter(Boolean).join(" ").toLowerCase();
  }

  function element(tag, className, text) {
    var node = document.createElement(tag);
    if (className) { node.className = className; }
    if (text !== undefined) { node.textContent = text; }
    return node;
  }

  function clear(node) {
    while (node.firstChild) { node.removeChild(node.firstChild); }
  }

  function decodeName(value, table) {
    var label = normalize(value);
    if (!label) { return ""; }
    for (var index = 0; index < table.length; index += 1) {
      if (normalize(table[index][0]) === label) { return table[index][0]; }
    }
    if (/[;,]/.test(value)) {
      return value.split(/[;,]/).map(function (part) {
        var norm = normalize(part);
        if (!norm) { return ""; }
        return decodeName(part, table) || part.trim();
      }).filter(Boolean).join(", ");
    }
    return String(value).trim();
  }

  function readUrlState() {
    var params = new URLSearchParams(window.location.search);
    return {
      q: params.get("q") || "",
      tag: params.get("tag") || "",
      category: params.get("category") || "",
      source: params.get("source") || "",
      status: params.get("status") || "all",
      backfill: params.has("backfill") ? params.get("backfill") === "1" : true
    };
  }

  function applyState(state) {
    fields.q.value = state.q;
    fields.tag.value = state.tag ? decodeName(state.tag, tags) : "";
    fields.category.value = state.category ? decodeName(state.category, categories) : "";
    fields.source.value = state.source;
    fields.status.value = ["all", "keep", "pending"].indexOf(state.status) >= 0
      ? state.status : "all";
    fields.backfill.checked = state.backfill;
  }

  function currentState() {
    return {
      q: fields.q.value,
      tag: fields.tag.value,
      category: fields.category.value,
      source: fields.source.value,
      status: fields.status.value,
      backfill: fields.backfill.checked
    };
  }

  function syncUrl(state) {
    var params = new URLSearchParams();
    if (state.q) { params.set("q", state.q); }
    if (state.tag) { params.set("tag", state.tag); }
    if (state.category) { params.set("category", state.category); }
    if (state.source) { params.set("source", state.source); }
    if (state.status !== "all") { params.set("status", state.status); }
    if (!state.backfill) { params.set("backfill", "0"); }
    var query = params.toString();
    window.history.replaceState(null, "", window.location.pathname +
      (query ? "?" + query : "") + window.location.hash);
  }

  function matchIndex(table, text) {
    var key = normalize(text);
    for (var index = 0; index < table.length; index += 1) {
      if (normalize(table[index][0]) === key) { return index; }
    }
    return -1;
  }

  function hasAll(indices, wanted) {
    for (var i = 0; i < wanted.length; i += 1) {
      if (indices.indexOf(wanted[i]) < 0) { return false; }
    }
    return true;
  }

  function matches(entry, entryIndex, state, tagWords, catWords) {
    if (!state.backfill && (entry[4] & FLAG_BACKFILL)) { return false; }
    if (state.status === "keep" && !(entry[4] & FLAG_KEEP)) { return false; }
    if (state.status === "pending" && !(entry[4] & FLAG_PENDING)) { return false; }
    if (state.source !== "" && sources[entry[3]][0] !== state.source) { return false; }
    if (!hasAll(entry[5], tagWords)) { return false; }
    if (!hasAll(entry[6], catWords)) { return false; }
    var q = normalize(state.q);
    if (!q) { return true; }
    var words = q.split(" ");
    var haystack = searchTexts[entryIndex];
    return words.every(function (word) { return haystack.indexOf(word) >= 0; });
  }

  function appendBadge(parent, className, text) {
    parent.appendChild(element("span", "badge " + className, text));
  }

  function appendChip(parent, className, text, onSelect) {
    var chip = element("button", className, text);
    chip.type = "button";
    chip.addEventListener("click", onSelect);
    parent.appendChild(chip);
  }

  function appendEntry(entry, list) {
    var item = element("li", "entry");
    var main = element("div", "entry-main");
    var url = entry[1];
    var title;
    if (SAFE_URL.test(url)) {
      title = element("a", "entry-title", entry[0]);
      title.href = url;
      title.rel = "noopener noreferrer";
    } else {
      title = element("span", "entry-title entry-title-plain", entry[0]);
      title.title = "不支持的链接协议";
    }
    main.appendChild(title);
    if (entry[4] & FLAG_BACKFILL) { appendBadge(main, "badge-backfill", "存量"); }
    if (entry[4] & FLAG_PENDING) { appendBadge(main, "badge-pending", "未判定"); }
    var topics = element("span", "topics");
    topics.setAttribute("aria-label", "主题");
    entry[5].forEach(function (index) {
      var name = tags[index][0];
      appendChip(topics, "topic", name, function () { setTag(name); });
    });
    if (entry[5].length) { main.appendChild(topics); }
    item.appendChild(main);

    var meta = element("div", "entry-meta");
    var source = element("a", "source-link", sources[entry[3]][1]);
    source.href = "./sources/" + sources[entry[3]][2];
    meta.appendChild(source);
    entry[6].forEach(function (index) {
      meta.appendChild(element("span", "sep", "·"));
      var name = categories[index][0];
      var link = element("a", "category-link", name);
      link.href = "./browse.html?category=" + encodeURIComponent(name);
      link.addEventListener("click", function (event) {
        event.preventDefault();
        setCategory(name);
      });
      meta.appendChild(link);
    });
    meta.appendChild(element("span", "sep", "·"));
    if (entry[2]) {
      var time = element("time", "published", entry[2]);
      time.dateTime = entry[2];
      meta.appendChild(time);
    } else {
      meta.appendChild(element("span", "published muted", "—"));
    }
    item.appendChild(meta);
    list.appendChild(item);
  }

  function appendBatch(matched, start) {
    var end = Math.min(start + PAGE_SIZE, matched.length);
    var fragment = document.createDocumentFragment();
    for (var index = start; index < end; index += 1) {
      appendEntry(matched[index], fragment);
    }
    results.appendChild(fragment);
    return end;
  }

  function wordsFor(value, table) {
    if (!normalize(value)) { return []; }
    var exact = matchIndex(table, value);
    if (exact >= 0) { return [exact]; }
    var parts = value.split(/[;,]/);
    var valid = [];
    for (var index = 0; index < parts.length; index += 1) {
      if (!normalize(parts[index])) { continue; }
      var found = matchIndex(table, parts[index]);
      if (found < 0) { return null; }
      valid.push(found);
    }
    return valid;
  }

  function matchedEntries(state, tagWords, catWords) {
    return entries.filter(function (entry, index) {
      return matches(entry, index, state, tagWords, catWords);
    });
  }

  function setStatus(total) {
    statusBar.textContent = total
      ? "共命中 " + total + " 条 / 已显示 " + visibleCount + " 条"
      : "无匹配条目，试试清除筛选条件。";
    moreButton.hidden = visibleCount >= total;
    moreButton.textContent = "加载更多（剩余 " + (total - visibleCount) + " 条）";
  }

  function render() {
    var state = currentState();
    syncUrl(state);
    var tagWords = wordsFor(state.tag, tags);
    var catWords = wordsFor(state.category, categories);
    currentMatched = tagWords === null || catWords === null
      ? [] : matchedEntries(state, tagWords, catWords);
    clear(results);
    visibleCount = appendBatch(currentMatched, 0);
    setStatus(currentMatched.length);
  }

  function setTag(name) {
    fields.tag.value = name === fields.tag.value ? "" : name;
    render();
  }

  function setCategory(name) {
    fields.category.value = name === fields.category.value ? "" : name;
    render();
  }

  function fillOptions() {
    var all = element("option", "", "全部来源");
    all.value = "";
    fields.source.appendChild(all);
    sources.forEach(function (source) {
      var option = element("option", "", source[1] + "（" + source[3] + "）");
      option.value = source[0];
      fields.source.appendChild(option);
    });
  }

  function fillNames(listId, chipId, table, setter) {
    var list = document.getElementById(listId);
    var chips = document.getElementById(chipId);
    table.forEach(function (row) {
      var option = element("option", "");
      option.value = row[0];
      list.appendChild(option);
    });
    table.slice(0, HOT_LIMIT).forEach(function (row) {
      appendChip(chips, "chip", row[0], function () { setter(row[0]); });
    });
  }

  function init(payload) {
    sources = payload.sources;
    tags = payload.tags;
    categories = payload.categories;
    entries = payload.entries;
    var counts = {};
    searchTexts = entries.map(function (entry) {
      counts[entry[3]] = (counts[entry[3]] || 0) + 1;
      return normalize([
        entry[0],
        sources[entry[3]][1],
        entry[5].map(function (index) { return tags[index][0]; }).join(" "),
        entry[6].map(function (index) { return categories[index][0]; }).join(" ")
      ].join(" "));
    });
    sources.forEach(function (source, index) {
      source.push(counts[index] || 0);
    });
    fillOptions();
    fillNames("browse-tag-list", "browse-tag-chips", tags, setTag);
    fillNames("browse-category-list", "browse-category-chips", categories, setCategory);
    applyState(readUrlState());
    form.addEventListener("submit", function (event) { event.preventDefault(); });
    form.addEventListener("input", render);
    form.addEventListener("change", render);
    resetButton.addEventListener("click", function () {
      applyState({ q: "", tag: "", category: "", source: "", status: "all", backfill: true });
      render();
    });
    moreButton.addEventListener("click", function () {
      visibleCount = appendBatch(currentMatched, visibleCount);
      setStatus(currentMatched.length);
    });
    render();
  }

  fetch("./browse-index.json").then(function (response) {
    if (!response.ok) { throw new Error("HTTP " + response.status); }
    return response.json();
  }).then(init).catch(function (error) {
    statusBar.textContent = "索引加载失败：" + error.message;
  });
})();
"""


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

button.topic {
  border: 0;
  font: inherit;
  cursor: pointer;
}

.category-link {
  border-bottom: 1px dotted var(--border);
}

.browse-panel {
  display: grid;
  gap: 0.9rem;
  border: 1px solid var(--border);
  border-radius: 10px;
  background: var(--surface);
  padding: 1rem;
}

.field-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.9rem;
}

.field {
  flex: 1 1 220px;
  min-width: 0;
}

.field label {
  display: block;
  margin-bottom: 0.3rem;
  color: var(--muted);
  font-size: 0.8rem;
  font-weight: 600;
  letter-spacing: 0.04em;
}

.field input[type="search"],
.field select {
  width: 100%;
  padding: 0.45rem 0.6rem;
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--bg);
  color: var(--text);
  font: inherit;
  font-size: 0.92rem;
}

.field-check {
  display: flex;
  align-items: flex-end;
  flex: 0 1 auto;
}

.field-check label {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  margin: 0;
  color: var(--text);
  font-size: 0.92rem;
  font-weight: 400;
  letter-spacing: 0;
  white-space: nowrap;
}

.field-check input {
  accent-color: var(--accent);
}

.chip-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.3rem;
  margin-top: 0.45rem;
}

button.chip {
  border: 1px solid var(--border);
  border-radius: 999px;
  background: var(--bg);
  color: var(--accent);
  padding: 0.08rem 0.55rem;
  font: inherit;
  font-size: 0.78rem;
  cursor: pointer;
}

button.chip:hover {
  border-color: var(--accent);
}

.browse-actions {
  display: flex;
  justify-content: flex-end;
}

.browse-actions button,
.browse-more-wrap button {
  border: 1px solid var(--border);
  border-radius: 8px;
  background: var(--surface);
  color: var(--accent);
  padding: 0.4rem 0.9rem;
  font: inherit;
  font-size: 0.9rem;
  cursor: pointer;
}

.browse-status {
  margin: 1.25rem 0 0.65rem;
  color: var(--muted);
  font-size: 0.86rem;
  font-variant-numeric: tabular-nums;
}

.browse-more-wrap {
  display: flex;
  justify-content: center;
  margin-top: 1rem;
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
