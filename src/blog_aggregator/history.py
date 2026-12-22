"""一次性历史回填：从 feed、sitemap 或归档页发现文章。

sitemap 只提供 URL。`<lastmod>` 不读取、不写进 published_at。
发表时间来自原始 feed 的 published/pubDate，或文章页上的真实日期。
"""

from __future__ import annotations

import re
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from html import unescape
from pathlib import Path
from urllib.parse import urljoin
from xml.etree import ElementTree

import feedparser

from blog_aggregator.backfill import (
    BackfillStats,
    FetchResult,
    PoliteFetcher,
    accept_article,
    canonical_url,
    extract_published_raw,
    extract_title,
    fallback_title,
    known_canonical_urls,
    map_fetch,
    path_year,
)
from blog_aggregator.catalog import Source
from blog_aggregator.dates import struct_to_iso
from blog_aggregator.store import Store

_LOC = re.compile(r"<loc>\s*([^<\s]+)\s*</loc>", re.I)
_HREF = re.compile(r"""href=["']([^"'#]+)""", re.I)
_ANTHROPIC_ENGINEERING = re.compile(
    r'href="/engineering"[^>]*>\s*Engineering\s*</a>',
    re.I,
)
_MAX_URLS = 2000
_MAX_SITEMAP_CHILDREN = 8


@dataclass(frozen=True)
class HistorySpec:
    source_id: str
    sitemaps: tuple[str, ...] = ()
    archives: tuple[str, ...] = ()
    archive_template: str | None = None
    allow: str | None = None
    deny: str | None = None
    use_catalog_feed: bool = True
    extra_feeds: tuple[str, ...] = ()
    article_gate: str | None = None


