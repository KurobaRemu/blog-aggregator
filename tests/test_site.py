import hashlib
import html
import json
import re
import shutil
import subprocess
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import quote, urlsplit

from blog_aggregator import cli
from blog_aggregator.catalog import (
    SOURCES,
    Source,
    apply_category_filters,
    parse_source_body,
    source_by_id,
)
from blog_aggregator.collect import run_collect
from blog_aggregator.models import Entry
from blog_aggregator.site import (
    APP_JS,
    ENTRIES_CACHE_CONTROL,
    HASHED_ASSET_CACHE_CONTROL,
    HTML_CACHE_CONTROL,
    ARCHIVE_CACHE_CONTROL,
    ICON_CACHE_CONTROL,
    INITIAL_FEED_LIMIT,
    PLAIN_ASSET_CACHE_CONTROL,
    STYLE_CSS,
    EntryRecord,
    _build_name_table,
    _normalize_name,
    build_site,
    render_headers,
    sort_browse_entries,
    sort_home_entries,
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


def build(db_path: Path, out_dir: Path, verdicts: Path | None = None):
    return build_site(db_path, out_dir, verdicts_path=verdicts)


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
                assert parts.scheme in {"http", "https"}
                continue
            assert not parts.fragment
            target = (html_file.parent / parts.path).resolve()
            if parts.path.endswith("/"):
                target = target / "index.html"
            assert target.is_file(), f"{html_file} 的链接无法解析: {href}"


def entries_payload(out_dir: Path) -> dict:
    return json.loads(
        (out_dir / "data" / "entries.json").read_text(encoding="utf-8")
    )


def node_binary() -> str | None:
    return shutil.which("node")


def fingerprinted_assets(out_dir: Path) -> tuple[Path, Path]:
    css = sorted(out_dir.glob("style.*.css"))
    js = sorted(out_dir.glob("app.*.js"))
    assert len(css) == 1, css
    assert len(js) == 1, js
    assert re.fullmatch(r"style\.[0-9a-f]{8}\.css", css[0].name)
    assert re.fullmatch(r"app\.[0-9a-f]{8}\.js", js[0].name)
    assert {path.name for path in out_dir.glob("*.css")} == {css[0].name}
    assert {path.name for path in out_dir.glob("*.js")} == {js[0].name}
    return css[0], js[0]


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

    result = build(db_path, out_dir)

    backfill_titles = [
        html.escape(entry.title, quote=True) for entry in fixture_entries(source)
    ]
    assert result.home_entries == len(backfill_titles) + 2
    assert (out_dir / "index.html").is_file()
    assert (out_dir / "en" / "index.html").is_file()
    css_path, js_path = fingerprinted_assets(out_dir)
    assert not (out_dir / "style.css").exists()
    assert not (out_dir / "app.js").exists()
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
    css = css_path.read_text(encoding="utf-8")
    assert f'href="./{css_path.name}"' in index
    assert f'src="./{js_path.name}"' in index
    assert f'href="../{css_path.name}"' in page
    assert f'src="../{js_path.name}"' in page

    # Palette & Theme System checks
    for token in ("#FAF9F5", "#121210", "#8C3B1F", "#D98A63"):
        assert token in css
    assert 'data-theme="dark"' in css
    assert "prefers-color-scheme: dark" in css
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

    # 8-domain sidebar + mobile drawer + swipeable rail
    assert 'class="sidebar"' in index
    assert 'class="domain-rail"' in index
    assert 'id="tag-drawer"' in index
    for group_zh, _tags in CANONICAL_GROUPS:
        assert group_zh in index
    for tag in CANONICAL_TAGS:
        assert f'data-tag-btn="{html.escape(tag, quote=True)}"' in index

    assert f"{result.home_entries:,} 篇 · {result.source_pages:,} 源" in index
    assert 'href="./sources/netflix.html"' in index
    assert 'href="./sources/index.html"' in index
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
    assert '<h2 class="date-heading">2026-12-09</h2>' in index
    assert '<h2 class="date-heading">更早</h2>' in index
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
    assert '<p class="empty-state">暂无可展示的文章。</p>' in index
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
            assert html.escape(entry.title, quote=True) in index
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

    build(db_path, out_dir, verdicts_path)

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
    assert FIRST in page
    assert "HTTP 503" in page
    assert "← 来源目录" in page
    for entry in entries:
        assert html.escape(entry.title, quote=True) in page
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
        assert "<img src=x" not in document
        assert 'href="javascript:' not in document
        assert unsafe_url not in document
    assert html.escape(malicious_title, quote=True) in index
    assert f'href="{html.escape(query_url, quote=True)}"' in index
    assert html.escape(filtered_title, quote=True) in page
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

    exit_code = cli.main(
        [
            "build",
            "--db",
            str(db_path),
            "--out",
            str(out_dir),
            "--verdicts",
            str(tmp_path / "missing-verdicts.jsonl"),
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

    css_path, js_path = fingerprinted_assets(out_dir)
    css_name, js_name = css_path.name, js_path.name
    assert f'href="./{css_name}"' in index
    assert f'src="./{js_name}"' in index
    assert 'href="./sources/index.html"' in index
    assert f'href="../{css_name}"' in sources_index
    assert 'href="../index.html"' in sources_index
    assert 'href="./netflix.html"' in sources_index
    assert f'href="../{css_name}"' in source_page
    assert 'href="../index.html"' in source_page
    assert 'href="./index.html"' in source_page

    # /browse.html and /en/browse.html lightweight query-preserving redirects
    for redirect_doc in (zh_browse, en_browse):
        assert "window.location.search" in redirect_doc
        assert 'window.location.replace(target)' in redirect_doc
        assert 'href="./index.html"' in redirect_doc
        assert 'http-equiv="refresh"' in redirect_doc

    for document in (index, sources_index, source_page):
        assert str(tmp_path) not in document
        assert "file://" not in document

    handler = SimpleHTTPRequestHandler.__new__(SimpleHTTPRequestHandler)
    handler.directory = str(out_dir)
    for url_path in (
        "/",
        f"/{css_name}",
        f"/{js_name}",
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

    html_files = sorted(out_dir.rglob("*.html"))
    assert len(html_files) == 2 * (len(SOURCES) + 4)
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


def test_app_js_syntax_and_safety(tmp_path):
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    build_site(db_path, out_dir, sources=())
    script_path = fingerprinted_assets(out_dir)[1]
    script = script_path.read_text(encoding="utf-8")

    assert "BATCH_SIZE = 40" in script
    assert "IntersectionObserver" in script
    assert "history.replaceState" in script
    assert "document.createElement" in script
    assert "textContent" in script
    assert "innerHTML" not in script
    assert "/^https?:\\/\\//i" in script
    assert 'rel = "noopener noreferrer"' in script
    assert "ba_theme" in script
    relative_links(out_dir)

    node = node_binary()
    if node is None:
        return
    subprocess.run(
        [node, "--check", str(script_path)],
        check=True,
        capture_output=True,
    )


def test_app_js_filtering_pagination_shortcuts_and_theme_with_node(tmp_path):
    node = node_binary()
    if node is None:
        return
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    verdicts_path = tmp_path / "verdicts.jsonl"
    with Store(db_path) as store:
        store.save_source_result(
            "alpha",
            [
                Entry(
                    "Distributed Raft Notes",
                    "https://example.com/raft",
                    "2026-12-07T00:00:00Z",
                    "Alpha",
                ),
                Entry(
                    "PostgreSQL Vacuum Deep Dive",
                    "https://example.com/pg",
                    "2026-12-06T00:00:00Z",
                    "Alpha",
                ),
            ],
            fetched_at=FIRST,
        )
        store.save_source_result(
            "beta",
            [
                Entry(
                    "React Compiler Internals",
                    "https://example.com/react",
                    "2026-12-05T00:00:00Z",
                    "Beta",
                ),
            ],
            fetched_at=SECOND,
        )
    verdicts_path.write_text(
        verdict_lines(
            {
                "url": "https://example.com/raft",
                "verdict": "keep",
                "topics": ["分布式系统", "PostgreSQL"],
                "title_zh": "分布式 Raft 笔记",
            },
            {
                "url": "https://example.com/pg",
                "verdict": "keep",
                "topics": ["PostgreSQL"],
            },
            {
                "url": "https://example.com/react",
                "verdict": "keep",
                "topics": ["React"],
            },
        ),
        encoding="utf-8",
    )
    build_site(db_path, out_dir, verdicts_path=verdicts_path, sources=())
    payload = json.dumps(entries_payload(out_dir), ensure_ascii=False)
    probe = tmp_path / "probe.js"
    probe.write_text(
        APP_JS.replace(
            "    fetch(indexUrl)",
            "    var PAYLOAD = "
            + payload
            + ";\n    fetch = function () {"
            " return Promise.resolve({ok: true, json: function () {"
            " return Promise.resolve(PAYLOAD); }}); };\n"
            "    fetch(indexUrl)",
        )
        + r"""
const assert = require("node:assert/strict");
function titles() {
  return [...document.querySelectorAll("#feed-list .feed-title")]
    .map((n) => n.textContent);
}
setTimeout(() => {
  // Theme toggle
  const themeBtn = document.getElementById("theme-toggle");
  themeBtn.click();
  assert.equal(document.documentElement.dataset.theme, "dark");
  assert.equal(localStorage.getItem("ba_theme"), "dark");
  themeBtn.click();
  assert.equal(document.documentElement.dataset.theme, "light");

  // Trigger initial load-more since data-initial-count=0 in harness
  document.getElementById("feed-load-more").click();
  assert.deepEqual(titles(), [
    "分布式 Raft 笔记",
    "PostgreSQL Vacuum Deep Dive",
    "React Compiler Internals",
  ]);

  // Search query filtering + URL sync
  const search = document.getElementById("feed-search");
  search.value = "vacuum";
  search.dispatchEvent({ type: "input", target: search });
  assert.deepEqual(titles(), ["PostgreSQL Vacuum Deep Dive"]);
  assert.equal(window.location.search, "?q=vacuum");
  assert.equal(document.getElementById("active-filters").hidden, false);

  // Keyboard Esc clears active filters
  document.dispatchEvent({ type: "keydown", key: "Escape", target: document.body });
  assert.deepEqual(titles(), [
    "分布式 Raft 笔记",
    "PostgreSQL Vacuum Deep Dive",
    "React Compiler Internals",
  ]);
  assert.equal(window.location.search, "");

  // Keyboard j / k / Enter navigation
  document.dispatchEvent({ type: "keydown", key: "j", target: document.body });
  document.dispatchEvent({ type: "keydown", key: "j", target: document.body });
  const focused = document.querySelectorAll("#feed-list .feed-row.is-focused");
  assert.equal(focused.length, 1);
  assert.equal(focused[0].querySelector(".feed-title").textContent, "PostgreSQL Vacuum Deep Dive");
  document.dispatchEvent({ type: "keydown", key: "o", target: document.body });
  assert.deepEqual(global.__openedUrls, ["https://example.com/pg"]);

  // Clicking a tag pill toggles tag filter
  const tagBtn = document.querySelector('#feed-list .tag-pill[data-tag="PostgreSQL"]');
  tagBtn.click();
  assert.deepEqual(titles(), ["分布式 Raft 笔记", "PostgreSQL Vacuum Deep Dive"]);
  assert.match(window.location.search, /tag=PostgreSQL/);

  // Multi-tag AND filter
  const secondTag = document.querySelector('#feed-list .tag-pill[data-tag="分布式系统"]');
  secondTag.click();
  assert.deepEqual(titles(), ["分布式 Raft 笔记"]);

  // Mobile drawer open/close locks and unlocks body scroll
  document.getElementById("mobile-tags-btn").click();
  assert.equal(document.getElementById("tag-drawer").hidden, false);
  assert.equal(document.body.classList.contains("drawer-open"), true);
  document.dispatchEvent({ type: "keydown", key: "Escape", target: document.body });
  assert.equal(document.getElementById("tag-drawer").hidden, true);
  assert.equal(document.body.classList.contains("drawer-open"), false);

  console.log("NODE_FEED_OK");
}, 0);
""",
        encoding="utf-8",
    )
    result = subprocess.run(
        [node, str(Path(__file__).parent / "dom_harness.js"), str(probe)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "NODE_FEED_OK" in result.stdout


def test_app_js_batches_40_entries_per_step(tmp_path):
    node = node_binary()
    if node is None:
        return
    payload_obj = {
        "version": 3,
        "generated_at": "2026-12-07T00:00:00Z",
        "sources": [["alpha", "Alpha", "alpha.html"]],
        "domains": [
            {
                "id": "data",
                "zh": "数据与存储",
                "en": "Data & Storage",
                "short_zh": "数据存储",
                "short_en": "Data",
                "tags": [0],
            }
        ],
        "tags": [["PostgreSQL", "PostgreSQL", 95]],
        "entries": [
            [
                f"Post {i}",
                "",
                "",
                f"https://example.com/{i}",
                "2026-12-07",
                0,
                [0],
                4,
            ]
            for i in range(95)
        ],
    }
    payload = json.dumps(payload_obj, ensure_ascii=False)
    probe = tmp_path / "batch_probe.js"
    probe.write_text(
        'window.location.search = "?domain=data";\n'
        + APP_JS.replace(
            "    fetch(indexUrl)",
            "    var PAYLOAD = "
            + payload
            + ";\n    fetch = function () {"
            " return Promise.resolve({ok: true, json: function () {"
            " return Promise.resolve(PAYLOAD); }}); };\n"
            "    fetch(indexUrl)",
        )
        + r"""
const assert = require("node:assert/strict");
setTimeout(() => {
  const list = document.getElementById("feed-list");
  assert.equal(list.querySelectorAll(".feed-row").length, 40);
  assert.equal(document.getElementById("feed-load-more").hidden, false);
  document.getElementById("feed-load-more").click();
  assert.equal(list.querySelectorAll(".feed-row").length, 80);
  document.getElementById("feed-load-more").click();
  assert.equal(list.querySelectorAll(".feed-row").length, 95);
  assert.equal(document.getElementById("feed-load-more").hidden, true);
  assert.equal(document.getElementById("feed-end").hidden, false);
  // Same-date entries merge into a single date-group heading
  assert.equal(list.querySelectorAll(".date-group").length, 1);
  console.log("BATCH_40_OK");
}, 0);
""",
        encoding="utf-8",
    )
    result = subprocess.run(
        [node, str(Path(__file__).parent / "dom_harness.js"), str(probe)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "BATCH_40_OK" in result.stdout


def test_hidden_attribute_overrides_author_display():
    """来源卡片和窄屏健康行的 display 不能盖掉 hidden。"""
    assert re.search(
        r"\[hidden\]\s*\{\s*display:\s*none\s*!important\s*;\s*\}",
        STYLE_CSS,
    )


def test_app_js_sources_tabs_and_search_with_node(tmp_path):
    node = node_binary()
    if node is None:
        return
    probe = tmp_path / "sources_probe.js"
    probe.write_text(
        r"""
const { Node, reg, registry, body, feedApp } = global.__domHelpers;
// Remove feedApp so only initTheme & initSources execute
body.removeChild(feedApp);
delete registry["feed-app"];
window.location.pathname = "/sources/index.html";
registry["lang-switch"].setAttribute("data-lang-base", "../en/sources/index.html");

const srcApp = reg("sources-app", "div", body);
const tabDir = new Node("button");
tabDir.setAttribute("data-tab", "directory");
const tabHealth = new Node("button");
tabHealth.setAttribute("data-tab", "health");
srcApp.appendChild(tabDir);
srcApp.appendChild(tabHealth);
const typeAll = new Node("button");
typeAll.setAttribute("data-source-type-btn", "");
const typeComp = new Node("button");
typeComp.setAttribute("data-source-type-btn", "company");
const typeInd = new Node("button");
typeInd.setAttribute("data-source-type-btn", "individual");
srcApp.appendChild(typeAll);
srcApp.appendChild(typeComp);
srcApp.appendChild(typeInd);
const search = reg("source-search", "input", srcApp);
const panelDir = reg("panel-directory", "section", srcApp);
const panelHealth = reg("panel-health", "section", srcApp);
panelHealth.hidden = true;
const emptyDir = reg("sources-empty-dir", "p", srcApp);
emptyDir.hidden = true;
const emptyHealth = reg("sources-empty-health", "p", srcApp);
emptyHealth.hidden = true;

for (const [name, hay, st] of [
  ["Netflix", "netflix tech", "company"],
  ["Stripe", "stripe payments", "company"],
  ["Dave Cheney", "dave cheney go", "individual"],
]) {
  const card = new Node("article");
  card.setAttribute("data-source-item", "");
  card.setAttribute("data-source-type", st);
  card.setAttribute("data-search", hay);
  card.textContent = name;
  panelDir.appendChild(card);
  const row = new Node("tr");
  row.setAttribute("data-source-item", "");
  row.setAttribute("data-source-type", st);
  row.setAttribute("data-search", hay);
  panelHealth.appendChild(row);
}
"""
        + APP_JS
        + r"""
const assert = require("node:assert/strict");
assert.equal(panelDir.hidden, false);
assert.equal(panelHealth.hidden, true);
tabHealth.click();
assert.equal(panelDir.hidden, true);
assert.equal(panelHealth.hidden, false);
assert.equal(window.location.search, "?tab=health");
assert.equal(
  document.getElementById("lang-switch").getAttribute("href"),
  "../en/sources/index.html?tab=health"
);
tabDir.click();
assert.equal(panelDir.hidden, false);
assert.equal(window.location.search, "");

search.value = "stripe";
search.dispatchEvent({ type: "input", target: search });
const visibleCards = panelDir.querySelectorAll("[data-source-item]").filter((n) => !n.hidden);
assert.equal(visibleCards.length, 1);
assert.equal(visibleCards[0].textContent, "Stripe");
assert.equal(emptyDir.hidden, true);

search.value = "nonexistent-xyz";
search.dispatchEvent({ type: "input", target: search });
assert.equal(emptyDir.hidden, false);

search.value = "";
search.dispatchEvent({ type: "input", target: search });
typeInd.click();
assert.equal(window.location.search, "?type=individual");
const indCards = panelDir.querySelectorAll("[data-source-item]").filter((n) => !n.hidden);
assert.equal(indCards.length, 1);
assert.equal(indCards[0].textContent, "Dave Cheney");
typeAll.click();
assert.equal(window.location.search, "");
console.log("SOURCES_TABS_OK");
""",
        encoding="utf-8",
    )
    result = subprocess.run(
        [node, str(Path(__file__).parent / "dom_harness.js"), str(probe)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "SOURCES_TABS_OK" in result.stdout


def test_app_js_sources_query_type_switches_list_counts_and_url(tmp_path):
    """从 /sources/?type=company 切类型和目录/健康 tab，列表、计数、激活态、URL 一起变。"""
    node = node_binary()
    if node is None:
        return
    probe = tmp_path / "sources_query_probe.js"
    probe.write_text(
        r"""
const { Node, reg, registry, body, feedApp } = global.__domHelpers;
body.removeChild(feedApp);
delete registry["feed-app"];
window.location.pathname = "/sources/";
window.location.search = "?type=company";
registry["lang-switch"].setAttribute("data-lang-base", "../en/sources/");

const srcApp = reg("sources-app", "div", body);
function typeBtn(val, count) {
  const btn = new Node("button");
  btn.setAttribute("data-source-type-btn", val);
  const span = new Node("span");
  span.className = "count";
  span.textContent = String(count);
  btn.appendChild(span);
  srcApp.appendChild(btn);
  return btn;
}
const typeAll = typeBtn("", 3);
const typeComp = typeBtn("company", 2);
const typeInd = typeBtn("individual", 1);
const tabDir = new Node("button");
tabDir.setAttribute("data-tab", "directory");
const tabHealth = new Node("button");
tabHealth.setAttribute("data-tab", "health");
srcApp.appendChild(tabDir);
srcApp.appendChild(tabHealth);
const panelDir = reg("panel-directory", "section", srcApp);
const panelHealth = reg("panel-health", "section", srcApp);
panelHealth.hidden = true;
const emptyDir = reg("sources-empty-dir", "p", srcApp);
emptyDir.hidden = true;
const emptyHealth = reg("sources-empty-health", "p", srcApp);
emptyHealth.hidden = true;
for (const [name, st] of [
  ["Netflix", "company"],
  ["Stripe", "company"],
  ["Dave Cheney", "individual"],
]) {
  for (const panel of [panelDir, panelHealth]) {
    const card = new Node(panel === panelDir ? "article" : "tr");
    card.setAttribute("data-source-item", "");
    card.setAttribute("data-source-type", st);
    card.setAttribute("data-search", name.toLowerCase());
    card.textContent = name;
    panel.appendChild(card);
  }
}
"""
        + APP_JS
        + r"""
const assert = require("node:assert/strict");
function visible(panel) {
  return panel.querySelectorAll("[data-source-item]").filter((n) => !n.hidden);
}
function names(panel) {
  return visible(panel).map((n) => n.textContent).sort();
}
function activeType() {
  return Array.from(srcApp.querySelectorAll("[data-source-type-btn]"))
    .filter((n) => n.classList.contains("is-active"))
    .map((n) => n.getAttribute("data-source-type-btn"));
}
function countText(btn) {
  return btn.querySelector(".count").textContent;
}

assert.deepEqual(names(panelDir), ["Netflix", "Stripe"]);
assert.deepEqual(names(panelHealth), ["Netflix", "Stripe"]);
assert.deepEqual(activeType(), ["company"]);
assert.equal(typeComp.getAttribute("aria-pressed"), "true");
assert.equal(typeAll.getAttribute("aria-pressed"), "false");
assert.equal(typeInd.getAttribute("aria-pressed"), "false");
assert.equal(window.location.search, "?type=company");
assert.equal(countText(typeAll), "3");
assert.equal(countText(typeComp), "2");
assert.equal(countText(typeInd), "1");
assert.equal(visible(panelDir).length, Number(countText(typeComp)));
assert.equal(
  document.getElementById("lang-switch").getAttribute("href"),
  "../en/sources/?type=company"
);

typeInd.click();
assert.equal(window.location.search, "?type=individual");
assert.deepEqual(names(panelDir), ["Dave Cheney"]);
assert.deepEqual(names(panelHealth), ["Dave Cheney"]);
assert.deepEqual(activeType(), ["individual"]);
assert.equal(typeInd.getAttribute("aria-pressed"), "true");
assert.equal(visible(panelDir).length, Number(countText(typeInd)));
assert.equal(countText(typeAll), "3");

typeAll.click();
assert.equal(window.location.search, "");
assert.equal(visible(panelDir).length, 3);
assert.equal(visible(panelHealth).length, 3);
assert.deepEqual(activeType(), [""]);
assert.equal(typeAll.getAttribute("aria-pressed"), "true");
assert.equal(visible(panelDir).length, Number(countText(typeAll)));

typeComp.click();
tabHealth.click();
assert.equal(window.location.search, "?type=company&tab=health");
assert.equal(panelDir.hidden, true);
assert.equal(panelHealth.hidden, false);
assert.equal(tabHealth.classList.contains("is-active"), true);
assert.equal(tabHealth.getAttribute("aria-selected"), "true");
assert.equal(tabDir.getAttribute("aria-selected"), "false");
assert.deepEqual(names(panelHealth), ["Netflix", "Stripe"]);
assert.equal(visible(panelHealth).length, Number(countText(typeComp)));

tabDir.click();
assert.equal(window.location.search, "?type=company");
assert.equal(panelDir.hidden, false);
assert.equal(panelHealth.hidden, true);
assert.equal(tabDir.classList.contains("is-active"), true);
assert.deepEqual(names(panelDir), ["Netflix", "Stripe"]);
console.log("SOURCES_QUERY_TABS_OK");
""",
        encoding="utf-8",
    )
    result = subprocess.run(
        [node, str(Path(__file__).parent / "dom_harness.js"), str(probe)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "SOURCES_QUERY_TABS_OK" in result.stdout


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

    # Editorial monogram fallback for iconless sources (leading dot stripped -> S)
    assert '<span class="source-monogram" aria-hidden="true">C</span>' in zh_home
    assert '<span class="source-monogram" aria-hidden="true">S</span>' in zh_home

    # Bilingual segmented filters & restrained type badges
    assert "公司团队" in zh_home and "个人博客" in zh_home
    assert "Teams" in en_home and "Indie" in en_home
    assert 'data-type-badge="company">公司</a>' in zh_home
    assert 'data-type-badge="individual">个人</a>' in zh_home
    assert 'data-type-badge="company">Team</a>' in en_home
    assert 'data-type-badge="individual">Indie</a>' in en_home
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


def test_app_js_source_type_filter_and_monogram_with_node(tmp_path):
    node = node_binary()
    if node is None:
        return
    payload_obj = {
        "version": 3,
        "generated_at": "2026-12-07T00:00:00Z",
        "sources": [
            ["netflix", "Netflix TechBlog", "netflix.html", "company", 1],
            ["dave-cheney", "Dave Cheney", "dave-cheney.html", "individual", 0],
        ],
        "domains": [
            {
                "id": "backend",
                "zh": "后端与架构",
                "en": "Backend & Architecture",
                "short_zh": "后端架构",
                "short_en": "Backend",
                "tags": [0],
            }
        ],
        "tags": [["分布式系统", "Distributed Systems", 2]],
        "entries": [
            [
                "Netflix Distributed Post",
                "",
                "",
                "https://example.com/1",
                "2026-12-07",
                0,
                [0],
                4,
            ],
            [
                "Dave Go Post",
                "",
                "",
                "https://example.com/2",
                "2026-12-06",
                1,
                [0],
                4,
            ],
        ],
    }
    payload = json.dumps(payload_obj, ensure_ascii=False)
    probe = tmp_path / "type_probe.js"
    probe.write_text(
        r"""
const { Node, feedApp } = global.__domHelpers;
feedApp.setAttribute("data-icons-prefix", "../icons/");
const btnAll = new Node("button");
btnAll.setAttribute("data-type-btn", "");
const btnComp = new Node("button");
btnComp.setAttribute("data-type-btn", "company");
const btnInd = new Node("button");
btnInd.setAttribute("data-type-btn", "individual");
feedApp.appendChild(btnAll);
feedApp.appendChild(btnComp);
feedApp.appendChild(btnInd);
window.location.search = "?type=company";
"""
        + APP_JS.replace(
            "    fetch(indexUrl)",
            "    var PAYLOAD = "
            + payload
            + ";\n    fetch = function () {"
            " return Promise.resolve({ok: true, json: function () {"
            " return Promise.resolve(PAYLOAD); }}); };\n"
            "    fetch(indexUrl)",
        )
        + r"""
const assert = require("node:assert/strict");
setTimeout(() => {
  const list = document.getElementById("feed-list");
  const titles = () => list.querySelectorAll(".feed-title").map((n) => n.textContent);
  // Initial ?type=company filter
  assert.deepEqual(titles(), ["Netflix Distributed Post"]);
  const img = list.querySelector("img.source-icon");
  assert.ok(img);
  assert.equal(img.src, "../icons/netflix.png");

  // Switch to individual via segmented button -> renders monogram fallback
  btnInd.click();
  assert.deepEqual(titles(), ["Dave Go Post"]);
  assert.match(window.location.search, /type=individual/);
  const mono = list.querySelector(".source-monogram");
  assert.ok(mono);
  assert.equal(mono.textContent, "D");

  // Clicking active type badge toggles back to all
  const badge = list.querySelector('[data-type-badge="individual"]');
  badge.click();
  assert.deepEqual(titles(), ["Netflix Distributed Post", "Dave Go Post"]);
  assert.equal(window.location.search, "");
  console.log("TYPE_FILTER_OK");
}, 0);
""",
        encoding="utf-8",
    )
    result = subprocess.run(
        [node, str(Path(__file__).parent / "dom_harness.js"), str(probe)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "TYPE_FILTER_OK" in result.stdout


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


def test_headers_and_fingerprinted_assets(tmp_path):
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
    assert PLAIN_ASSET_CACHE_CONTROL == (
        "public, max-age=3600, stale-while-revalidate=86400"
    )

    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    build_site(db_path, out_dir, sources=())
    css_path, js_path = fingerprinted_assets(out_dir)
    assert css_path.read_text(encoding="utf-8") == STYLE_CSS
    assert js_path.read_text(encoding="utf-8") == APP_JS
    assert css_path.name == (
        "style."
        + hashlib.sha256(css_path.read_bytes()).hexdigest()[:8]
        + ".css"
    )
    assert js_path.name == (
        "app."
        + hashlib.sha256(js_path.read_bytes()).hexdigest()[:8]
        + ".js"
    )
    assert not (out_dir / "style.css").exists()
    assert not (out_dir / "app.js").exists()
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
        text = path.read_text(encoding="utf-8")
        assert f'href="{prefix}{css_path.name}"' in text
        if is_browse:
            assert js_path.name not in text
        else:
            assert f'src="{prefix}{js_path.name}"' in text
        assert "style.css" not in text
        assert "app.js" not in text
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
    assert all(path != "/vendor.js" for path, _ in rules)

    expected = {url: HTML_CACHE_CONTROL for url in _HTML_CACHE_URLS}
    expected["/data/entries.json"] = ENTRIES_CACHE_CONTROL
    expected[f"/{js_path.name}"] = HASHED_ASSET_CACHE_CONTROL
    expected[f"/{css_path.name}"] = HASHED_ASSET_CACHE_CONTROL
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


def test_plain_asset_cache_rule_does_not_overlap_hashed_files():
    script = "app.0123abcd.js"
    stylesheet = "style.89abcdef.css"
    text = render_headers(
        stylesheet=stylesheet,
        script=script,
        plain_assets=("vendor.js", "theme.css", script, "nested/skip.js"),
    )
    rules = _header_rules(text)
    assert _matching_headers(rules, "/vendor.js") == [
        ("/vendor.js", PLAIN_ASSET_CACHE_CONTROL)
    ]
    assert _matching_headers(rules, "/theme.css") == [
        ("/theme.css", PLAIN_ASSET_CACHE_CONTROL)
    ]
    assert _matching_headers(rules, f"/{script}") == [
        (f"/{script}", HASHED_ASSET_CACHE_CONTROL)
    ]
    assert _matching_headers(rules, f"/{stylesheet}") == [
        (f"/{stylesheet}", HASHED_ASSET_CACHE_CONTROL)
    ]
    assert sum(1 for path, _ in rules if path == f"/{script}") == 1
    assert all(path != "/nested/skip.js" for path, _ in rules)
    probed = [
        "/",
        "/index.html",
        "/browse",
        "/browse.html",
        "/en/",
        "/en/index.html",
        "/sources/",
        "/sources/index.html",
        "/sources/netflix.html",
        "/en/sources/alpha",
        "/data/entries.json",
        f"/{script}",
        f"/{stylesheet}",
        "/vendor.js",
        "/theme.css",
        "/icons/netflix.png",
    ]
    for url in probed:
        assert len(_matching_headers(rules, url)) <= 1, url


def test_asset_hash_changes_with_content_and_drops_stale_files(
    tmp_path, monkeypatch
):
    from blog_aggregator import site as site_module

    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    build_site(db_path, out_dir, sources=())
    first_js = fingerprinted_assets(out_dir)[1].name
    first_css = fingerprinted_assets(out_dir)[0].name
    (out_dir / "app.js").write_text("stale", encoding="utf-8")
    (out_dir / "style.css").write_text("stale", encoding="utf-8")
    (out_dir / "app.deadbeef.js").write_text("old", encoding="utf-8")
    (out_dir / "style.cafebabe.css").write_text("old", encoding="utf-8")

    monkeypatch.setattr(
        site_module,
        "APP_JS",
        site_module.APP_JS + "\n/* cache-bust */\n",
    )
    build_site(db_path, out_dir, sources=())

    css_path, js_path = fingerprinted_assets(out_dir)
    assert js_path.name != first_js
    assert css_path.name == first_css
    assert js_path.read_text(encoding="utf-8").endswith("/* cache-bust */\n")
    assert not (out_dir / "app.js").exists()
    assert not (out_dir / "style.css").exists()
    assert not (out_dir / "app.deadbeef.js").exists()
    assert not (out_dir / "style.cafebabe.css").exists()
    assert not (out_dir / first_js).exists()
    index = (out_dir / "index.html").read_text(encoding="utf-8")
    en_index = (out_dir / "en" / "index.html").read_text(encoding="utf-8")
    headers = (out_dir / "_headers").read_text(encoding="utf-8")
    assert f'src="./{js_path.name}"' in index
    assert first_js not in index
    assert f'src="../{js_path.name}"' in en_index
    assert f"/{js_path.name}\n" in headers
    assert f"/{first_js}\n" not in headers
    assert f"/{css_path.name}\n" in headers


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
    assert 'href="./subscribe/index.html"' in zh_home
    assert "订阅 / AI" in zh_home
    assert 'href="./subscribe/index.html"' in en_home
    assert "Subscribe / AI" in en_home
    assert 'href="../en/subscribe/index.html"' in zh_sub
    assert 'href="../../subscribe/index.html"' in en_sub
    assert 'href="../index.html"' in zh_sub
    assert 'href="../sources/index.html"' in zh_sub
    assert 'href="../index.html"' in en_sub
    assert 'href="../sources/index.html"' in en_sub

    # Single source of truth from syndication manifest & archive specs
    manifest = subscribe_manifest(origin)
    for link in subscribe_links():
        if link.group == "page":
            continue
        expected_url = link.url(origin)
        assert expected_url in zh_sub, link.id
        assert expected_url in en_sub, link.id
    for spec in ARCHIVE_SPECS:
        for key in ("path_md", "path_json"):
            expected_tpl = origin + str(spec[key])
            assert expected_tpl in zh_sub
            assert expected_tpl in en_sub
    assert manifest["origin"] == origin

    # Embedded manifest payload matches syndication links
    m_zh = re.search(
        r'<script type="application/json" id="subscribe-data">(.*?)</script>',
        zh_sub,
        re.DOTALL,
    )
    assert m_zh is not None
    embedded = json.loads(m_zh.group(1))
    assert embedded["origin"] == origin
    assert set(embedded["links"]) == {link.id for link in subscribe_links()}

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


def test_app_js_subscribe_prompt_builder_and_copy_with_node(tmp_path):
    node = node_binary()
    if node is None:
        return
    from blog_aggregator.syndication import subscribe_manifest

    origin = "https://hub.example"
    manifest = subscribe_manifest(origin)
    client_payload = {
        "origin": origin,
        "domains": [
            {"id": "ai", "zh": "AI 与机器学习", "en": "AI & Machine Learning", "short_zh": "AI / ML", "short_en": "AI & ML"},
            {"id": "infra", "zh": "基础设施与云原生", "en": "Infra & Cloud Native", "short_zh": "基础设施", "short_en": "Infra"},
        ],
        "links": {
            str(item["id"]): {
                "url": item["url"],
                "path": item["path"],
                "media_type": str(item["media_type"]).split(";", 1)[0],
                "label_zh": item["label_zh"],
                "label_en": item["label_en"],
            }
            for item in manifest["links"]
        },
    }
    probe = tmp_path / "subscribe_probe.js"
    probe.write_text(
        "const { Node, reg, registry, body, feedApp } = global.__domHelpers;\n"
        "body.removeChild(feedApp);\n"
        'delete registry["feed-app"];\n'
        "const copied = [];\n"
        'Object.defineProperty(global, "navigator", { value: { clipboard: { writeText: (t) => { copied.push(t); return Promise.resolve(); } } }, configurable: true });\n'
        'const subApp = reg("subscribe-app", "div", body);\n'
        'const dataNode = reg("subscribe-data", "script", subApp);\n'
        "dataNode.textContent = " + json.dumps(json.dumps(client_payload, ensure_ascii=False)) + ";\n"
        r"""
function mkBtn(parent, attr, val) {
  const b = new Node("button");
  b.setAttribute(attr, val);
  parent.appendChild(b);
  return b;
}
const pAll = mkBtn(subApp, "data-prompt-domain", "");
const pAi = mkBtn(subApp, "data-prompt-domain", "ai");
const pInfra = mkBtn(subApp, "data-prompt-domain", "infra");
const pMd = mkBtn(subApp, "data-prompt-format", "md");
const pJson = mkBtn(subApp, "data-prompt-format", "json");
const promptSummary = reg("prompt-summary", "span", subApp);
const promptOutput = reg("prompt-output", "textarea", subApp);
const promptCopyBtn = reg("prompt-copy-btn", "button", subApp);
promptCopyBtn.setAttribute("data-label-orig", "复制提示词");

const sAll = mkBtn(subApp, "data-builder-scope", "all");
const sCompany = mkBtn(subApp, "data-builder-scope", "company");
const sAi = mkBtn(subApp, "data-builder-scope", "ai");
const fRss = mkBtn(subApp, "data-builder-format", "rss");
const fAtom = mkBtn(subApp, "data-builder-format", "atom");
const fJsonFeed = mkBtn(subApp, "data-builder-format", "json_feed");
const fDigestMd = mkBtn(subApp, "data-builder-format", "digest_md");
const fDigestJson = mkBtn(subApp, "data-builder-format", "digest_json");
const lZh = mkBtn(subApp, "data-builder-lang", "zh");
const lEn = mkBtn(subApp, "data-builder-lang", "en");
const builderUrl = reg("builder-url", "code", subApp);
const builderLabel = reg("builder-label", "strong", subApp);
const builderMime = reg("builder-mime", "span", subApp);
const builderHint = reg("builder-hint", "p", subApp);
const builderNote = reg("builder-note", "p", subApp);
const builderLangNote = reg("builder-lang-note", "span", subApp);
const builderCopyBtn = reg("builder-copy-btn", "button", subApp);
builderCopyBtn.setAttribute("data-label-orig", "复制地址");
const builderOpenLink = reg("builder-open-link", "a", subApp);
"""
        + APP_JS
        + r"""
const assert = require("node:assert/strict");

// Initial prompt: all domains + 48h Markdown
assert.match(promptOutput.value, /https:\/\/hub\.example\/digest\/window\/48h\.md/);
assert.match(promptOutput.value, /https:\/\/hub\.example\/llms\.txt/);
assert.match(promptOutput.value, /https:\/\/hub\.example\/digest\/fresh\.json/);

// Select AI + Infra + JSON -> switches to 7d domain JSON endpoints & dedupe
pAi.click();
pInfra.click();
pJson.click();
assert.match(promptOutput.value, /https:\/\/hub\.example\/digest\/domain\/ai\/7d\.json/);
assert.match(promptOutput.value, /https:\/\/hub\.example\/digest\/domain\/infra\/7d\.json/);
assert.match(promptOutput.value, /去重/);
assert.equal(pAll.classList.contains("is-active"), false);
assert.equal(pAi.classList.contains("is-active"), true);

// Clicking All resets back to 48h JSON
pAll.click();
assert.match(promptOutput.value, /https:\/\/hub\.example\/digest\/window\/48h\.json/);

// Custom Feed Builder: default all + rss + zh
assert.equal(builderUrl.textContent, "https://hub.example/feed/rss/zh.xml");
assert.equal(builderOpenLink.href, "https://hub.example/feed/rss/zh.xml");
assert.equal(builderNote.hidden, true);
assert.equal(builderLangNote.hidden, true);

// Switch to AI + Markdown digest -> language-agnostic digest URL
sAi.click();
fDigestMd.click();
assert.equal(builderUrl.textContent, "https://hub.example/digest/domain/ai/7d.md");
assert.equal(builderLangNote.hidden, false);
assert.equal(builderNote.hidden, true);

// Switch to Atom on AI domain -> honest fallback to AI RSS feed
fAtom.click();
assert.equal(builderUrl.textContent, "https://hub.example/feed/rss/zh/domain/ai.xml");
assert.equal(builderNote.hidden, false);

// Switch to company + JSON Feed + EN
sCompany.click();
fJsonFeed.click();
lEn.click();
assert.equal(builderUrl.textContent, "https://hub.example/feed/json/en/type/company.json");
assert.equal(builderNote.hidden, true);

// Switch to digest on company -> honest fallback to 48h digest
fDigestJson.click();
assert.equal(builderUrl.textContent, "https://hub.example/digest/window/48h.json");
assert.equal(builderNote.hidden, false);

// Copy button triggers clipboard & visual feedback
builderCopyBtn.click();
setTimeout(() => {
  assert.deepEqual(copied, ["https://hub.example/digest/window/48h.json"]);
  assert.equal(builderCopyBtn.classList.contains("is-copied"), true);
  console.log("SUBSCRIBE_UI_OK");
}, 0);
""",
        encoding="utf-8",
    )
    result = subprocess.run(
        [node, str(Path(__file__).parent / "dom_harness.js"), str(probe)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "SUBSCRIBE_UI_OK" in result.stdout



