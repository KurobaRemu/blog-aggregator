import html
import json
import re
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import quote, urlsplit

from blog_aggregator import cli
from blog_aggregator.catalog import (
    Source,
    apply_category_filters,
    parse_source_body,
    save_sources,
    source_by_id,
)
from blog_aggregator.collect import run_collect
from blog_aggregator.models import Entry
from blog_aggregator.site import (
    ARCHIVE_CACHE_CONTROL,
    ENTRIES_CACHE_CONTROL,
    HASHED_ASSET_CACHE_CONTROL,
    HTML_CACHE_CONTROL,
    ICON_CACHE_CONTROL,
    INITIAL_FEED_LIMIT,
    EntryRecord,
    _build_name_table,
    _normalize_name,
    _page_stem,
    _source_page_names,
    build_site,
    links_for,
    render_headers,
    safe_href,
    sort_browse_entries,
    sort_home_entries,
    sort_source_entries,
)
from blog_aggregator.store import Store
from blog_aggregator.taxonomy import CANONICAL_GROUPS, CANONICAL_TAGS
from blog_aggregator.verdicts import load_verdicts

FIXTURES = Path(__file__).parent / "fixtures"
FIRST = "2026-12-06T00:00:00Z"
SECOND = "2026-12-07T00:00:00Z"
THIRD = "2026-12-08T00:00:00Z"

FORBIDDEN_READER_TERMS = (
    "存量",
    "未判定",
    "LLM drop",
    "legacy",
    "pending",
    "verdicts",
)


def fixture_entries(source: Source) -> list[Entry]:
    body = (FIXTURES / f"{source.id}.body").read_bytes()
    return parse_source_body(source, body)


def fixture_fetcher(source: Source) -> list[Entry]:
    return fixture_entries(source)


def feed_with_items(source_id: str, *items: bytes) -> bytes:
    body = (FIXTURES / f"{source_id}.body").read_bytes()
    marker = b"</channel>"
    assert marker in body
    return body.replace(marker, b"".join(items) + marker, 1)


def fetcher_with_items(source_id: str, *items: bytes):
    body = feed_with_items(source_id, *items)

    def fetch(source: Source) -> list[Entry]:
        if source.id == source_id:
            return parse_source_body(source, body)
        return fixture_entries(source)

    return fetch


def rss_item(
    title: str,
    url: str,
    published_at: str,
    *categories: str,
) -> bytes:
    category_xml = "".join(
        f"<category>{category}</category>" for category in categories
    )
    return (
        f"<item><title>{title}</title><link>{url}</link>"
        f"<pubDate>{published_at}</pubDate>"
        f"<description>summary</description>{category_xml}</item>"
    ).encode()


def build(
    db_path: Path,
    out_dir: Path,
    verdicts: Path | None = None,
    sources: tuple = (),
):
    return build_site(
        db_path, out_dir, verdicts_path=verdicts, sources=sources
    )


def verdict_lines(*records: dict) -> str:
    return (
        "\n".join(json.dumps(record, ensure_ascii=False) for record in records)
        + "\n"
    )


def relative_links(out_dir: Path):
    """校验所有 HTML 内相对链接都指向真实文件。"""
    for html_file in sorted(out_dir.rglob("*.html")):
        collector = LinkCollector()
        collector.feed(html_file.read_text(encoding="utf-8"))
        for href in collector.hrefs:
            parts = urlsplit(href)
            if parts.scheme or parts.netloc:
                assert parts.scheme in {"http", "https", "data"}
                continue
            if not parts.path:
                continue
            target = (html_file.parent / parts.path).resolve()
            if parts.path.endswith("/"):
                target = target / "index.html"
            elif target.suffix == "" and target.with_suffix(".html").is_file():
                target = target.with_suffix(".html")
            assert target.is_file(), f"{html_file} 的链接无法解析: {href}"


def astro_text(value: str) -> str:
    """Astro 文本节点的转义：引号用 &quot;，撇号用 &#39;。"""
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
        .replace("'", "&#39;")
    )


def entries_payload(out_dir: Path) -> dict:
    return json.loads(
        (out_dir / "data" / "entries.json").read_text(encoding="utf-8")
    )


_ALLOWED_HEADER_NAMES = {"Cache-Control", "Content-Type"}


def _header_rules(text: str) -> list[tuple[str, str]]:
    """按 Cloudflare Pages 的块语法解析，每条规则只有一个 Cache-Control。"""
    assert "access-control-allow-origin" not in text.lower()
    rules: list[tuple[str, str]] = []
    path: str | None = None
    value: str | None = None

    def flush() -> None:
        nonlocal path, value
        if path is None:
            return
        assert value is not None, path
        rules.append((path, value))
        path = None
        value = None

    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if raw[:1] in {" ", "\t"}:
            name, header_value = stripped.split(":", 1)
            assert name.strip() in _ALLOWED_HEADER_NAMES, raw
            if name.strip() == "Content-Type":
                continue
            assert name.strip() == "Cache-Control", raw
            assert value is None, f"同一规则出现多个 Cache-Control: {path}"
            value = header_value.strip()
            continue
        flush()
        assert stripped.startswith("/"), raw
        path = stripped
    flush()
    return rules


def _header_pattern(pattern: str) -> re.Pattern[str]:
    # 与 workers-sdk 一致：`*` 换成 `.*`（可为空），`:name` 只匹配一段路径。
    body = ".*".join(re.escape(part) for part in pattern.split("*"))
    body = re.sub(r":([A-Za-z]\w*)", r"[^/]+", body)
    return re.compile(f"^{body}$")


def _matching_headers(
    rules: list[tuple[str, str]], url: str
) -> list[tuple[str, str]]:
    return [
        (pattern, value)
        for pattern, value in rules
        if _header_pattern(pattern).fullmatch(url)
    ]


class LinkCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag in {"a", "link"} and attrs.get("href"):
            self.hrefs.append(attrs["href"])
        elif tag == "script" and attrs.get("src"):
            self.hrefs.append(attrs["src"])


def test_build_creates_editorial_pages_and_hygiene(tmp_path):
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    source = source_by_id("netflix")
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=FIRST,
        max_workers=1,
    )
    new_item = rss_item(
        "Fresh Netflix Post",
        "https://netflixtechblog.com/fresh-netflix-post",
        "Sun, 06 Dec 2026 00:00:00 +0000",
        "RawUncleanedRssTag",
    )
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fetcher_with_items("netflix", new_item),
        now=SECOND,
        max_workers=1,
    )
    with Store(db_path) as store:
        store.save_source_result(
            "extra-source",
            [
                Entry(
                    "Extra Source Post",
                    "https://extra.example/post",
                    "2026-12-05T00:00:00Z",
                    "Extra",
                )
            ],
            fetched_at=SECOND,
        )
        store.save_source_result(
            "extra-failed",
            [],
            fetched_at=SECOND,
            error="HTTP 500",
        )

    result = build(
        db_path,
        out_dir,
        sources=(source, source_by_id("meta")),
    )

    backfill_titles = [
        html.escape(entry.title, quote=True) for entry in fixture_entries(source)
    ]
    assert result.home_entries == len(backfill_titles) + 2
    assert (out_dir / "index.html").is_file()
    assert (out_dir / "en" / "index.html").is_file()
    assert not list(out_dir.glob("*.css"))
    assert not list(out_dir.glob("*.js"))
    assert '"/_astro/' not in (out_dir / "index.html").read_text(encoding="utf-8")
    assert (out_dir / "data" / "entries.json").is_file()
    assert (out_dir / "sources" / "index.html").is_file()
    assert (out_dir / "en" / "sources" / "index.html").is_file()
    assert (out_dir / "sources" / "netflix.html").is_file()
    assert (out_dir / "sources" / "extra-source.html").is_file()
    assert (out_dir / "sources" / "extra-failed.html").is_file()
    assert (out_dir / "sources" / "meta.html").is_file()
    assert (out_dir / "browse.html").is_file()
    assert (out_dir / "en" / "browse.html").is_file()
    assert not (out_dir / "tags").exists()
    assert not (out_dir / "categories").exists()

    index = (out_dir / "index.html").read_text(encoding="utf-8")
    page = (out_dir / "sources" / "netflix.html").read_text(encoding="utf-8")
    assert 'href="./_astro/' in index or "href='./_astro/" in index
    assert 'href="../_astro/' in page or "href='../_astro/" in page
    assert '"/_astro/' not in page
    assert "data-theme-init" in index
    assert "ba_theme" in index
    assert 'id="theme-toggle"' in index

    # Reader-first information hygiene
    assert "Fresh Netflix Post" in index
    assert "Extra Source Post" in index
    assert "RawUncleanedRssTag" not in index
    assert "RawUncleanedRssTag" not in page
    for term in FORBIDDEN_READER_TERMS:
        assert term not in index
        assert term not in page

    assert "data-domain-btn=" in index
    assert 'id="tag-drawer"' in index
    for group_zh, _tags in CANONICAL_GROUPS:
        assert group_zh in index
    for tag in CANONICAL_TAGS:
        assert f'data-tag-btn="{html.escape(tag, quote=True)}"' in index

    assert f"{result.home_entries:,} 篇 · {result.source_pages:,} 源" in index
    assert 'href="./sources/netflix"' in index
    assert 'href="./sources/"' in index
    for title in backfill_titles:
        assert title in index
        assert title in page


def test_home_timeline_order_visibility_and_static_limit(tmp_path):
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    verdicts_path = tmp_path / "verdicts.jsonl"
    with Store(db_path) as store:
        store.save_source_result(
            "alpha",
            [
                Entry(
                    "Backfill Newest",
                    "https://example.com/backfill-newest",
                    "2026-12-09T00:00:00Z",
                    "Alpha",
                ),
                Entry(
                    "Backfill Same Date B",
                    "https://example.com/backfill-same-b",
                    "2026-12-07T00:00:00Z",
                    "Alpha",
                ),
                Entry(
                    "Backfill No Date",
                    "https://example.com/backfill-no-date",
                    "",
                    "Alpha",
                ),
            ],
            fetched_at=FIRST,
        )
        store.save_source_result(
            "alpha",
            [
                Entry(
                    "Fresh Same Date A",
                    "https://example.com/fresh-same-a",
                    "2026-12-07T00:00:00Z",
                    "Alpha",
                ),
                Entry(
                    "Fresh Tie A",
                    "https://example.com/a-tie",
                    "2026-12-06T00:00:00Z",
                    "Alpha",
                ),
                Entry(
                    "Fresh Tie B",
                    "https://example.com/b-tie",
                    "2026-12-06T00:00:00Z",
                    "Alpha",
                ),
                Entry(
                    "Fresh No Date",
                    "https://example.com/fresh-no-date",
                    "",
                    "Alpha",
                ),
                Entry(
                    "Filtered Post",
                    "https://example.com/filtered",
                    "2026-12-10T00:00:00Z",
                    "Alpha",
                    filter_reason="category:Product",
                ),
                Entry(
                    "Dropped Post",
                    "https://example.com/dropped",
                    "2026-12-11T00:00:00Z",
                    "Alpha",
                ),
            ],
            fetched_at=SECOND,
        )
    verdicts_path.write_text(
        verdict_lines(
            {
                "url": "https://example.com/dropped",
                "verdict": "drop",
                "reason": "marketing",
            }
        ),
        encoding="utf-8",
    )

    result = build(db_path, out_dir, verdicts_path)
    index = (out_dir / "index.html").read_text(encoding="utf-8")
    expected = [
        "Backfill Newest",
        "Fresh Same Date A",
        "Backfill Same Date B",
        "Fresh Tie A",
        "Fresh Tie B",
        "Fresh No Date",
        "Backfill No Date",
    ]
    assert result.home_entries == len(expected)
    positions = [index.index(title) for title in expected]
    assert positions == sorted(positions)
    assert 'class="date-heading num">2026-12-09</h2>' not in index
    assert 'class="date-heading num">2026-12-07</h2>' in index
    assert 'class="date-heading num">2026-12-06</h2>' in index
    assert 'class="date-heading num">更早</h2>' in index
    payload = json.loads(
        (out_dir / "data" / "entries.json").read_text(encoding="utf-8")
    )
    by_title = {row[0]: row for row in payload["entries"]}
    assert by_title["Backfill Newest"][4] == "2026-12-06"
    assert by_title["Fresh Same Date A"][4] == "2026-12-07"
    for title in ("Filtered Post", "Dropped Post"):
        assert title not in index
    for term in FORBIDDEN_READER_TERMS:
        assert term not in index