HISTORY_SPECS: tuple[HistorySpec, ...] = (
    HistorySpec(
        source_id="anthropic-engineering",
        sitemaps=("https://www.anthropic.com/sitemap.xml",),
        allow=r"^https://www\.anthropic\.com/research/[^/]+/?$",
        deny=r"/research/team(?:/|$)",
        use_catalog_feed=False,
        article_gate="anthropic-engineering",
    ),
    HistorySpec(
        source_id="netflix",
        sitemaps=("https://netflixtechblog.com/sitemap/sitemap.xml",),
        allow=r"^https://netflixtechblog\.com/[^/]*-[0-9a-f]{8,}/?$",
        deny=r"/tagged/",
    ),
    HistorySpec(
        source_id="meta",
        sitemaps=(
            "https://engineering.fb.com/sitemap-1.xml",
            "https://engineering.fb.com/sitemap-2.xml",
        ),
        allow=r"^https://engineering\.fb\.com/\d{4}/\d{2}/\d{2}/",
    ),
    HistorySpec(
        source_id="fly-io",
        sitemaps=("https://fly.io/sitemap-landing.xml",),
        allow=r"^https://fly\.io/blog/[^/]+/?$",
        deny=r"/blog/(feed\.xml|rss\.xml)$",
    ),
    HistorySpec(
        source_id="tailscale",
        sitemaps=("https://tailscale.com/sitemap.xml",),
        allow=r"^https://tailscale\.com/blog/[^/]+/?$",
        deny=r"/blog/(category|tag|tags|page|author|topic)(/|$)|/blog/index\.xml$",
    ),
    HistorySpec(
        source_id="planetscale",
        sitemaps=("https://planetscale.com/blog/sitemap.xml",),
        allow=r"^https://planetscale\.com/blog/[^/]+/?$",
        deny=r"/blog/(rss\.xml|sitemap\.xml)$",
    ),
    HistorySpec(
        source_id="cursor",
        sitemaps=("https://cursor.com/sitemap.xml",),
        allow=r"^https://cursor\.com/blog/[^/]+/?$",
        deny=r"/blog/topic/",
    ),
    HistorySpec(
        source_id="langchain",
        sitemaps=("https://www.langchain.com/sitemap.xml",),
        allow=r"^https://(?:www\.)?langchain\.com/blog/[^/]+/?$",
        deny=r"/blog/(tag|tags|category|categories|author|authors|page|topic)(/|$)",
    ),
    HistorySpec(
        source_id="dropbox",
        sitemaps=("https://dropbox.tech/sitemap.xml",),
        allow=(
            r"^https://dropbox\.tech/(infrastructure|machine-learning|security|"
            r"application|mobile|frontend|configurations)/[^/]+/?$"
        ),
    ),
    HistorySpec(
        source_id="canva",
        sitemaps=("https://www.canva.dev/sitemap.xml",),
        allow=(
            r"^https://(?:www\.canva\.dev|engineering\.canva\.com)"
            r"/blog/engineering/[^/]+/?$"
        ),
    ),
    HistorySpec(
        source_id="lyft",
        sitemaps=("https://eng.lyft.com/sitemap/sitemap.xml",),
        allow=r"^https://eng\.lyft\.com/[^/]*-[0-9a-f]{8,}/?$",
        deny=r"/tagged/",
    ),
    HistorySpec(
        source_id="grab",
        sitemaps=(
            "https://engineering.grab.com/sitemap.xml",
            "http://engineering.grab.com/sitemap.xml",
        ),
        allow=r"^https://engineering\.grab\.com/[^/]+/?$",
        deny=r"/(tag|tags|category|author|page|about|feed\.xml)(/|$)",
    ),
    HistorySpec(
        source_id="google-security",
        sitemaps=("https://security.googleblog.com/sitemap.xml",),
        allow=r"^https://security\.googleblog\.com/\d{4}/\d{2}/[^/]+\.html$",
    ),
    HistorySpec(
        source_id="go-blog",
        archives=("https://go.dev/blog/all",),
        allow=r"^https://go\.dev/blog/[a-z0-9][a-z0-9-]*$",
        deny=r"/blog/(all|feed\.atom)$",
    ),
    HistorySpec(
        source_id="armin-ronacher",
        archive_template="https://lucumr.pocoo.org/{year}/",
        allow=r"^https://lucumr\.pocoo\.org/\d{4}/\d{1,2}/\d{1,2}/[^/]+/?$",
    ),
    HistorySpec(
        source_id="alex-kladov",
        archives=("https://matklad.github.io/",),
        allow=r"^https://matklad\.github\.io/\d{4}/\d{2}/\d{2}/[^/]+\.html$",
    ),
    HistorySpec(
        source_id="ken-shirriff",
        sitemaps=(
            "https://www.righto.com/sitemap.xml",
            "http://www.righto.com/sitemap.xml",
        ),
        allow=r"^https://www\.righto\.com/\d{4}/\d{2}/[^/]+\.html$",
    ),
    HistorySpec(
        source_id="instacart",
        sitemaps=("https://tech.instacart.com/sitemap/sitemap.xml",),
        allow=r"^https://tech\.instacart\.com/[^/]*-[0-9a-f]{8,}/?$",
        deny=r"/tagged/",
    ),
    HistorySpec(
        source_id="michael-stapelberg",
        sitemaps=("https://michael.stapelberg.ch/sitemap.xml",),
        allow=r"^https://michael\.stapelberg\.ch/posts/[^/]+/?$",
        deny=r"/posts/(tags|tag|page)(/|$)",
    ),
    HistorySpec(
        source_id="rocksdb",
        archives=("https://rocksdb.org/blog/", "http://rocksdb.org/blog/"),
        allow=r"^https://rocksdb\.org/blog/\d{4}/\d{2}/\d{2}/[^/]+\.html$",
    ),
    HistorySpec(
        source_id="hillel-wayne",
        sitemaps=("https://www.hillelwayne.com/sitemap.xml",),
        allow=r"^https://www\.hillelwayne\.com/post/[^/]+/?$",
    ),
    HistorySpec(
        source_id="kyle-kingsbury",
        archives=("https://aphyr.com/posts", "https://aphyr.com/tags/jepsen"),
        allow=r"^https://aphyr\.com/posts/\d+-[\w-]+$",
    ),
    HistorySpec(
        source_id="lilian-weng",
        sitemaps=("https://lilianweng.github.io/sitemap.xml",),
        allow=r"^https://lilianweng\.github\.io/posts/[^/]+/?$",
    ),
    HistorySpec(
        source_id="chip-huyen",
        sitemaps=("https://huyenchip.com/sitemap.xml",),
        allow=r"^https://huyenchip\.com/.+\.html$",
        deny=r"/(index|about|archive)\.html$",
    ),
    HistorySpec(
        source_id="eugene-yan",
        sitemaps=("https://eugeneyan.com/sitemap.xml",),
        allow=r"^https://eugeneyan\.com/writing/[^/]+/?$",
    ),
    HistorySpec(
        source_id="julia-evans",
        sitemaps=("https://jvns.ca/sitemap.xml",),
        allow=r"^https://jvns\.ca/blog/\d{4}/\d{2}/\d{2}/[^/]+/?$",
    ),
    HistorySpec(source_id="marc-brooker"),
    HistorySpec(
        source_id="phil-eaton",
        sitemaps=("https://notes.eatonphil.com/sitemap.xml",),
        allow=r"^https://notes\.eatonphil\.com/[^/]+\.html$",
    ),
    HistorySpec(
        source_id="trail-of-bits",
        sitemaps=("https://blog.trailofbits.com/sitemap.xml",),
        allow=r"^https://blog\.trailofbits\.com/\d{4}/\d{2}/\d{2}/[^/]+/?$",
    ),
    HistorySpec(
        source_id="google-project-zero",
        sitemaps=("https://googleprojectzero.blogspot.com/sitemap.xml",),
        allow=r"^https://googleprojectzero\.blogspot\.com/\d{4}/\d{2}/[^/]+\.html$",
    ),
    HistorySpec(
        source_id="claude-dev",
        sitemaps=("https://claude.dev/sitemap.xml",),
        allow=r"^https://claude\.dev/blog/[^/]+/?$",
    ),
    HistorySpec(source_id="modal"),
    HistorySpec(source_id="vllm"),
    HistorySpec(
        source_id="thinking-machines",
        archives=("https://thinkingmachines.ai/blog/",),
        allow=r"^https://thinkingmachines\.ai/blog/[^/]+/?$",
        use_catalog_feed=False,
    ),
    HistorySpec(
        source_id="prime-intellect",
        archives=("https://www.primeintellect.ai/blog",),
        allow=r"^https://(?:www\.)?primeintellect\.ai/blog/[^/]+/?$",
        use_catalog_feed=False,
    ),
    HistorySpec(source_id="transformer-circuits"),
    HistorySpec(source_id="apple-ml"),
    HistorySpec(source_id="allen-ai"),
    HistorySpec(source_id="metr"),
    HistorySpec(source_id="duckdb"),
    HistorySpec(source_id="turso"),
    HistorySpec(source_id="temporal"),
    HistorySpec(source_id="astral"),
    HistorySpec(source_id="oxide"),
    HistorySpec(source_id="hamel-husain"),
    HistorySpec(source_id="murat-demirbas"),
    HistorySpec(source_id="qwen"),
    HistorySpec(source_id="google-research"),
    HistorySpec(source_id="mistral"),
    HistorySpec(source_id="sebastian-raschka"),
    HistorySpec(source_id="geoffrey-huntley"),
    HistorySpec(source_id="turbopuffer"),
    HistorySpec(source_id="pingcap"),
    HistorySpec(source_id="cilium"),
    HistorySpec(source_id="honeycomb"),
    HistorySpec(
        source_id="langfuse",
        archives=("https://langfuse.com/blog",),
        allow=r"^https://langfuse\.com/blog/[^/]+/?$",
        use_catalog_feed=False,
    ),
    HistorySpec(
        source_id="anriku",
        sitemaps=("https://anriku.com/sitemap-index.xml",),
        allow=r"^https://anriku\.com/en/patterns/[^/]+/?$",
    ),
)


