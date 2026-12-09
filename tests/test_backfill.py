"""历史回填：URL 规范化、真实日期、精选清单，以及订阅流不被旧文污染。"""

import hashlib
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from blog_aggregator.backfill import (
    BackfillStats,
    FetchResult,
    accept_article,
    backfill_urls,
    canonical_url,
    classify_published,
    extract_published_raw,
    extract_title,
    load_curated,
)
from blog_aggregator.catalog import SOURCES, Source
from blog_aggregator.cli import main
from blog_aggregator.history import (
    HISTORY_SPECS,
    HistorySpec,
    backfill_history,
    feed_published_entries,
    sitemap_locs,
)
from blog_aggregator.judge import order_judge_candidates
from blog_aggregator.models import Entry
from blog_aggregator.site import EntryRecord, SourceInfo, SourceView
from blog_aggregator.store import Store
from blog_aggregator.syndication import (
    FEED_MIN,
    write_syndication,
)
from blog_aggregator.verdicts import Verdict
from test_catalog_import import ADDED_SOURCE_IDS, HISTORY_IMPORTED_IDS

ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 9, tzinfo=timezone.utc)
ICONS = ROOT / "src" / "blog_aggregator" / "assets" / "icons"
ANTHROPIC_CLASSICS = (
    "https://www.anthropic.com/research/building-effective-agents",
    "https://www.anthropic.com/research/claude-code-best-practices",
    "https://www.anthropic.com/research/swe-bench-sonnet",
    "https://www.anthropic.com/research/multi-agent-research-system",
)


class FakeFetcher:
    def __init__(self, pages: dict[str, tuple[int, str]]) -> None:
        self.pages = pages
        self.calls: list[str] = []

    def __call__(self, url: str) -> FetchResult:
        self.calls.append(url)
        status, body = self.pages.get(url, (404, ""))
        if status >= 400:
            return FetchResult(url, url, status, body, f"HTTP {status} {url}")
        return FetchResult(url, url, status, body, None)


def _source(source_id: str, *, judge: bool = True, url: str = "https://example.com/feed") -> Source:
    return Source(
        id=source_id,
        name=source_id,
        kind="feed",
        url=url,
        link_base="https://example.com/",
        judge_backfill=judge,
        source_type="company",
    )


def test_canonical_url_strips_tracking_slash_and_scheme():
    dirty = "https://netflixtechblog.com/the-simian-army/?source=rss----2615bd06b42e---4"
    assert canonical_url(dirty) == "https://netflixtechblog.com/the-simian-army"
    assert canonical_url("http://Example.com/a/") == canonical_url("https://example.com/a")
    assert canonical_url("https://example.com/a?b=1&utm_source=rss&a=2") == (
        "https://example.com/a?a=2&b=1"
    )
    assert canonical_url("https://example.com/a#section") == "https://example.com/a"
    assert canonical_url("https://example.com//posts//one/") == "https://example.com/posts/one"


def test_extract_published_ignores_lastmod_and_date_modified():
    assert extract_published_raw("<lastmod>2026-12-01</lastmod>") is None
    html = """
    <script type="application/ld+json">
    {"@type":"Article","dateModified":"2026-12-01","datePublished":"2022-05-04T00:00:00Z"}
    </script>
    """
    assert extract_published_raw(html) == "2022-05-04T00:00:00Z"
    status, iso = classify_published("2022-05-04T00:00:00Z", now=NOW)
    assert status == "ok"
    assert iso == "2022-05-04T00:00:00Z"
    future, _future_iso = classify_published("2027-01-01T00:00:00Z", now=NOW)
    assert future == "future"
    missing, _missing_iso = classify_published(None, now=NOW)
    assert missing == "undated"