def test_home_prerenders_only_initial_batch_and_writes_all_to_json(tmp_path):
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    total = INITIAL_FEED_LIMIT + 35
    with Store(db_path) as store:
        store.save_source_result(
            "alpha",
            [
                Entry(
                    f"Post Number {i:03d}",
                    f"https://example.com/post-{i:03d}",
                    f"2026-11-{(i % 28) + 1:02d}T{i % 24:02d}:00:00Z",
                    "Alpha",
                )
                for i in range(total)
            ],
            fetched_at=FIRST,
        )
    result = build_site(db_path, out_dir, sources=())
    assert result.home_entries == total
    index = (out_dir / "index.html").read_text(encoding="utf-8")
    assert f'data-initial-count="{INITIAL_FEED_LIMIT}"' in index
    assert index.count('<li class="feed-row">') == INITIAL_FEED_LIMIT
    assert "加载下一批" in index
    assert "<noscript>" in index
    payload = entries_payload(out_dir)
    assert len(payload["entries"]) == total


def test_home_sort_entries_stable():
    base = dict(
        title="",
        source_id="alpha",
        backfill=False,
        summary=None,
        categories=(),
        filter_reason=None,
    )
    entries = [
        EntryRecord(
            url="https://example.com/no-date-old",
            published_at="",
            first_seen_at=FIRST,
            **base,
        ),
        EntryRecord(
            url="https://example.com/no-date-new",
            published_at="",
            first_seen_at=SECOND,
            **base,
        ),
        EntryRecord(
            url="https://example.com/b",
            published_at="2026-12-08T00:00:00Z",
            first_seen_at=FIRST,
            **base,
        ),
        EntryRecord(
            url="https://example.com/c",
            published_at="2026-12-06T00:00:00Z",
            first_seen_at=SECOND,
            **base,
        ),
        EntryRecord(
            url="https://example.com/z-tie",
            published_at="2026-12-06T00:00:00Z",
            first_seen_at=SECOND,
            **base,
        ),
        EntryRecord(
            url="https://example.com/a-tie",
            published_at="2026-12-06T00:00:00Z",
            first_seen_at=SECOND,
            **base,
        ),
    ]
    assert [
        entry.url.rsplit("/", 1)[-1] for entry in sort_home_entries(entries)
    ] == [
        "b",
        "a-tie",
        "c",
        "z-tie",
        "no-date-new",
        "no-date-old",
    ]


def test_home_empty_state(tmp_path):
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    result = build_site(db_path, out_dir, sources=())
    index = (out_dir / "index.html").read_text(encoding="utf-8")
    assert result.home_entries == 0
    assert "暂无可展示的文章。" in index
    assert '<li class="feed-row">' not in index


def test_build_removes_stale_fragment_directories(tmp_path):
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    with Store(db_path) as store:
        store.save_source_result(
            "alpha",
            [
                Entry(
                    "Alpha Post",
                    "https://example.com/alpha",
                    "2026-12-06T00:00:00Z",
                    "Alpha",
                )
            ],
            fetched_at=FIRST,
        )
    for directory in ("tags", "categories"):
        stale = out_dir / directory
        stale.mkdir(parents=True)
        (stale / "index.html").write_text("old", encoding="utf-8")
        nested = stale / "nested"
        nested.mkdir()
        (nested / "page.html").write_text("old", encoding="utf-8")

    build_site(db_path, out_dir, sources=())

    assert not (out_dir / "tags").exists()
    assert not (out_dir / "categories").exists()
    assert (out_dir / "data" / "entries.json").is_file()