def parse_source_ids(values: Sequence[str] | None) -> tuple[str, ...] | None:
    if not values:
        return None
    ids: list[str] = []
    for value in values:
        for part in value.split(","):
            text = part.strip()
            if text:
                ids.append(text)
    return tuple(dict.fromkeys(ids))


def sitemap_locs(xml: str) -> tuple[list[str], bool]:
    """只返回 `<loc>`。调用方不得把同文件里的 lastmod 当发表日期。"""
    cleaned = re.sub(r'\sxmlns(?::\w+)?="[^"]+"', "", xml)
    try:
        root = ElementTree.fromstring(cleaned)
    except ElementTree.ParseError:
        return [unescape(item.strip()) for item in _LOC.findall(xml)], False
    is_index = root.tag.lower().endswith("sitemapindex")
    locs = [
        unescape(node.text.strip())
        for node in root.iter()
        if node.tag.lower().endswith("loc") and node.text and node.text.strip()
    ]
    return locs, is_index


def html_links(html: str, base: str) -> list[str]:
    links: list[str] = []
    for href in _HREF.findall(html):
        if href.startswith(("mailto:", "javascript:", "data:")):
            continue
        links.append(urljoin(base, unescape(href)).split("#", 1)[0])
    return links


def feed_published_entries(body: str) -> list[tuple[str, str, str]]:
    """只采用条目自己的 published/pubDate，不用 updated，也不用频道日期。"""
    parsed = feedparser.parse(body)
    rows: list[tuple[str, str, str]] = []
    for item in parsed.entries:
        published = item.get("published")
        link = item.get("link") or ""
        if not published or not link or not item.get("published_parsed"):
            continue
        title = str(item.get("title") or "").strip()
        rows.append((str(link), title, struct_to_iso(item.published_parsed)))
    return rows


