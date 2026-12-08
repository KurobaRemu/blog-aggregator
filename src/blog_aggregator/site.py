"""从 SQLite 生成 Direction C 静态阅读站（桌面/移动、明暗主题、中英双语）。"""

from __future__ import annotations

import hashlib
import html
import json
import re
import shutil
import sqlite3
from collections import Counter, defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import quote, urlparse

from blog_aggregator.catalog import SOURCES, Source
from blog_aggregator.i18n import (
    DOMAIN_META,
    FRESHNESS_STATUS_KEYS,
    TitleDisplay,
    domain_meta,
    html_lang,
    is_chinese_title,
    t,
    title_display,
)
from blog_aggregator.site_css import STYLE_CSS
from blog_aggregator.site_js import APP_JS, BROWSE_JS, THEME_INIT_JS
from blog_aggregator.subscribe_page import render_subscribe_main
from blog_aggregator.syndication import (
    SUBSCRIBE_PAGE_FILES,
    syndication_header_specs,
    write_syndication,
)
from blog_aggregator.store import Store
from blog_aggregator.taxonomy import (
    CANONICAL_GROUPS,
    CANONICAL_TAGS,
    TAG_LABELS_EN,
    normalize_topics,
    tag_label,
)
from blog_aggregator.verdicts import Verdict, load_verdicts

INITIAL_FEED_LIMIT = 60
ICONS_DIR = Path(__file__).resolve().parent / "assets" / "icons"
_MONOGRAM_STRIP = re.compile(r"^[^0-9A-Za-z\u3400-\u9FFF]+")

_SEARCH_SVG = (
    '<svg class="search-icon" viewBox="0 0 16 16" fill="none" '
    'stroke="currentColor" stroke-width="1.6" aria-hidden="true">'
    '<circle cx="7" cy="7" r="4.8"/>'
    '<path d="M10.8 10.8 14 14" stroke-linecap="round"/></svg>'
)
_SUN_SVG = (
    '<svg class="theme-icon" data-icon="sun" viewBox="0 0 16 16" fill="none" '
    'stroke="currentColor" stroke-width="1.5" style="display:none" aria-hidden="true">'
    '<circle cx="8" cy="8" r="3"/>'
    '<path d="M8 1.5v1.6M8 12.9v1.6M1.5 8h1.6M12.9 8h1.6'
    'M3.4 3.4l1.1 1.1M11.5 11.5l1.1 1.1M12.6 3.4l-1.1 1.1M4.5 11.5l-1.1 1.1" '
    'stroke-linecap="round"/></svg>'
)
_MOON_SVG = (
    '<svg class="theme-icon" data-icon="moon" viewBox="0 0 16 16" fill="none" '
    'stroke="currentColor" stroke-width="1.5" aria-hidden="true">'
    '<path d="M13.2 9.9A5.5 5.5 0 0 1 6.1 2.8a5.5 5.5 0 1 0 7.1 7.1Z" '
    'stroke-linejoin="round"/></svg>'
)
_CHEVRON_SVG = (
    '<svg viewBox="0 0 12 12" fill="none" stroke="currentColor" '
    'stroke-width="1.6" aria-hidden="true">'
    '<path d="M4.2 2.4 7.8 6 4.2 9.6" stroke-linecap="round" '
    'stroke-linejoin="round"/></svg>'
)
_FRESHNESS_DOT = {
    "正常": "dot-ok",
    "低频": "dot-low",
    "疑似停更": "dot-stale",
    "入口失效": "dot-down",
}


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
    script: str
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
PLAIN_ASSET_CACHE_CONTROL = (
    "public, max-age=3600, stale-while-revalidate=86400"
)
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
)


def content_fingerprint(content: str) -> str:
    """内容的 SHA-256 前 8 位十六进制，用作静态资源文件名。"""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()[:8]


def fingerprinted_filename(stem: str, extension: str, content: str) -> str:
    return f"{stem}.{content_fingerprint(content)}.{extension}"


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


def links_for(
    lang: str,
    scope: str,
    *,
    stylesheet: str,
    script: str,
) -> SiteLinks:
    """同一语言目录内的相对链接。英文站比中文站多一层 `en/`。"""
    feed_rss, feed_atom, feed_json = _feed_hrefs(lang, scope)
    if scope == "root":
        prefix = "./" if lang == "zh" else "../"
        return SiteLinks(
            stylesheet=f"{prefix}{stylesheet}",
            script=f"{prefix}{script}",
            index_json=f"{prefix}data/entries.json",
            icons_prefix=f"{prefix}icons/",
            home_href="./index.html",
            sources_href="./sources/index.html",
            subscribe_href="./subscribe/index.html",
            feed_query_href="./index.html?",
            feed_rss=feed_rss,
            feed_atom=feed_atom,
            feed_json=feed_json,
        )
    prefix = "../" if lang == "zh" else "../../"
    if scope == "subscribe":
        return SiteLinks(
            stylesheet=f"{prefix}{stylesheet}",
            script=f"{prefix}{script}",
            index_json=f"{prefix}data/entries.json",
            icons_prefix=f"{prefix}icons/",
            home_href="../index.html",
            sources_href="../sources/index.html",
            subscribe_href="./index.html",
            feed_query_href="../index.html?",
            feed_rss=feed_rss,
            feed_atom=feed_atom,
            feed_json=feed_json,
        )
    return SiteLinks(
        stylesheet=f"{prefix}{stylesheet}",
        script=f"{prefix}{script}",
        index_json=f"{prefix}data/entries.json",
        icons_prefix=f"{prefix}icons/",
        home_href="../index.html",
        sources_href="./index.html",
        subscribe_href="../subscribe/index.html",
        feed_query_href="../index.html?",
        feed_rss=feed_rss,
        feed_atom=feed_atom,
        feed_json=feed_json,
    )


def _plain_asset_names(
    names: Sequence[str],
    *,
    hashed: set[str],
) -> tuple[str, ...]:
    """未哈希的根目录 JS/CSS。确切路径，避免 `/*.js` 再命中带哈希文件。"""
    chosen: list[str] = []
    for name in names:
        if name in hashed or "/" in name or "\\" in name:
            continue
        if name.endswith(".js") or name.endswith(".css"):
            chosen.append(name)
    return tuple(sorted(set(chosen)))