def test_filtered_and_dropped_entries_are_collapsed_at_bottom_of_source_page(
    tmp_path,
):
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    verdicts_path = tmp_path / "verdicts.jsonl"
    source = source_by_id("databricks")
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=FIRST,
        max_workers=1,
    )
    product_item = rss_item(
        "ZZZ Product Launch Post",
        "https://www.databricks.com/blog/zzz-product-launch-post",
        "Sun, 06 Dec 2026 00:00:00 GMT",
        "Product",
    )
    keep_item = rss_item(
        "ZZZ Keep This Post",
        "https://www.databricks.com/blog/zzz-keep-this-post",
        "Sun, 06 Dec 2026 01:00:00 GMT",
        "Engineering",
    )
    drop_item = rss_item(
        "ZZZ Drop This Post",
        "https://www.databricks.com/blog/zzz-drop-this-post",
        "Sun, 06 Dec 2026 02:00:00 GMT",
        "Engineering",
    )
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fetcher_with_items(
            "databricks", product_item, keep_item, drop_item
        ),
        now=SECOND,
        max_workers=1,
    )
    verdicts_path.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "url": (
                            "https://www.databricks.com/blog/"
                            "zzz-drop-this-post"
                        ),
                        "decision": "drop",
                        "reason": "marketing fluff",
                        "model": "hy4flash",
                        "prompt_version": "prompt-test-42",
                        "input_source": "article",
                    },
                    ensure_ascii=False,
                ),
                json.dumps(
                    {
                        "url": (
                            "https://www.databricks.com/blog/"
                            "zzz-keep-this-post"
                        ),
                        "verdict": "keep",
                        "reason": "deep engineering",
                        "topics": ["数据库", "性能优化", "Redis", "Git"],
                        "model": "hy4flash",
                        "prompt_version": "prompt-test-42",
                        "input_source": "feed",
                    },
                    ensure_ascii=False,
                ),
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    result = build(db_path, out_dir, verdicts_path)
    assert result.home_entries == 8
    index = (out_dir / "index.html").read_text(encoding="utf-8")
    assert "ZZZ Keep This Post" in index
    for entry in apply_category_filters(source, fixture_entries(source)):
        if entry.filter_reason is None:
            assert astro_text(entry.title) in index
    assert "ZZZ Product Launch Post" not in index
    assert "ZZZ Drop This Post" not in index
    assert quote("数据库", safe="") in index
    assert quote("性能优化", safe="") in index
    assert "tag=Redis" in index
    assert "tag=Git" not in index

    page = (out_dir / "sources" / "databricks.html").read_text(
        encoding="utf-8"
    )
    details_at = page.index("<details")
    assert "已收起未收录条目" in page
    assert '<details class="low-disclosure" open' not in page
    assert page.index("ZZZ Keep This Post") < details_at
    assert page.index("ZZZ Product Launch Post") > details_at
    assert page.index("ZZZ Drop This Post") > details_at
    assert "category:Product" in page
    assert "marketing fluff" in page
    assert "hy4flash" in page
    assert "prompt-test-42" in page
    assert "article" in page


def test_sources_directory_and_ops_health_tabs(tmp_path):
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    verdicts_path = tmp_path / "verdicts.jsonl"
    source = source_by_id("meta")
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=FIRST,
        max_workers=1,
    )

    def failing(source: Source) -> list[Entry]:
        raise RuntimeError("HTTP 503")

    run_collect(
        db_path,
        sources=(source,),
        fetcher=failing,
        now=SECOND,
        max_workers=1,
    )
    entries = fixture_entries(source)
    verdicts_path.write_text(
        verdict_lines(
            {
                "url": entries[0].url,
                "verdict": "keep",
                "topics": ["分布式系统", "数据库"],
            }
        ),
        encoding="utf-8",
    )

    build(db_path, out_dir, verdicts_path, sources=(source,))

    latest = max(entry.published_at for entry in entries if entry.published_at)
    sources_index = (out_dir / "sources" / "index.html").read_text(
        encoding="utf-8"
    )
    en_sources_index = (out_dir / "en" / "sources" / "index.html").read_text(
        encoding="utf-8"
    )
    page = (out_dir / "sources" / "meta.html").read_text(encoding="utf-8")

    # Directory is default, Health is secondary hidden tab
    assert 'data-tab="directory"' in sources_index
    assert 'data-tab="health"' in sources_index
    assert "阅读目录" in sources_index
    assert "运维健康" in sources_index
    assert "Directory" in en_sources_index
    assert "Feed Health" in en_sources_index
    assert '<section id="panel-directory" role="tabpanel">' in sources_index
    assert '<section id="panel-health" role="tabpanel" hidden>' in sources_index

    # Directory card contains canonical tags, source name, host, count
    dir_section = sources_index.split('id="panel-health"')[0]
    assert source.name in dir_section
    assert "engineering.fb.com" in dir_section
    assert "分布式系统" in dir_section
    assert f"{len(entries)} 篇" in dir_section
    assert "HTTP 503" not in dir_section

    # Health panel contains fetch diagnostics
    health_section = sources_index.split('id="panel-health"')[1]
    assert FIRST in health_section
    assert "HTTP 503" in health_section
    assert 'data-label="状态"' in health_section

    # Source detail page
    assert source.name in page
    assert latest[:10] in page
    assert "2026-12-06 00:00 UTC" in page
    assert "HTTP 503" in page
    assert "← 来源目录" in page
    for entry in entries:
        assert astro_text(entry.title) in page
    assert "存量" not in page


def test_html_escaping_and_unsafe_links(tmp_path):
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    source = source_by_id("meta")
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=FIRST,
        max_workers=1,
    )
    malicious_title = '<script>alert("x")</script>'
    unsafe_url = "javascript:alert(1)"
    query_url = 'https://example.com/post?q=<script>&x="y"'
    filtered_title = "<img src=x onerror=alert(1)>"
    with Store(db_path) as store:
        store.save_source_result(
            "meta",
            [
                Entry(
                    malicious_title,
                    unsafe_url,
                    "2026-12-07T00:00:00Z",
                    "Engineering at Meta",
                ),
                Entry(
                    "Query URL Post",
                    query_url,
                    "2026-12-07T01:00:00Z",
                    "Engineering at Meta",
                ),
                Entry(
                    filtered_title,
                    "https://example.com/filtered",
                    "2026-12-07T02:00:00Z",
                    "Engineering at Meta",
                    filter_reason="<b>reason</b>",
                ),
            ],
            fetched_at=SECOND,
        )

    build(db_path, out_dir)

    index = (out_dir / "index.html").read_text(encoding="utf-8")
    page = (out_dir / "sources" / "meta.html").read_text(encoding="utf-8")
    for document in (index, page):
        assert "<script>alert" not in document
        assert "q=<script>" not in document
        assert "<img src=x" not in document
        assert 'href="javascript:' not in document
        assert unsafe_url not in document
    assert astro_text(malicious_title) in index
    assert (
        'href="https://example.com/post?q=%3Cscript%3E&amp;x=%22y%22"'
        in index
    )
    assert astro_text(filtered_title) in page
    assert "&lt;b&gt;reason&lt;/b&gt;" in page