def _matches(url: str, allow: re.Pattern[str] | None, deny: re.Pattern[str] | None) -> bool:
    try:
        key = canonical_url(url)
    except ValueError:
        return False
    if deny is not None and deny.search(key):
        return False
    if allow is not None and allow.search(key) is None:
        return False
    return True


def _compile(pattern: str | None) -> re.Pattern[str] | None:
    if pattern is None:
        return None
    return re.compile(pattern)


def article_allowed(spec: HistorySpec, html: str) -> bool:
    if spec.article_gate == "anthropic-engineering":
        return _ANTHROPIC_ENGINEERING.search(html) is not None
    return True


def _archive_pages(spec: HistorySpec, since_year: int, now: datetime) -> tuple[str, ...]:
    pages = list(spec.archives)
    if spec.archive_template:
        last = now.astimezone(timezone.utc).year
        for year in range(since_year, last + 1):
            pages.append(spec.archive_template.format(year=year))
    return tuple(dict.fromkeys(pages))


def backfill_history(
    *,
    db_path: str | Path,
    sources: Sequence[Source],
    since_year: int = 2022,
    source_ids: Sequence[str] | None = None,
    dry_run: bool = False,
    now: datetime | None = None,
    fetcher: Callable[[str], FetchResult] | None = None,
    specs: Sequence[HistorySpec] | None = None,
    concurrency: int = 6,
    progress: Callable[[str], None] | None = None,
) -> BackfillStats:
    if since_year < 1990 or since_year > 2100:
        raise ValueError("since_year 超出可接受范围")
    moment = now or datetime.now(timezone.utc)
    selected = tuple(specs) if specs is not None else HISTORY_SPECS
    if source_ids:
        wanted = set(source_ids)
        selected = tuple(spec for spec in selected if spec.source_id in wanted)
        missing = wanted - {spec.source_id for spec in selected}
        if missing:
            raise ValueError(
                "没有历史回填配置: " + ", ".join(sorted(missing))
            )
    catalog = {source.id: source for source in sources}
    stats = BackfillStats(dry_run=dry_run)
    database = Path(db_path).expanduser()
    if not dry_run and not database.is_file():
        raise ValueError(f"数据库不存在: {database}")
    owned_fetcher = fetcher is None
    getter = fetcher or PoliteFetcher(concurrency=concurrency)
    log = progress or (lambda message: print(message, file=sys.stderr))
    first_seen_at = moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    store: Store | None = None
    if not dry_run:
        store = Store(database)
    try:
        if store is not None:
            known = known_canonical_urls(store)
        elif database.is_file():
            with Store(database) as existing:
                known = known_canonical_urls(existing)
        else:
            known = set()
        for spec in selected:
            before = _counter_view(stats)
            _backfill_spec(
                spec,
                catalog=catalog,
                known=known,
                stats=stats,
                store=store,
                getter=getter,
                since_year=since_year,
                now=moment,
                dry_run=dry_run,
                first_seen_at=first_seen_at,
                concurrency=concurrency,
            )
            added, existing_n, undated, future, before_year, filtered, failed = [
                after - prior
                for after, prior in zip(_counter_view(stats), before, strict=True)
            ]
            log(
                f"{spec.source_id}: +{added} existing={existing_n} "
                f"undated={undated} future={future} before={before_year} "
                f"filtered={filtered} failed={failed}"
            )
    finally:
        if store is not None:
            store.close()
        if owned_fetcher:
            getter.close()
    return stats


