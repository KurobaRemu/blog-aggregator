import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

import httpx
from blog_aggregator import cli
from blog_aggregator.catalog import (
    SOURCES,
    Source,
    load_sources,
    save_sources,
)
from blog_aggregator.collect import CollectReport, run_collect
from blog_aggregator.models import Entry
from blog_aggregator.site import (
    EntryRecord,
    build_site,
    compute_freshness_metrics,
)
from blog_aggregator.source_import import (
    ImportReport,
    OpmlFeed,
    ProbeResult,
    import_opml,
    normalize_feed_url,
    parse_opml,
    prepare_candidates,
    probe_feed,
)
from blog_aggregator.store import Store

FIXTURES = Path(__file__).parent / "fixtures"
ROOT = Path(__file__).resolve().parents[1]
UTC = timezone.utc
NOW = datetime(2026, 12, 6, 12, 0, tzinfo=UTC)
FIRST = "2026-12-06T00:00:00Z"
SECOND = "2026-12-07T00:00:00Z"

EXPECTED_IDS = [
    "netflix",
    "meta",
    "airbnb",
    "pinterest",
    "databricks",
    "discord",
    "cloudflare",
    "slack",
    "lyft",
    "dropbox",
    "google-cloud",
    "aws-architecture",
    "aws-database",
    "all-things-distributed",
    "stripe",
    "shopify",
    "aliyun-mysql-monthly",
    "meituan",
    "uber",
    "linkedin",
    "volcengine",
    "oceanbase",
    "jdcloud",
    "baidu-cloud",
    "mimo",
]

# 手工追加的第一批扩源。OPML 导入段仍夹在原始 25 源和这一段之间。
CURATED_IDS = [
    "openai-engineering",
    "anthropic-engineering",
    "google-deepmind",
    "huggingface",
    "langchain",
    "cursor",
    "vercel",
    "fly-io",
    "clickhouse",
    "tigerbeetle",
    "supabase",
    "planetscale",
]

# 第二批公司工程源、第三批 HN 2025 个人源。三段手工追加都接在 OPML 导入之后。
BATCH2_IDS = [
    "datadog-engineering",
    "yelp",
    "amazon-science",
    "nvidia-developer",
    "teleport",
    "adyen",
    "myntra",
    "etsy",
    "google-security",
    "walmart-global-tech",
    "booking",
    "wix",
    "mercado-libre",
    "mozilla-hacks",
    "microsoft-data-science",
    "go-blog",
    "latacora",
]
BATCH3_IDS = [
    "simon-willison",
    "jeff-geerling",
    "salvatore-sanfilippo",
    "maurycy",
    "mitchell-hashimoto",
    "ken-shirriff",
    "armin-ronacher",
    "dan-abramov",
    "tim-sh",
    "john-d-cook",
    "giles-thomas",
    "alex-kladov",
    "matt-godbolt",
    "micah-lee",
    "chris-kqr",
    "hillel-wayne",
    "jayden-milne",
    "max-woolf",
    "doug-brown",
    "arvin-shivram",
    "fabien-sanglard",
    "cameron-kaiser",
    "bogdan-ionescu",
    "stefano-marinelli",
    "max-bernstein",
    "pixelmelt",
    "daniel-hooper",
    "simon-tatham",
    "michael-stapelberg",
    "miguel-grinberg",
    "matthew-garrett",
    "j-b-crawford",
]
# 国内本机 TLS 不稳定，交给美区 Actions 抓取。
EXTRA_IDS = ["tailscale", "neon"]
HAND_IDS = [*CURATED_IDS, *BATCH2_IDS, *BATCH3_IDS, *EXTRA_IDS]
# 历史回填把这些已导入源放进 judge 队列。它们仍留在 OPML 段。
HISTORY_IMPORTED_IDS = [
    "brendan-gregg",
    "canva",
    "eli-bendersky",
    "grab",
    "instacart",
    "kyle-kingsbury",
    "martin-fowler",
    "rocksdb",
]
ADDED_SOURCE_IDS = [
    "lilian-weng",
    "chip-huyen",
    "eugene-yan",
    "julia-evans",
    "marc-brooker",
    "phil-eaton",
    "trail-of-bits",
    "google-project-zero",
    "claude-dev",
    "modal",
    "vllm",
    "thinking-machines",
    "prime-intellect",
    "transformer-circuits",
    "apple-ml",
    "allen-ai",
    "metr",
    "duckdb",
    "turso",
    "temporal",
    "astral",
    "oxide",
    "hamel-husain",
    "murat-demirbas",
    "qwen",
    "google-research",
    "mistral",
    "sebastian-raschka",
    "geoffrey-huntley",
    "turbopuffer",
    "pingcap",
    "cilium",
    "honeycomb",
    "langfuse",
    "anriku",
]
# Medium / FeedBurner 是托管平台，多本博客共用主机，按路径区分。
SHARED_PLATFORM_HOSTS = {"medium.com", "feeds.feedburner.com"}