def test_load_verdicts_accepts_both_fields_and_missing_file(tmp_path):
    assert load_verdicts(None) == {}
    assert load_verdicts(tmp_path / "missing.jsonl") == {}

    path = tmp_path / "verdicts.jsonl"
    path.write_text(
        "\n"
        "not json\n"
        '{"url": "https://example.com/a", "verdict": "keep", '
        '"topics": ["a"]}\n'
        '{"url": "https://example.com/b", "decision": "drop", '
        '"reason": "noise"}\n'
        '{"url": "https://example.com/c", "decision": "maybe"}\n',
        encoding="utf-8",
    )
    verdicts = load_verdicts(path)
    assert set(verdicts) == {
        "https://example.com/a",
        "https://example.com/b",
    }
    assert verdicts["https://example.com/a"].verdict == "keep"
    assert verdicts["https://example.com/a"].topics == ("a",)
    assert verdicts["https://example.com/b"].verdict == "drop"
    assert verdicts["https://example.com/b"].reason == "noise"


def test_cli_build_relative_links_and_browse_redirect(tmp_path):
    db_path = tmp_path / "cli.db"
    out_dir = tmp_path / "site"
    source = source_by_id("netflix")
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=FIRST,
        max_workers=1,
    )
    new_item = rss_item(
        "CLI Build Post",
        "https://netflixtechblog.com/cli-build-post",
        "Sun, 06 Dec 2026 00:00:00 +0000",
    )
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fetcher_with_items("netflix", new_item),
        now=SECOND,
        max_workers=1,
    )

    sources_path = tmp_path / "sources.toml"
    save_sources(sources_path, (source,))
    exit_code = cli.main(
        [
            "build",
            "--db",
            str(db_path),
            "--out",
            str(out_dir),
            "--verdicts",
            str(tmp_path / "missing-verdicts.jsonl"),
            "--sources",
            str(sources_path),
        ]
    )

    assert exit_code == 0
    index = (out_dir / "index.html").read_text(encoding="utf-8")
    sources_index = (out_dir / "sources" / "index.html").read_text(
        encoding="utf-8"
    )
    source_page = (out_dir / "sources" / "netflix.html").read_text(
        encoding="utf-8"
    )
    zh_browse = (out_dir / "browse.html").read_text(encoding="utf-8")
    en_browse = (out_dir / "en" / "browse.html").read_text(encoding="utf-8")

    assert 'href="./_astro/' in index or "href='./_astro/" in index
    assert '"/_astro/' not in index
    assert 'href="../_astro/' in sources_index or "href='../_astro/" in sources_index
    assert 'href="./sources/"' in index
    assert 'href="../"' in sources_index
    assert 'href="./netflix"' in sources_index
    assert 'href="../_astro/' in source_page or "href='../_astro/" in source_page
    assert 'href="../"' in source_page
    assert 'href="./"' in source_page

    # /browse.html and /en/browse.html lightweight query-preserving redirects
    for redirect_doc in (zh_browse, en_browse):
        assert "window.location.search" in redirect_doc
        assert 'window.location.replace(target)' in redirect_doc
        assert 'href="./"' in redirect_doc
        assert 'http-equiv="refresh"' in redirect_doc

    for document in (index, sources_index, source_page):
        assert str(tmp_path) not in document
        assert "file://" not in document

    assets = sorted((out_dir / "_astro").iterdir())
    assert assets
    handler = SimpleHTTPRequestHandler.__new__(SimpleHTTPRequestHandler)
    handler.directory = str(out_dir)
    for url_path in (
        "/",
        "/_astro/" + assets[0].name,
        "/data/entries.json",
        "/browse.html",
        "/en/",
        "/en/browse.html",
        "/sources/",
        "/sources/netflix.html",
        "/en/sources/",
        "/en/sources/netflix.html",
        "/subscribe/",
        "/subscribe/index.html",
        "/en/subscribe/",
        "/en/subscribe/index.html",
    ):
        translated = Path(handler.translate_path(url_path))
        if url_path.endswith("/"):
            assert (translated / "index.html").is_file()
        else:
            assert translated.is_file()

    html_files = {
        path.relative_to(out_dir).as_posix()
        for path in out_dir.rglob("*.html")
        if "_astro" not in path.parts
    }
    assert html_files == {
        "index.html",
        "browse.html",
        "en/index.html",
        "en/browse.html",
        "sources/index.html",
        "sources/netflix.html",
        "en/sources/index.html",
        "en/sources/netflix.html",
        "subscribe/index.html",
        "en/subscribe/index.html",
        "404.html",
    }
    relative_links(out_dir)


def test_name_normalization_and_dictionary_table():
    assert _normalize_name("  AI   Agent ") == _normalize_name("ai agent")
    assert _normalize_name("性能优化") == "性能优化"

    record = EntryRecord(
        url="https://example.com/a",
        title="A",
        published_at="",
        source_id="a",
        first_seen_at=FIRST,
        backfill=False,
        summary=None,
        categories=(),
        filter_reason=None,
    )
    table, index = _build_name_table(
        [(record, "Storage"), (record, "  STORAGE  "), (record, "  AI  Agent ")]
    )
    assert table == [["AI Agent", 1], ["Storage", 1]]
    assert index == {"ai agent": 0, "storage": 1}
    assert _normalize_name(table[index["storage"]][0]) == "storage"