def render_headers(
    *,
    stylesheet: str = "",
    script: str = "",
    plain_assets: Sequence[str] = (),
    renderer: str = "python",
) -> str:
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
    lines.append("# 文章索引")
    add("/data/entries.json", ENTRIES_CACHE_CONTROL)
    if renderer == "astro":
        lines.append(
            "# Astro 内容哈希资源。一条 /_astro/* 覆盖全部 chunk，不写逐文件规则。"
        )
        add("/_astro/*", HASHED_ASSET_CACHE_CONTROL)
    else:
        lines.append(
            "# 内容哈希的 JS/CSS。不使用 /*.js 或 /*.css，否则会同时命中这些文件。"
        )
        add(f"/{script}", HASHED_ASSET_CACHE_CONTROL)
        add(f"/{stylesheet}", HASHED_ASSET_CACHE_CONTROL)
        plain = _plain_asset_names(plain_assets, hashed={stylesheet, script})
        if plain:
            lines.append("# 未带内容哈希的 JS/CSS，只写确切路径。")
            for name in plain:
                add(f"/{name}", PLAIN_ASSET_CACHE_CONTROL)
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


def _write_fingerprinted_assets(out: Path) -> tuple[str, str]:
    """写出带内容哈希的 CSS/JS，并删掉根目录里过期的同类文件。"""
    css_name = fingerprinted_filename("style", "css", STYLE_CSS)
    js_name = fingerprinted_filename("app", "js", APP_JS)
    keep = {css_name, js_name}
    for stale in list(out.glob("*.css")) + list(out.glob("*.js")):
        if stale.name not in keep:
            stale.unlink()
    (out / css_name).write_text(STYLE_CSS, encoding="utf-8")
    (out / js_name).write_text(APP_JS, encoding="utf-8")
    return css_name, js_name


def language_switch(lang: str, page: str) -> tuple[str, str, str]:
    """返回另一语言同页的相对链接、链接文字和 hreflang。"""
    nested = "/" in page
    if lang == "zh":
        href = f"../en/{page}" if nested else f"./en/{page}"
        return href, "EN", "en"
    href = f"../../{page}" if nested else f"../{page}"
    return href, "中文", "zh-CN"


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


def _monogram_initial(name: str) -> str:
    cleaned = _MONOGRAM_STRIP.sub("", name or "").strip()
    return cleaned[0].upper() if cleaned else "?"


def _source_icon_html(
    info: SourceInfo, icons_prefix: str, *, large: bool = False
) -> str:
    letter = _monogram_initial(info.name)
    if info.has_icon:
        cls = "source-icon source-icon-lg" if large else "source-icon"
        size = 26 if large else 16
        return (
            f'<img class="{cls}" src="{_esc(icons_prefix + info.id + ".png")}" '
            f'width="{size}" height="{size}" alt="" loading="lazy" decoding="async" '
            f'data-monogram="{_esc(letter)}">'
        )
    cls = "source-monogram source-monogram-lg" if large else "source-monogram"
    return f'<span class="{cls}" aria-hidden="true">{_esc(letter)}</span>'


def _type_badge_html(
    source_type: str,
    *,
    lang: str,
    query_href: str | None = None,
) -> str:
    key = "type_badge_individual" if source_type == "individual" else "type_badge_company"
    label = _esc(t(lang, key))
    if query_href is not None:
        href = f"{query_href}type={quote(source_type, safe='')}"
        return (
            f'<a class="type-badge" href="{_esc(href)}" '
            f'data-type-badge="{_esc(source_type)}">{label}</a>'
        )
    return f'<span class="type-badge type-badge-static">{label}</span>'


def _source_infos(
    entry_source_ids: set[str],
    sources: Sequence[Source] = SOURCES,
    available_icons: set[str] | None = None,
) -> list[SourceInfo]:
    icon_ids = available_icons if available_icons is not None else _available_icon_ids()
    infos: list[SourceInfo] = []
    configured_ids: set[str] = set()
    for source in sources:
        infos.append(
            SourceInfo(
                id=source.id,
                name=source.name,
                feed_url=safe_href(source.url),
                homepage_url=safe_href(source.link_base),
                source_type=source.source_type,
                has_icon=source.id in icon_ids,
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
                entry.published_at[:10],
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
            [tag, TAG_LABELS_EN[tag], tag_counts[tag]]
            for tag in CANONICAL_TAGS
        ],
        "entries": records,
    }


def _entry_title_view(
    entry: EntryRecord, verdict: Verdict | None, lang: str
) -> TitleDisplay:
    return title_display(
        entry.title,
        None if verdict is None else verdict.title_zh,
        None if verdict is None else verdict.title_en,
        lang,
    )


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


def _theme_toggle_html(lang: str) -> str:
    return (
        '<button type="button" id="theme-toggle" class="tool-btn" '
        f'aria-label="{_esc(t(lang, "theme_toggle_aria"))}" aria-pressed="false">'
        f"{_SUN_SVG}{_MOON_SVG}"
        f'<span class="theme-label">{_esc(t(lang, "theme_to_dark"))}</span>'
        "</button>"
    )


def _alternate_links(links: SiteLinks, lang: str) -> str:
    title = _esc(t(lang, "site_title"))
    specs = (
        ("application/rss+xml", links.feed_rss),
        ("application/atom+xml", links.feed_atom),
        ("application/feed+json", links.feed_json),
    )
    return "\n".join(
        f'<link rel="alternate" type="{mime}" title="{title}" href="{_esc(href)}">'
        for mime, href in specs
    )