def test_extract_published_reads_meta_time_and_visible_dates():
    meta = '<meta property="article:published_time" content="2023-03-08T12:00:00Z">'
    assert classify_published(extract_published_raw(meta), now=NOW)[1] == (
        "2023-03-08T12:00:00Z"
    )
    timed = '<time datetime="2024-01-02">January 2, 2024</time>'
    assert classify_published(extract_published_raw(timed), now=NOW)[1] == (
        "2024-01-02T00:00:00Z"
    )
    go_blog = '<p class="author">Ada Lovelace<br>4 November 2023</p>'
    assert classify_published(extract_published_raw(go_blog), now=NOW)[1] == (
        "2023-11-04T00:00:00Z"
    )
    rocks = '<p class="post-meta">Posted August 24, 2023</p>'
    assert classify_published(extract_published_raw(rocks), now=NOW)[1] == (
        "2023-08-24T00:00:00Z"
    )
    chinese = '<p class="post-meta">发布于 2018年8月7日</p>'
    assert classify_published(extract_published_raw(chinese), now=NOW)[1] == (
        "2018-08-07T00:00:00Z"
    )
    assert extract_title('<meta property="og:title" content="Building effective agents">') == (
        "Building effective agents"
    )
    openai = """
    <script>{"publicationDateText":"November 30, 2022","pageTitle":"Introducing ChatGPT"}</script>
    <a href="/other"><time datetime="2024-03-13T07:00:00Z">Mar 13, 2024</time></a>
    """
    assert classify_published(extract_published_raw(openai), now=NOW)[1] == (
        "2022-11-30T00:00:00Z"
    )
    fowler = "<p class = 'date'>25 March 2014</p><p><i>19 March 2014: revision</i></p>"
    assert classify_published(extract_published_raw(fowler), now=NOW)[1] == (
        "2014-03-25T00:00:00Z"
    )
    simon = '<p class="mobile-date">12th September 2022</p>'
    assert classify_published(extract_published_raw(simon), now=NOW)[1] == (
        "2022-09-12T00:00:00Z"
    )
    brendan = '<h2>CPU Utilization is Wrong</h2><p class="meta">09 May 2017</p>'
    assert classify_published(extract_published_raw(brendan), now=NOW)[1] == (
        "2017-05-09T00:00:00Z"
    )
    discord = """
    <script type="application/ld+json">
    {"@type":"Article","datePublished":"Jan 21, 2026","dateCreated":"Aug 23, 2021"}
    </script>
    <div class="article_author"><div>Stanislav</div><div>January 13, 2017</div></div>
    """
    assert classify_published(extract_published_raw(discord), now=NOW)[1] == (
        "2017-01-13T00:00:00Z"
    )
    uber = (
        '<title>Designing Schemaless</title>'
        '&quot;publishedAt&quot;:&quot;2016-01-12T01:28:29Z&quot;'
    )
    assert classify_published(extract_published_raw(uber), now=NOW)[1] == (
        "2016-01-12T01:28:29Z"
    )
    listing = """
    <div class="t-label-2-rg date-color">December 8, 2026</div>
    <script type="application/ld+json">
    {"@type":"Article","datePublished":"2026-07-22T12:00:00.000Z","description":"line
break"}
    </script>
    """
    assert classify_published(extract_published_raw(listing), now=NOW)[1] == (
        "2026-07-22T12:00:00Z"
    )
    comment = (
        '<div class="date-outer"><p>The die photo is from 1994.</p></div>'
        '<dt class="comment-author">Anonymous</dt>'
        '<span class="comment-timestamp"><a>September 28, 2024 at 2:41 PM</a></span>'
    )
    assert extract_published_raw(comment) is None
    long_card = (
        '<div class="post-date">' + ("word " * 40) + "January 1, 2019</div>"
        '<meta name="publishDate" content="2020-01-02T00:00:00Z"/>'
    )
    assert classify_published(extract_published_raw(long_card), now=NOW)[1] == (
        "2020-01-02T00:00:00Z"
    )
    project_zero = (
        '<div class="post-meta"><a class="post-date">2025-Dec-12</a>'
        '<span class="post-author">Benoit Sevens</span></div>'
    )
    assert classify_published(extract_published_raw(project_zero), now=NOW)[1] == (
        "2025-12-12T00:00:00Z"
    )
    stapelberg = (
        '<div class="ms_meta"><div id="ms_date">published 2024-12-21</div></div>'
    )
    assert classify_published(extract_published_raw(stapelberg), now=NOW)[1] == (
        "2024-12-21T00:00:00Z"
    )
    meituan = (
        '<span class="vp-post-date"><svg viewBox="0 0 10 10">'
        + ("<path d=\"" + ("M1 " * 400) + "\"/>")
        + "</svg> 2017-04-21</span>"
    )
    assert classify_published(extract_published_raw(meituan), now=NOW)[1] == (
        "2017-04-21T00:00:00Z"
    )
    dropbox = '<meta name="publishDate" content="2019-10-02 06:00:58.000-0700"/>'
    assert classify_published(extract_published_raw(dropbox), now=NOW)[1] == (
        "2019-10-02T13:00:58Z"
    )