def test_entries_json_canonical_only_and_safe_urls(tmp_path):
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    verdicts_path = tmp_path / "verdicts.jsonl"
    source = source_by_id("meta")
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=FIRST,
    )
    with Store(db_path) as store:
        store.save_source_result(
            "meta",
            [
                Entry(
                    "Canonical Tag Post",
                    "https://engineering.fb.com/canonical-post/",
                    "2026-12-06T08:00:00Z",
                    "Engineering at Meta",
                    categories=("RawRSSCategory",),
                ),
                Entry(
                    "Filtered Category Post",
                    "https://engineering.fb.com/filtered-category-post/",
                    "2026-12-06T08:30:00Z",
                    "Engineering at Meta",
                    categories=("Engineering",),
                    filter_reason="category:Engineering",
                ),
                Entry(
                    "Unsafe Protocol Post",
                    "javascript:alert(1)",
                    "2026-12-06T09:00:00Z",
                    "Engineering at Meta",
                ),
            ],
            fetched_at=THIRD,
        )
    verdicts_path.write_text(
        verdict_lines(
            {
                "url": "https://engineering.fb.com/canonical-post/",
                "verdict": "keep",
                "topics": ["postgres", "性能优化", "UnknownTagNoise"],
                "title_zh": "规范标签文章",
            },
            {
                "url": "javascript:alert(1)",
                "verdict": "keep",
                "topics": ["PostgreSQL"],
            },
        ),
        encoding="utf-8",
    )

    result = build(db_path, out_dir, verdicts_path)
    payload = entries_payload(out_dir)

    assert payload["version"] == 3
    assert set(payload) == {
        "version",
        "generated_at",
        "sources",
        "domains",
        "tags",
        "entries",
    }
    assert "categories" not in payload
    assert len(payload["domains"]) == 8
    assert len(payload["tags"]) == 58
    assert result.tag_count == 2
    assert result.category_count == 0

    tag_map = {row[0]: i for i, row in enumerate(payload["tags"])}
    by_orig = {row[0]: row for row in payload["entries"]}
    assert "Filtered Category Post" not in by_orig
    assert "RawRSSCategory" not in json.dumps(payload, ensure_ascii=False)

    canon_row = by_orig["Canonical Tag Post"]
    assert canon_row[1] == "规范标签文章"
    assert canon_row[3] == "https://engineering.fb.com/canonical-post/"
    assert canon_row[4] == "2026-12-06"
    assert set(canon_row[6]) == {tag_map["PostgreSQL"], tag_map["性能优化"]}
    assert by_orig["Unsafe Protocol Post"][3] == ""


def test_browse_index_sort_order_stable():
    base = dict(
        title="",
        source_id="alpha",
        first_seen_at=FIRST,
        backfill=False,
        summary=None,
        categories=(),
        filter_reason=None,
    )
    entries = [
        EntryRecord(url="https://example.com/a", published_at="", **base),
        EntryRecord(
            url="https://example.com/b",
            published_at="2026-12-08T00:00:00Z",
            **base,
        ),
        EntryRecord(
            url="https://example.com/c",
            published_at="2026-12-06T00:00:00Z",
            **base,
        ),
    ]
    ordered = sort_browse_entries(entries)
    assert [entry.url for entry in ordered] == [
        "https://example.com/b",
        "https://example.com/a",
        "https://example.com/c",
    ]


def test_source_type_icons_monograms_and_relative_paths(tmp_path):
    from blog_aggregator.catalog import Source

    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    sources = (
        Source(
            id="netflix",
            name="Netflix TechBlog",
            kind="feed",
            url="https://netflixtechblog.com/feed",
            link_base="https://netflixtechblog.com/",
            source_type="company",
        ),
        Source(
            id="custom-team",
            name="Custom Eng",
            kind="feed",
            url="https://custom.example.com/feed",
            link_base="https://custom.example.com/",
            source_type="company",
        ),
        Source(
            id="dave-cheney",
            name="Dave Cheney",
            kind="feed",
            url="https://dave.cheney.net/feed",
            link_base="https://dave.cheney.net/",
            source_type="individual",
        ),
        Source(
            id="solo-dev",
            name=".Solo Dev",
            kind="feed",
            url="https://solo.example.com/feed",
            link_base="https://solo.example.com/",
            source_type="individual",
        ),
    )
    with Store(db_path) as store:
        for sid, title, dt in (
            ("netflix", "Netflix Post", "2026-12-07T00:00:00Z"),
            ("custom-team", "Custom Team Post", "2026-12-06T00:00:00Z"),
            ("dave-cheney", "Dave Post", "2026-12-05T00:00:00Z"),
            ("solo-dev", "Solo Post", "2026-12-04T00:00:00Z"),
        ):
            store.save_source_result(
                sid,
                [Entry(title, f"https://example.com/{sid}/1", dt, sid)],
                fetched_at=FIRST,
            )

    build_site(db_path, out_dir, sources=sources)

    # Local icon files copied only for sources present in catalog
    assert (out_dir / "icons" / "netflix.png").is_file()
    assert (out_dir / "icons" / "dave-cheney.png").is_file()
    assert not (out_dir / "icons" / "custom-team.png").exists()
    assert not (out_dir / "icons" / "shopify.png").exists()

    zh_home = (out_dir / "index.html").read_text(encoding="utf-8")
    en_home = (out_dir / "en" / "index.html").read_text(encoding="utf-8")
    zh_sources = (out_dir / "sources" / "index.html").read_text(encoding="utf-8")
    en_sources = (out_dir / "en" / "sources" / "index.html").read_text(
        encoding="utf-8"
    )
    zh_detail = (out_dir / "sources" / "netflix.html").read_text(encoding="utf-8")
    en_detail = (out_dir / "en" / "sources" / "netflix.html").read_text(
        encoding="utf-8"
    )

    assert 'src="./icons/netflix.png"' in zh_home
    assert 'src="../icons/netflix.png"' in en_home
    assert 'src="../icons/netflix.png"' in zh_sources
    assert 'src="../../icons/netflix.png"' in en_sources
    assert 'src="../icons/netflix.png"' in zh_detail
    assert 'src="../../icons/netflix.png"' in en_detail

    assert re.search(
        r'class="source-monogram[^"]*" aria-hidden="true">\s*C\s*<',
        zh_home,
    )
    assert re.search(
        r'class="source-monogram[^"]*" aria-hidden="true">\s*S\s*<',
        zh_home,
    )

    assert "公司团队" in zh_home and "个人博客" in zh_home
    assert "Teams" in en_home and "Indie" in en_home
    assert re.search(r'data-type-badge="company"[^>]*>\s*公司\s*</a>', zh_home)
    assert re.search(r'data-type-badge="individual"[^>]*>\s*个人\s*</a>', zh_home)
    assert re.search(r'data-type-badge="company"[^>]*>\s*Team\s*</a>', en_home)
    assert re.search(r'data-type-badge="individual"[^>]*>\s*Indie\s*</a>', en_home)
    assert 'data-source-type="company"' in zh_sources
    assert 'data-source-type="individual"' in zh_sources

    payload = json.loads(
        (out_dir / "data" / "entries.json").read_text(encoding="utf-8")
    )
    by_id = {row[0]: row for row in payload["sources"]}
    assert by_id["netflix"][3:] == ["company", 1]
    assert by_id["custom-team"][3:] == ["company", 0]
    assert by_id["dave-cheney"][3:] == ["individual", 1]
    assert by_id["solo-dev"][3:] == ["individual", 0]