def _layout(
    *,
    title: str,
    links: SiteLinks,
    active: str,
    main_html: str,
    lang: str,
    page: str,
    post_count: int,
    source_count: int,
    updated_label: str,
    show_feed_search: bool = False,
    sub_header_html: str = "",
) -> str:
    home_cls = ' class="active" aria-current="page"' if active == "home" else ""
    src_cls = (
        ' class="active" aria-current="page"' if active == "sources" else ""
    )
    sub_cls = (
        ' class="active" aria-current="page"' if active == "subscribe" else ""
    )
    switch_href, switch_label, switch_lang = language_switch(lang, page)
    meta_text = t(lang, "site_meta", posts=post_count, sources=source_count)

    desktop_search = ""
    mobile_bar = ""
    if show_feed_search:
        ph = _esc(t(lang, "search_placeholder"))
        aria = _esc(t(lang, "search_aria"))
        desktop_search = (
            '<div class="search-wrap header-search-desktop">'
            f"{_SEARCH_SVG}"
            f'<input id="feed-search" class="search-input" type="search" '
            f'autocomplete="off" placeholder="{ph}" aria-label="{aria}">'
            '<kbd class="search-kbd" aria-hidden="true">/</kbd>'
            "</div>"
        )
        mobile_bar = (
            '<div class="mobile-feed-bar">'
            '<div class="search-wrap">'
            f"{_SEARCH_SVG}"
            f'<input id="feed-search-mobile" class="search-input" type="search" '
            f'autocomplete="off" placeholder="{ph}" aria-label="{aria}">'
            "</div>"
            '<button type="button" id="mobile-tags-btn" class="mobile-tags-btn">'
            f'<span>{_esc(t(lang, "tags_btn"))}</span>'
            '<span id="mobile-tags-badge" class="mobile-tags-badge" hidden>0</span>'
            "</button>"
            "</div>"
        )

    return f"""<!DOCTYPE html>
<html lang="{html_lang(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(title)}</title>
<script data-theme-init>{THEME_INIT_JS}</script>
<link rel="stylesheet" href="{_esc(links.stylesheet)}">
{_alternate_links(links, lang)}
</head>
<body>
<header class="site-header">
  <div class="header-inner">
    <div class="brand-group">
      <a class="site-title" href="{_esc(links.home_href)}">{_esc(t(lang, "site_title"))}</a>
      <span class="site-meta">{_esc(meta_text)}</span>
    </div>
    <nav class="nav" aria-label="{_esc(t(lang, "nav_label"))}">
      <a{home_cls} href="{_esc(links.home_href)}">{_esc(t(lang, "nav_home"))}</a>
      <a{src_cls} href="{_esc(links.sources_href)}">{_esc(t(lang, "nav_sources"))}</a>
      <a{sub_cls} href="{_esc(links.subscribe_href)}">{_esc(t(lang, "nav_subscribe"))}</a>
    </nav>
    <div class="header-tools">
      {desktop_search}
      <a id="lang-switch" class="tool-btn" href="{_esc(switch_href)}" data-lang-base="{_esc(switch_href)}" hreflang="{_esc(switch_lang)}" lang="{_esc(switch_lang)}">{_esc(switch_label)}</a>
      {_theme_toggle_html(lang)}
    </div>
  </div>
  {mobile_bar}
</header>
{sub_header_html}
<main class="site-main">
{main_html}
</main>
<footer class="site-footer">
  <div class="footer-inner">
    <span class="footer-left">
      <span>{_esc(t(lang, "footer_brand"))}</span>
      <span class="footer-sep" aria-hidden="true">·</span>
      <a class="footer-link" href="{_esc(links.subscribe_href)}">{_esc(t(lang, "nav_subscribe"))}</a>
    </span>
    <span class="num">{_esc(t(lang, "footer_updated", time=updated_label))}</span>
  </div>
</footer>
<script src="{_esc(links.script)}" defer></script>
</body>
</html>
"""


def _render_title_link(shown: TitleDisplay, url: str, *, lang: str) -> str:
    href = safe_href(url)
    if href is None:
        title_html = (
            '<span class="feed-title feed-title-plain" '
            f'title="{_esc(t(lang, "unsupported"))}">'
            f"{_esc(shown.primary)}</span>"
        )
    else:
        title_html = (
            f'<a class="feed-title" href="{_esc(href)}" '
            f'target="_blank" rel="noopener noreferrer">{_esc(shown.primary)}</a>'
        )
    if shown.subtitle:
        title_html += f'<div class="feed-subtitle">{_esc(shown.subtitle)}</div>'
    return title_html


def _render_tag_pills(
    topics: Sequence[str], query_href: str, *, lang: str
) -> str:
    if not topics:
        return ""
    pills = "".join(
        f'<a class="tag-pill" href="{_esc(query_href + "tag=" + quote(topic, safe=""))}" '
        f'data-tag="{_esc(topic)}">{_esc(tag_label(topic, lang))}</a>'
        for topic in topics
    )
    return (
        f'<div class="feed-tags" aria-label="{_esc(t(lang, "topics_label"))}">'
        f"{pills}</div>"
    )


def _render_type_segmented(
    total_count: int,
    company_count: int,
    individual_count: int,
    *,
    lang: str,
    attr: str = "data-type-btn",
) -> str:
    items = (
        ("", t(lang, "type_all"), total_count, True),
        ("company", t(lang, "type_company"), company_count, False),
        ("individual", t(lang, "type_individual"), individual_count, False),
    )
    buttons = "".join(
        f'<button type="button" class="type-seg-btn{" is-active" if active else ""}" '
        f'{attr}="{_esc(val)}" aria-pressed="{"true" if active else "false"}">'
        f"<span>{_esc(label)}</span>"
        f'<span class="count">{cnt:,}</span></button>'
        for val, label, cnt, active in items
    )
    return (
        f'<div class="type-seg" role="group" '
        f'aria-label="{_esc(t(lang, "type_filter_label"))}">{buttons}</div>'
    )


def _render_feed_row(
    entry: EntryRecord,
    verdict: Verdict | None,
    *,
    lang: str,
    query_href: str,
    source_meta: tuple[SourceInfo, str] | None = None,
    icons_prefix: str = "./icons/",
    short_date: bool = True,
) -> str:
    shown = _entry_title_view(entry, verdict, lang)
    topics = (
        normalize_topics(verdict.topics)
        if verdict is not None and verdict.verdict == "keep"
        else ()
    )
    date_iso = entry.published_at[:10]
    if date_iso:
        date_text = date_iso[5:10] if short_date and len(date_iso) >= 10 else date_iso
        date_html = (
            f'<time datetime="{_esc(date_iso)}" title="{_esc(date_iso)}">'
            f"{_esc(date_text)}</time>"
        )
    else:
        date_html = "<span>—</span>"

    origin_parts: list[str] = []
    if source_meta is not None:
        src_info, href = source_meta
        origin_parts.append(
            f'<a class="meta-source" href="{_esc(href)}">'
            f"{_source_icon_html(src_info, icons_prefix)}"
            f"<span>{_esc(src_info.name)}</span></a>"
        )
        origin_parts.append(
            _type_badge_html(src_info.source_type, lang=lang, query_href=query_href)
        )
        origin_parts.append('<span class="meta-sep">·</span>')
    origin_parts.append(date_html)

    return (
        '<li class="feed-row">'
        f"{_render_title_link(shown, entry.url, lang=lang)}"
        '<div class="feed-meta">'
        f'<span class="meta-origin">{"".join(origin_parts)}</span>'
        f"{_render_tag_pills(topics, query_href, lang=lang)}"
        "</div>"
        "</li>"
    )