def test_sitemap_locs_ignore_lastmod():
    xml = """<?xml version="1.0"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
      <url><loc>https://example.com/posts/kept</loc><lastmod>2026-12-01</lastmod></url>
    </urlset>
    """
    locs, is_index = sitemap_locs(xml)
    assert is_index is False
    assert locs == ["https://example.com/posts/kept"]
    assert "2026-12-01" not in locs[0]


def test_feed_published_entries_skip_channel_and_updated_only():
    body = """<?xml version="1.0"?>
    <rss version="2.0"><channel>
      <title>Example</title>
      <pubDate>Wed, 09 Dec 2026 00:00:00 GMT</pubDate>
      <item>
        <title>From feed</title>
        <link>https://example.com/posts/from-feed?source=rss</link>
        <pubDate>Fri, 02 Feb 2024 00:00:00 GMT</pubDate>
      </item>
      <item>
        <title>Updated only</title>
        <link>https://example.com/posts/updated-only</link>
      </item>
    </channel></rss>
    """
    rows = feed_published_entries(body)
    assert [row[0] for row in rows] == ["https://example.com/posts/from-feed?source=rss"]
    assert rows[0][2].startswith("2024-02-02")


def test_backfill_urls_writes_real_dates_and_dedupes(tmp_path):
    manifest = tmp_path / "curated.toml"
    manifest.write_text(
        """
[[sources]]
source_id = "demo"

[[sources.entries]]
url = "https://example.com/posts/kept?utm_source=newsletter"

[[sources.entries]]
url = "https://example.com/posts/blank"

[[sources.entries]]
url = "https://example.com/posts/future"
title = "Future"
published_at = "2027-01-01"

[[sources.entries]]
url = "https://example.com/posts/kept"
""",
        encoding="utf-8",
    )
    pages = {
        "https://example.com/posts/kept?utm_source=newsletter": (
            200,
            """
            <html><head>
            <meta property="og:title" content="Kept classic">
            <script type="application/ld+json">
            {"@type":"Article","dateModified":"2026-12-01","datePublished":"2023-05-02"}
            </script>
            <lastmod>2026-12-01</lastmod>
            </head></html>
            """,
        ),
        "https://example.com/posts/blank": (200, "<html><lastmod>2026-01-01</lastmod></html>"),
        "https://example.com/posts/future": (
            200,
            '<meta property="article:published_time" content="2020-01-01T00:00:00Z">',
        ),
        "https://example.com/posts/kept": (
            200,
            '<meta property="article:published_time" content="2023-05-02T00:00:00Z">',
        ),
    }
    fetcher = FakeFetcher(pages)
    db = tmp_path / "entries.db"
    with Store(db) as store:
        store.insert_historical_entry(
            url="https://example.com/already?source=rss----2615bd06b42e---4",
            title="Already",
            published_at="2022-01-01T00:00:00Z",
            source_id="demo",
            first_seen_at="2026-01-01T00:00:00Z",
        )
    extra = manifest.read_text(encoding="utf-8") + (
        '[[sources]]\nsource_id = "demo"\n[[sources.entries]]\n'
        'url = "http://example.com/already/"\n'
    )
    manifest.write_text(extra, encoding="utf-8")
    stats = backfill_urls(
        db_path=db,
        manifest=manifest,
        sources=(_source("demo"),),
        now=NOW,
        fetcher=fetcher,
    )
    assert stats.added == 1
    assert stats.skipped_undated == 1
    assert stats.skipped_future == 1
    assert stats.skipped_existing == 2
    assert stats.by_year == {"2023": 1}
    with Store(db) as store:
        rows = {row["url"]: row for row in store.entries()}
    stored = rows["https://example.com/posts/kept"]
    assert stored["published_at"] == "2023-05-02T00:00:00Z"
    assert stored["title"] == "Kept classic"
    assert stored["backfill"] == 1
    assert stored["filter_reason"] is None
    assert "2026" not in stored["published_at"]
    already = rows["https://example.com/already?source=rss----2615bd06b42e---4"]
    assert already["title"] == "Already"
    assert already["first_seen_at"] == "2026-01-01T00:00:00Z"
    assert "http://example.com/already/" not in fetcher.calls

    again = backfill_urls(
        db_path=db,
        manifest=manifest,
        sources=(_source("demo"),),
        dry_run=True,
        now=NOW,
        fetcher=fetcher,
    )
    assert again.added == 0
    assert again.dry_run is True
    with Store(db) as store:
        assert len(store.entries()) == 2


