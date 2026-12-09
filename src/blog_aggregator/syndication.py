"""订阅流、AI 摘要和归档。

只收录判定为 keep、且没有 filter_reason 的文章。
中文流不读取源站 summary。英文流在没有 reason_en 时，才使用清洗后的
非中文原文摘录，否则改用英文来源元数据，绝不把中文 judge_reason 当英文正文。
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
    CANONICAL_TAGS,
    TAG_LABELS_EN,
    TAG_SLUGS,
    normalize_topics,
)
from blog_aggregator.textutil import han_ratio, plain_text
from blog_aggregator.verdicts import Verdict

DEFAULT_SITE_ORIGIN = "https://blog-aggregator.pages.dev"
SHANGHAI = timezone(timedelta(hours=8))
FEED_WINDOW_HOURS = 168
FEED_CAP = 200
FEED_MIN = 40
FEED_TTL_MINUTES = 360
# 时钟偏差内的未来时间保留；再晚的 published_at 钳到 first_seen 或构建时间。
FUTURE_GRACE = timedelta(minutes=15)
DAILY_ARCHIVE_DAYS = 90
WEEKLY_ARCHIVE_WEEKS = 26
# 中英混排 JSON / Markdown 的粗算：约 3.8 字节一个 token。只用于展示，不是计费。
TOKEN_BYTES = 3.8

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
    tag: str | None = None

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
    source_homepage: str | None = None
    reason_en: str = ""
    summary_en: str = ""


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

    add(
        id="feed-xml",
        group="feed",
        path="/feed.xml",
        media_type=MIME_RSS,
        label_zh="RSS（/feed.xml）",
        label_en="RSS (/feed.xml)",
        lang="zh",
        window="7d",
    )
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
        for tag in CANONICAL_TAGS:
            slug = TAG_SLUGS[tag]
            label_en = TAG_LABELS_EN[tag]
            add(
                id=f"feed-rss-{lang}-tag-{slug}",
                group="feed",
                path=f"/feed/rss/{lang}/tag/{slug}.xml",
                media_type=MIME_RSS,
                label_zh=f"{zh_name} RSS · {tag}",
                label_en=f"{en_name} RSS · {label_en}",
                lang=lang,
                tag=slug,
                window="7d",
            )
            add(
                id=f"feed-json-{lang}-tag-{slug}",
                group="feed",
                path=f"/feed/json/{lang}/tag/{slug}.json",
                media_type=MIME_JSON_FEED,
                label_zh=f"{zh_name} JSON Feed · {tag}",
                label_en=f"{en_name} JSON Feed · {label_en}",
                lang=lang,
                tag=slug,
                window="7d",
            )

    for tag in CANONICAL_TAGS:
        slug = TAG_SLUGS[tag]
        label_en = TAG_LABELS_EN[tag]
        add(
            id=f"digest-tag-{slug}-7d-json",
            group="digest",
            path=f"/digest/tag/{slug}/7d.json",
            media_type=MIME_JSON,
            label_zh=f"{tag} · 7 天 JSON",
            label_en=f"{label_en} · 7 day JSON",
            tag=slug,
            window="7d",
        )
        add(
            id=f"digest-tag-{slug}-7d-md",
            group="digest",
            path=f"/digest/tag/{slug}/7d.md",
            media_type=MIME_TEXT,
            label_zh=f"{tag} · 7 天 Markdown",
            label_en=f"{label_en} · 7 day Markdown",
            tag=slug,
            window="7d",
        )
        add(
            id=f"digest-tag-{slug}-7d-en-md",
            group="digest",
            path=f"/digest/tag/{slug}/7d.en.md",
            media_type=MIME_TEXT,
            label_zh=f"{tag} · 7 天英文 Markdown",
            label_en=f"{label_en} · 7 day English Markdown",
            lang="en",
            tag=slug,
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
        add(
            id=f"digest-window-{window}-en-md",
            group="digest",
            path=f"/digest/window/{window}.en.md",
            media_type=MIME_TEXT,
            label_zh=f"{zh_label} 英文 Markdown",
            label_en=f"{en_label} English Markdown",
            lang="en",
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
            id=f"digest-domain-{domain.id}-7d-en-md",
            group="digest",
            path=f"/digest/domain/{domain.id}/7d.en.md",
            media_type=MIME_TEXT,
            label_zh=f"{domain.zh} · 7 天英文 Markdown",
            label_en=f"{domain.en} · 7 day English Markdown",
            lang="en",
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
        id="daily-latest-en-md",
        group="digest",
        path="/daily/latest.en.md",
        media_type=MIME_TEXT,
        label_zh="今日日报英文 Markdown",
        label_en="Today English Markdown",
        lang="en",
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
        id="weekly-latest-en-md",
        group="digest",
        path="/weekly/latest.en.md",
        media_type=MIME_TEXT,
        label_zh="最近 7 天英文周报",
        label_en="7 day English digest",
        lang="en",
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
    add(
        id="opml-curated-zh",
        group="opml",
        path="/opml/curated-zh.opml",
        media_type=MIME_XML,
        label_zh="中文精选 OPML",
        label_en="Chinese curated OPML",
        lang="zh",
    )
    add(
        id="opml-curated-en",
        group="opml",
        path="/opml/curated-en.opml",
        media_type=MIME_XML,
        label_zh="英文精选 OPML",
        label_en="English curated OPML",
        lang="en",
    )
    add(
        id="opml-sources",
        group="opml",
        path="/opml/sources.opml",
        media_type=MIME_XML,
        label_zh="上游 RSS OPML",
        label_en="Upstream RSS OPML",
        lang="zh",
    )
    add(
        id="opml-sources-en",
        group="opml",
        path="/opml/sources-en.opml",
        media_type=MIME_XML,
        label_zh="英文分组上游 RSS OPML",
        label_en="Upstream RSS OPML (English groups)",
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
        "path_md_en": "/archive/daily/{date}.en.md",
        "retain": DAILY_ARCHIVE_DAYS,
        "label_zh": "日报归档",
        "label_en": "Daily archive",
    },
    {
        "id": "archive-weekly",
        "path_json": "/archive/weekly/{week}.json",
        "path_md": "/archive/weekly/{week}.md",
        "path_md_en": "/archive/weekly/{week}.en.md",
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
                "tag": link.tag,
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
    """(路径, live|archive, Content-Type 或 None)。路径互不重叠。

    Cloudflare Pages 会把 `_headers` 套到 404 上。因此：

    - 不再使用 `/feed/rss/*`、`/opml/*`、`/digest/*.md` 这种能盖住目录根上
      不存在文件的通配。`/feed/rss/nonexistent.xml`、`/opml/nonexistent.opml`、
      `/digest/nonexistent.md` 不会再被标成 RSS / XML / text/plain。
    - 真实 RSS 仍写 `application/rss+xml`（压缩白名单，阅读器也认）。
    - `.md`（含 `.en.md`）仍写 `text/plain`，避免被当成不压缩的 markdown。
    - `.json` 不写 Content-Type，交给扩展名的 `application/json` 以便压缩。
    - Atom 不强制 `application/atom+xml`，`.xml` 落到可压缩的 `application/xml`。
      发现链接仍声明规范 MIME。

    静态通配仍有边界：`/feed/rss/zh/tag/nonexistent.xml` 这种「落在真实前缀下
    的不存在文件名」会继承该前缀的 Content-Type。Pages 不能按文件是否存在
    分流，精确列出每个标签文件又会超过 100 条规则上限。
    """
    specs: list[tuple[str, str, str | None]] = [
        ("/llms.txt", "live", MIME_TEXT),
        ("/robots.txt", "live", MIME_TEXT),
        ("/sitemap.xml", "live", MIME_XML),
        ("/skill/SKILL.md", "live", MIME_TEXT),
        ("/feed.xml", "live", MIME_RSS),
        ("/feed/rss/zh.xml", "live", MIME_RSS),
        ("/feed/rss/en.xml", "live", MIME_RSS),
        ("/feed/atom/zh.xml", "live", None),
        ("/feed/atom/en.xml", "live", None),
        ("/feed/json/zh.json", "live", None),
        ("/feed/json/en.json", "live", None),
    ]
    for lang in ("zh", "en"):
        for kind in ("domain", "type", "tag", "primary"):
            specs.append((f"/feed/rss/{lang}/{kind}/*", "live", MIME_RSS))
        for kind in ("domain", "type", "tag"):
            specs.append((f"/feed/json/{lang}/{kind}/*", "live", None))
    specs.extend(
        (
            ("/opml/curated-zh.opml", "live", MIME_XML),
            ("/opml/curated-en.opml", "live", MIME_XML),
            ("/opml/sources.opml", "live", MIME_XML),
            ("/opml/sources-en.opml", "live", MIME_XML),
            ("/digest/fresh.json", "live", None),
            ("/digest/feeds.json", "live", None),
            ("/digest/sources.json", "live", None),
            ("/digest/taxonomy.json", "live", None),
            ("/digest/window/*.json", "live", None),
            ("/digest/window/*.md", "live", MIME_TEXT),
            ("/digest/domain/*.json", "live", None),
            ("/digest/domain/*.md", "live", MIME_TEXT),
            ("/digest/tag/*.json", "live", None),
            ("/digest/tag/*.md", "live", MIME_TEXT),
            ("/daily/latest.json", "live", MIME_JSON),
            ("/daily/latest.md", "live", MIME_TEXT),
            ("/daily/latest.en.md", "live", MIME_TEXT),
            ("/weekly/latest.json", "live", MIME_JSON),
            ("/weekly/latest.md", "live", MIME_TEXT),
            ("/weekly/latest.en.md", "live", MIME_TEXT),
            ("/archive/daily/*.json", "archive", None),
            ("/archive/daily/*.md", "archive", MIME_TEXT),
            ("/archive/weekly/*.json", "archive", None),
            ("/archive/weekly/*.md", "archive", MIME_TEXT),
            ("/subscribe", "live", None),
            ("/subscribe/*", "live", None),
            ("/en/subscribe", "live", None),
            ("/en/subscribe/*", "live", None),
        )
    )
    return tuple(specs)


def select_since(
    items: Sequence[SyndicatedItem],
    *,
    generated_at: datetime,
    hours: int,
    cap: int | None = FEED_CAP,
) -> tuple[list[SyndicatedItem], bool]:
    """取 published_at 落在窗口内的条目。调用方需按新到旧排好。cap=None 不截断。"""
    cutoff = generated_at - timedelta(hours=hours)
    chosen = [
        item
        for item in items
        if item.published_at is not None and item.published_at >= cutoff
    ]
    if cap is None:
        return chosen, False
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
        f"{item.url}\t{item.reason}\t{item.reason_en}\t{item.published_iso}"
        for item in items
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
    items = build_items(entries, verdicts, views, generated_at=generated)
    dated = [item for item in items if item.published_at is not None]
    undated = [item for item in items if item.published_at is None]
    window_24h, truncated_24h = select_since(
        dated, generated_at=generated, hours=24
    )
    window_48h, truncated_48h = select_since(
        dated, generated_at=generated, hours=48
    )
    window_7d, truncated_7d = select_rolling(dated, generated_at=generated)
    # 领域和来源类型先在未截断的 7 天全集上过滤，再各自套 FEED_CAP。
    window_7d_all, _ = select_since(
        dated, generated_at=generated, hours=FEED_WINDOW_HOURS, cap=None
    )
    domain_slices = {
        domain.id: _cap(
            [item for item in window_7d_all if domain.id in item.domains]
        )
        for domain in DOMAIN_META
    }
    type_slices = {
        source_type: _cap(
            [item for item in window_7d_all if item.source_type == source_type]
        )
        for source_type in SOURCE_TYPES
    }
    tag_slices = {
        tag: _cap([item for item in window_7d_all if tag in item.tags])
        for tag in CANONICAL_TAGS
    }
    primary_slices = {
        domain.id: _cap(
            [
                item
                for item in window_7d_all
                if _primary_domain(item) == domain.id
            ]
        )
        for domain in DOMAIN_META
    }

    for relative in ("feed", "digest", "daily", "weekly", "archive", "skill", "opml"):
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
            capped, truncated = domain_slices[domain.id]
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
            capped, truncated = type_slices[source_type]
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
        for tag in CANONICAL_TAGS:
            slug = TAG_SLUGS[tag]
            capped, truncated = tag_slices[tag]
            _write_feed_pair(
                out,
                base,
                generated=generated,
                lang=lang,
                items=capped,
                truncated=truncated,
                path_rss=f"feed/rss/{lang}/tag/{slug}.xml",
                path_atom=None,
                path_json=f"feed/json/{lang}/tag/{slug}.json",
                title=_feed_title_tag(lang, tag),
                include_atom=False,
                extra={"tag": slug},
            )
        for domain in DOMAIN_META:
            capped, truncated = primary_slices[domain.id]
            _write_text(
                out / "feed" / "rss" / lang / "primary" / f"{domain.id}.xml",
                _render_rss(
                    title=_feed_title(lang, domain, None),
                    home=base + ("/" if lang == "zh" else "/en/"),
                    self_url=base + f"/feed/rss/{lang}/primary/{domain.id}.xml",
                    description=_feed_description(lang, truncated),
                    language="zh-CN" if lang == "zh" else "en",
                    items=capped,
                    lang=lang,
                    generated=generated,
                    category_scheme=base + "/domain",
                ),
            )

    _write_text(
        out / "feed.xml",
        _render_rss(
            title=_feed_title("zh", None, None),
            home=base + "/",
            self_url=base + "/feed.xml",
            description=_feed_description("zh", truncated_7d),
            language="zh-CN",
            items=window_7d,
            lang="zh",
            generated=generated,
            category_scheme=base + "/domain",
        ),
    )
    _write_window(out, generated, "24h", 24, window_24h, truncated_24h, english=True)
    _write_window(out, generated, "48h", 48, window_48h, truncated_48h, english=True)
    _write_window(
        out, generated, "7d", FEED_WINDOW_HOURS, window_7d, truncated_7d, english=True
    )
    for domain in DOMAIN_META:
        capped, truncated = domain_slices[domain.id]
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
            english=True,
        )
    for tag in CANONICAL_TAGS:
        slug = TAG_SLUGS[tag]
        capped, truncated = tag_slices[tag]
        _write_document_pair(
            out / "digest" / "tag" / slug / "7d.json",
            out / "digest" / "tag" / slug / "7d.md",
            generated,
            window=f"7d:tag:{slug}",
            items=capped,
            truncated=truncated,
            title_zh=f"{tag} · 最近 7 天",
            title_en=f"{TAG_LABELS_EN[tag]} · last 7 days",
            extra={"tag": slug, "tag_zh": tag, "tag_en": TAG_LABELS_EN[tag]},
            english=True,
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
    _write_text(
        out / "daily" / "latest.en.md",
        _render_markdown(
            generated,
            items=daily_items,
            snapshot=snapshot_id(daily_items),
            title=f"Daily · {today.isoformat()}",
            lang="en",
        ),
    )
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
    _write_text(
        out / "weekly" / "latest.en.md",
        _render_markdown(
            generated,
            items=window_7d,
            snapshot=snapshot_id(window_7d),
            title="Last 7 days",
            lang="en",
        ),
    )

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
        _write_text(
            out / "archive" / "daily" / f"{stamp}.en.md",
            _render_markdown(
                generated,
                items=_items_on_day(dated, day),
                snapshot=snapshot_id(_items_on_day(dated, day)),
                title=f"Daily · {stamp}",
                lang="en",
            ),
        )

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
            out / "archive" / "weekly" / f"{label}.en.md",
            _render_markdown(
                generated,
                items=week_items,
                snapshot=snapshot_id(week_items),
                title=f"Week · {label}",
                lang="en",
            ),
        )

    _write_text(
        out / "digest" / "sources.json",
        _dump(_sources_payload(views, generated)),
    )
    _write_text(
        out / "digest" / "taxonomy.json",
        _dump(_taxonomy_payload(generated)),
    )
    fresh = _fresh_payload(
        base,
        generated,
        window_24h=window_24h,
        window_48h=window_48h,
        window_7d=window_7d,
        truncated_7d=truncated_7d,
        undated_count=len(undated),
        daily_items=daily_items,
        domain_slices=domain_slices,
    )
    _write_text(out / "digest" / "fresh.json", _dump(fresh))
    _write_opml(out, base, generated, views)
    catalog = subscribe_manifest(base)
    catalog["version"] = 1
    catalog["generated_at"] = _format_utc(generated)
    _write_text(out / "digest" / "feeds.json", _dump(catalog))
    metrics = _live_metrics(out, views)
    _write_text(out / "llms.txt", render_llms(base, metrics))
    _write_text(out / "robots.txt", render_robots(base))
    _write_text(out / "sitemap.xml", render_sitemap(base, views, generated, out))
    _write_text(out / "skill" / "SKILL.md", render_skill(base, metrics))


def build_items(
    entries: Sequence[object],
    verdicts: Mapping[str, Verdict],
    views: Sequence[object],
    *,
    generated_at: datetime | None = None,
) -> list[SyndicatedItem]:
    """按首页顺序返回 keep。中文正文只用 reason；英文摘录另存 summary_en。"""
    from blog_aggregator.site import safe_href

    by_source = {view.info.id: view for view in views}  # type: ignore[attr-defined]
    items: list[SyndicatedItem] = []
    for entry in entries:
        if getattr(entry, "filter_reason", None) is not None:
            continue
        verdict = verdicts.get(entry.url)  # type: ignore[attr-defined]
        if verdict is None or verdict.verdict != "keep":
            continue
        public_url = safe_href(entry.url)
        if not public_url:
            continue
        view = by_source.get(entry.source_id)
        info = None if view is None else view.info
        tags = normalize_topics(verdict.topics)
        published = _clamp_published(
            parse_timestamp(entry.published_at),
            generated_at,
            parse_timestamp(entry.first_seen_at),
        )
        shown_zh = title_display(
            entry.title, verdict.title_zh, verdict.title_en, "zh"
        )
        shown_en = title_display(
            entry.title, verdict.title_zh, verdict.title_en, "en"
        )
        source_url = None
        source_homepage = None
        source_name = entry.source_id
        source_type = "company"
        if info is not None:
            source_name = info.name or entry.source_id
            source_type = info.source_type if info.source_type in SOURCE_TYPES else "company"
            source_homepage = info.homepage_url
            if getattr(info, "has_upstream_feed", False) and info.feed_url:
                source_url = info.feed_url
        items.append(
            SyndicatedItem(
                url=public_url,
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
                source_homepage=source_homepage,
                reason_en=_usable_reason_en(getattr(verdict, "reason_en", None)),
                summary_en=_english_excerpt(getattr(entry, "summary", None)),
            )
        )
    return _sort_items(items)


def _clamp_published(
    published: datetime | None,
    generated: datetime | None,
    first_seen: datetime | None,
) -> datetime | None:
    """晚于构建时间（含少量时钟宽容）的时间戳钳到首次看到或构建时刻。"""
    if published is None or generated is None:
        return published
    if published <= generated + FUTURE_GRACE:
        return published
    if first_seen is not None and first_seen < generated:
        return first_seen
    return generated


def _sort_items(items: Sequence[SyndicatedItem]) -> list[SyndicatedItem]:
    ordered = sorted(items, key=lambda item: item.url)
    ordered.sort(key=lambda item: item.first_seen_at, reverse=True)
    ordered.sort(key=lambda item: item.published_iso, reverse=True)
    return ordered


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


def render_llms(origin: str, metrics: Mapping[str, object] | None = None) -> str:
    base = normalize_origin(origin)
    stats = metrics or {}

    def url(link_id: str) -> str:
        return subscribe_link(link_id).url(base)

    def stat(key: str, default: str = "—") -> str:
        value = stats.get(key, default)
        if value is None or value == "":
            return default
        return str(value)

    lines = [
        "# 工程博客聚合",
        "",
        "> 经过筛选的工程博客。"
        f"{stat('source_count')} 个源，{stat('domain_count')} 个领域，{stat('tag_count')} 个标签。"
        "每天北京时间 10:00 与 22:00 更新。编辑理由是中文的一句话。",
        "",
        "定时任务请先读新鲜度。全局 snapshot_id 等于 snapshots.48h，对应最近 48 小时。",
        "领域任务改对 snapshots.domains.<id>，不要用全局 snapshot_id 判断 7 天领域摘要。",
        "默认拉取最近 48 小时 Markdown（比同窗口 JSON 更省 token）。不要把 7 天流当作每天的推送。",
        "不要读取 /data/entries.json。那是浏览器用的全量位置数组，"
        f"约 {stat('entries_size')} / {stat('entries_tokens_zh')} / {stat('entries_count')} 篇，"
        "日期被砍到 UTC 的日。评判积压时可能含未判定条目；订阅流始终只有 keep。",
        "",
        "浏览器里用 fetch 带 If-None-Match 会先发 OPTIONS。Cloudflare Pages 对纯静态文件的 OPTIONS 返回 405，没有 Access-Control-Allow-Headers。浏览器端请直接 GET，或先看 fresh.json。curl 与阅读器的条件请求不受影响。",
        "",
        "## 定时拉取",
        "",
        f"- [新鲜度]({url('digest-fresh')}): snapshot_id、snapshots.48h / daily / domains 与窗口计数，约 {stat('fresh_size')}",
        f"- [最近 48 小时 Markdown]({url('digest-window-48h-md')}): 默认定时任务。{stat('window_48h_count')} 篇，{stat('window_48h_md_size')}，约 {stat('window_48h_md_tokens_zh')}",
        f"- [最近 48 小时 JSON]({url('digest-window-48h-json')}): 同一窗口。{stat('window_48h_json_size')}，约 {stat('window_48h_json_tokens_zh')}",
        f"- [最近 48 小时英文 Markdown]({url('digest-window-48h-en-md')}): 英文标题与英文编辑说明（reason_en，否则英文摘录或来源元数据）",
        f"- [最近 24 小时]({url('digest-window-24h-md')}): 同结构的更短窗口",
        f"- [最近 7 天]({url('digest-window-7d-md')}): 滚动 168 小时，不是 ISO 周",
        f"- [今日日报]({url('daily-latest-md')}): 北京时间当天；游标是 snapshots.daily，不是 snapshot_id",
        f"- [今日日报 JSON]({url('daily-latest-json')})",
        f"- [今日英文日报]({url('daily-latest-en-md')})",
        f"- [最近 7 天英文周报]({url('weekly-latest-en-md')}): 与 7 天窗口相同条目，不是 ISO 周",
        "",
        "## 元数据与词表",
        "",
        f"- [来源目录]({url('digest-sources')}): {stat('source_count')} 源，含 kind、主页、上游 RSS 与来源页",
        f"- [标签词表]({url('digest-taxonomy')}): {stat('domain_count')} 领域与 {stat('tag_count')} 个标准标签",
        f"- [订阅清单]({url('digest-feeds')}): {stat('link_count')} 条链接与归档模板",
        f"- [Agent Skill]({url('meta-skill')})",
        f"- [中文订阅页]({url('page-subscribe-zh')})",
        f"- [英文订阅页]({url('page-subscribe-en')})",
        "",
        "## 订阅",
        "",
        f"- [中文 RSS]({url('feed-rss-zh')}): 最近 7 天 keep",
        f"- [/feed.xml]({url('feed-xml')}): 与中文 RSS 相同条目，self 指向本地址",
        f"- [英文 RSS]({url('feed-rss-en')}): 标题和正文都是英文",
        f"- [中文 Atom]({url('feed-atom-zh')})",
        f"- [英文 Atom]({url('feed-atom-en')})",
        f"- [中文 JSON Feed]({url('feed-json-zh')}): JSON Feed 1.1",
        f"- [英文 JSON Feed]({url('feed-json-en')}): JSON Feed 1.1，条目 language 为 en",
        f"- [中文精选 OPML]({url('opml-curated-zh')}): 8 个互斥主领域 RSS，不要和全局流一起导入",
        f"- [英文精选 OPML]({url('opml-curated-en')}): 同样 8 个主领域，英文标题与分组",
        f"- [上游 RSS OPML]({url('opml-sources')}): 仅真实 RSS/Atom，不含网页或 JSON API 爬虫源",
        f"- [英文分组上游 OPML]({url('opml-sources-en')}): 同一批上游源，分组名为英文",
        "",
        "## 历史归档",
        "",
        "- 日报：`/archive/daily/{date}.json`、`.md` 与 `.en.md`，北京时间 YYYY-MM-DD，保留 90 天",
        "- 周报：`/archive/weekly/{week}.json`、`.md` 与 `.en.md`，北京时间 ISO 周 YYYY-Www，保留 26 周",
        "- `/weekly/latest.md` 与 `/weekly/latest.en.md` 是滚动 7 天的别名，不是最新 ISO 周",
        "- 超出保留期的路径返回 HTTP 404",
        "",
        "## 按领域",
        "",
        "一篇文章可以属于多个领域。下面的 id 只用于 URL。",
        "7 天领域摘要是否更新，看 fresh.json 的 snapshots.domains.<id>。",
        "",
    ]
    for domain in DOMAIN_META:
        lines.append(
            f"- [{domain.zh}]({url(f'digest-domain-{domain.id}-7d-json')}) "
            f"(`{domain.id}`，{domain.en})"
            f"；[英文 Markdown]({url(f'digest-domain-{domain.id}-7d-en-md')})"
        )
    lines.extend(
        [
            "",
            "## 按来源类型",
            "",
            f"- [公司团队]({url('feed-rss-zh-type-company')}): `/feed/rss/zh/type/company.xml`",
            f"- [个人博客]({url('feed-rss-zh-type-individual')}): `/feed/rss/zh/type/individual.xml`",
            "",
            "## 按标签",
            "",
            "58 个标准标签。先在完整 7 天窗口里按标签过滤，再各自截到 200 篇。slug 见 taxonomy.json。",
            "标签摘要的新鲜度看该文件自己的 snapshot_id，fresh.json 没有逐标签游标。",
            "",
            "- RSS：`/feed/rss/{lang}/tag/{slug}.xml`",
            "- JSON Feed：`/feed/json/{lang}/tag/{slug}.json`",
            "- 摘要：`/digest/tag/{slug}/7d.json`、`.md`、`.en.md`",
            "",
            "## English",
            "",
            f"{stat('source_count')} sources, {stat('domain_count')} domains, {stat('tag_count')} tags. "
            "English feeds and .en.md files use reason_en, or a short English excerpt / source metadata when reason_en is absent. "
            "They do not embed the Chinese judge reason. "
            "Start at fresh.json: snapshot_id tracks 48h; "
            "topic jobs must check snapshots.domains.<id>. "
            f"Prefer the 48h Markdown ({stat('window_48h_md_size')}, {stat('window_48h_md_tokens_en')}) "
            f"over JSON ({stat('window_48h_json_size')}, {stat('window_48h_json_tokens_en')}). "
            f"English copy: {url('digest-window-48h-en-md')}. "
            f"English daily: {url('daily-latest-en-md')}. English weekly alias: {url('weekly-latest-en-md')}. "
            "English archives: /archive/daily/{date}.en.md and /archive/weekly/{week}.en.md. "
            f"Do not fetch /data/entries.json ({stat('entries_size')} / {stat('entries_tokens_en')} / {stat('entries_count')} posts).",
            "",
        ]
    )
    return "\n".join(lines)


def render_robots(origin: str) -> str:
    base = normalize_origin(origin)
    return f"User-agent: *\nAllow: /\n\nSitemap: {base}/sitemap.xml\n"


def render_skill(origin: str, metrics: Mapping[str, object] | None = None) -> str:
    base = normalize_origin(origin)
    stats = metrics or {}

    def stat(key: str, default: str = "—") -> str:
        value = stats.get(key, default)
        if value is None or value == "":
            return default
        return str(value)

    llms = subscribe_link("meta-llms").url(base)
    fresh = subscribe_link("digest-fresh").url(base)
    window_md = subscribe_link("digest-window-48h-md").url(base)
    window_json = subscribe_link("digest-window-48h-json").url(base)
    window_en = subscribe_link("digest-window-48h-en-md").url(base)
    sources = subscribe_link("digest-sources").url(base)
    taxonomy = subscribe_link("digest-taxonomy").url(base)
    company = subscribe_link("feed-rss-zh-type-company").url(base)
    individual = subscribe_link("feed-rss-zh-type-individual").url(base)
    return (
        "---\n"
        "name: blog-aggregator\n"
        "description: 读取工程博客聚合的 keep 摘要、RSS 与领域切片。定时推送或按领域浏览时使用。不要拉取 data/entries.json。\n"
        "---\n"
        "\n"
        "# 工程博客聚合\n"
        "\n"
        f"先读 {llms} 。\n"
        f"当前约 {stat('source_count')} 个源，48 小时 Markdown 约 {stat('window_48h_md_size')} / {stat('window_48h_md_tokens_zh')}。\n"
        "\n"
        "## 定时\n"
        "\n"
        "北京时间 10:30 与 22:30 各看一次（站点在 10:00 与 22:00 更新）。\n"
        f"1. GET {fresh}\n"
        "2. 全局任务比较 snapshot_id（等于 snapshots.48h）。相同就停止。\n"
        "3. 领域任务比较 snapshots.domains.<id>。不要用全局 snapshot_id，否则会漏掉 48 小时以外新判为 keep 的文章。\n"
        f"4. 否则优先 GET {window_md} （比 JSON 更省 token）。需要字段时再 GET {window_json} 。\n"
        "5. 只讨论 id 不在已推送列表里的文章。\n"
        "\n"
        "```\n"
        f"curl -fsS -H 'If-None-Match: W/\"snapshot\"' {fresh}\n"
        "```\n"
        "\n"
        "浏览器 fetch 带 If-None-Match 会先 OPTIONS，Pages 对静态文件返回 405。浏览器里直接 GET。\n"
        "\n"
        "## 字段\n"
        "\n"
        "JSON 条目含 id、url、published_at、date_only、title_zh、title_en、title_original、source_id、source_name、source_type、domains、tags、reason、reason_en。\n"
        "reason 是中文编辑理由。reason_en 可能为空；历史判定没有这个字段。\n"
        "date_only 为 true 时 published_at 只有日期，没有钟点。\n"
        "\n"
        "## 约束\n"
        "\n"
        "- 条目 id 是文章规范 URL。\n"
        "- 英文 Feed 和 .en.md 使用 reason_en；没有时用英文摘录或来源元数据，不写入中文 reason。\n"
        f"- 英文 48 小时摘要：{window_en}\n"
        f"- 英文日报：{subscribe_link('daily-latest-en-md').url(base)}\n"
        f"- 英文周报别名：{subscribe_link('weekly-latest-en-md').url(base)}\n"
        "- 标签：/feed/rss/{lang}/tag/{slug}.xml 、/feed/json/{lang}/tag/{slug}.json 、/digest/tag/{slug}/7d.json。先过滤再截断 200，truncated 按该标签计数。\n"
        f"- 不要 GET /data/entries.json（约 {stat('entries_size')} / {stat('entries_tokens_zh')}）。\n"
        "- 只关心一个领域时，读 /digest/domain/{id}/7d.json，并用 snapshots.domains.{id} 做门控。id 见 llms.txt。\n"
        f"- 公司：{company}\n"
        f"- 个人：{individual}\n"
        f"- 来源目录：{sources}\n"
        f"- 词表：{taxonomy}\n"
        "- 历史：/archive/daily/{date}.json、.md、.en.md 与 /archive/weekly/{week}.json、.md、.en.md 。过期日期是 HTTP 404。\n"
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
        stem = _public_page_stem(view.page_name)  # type: ignore[attr-defined]
        paths.append(f"/sources/{stem}")
        paths.append(f"/en/sources/{stem}")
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
    extra: Mapping[str, object] | None = None,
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
            generated=generated,
            category_scheme=origin + "/domain",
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
                category_scheme=origin + "/domain",
            ),
        )
    icon = origin + "/favicon.svg"
    payload = {
        "version": "https://jsonfeed.org/version/1.1",
        "title": title,
        "home_page_url": home,
        "feed_url": origin + "/" + path_json,
        "description": description,
        "language": language,
        "icon": icon,
        "favicon": icon,
        "items": [_json_feed_item(item, lang) for item in items],
        "_blog_aggregator": {
            "window": "7d",
            "truncated": truncated,
            **dict(extra or {}),
        },
    }
    _write_text(out / path_json, _dump(payload))


def _write_window(
    out: Path,
    generated: datetime,
    name: str,
    hours: int,
    items: Sequence[SyndicatedItem],
    truncated: bool,
    *,
    english: bool = False,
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
        english=english,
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
    english: bool = False,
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
    if english:
        _write_text(
            md_path.with_name(f"{md_path.stem}.en.md"),
            _render_markdown(
                generated,
                items=items,
                snapshot=snapshot_id(items),
                title=title_en,
                lang="en",
            ),
        )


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
    markdown = _render_markdown(
        generated,
        items=items,
        snapshot=str(payload["snapshot_id"]),
        title=title_zh,
        lang="zh",
    )
    _ = title_en
    return _dump(payload), markdown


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
        "reason_en": item.reason_en or None,
    }


def _render_markdown(
    generated: datetime,
    *,
    items: Sequence[SyndicatedItem],
    snapshot: str,
    title: str,
    lang: str,
) -> str:
    if lang == "en":
        lines = [
            f"# Engineering Blogs · {title}",
            "",
            f"Generated: {_format_utc(generated)} (Asia/Shanghai {_format_shanghai(generated)})",
            f"Count: {len(items)}",
            f"snapshot_id: {snapshot}",
            "Editor notes are in English.",
            "",
        ]
        empty = "No keep posts in this window."
    else:
        lines = [
            f"# 工程博客聚合 · {title}",
            "",
            f"生成时间：{_format_utc(generated)}（北京时间 {_format_shanghai(generated)}）",
            f"篇数：{len(items)}",
            f"snapshot_id：{snapshot}",
            "",
        ]
        empty = "这一窗口没有 keep 文章。"
    if not items:
        lines.extend([empty, ""])
    for item in items:
        lines.extend(_markdown_item(item, lang))
    return "\n".join(lines)


def _markdown_item(item: SyndicatedItem, lang: str = "zh") -> list[str]:
    shown = item.title_zh if lang == "zh" else item.title_en
    if lang == "en":
        tags = ", ".join(_tag_label(tag) for tag in item.tags) if item.tags else "untagged"
        domains = (
            ", ".join(_domain_label(domain, "en") for domain in item.domains)
            if item.domains
            else "untagged"
        )
        source_type = t("en", f"type_{item.source_type}")
        when = item.published_iso or "undated"
        if item.date_only and item.published_at is not None:
            day = item.published_at.astimezone(SHANGHAI).date().isoformat()
            when = f"{item.published_iso} (date only, Asia/Shanghai {day})"
        elif item.published_at is not None:
            when = (
                f"{item.published_iso} (Asia/Shanghai {_format_shanghai(item.published_at)})"
            )
        lines = [
            f"## {shown or item.title_original}",
            f"- Source: {item.source_name} ({source_type})",
            f"- Time: {when}",
            f"- Tags: {tags}",
            f"- Domains: {domains}",
            f"- Link: {item.url}",
        ]
        if item.title_original and item.title_original != shown:
            lines.append(f"- Original title: {item.title_original}")
        lines.append(f"- Editor note: {_english_note(item)}")
    else:
        tags = ", ".join(item.tags) if item.tags else "未标注"
        domains = (
            ", ".join(_domain_label(domain, "zh") for domain in item.domains)
            if item.domains
            else "未标注"
        )
        source_type = t("zh", f"type_{item.source_type}")
        when = item.published_iso or "无日期"
        if item.date_only and item.published_at is not None:
            day = item.published_at.astimezone(SHANGHAI).date().isoformat()
            when = f"{item.published_iso}（仅日期，北京时间 {day}）"
        elif item.published_at is not None:
            when = (
                f"{item.published_iso}（北京时间 {_format_shanghai(item.published_at)}）"
            )
        lines = [
            f"## {shown or item.title_original}",
            f"- 来源：{item.source_name}（{source_type}）",
            f"- 时间：{when}",
            f"- 标签：{tags}",
            f"- 领域：{domains}",
            f"- 链接：{item.url}",
        ]
        if item.title_original and item.title_original != shown:
            lines.append(f"- 原题：{item.title_original}")
        if item.reason:
            lines.append(f"- 编辑理由：{item.reason}")
    lines.append("")
    return lines


def _json_feed_item(item: SyndicatedItem, lang: str) -> dict[str, object]:
    title = item.title_zh if lang == "zh" else item.title_en
    tags = list(item.tags) if lang == "zh" else [_tag_label(tag) for tag in item.tags]
    tags.extend(_domain_label(domain, lang) for domain in item.domains)
    author: dict[str, str] = {"name": item.source_name}
    if item.source_homepage:
        author["url"] = item.source_homepage
    return {
        "id": item.url,
        "url": item.url,
        "title": title,
        "content_text": item.reason if lang == "zh" else _english_note(item),
        "date_published": item.published_iso,
        "tags": tags,
        "authors": [author],
        "language": "zh-CN" if lang == "zh" else "en",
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
    generated: datetime,
    category_scheme: str,
) -> str:
    built = format_datetime(generated, usegmt=True)
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/">',
        "  <channel>",
        f"    <title>{_xml(title)}</title>",
        f"    <link>{_xml(home)}</link>",
        f"    <description>{_xml(description)}</description>",
        f"    <language>{language}</language>",
        f"    <lastBuildDate>{_xml(built)}</lastBuildDate>",
        f"    <ttl>{FEED_TTL_MINUTES}</ttl>",
        f'    <atom:link href="{_xml(self_url)}" rel="self" type="application/rss+xml"/>',
    ]
    for item in items:
        lines.extend(_rss_item(item, lang, category_scheme))
    lines.extend(["  </channel>", "</rss>", ""])
    return "\n".join(lines)


def _rss_item(item: SyndicatedItem, lang: str, category_scheme: str) -> list[str]:
    title = item.title_zh if lang == "zh" else item.title_en
    tags = item.tags if lang == "zh" else tuple(_tag_label(tag) for tag in item.tags)
    blurb = _item_blurb(item, lang)
    lines = [
        "    <item>",
        f"      <title>{_xml(title)}</title>",
        f"      <link>{_xml(item.url)}</link>",
        f'      <guid isPermaLink="true">{_xml(item.url)}</guid>',
    ]
    if item.published_at is not None:
        pub = format_datetime(item.published_at, usegmt=True)
        lines.append(f"      <pubDate>{_xml(pub)}</pubDate>")
    item_lang = "zh-CN" if lang == "zh" else "en"
    lines.append(
        f'      <description xml:lang="{item_lang}">{_xml(blurb)}</description>'
    )
    lines.append(f"      <dc:creator>{_xml(item.source_name)}</dc:creator>")
    for tag in tags:
        lines.append(f"      <category>{_xml(tag)}</category>")
    for domain_id in item.domains:
        lines.append(
            f'      <category domain="{_xml(category_scheme)}">'
            f"{_xml(_domain_label(domain_id, lang))}</category>"
        )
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
    category_scheme: str,
) -> str:
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="{_xml(language)}">',
        f"  <title>{_xml(title)}</title>",
        f'  <link href="{_xml(home)}" rel="alternate" type="text/html"/>',
        f'  <link href="{_xml(self_url)}" rel="self" type="application/atom+xml"/>',
        f"  <id>{_xml(self_url)}</id>",
        f"  <updated>{_xml(updated)}</updated>",
        f"  <subtitle>{_xml(description)}</subtitle>",
        f'  <author><name>{_xml(t(lang, "site_title"))}</name></author>',
    ]
    for item in items:
        item_title = item.title_zh if lang == "zh" else item.title_en
        tags = item.tags if lang == "zh" else tuple(_tag_label(tag) for tag in item.tags)
        blurb = _item_blurb(item, lang)
        item_lang = "zh-CN" if lang == "zh" else "en"
        author = f"<name>{_xml(item.source_name)}</name>"
        if item.source_homepage:
            author += f"<uri>{_xml(item.source_homepage)}</uri>"
        lines.extend(
            [
                "  <entry>",
                f"    <title>{_xml(item_title)}</title>",
                f'    <link href="{_xml(item.url)}" rel="alternate" type="text/html"/>',
                f"    <id>{_xml(item.url)}</id>",
                f"    <published>{_xml(item.published_iso)}</published>",
                f"    <updated>{_xml(item.published_iso)}</updated>",
                f'    <summary xml:lang="{item_lang}">{_xml(blurb)}</summary>',
                f'    <content type="text" xml:lang="{item_lang}">{_xml(blurb)}</content>',
                f"    <author>{author}</author>",
            ]
        )
        for tag in tags:
            lines.append(f'    <category term="{_xml(tag)}"/>')
        for domain_id in item.domains:
            label = _domain_label(domain_id, lang)
            lines.append(
                f'    <category term="{_xml(label)}" label="{_xml(label)}" '
                f'scheme="{_xml(category_scheme)}"/>'
            )
        lines.append("  </entry>")
    lines.extend(["</feed>", ""])
    return "\n".join(lines)


def _sources_payload(views: Sequence[object], generated: datetime) -> dict[str, object]:
    rows = []
    ordered = sorted(views, key=lambda view: view.info.id)  # type: ignore[attr-defined]
    for view in ordered:
        info = view.info  # type: ignore[attr-defined]
        source_type = info.source_type if info.source_type in SOURCE_TYPES else "company"
        stem = _public_page_stem(view.page_name)  # type: ignore[attr-defined]
        rows.append(
            {
                "id": info.id,
                "name": info.name,
                "kind": getattr(info, "kind", "feed"),
                "source_type": source_type,
                "has_upstream_feed": bool(getattr(info, "has_upstream_feed", False)),
                "homepage_url": info.homepage_url,
                "feed_url": info.feed_url,
                "page_zh": f"/sources/{stem}",
                "page_en": f"/en/sources/{stem}",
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
                    {"zh": tag, "en": TAG_LABELS_EN[tag], "slug": TAG_SLUGS[tag]}
                    for tag in tags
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


def _feed_title_tag(lang: str, tag: str) -> str:
    label = tag if lang == "zh" else TAG_LABELS_EN.get(tag, tag)
    return f"{t(lang, 'site_title')} · {label}"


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
        "Filtered engineering blogs, keep only. Item text is English: "
        "reason_en when present, otherwise a short English excerpt or source metadata. "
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


def _domain_label(domain_id: str, lang: str) -> str:
    for domain in DOMAIN_META:
        if domain.id == domain_id:
            return domain.zh if lang == "zh" else domain.en
    return domain_id


def _public_page_stem(page_name: str) -> str:
    if page_name.endswith(".html"):
        return page_name[: -len(".html")]
    return page_name


def _item_blurb(item: SyndicatedItem, lang: str) -> str:
    shown = item.title_zh if lang == "zh" else item.title_en
    parts: list[str] = []
    if lang == "en":
        parts.append(_english_note(item))
    elif item.reason:
        parts.append(item.reason)
    if item.title_original and item.title_original != shown:
        if lang == "zh":
            parts.append(f"原题：{item.title_original}")
        else:
            parts.append(f"Original title: {item.title_original}")
    return "\n".join(parts)


def _usable_reason_en(value: str | None) -> str:
    text = _one_line(value or "")
    if not text or han_ratio(text) >= 0.2:
        return ""
    return text


def _english_excerpt(summary: str | None) -> str:
    """清洗后的非中文原文摘录。中文摘要、过短文本和残留标签都不采用。"""
    text = plain_text(summary)
    if len(text) < 24 or han_ratio(text) >= 0.15 or "<" in text or ">" in text:
        return ""
    limit = 320
    if len(text) <= limit:
        return text
    cut = text[:limit]
    space = cut.rfind(" ")
    if space >= int(limit * 0.6):
        cut = cut[:space]
    return cut.rstrip(".,;: ") + "…"


def _english_note(item: SyndicatedItem) -> str:
    if item.reason_en:
        return item.reason_en
    if item.summary_en:
        return item.summary_en
    domains = (
        ", ".join(_domain_label(domain, "en") for domain in item.domains)
        or "General"
    )
    tags = (
        ", ".join(_tag_label(tag) for tag in item.tags) if item.tags else "untagged"
    )
    return f"From {item.source_name}. Domain: {domains}. Tags: {tags}."


def _primary_domain(item: SyndicatedItem) -> str | None:
    """词表顺序最靠前的领域。精选 OPML 用它保证每篇文章只出现一次。"""
    return item.domains[0] if item.domains else None


def published_day(
    published_at: str | None,
    first_seen_at: str | None,
    generated_at: str | None,
) -> str:
    """与订阅流相同的未来时间钳制，再取 UTC 日期。"""
    clamped = _clamp_published(
        parse_timestamp(published_at),
        parse_timestamp(generated_at),
        parse_timestamp(first_seen_at),
    )
    if clamped is None:
        return (published_at or "")[:10]
    return _format_utc(clamped)[:10]


def _cap(items: Sequence[SyndicatedItem]) -> tuple[list[SyndicatedItem], bool]:
    if len(items) > FEED_CAP:
        return list(items[:FEED_CAP]), True
    return list(items), False


def _fresh_payload(
    origin: str,
    generated: datetime,
    *,
    window_24h: Sequence[SyndicatedItem],
    window_48h: Sequence[SyndicatedItem],
    window_7d: Sequence[SyndicatedItem],
    truncated_7d: bool,
    undated_count: int,
    daily_items: Sequence[SyndicatedItem],
    domain_slices: Mapping[str, tuple[Sequence[SyndicatedItem], bool]],
) -> dict[str, object]:
    return {
        "version": 1,
        "generated_at": _format_utc(generated),
        "timezone": "Asia/Shanghai",
        "snapshot_id": snapshot_id(window_48h),
        "snapshots": {
            "24h": snapshot_id(window_24h),
            "48h": snapshot_id(window_48h),
            "7d": snapshot_id(window_7d),
            "daily": snapshot_id(daily_items),
            "domains": {
                domain_id: snapshot_id(items)
                for domain_id, (items, _truncated) in domain_slices.items()
            },
        },
        "newest_published_at": window_48h[0].published_iso if window_48h else None,
        "counts": {
            "keep_24h": len(window_24h),
            "keep_48h": len(window_48h),
            "keep_7d": len(window_7d),
        },
        "undated_excluded": undated_count,
        "truncated_7d": truncated_7d,
        "next": {
            "48h": subscribe_link("digest-window-48h-json").url(origin),
            "48h_md": subscribe_link("digest-window-48h-md").url(origin),
            "48h_en": subscribe_link("digest-window-48h-en-md").url(origin),
            "daily": subscribe_link("daily-latest-md").url(origin),
            "daily_en": subscribe_link("daily-latest-en-md").url(origin),
            "weekly": subscribe_link("weekly-latest-md").url(origin),
            "weekly_en": subscribe_link("weekly-latest-en-md").url(origin),
            "llms": subscribe_link("meta-llms").url(origin),
        },
        "archives": {
            "daily_md_en": "/archive/daily/{date}.en.md",
            "weekly_md_en": "/archive/weekly/{week}.en.md",
        },
    }


def _upstream_rows(
    views: Sequence[object],
) -> tuple[list[tuple[str, str, str | None]], list[tuple[str, str, str | None]]]:
    company: list[tuple[str, str, str | None]] = []
    individual: list[tuple[str, str, str | None]] = []
    seen: set[str] = set()
    ordered = sorted(views, key=lambda view: view.info.name.casefold())  # type: ignore[attr-defined]
    for view in ordered:
        info = view.info  # type: ignore[attr-defined]
        if not getattr(info, "has_upstream_feed", False) or not info.feed_url:
            continue
        fresh = view.freshness  # type: ignore[attr-defined]
        if fresh is not None and fresh.status == "入口失效":
            continue
        if info.feed_url in seen:
            continue
        seen.add(info.feed_url)
        row = (info.name, info.feed_url, info.homepage_url)
        if info.source_type == "individual":
            individual.append(row)
        else:
            company.append(row)
    return company, individual


def _write_opml(
    out: Path,
    origin: str,
    generated: datetime,
    views: Sequence[object],
) -> None:
    for lang in ("zh", "en"):
        title, groups, notes, owner = _curated_opml_groups(lang, origin)
        _write_text(
            out / "opml" / f"curated-{lang}.opml",
            _render_opml(title, groups, generated, owner_name=owner, notes=notes),
        )
    company, individual = _upstream_rows(views)
    zh_groups = [
        group
        for group in (("公司团队", company), ("个人博客", individual))
        if group[1]
    ]
    en_groups = [
        group
        for group in (("Company teams", company), ("Personal blogs", individual))
        if group[1]
    ]
    _write_text(
        out / "opml" / "sources.opml",
        _render_opml(
            "工程博客聚合 · 上游 RSS",
            zh_groups,
            generated,
            owner_name="工程博客聚合",
        ),
    )
    _write_text(
        out / "opml" / "sources-en.opml",
        _render_opml(
            "Engineering Blogs · Upstream RSS",
            en_groups,
            generated,
            owner_name="Engineering Blogs",
        ),
    )


def _curated_opml_groups(
    lang: str, origin: str
) -> tuple[
    str,
    list[tuple[str, list[tuple[str, str, str | None]]]],
    tuple[str, ...],
    str,
]:
    """精选包只含 8 个互斥主领域 RSS，不混入全局流、领域过滤流或来源类型流。"""
    home = origin + ("/" if lang == "zh" else "/en/")
    rows = []
    for domain in DOMAIN_META:
        label = domain.zh if lang == "zh" else domain.en
        url = origin + f"/feed/rss/{lang}/primary/{domain.id}.xml"
        rows.append((label, url, home))
    if lang == "zh":
        return (
            "工程博客聚合 · 主领域精选",
            [("主领域", rows)],
            (
                "每篇文章只归入一个主领域（词表顺序最靠前的领域）。"
                "不要把这份 OPML 和全局流、领域过滤流或来源类型流一起导入。",
            ),
            "工程博客聚合",
        )
    return (
        "Engineering Blogs · Primary domains",
        [("Primary domains", rows)],
        (
            "Each post appears in exactly one primary domain, the earliest domain in the taxonomy. "
            "Do not import this file together with the global, domain-filter, or source-type feeds.",
        ),
        "Engineering Blogs",
    )


def _render_opml(
    title: str,
    groups: Sequence[tuple[str, Sequence[tuple[str, str, str | None]]]],
    generated: datetime,
    *,
    owner_name: str,
    notes: Sequence[str] = (),
) -> str:
    created = format_datetime(generated, usegmt=True)
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<opml version="2.0">',
        "  <head>",
        f"    <title>{_xml(title)}</title>",
        f"    <dateCreated>{_xml(created)}</dateCreated>",
        f"    <ownerName>{_xml(owner_name)}</ownerName>",
        "  </head>",
        "  <body>",
    ]
    for note in notes:
        lines.append(f'    <outline text="{_xml(note)}" title="{_xml(note)}"/>')
    for heading, rows in groups:
        lines.append(f'    <outline text="{_xml(heading)}" title="{_xml(heading)}">')
        for text, xml_url, html_url in rows:
            attrs = (
                f'type="rss" text="{_xml(text)}" title="{_xml(text)}" '
                f'xmlUrl="{_xml(xml_url)}"'
            )
            if html_url:
                attrs += f' htmlUrl="{_xml(html_url)}"'
            lines.append(f"      <outline {attrs}/>")
        lines.append("    </outline>")
    lines.extend(["  </body>", "</opml>", ""])
    return "\n".join(lines)


def estimate_tokens(num_bytes: int) -> int:
    if num_bytes <= 0:
        return 0
    return max(1, round(num_bytes / TOKEN_BYTES))


def format_bytes(num_bytes: int) -> str:
    if num_bytes >= 1_000_000:
        return f"{num_bytes / 1_000_000:.2f} MB"
    if num_bytes >= 1000:
        return f"{num_bytes / 1000:.1f} KB"
    return f"{num_bytes} B"


def format_tokens_zh(tokens: int) -> str:
    if tokens >= 100_000:
        text = f"{tokens / 10_000:.1f}".rstrip("0").rstrip(".")
        return f"{text} 万 token"
    if tokens >= 1000:
        text = f"{tokens / 1000:.1f}".rstrip("0").rstrip(".")
        return f"{text}k token"
    return f"{tokens} token"


def format_tokens_en(tokens: int) -> str:
    if tokens >= 1000:
        text = f"{tokens / 1000:.1f}".rstrip("0").rstrip(".")
        return f"~{text}k tokens"
    return f"~{tokens} tokens"


def _format_metrics(
    *,
    source_count: int,
    upstream_feed_count: int,
    entries_count: int,
    entries_json_bytes: int,
    window_48h_count: int,
    window_48h_md_bytes: int,
    window_48h_json_bytes: int,
    fresh_json_bytes: int,
) -> dict[str, object]:
    entries_tokens = estimate_tokens(entries_json_bytes)
    md_tokens = estimate_tokens(window_48h_md_bytes)
    json_tokens = estimate_tokens(window_48h_json_bytes)
    return {
        "source_count": source_count,
        "upstream_feed_count": upstream_feed_count,
        "link_count": len(subscribe_links()),
        "domain_count": len(DOMAIN_META),
        "tag_count": len(CANONICAL_TAGS),
        "entries_count": entries_count,
        "entries_json_bytes": entries_json_bytes,
        "entries_json_tokens": entries_tokens,
        "entries_size": format_bytes(entries_json_bytes),
        "entries_tokens_zh": format_tokens_zh(entries_tokens),
        "entries_tokens_en": format_tokens_en(entries_tokens),
        "window_48h_count": window_48h_count,
        "window_48h_md_bytes": window_48h_md_bytes,
        "window_48h_md_tokens": md_tokens,
        "window_48h_md_size": format_bytes(window_48h_md_bytes),
        "window_48h_md_tokens_zh": format_tokens_zh(md_tokens),
        "window_48h_md_tokens_en": format_tokens_en(md_tokens),
        "window_48h_json_bytes": window_48h_json_bytes,
        "window_48h_json_tokens": json_tokens,
        "window_48h_json_size": format_bytes(window_48h_json_bytes),
        "window_48h_json_tokens_zh": format_tokens_zh(json_tokens),
        "window_48h_json_tokens_en": format_tokens_en(json_tokens),
        "fresh_json_bytes": fresh_json_bytes,
        "fresh_size": format_bytes(fresh_json_bytes),
    }


def _live_metrics(out: Path, views: Sequence[object]) -> dict[str, object]:
    def nbytes(relative: str) -> int:
        path = out / relative
        return path.stat().st_size if path.is_file() else 0

    entries_path = out / "data" / "entries.json"
    entries_count = 0
    if entries_path.is_file():
        payload = json.loads(entries_path.read_text(encoding="utf-8"))
        entries_count = len(payload.get("entries", []))
    window_path = out / "digest" / "window" / "48h.json"
    window_count = 0
    if window_path.is_file():
        window_count = int(json.loads(window_path.read_text(encoding="utf-8")).get("count", 0))
    upstream = sum(
        1
        for view in views
        if getattr(view.info, "has_upstream_feed", False)  # type: ignore[attr-defined]
    )
    return _format_metrics(
        source_count=len(views),
        upstream_feed_count=upstream,
        entries_count=entries_count,
        entries_json_bytes=nbytes("data/entries.json"),
        window_48h_count=window_count,
        window_48h_md_bytes=nbytes("digest/window/48h.md"),
        window_48h_json_bytes=nbytes("digest/window/48h.json"),
        fresh_json_bytes=nbytes("digest/fresh.json"),
    )


def subscription_metrics(
    entries: Sequence[object],
    verdicts: Mapping[str, Verdict],
    views: Sequence[object],
    generated_at: str,
    *,
    entries_json_bytes: int,
    entries_count: int,
    origin: str | None = None,
    now: datetime | None = None,
) -> dict[str, object]:
    """给订阅页用的构建期指标。渲染路径与 write_syndication 相同。"""
    generated = _resolve_generated_at(generated_at, now)
    base = normalize_origin(origin)
    items = build_items(entries, verdicts, views, generated_at=generated)
    dated = [item for item in items if item.published_at is not None]
    undated = [item for item in items if item.published_at is None]
    window_24h, _ = select_since(dated, generated_at=generated, hours=24)
    window_48h, truncated_48h = select_since(dated, generated_at=generated, hours=48)
    window_7d, truncated_7d = select_rolling(dated, generated_at=generated)
    window_7d_all, _ = select_since(
        dated, generated_at=generated, hours=FEED_WINDOW_HOURS, cap=None
    )
    domain_slices = {
        domain.id: _cap([item for item in window_7d_all if domain.id in item.domains])
        for domain in DOMAIN_META
    }
    today = generated.astimezone(SHANGHAI).date()
    daily_items = _items_on_day(dated, today)
    json_48, md_48 = _render_document_pair(
        generated,
        window="48h",
        items=window_48h,
        truncated=truncated_48h,
        title_zh="最近 48 小时",
        title_en="Last 48 hours",
        extra={"window_start": _format_utc(generated - timedelta(hours=48))},
    )
    fresh = _fresh_payload(
        base,
        generated,
        window_24h=window_24h,
        window_48h=window_48h,
        window_7d=window_7d,
        truncated_7d=truncated_7d,
        undated_count=len(undated),
        daily_items=daily_items,
        domain_slices=domain_slices,
    )
    upstream = sum(
        1
        for view in views
        if getattr(view.info, "has_upstream_feed", False)  # type: ignore[attr-defined]
    )
    _ = truncated_7d
    return _format_metrics(
        source_count=len(views),
        upstream_feed_count=upstream,
        entries_count=entries_count,
        entries_json_bytes=entries_json_bytes,
        window_48h_count=len(window_48h),
        window_48h_md_bytes=len(md_48.encode("utf-8")),
        window_48h_json_bytes=len(json_48.encode("utf-8")),
        fresh_json_bytes=len(_dump(fresh).encode("utf-8")),
    )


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