def _render_domain_rail(lang: str) -> str:
    pills = [
        f'<button type="button" class="rail-pill is-active" '
        f'data-domain-btn="">{_esc(t(lang, "all_short"))}</button>'
    ]
    for meta in DOMAIN_META:
        label = meta.short_en if lang == "en" else meta.short_zh
        pills.append(
            f'<button type="button" class="rail-pill" '
            f'data-domain-btn="{_esc(meta.id)}">{_esc(label)}</button>'
        )
    return (
        f'<nav class="domain-rail" aria-label="{_esc(t(lang, "domains_label"))}">'
        f'{"".join(pills)}</nav>'
    )


def _render_sidebar(
    total_entries: int,
    type_counts: dict[str, int],
    tag_counts: dict[str, int],
    domain_counts: dict[str, int],
    *,
    lang: str,
) -> str:
    parts = [
        '<aside class="sidebar">',
        '<button type="button" id="sidebar-all" class="sidebar-all is-active">',
        f'<span>{_esc(t(lang, "all_posts"))}</span>',
        f'<span class="count">{total_entries:,}</span>',
        "</button>",
        _render_type_segmented(
            total_entries,
            type_counts.get("company", 0),
            type_counts.get("individual", 0),
            lang=lang,
        ),
    ]
    for idx, (group_zh, group_tags) in enumerate(CANONICAL_GROUPS):
        meta = domain_meta(group_zh)
        d_label = meta.en if lang == "en" else meta.zh
        open_cls = " is-open" if idx < 2 else ""
        expanded = "true" if idx < 2 else "false"
        tag_btns: list[str] = []
        for tag in group_tags:
            cnt = tag_counts.get(tag, 0)
            zero_cls = " is-zero" if cnt == 0 else ""
            tag_btns.append(
                f'<button type="button" class="sidebar-tag{zero_cls}" '
                f'data-tag-btn="{_esc(tag)}">'
                f"<span>{_esc(tag_label(tag, lang))}</span>"
                f'<span class="count">{cnt}</span></button>'
            )
        parts.append(
            f'<div class="domain-group{open_cls}" data-domain="{_esc(meta.id)}">'
            '<div class="domain-head">'
            f'<button type="button" class="domain-toggle" aria-expanded="{expanded}" '
            f'aria-label="{_esc(d_label)}">{_CHEVRON_SVG}</button>'
            f'<button type="button" class="domain-btn" data-domain-btn="{_esc(meta.id)}">'
            f"<span>{_esc(d_label)}</span>"
            f'<span class="count">{domain_counts.get(meta.id, 0)}</span>'
            "</button>"
            "</div>"
            f'<div class="domain-tags">{"".join(tag_btns)}</div>'
            "</div>"
        )
    parts.append("</aside>")
    return "\n".join(parts)


def _render_mobile_drawer(
    total_entries: int,
    type_counts: dict[str, int],
    tag_counts: dict[str, int],
    domain_counts: dict[str, int],
    *,
    lang: str,
) -> str:
    blocks: list[str] = [
        '<div class="drawer-type-wrap">'
        + _render_type_segmented(
            total_entries,
            type_counts.get("company", 0),
            type_counts.get("individual", 0),
            lang=lang,
        )
        + "</div>"
    ]
    for group_zh, group_tags in CANONICAL_GROUPS:
        meta = domain_meta(group_zh)
        d_label = meta.en if lang == "en" else meta.zh
        chips = "".join(
            f'<button type="button" class="drawer-tag" data-tag-btn="{_esc(tag)}">'
            f"<span>{_esc(tag_label(tag, lang))}</span>"
            f'<span class="count">{tag_counts.get(tag, 0)}</span></button>'
            for tag in group_tags
        )
        blocks.append(
            '<div class="drawer-domain">'
            '<div class="drawer-domain-head">'
            f'<button type="button" class="drawer-domain-btn" '
            f'data-domain-btn="{_esc(meta.id)}">{_esc(d_label)}</button>'
            f'<span class="count">{domain_counts.get(meta.id, 0)}</span>'
            "</div>"
            f'<div class="drawer-tags">{chips}</div>'
            "</div>"
        )
    return (
        '<div id="tag-drawer" class="drawer" role="dialog" aria-modal="true" '
        f'aria-label="{_esc(t(lang, "drawer_title"))}" hidden>'
        '<div id="drawer-backdrop" class="drawer-backdrop"></div>'
        '<div class="drawer-sheet">'
        '<div class="drawer-header">'
        f'<h2 class="drawer-title">{_esc(t(lang, "drawer_title"))}</h2>'
        f'<button type="button" id="drawer-close" class="drawer-close" '
        f'aria-label="{_esc(t(lang, "drawer_close"))}">×</button>'
        "</div>"
        f'<div class="drawer-body">{"".join(blocks)}</div>'
        '<div class="drawer-footer">'
        f'<button type="button" id="drawer-clear" class="drawer-clear">'
        f'{_esc(t(lang, "clear_filters"))}</button>'
        f'<button type="button" id="drawer-apply" class="drawer-apply">'
        f'{_esc(t(lang, "show_results", count=total_entries))}</button>'
        "</div>"
        "</div>"
        "</div>"
    )


def _render_date_groups(
    entries: Sequence[EntryRecord],
    views_by_id: dict[str, SourceView],
    verdicts: dict[str, Verdict],
    *,
    lang: str,
    links: SiteLinks,
) -> str:
    if not entries:
        return f'<p class="empty-state">{_esc(t(lang, "home_empty"))}</p>'
    grouped: list[tuple[str, str, list[str]]] = []
    for entry in entries:
        date_iso = entry.published_at[:10]
        date_key = date_iso or "__undated__"
        date_label = date_iso or t(lang, "undated")
        view = views_by_id.get(entry.source_id)
        src_info = (
            view.info
            if view
            else SourceInfo(
                id=entry.source_id,
                name=entry.source_id,
                feed_url=None,
                homepage_url=None,
            )
        )
        src_href = f"./sources/{view.page_name}" if view else links.home_href
        row_html = _render_feed_row(
            entry,
            verdicts.get(entry.url),
            lang=lang,
            query_href=links.feed_query_href,
            source_meta=(src_info, src_href),
            icons_prefix=links.icons_prefix,
            short_date=True,
        )
        if not grouped or grouped[-1][0] != date_key:
            grouped.append((date_key, date_label, [row_html]))
        else:
            grouped[-1][2].append(row_html)

    return "\n".join(
        f'<section class="date-group" data-date="{_esc(key)}">'
        f'<h2 class="date-heading">{_esc(label)}</h2>'
        f'<ol class="feed-rows">{"".join(rows)}</ol>'
        "</section>"
        for key, label, rows in grouped
    )