def test_links_safe_href_page_names_and_source_sort():
    root = links_for("zh", "root")
    assert root.index_json == "./data/entries.json"
    assert root.icons_prefix == "./icons/"
    assert root.feed_rss == "./feed/rss/zh.xml"
    assert root.subscribe_href == "./subscribe/"
    english_sources = links_for("en", "sources")
    assert english_sources.index_json == "../../data/entries.json"
    assert english_sources.feed_atom == "../../feed/atom/en.xml"
    assert english_sources.home_href == "../"
    subscribed = links_for("en", "subscribe")
    assert subscribed.home_href == "../"
    assert subscribed.sources_href == "../sources/"
    assert subscribed.feed_json == "../../feed/json/en.json"

    assert safe_href("https://example.com/a") == "https://example.com/a"
    assert safe_href(" http://example.com/b ") == "http://example.com/b"
    assert safe_href("javascript:alert(1)") is None
    assert safe_href("ftp://example.com/c") is None
    assert safe_href("/relative") is None
    assert safe_href("") is None
    assert safe_href(None) is None

    assert _page_stem("../weird id") == "weird-id"
    assert _source_page_names(["a/b", "a b"]) == {
        "a/b": "a-b.html",
        "a b": "a-b-2.html",
    }

    base = dict(
        title="",
        source_id="alpha",
        backfill=False,
        summary=None,
        categories=(),
        filter_reason=None,
    )
    ordered = sort_source_entries(
        [
            EntryRecord(
                url="https://example.com/old",
                published_at="2026-12-01T00:00:00Z",
                first_seen_at=FIRST,
                **base,
            ),
            EntryRecord(
                url="https://example.com/new",
                published_at="2026-12-08T00:00:00Z",
                first_seen_at=FIRST,
                **base,
            ),
        ]
    )
    assert [entry.url for entry in ordered] == [
        "https://example.com/new",
        "https://example.com/old",
    ]


_HTML_CACHE_URLS = (
    "/",
    "/index.html",
    "/browse",
    "/browse.html",
    "/en/",
    "/en/index.html",
    "/en/browse",
    "/en/browse.html",
    "/sources/",
    "/sources/index.html",
    "/sources/netflix",
    "/sources/netflix.html",
    "/en/sources/",
    "/en/sources/index.html",
    "/en/sources/alpha",
    "/en/sources/alpha.html",
    "/subscribe",
    "/subscribe/",
    "/subscribe/index.html",
    "/en/subscribe",
    "/en/subscribe/",
    "/en/subscribe/index.html",
)


def test_headers_use_one_astro_cache_rule(tmp_path):
    assert HTML_CACHE_CONTROL == (
        "public, max-age=300, stale-while-revalidate=3600"
    )
    assert ENTRIES_CACHE_CONTROL == (
        "public, max-age=1800, stale-while-revalidate=86400"
    )
    assert HASHED_ASSET_CACHE_CONTROL == (
        "public, max-age=31536000, immutable"
    )
    assert ICON_CACHE_CONTROL == (
        "public, max-age=604800, stale-while-revalidate=2592000"
    )
    text = render_headers()
    header_paths = {
        line.strip() for line in text.splitlines() if line.startswith("/")
    }
    assert "/_astro/*" in header_paths
    assert "/*.js" not in header_paths
    assert "/*.css" not in header_paths
    assert not any(path.startswith("/style.") for path in header_paths)
    assert not any(path.startswith("/app.") for path in header_paths)

    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    build_site(db_path, out_dir, sources=())
    assert not list(out_dir.glob("*.css"))
    assert not list(out_dir.glob("*.js"))
    assert list(out_dir.rglob("_headers")) == [out_dir / "_headers"]

    pages = {
        out_dir / "index.html": ("./", False),
        out_dir / "browse.html": ("./", True),
        out_dir / "en" / "index.html": ("../", False),
        out_dir / "en" / "browse.html": ("../", True),
        out_dir / "sources" / "index.html": ("../", False),
        out_dir / "en" / "sources" / "index.html": ("../../", False),
        out_dir / "subscribe" / "index.html": ("../", False),
        out_dir / "en" / "subscribe" / "index.html": ("../../", False),
    }
    for path, (prefix, is_browse) in pages.items():
        page = path.read_text(encoding="utf-8")
        assert f'"{prefix}_astro/' in page or f"'{prefix}_astro/" in page
        assert '"/_astro/' not in page
        assert "'/_astro/" not in page
        if is_browse:
            assert "astro-island" not in page
            assert 'type="module"' not in page
            assert "component-url" not in page
    relative_links(out_dir)

    rules = _header_rules((out_dir / "_headers").read_text(encoding="utf-8"))
    assert len(rules) <= 100
    assert len({path for path, _ in rules}) == len(rules)
    assert ARCHIVE_CACHE_CONTROL == (
        "public, max-age=3600, stale-while-revalidate=86400"
    )
    assert {value for _, value in rules} == {
        HTML_CACHE_CONTROL,
        ENTRIES_CACHE_CONTROL,
        HASHED_ASSET_CACHE_CONTROL,
        ICON_CACHE_CONTROL,
        ARCHIVE_CACHE_CONTROL,
    }
    assert len(rules) < 100
    assert sum(path == "/_astro/*" for path, _ in rules) == 1

    expected = {url: HTML_CACHE_CONTROL for url in _HTML_CACHE_URLS}
    expected["/data/entries.json"] = ENTRIES_CACHE_CONTROL
    expected["/_astro/client.js"] = HASHED_ASSET_CACHE_CONTROL
    expected["/icons/example.png"] = ICON_CACHE_CONTROL
    for url, cache_control in expected.items():
        matched = _matching_headers(rules, url)
        assert len(matched) == 1, url
        assert matched[0][1] == cache_control, url

    probed = set(expected)
    for path in out_dir.rglob("*"):
        if not path.is_file() or path.name == "_headers":
            continue
        probed.add("/" + path.relative_to(out_dir).as_posix())
        if path.name == "index.html":
            parent = path.parent.relative_to(out_dir).as_posix()
            probed.add("/" if parent == "." else f"/{parent}/")
    for url in probed:
        assert len(_matching_headers(rules, url)) <= 1, url


