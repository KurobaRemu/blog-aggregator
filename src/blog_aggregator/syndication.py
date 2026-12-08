"""订阅流、AI 摘要和归档。

只收录判定为 keep、且没有 filter_reason 的文章。不读取源站 summary。
订阅页要展示的 URL 以 subscribe_links() / subscribe_manifest() 为准。

页面文件留给下一步：中文 `subscribe/index.html`（`/subscribe/`），
英文 `en/subscribe/index.html`（`/en/subscribe/`）。调用本模块时如果这两个
文件已经在输出目录里，sitemap 会收进对应 URL。
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from email.utils import format_datetime
from pathlib import Path
from urllib.parse import urlparse
from xml.sax.saxutils import escape

from blog_aggregator.i18n import (
    DOMAIN_META,
    DomainMeta,
    t,
    title_display,
)
from blog_aggregator.taxonomy import (
    CANONICAL_GROUPS,
    TAG_LABELS_EN,
    normalize_topics,
)
from blog_aggregator.verdicts import Verdict

DEFAULT_SITE_ORIGIN = "https://blog-aggregator.pages.dev"
SHANGHAI = timezone(timedelta(hours=8))
FEED_WINDOW_HOURS = 168
FEED_CAP = 200
FEED_MIN = 40
DAILY_ARCHIVE_DAYS = 90
WEEKLY_ARCHIVE_WEEKS = 26

MIME_RSS = "application/rss+xml; charset=utf-8"
MIME_ATOM = "application/atom+xml; charset=utf-8"
MIME_JSON_FEED = "application/feed+json; charset=utf-8"
MIME_JSON = "application/json; charset=utf-8"
MIME_TEXT = "text/plain; charset=utf-8"
MIME_XML = "application/xml; charset=utf-8"
MIME_HTML = "text/html; charset=utf-8"

SOURCE_TYPES: tuple[str, ...] = ("company", "individual")
DOMAIN_IDS: tuple[str, ...] = tuple(item.id for item in DOMAIN_META)

_TAG_DOMAIN: dict[str, str] = {
    tag: domain.id
    for domain, (group_zh, tags) in zip(DOMAIN_META, CANONICAL_GROUPS, strict=True)
    for tag in tags
}
_DOMAIN_ORDER = {item.id: index for index, item in enumerate(DOMAIN_META)}

# 下一步订阅页应写成这两个相对路径，分别对应 /subscribe/ 与 /en/subscribe/。
SUBSCRIBE_PAGE_FILES = {
    "zh": "subscribe/index.html",
    "en": "en/subscribe/index.html",
}


@dataclass(frozen=True)
class SubscribeLink:
    """订阅页上的一条链接。path 以 / 开头。"""

    id: str
    group: str
    path: str
    media_type: str
    label_zh: str
    label_en: str
    lang: str | None = None
    domain: str | None = None
    source_type: str | None = None
    window: str | None = None

    def url(self, origin: str | None = None) -> str:
        return normalize_origin(origin) + self.path


@dataclass(frozen=True)
class SyndicatedItem:
    url: str
    title_original: str
    title_zh: str
    title_en: str
    published_at: datetime | None
    published_iso: str
    date_only: bool
    first_seen_at: str
    source_id: str
    source_name: str
    source_type: str
    domains: tuple[str, ...]
    tags: tuple[str, ...]
    reason: str
    source_url: str | None = None


def normalize_origin(origin: str | None = None) -> str:
    """参数优先，其次环境变量 SITE_ORIGIN，最后是 pages.dev。"""
    if origin is not None and origin.strip():
        value = origin.strip()
    else:
        value = os.environ.get("SITE_ORIGIN", "").strip() or DEFAULT_SITE_ORIGIN
    parsed = urlparse(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"site origin 必须是 http(s) 绝对 URL: {value}")
    return value.rstrip("/")


def subscribe_links() -> tuple[SubscribeLink, ...]:
    """订阅页需要的全部静态 URL。不含按日期展开的归档。"""
    links: list[SubscribeLink] = []

    def add(**kwargs: object) -> None:
        links.append(SubscribeLink(**kwargs))  # type: ignore[arg-type]

    for lang, zh_name, en_name in (
        ("zh", "中文", "Chinese"),
        ("en", "英文", "English"),
    ):
        add(
            id=f"feed-rss-{lang}",
            group="feed",
            path=f"/feed/rss/{lang}.xml",
            media_type=MIME_RSS,
            label_zh=f"{zh_name} RSS",
            label_en=f"{en_name} RSS",
            lang=lang,
            window="7d",
        )
        add(
            id=f"feed-atom-{lang}",
            group="feed",
            path=f"/feed/atom/{lang}.xml",
            media_type=MIME_ATOM,
            label_zh=f"{zh_name} Atom",
            label_en=f"{en_name} Atom",
            lang=lang,
            window="7d",
        )
        add(
            id=f"feed-json-{lang}",
            group="feed",
            path=f"/feed/json/{lang}.json",
            media_type=MIME_JSON_FEED,
            label_zh=f"{zh_name} JSON Feed",
            label_en=f"{en_name} JSON Feed",
            lang=lang,
            window="7d",
        )
        for domain in DOMAIN_META:
            add(
                id=f"feed-rss-{lang}-domain-{domain.id}",
                group="feed",
                path=f"/feed/rss/{lang}/domain/{domain.id}.xml",
                media_type=MIME_RSS,
                label_zh=f"{zh_name} RSS · {domain.zh}",
                label_en=f"{en_name} RSS · {domain.en}",
                lang=lang,
                domain=domain.id,
                window="7d",
            )
            add(
                id=f"feed-json-{lang}-domain-{domain.id}",
                group="feed",
                path=f"/feed/json/{lang}/domain/{domain.id}.json",
                media_type=MIME_JSON_FEED,
                label_zh=f"{zh_name} JSON Feed · {domain.zh}",
                label_en=f"{en_name} JSON Feed · {domain.en}",
                lang=lang,
                domain=domain.id,
                window="7d",
            )
        for source_type in SOURCE_TYPES:
            type_zh = t("zh", f"type_{source_type}")
            type_en = t("en", f"type_{source_type}")
            add(
                id=f"feed-rss-{lang}-type-{source_type}",
                group="feed",
                path=f"/feed/rss/{lang}/type/{source_type}.xml",
                media_type=MIME_RSS,
                label_zh=f"{zh_name} RSS · {type_zh}",
                label_en=f"{en_name} RSS · {type_en}",
                lang=lang,
                source_type=source_type,
                window="7d",
            )
            add(
                id=f"feed-json-{lang}-type-{source_type}",
                group="feed",
                path=f"/feed/json/{lang}/type/{source_type}.json",
                media_type=MIME_JSON_FEED,
                label_zh=f"{zh_name} JSON Feed · {type_zh}",
                label_en=f"{en_name} JSON Feed · {type_en}",
                lang=lang,
                source_type=source_type,
                window="7d",
            )

    for window, zh_label, en_label in (
        ("24h", "最近 24 小时", "Last 24 hours"),
        ("48h", "最近 48 小时", "Last 48 hours"),
        ("7d", "最近 7 天", "Last 7 days"),
    ):
        add(
            id=f"digest-window-{window}-json",
            group="digest",
            path=f"/digest/window/{window}.json",
            media_type=MIME_JSON,
            label_zh=f"{zh_label} JSON",
            label_en=f"{en_label} JSON",
            window=window,
        )
        add(
            id=f"digest-window-{window}-md",
            group="digest",
            path=f"/digest/window/{window}.md",
            media_type=MIME_TEXT,
            label_zh=f"{zh_label} Markdown",
            label_en=f"{en_label} Markdown",
            window=window,
        )
    for domain in DOMAIN_META:
        add(
            id=f"digest-domain-{domain.id}-7d-json",
            group="digest",
            path=f"/digest/domain/{domain.id}/7d.json",
            media_type=MIME_JSON,
            label_zh=f"{domain.zh} · 7 天 JSON",
            label_en=f"{domain.en} · 7 day JSON",
            domain=domain.id,
            window="7d",
        )
        add(
            id=f"digest-domain-{domain.id}-7d-md",
            group="digest",
            path=f"/digest/domain/{domain.id}/7d.md",
            media_type=MIME_TEXT,
            label_zh=f"{domain.zh} · 7 天 Markdown",
            label_en=f"{domain.en} · 7 day Markdown",
            domain=domain.id,
            window="7d",
        )

    add(
        id="digest-fresh",
        group="digest",
        path="/digest/fresh.json",
        media_type=MIME_JSON,
        label_zh="新鲜度",
        label_en="Freshness",
    )
    add(
        id="digest-feeds",
        group="digest",
        path="/digest/feeds.json",
        media_type=MIME_JSON,
        label_zh="订阅目录",
        label_en="Feed catalog",
    )
    add(
        id="digest-sources",
        group="digest",
        path="/digest/sources.json",
        media_type=MIME_JSON,
        label_zh="来源索引",
        label_en="Sources",
    )
    add(
        id="digest-taxonomy",
        group="digest",
        path="/digest/taxonomy.json",
        media_type=MIME_JSON,
        label_zh="标签词表",
        label_en="Taxonomy",
    )
    add(
        id="daily-latest-md",
        group="digest",
        path="/daily/latest.md",
        media_type=MIME_TEXT,
        label_zh="今日日报",
        label_en="Today",
        window="daily",
    )
    add(
        id="daily-latest-json",
        group="digest",
        path="/daily/latest.json",
        media_type=MIME_JSON,
        label_zh="今日日报 JSON",
        label_en="Today JSON",
        window="daily",
    )
    add(
        id="weekly-latest-md",
        group="digest",
        path="/weekly/latest.md",
        media_type=MIME_TEXT,
        label_zh="最近 7 天周报",
        label_en="7 day digest",
        window="7d",
    )
    add(
        id="weekly-latest-json",
        group="digest",
        path="/weekly/latest.json",
        media_type=MIME_JSON,
        label_zh="最近 7 天周报 JSON",
        label_en="7 day digest JSON",
        window="7d",
    )
    add(
        id="meta-llms",
        group="meta",
        path="/llms.txt",
        media_type=MIME_TEXT,
        label_zh="llms.txt",
        label_en="llms.txt",
    )
    add(
        id="meta-robots",
        group="meta",
        path="/robots.txt",
        media_type=MIME_TEXT,
        label_zh="robots.txt",
        label_en="robots.txt",
    )
    add(
        id="meta-sitemap",
        group="meta",
        path="/sitemap.xml",
        media_type=MIME_XML,
        label_zh="sitemap.xml",
        label_en="sitemap.xml",
    )
    add(
        id="meta-skill",
        group="meta",
        path="/skill/SKILL.md",
        media_type=MIME_TEXT,
        label_zh="Agent Skill",
        label_en="Agent Skill",
    )
    add(
        id="page-subscribe-zh",
        group="page",
        path="/subscribe/",
        media_type=MIME_HTML,
        label_zh="订阅",
        label_en="Subscribe",
        lang="zh",
    )
    add(
        id="page-subscribe-en",
        group="page",
        path="/en/subscribe/",
        media_type=MIME_HTML,
        label_zh="订阅（英文）",
        label_en="Subscribe",
        lang="en",
    )
    return tuple(links)


def subscribe_link(link_id: str) -> SubscribeLink:
    for link in subscribe_links():
        if link.id == link_id:
            return link
    raise KeyError(link_id)


# 日期归档不逐条放进 links。{date} 是北京时间 YYYY-MM-DD，{week} 是北京时间 ISO 周 YYYY-Www。
ARCHIVE_SPECS: tuple[dict[str, object], ...] = (
    {
        "id": "archive-daily",
        "path_json": "/archive/daily/{date}.json",
        "path_md": "/archive/daily/{date}.md",
        "retain": DAILY_ARCHIVE_DAYS,
        "label_zh": "日报归档",
        "label_en": "Daily archive",
    },
    {
        "id": "archive-weekly",
        "path_json": "/archive/weekly/{week}.json",
        "path_md": "/archive/weekly/{week}.md",
        "retain": WEEKLY_ARCHIVE_WEEKS,
        "label_zh": "周报归档",
        "label_en": "Weekly archive",
    },
)


def subscribe_manifest(origin: str | None = None) -> dict[str, object]:
    """给订阅页和 /digest/feeds.json 共用的清单。"""
    base = normalize_origin(origin)
    return {
        "version": 1,
        "origin": base,
        "archives": list(ARCHIVE_SPECS),
        "links": [
            {
                "id": link.id,
                "group": link.group,
                "lang": link.lang,
                "domain": link.domain,
                "source_type": link.source_type,
                "window": link.window,
                "label_zh": link.label_zh,
                "label_en": link.label_en,
                "path": link.path,
                "url": link.url(base),
                "media_type": link.media_type,
            }
            for link in subscribe_links()
        ],
    }


def syndication_header_specs() -> tuple[tuple[str, str, str | None], ...]:
    """(路径, live|archive, Content-Type 或 None)。路径互不重叠。"""
    return (
        ("/llms.txt", "live", MIME_TEXT),
        ("/robots.txt", "live", MIME_TEXT),
        ("/sitemap.xml", "live", MIME_XML),
        ("/skill/SKILL.md", "live", MIME_TEXT),
        ("/feed.xml", "live", MIME_RSS),
        ("/feed/rss/*", "live", MIME_RSS),
        ("/feed/atom/*", "live", MIME_ATOM),
        ("/feed/json/*", "live", MIME_JSON_FEED),
        ("/digest/*.json", "live", MIME_JSON),
        ("/digest/*.md", "live", MIME_TEXT),
        ("/daily/latest.json", "live", MIME_JSON),
        ("/daily/latest.md", "live", MIME_TEXT),
        ("/weekly/latest.json", "live", MIME_JSON),
        ("/weekly/latest.md", "live", MIME_TEXT),
        ("/archive/daily/*.json", "archive", MIME_JSON),
        ("/archive/daily/*.md", "archive", MIME_TEXT),
        ("/archive/weekly/*.json", "archive", MIME_JSON),
        ("/archive/weekly/*.md", "archive", MIME_TEXT),
        ("/subscribe", "live", None),
        ("/subscribe/*", "live", None),
        ("/en/subscribe", "live", None),
        ("/en/subscribe/*", "live", None),
    )


def select_since(
    items: Sequence[SyndicatedItem],
    *,
    generated_at: datetime,
    hours: int,
    cap: int = FEED_CAP,
) -> tuple[list[SyndicatedItem], bool]:
    """取 published_at 落在窗口内的条目。调用方需按新到旧排好。"""
    cutoff = generated_at - timedelta(hours=hours)
    chosen = [
        item
        for item in items
        if item.published_at is not None and item.published_at >= cutoff
    ]
    truncated = len(chosen) > cap
    return chosen[:cap], truncated


def select_rolling(
    items: Sequence[SyndicatedItem],
    *,
    generated_at: datetime,
    hours: int = FEED_WINDOW_HOURS,
    cap: int = FEED_CAP,
    minimum: int = FEED_MIN,
) -> tuple[list[SyndicatedItem], bool]:
    """最近 hours 小时，超过 cap 截断；不足 minimum 时用更早的 keep 补齐。"""
    chosen, truncated = select_since(
        items, generated_at=generated_at, hours=hours, cap=cap
    )
    if truncated or len(chosen) >= minimum:
        return chosen, truncated
    seen = {item.url for item in chosen}
    padded = list(chosen)
    for item in items:
        if item.published_at is None or item.url in seen:
            continue
        padded.append(item)
        seen.add(item.url)
        if len(padded) >= minimum:
            break
    return padded, False


def snapshot_id(items: Sequence[SyndicatedItem]) -> str:
    lines = sorted(
        f"{item.url}\t{item.reason}\t{item.published_iso}" for item in items
    )
    digest = hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()
    return digest[:16]


def write_syndication(
    out_dir: str | Path,
    *,
    entries: Sequence[object],
    verdicts: Mapping[str, Verdict],
    views: Sequence[object],
    generated_at: str,
    now: datetime | None = None,
    origin: str | None = None,
) -> None:
    """把订阅流和摘要写进站点目录。会清掉上一轮的 feed/digest/archive。"""
    out = Path(out_dir)
    base = normalize_origin(origin)
    generated = _resolve_generated_at(generated_at, now)
    items = build_items(entries, verdicts, views)
    dated = [item for item in items if item.published_at is not None]
    undated = [item for item in items if item.published_at is None]
    window_24h, truncated_24h = select_since(
        dated, generated_at=generated, hours=24
    )
    window_48h, truncated_48h = select_since(
        dated, generated_at=generated, hours=48
    )
    window_7d, truncated_7d = select_rolling(dated, generated_at=generated)
    window_7d_exact, _exact_truncated = select_since(
        dated, generated_at=generated, hours=FEED_WINDOW_HOURS, cap=FEED_CAP
    )

    for relative in ("feed", "digest", "daily", "weekly", "archive", "skill"):
        _reset_dir(out / relative)

    for lang in ("zh", "en"):
        _write_feed_pair(
            out,
            base,
            generated=generated,
            lang=lang,
            items=window_7d,
            truncated=truncated_7d,
            path_rss=f"feed/rss/{lang}.xml",
            path_atom=f"feed/atom/{lang}.xml",
            path_json=f"feed/json/{lang}.json",
            title=_feed_title(lang, None, None),
            include_atom=True,
        )
        for domain in DOMAIN_META:
            subset = [item for item in window_7d_exact if domain.id in item.domains]
            capped, truncated = _cap(subset)
            _write_feed_pair(
                out,
                base,
                generated=generated,
                lang=lang,
                items=capped,
                truncated=truncated,
                path_rss=f"feed/rss/{lang}/domain/{domain.id}.xml",
                path_atom=None,
                path_json=f"feed/json/{lang}/domain/{domain.id}.json",
                title=_feed_title(lang, domain, None),
                include_atom=False,
            )
        for source_type in SOURCE_TYPES:
            subset = [
                item for item in window_7d_exact if item.source_type == source_type
            ]
            capped, truncated = _cap(subset)
            _write_feed_pair(
                out,
                base,
                generated=generated,
                lang=lang,
                items=capped,
                truncated=truncated,
                path_rss=f"feed/rss/{lang}/type/{source_type}.xml",
                path_atom=None,
                path_json=f"feed/json/{lang}/type/{source_type}.json",
                title=_feed_title(lang, None, source_type),
                include_atom=False,
            )

    _write_window(out, generated, "24h", 24, window_24h, truncated_24h)
    _write_window(out, generated, "48h", 48, window_48h, truncated_48h)
    _write_window(out, generated, "7d", FEED_WINDOW_HOURS, window_7d, truncated_7d)
    for domain in DOMAIN_META:
        subset = [item for item in window_7d_exact if domain.id in item.domains]
        capped, truncated = _cap(subset)
        _write_document_pair(
            out / "digest" / "domain" / domain.id / "7d.json",
            out / "digest" / "domain" / domain.id / "7d.md",
            generated,
            window=f"7d:{domain.id}",
            items=capped,
            truncated=truncated,
            title_zh=f"{domain.zh} · 最近 7 天",
            title_en=f"{domain.en} · last 7 days",
            extra={"domain": domain.id},
        )

    today = generated.astimezone(SHANGHAI).date()
    daily_items = _items_on_day(dated, today)
    daily_json, daily_md = _render_document_pair(
        generated,
        window="daily",
        items=daily_items,
        truncated=False,
        title_zh=f"日报 · {today.isoformat()}",
        title_en=f"Daily · {today.isoformat()}",
        extra={"date": today.isoformat()},
    )
    _write_text(out / "daily" / "latest.json", daily_json)
    _write_text(out / "daily" / "latest.md", daily_md)
    weekly_json, weekly_md = _render_document_pair(
        generated,
        window="7d",
        items=window_7d,
        truncated=truncated_7d,
        title_zh="最近 7 天",
        title_en="Last 7 days",
        extra={"window_start": _format_utc(generated - timedelta(hours=FEED_WINDOW_HOURS))},
    )
    _write_text(out / "weekly" / "latest.json", weekly_json)
    _write_text(out / "weekly" / "latest.md", weekly_md)

    for offset in range(DAILY_ARCHIVE_DAYS):
        day = today - timedelta(days=offset)
        payload_json, payload_md = _render_document_pair(
            generated,
            window="daily",
            items=_items_on_day(dated, day),
            truncated=False,
            title_zh=f"日报 · {day.isoformat()}",
            title_en=f"Daily · {day.isoformat()}",
            extra={"date": day.isoformat()},
        )
        stamp = day.isoformat()
        _write_text(out / "archive" / "daily" / f"{stamp}.json", payload_json)
        _write_text(out / "archive" / "daily" / f"{stamp}.md", payload_md)

    monday = today - timedelta(days=today.weekday())
    for index in range(WEEKLY_ARCHIVE_WEEKS):
        start = monday - timedelta(weeks=index)
        iso = start.isocalendar()
        label = f"{iso.year}-W{iso.week:02d}"
        week_items = _items_in_iso_week(dated, iso.year, iso.week)
        payload_json, payload_md = _render_document_pair(
            generated,
            window="week",
            items=week_items,
            truncated=False,
            title_zh=f"周报 · {label}",
            title_en=f"Week · {label}",
            extra={"week": label},
        )
        _write_text(out / "archive" / "weekly" / f"{label}.json", payload_json)
        _write_text(out / "archive" / "weekly" / f"{label}.md", payload_md)

    _write_text(
        out / "digest" / "sources.json",
        _dump(_sources_payload(views, generated)),
    )
    _write_text(
        out / "digest" / "taxonomy.json",
        _dump(_taxonomy_payload(generated)),
    )
    fresh = {
        "version": 1,
        "generated_at": _format_utc(generated),
        "timezone": "Asia/Shanghai",
        "snapshot_id": snapshot_id(window_48h),
        "newest_published_at": window_48h[0].published_iso if window_48h else None,
        "counts": {
            "keep_24h": len(window_24h),
            "keep_48h": len(window_48h),
            "keep_7d": len(window_7d),
        },
        "undated_excluded": len(undated),
        "truncated_7d": truncated_7d,
        "next": {
            "48h": subscribe_link("digest-window-48h-json").url(base),
            "daily": subscribe_link("daily-latest-md").url(base),
            "llms": subscribe_link("meta-llms").url(base),
        },
    }
    _write_text(out / "digest" / "fresh.json", _dump(fresh))
    catalog = subscribe_manifest(base)
    catalog["version"] = 1
    catalog["generated_at"] = _format_utc(generated)
    _write_text(out / "digest" / "feeds.json", _dump(catalog))
    _write_text(out / "llms.txt", render_llms(base))
    _write_text(out / "robots.txt", render_robots(base))
    _write_text(out / "sitemap.xml", render_sitemap(base, views, generated, out))
    _write_text(out / "skill" / "SKILL.md", render_skill(base))
    zh_rss = out / "feed" / "rss" / "zh.xml"
    if zh_rss.is_file():
        shutil.copyfile(zh_rss, out / "feed.xml")


def build_items(
    entries: Sequence[object],
    verdicts: Mapping[str, Verdict],
    views: Sequence[object],
) -> list[SyndicatedItem]:
    """按首页顺序返回 keep。不读取 entry.summary。"""
    by_source = {view.info.id: view for view in views}  # type: ignore[attr-defined]
    kept = []
    for entry in entries:
        if getattr(entry, "filter_reason", None) is not None:
            continue
        verdict = verdicts.get(entry.url)  # type: ignore[attr-defined]
        if verdict is None or verdict.verdict != "keep":
            continue
        kept.append(entry)
    ordered = _sort_entries(kept)
    items: list[SyndicatedItem] = []
    for entry in ordered:
        verdict = verdicts[entry.url]
        view = by_source.get(entry.source_id)
        info = None if view is None else view.info
        tags = normalize_topics(verdict.topics)
        published = parse_timestamp(entry.published_at)
        shown_zh = title_display(
            entry.title, verdict.title_zh, verdict.title_en, "zh"
        )
        shown_en = title_display(
            entry.title, verdict.title_zh, verdict.title_en, "en"
        )
        source_url = None
        source_name = entry.source_id
        source_type = "company"
        if info is not None:
            source_name = info.name or entry.source_id
            source_type = info.source_type if info.source_type in SOURCE_TYPES else "company"
            source_url = info.homepage_url or info.feed_url
        items.append(
            SyndicatedItem(
                url=entry.url,
                title_original=_one_line(entry.title),
                title_zh=_one_line(shown_zh.primary),
                title_en=_one_line(shown_en.primary),
                published_at=published,
                published_iso="" if published is None else _format_utc(published),
                date_only=_is_date_only(published),
                first_seen_at=entry.first_seen_at or "",
                source_id=entry.source_id,
                source_name=_one_line(source_name),
                source_type=source_type,
                domains=_domains(tags),
                tags=tags,
                reason=_one_line(verdict.reason or ""),
                source_url=source_url,
            )
        )
    return items


def parse_timestamp(value: str | None) -> datetime | None:
    text = (value or "").strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def render_llms(origin: str) -> str:
    base = normalize_origin(origin)

    def url(link_id: str) -> str:
        return subscribe_link(link_id).url(base)

    lines = [
        "# 工程博客聚合",
        "",
        "> 经过筛选的工程博客。每天北京时间 10:00 与 22:00 更新。编辑理由是中文的一句话。",
        "",
        "定时任务请先读取新鲜度文件。snapshot_id 与上次相同就停止。",
        "默认拉取最近 48 小时，不要把 7 天流当作每天的推送。",
        "不要读取 /data/entries.json。那是浏览器用的全量位置数组，体积约 1.3 MB，日期被砍到 UTC 的日。",
        "",
        "## 定时拉取",
        "",
        f"- [新鲜度]({url('digest-fresh')}): 先看 snapshot_id",
        f"- [最近 48 小时 JSON]({url('digest-window-48h-json')}): 默认定时任务用这个",
        f"- [最近 48 小时 Markdown]({url('digest-window-48h-md')}): 同一窗口的纯文本",
        f"- [今日日报]({url('daily-latest-md')}): 北京时间当天的 keep",
        "",
        "## 订阅",
        "",
        f"- [中文 RSS]({url('feed-rss-zh')}): 最近 7 天 keep，阅读器和 n8n / Zapier 用",
        f"- [英文 RSS]({url('feed-rss-en')}): 标题为英文，编辑理由仍是中文",
        f"- [中文 JSON Feed]({url('feed-json-zh')}): JSON Feed 1.1",
        f"- [英文 JSON Feed]({url('feed-json-en')}): JSON Feed 1.1",
        f"- [目录]({url('digest-feeds')}): 全部 feed 与窗口 URL",
        "",
        "## 按领域",
        "",
        "一篇文章可以属于多个领域。id 为 backend、data、infra、perf、ai、lang、frontend、eng。",
        "",
    ]
    for domain in DOMAIN_META:
        lines.append(
            f"- [{domain.zh}]({url(f'digest-domain-{domain.id}-7d-json')}): "
            f"{domain.en}，最近 7 天"
        )
    lines.extend(
        [
            "",
            "## 按来源类型",
            "",
            f"- [公司团队]({url('feed-rss-zh-type-company')})",
            f"- [个人博客]({url('feed-rss-zh-type-individual')})",
            "",
        ]
    )
    return "\n".join(lines)


def render_robots(origin: str) -> str:
    base = normalize_origin(origin)
    return f"User-agent: *\nAllow: /\n\nSitemap: {base}/sitemap.xml\n"


def render_skill(origin: str) -> str:
    base = normalize_origin(origin)
    llms = subscribe_link("meta-llms").url(base)
    fresh = subscribe_link("digest-fresh").url(base)
    window = subscribe_link("digest-window-48h-json").url(base)
    return (
        "---\n"
        "name: blog-aggregator\n"
        "description: 读取工程博客聚合的 keep 摘要、RSS 与领域切片。定时推送或按领域浏览时使用。不要拉取 data/entries.json。\n"
        "---\n"
        "\n"
        "# 工程博客聚合\n"
        "\n"
        f"先读 {llms} 。\n"
        "\n"
        "## 定时\n"
        "\n"
        "北京时间 10:30 与 22:30 各看一次（站点在 10:00 与 22:00 更新）。\n"
        f"1. GET {fresh}\n"
        "2. snapshot_id 与上次相同就停止。\n"
        f"3. 否则 GET {window} ，只讨论 id 不在已推送列表里的文章。\n"
        "\n"
        "## 约束\n"
        "\n"
        "- 条目 id 是文章规范 URL。\n"
        "- 编辑理由是中文。英文流只是标题语言不同。\n"
        "- 不要 GET /data/entries.json。\n"
        "- 只关心一个领域时，读 /digest/domain/{id}/7d.json。id 见 llms.txt。\n"
        "- 公司或个人用 source_type 在领域文件里过滤，或直接订 /feed/rss/zh/type/company.xml 与 individual。\n"
    )


def render_sitemap(
    origin: str,
    views: Sequence[object],
    generated_at: datetime,
    out_dir: Path,
) -> str:
    base = normalize_origin(origin)
    lastmod = generated_at.astimezone(timezone.utc).strftime("%Y-%m-%d")
    paths = [
        "/",
        "/en/",
        "/sources/",
        "/en/sources/",
        "/llms.txt",
        "/daily/latest.md",
        "/weekly/latest.md",
    ]
    for view in views:
        page_name = view.page_name  # type: ignore[attr-defined]
        paths.append(f"/sources/{page_name}")
        paths.append(f"/en/sources/{page_name}")
    if (out_dir / SUBSCRIBE_PAGE_FILES["zh"]).is_file():
        paths.append("/subscribe/")
    if (out_dir / SUBSCRIBE_PAGE_FILES["en"]).is_file():
        paths.append("/en/subscribe/")
    body = ["<?xml version=\"1.0\" encoding=\"UTF-8\"?>",
            "<urlset xmlns=\"http://www.sitemaps.org/schemas/sitemap/0.9\">"]
    for path in paths:
        loc = _xml(base + path)
        body.append("  <url>")
        body.append(f"    <loc>{loc}</loc>")
        body.append(f"    <lastmod>{lastmod}</lastmod>")
        body.append("  </url>")
    body.append("</urlset>")
    return "\n".join(body) + "\n"


def _write_feed_pair(
    out: Path,
    origin: str,
    *,
    generated: datetime,
    lang: str,
    items: Sequence[SyndicatedItem],
    truncated: bool,
    path_rss: str,
    path_atom: str | None,
    path_json: str,
    title: str,
    include_atom: bool,
) -> None:
    home = origin + ("/" if lang == "zh" else "/en/")
    language = "zh-CN" if lang == "zh" else "en"
    description = _feed_description(lang, truncated)
    self_rss = origin + "/" + path_rss
    _write_text(
        out / path_rss,
        _render_rss(
            title=title,
            home=home,
            self_url=self_rss,
            description=description,
            language=language,
            items=items,
            lang=lang,
        ),
    )
    if include_atom and path_atom is not None:
        _write_text(
            out / path_atom,
            _render_atom(
                title=title,
                home=home,
                self_url=origin + "/" + path_atom,
                description=description,
                language=language,
                items=items,
                lang=lang,
                updated=_format_utc(generated),
            ),
        )
    payload = {
        "version": "https://jsonfeed.org/version/1.1",
        "title": title,
        "home_page_url": home,
        "feed_url": origin + "/" + path_json,
        "description": description,
        "language": language,
        "items": [_json_feed_item(item, lang, language) for item in items],
        "_blog_aggregator": {"window": "7d", "truncated": truncated},
    }
    _write_text(out / path_json, _dump(payload))


def _write_window(
    out: Path,
    generated: datetime,
    name: str,
    hours: int,
    items: Sequence[SyndicatedItem],
    truncated: bool,
) -> None:
    titles = {
        "24h": ("最近 24 小时", "Last 24 hours"),
        "48h": ("最近 48 小时", "Last 48 hours"),
        "7d": ("最近 7 天", "Last 7 days"),
    }
    title_zh, title_en = titles[name]
    _write_document_pair(
        out / "digest" / "window" / f"{name}.json",
        out / "digest" / "window" / f"{name}.md",
        generated,
        window=name,
        items=items,
        truncated=truncated,
        title_zh=title_zh,
        title_en=title_en,
        extra={
            "window_start": _format_utc(generated - timedelta(hours=hours)),
        },
    )


def _write_document_pair(
    json_path: Path,
    md_path: Path,
    generated: datetime,
    *,
    window: str,
    items: Sequence[SyndicatedItem],
    truncated: bool,
    title_zh: str,
    title_en: str,
    extra: Mapping[str, object],
) -> None:
    payload_json, payload_md = _render_document_pair(
        generated,
        window=window,
        items=items,
        truncated=truncated,
        title_zh=title_zh,
        title_en=title_en,
        extra=extra,
    )
    _write_text(json_path, payload_json)
    _write_text(md_path, payload_md)


def _render_document_pair(
    generated: datetime,
    *,
    window: str,
    items: Sequence[SyndicatedItem],
    truncated: bool,
    title_zh: str,
    title_en: str,
    extra: Mapping[str, object],
) -> tuple[str, str]:
    payload: dict[str, object] = {
        "version": 1,
        "generated_at": _format_utc(generated),
        "timezone": "Asia/Shanghai",
        "window": window,
        "snapshot_id": snapshot_id(items),
        "truncated": truncated,
        "count": len(items),
        "items": [_digest_item(item) for item in items],
    }
    payload.update(dict(extra))
    lines = [
        f"# 工程博客聚合 · {title_zh}",
        "",
        f"生成时间：{_format_utc(generated)}（北京时间 {_format_shanghai(generated)}）",
        f"篇数：{len(items)}",
        f"snapshot_id：{payload['snapshot_id']}",
        "",
    ]
    if not items:
        lines.append("这一窗口没有 keep 文章。")
        lines.append("")
    for item in items:
        lines.extend(_markdown_item(item))
    _ = title_en
    return _dump(payload), "\n".join(lines)


def _digest_item(item: SyndicatedItem) -> dict[str, object]:
    return {
        "id": item.url,
        "url": item.url,
        "published_at": item.published_iso,
        "date_only": item.date_only,
        "first_seen_at": item.first_seen_at,
        "title_zh": item.title_zh,
        "title_en": item.title_en,
        "title_original": item.title_original,
        "source_id": item.source_id,
        "source_name": item.source_name,
        "source_type": item.source_type,
        "domains": list(item.domains),
        "tags": list(item.tags),
        "reason": item.reason,
    }


def _markdown_item(item: SyndicatedItem) -> list[str]:
    tags = ", ".join(item.tags) if item.tags else "未标注"
    domains = ", ".join(item.domains) if item.domains else "未标注"
    when = item.published_iso
    if item.published_at is not None:
        when = (
            f"{item.published_iso}（北京时间 {_format_shanghai(item.published_at)}）"
        )
    lines = [
        f"## {item.title_zh or item.title_original}",
        f"- 来源：{item.source_name}（{item.source_type}）",
        f"- 时间：{when}",
        f"- 标签：{tags}",
        f"- 领域：{domains}",
        f"- 链接：{item.url}",
    ]
    if item.title_original and item.title_original != item.title_zh:
        lines.append(f"- 原题：{item.title_original}")
    if item.reason:
        lines.append(f"- 编辑理由：{item.reason}")
    lines.append("")
    return lines


def _json_feed_item(
    item: SyndicatedItem, lang: str, language: str
) -> dict[str, object]:
    title = item.title_zh if lang == "zh" else item.title_en
    tags = list(item.tags) if lang == "zh" else [_tag_label(tag) for tag in item.tags]
    tags.extend(item.domains)
    return {
        "id": item.url,
        "url": item.url,
        "title": title,
        "content_text": item.reason,
        "date_published": item.published_iso,
        "tags": tags,
        "authors": [{"name": item.source_name}],
        "language": language,
        "_blog_aggregator": {
            "source_id": item.source_id,
            "source_type": item.source_type,
            "domains": list(item.domains),
            "tags_zh": list(item.tags),
            "date_only": item.date_only,
            "title_original": item.title_original,
        },
    }


def _render_rss(
    *,
    title: str,
    home: str,
    self_url: str,
    description: str,
    language: str,
    items: Sequence[SyndicatedItem],
    lang: str,
) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/">',
        "  <channel>",
        f"    <title>{_xml(title)}</title>",
        f"    <link>{_xml(home)}</link>",
        f"    <description>{_xml(description)}</description>",
        f"    <language>{language}</language>",
        f'    <atom:link href="{_xml(self_url)}" rel="self" type="application/rss+xml"/>',
    ]
    for item in items:
        lines.extend(_rss_item(item, lang))
    lines.extend(["  </channel>", "</rss>", ""])
    return "\n".join(lines)


def _rss_item(item: SyndicatedItem, lang: str) -> list[str]:
    title = item.title_zh if lang == "zh" else item.title_en
    tags = item.tags if lang == "zh" else tuple(_tag_label(tag) for tag in item.tags)
    lines = [
        "    <item>",
        f"      <title>{_xml(title)}</title>",
        f"      <link>{_xml(item.url)}</link>",
        f'      <guid isPermaLink="true">{_xml(item.url)}</guid>',
    ]
    if item.published_at is not None:
        pub = format_datetime(item.published_at, usegmt=True)
        lines.append(f"      <pubDate>{_xml(pub)}</pubDate>")
    lines.append(f"      <description>{_xml(item.reason)}</description>")
    lines.append(f"      <dc:creator>{_xml(item.source_name)}</dc:creator>")
    for tag in (*tags, *item.domains):
        lines.append(f"      <category>{_xml(tag)}</category>")
    if item.source_url:
        lines.append(
            f'      <source url="{_xml(item.source_url)}">{_xml(item.source_name)}</source>'
        )
    lines.append("    </item>")
    return lines


def _render_atom(
    *,
    title: str,
    home: str,
    self_url: str,
    description: str,
    language: str,
    items: Sequence[SyndicatedItem],
    lang: str,
    updated: str,
) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<feed xmlns="http://www.w3.org/2005/Atom">',
        f"  <title>{_xml(title)}</title>",
        f'  <link href="{_xml(home)}" rel="alternate"/>',
        f'  <link href="{_xml(self_url)}" rel="self"/>',
        f"  <id>{_xml(self_url)}</id>",
        f"  <updated>{_xml(updated)}</updated>",
        f"  <subtitle>{_xml(description)}</subtitle>",
        f'  <author><name>{_xml(t(lang, "site_title"))}</name></author>',
    ]
    for item in items:
        item_title = item.title_zh if lang == "zh" else item.title_en
        tags = item.tags if lang == "zh" else tuple(_tag_label(tag) for tag in item.tags)
        lines.extend(
            [
                "  <entry>",
                f"    <title>{_xml(item_title)}</title>",
                f'    <link href="{_xml(item.url)}" rel="alternate"/>',
                f"    <id>{_xml(item.url)}</id>",
                f"    <published>{_xml(item.published_iso)}</published>",
                f"    <updated>{_xml(item.published_iso)}</updated>",
                f"    <summary>{_xml(item.reason)}</summary>",
                f"    <author><name>{_xml(item.source_name)}</name></author>",
            ]
        )
        for tag in (*tags, *item.domains):
            lines.append(f'    <category term="{_xml(tag)}"/>')
        lines.append("  </entry>")
    _ = language
    lines.extend(["</feed>", ""])
    return "\n".join(lines)


def _sources_payload(views: Sequence[object], generated: datetime) -> dict[str, object]:
    rows = []
    ordered = sorted(views, key=lambda view: view.info.id)  # type: ignore[attr-defined]
    for view in ordered:
        info = view.info  # type: ignore[attr-defined]
        source_type = info.source_type if info.source_type in SOURCE_TYPES else "company"
        rows.append(
            {
                "id": info.id,
                "name": info.name,
                "source_type": source_type,
                "homepage_url": info.homepage_url,
                "feed_url": info.feed_url,
                "page_zh": f"/sources/{view.page_name}",  # type: ignore[attr-defined]
                "page_en": f"/en/sources/{view.page_name}",  # type: ignore[attr-defined]
            }
        )
    return {
        "version": 1,
        "generated_at": _format_utc(generated),
        "timezone": "Asia/Shanghai",
        "sources": rows,
    }


def _taxonomy_payload(generated: datetime) -> dict[str, object]:
    domains = []
    for domain, (_group_zh, tags) in zip(DOMAIN_META, CANONICAL_GROUPS, strict=True):
        domains.append(
            {
                "id": domain.id,
                "zh": domain.zh,
                "en": domain.en,
                "tags": [
                    {"zh": tag, "en": TAG_LABELS_EN[tag]} for tag in tags
                ],
            }
        )
    return {
        "version": 1,
        "generated_at": _format_utc(generated),
        "timezone": "Asia/Shanghai",
        "domains": domains,
        "source_types": [
            {
                "id": source_type,
                "zh": t("zh", f"type_{source_type}"),
                "en": t("en", f"type_{source_type}"),
            }
            for source_type in SOURCE_TYPES
        ],
    }


def _feed_title(
    lang: str, domain: DomainMeta | None, source_type: str | None
) -> str:
    base = t(lang, "site_title")
    if domain is not None:
        label = domain.zh if lang == "zh" else domain.en
        return f"{base} · {label}"
    if source_type is not None:
        return f"{base} · {t(lang, f'type_{source_type}')}"
    return base


def _feed_description(lang: str, truncated: bool) -> str:
    if lang == "zh":
        text = (
            "经过筛选的工程博客，只收录 keep。编辑理由为中文。"
            "保留最近 7 天，最多 200 篇。每天北京时间 10:00 与 22:00 更新。"
        )
        if truncated:
            text += " 本文件只保留最新 200 篇。"
        return text
    text = (
        "Filtered engineering blogs, keep only. Editor notes are in Chinese. "
        "Last 7 days, at most 200 items. Updated at 10:00 and 22:00 Asia/Shanghai."
    )
    if truncated:
        text += " This file is truncated to the newest 200 items."
    return text


def _items_on_day(items: Sequence[SyndicatedItem], day: date) -> list[SyndicatedItem]:
    return [
        item
        for item in items
        if item.published_at is not None
        and item.published_at.astimezone(SHANGHAI).date() == day
    ]


def _items_in_iso_week(
    items: Sequence[SyndicatedItem], year: int, week: int
) -> list[SyndicatedItem]:
    chosen = []
    for item in items:
        if item.published_at is None:
            continue
        iso = item.published_at.astimezone(SHANGHAI).date().isocalendar()
        if iso.year == year and iso.week == week:
            chosen.append(item)
    return chosen


def _domains(tags: Iterable[str]) -> tuple[str, ...]:
    found: set[str] = set()
    for tag in tags:
        domain = _TAG_DOMAIN.get(tag)
        if domain:
            found.add(domain)
    return tuple(sorted(found, key=_DOMAIN_ORDER.__getitem__))


def _tag_label(tag: str) -> str:
    return TAG_LABELS_EN.get(tag, tag)


def _cap(items: Sequence[SyndicatedItem]) -> tuple[list[SyndicatedItem], bool]:
    if len(items) > FEED_CAP:
        return list(items[:FEED_CAP]), True
    return list(items), False


def _sort_entries(entries: Sequence[object]) -> list[object]:
    ordered = sorted(entries, key=lambda entry: entry.url)  # type: ignore[attr-defined]
    ordered.sort(key=lambda entry: entry.first_seen_at, reverse=True)  # type: ignore[attr-defined]
    ordered.sort(key=lambda entry: entry.published_at, reverse=True)  # type: ignore[attr-defined]
    return ordered


def _resolve_generated_at(generated_at: str, now: datetime | None) -> datetime:
    parsed = parse_timestamp(generated_at)
    if parsed is not None:
        return parsed
    if now is not None:
        if now.tzinfo is None:
            return now.replace(tzinfo=timezone.utc)
        return now.astimezone(timezone.utc)
    return datetime.now(timezone.utc)


def _is_date_only(value: datetime | None) -> bool:
    if value is None:
        return False
    utc = value.astimezone(timezone.utc)
    return (
        utc.hour == 0
        and utc.minute == 0
        and utc.second == 0
        and utc.microsecond == 0
    )


def _format_utc(value: datetime) -> str:
    return value.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _format_shanghai(value: datetime) -> str:
    return value.astimezone(SHANGHAI).strftime("%Y-%m-%d %H:%M")


def _one_line(value: str | None) -> str:
    return " ".join((value or "").split())


def _xml(value: str) -> str:
    cleaned = "".join(
        char for char in value if char in "\n\t" or ord(char) >= 32
    )
    return escape(cleaned, {'"': "&quot;", "'": "&apos;"})


def _dump(payload: object) -> str:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n"


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def _reset_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)