def test_backfill_history_rejects_lastmod_and_keeps_judgeable_dates(tmp_path):
    feed = """<?xml version="1.0"?>
    <rss version="2.0"><channel>
      <pubDate>Wed, 09 Dec 2026 00:00:00 GMT</pubDate>
      <item>
        <title>From feed</title>
        <link>https://example.com/posts/from-feed?source=rss</link>
        <pubDate>Fri, 02 Feb 2024 00:00:00 GMT</pubDate>
      </item>
    </channel></rss>
    """
    sitemap = """<?xml version="1.0"?>
    <urlset>
      <url><loc>https://example.com/posts/kept</loc><lastmod>2026-12-01</lastmod></url>
      <url><loc>https://example.com/posts/blank</loc><lastmod>2026-06-01</lastmod></url>
      <url><loc>https://example.com/posts/future</loc><lastmod>2020-01-01</lastmod></url>
      <url><loc>https://example.com/blog/2019/ancient</loc><lastmod>2019-01-01</lastmod></url>
      <url><loc>https://example.com/about</loc><lastmod>2024-01-01</lastmod></url>
    </urlset>
    """
    pages = {
        "https://example.com/feed": (200, feed),
        "https://example.com/sitemap.xml": (200, sitemap),
        "https://example.com/posts/kept": (
            200,
            """
            <html><head><title>Kept</title>
            <script type="application/ld+json">
            {"@type":"BlogPosting","dateModified":"2026-12-01T00:00:00Z",
             "datePublished":"2023-05-02T00:00:00Z"}
            </script></head></html>
            """,
        ),
        "https://example.com/posts/blank": (
            200,
            "<html><lastmod>2026-01-01</lastmod><updated>2026-12-01</updated></html>",
        ),
        "https://example.com/posts/future": (
            200,
            '<meta property="article:published_time" content="2027-04-01T00:00:00Z">',
        ),
        "https://example.com/blog/2019/ancient": (
            200,
            '<meta property="article:published_time" content="2019-01-01T00:00:00Z">',
        ),
    }
    fetcher = FakeFetcher(pages)
    spec = HistorySpec(
        source_id="demo",
        sitemaps=("https://example.com/sitemap.xml",),
        allow=r"^https://example\.com/(posts/[^/]+|blog/2019/ancient|about)$",
        deny=r"/about$",
    )
    db = tmp_path / "entries.db"
    Store(db).close()
    stats = backfill_history(
        db_path=db,
        sources=(_source("demo"),),
        since_year=2022,
        now=NOW,
        fetcher=fetcher,
        specs=(spec,),
        concurrency=2,
        progress=lambda _message: None,
    )
    assert stats.added == 2
    assert stats.skipped_undated == 1
    assert stats.skipped_future == 1
    assert stats.skipped_before_year == 1
    assert stats.by_year == {"2023": 1, "2024": 1}
    assert "https://example.com/blog/2019/ancient" not in fetcher.calls
    with Store(db) as store:
        rows = list(store.entries())
        assert {row["published_at"][:4] for row in rows} == {"2023", "2024"}
        assert all(row["backfill"] == 1 for row in rows)
        assert all(row["filter_reason"] is None for row in rows)
        queued = order_judge_candidates(
            store.judge_candidates((_source("demo", judge=True),))
        )
    assert [row["published_at"][:4] for row in queued] == ["2024", "2023"]
    hidden = Store(db)
    try:
        assert hidden.judge_candidates((_source("demo", judge=False),)) == []
    finally:
        hidden.close()