def test_subscribe_pages_manifest_nav_sitemap_and_headers(tmp_path):
    from blog_aggregator.syndication import (
        ARCHIVE_SPECS,
        SUBSCRIBE_PAGE_FILES,
        subscribe_links,
        subscribe_manifest,
    )

    origin = "https://custom.pages.example"
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    with Store(db_path) as store:
        store.save_source_result(
            "netflix",
            [
                Entry(
                    "Distributed Cache Post",
                    "https://netflixtechblog.com/cache",
                    "2026-12-07T08:00:00Z",
                    "Netflix TechBlog",
                )
            ],
            fetched_at=THIRD,
        )

    build_site(db_path, out_dir, sources=(source_by_id("netflix"),), site_origin=origin)

    zh_sub_path = out_dir / SUBSCRIBE_PAGE_FILES["zh"]
    en_sub_path = out_dir / SUBSCRIBE_PAGE_FILES["en"]
    assert zh_sub_path.is_file()
    assert en_sub_path.is_file()

    zh_home = (out_dir / "index.html").read_text(encoding="utf-8")
    en_home = (out_dir / "en" / "index.html").read_text(encoding="utf-8")
    zh_sub = zh_sub_path.read_text(encoding="utf-8")
    en_sub = en_sub_path.read_text(encoding="utf-8")

    # Navigation entries & bilingual switching
    assert 'href="./subscribe/"' in zh_home
    assert "订阅 / AI" in zh_home
    assert 'href="./subscribe/"' in en_home
    assert "Subscribe / AI" in en_home
    assert 'href="../en/subscribe/"' in zh_sub
    assert 'href="../../subscribe/"' in en_sub
    assert 'href="../"' in zh_sub
    assert 'href="../sources/"' in zh_sub
    assert 'href="../"' in en_sub
    assert 'href="../sources/"' in en_sub

    # Single source of truth from syndication manifest & archive specs
    manifest = subscribe_manifest(origin)
    for link in subscribe_links():
        if link.group == "page":
            continue
        expected_url = link.url(origin)
        assert expected_url in zh_sub, link.id
        assert expected_url in en_sub, link.id
    for spec in ARCHIVE_SPECS:
        for key in ("path_md", "path_md_en", "path_json"):
            expected_tpl = origin + str(spec[key])
            assert expected_tpl in zh_sub
            assert expected_tpl in en_sub
    assert manifest["origin"] == origin
    assert origin in zh_sub
    assert "https://blog-aggregator.pages.dev" not in zh_sub

    # Island props stay small: tag URLs live in static HTML, not the island payload.
    for doc in (zh_sub, en_sub):
        matched = re.search(r'<astro-island\b[^>]*\sprops="([^"]*)"', doc)
        assert matched is not None
        assert "digest-tag-" not in matched.group(1)
        assert len(matched.group(1)) < 20000

    # Reader hygiene on subscribe pages
    for doc in (zh_sub, en_sub):
        for term in FORBIDDEN_READER_TERMS:
            assert term not in doc
        assert "Archived" not in doc
        assert "Pending" not in doc

    # Sitemap includes both subscribe pages automatically
    sitemap = (out_dir / "sitemap.xml").read_text(encoding="utf-8")
    assert f"<loc>{origin}/subscribe/</loc>" in sitemap
    assert f"<loc>{origin}/en/subscribe/</loc>" in sitemap

    # Zero broken relative links across entire site
    relative_links(out_dir)

    # _headers compliance: no duplicates, no CORS, exact match for subscribe paths
    headers_text = (out_dir / "_headers").read_text(encoding="utf-8")
    rules = _header_rules(headers_text)
    assert len(rules) == len({p for p, _ in rules})
    assert len(rules) <= 100
    for url in (
        "/subscribe",
        "/subscribe/",
        "/subscribe/index.html",
        "/en/subscribe",
        "/en/subscribe/",
        "/en/subscribe/index.html",
    ):
        matched = _matching_headers(rules, url)
        assert len(matched) == 1, url
        assert matched[0][1] == HTML_CACHE_CONTROL, url