def _render_home(
    entries: Sequence[EntryRecord],
    views: Sequence[SourceView],
    verdicts: dict[str, Verdict],
    tag_counts: dict[str, int],
    domain_counts: dict[str, int],
    *,
    lang: str,
    links: SiteLinks,
    updated_label: str,
) -> str:
    views_by_id = {view.info.id: view for view in views}
    type_counts = {"company": 0, "individual": 0}
    for entry in entries:
        view = views_by_id.get(entry.source_id)
        st = view.info.source_type if view else "company"
        type_counts[st] = type_counts.get(st, 0) + 1
    initial = entries[:INITIAL_FEED_LIMIT]
    remaining = max(0, len(entries) - len(initial))
    feed_groups = _render_date_groups(
        initial, views_by_id, verdicts, lang=lang, links=links
    )
    noscript_note = (
        '<noscript><p class="noscript-note">'
        f'{_esc(t(lang, "noscript_more", shown=len(initial), total=len(entries)))}'
        "</p></noscript>"
        if remaining > 0
        else ""
    )
    load_more_hidden = "" if remaining > 0 else " hidden"
    load_more_label = (
        t(lang, "load_next_left", left=remaining)
        if remaining > 0
        else t(lang, "load_next")
    )
    end_hidden = "" if entries and remaining == 0 else " hidden"
    end_label = t(lang, "end_of_feed", total=len(entries)) if entries else ""
    mobile_type_bar = (
        '<div class="mobile-type-bar">'
        + _render_type_segmented(
            len(entries),
            type_counts["company"],
            type_counts["individual"],
            lang=lang,
        )
        + "</div>"
    )

    main_html = (
        f'<div id="feed-app" class="feed-shell" '
        f'data-index-url="{_esc(links.index_json)}" '
        f'data-icons-prefix="{_esc(links.icons_prefix)}" '
        f'data-initial-count="{len(initial)}">\n'
        f"{_render_sidebar(len(entries), type_counts, tag_counts, domain_counts, lang=lang)}\n"
        '<section class="feed-main">\n'
        f"{mobile_type_bar}\n"
        '<div id="active-filters" class="active-filters" hidden></div>\n'
        f'<div id="feed-list">{feed_groups}</div>\n'
        f"{noscript_note}\n"
        '<div class="feed-footer-ctrl">\n'
        '<div id="feed-sentinel" aria-hidden="true"></div>\n'
        f'<button type="button" id="feed-load-more" class="load-more-btn"{load_more_hidden}>'
        f"{_esc(load_more_label)}</button>\n"
        f'<div id="feed-end" class="feed-end"{end_hidden}>{_esc(end_label)}</div>\n'
        "</div>\n"
        "</section>\n"
        "</div>\n"
        f"{_render_mobile_drawer(len(entries), type_counts, tag_counts, domain_counts, lang=lang)}"
    )
    return _layout(
        title=t(lang, "home_title"),
        links=links,
        active="home",
        lang=lang,
        page="index.html",
        post_count=len(entries),
        source_count=len(views),
        updated_label=updated_label,
        show_feed_search=True,
        sub_header_html=_render_domain_rail(lang),
        main_html=main_html,
    )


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


def _status_pill_html(metrics: FreshnessMetrics | None, *, lang: str) -> str:
    if metrics is None:
        return '<span class="muted-cell">—</span>'
    status, _detail = _freshness_text(metrics, lang)
    dot = _FRESHNESS_DOT.get(metrics.status, "dot-low")
    return (
        '<span class="status-pill">'
        f'<span class="status-dot {dot}" aria-hidden="true"></span>'
        f"<span>{_esc(status)}</span></span>"
    )


def _timestamp_html(value: str | None) -> str:
    if not value:
        return '<span class="muted-cell">—</span>'
    label = value
    if len(value) >= 16 and value[10] == "T":
        label = f"{value[:10]} {value[11:16]} UTC"
    return f'<time datetime="{_esc(value)}">{_esc(label)}</time>'


def _error_html(view: SourceView, *, lang: str) -> str:
    if view.last_error is None:
        return '<span class="muted-cell">—</span>'
    opener, closer = ("(", ")") if lang == "en" else ("（", "）")
    at = (
        f' <span class="muted-cell">{opener}{_esc(view.last_error_at[:16])}{closer}</span>'
        if view.last_error_at
        else ""
    )
    return f'<span class="error-text">{_esc(view.last_error)}</span>{at}'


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