def test_anthropic_history_keeps_only_engineering_category(tmp_path):
    sitemap = """<urlset>
      <url><loc>https://www.anthropic.com/research/building-effective-agents</loc>
           <lastmod>2026-10-09</lastmod></url>
      <url><loc>https://www.anthropic.com/research/sleeper-agents</loc>
           <lastmod>2026-01-01</lastmod></url>
    </urlset>"""
    engineering = (
        '<a href="/engineering">Engineering</a>'
        '<script type="application/ld+json">'
        '{"@type":"Article","datePublished":"2024-12-19T00:00:00Z",'
        '"dateModified":"2026-10-09T00:00:00Z","headline":"Building effective agents"}'
        "</script>"
    )
    alignment = (
        '<script type="application/ld+json">'
        '{"@type":"Article","datePublished":"2024-01-14T00:00:00Z"}'
        "</script>"
    )
    fetcher = FakeFetcher(
        {
            "https://www.anthropic.com/sitemap.xml": (200, sitemap),
            "https://www.anthropic.com/research/building-effective-agents": (200, engineering),
            "https://www.anthropic.com/research/sleeper-agents": (200, alignment),
        }
    )
    spec = next(item for item in HISTORY_SPECS if item.source_id == "anthropic-engineering")
    db = tmp_path / "entries.db"
    Store(db).close()
    stats = backfill_history(
        db_path=db,
        sources=(_source("anthropic-engineering", url="https://www.anthropic.com/engineering"),),
        since_year=2022,
        now=NOW,
        fetcher=fetcher,
        specs=(spec,),
        concurrency=1,
        progress=lambda _message: None,
    )
    assert stats.added == 1
    assert stats.skipped_filtered == 1
    with Store(db) as store:
        row = store.entries()[0]
    assert row["url"].endswith("/building-effective-agents")
    assert row["published_at"] == "2024-12-19T00:00:00Z"
    assert row["title"] == "Building effective agents"


def test_historical_rows_do_not_pollute_syndication_and_stay_behind_new_posts(tmp_path):
    db = tmp_path / "entries.db"
    source = _source("demo")
    generated = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
    with Store(db) as store:
        accept_article(
            source_id="demo",
            stored_url="https://example.com/classic-2022",
            title="Classic 2022",
            published_raw="2022-06-01",
            now=NOW,
            since_year=None,
            known=set(),
            stats=BackfillStats(),
            store=store,
            dry_run=False,
            first_seen_at="2026-12-09T00:00:00Z",
        )
        for year, url in (
            (2023, "https://example.com/classic-2023"),
            (2024, "https://example.com/classic-2024"),
        ):
            store.insert_historical_entry(
                url=url,
                title=f"Classic {year}",
                published_at=f"{year}-03-01T00:00:00Z",
                source_id="demo",
                first_seen_at="2026-12-09T00:00:00Z",
            )
        fresh_urls = []
        for index in range(FEED_MIN):
            moment = generated - timedelta(hours=1, minutes=index)
            url = f"https://example.com/fresh-{index}"
            fresh_urls.append(url)
            store.save_source_result(
                "demo",
                [
                    Entry(
                        title=f"Fresh {index}",
                        url=url,
                        published_at=moment.strftime("%Y-%m-%dT%H:%M:%SZ"),
                        source="Demo",
                    )
                ],
                fetched_at="2026-12-08T12:00:00Z",
            )
        rows = store.entries()
        queued = order_judge_candidates(store.judge_candidates((source,)))
        records = [EntryRecord.from_row(row) for row in rows]
    assert queued[0]["url"] == fresh_urls[0]
    assert queued[-1]["url"] == "https://example.com/classic-2022"
    historical = {
        "https://example.com/classic-2022",
        "https://example.com/classic-2023",
        "https://example.com/classic-2024",
    }
    assert historical <= {row["url"] for row in queued}
    fresh = next(row for row in rows if row["url"] == fresh_urls[0])
    assert fresh["backfill"] == 0
    verdicts = {
        record.url: Verdict(url=record.url, verdict="keep", reason="保留", topics=())
        for record in records
    }
    view = SourceView(
        info=SourceInfo(
            id="demo",
            name="Demo",
            feed_url="https://example.com/feed",
            homepage_url="https://example.com/",
            source_type="company",
        ),
        page_name="demo.html",
        entries=tuple(records),
        visible_entries=tuple(records),
        filtered_entries=(),
        latest_published_at=records[-1].published_at,
        last_ok_at=None,
        last_error=None,
        last_error_at=None,
    )
    out = tmp_path / "site"
    write_syndication(
        out,
        entries=records,
        verdicts=verdicts,
        views=(view,),
        generated_at="2026-12-08T12:00:00Z",
    )
    written = "\n".join(
        path.read_text(encoding="utf-8") for path in out.rglob("*") if path.is_file()
    )
    for url in historical:
        assert url not in written
    fresh_doc = json.loads(
        (out / "digest" / "window" / "24h.json").read_text(encoding="utf-8")
    )
    assert fresh_urls[0] in json.dumps(fresh_doc)
    assert not (out / "archive" / "daily" / "2023-03-01.json").exists()
    assert not (out / "archive" / "weekly" / "2022-W01.json").exists()