def entry_record(
    title: str,
    published_at: str,
    *,
    source_id: str = "demo",
) -> EntryRecord:
    slug = title.casefold().replace(" ", "-")
    return EntryRecord(
        url=f"https://example.com/{source_id}/{slug}",
        title=title,
        published_at=published_at,
        source_id=source_id,
        first_seen_at=FIRST,
        backfill=False,
        summary=None,
        categories=(),
        filter_reason=None,
    )


def run_row(
    run_id: int,
    ok: bool,
    *,
    fetched_at: str = FIRST,
    fetched_count: int = 1,
) -> dict:
    return {
        "id": run_id,
        "source_id": "demo",
        "fetched_at": fetched_at,
        "ok": 1 if ok else 0,
        "error": None if ok else "HTTP 500",
        "added_count": 0,
        "fetched_count": fetched_count,
    }


def iso(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _catalog_host(url: str) -> str:
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def test_sources_toml_migrates_all_verified_sources():
    path = ROOT / "sources.toml"
    sources = load_sources(path)
    verified = sources[: len(EXPECTED_IDS)]
    added = sources[-len(ADDED_SOURCE_IDS) :]
    hand = sources[-(len(HAND_IDS) + len(ADDED_SOURCE_IDS)) : -len(ADDED_SOURCE_IDS)]
    curated = hand[: len(CURATED_IDS)]
    batch2 = hand[len(CURATED_IDS) : len(CURATED_IDS) + len(BATCH2_IDS)]
    batch3 = hand[
        len(CURATED_IDS) + len(BATCH2_IDS) : -len(EXTRA_IDS)
    ]
    extra = hand[-len(EXTRA_IDS) :]
    imported = sources[len(EXPECTED_IDS) : -(len(HAND_IDS) + len(ADDED_SOURCE_IDS))]

    assert sources == SOURCES
    assert len(sources) == 335 + len(ADDED_SOURCE_IDS)
    assert [source.id for source in added] == ADDED_SOURCE_IDS
    added_by_id = {source.id: source for source in added}
    assert added_by_id["claude-dev"].name == "claude.dev Blog"
    assert added_by_id["claude-dev"].url == "https://claude.dev/rss.xml"
    assert added_by_id["claude-dev"].kind == "feed"
    assert added_by_id["claude-dev"].source_type == "company"
    assert added_by_id["claude-dev"].judge_backfill is True
    assert added_by_id["modal"].url == "https://modal.com/blog/atom.xml"
    assert added_by_id["modal"].kind == "feed"
    assert added_by_id["thinking-machines"].parser == "parse_thinking_machines"
    assert added_by_id["prime-intellect"].parser == "parse_prime_intellect"
    assert added_by_id["langfuse"].parser == "parse_langfuse"
    assert added_by_id["metr"].parser == "parse_metr"
    assert added_by_id["anriku"].name == "Patterns - Anriku"
    assert added_by_id["anriku"].url == "https://anriku.com/en/patterns/feed.xml"
    assert added_by_id["anriku"].kind == "feed"
    assert added_by_id["anriku"].source_type == "company"
    assert added_by_id["anriku"].judge_backfill is True
    assert added_by_id["hamel-husain"].source_type == "individual"
    assert added_by_id["murat-demirbas"].source_type == "individual"
    assert added_by_id["sebastian-raschka"].source_type == "individual"
    assert added_by_id["geoffrey-huntley"].source_type == "individual"
    assert [source.id for source in verified] == EXPECTED_IDS
    assert all(source.judge_backfill for source in verified)
    assert sum(source.judge_backfill for source in sources) == (
        len(EXPECTED_IDS)
        + len(HAND_IDS)
        + len(HISTORY_IMPORTED_IDS)
        + len(ADDED_SOURCE_IDS)
    )
    assert sum(source.judge_backfill for source in sources) == 131
    assert sum(not source.judge_backfill for source in sources) == 239
    blocks = path.read_text(encoding="utf-8").split("[[sources]]")[1:]
    assert len(blocks) == len(sources)
    assert all(
        "source_type =" in block and "judge_backfill =" in block for block in blocks
    )
    assert len({source.id for source in sources}) == len(sources)
    assert len({normalize_feed_url(source.url) for source in sources}) == len(sources)

    by_id = {source.id: source for source in verified}
    assert by_id["databricks"].excluded_categories == (
        "Product",
        "Company",
        "Customers",
    )
    assert by_id["aws-database"].excluded_categories == (
        "Announcements",
        "Thought Leadership",
    )
    assert by_id["meituan"].link_date is True
    assert sum(source.link_date for source in verified) == 1
    assert by_id["netflix"].link_base == "https://netflixtechblog.com/"

    custom_parsers = {
        source.id: source.parser
        for source in verified
        if source.kind != "feed"
    }
    assert custom_parsers == {
        "uber": "parse_uber",
        "linkedin": "parse_linkedin",
        "volcengine": "parse_volcengine",
        "oceanbase": "parse_oceanbase",
        "jdcloud": "parse_jdcloud",
        "baidu-cloud": "parse_baidu",
        "mimo": "parse_mimo_js",
    }
    assert all(
        source.parser is None
        for source in verified
        if source.kind == "feed"
    )
    assert all(
        source.kind == "feed" and source.parser is None for source in imported
    )
    assert {
        source.id for source in imported if source.judge_backfill
    } == set(HISTORY_IMPORTED_IDS)
    assert all(source.judge_backfill for source in added)
    assert [source.id for source in hand] == HAND_IDS
    assert [source.id for source in curated] == CURATED_IDS
    assert [source.id for source in batch2] == BATCH2_IDS
    assert [source.id for source in batch3] == BATCH3_IDS
    assert [source.id for source in extra] == EXTRA_IDS
    assert all(
        source.judge_backfill is True and source.source_type == "company"
        for source in (*curated, *batch2, *extra)
    )
    assert all(
        source.judge_backfill is True
        and source.source_type == "individual"
        and source.kind == "feed"
        and source.parser is None
        for source in batch3
    )
    assert all(
        source.kind == "feed" and source.parser is None
        for source in (*batch2, *extra)
    )
    by_hand = {source.id: source for source in hand}
    assert by_hand["simon-willison"].url == "https://simonwillison.net/atom/entries/"
    assert (
        by_hand["google-security"].url
        == "https://feeds.feedburner.com/GoogleOnlineSecurityBlog"
    )
    assert by_hand["myntra"].name == "Myntra Engineering"
    assert by_hand["tailscale"].url == "https://tailscale.com/blog/index.xml"
    assert by_hand["neon"].url == "https://neon.com/blog/rss.xml"
    assert by_hand["tailscale"].name == "Tailscale"
    assert by_hand["neon"].name == "Neon"
    earlier = sources[: -(len(HAND_IDS) + len(ADDED_SOURCE_IDS))]
    earlier_hosts = {_catalog_host(source.link_base or source.url) for source in earlier}
    new_hosts = [
        _catalog_host(source.link_base or source.url)
        for source in (*batch2, *batch3, *extra)
    ]
    assert all(
        new_hosts.count(host) == 1 or host in SHARED_PLATFORM_HOSTS for host in new_hosts
    )
    assert not (
        {host for host in new_hosts if host not in SHARED_PLATFORM_HOSTS} & earlier_hosts
    )
    curated_by_id = {source.id: source for source in curated}
    assert curated_by_id["anthropic-engineering"].kind == "custom"
    assert curated_by_id["anthropic-engineering"].parser == "parse_anthropic"
    assert curated_by_id["cursor"].kind == "custom"
    assert curated_by_id["cursor"].parser == "parse_cursor"
    assert all(
        source.kind == "feed" and source.parser is None
        for source in curated
        if source.id not in {"anthropic-engineering", "cursor"}
    )
    earlier_ids = {source.id for source in earlier}
    earlier_urls = {source.url for source in earlier}
    assert not (set(HAND_IDS) & earlier_ids)
    assert not ({source.url for source in hand} & earlier_urls)
    assert all(source.source_type in {"company", "individual"} for source in sources)
    assert sum(1 for s in sources if s.source_type == "company") == 202
    assert sum(1 for s in sources if s.source_type == "individual") == 168


def test_load_sources_rejects_invalid_source_type(tmp_path):
    from blog_aggregator.catalog import SourceCatalogError
    import pytest

    bad = tmp_path / "bad.toml"
    bad.write_text(
        '[[sources]]\nid = "x"\nname = "X"\nkind = "feed"\n'
        'url = "https://example.com/feed"\nsource_type = "agency"\n',
        encoding="utf-8",
    )
    with pytest.raises(SourceCatalogError, match="source_type"):
        load_sources(bad)


def test_sources_toml_round_trip_escapes_strings(tmp_path):
    path = tmp_path / "sources.toml"
    migrated_path = tmp_path / "migrated.toml"
    save_sources(migrated_path, SOURCES)
    assert load_sources(migrated_path) == SOURCES

    sources = (
        Source(
            id="quoted",
            name='A "quoted" \\ name\nwith a newline',
            kind="feed",
            url="https://example.com/feed?a=1&b=2",
            link_base="https://example.com/",
            judge_backfill=True,
        ),
        Source(
            id="custom",
            name="Custom parser",
            kind="custom",
            url="https://example.com/page",
            parser="parse_oceanbase",
        ),
    )

    save_sources(path, sources)
    loaded = load_sources(path)

    assert loaded == sources
    raw = path.read_text(encoding="utf-8")
    assert '\\"quoted\\"' in raw
    assert "\\n" in raw
    assert 'kind = "custom"' in raw
    assert 'parser = "parse_oceanbase"' in raw


def test_opml_parse_normalization_and_candidate_dedup():
    document = """<?xml version="1.0"?>
    <opml version="2.0">
      <body>
        <outline text="Group">
          <outline text="First &amp; Best"
                   xmlUrl=" HTTPS://New.Example/feed/ "
                   htmlUrl="https://new.example/"/>
          <outline text="Duplicate inside OPML"
                   xmlUrl="https://new.example/feed"/>
          <outline text="No feed"/>
        </outline>
      </body>
    </opml>
    """
    feeds = parse_opml(document)
    assert feeds == [
        OpmlFeed(
            feed_url="HTTPS://New.Example/feed/",
            title="First & Best",
            html_url="https://new.example/",
        ),
        OpmlFeed(
            feed_url="https://new.example/feed",
            title="Duplicate inside OPML",
        ),
    ]
    assert (
        normalize_feed_url(" HTTPS://Example.COM/feed///?a=1#section ")
        == "https://example.com/feed?a=1"
    )
    assert (
        normalize_feed_url("https://Example.com/Feed")
        == "https://example.com/Feed"
    )

    existing = Source(
        id="existing",
        name="First & Best",
        kind="feed",
        url="https://existing.example/feed/",
        judge_backfill=True,
    )
    candidates = prepare_candidates(feeds, (existing,))
    assert [candidate.source_id for candidate in candidates] == [
        "first-best-new-example",
        "",
    ]
    assert candidates[0].name == "First & Best (new-example)"
    assert candidates[1].duplicate_of == candidates[0].source_id
    assert candidates[1].duplicate_scope == "opml"


def test_import_opml_probes_only_new_feeds_and_persists_passes(tmp_path):
    sources_path = tmp_path / "sources.toml"
    report_path = tmp_path / "report.json"
    existing = Source(
        id="existing",
        name="Existing",
        kind="feed",
        url="https://existing.example/feed/",
        judge_backfill=True,
    )
    save_sources(sources_path, (existing,))
    opml_path = tmp_path / "engineering_blogs.opml"
    opml_path.write_text(
        """<?xml version="1.0"?>
        <opml version="2.0"><body>
          <outline text="Existing" xmlUrl="HTTPS://EXISTING.EXAMPLE/feed/"/>
          <outline text="New Feed" xmlUrl="https://new.example/feed/"
                   htmlUrl="https://new.example/"/>
          <outline text="New Feed duplicate"
                   xmlUrl="https://NEW.example/feed"/>
          <outline text="HTTP fail" xmlUrl="https://status.example/feed"/>
          <outline text="Parse fail" xmlUrl="https://parse.example/feed"/>
          <outline text="Empty" xmlUrl="https://empty.example/feed"/>
          <outline text="Timeout" xmlUrl="https://timeout.example/feed"/>
          <outline text="Request fail" xmlUrl="https://request.example/feed"/>
        </body></opml>
        """,
        encoding="utf-8",
    )
    probed: list[str] = []

    def prober(candidate):
        probed.append(candidate.feed_url)
        host = urlsplit(candidate.feed_url).hostname
        if host == "new.example":
            return ProbeResult(True, entry_count=5)
        if host == "status.example":
            return ProbeResult(False, "http_status", "HTTP 503")
        if host == "parse.example":
            return ProbeResult(False, "parse_error", "invalid XML")
        if host == "empty.example":
            return ProbeResult(False, "empty_feed", "0 entries")
        if host == "timeout.example":
            return ProbeResult(False, "timeout", "20s")
        return ProbeResult(False, "request_error", "connection reset")

    report = import_opml(
        opml_path,
        sources_path=sources_path,
        report_path=report_path,
        max_workers=4,
        prober=prober,
    )

    assert len(probed) == 6
    assert not any("existing" in url or "NEW.example/feed" == url for url in probed)
    assert report.passed_count == 1
    assert report.failed_count == 7
    assert report.failure_reasons == {
        "duplicate": 2,
        "http_status": 1,
        "parse_error": 1,
        "empty_feed": 1,
        "timeout": 1,
        "request_error": 1,
    }
    assert [source.id for source in report.imported_sources] == ["new-feed"]

    loaded = load_sources(sources_path)
    assert [source.id for source in loaded] == ["existing", "new-feed"]
    imported = loaded[-1]
    assert imported.kind == "feed"
    assert imported.url == "https://new.example/feed/"
    assert imported.link_base == "https://new.example/"
    assert imported.judge_backfill is False

    raw = sources_path.read_text(encoding="utf-8")
    assert "https://status.example/feed" not in raw
    assert "https://parse.example/feed" not in raw
    assert "https://empty.example/feed" not in raw
    assert "https://timeout.example/feed" not in raw
    assert "https://request.example/feed" not in raw

    document = json.loads(report_path.read_text(encoding="utf-8"))
    assert document["total"] == 8
    assert document["passed"] == 1
    assert document["failed"] == 7
    assert document["failure_reasons"] == report.failure_reasons
    assert len(document["candidates"]) == 8
    markdown_path = tmp_path / "report.md"
    report.write_report(markdown_path)
    assert "# OPML 导入报告" in markdown_path.read_text(encoding="utf-8")


class FakeResponse:
    def __init__(self, status_code: int, content: bytes = b""):
        self.status_code = status_code
        self.content = content


class FakeHttp:
    def __init__(self, values: dict[str, FakeResponse | Exception]):
        self.values = values

    def get(self, url: str):
        value = self.values[url]
        if isinstance(value, Exception):
            raise value
        return value


def test_default_probe_classifies_success_and_failures():
    netflix = (FIXTURES / "netflix.body").read_bytes()
    candidate = OpmlFeed(
        "https://ok.example/feed",
        "Netflix",
        "https://netflixtechblog.com/",
    )
    ok = probe_feed(
        candidate,
        http=FakeHttp({candidate.feed_url: FakeResponse(200, netflix)}),
    )
    assert ok.ok is True
    assert ok.entry_count > 0

    status = probe_feed(
        "https://status.example/feed",
        http=FakeHttp(
            {
                "https://status.example/feed": FakeResponse(
                    404, b"not found"
                )
            }
        ),
    )
    assert status.reason == "http_status"

    timeout = probe_feed(
        "https://timeout.example/feed",
        http=FakeHttp(
            {"https://timeout.example/feed": httpx.ReadTimeout("slow")}
        ),
    )
    assert timeout.reason == "timeout"

    request_error = probe_feed(
        "https://request.example/feed",
        http=FakeHttp(
            {"https://request.example/feed": httpx.ConnectError("refused")}
        ),
    )
    assert request_error.reason == "request_error"

    parse_error = probe_feed(
        "https://parse.example/feed",
        http=FakeHttp(
            {
                "https://parse.example/feed": FakeResponse(
                    200, b"<!doctype html><html>challenge</html>"
                )
            }
        ),
    )
    assert parse_error.reason == "parse_error"

    empty = probe_feed(
        "https://empty.example/feed",
        http=FakeHttp(
            {
                "https://empty.example/feed": FakeResponse(
                    200,
                    b"<rss version='2.0'><channel>"
                    b"<title>Empty</title></channel></rss>",
                )
            }
        ),
    )
    assert empty.reason == "empty_feed"


def test_freshness_metrics_cover_all_statuses():
    normal = compute_freshness_metrics(
        [
            entry_record("New", "2026-12-01T00:00:00Z"),
            entry_record("Older", "2026-11-20T00:00:00Z"),
        ],
        [],
        now=NOW,
    )
    assert normal.status == "正常"
    assert normal.latest_age_days == 5
    assert normal.entries_90d == 2
    assert normal.average_interval_days == 11
    assert normal.detail == "距今 5 天 · 近90天 2 篇 · 平均 11 天/篇"

    low = compute_freshness_metrics(
        [entry_record("Sparse", "2026-10-17T00:00:00Z")],
        [],
        now=NOW,
    )
    assert low.status == "低频"
    assert low.latest_age_days == 50
    assert low.average_interval_days is None

    suspected = compute_freshness_metrics(
        [
            entry_record("June", "2026-06-01T00:00:00Z"),
            entry_record("July", "2026-07-01T00:00:00Z"),
        ],
        [],
        now=NOW,
    )
    assert suspected.status == "疑似停更"
    assert suspected.latest_age_days >= 60
    assert suspected.average_interval_days == 30

    same_day = compute_freshness_metrics(
        [
            entry_record("Same day A", "2026-06-01T00:00:00Z"),
            entry_record("Same day B", "2026-06-01T00:00:00Z"),
        ],
        [],
        now=NOW,
    )
    assert same_day.average_interval_days == 0
    assert same_day.status == "疑似停更"

    failed = compute_freshness_metrics(
        [entry_record("Fresh", "2026-12-01T00:00:00Z")],
        [
            run_row(3, False, fetched_at="2026-12-06T03:00:00Z"),
            run_row(1, False, fetched_at="2026-12-06T01:00:00Z"),
            run_row(2, False, fetched_at="2026-12-06T02:00:00Z"),
        ],
        now=NOW,
    )
    assert failed.status == "入口失效"

    zero_entries = compute_freshness_metrics(
        [],
        [run_row(1, True, fetched_count=0)],
        now=NOW,
    )
    assert zero_entries.status == "入口失效"

    no_runs = compute_freshness_metrics([], [], now=NOW)
    assert no_runs.status == "正常"
    assert no_runs.latest_age_days is None
    assert no_runs.entries_90d == 0


def test_build_site_renders_freshness_statuses(tmp_path):
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    now = datetime.now(UTC)
    sources = tuple(
        Source(
            id=source_id,
            name=name,
            kind="feed",
            url=f"https://{source_id}.example/feed",
        )
        for source_id, name in (
            ("normal", "Normal Source"),
            ("low", "Low Source"),
            ("stale", "Stale Source"),
            ("failed", "Failed Source"),
        )
    )

    with Store(db_path) as store:
        store.save_source_result(
            "normal",
            [
                Entry(
                    "Normal A",
                    "https://normal.example/a",
                    iso(now - timedelta(days=5)),
                    "Normal Source",
                ),
                Entry(
                    "Normal B",
                    "https://normal.example/b",
                    iso(now - timedelta(days=15)),
                    "Normal Source",
                ),
            ],
            fetched_at=iso(now),
        )
        store.save_source_result(
            "low",
            [
                Entry(
                    "Low A",
                    "https://low.example/a",
                    iso(now - timedelta(days=50)),
                    "Low Source",
                )
            ],
            fetched_at=iso(now - timedelta(hours=1)),
        )
        store.save_source_result(
            "stale",
            [
                Entry(
                    "Stale A",
                    "https://stale.example/a",
                    iso(now - timedelta(days=200)),
                    "Stale Source",
                ),
                Entry(
                    "Stale B",
                    "https://stale.example/b",
                    iso(now - timedelta(days=180)),
                    "Stale Source",
                ),
            ],
            fetched_at=iso(now - timedelta(hours=2)),
        )
        for offset in range(3):
            store.save_source_result(
                "failed",
                [],
                fetched_at=iso(now - timedelta(hours=3 + offset)),
                error="HTTP 503",
            )

    build_site(db_path, out_dir, sources=sources, now=now)

    index = (out_dir / "sources" / "index.html").read_text(encoding="utf-8")
    for status in ("正常", "低频", "疑似停更", "入口失效"):
        assert status in index
    assert "近90天 2 篇" in index

    for source_id, status in (
        ("normal", "正常"),
        ("low", "低频"),
        ("stale", "疑似停更"),
        ("failed", "入口失效"),
    ):
        page = (out_dir / "sources" / f"{source_id}.html").read_text(
            encoding="utf-8"
        )
        assert "活跃状态" in page
        assert status in page


def test_new_imported_source_backfill_is_hidden_and_not_judged(tmp_path):
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    legacy = Source(
        id="legacy",
        name="Legacy",
        kind="feed",
        url="https://legacy.example/feed",
        judge_backfill=True,
    )
    imported = Source(
        id="imported",
        name="Imported",
        kind="feed",
        url="https://imported.example/feed",
        judge_backfill=False,
    )
    legacy_entries = [
        Entry(
            "Legacy Backfill",
            "https://legacy.example/backfill",
            "2026-11-01T00:00:00Z",
            "Legacy",
        )
    ]
    imported_entries = [
        Entry(
            "Imported Backfill",
            "https://imported.example/backfill",
            "2026-11-02T00:00:00Z",
            "Imported",
        )
    ]

    def fetcher(source: Source) -> list[Entry]:
        return legacy_entries if source.id == "legacy" else imported_entries

    report = run_collect(
        db_path,
        sources=(legacy, imported),
        fetcher=fetcher,
        now=FIRST,
        max_workers=2,
    )
    assert report.fetched_count == 2

    with Store(db_path) as store:
        rows = {row["url"]: row for row in store.entries()}
        assert all(row["backfill"] == 1 for row in rows.values())
        candidates = store.judge_candidates((legacy, imported))
        assert {row["url"] for row in candidates} == {
            "https://legacy.example/backfill"
        }

    build_site(db_path, out_dir, sources=(legacy, imported))
    index = (out_dir / "index.html").read_text(encoding="utf-8")
    imported_page = (out_dir / "sources" / "imported.html").read_text(
        encoding="utf-8"
    )
    assert "Imported Backfill" in index
    assert "Legacy Backfill" in index
    assert "存量" not in index
    assert "Imported Backfill" in imported_page
    assert "存量" not in imported_page

    fresh = Entry(
        "Imported Fresh",
        "https://imported.example/fresh",
        "2026-12-07T00:00:00Z",
        "Imported",
    )

    def second_fetcher(source: Source) -> list[Entry]:
        return legacy_entries if source.id == "legacy" else [fresh]

    run_collect(
        db_path,
        sources=(legacy, imported),
        fetcher=second_fetcher,
        now=SECOND,
        max_workers=2,
    )
    with Store(db_path) as store:
        candidates = store.judge_candidates((legacy, imported))
        assert {row["url"] for row in candidates} == {
            "https://legacy.example/backfill",
            "https://imported.example/fresh",
        }


def test_cli_collect_and_import_forward_sources_and_worker_caps(
    tmp_path, monkeypatch, capsys
):
    sources_path = tmp_path / "sources.toml"
    save_sources(
        sources_path,
        (
            Source(
                id="only",
                name="Only",
                kind="feed",
                url="https://only.example/feed",
            ),
        ),
    )
    seen: dict = {}

    def fake_collect(path, *, now=None, sources=None, max_workers=None):
        seen["collect"] = (path, now, sources, max_workers)
        return CollectReport(())

    monkeypatch.setattr(cli, "run_collect", fake_collect)
    code = cli.main(
        [
            "collect",
            "--db",
            str(tmp_path / "db.sqlite"),
            "--sources",
            str(sources_path),
            "--max-workers",
            "999",
        ]
    )
    captured = capsys.readouterr()
    assert code == 0
    assert json.loads(captured.out)["sources"] == 0
    _, now, sources, max_workers = seen["collect"]
    assert now is None
    assert [source.id for source in sources] == ["only"]
    assert max_workers == 64

    def fake_import(source, **options):
        seen["import"] = (source, options)
        return ImportReport(
            opml_source=str(source),
            sources_path=sources_path,
            outcomes=(),
            imported_sources=(),
        )

    monkeypatch.setattr(cli, "import_opml", fake_import)
    code = cli.main(
        [
            "import-opml",
            str(tmp_path / "list.opml"),
            "--sources",
            str(sources_path),
            "--report",
            str(tmp_path / "report.md"),
            "--max-workers",
            "7",
        ]
    )
    captured = capsys.readouterr()
    assert code == 0
    summary = json.loads(captured.out)
    assert summary["total"] == 0
    assert summary["passed"] == 0
    assert summary["failed"] == 0
    assert seen["import"][1]["max_workers"] == 7
    assert seen["import"][1]["sources_path"] == sources_path
    assert seen["import"][1]["report_path"] == str(tmp_path / "report.md")