def _render_sources_index(
    views: Sequence[SourceView],
    verdicts: dict[str, Verdict],
    total_visible: int,
    *,
    lang: str,
    links: SiteLinks,
    updated_label: str,
) -> str:
    active_sources = sum(1 for view in views if view.visible_entries)
    active_list = sorted(
        (v for v in views if v.visible_entries),
        key=lambda v: (
            max(
                (e.published_at for e in v.visible_entries if e.published_at),
                default="",
            ),
            len(v.visible_entries),
        ),
        reverse=True,
    )
    inactive_list = sorted(
        (v for v in views if not v.visible_entries),
        key=lambda v: v.info.name.casefold(),
    )
    ordered_dir = [*active_list, *inactive_list]

    cards: list[str] = []
    for view in ordered_dir:
        host = _host_of(view.info)
        top_tags = _source_top_tags(view, verdicts, limit=3)
        latest_entry = view.visible_entries[0] if view.visible_entries else None
        latest_date = (
            latest_entry.published_at[:10]
            if latest_entry and latest_entry.published_at
            else ""
        )
        latest_title = (
            _entry_title_view(
                latest_entry, verdicts.get(latest_entry.url), lang
            ).primary
            if latest_entry is not None
            else ""
        )
        meta_bits = [bit for bit in (host, latest_date) if bit]
        meta_html = " · ".join(_esc(bit) for bit in meta_bits) or "—"
        tag_html = (
            '<div class="source-card-tags">'
            + "".join(
                f'<a class="tag-pill" href="{_esc(links.feed_query_href + "tag=" + quote(tag, safe=""))}">'
                f"{_esc(tag_label(tag, lang))}</a>"
                for tag in top_tags
            )
            + "</div>"
            if top_tags
            else ""
        )
        search_blob = _normalize_name(
            " ".join(
                [
                    view.info.name,
                    view.info.id,
                    host,
                    latest_title,
                    " ".join(
                        f"{tag} {TAG_LABELS_EN.get(tag, '')}" for tag in top_tags
                    ),
                ]
            )
        )
        count_text = (
            t(lang, "source_posts_count", count=len(view.visible_entries))
            if view.visible_entries
            else t(lang, "source_no_posts")
        )
        latest_p = (
            f'<p class="source-card-latest">{_esc(latest_title)}</p>'
            if latest_title
            else ""
        )
        cards.append(
            f'<article class="source-card" data-source-item '
            f'data-source-type="{_esc(view.info.source_type)}" '
            f'data-search="{_esc(search_blob)}">'
            '<div class="source-card-top">'
            '<span class="source-card-head">'
            f"{_source_icon_html(view.info, links.icons_prefix)}"
            f'<a class="source-card-name" href="./{_esc(view.page_name)}">'
            f"{_esc(view.info.name)}</a>"
            f"{_type_badge_html(view.info.source_type, lang=lang)}"
            "</span>"
            f'<span class="source-card-count num">{_esc(count_text)}</span>'
            "</div>"
            f'<div class="source-card-meta num">{meta_html}</div>'
            f"{latest_p}{tag_html}"
            "</article>"
        )

    status_counts: Counter[str] = Counter(
        view.freshness.status for view in views if view.freshness is not None
    )
    summary_items = "".join(
        '<span class="health-stat">'
        f'<span class="status-dot {_FRESHNESS_DOT[key]}" aria-hidden="true"></span>'
        f'<span>{_esc(t(lang, FRESHNESS_STATUS_KEYS[key]))}</span>'
        f'<strong class="num">{status_counts[key]}</strong></span>'
        for key in ("正常", "低频", "疑似停更", "入口失效")
    )

    col_source = _esc(t(lang, "col_source"))
    col_status = _esc(t(lang, "col_status"))
    col_cadence = _esc(t(lang, "col_cadence"))
    col_last_ok = _esc(t(lang, "col_last_ok"))
    col_last_error = _esc(t(lang, "col_last_error"))
    col_count = _esc(t(lang, "col_count"))

    health_rows: list[str] = []
    for view in views:
        host = _host_of(view.info)
        status_text, detail_text = (
            _freshness_text(view.freshness, lang)
            if view.freshness is not None
            else ("—", "—")
        )
        search_blob = _normalize_name(
            " ".join(
                [
                    view.info.name,
                    view.info.id,
                    host,
                    status_text,
                    view.last_error or "",
                ]
            )
        )
        health_rows.append(
            f'<tr data-source-item data-source-type="{_esc(view.info.source_type)}" '
            f'data-search="{_esc(search_blob)}">'
            f'<td data-label="{col_source}"><a class="health-source-link" href="./{_esc(view.page_name)}">'
            f"{_source_icon_html(view.info, links.icons_prefix)}"
            f"<span>{_esc(view.info.name)}</span></a></td>"
            f'<td data-label="{col_status}">{_status_pill_html(view.freshness, lang=lang)}</td>'
            f'<td data-label="{col_cadence}" class="num muted-cell">{_esc(detail_text)}</td>'
            f'<td data-label="{col_last_ok}" class="num">{_timestamp_html(view.last_ok_at)}</td>'
            f'<td data-label="{col_last_error}" class="col-err">{_error_html(view, lang=lang)}</td>'
            f'<td data-label="{col_count}" class="num">{len(view.entries)}</td>'
            "</tr>"
        )

    company_sources = sum(1 for v in views if v.info.source_type == "company")
    individual_sources = sum(1 for v in views if v.info.source_type == "individual")
    type_tabs = (
        f'<div class="segmented-tabs" role="group" aria-label="{_esc(t(lang, "type_filter_label"))}">'
        f'<button type="button" class="seg-tab is-active" data-source-type-btn="" aria-pressed="true">'
        f'{_esc(t(lang, "type_all"))} <span class="count">{len(views)}</span></button>'
        f'<button type="button" class="seg-tab" data-source-type-btn="company" aria-pressed="false">'
        f'{_esc(t(lang, "type_company"))} <span class="count">{company_sources}</span></button>'
        f'<button type="button" class="seg-tab" data-source-type-btn="individual" aria-pressed="false">'
        f'{_esc(t(lang, "type_individual"))} <span class="count">{individual_sources}</span></button>'
        "</div>"
    )

    main_html = f"""\
<div id="sources-app" class="page-shell">
  <div class="page-head">
    <div>
      <h1>{_esc(t(lang, "sources_h1"))}</h1>
      <p class="page-sub num">{_esc(t(lang, "sources_lede", count=len(views), active=active_sources))}</p>
    </div>
  </div>
  <div class="sources-controls">
    <div class="source-search-wrap">
      {_SEARCH_SVG}
      <input id="source-search" class="search-input" type="search" autocomplete="off" placeholder="{_esc(t(lang, "source_search_ph"))}" aria-label="{_esc(t(lang, "source_search_aria"))}">
    </div>
    <div class="sources-controls-right">
      {type_tabs}
      <div class="segmented-tabs" role="tablist">
        <button type="button" class="seg-tab is-active" role="tab" aria-selected="true" data-tab="directory">{_esc(t(lang, "tab_directory"))}</button>
        <button type="button" class="seg-tab" role="tab" aria-selected="false" data-tab="health">{_esc(t(lang, "tab_health"))}</button>
      </div>
    </div>
  </div>
  <section id="panel-directory" role="tabpanel">
    <div class="source-grid">{"".join(cards)}</div>
    <p id="sources-empty-dir" class="empty-state" hidden>{_esc(t(lang, "sources_empty_match"))}</p>
  </section>
  <section id="panel-health" role="tabpanel" hidden>
    <div class="health-summary">{summary_items}</div>
    <div class="health-table-wrap">
      <table class="health-table">
        <thead>
          <tr>
            <th>{col_source}</th>
            <th>{col_status}</th>
            <th>{col_cadence}</th>
            <th>{col_last_ok}</th>
            <th>{col_last_error}</th>
            <th class="num">{col_count}</th>
          </tr>
        </thead>
        <tbody>{"".join(health_rows)}</tbody>
      </table>
    </div>
    <p id="sources-empty-health" class="empty-state" hidden>{_esc(t(lang, "sources_empty_match"))}</p>
    <p class="table-note">{_esc(t(lang, "sources_note"))}</p>
  </section>
</div>"""

    return _layout(
        title=t(lang, "sources_title"),
        links=links,
        active="sources",
        lang=lang,
        page="sources/index.html",
        post_count=total_visible,
        source_count=len(views),
        updated_label=updated_label,
        main_html=main_html,
    )