def test_catalog_curated_manifest_and_icons():
    by_id = {source.id: source for source in SOURCES}
    history_ids = {spec.source_id for spec in HISTORY_SPECS}
    expected = {
        "anthropic-engineering",
        "netflix",
        "meta",
        "fly-io",
        "tailscale",
        "planetscale",
        "cursor",
        "langchain",
        "dropbox",
        "canva",
        "lyft",
        "grab",
        "google-security",
        "go-blog",
        "armin-ronacher",
        "alex-kladov",
        "ken-shirriff",
        "instacart",
        "michael-stapelberg",
        "rocksdb",
        "hillel-wayne",
        "kyle-kingsbury",
        *ADDED_SOURCE_IDS,
    }
    assert history_ids == expected
    for source_id in expected:
        assert by_id[source_id].judge_backfill is True
    for source_id in HISTORY_IMPORTED_IDS:
        assert by_id[source_id].judge_backfill is True

    curated = load_curated(ROOT / "curated.toml")
    assert 40 <= len(curated) <= 80
    assert {item.source_id for item in curated} <= set(by_id)
    assert all(by_id[item.source_id].judge_backfill for item in curated)
    curated_urls = {canonical_url(item.url) for item in curated}
    assert len(curated_urls) == len(curated)
    for url in ANTHROPIC_CLASSICS:
        assert canonical_url(url) in curated_urls

    hashes: set[str] = set()
    for source_id in ADDED_SOURCE_IDS:
        data = (ICONS / f"{source_id}.png").read_bytes()
        assert data.startswith(b"\x89PNG\r\n\x1a\n")
        assert data[12:16] == b"IHDR"
        assert int.from_bytes(data[16:20], "big") == 32
        assert int.from_bytes(data[20:24], "big") == 32
        hashes.add(hashlib.sha256(data).hexdigest())
    assert len(hashes) == len(ADDED_SOURCE_IDS)

    workflow = (ROOT / ".github" / "workflows" / "publish.yml").read_text(encoding="utf-8")
    assert "backfill-history" not in workflow
    assert "backfill-urls" not in workflow


def test_backfill_cli_rejects_unknown_sources_and_reports_fetch_failures(tmp_path):
    missing = tmp_path / "missing.db"
    manifest = tmp_path / "curated.toml"
    manifest.write_text(
        '[[sources]]\nsource_id = "nope"\n[[sources.entries]]\nurl = "https://example.com/a"\n',
        encoding="utf-8",
    )
    assert main(["backfill-urls", "--db", str(missing), "--manifest", str(manifest)]) == 2
    assert main(["backfill-history", "--db", str(missing), "--sources", "not-a-source"]) == 2

    db = tmp_path / "entries.db"
    Store(db).close()
    local = tmp_path / "ok.toml"
    local.write_text(
        """
[[sources]]
source_id = "netflix"

[[sources.entries]]
url = "http://127.0.0.1:1/classic"
""",
        encoding="utf-8",
    )
    assert (
        main(
            [
                "backfill-urls",
                "--db",
                str(db),
                "--manifest",
                str(local),
                "--dry-run",
                "--concurrency",
                "1",
            ]
        )
        == 0
    )