def _counter_view(stats: BackfillStats) -> tuple[int, int, int, int, int, int, int]:
    return (
        stats.added,
        stats.skipped_existing,
        stats.skipped_undated,
        stats.skipped_future,
        stats.skipped_before_year,
        stats.skipped_filtered,
        stats.failed,
    )


def _backfill_spec(
    spec: HistorySpec,
    *,
    catalog: dict[str, Source],
    known: set[str],
    stats: BackfillStats,
    store: Store | None,
    getter: Callable[[str], FetchResult],
    since_year: int,
    now: datetime,
    dry_run: bool,
    first_seen_at: str,
    concurrency: int,
) -> None:
    source = catalog.get(spec.source_id)
    if source is None:
        stats.note_error(f"未知 source_id: {spec.source_id}")
        return
    allow = _compile(spec.allow)
    deny = _compile(spec.deny)
    chosen: dict[str, str] = {}
    feed_dates: dict[str, tuple[str, str]] = {}
    feed_urls: list[str] = []
    if spec.use_catalog_feed and source.kind == "feed":
        feed_urls.append(source.url)
    feed_urls.extend(spec.extra_feeds)
    for feed_url in dict.fromkeys(feed_urls):
        result = getter(feed_url)
        if not result.ok:
            stats.note_error(result.error or f"feed 抓取失败 {feed_url}")
            continue
        for link, title, published in feed_published_entries(result.text):
            try:
                key = canonical_url(link)
            except ValueError:
                continue
            feed_dates[key] = (title, published)
            chosen.setdefault(key, link)

    for page in spec.sitemaps:
        _collect_sitemap(
            page,
            getter=getter,
            chosen=chosen,
            allow=allow,
            deny=deny,
            stats=stats,
            depth=0,
        )
    for page in _archive_pages(spec, since_year, now):
        result = getter(page)
        if not result.ok:
            stats.note_error(result.error or f"归档抓取失败 {page}")
            continue
        for link in html_links(result.text, result.final_url or page):
            if _matches(link, allow, deny):
                _remember(link, chosen)

    pending: list[tuple[str, str]] = []
    for key, fetch_url in chosen.items():
        if key in known:
            stats.skipped_existing += 1
            continue
        dated = feed_dates.get(key)
        if dated is not None:
            title, published = dated
            accept_article(
                source_id=spec.source_id,
                stored_url=fetch_url,
                title=title or fallback_title(fetch_url),
                published_raw=published,
                now=now,
                since_year=since_year,
                known=known,
                stats=stats,
                store=store,
                dry_run=dry_run,
                first_seen_at=first_seen_at,
            )
            continue
        year = path_year(fetch_url)
        if year is not None and year < since_year:
            stats.skipped_before_year += 1
            continue
        pending.append((key, fetch_url))

    if len(pending) > _MAX_URLS:
        overflow = len(pending) - _MAX_URLS
        stats.note_error(f"{spec.source_id} 发现 URL 超过 {_MAX_URLS}，余下 {overflow} 条未抓")
        pending = pending[:_MAX_URLS]

    chunk_size = max(4, concurrency)
    index = 0
    while index < len(pending):
        chunk = pending[index : index + chunk_size]
        fetched = map_fetch(
            (url for _key, url in chunk),
            getter,
            concurrency=concurrency,
        )
        forbidden = 0
        for (_key, fetch_url), result in zip(chunk, fetched, strict=True):
            if not result.ok:
                stats.note_error(result.error or f"文章抓取失败 {fetch_url}")
                if result.status in {401, 403}:
                    forbidden += 1
                continue
            final_url = result.final_url or fetch_url
            try:
                final_key = canonical_url(final_url)
            except ValueError:
                stats.note_error(f"无法规范化 {final_url}")
                continue
            if final_key in known:
                stats.skipped_existing += 1
                continue
            if not article_allowed(spec, result.text):
                stats.skipped_filtered += 1
                continue
            title = extract_title(result.text) or fallback_title(final_url)
            accept_article(
                source_id=spec.source_id,
                stored_url=final_url,
                title=title,
                published_raw=extract_published_raw(result.text),
                now=now,
                since_year=since_year,
                known=known,
                stats=stats,
                store=store,
                dry_run=dry_run,
                first_seen_at=first_seen_at,
            )
        index += len(chunk)
        if forbidden == len(chunk):
            remaining = len(pending) - index
            if remaining:
                stats.failed += remaining
                if len(stats.errors) < 40:
                    stats.errors.append(
                        f"{spec.source_id} 连续 403，余下 {remaining} 条未抓"
                    )
            break