def _filtered_entry_item(
    entry: EntryRecord, verdict: Verdict | None, *, lang: str
) -> str:
    reasons: list[str] = []
    if entry.filter_reason is not None:
        reasons.append(
            f"<span>{_esc(t(lang, 'reason_filter'))}"
            f"<code>{_esc(entry.filter_reason)}</code></span>"
        )
    if verdict is not None and verdict.verdict == "drop":
        reason = verdict.reason or "—"
        reasons.append(f"<span>{_esc(t(lang, 'reason_drop'))}{_esc(reason)}</span>")
        details = []
        if verdict.model:
            details.append(t(lang, "meta_model", model=verdict.model))
        if verdict.prompt_version:
            details.append(
                t(lang, "meta_prompt", version=verdict.prompt_version)
            )
        if verdict.input_source:
            details.append(t(lang, "meta_input", source=verdict.input_source))
        if details:
            reasons.append(f"<span>{_esc(' · '.join(details))}</span>")
    shown = _entry_title_view(entry, verdict, lang)
    date_iso = entry.published_at[:10] or "—"
    return (
        '<li class="filtered-item">'
        f"{_render_title_link(shown, entry.url, lang=lang)}"
        f'<div class="feed-meta num"><span>{_esc(date_iso)}</span></div>'
        f'<div class="filtered-reasons">{"".join(reasons)}</div>'
        "</li>"
    )


def _render_source_page(
    view: SourceView,
    verdicts: dict[str, Verdict],
    total_visible: int,
    total_sources: int,
    *,
    lang: str,
    links: SiteLinks,
    updated_label: str,
) -> str:
    info = view.info
    host = _host_of(info)
    latest_visible = max(
        (e.published_at[:10] for e in view.visible_entries if e.published_at),
        default=view.latest_published_at[:10],
    )
    meta_bits: list[str] = []
    if host:
        meta_bits.append(_esc(host))
    meta_bits.append(
        _esc(t(lang, "source_meta_posts", count=len(view.visible_entries)))
    )
    if latest_visible:
        meta_bits.append(
            f'<time datetime="{_esc(latest_visible)}">{_esc(latest_visible)}</time>'
        )

    ext_links: list[str] = []
    if info.homepage_url:
        ext_links.append(
            f'<a href="{_esc(info.homepage_url)}" target="_blank" '
            f'rel="noopener noreferrer">{_esc(t(lang, "link_home"))} ↗</a>'
        )
    if info.feed_url and info.feed_url != info.homepage_url:
        ext_links.append(
            f'<a href="{_esc(info.feed_url)}" target="_blank" '
            f'rel="noopener noreferrer">{_esc(t(lang, "link_feed"))} ↗</a>'
        )
    ext_html = (
        f'<span class="source-ext-links">{"".join(ext_links)}</span>'
        if ext_links
        else ""
    )

    if view.visible_entries:
        rows = "".join(
            _render_feed_row(
                entry,
                verdicts.get(entry.url),
                lang=lang,
                query_href=links.feed_query_href,
                source_meta=None,
                icons_prefix=links.icons_prefix,
                short_date=False,
            )
            for entry in view.visible_entries
        )
        list_html = f'<ol class="feed-rows">{rows}</ol>'
    else:
        list_html = (
            f'<p class="empty-state">{_esc(t(lang, "empty_visible"))}</p>'
        )

    disclosures: list[str] = []
    if view.filtered_entries:
        f_items = "".join(
            _filtered_entry_item(entry, verdicts.get(entry.url), lang=lang)
            for entry in view.filtered_entries
        )
        disclosures.append(
            '<details class="low-disclosure">'
            f"<summary>{_esc(t(lang, 'filtered_summary', count=len(view.filtered_entries)))}</summary>"
            f'<div class="disclosure-body"><ol class="filtered-list">{f_items}</ol></div>'
            "</details>"
        )

    freshness_detail = ""
    if view.freshness is not None:
        st, det = _freshness_text(view.freshness, lang)
        freshness_detail = f"{_status_pill_html(view.freshness, lang=lang)} · {_esc(det)}"
    ops_kv = (
        '<dl class="ops-kv">'
        f'<div><dt>{_esc(t(lang, "meta_freshness"))}</dt><dd class="num">{freshness_detail or "—"}</dd></div>'
        f'<div><dt>{_esc(t(lang, "meta_last_ok"))}</dt><dd class="num">{_timestamp_html(view.last_ok_at)}</dd></div>'
        f'<div><dt>{_esc(t(lang, "meta_last_error"))}</dt><dd>{_error_html(view, lang=lang)}</dd></div>'
        f'<div><dt>{_esc(t(lang, "meta_count"))}</dt><dd class="num">{len(view.entries)}</dd></div>'
        "</dl>"
    )
    disclosures.append(
        '<details class="low-disclosure">'
        f'<summary>{_esc(t(lang, "source_ops_summary"))}</summary>'
        f'<div class="disclosure-body">{ops_kv}</div>'
        "</details>"
    )

    main_html = f"""\
<div class="detail-shell">
  <a class="back-link" href="{_esc(links.sources_href)}">{_esc(t(lang, "back_to_sources"))}</a>
  <header class="source-hero">
    <div class="source-hero-title">
      {_source_icon_html(info, links.icons_prefix, large=True)}
      <h1>{_esc(info.name)}</h1>
      {_type_badge_html(info.source_type, lang=lang, query_href=links.feed_query_href)}
    </div>
    <div class="source-hero-meta num">
      <span>{" · ".join(meta_bits)}</span>
      {ext_html}
    </div>
  </header>
  {list_html}
  <div class="disclosure-group">
    {"".join(disclosures)}
  </div>
</div>"""

    return _layout(
        title=t(lang, "source_title", name=info.name),
        links=links,
        active="sources",
        lang=lang,
        page=f"sources/{view.page_name}",
        post_count=total_visible,
        source_count=total_sources,
        updated_label=updated_label,
        main_html=main_html,
    )