def _remember(url: str, chosen: dict[str, str]) -> None:
    try:
        key = canonical_url(url)
    except ValueError:
        return
    current = chosen.get(key)
    if current is None or (current.startswith("http://") and url.startswith("https://")):
        chosen[key] = url


def _collect_sitemap(
    url: str,
    *,
    getter: Callable[[str], FetchResult],
    chosen: dict[str, str],
    allow: re.Pattern[str] | None,
    deny: re.Pattern[str] | None,
    stats: BackfillStats,
    depth: int,
) -> None:
    result = getter(url)
    if not result.ok:
        stats.note_error(result.error or f"sitemap 抓取失败 {url}")
        return
    locs, is_index = sitemap_locs(result.text)
    if is_index:
        if depth >= 1:
            return
        children = locs[:_MAX_SITEMAP_CHILDREN]
        if len(locs) > _MAX_SITEMAP_CHILDREN:
            stats.note_error(
                f"{url} 是大型 sitemap index（{len(locs)}），只展开前 {_MAX_SITEMAP_CHILDREN} 个"
            )
        for child in children:
            _collect_sitemap(
                child,
                getter=getter,
                chosen=chosen,
                allow=allow,
                deny=deny,
                stats=stats,
                depth=depth + 1,
            )
        return
    for loc in locs:
        if _matches(loc, allow, deny):
            _remember(loc, chosen)