def _render_subscribe(
    total_visible: int,
    total_sources: int,
    *,
    lang: str,
    links: SiteLinks,
    updated_label: str,
    site_origin: str | None = None,
) -> str:
    return _layout(
        title=t(lang, "subscribe_title"),
        links=links,
        active="subscribe",
        lang=lang,
        page="subscribe/index.html",
        post_count=total_visible,
        source_count=total_sources,
        updated_label=updated_label,
        main_html=render_subscribe_main(lang=lang, origin=site_origin),
    )


def _render_browse_redirect(lang: str, links: SiteLinks) -> str:
    return f"""<!DOCTYPE html>
<html lang="{html_lang(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(t(lang, "browse_redirect_title"))}</title>
<meta http-equiv="refresh" content="0; url=./index.html">
<script data-theme-init>{THEME_INIT_JS}</script>
<link rel="stylesheet" href="{_esc(links.stylesheet)}">
<script data-browse-redirect>(function(){{var target="./index.html"+(window.location.search||"")+(window.location.hash||"");window.location.replace(target);}})();</script>
</head>
<body>
<main class="detail-shell">
  <p>{_esc(t(lang, "browse_redirect_msg"))}</p>
  <p><a href="./index.html">{_esc(t(lang, "browse_redirect_link"))}</a></p>
</main>
</body>
</html>
"""


def build_site(
    db_path: str | Path,
    out_dir: str | Path,
    *,
    verdicts_path: str | Path | None = None,
    sources: Sequence[Source] | None = None,
    now: datetime | None = None,
    site_origin: str | None = None,
    renderer: str | None = None,
    web_dir: str | Path | None = None,
) -> BuildResult:
    """读取 db_path，把阅读页、索引、订阅产物和 `_headers` 写入 out_dir。

    `renderer` 为 astro（默认，或 SITE_RENDERER）时先构建 web/，失败则抛错，
    调用方不得把输出目录同步到 site 分支。python 保留旧模板，供回滚。
    """
    from blog_aggregator.site_renderer import (
        build_astro_dist,
        merge_astro_dist,
        resolve_renderer,
        resolve_web_dir,
    )

    chosen = resolve_renderer(renderer)
    freshness_now = now or datetime.now(timezone.utc)
    astro_dist: Path | None = None
    if chosen == "astro":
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
    copied_icons = _copy_site_icons(out, all_source_ids)
    source_infos = _source_infos(
        set(entries_by_source) | set(runs_by_source),
        catalog_sources,
        available_icons=copied_icons,
    )
    page_names = _source_page_names([info.id for info in source_infos])
    generated_iso = _latest_data_timestamp(run_rows, entries, now)
    updated_label = _format_updated_label(generated_iso)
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
    tag_counts, domain_counts = _compute_taxonomy_counts(
        home_entries, verdicts
    )
    active_tag_count = sum(1 for count in tag_counts.values() if count > 0)

    css_name = ""
    js_name = ""
    if chosen == "python":
        css_name, js_name = _write_fingerprinted_assets(out)

    data_dir = out / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    payload = _entries_json_payload(
        home_entries, views, verdicts, tag_counts, generated_iso
    )
    (data_dir / "entries.json").write_text(
        json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    if chosen == "python":
        for lang in ("zh", "en"):
            root = out if lang == "zh" else out / "en"
            sources_dir = root / "sources"
            sources_dir.mkdir(parents=True, exist_ok=True)
            root_links = links_for(
                lang, "root", stylesheet=css_name, script=js_name
            )
            source_links = links_for(
                lang, "sources", stylesheet=css_name, script=js_name
            )
            subscribe_links_obj = links_for(
                lang, "subscribe", stylesheet=css_name, script=js_name
            )
            (root / "index.html").write_text(
                _render_home(
                    home_entries,
                    views,
                    verdicts,
                    tag_counts,
                    domain_counts,
                    lang=lang,
                    links=root_links,
                    updated_label=updated_label,
                ),
                encoding="utf-8",
            )
            (sources_dir / "index.html").write_text(
                _render_sources_index(
                    views,
                    verdicts,
                    len(home_entries),
                    lang=lang,
                    links=source_links,
                    updated_label=updated_label,
                ),
                encoding="utf-8",
            )
            for view in views:
                (sources_dir / view.page_name).write_text(
                    _render_source_page(
                        view,
                        verdicts,
                        len(home_entries),
                        len(views),
                        lang=lang,
                        links=source_links,
                        updated_label=updated_label,
                    ),
                    encoding="utf-8",
                )
            (root / "browse.html").write_text(
                _render_browse_redirect(lang, root_links),
                encoding="utf-8",
            )
            subscribe_path = out / SUBSCRIBE_PAGE_FILES[lang]
            subscribe_path.parent.mkdir(parents=True, exist_ok=True)
            subscribe_path.write_text(
                _render_subscribe(
                    len(home_entries),
                    len(views),
                    lang=lang,
                    links=subscribe_links_obj,
                    updated_label=updated_label,
                    site_origin=site_origin,
                ),
                encoding="utf-8",
            )
    else:
        assert astro_dist is not None
        merge_astro_dist(astro_dist, out)
        # 合并可能换掉 icons/ 之外的目录；索引和图标以这次 Python 计算为准。
        copied_icons = _copy_site_icons(out, all_source_ids)
        data_dir.mkdir(parents=True, exist_ok=True)
        (data_dir / "entries.json").write_text(
            json.dumps(payload, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )
        del copied_icons

    write_syndication(
        out,
        entries=entries,
        verdicts=verdicts,
        views=views,
        generated_at=generated_iso,
        now=freshness_now,
        origin=site_origin,
    )
    (out / "_headers").write_text(
        render_headers(
            stylesheet=css_name,
            script=js_name,
            renderer=chosen,
        ),
        encoding="utf-8",
    )

    return BuildResult(
        out_dir=out,
        home_entries=len(home_entries),
        source_pages=len(views),
        browse_entries=len(home_entries),
        tag_count=active_tag_count,
        category_count=0,
    )
