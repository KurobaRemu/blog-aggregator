import html
import json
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
from blog_aggregator.site import build_site
from blog_aggregator.site import (
    BROWSE_JS,
    EntryRecord,
    _build_name_table,
    _normalize_name,
    sort_browse_entries,
    sort_home_entries,
)
from blog_aggregator.store import Store
from blog_aggregator.verdicts import load_verdicts

FIXTURES = Path(__file__).parent / "fixtures"
FIRST = "2026-12-06T00:00:00Z"
SECOND = "2026-12-07T00:00:00Z"
THIRD = "2026-12-08T00:00:00Z"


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
    return "\n".join(
        json.dumps(record, ensure_ascii=False) for record in records
    ) + "\n"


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
            if parts.query:
                assert parts.path.endswith("browse.html"), href
                continue
            target = (html_file.parent / parts.path).resolve()
            if parts.path.endswith("/"):
                target = target / "index.html"
            assert target.is_file(), f"{html_file} 的链接无法解析: {href}"


def browse_index(out_dir: Path) -> dict:
    return json.loads(
        (out_dir / "browse-index.json").read_text(encoding="utf-8")
    )


def names(table: list) -> dict[str, int]:
    return {_normalize_name(row[0]): index for index, row in enumerate(table)}


def node_binary() -> str | None:
    return shutil.which("node")


class LinkCollector(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag not in {"a", "link"}:
            return
        for name, value in attrs:
            if name == "href" and value:
                self.hrefs.append(value)


def test_build_creates_pages_and_home_includes_backfill(tmp_path):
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
    assert (out_dir / "style.css").is_file()
    assert (out_dir / "sources" / "index.html").is_file()
    assert (out_dir / "sources" / "netflix.html").is_file()
    assert (out_dir / "sources" / "extra-source.html").is_file()
    assert (out_dir / "sources" / "extra-failed.html").is_file()
    assert (out_dir / "sources" / "meta.html").is_file()
    assert (out_dir / "browse.html").is_file()
    assert (out_dir / "browse.js").is_file()
    assert (out_dir / "browse-index.json").is_file()
    assert not (out_dir / "tags").exists()
    assert not (out_dir / "categories").exists()
    assert result.browse_entries > 0
    assert result.tag_count == 0
    assert result.category_count >= 1

    index = (out_dir / "index.html").read_text(encoding="utf-8")
    page = (out_dir / "sources" / "netflix.html").read_text(encoding="utf-8")
    assert "Fresh Netflix Post" in index
    assert "Extra Source Post" in index
    assert '<h1>全部文章</h1>' in index
    assert f"共 {result.home_entries} 篇 · 按发布时间倒序展示全部可见文章；" in index
    assert index.count('<ol class="entries">') == 1
    assert "day-group" not in index
    assert "<script" not in index
    assert "存量" not in index
    assert "加载更多" not in index
    assert 'href="./sources/netflix.html"' in index
    assert 'href="./sources/index.html"' in index
    for title in backfill_titles:
        assert title in index
        assert title in page
    assert "存量" in page


def test_home_flat_timeline_order_and_visibility(tmp_path):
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
    assert result.browse_entries == len(expected)
    positions = [index.index(title) for title in expected]
    assert positions == sorted(positions)
    assert 'datetime="2026-12-09T00:00:00Z"' in index
    assert "<script" not in index
    assert "存量" not in index
    assert "day-group" not in index
    assert index.count('<ol class="entries">') == 1
    for title in ("Filtered Post", "Dropped Post"):
        assert title not in index
    assert "共 7 篇 · 按发布时间倒序展示全部可见文章；" in index
    for document in (index, (out_dir / "style.css").read_text(encoding="utf-8")):
        assert "day-group" not in document
        assert "day-heading" not in document
    assert "未判定" in index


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
    assert [entry.url.rsplit("/", 1)[-1] for entry in sort_home_entries(entries)] == [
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
    assert "<h1>全部文章</h1>" in index
    assert "共 0 篇 · 按发布时间倒序展示全部可见文章；" in index
    assert '<p class="empty">还没有可展示的条目。</p>' in index
    assert '<ol class="entries">' not in index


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
    assert (out_dir / "browse-index.json").is_file()


def test_filtered_and_dropped_entries_are_collapsed_with_reasons(tmp_path):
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
                        "topics": [
                            "数据库",
                            "性能优化",
                            "Redis",
                            "Git",
                        ],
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
    assert "未判定" in index
    assert "存量" not in index
    assert index.count('<ol class="entries">') == 1
    assert "day-group" not in index
    assert "<script" not in index
    assert quote("数据库", safe="") in index
    assert quote("性能优化", safe="") in index
    assert "tag=Redis" in index
    assert "tag=Git" not in index

    page = (out_dir / "sources" / "databricks.html").read_text(
        encoding="utf-8"
    )
    details_at = page.index("<details")
    assert "已过滤条目" in page
    assert "<details class=\"filtered\" open" not in page
    assert page.index("ZZZ Keep This Post") < details_at
    assert page.index("ZZZ Product Launch Post") > details_at
    assert page.index("ZZZ Drop This Post") > details_at
    assert "category:Product" in page
    assert "marketing fluff" in page
    assert "LLM drop" in page
    assert "hy4flash" in page
    assert "prompt-test-42" in page
    assert "article" in page


def test_source_pages_show_health_and_include_backfill(tmp_path):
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

    def failing(source: Source) -> list[Entry]:
        raise RuntimeError("HTTP 503")

    run_collect(
        db_path,
        sources=(source,),
        fetcher=failing,
        now=SECOND,
        max_workers=1,
    )

    build(db_path, out_dir)

    entries = fixture_entries(source)
    latest = max(entry.published_at for entry in entries if entry.published_at)
    sources_index = (out_dir / "sources" / "index.html").read_text(
        encoding="utf-8"
    )
    page = (out_dir / "sources" / "meta.html").read_text(encoding="utf-8")

    assert source.name in sources_index
    assert latest[:10] in sources_index
    assert FIRST in sources_index
    assert SECOND in sources_index
    assert "HTTP 503" in sources_index
    assert f">{len(entries)}<" in sources_index

    assert source.name in page
    assert latest[:10] in page
    assert FIRST in page
    assert SECOND in page
    assert "HTTP 503" in page
    assert f">{len(entries)}<" in page
    for entry in entries:
        assert html.escape(entry.title, quote=True) in page
    assert page.count("存量") == len(entries)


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
        assert "<script>" not in document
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


def test_cli_build_relative_links_and_local_http_serving(tmp_path):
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
    assert 'href="./style.css"' in index
    assert 'href="./sources/index.html"' in index
    assert 'href="../style.css"' in sources_index
    assert 'href="../index.html"' in sources_index
    assert 'href="./netflix.html"' in sources_index
    assert 'href="../style.css"' in source_page
    assert 'href="../index.html"' in source_page
    assert 'href="./index.html"' in source_page
    for document in (index, sources_index, source_page):
        assert str(tmp_path) not in document
        assert "file://" not in document

    # 沙箱不允许绑定本地端口，因此按 SimpleHTTPRequestHandler 的路径解析
    # 逻辑做结构断言，并校验所有页面内的相对链接都能落到真实文件。
    handler = SimpleHTTPRequestHandler.__new__(SimpleHTTPRequestHandler)
    handler.directory = str(out_dir)
    for url_path in (
        "/",
        "/style.css",
        "/sources/",
        "/sources/netflix.html",
    ):
        translated = Path(handler.translate_path(url_path))
        if url_path.endswith("/"):
            assert (translated / "index.html").is_file()
        else:
            assert translated.is_file()

    html_files = sorted(out_dir.rglob("*.html"))
    assert len(html_files) == 2 * (len(SOURCES) + 3)
    relative_links(out_dir)


def test_name_normalization_and_dictionary_table():
    assert _normalize_name("  AI   Agent ") == _normalize_name("ai agent")
    assert _normalize_name("性能优化") == "性能优化"
    from blog_aggregator.site import EntryRecord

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




def test_browse_index_filters_and_encodes_entries(tmp_path):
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
    case_item = rss_item(
        "Case Merge Post",
        "https://engineering.fb.com/case-merge-post/",
        "Sun, 06 Dec 2026 04:00:00 +0000",
        "Engineering",
    )
    chinese_item = rss_item(
        "Chinese Category Post",
        "https://engineering.fb.com/chinese-category-post/",
        "Sun, 06 Dec 2026 05:00:00 +0000",
        "性能优化",
    )
    excluded_item = rss_item(
        "Excluded Category Post",
        "https://engineering.fb.com/excluded-category-post/",
        "Sun, 06 Dec 2026 06:00:00 +0000",
        "Excluded",
    )
    drop_item = rss_item(
        "Dropped Topic Post",
        "https://engineering.fb.com/dropped-topic-post/",
        "Sun, 06 Dec 2026 07:00:00 +0000",
        "Engineering",
    )
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fetcher_with_items("meta", case_item, chinese_item, excluded_item, drop_item),
        now=SECOND,
    )
    with Store(db_path) as store:
        store.save_source_result(
            "meta",
            [
                Entry(
                    "Filtered Category Post",
                    "https://engineering.fb.com/filtered-category-post/",
                    "2026-12-06T08:00:00Z",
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
                "url": "https://engineering.fb.com/case-merge-post/",
                "verdict": "keep",
                "topics": ["PostgreSQL", "性能优化"],
            },
            {
                "url": "https://engineering.fb.com/chinese-category-post/",
                "verdict": "keep",
                "topics": ["postgresql", "POSTGRESQL"],
            },
            {
                "url": "https://engineering.fb.com/excluded-category-post/",
                "verdict": "keep",
                "topics": ["Excluded", "安全"],
            },
            {
                "url": "https://engineering.fb.com/dropped-topic-post/",
                "decision": "drop",
                "topics": ["PostgreSQL", "Dropped"],
            },
            {
                "url": fixture_entries(source)[0].url,
                "verdict": "keep",
                "topics": ["PostgreSQL"],
            },
            {
                "url": "javascript:alert(1)",
                "verdict": "keep",
                "topics": ["postgres", "Unsafe"],
            },
        ),
        encoding="utf-8",
    )

    result = build(db_path, out_dir, verdicts_path)
    index = browse_index(out_dir)

    assert index["version"] == 2
    assert set(index) == {"version", "sources", "tags", "categories", "entries"}
    sources = index["sources"]
    assert [row[0] for row in sources] == [source.id for source in SOURCES]
    assert sources[0][0] == SOURCES[0].id
    assert sources[0][1] == SOURCES[0].name
    assert all(len(row) == 3 for row in sources)
    tag_index = names(index["tags"])
    cat_index = names(index["categories"])
    assert len(index["tags"]) == result.tag_count
    assert len(index["categories"]) == result.category_count
    assert set(tag_index) == {"postgresql", "性能优化", "安全"}
    assert "dropped" not in tag_index
    assert "unsafe" not in tag_index
    assert index["tags"][tag_index["postgresql"]][0] == "PostgreSQL"
    assert index["tags"][tag_index["postgresql"]][1] == 4
    assert [row[0] for row in index["tags"]][0] == "PostgreSQL"
    assert "性能优化" in [row[0] for row in index["categories"]]
    assert index["categories"][cat_index["engineering"]][0] == "Engineering"
    for table in (index["tags"], index["categories"]):
        assert all(len(row) == 2 for row in table)
        counts = [row[1] for row in table]
        assert counts == sorted(counts, reverse=True)
        assert [
            _normalize_name(row[0]) for row in table
        ] == sorted(
            [_normalize_name(row[0]) for row in table],
            key=lambda key: (-table[[_normalize_name(r[0]) for r in table].index(key)][1], key),
        )

    entries = {row[0]: row for row in index["entries"]}
    assert len(entries) == len(index["entries"]) == result.browse_entries
    assert "Dropped Topic Post" not in entries
    assert "Filtered Category Post" not in entries
    assert "Case Merge Post" in entries
    assert "Chinese Category Post" in entries
    assert fixture_entries(source)[0].title in entries
    for row in index["entries"]:
        assert len(row) == 9
        assert row[7] == ""
        assert row[8] == ""
        assert row[2] == row[2][:10]
        assert isinstance(row[3], int) and 0 <= row[3] < len(sources)
        assert row[4] in {0, 1, 2, 3, 4, 5, 6, 7}
        assert row[1] == "" or urlsplit(row[1]).scheme in {"http", "https"}
        assert row[5] == sorted(set(row[5]))
        assert row[6] == sorted(set(row[6]))
        assert all(0 <= item < len(index["tags"]) for item in row[5])
        assert all(0 <= item < len(index["categories"]) for item in row[6])
        if not (row[4] & 4):
            assert row[5] == []
    case = entries["Case Merge Post"]
    assert case[1] == "https://engineering.fb.com/case-merge-post/"
    assert case[2] == "2026-12-06"
    assert sources[case[3]][0] == "meta"
    assert case[4] == 4
    assert set(case[5]) == {tag_index["postgresql"], tag_index["性能优化"]}
    assert case[6] == [cat_index["engineering"]]
    assert entries["Chinese Category Post"][5] == [tag_index["postgresql"]]
    assert entries["Excluded Category Post"][5] == [tag_index["安全"]]
    assert entries["Unsafe Protocol Post"][1] == ""
    assert entries["Unsafe Protocol Post"][4] == 4
    assert entries["Unsafe Protocol Post"][5] == [tag_index["postgresql"]]
    backfill = entries[fixture_entries(source)[0].title]
    assert backfill[4] == 5
    dropped_categories = entries["Chinese Category Post"][6]
    assert dropped_categories == [cat_index["性能优化"]]
    dates = [row[2] for row in index["entries"]]
    assert dates == sorted(dates, reverse=True)
    raw = (out_dir / "browse-index.json").read_text(encoding="utf-8")
    assert "性能优化" in raw
    assert '":' in raw and ',"' in raw
    assert json.dumps(index, ensure_ascii=False, separators=(",", ":")) == raw


def test_browse_index_sort_order_stable():
    from blog_aggregator.site import EntryRecord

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
        EntryRecord(url="https://example.com/b", published_at="2026-12-08T00:00:00Z", **base),
        EntryRecord(url="https://example.com/c", published_at="2026-12-06T00:00:00Z", **base),
    ]
    ordered = sort_browse_entries(entries)
    assert [entry.url for entry in ordered] == [
        "https://example.com/b",
        "https://example.com/a",
        "https://example.com/c",
    ]


def test_static_pages_have_no_scripts_and_topic_links(tmp_path):
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    verdicts_path = tmp_path / "verdicts.jsonl"
    with Store(db_path) as store:
        store.save_source_result(
            "alpha",
            [
                Entry(
                    "Alpha Post",
                    "https://example.com/alpha",
                    "2026-12-06T00:00:00Z",
                    "Alpha",
                    categories=("性能优化", "  AI  Agent "),
                )
            ],
            fetched_at=FIRST,
        )
        store.save_source_result(
            "alpha",
            [
                Entry(
                    "Alpha Topic Post",
                    "https://example.com/alpha-topic",
                    "2026-12-07T00:00:00Z",
                    "Alpha",
                    categories=("性能优化",),
                )
            ],
            fetched_at=SECOND,
        )
    verdicts_path.write_text(
        verdict_lines(
            {
                "url": "https://example.com/alpha",
                "verdict": "keep",
                "topics": ["性能优化"],
            },
            {
                "url": "https://example.com/alpha-topic",
                "verdict": "keep",
                "topics": ["性能优化"],
            }
        ),
        encoding="utf-8",
    )
    build_site(db_path, out_dir, verdicts_path=verdicts_path, sources=())
    home = (out_dir / "index.html").read_text(encoding="utf-8")
    sources_index = (out_dir / "sources" / "index.html").read_text(
        encoding="utf-8"
    )
    source_page = (out_dir / "sources" / "alpha.html").read_text(
        encoding="utf-8"
    )
    for document in (home, sources_index, source_page):
        assert "<script" not in document
        assert 'href="./browse.html">筛选与搜索</a>' in document or (
            'href="../browse.html">筛选与搜索</a>' in document
        )
        assert "按标签检索" not in document
        assert "按分类筛选" not in document
        assert "tags/" not in document
        assert "categories/" not in document
    assert "存量" not in home
    assert "day-group" not in home
    assert home.count('<ol class="entries">') == 1
    assert "<h1>全部文章</h1>" in home
    encoded = quote("性能优化", safe="")
    assert f'./browse.html?tag={encoded}' in home
    assert f'../browse.html?tag={encoded}' in source_page
    for document, expected in (
        (home, "./browse.html"),
        (sources_index, "../browse.html"),
        (source_page, "../browse.html"),
    ):
        assert f'href="{expected}"' in document
    assert 'href="./style.css"' in home
    assert 'href="../style.css"' in source_page
    assert "无 JavaScript" in home
    relative_links(out_dir)


def test_browse_html_and_js_structure(tmp_path):
    db_path = tmp_path / "entries.db"
    out_dir = tmp_path / "site"
    build_site(db_path, out_dir, sources=())
    document = (out_dir / "browse.html").read_text(encoding="utf-8")
    script = (out_dir / "browse.js").read_text(encoding="utf-8")

    assert '<script src="./browse.js" defer></script>' in document
    assert 'href="./style.css"' in document
    assert 'href="./index.html">首页</a>' in document
    assert 'href="./sources/index.html">按源浏览</a>' in document
    assert 'href="./browse.html">筛选与搜索</a>' in document
    assert "<noscript>" in document
    assert "无 JavaScript" not in document
    assert "./browse-index.json" in script
    for identifier in (
        "browse-q", "browse-tag", "browse-category", "browse-source",
        "browse-backfill", "browse-status", "browse-tag-chips",
        "browse-category-chips", "browse-more", "browse-tag-list",
        "browse-category-list",
    ):
        assert identifier in document
    assert "加载更多" in document
    for parameter in ("q", "tag", "category", "source", "backfill", "status"):
        assert parameter in script
    assert "history.replaceState" in script
    assert "document.createElement" in script
    assert "textContent" in script
    assert "innerHTML" not in script
    assert "/^https?:\\/\\//i" in script
    assert 'rel = "noopener noreferrer"' in script
    assert "PAGE_SIZE = 100" in script
    assert "共命中 " in script
    assert "无匹配条目" in script
    assert "fetch(" in script
    assert "datalist" in document
    relative_links(out_dir)

    node = node_binary()
    if node is None:
        return
    subprocess.run(
        [node, "--check", str(out_dir / "browse.js")],
        check=True,
        capture_output=True,
    )


def test_browse_js_filter_logic_with_node(tmp_path):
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
                    "Old Backfill Post",
                    "https://example.com/backfill",
                    "2026-12-05T00:00:00Z",
                    "Alpha",
                    categories=("Engineering", "Security, Identity, & Compliance"),
                ),
            ],
            fetched_at=FIRST,
        )
        store.save_source_result(
            "alpha",
            [
                Entry(
                    "Storage Engine Post",
                    "https://example.com/storage",
                    "2026-12-06T00:00:00Z",
                    "Alpha",
                    categories=("Engineering",),
                ),
                Entry(
                    "Pending Beta Post",
                    "https://example.com/pending",
                    "2026-12-07T00:00:00Z",
                    "Alpha",
                    categories=("性能优化",),
                )
            ],
            fetched_at=SECOND,
        )
    verdicts_path.write_text(
        verdict_lines(
            {
                "url": "https://example.com/storage",
                "verdict": "keep",
                "topics": ["PostgreSQL"],
            },
            {
                "url": "https://example.com/backfill",
                "verdict": "keep",
                "topics": ["PostgreSQL"],
            },
        ),
        encoding="utf-8",
    )
    build_site(db_path, out_dir, verdicts_path=verdicts_path, sources=())
    index = browse_index(out_dir)
    payload = json.dumps(index, ensure_ascii=False)
    probe = tmp_path / "probe.js"
    probe.write_text(
        BROWSE_JS.replace(
            '  fetch("./browse-index.json")',
            "  var PAYLOAD = " + payload + ";\n  fetch = function () {"
            " return Promise.resolve({ok: true, json: function () {"
            " return Promise.resolve(PAYLOAD); }}); };\n"
            '  fetch("./browse-index.json")',
        )
        + r"""
const assert = require("node:assert/strict");
function set(name, value) {
  const field = document.getElementById(name);
  if (field.type === "checkbox") {
    field.checked = value === "1";
  } else {
    field.value = value;
  }
}
function titles() {
  return [...document.querySelectorAll("#browse-results .entry-title")]
    .map((node) => node.textContent);
}
function status() {
  return document.getElementById("browse-status-bar").textContent;
}
setTimeout(() => {
  assert.deepEqual(titles(), [
    "Pending Beta Post", "Storage Engine Post", "Old Backfill Post",
  ]);
  assert.match(status(), /共命中 3 条 \/ 已显示 3 条/);
  set("browse-q", "STORAGE");
  document.getElementById("browse-form").dispatchEvent(new Event("input"));
  assert.deepEqual(titles(), ["Storage Engine Post"]);
  assert.equal(window.location.search, "?q=STORAGE");
  assert.equal(
    document.getElementById("lang-switch").getAttribute("href"),
    "./en/browse.html?q=STORAGE"
  );
  set("browse-q", "");
  set("browse-tag", "  postgresql ");
  document.getElementById("browse-form").dispatchEvent(new Event("input"));
  assert.deepEqual(titles(), ["Storage Engine Post", "Old Backfill Post"]);
  set("browse-category", "Engineering");
  document.getElementById("browse-form").dispatchEvent(new Event("input"));
  assert.deepEqual(titles(), ["Storage Engine Post", "Old Backfill Post"]);
  set("browse-backfill", "0");
  document.getElementById("browse-form").dispatchEvent(new Event("change"));
  assert.deepEqual(titles(), ["Storage Engine Post"]);
  assert.match(window.location.search, /backfill=0/);
  set("browse-status", "pending");
  document.getElementById("browse-form").dispatchEvent(new Event("change"));
  assert.deepEqual(titles(), []);
  assert.match(status(), /无匹配条目/);
  set("browse-source", "alpha");
  document.getElementById("browse-form").dispatchEvent(new Event("change"));
  assert.deepEqual(titles(), []);
  set("browse-tag", "");
  set("browse-category", "");
  set("browse-status", "all");
  document.getElementById("browse-form").dispatchEvent(new Event("change"));
  assert.deepEqual(titles(), [
    "Pending Beta Post", "Storage Engine Post",
  ]);
  document.getElementById("browse-reset").click();
  assert.deepEqual(titles(), [
    "Pending Beta Post", "Storage Engine Post", "Old Backfill Post",
  ]);
  assert.equal(window.location.search, "");
  assert.equal(
    document.getElementById("lang-switch").getAttribute("href"),
    "./en/browse.html"
  );
  set("browse-category", "Security, Identity, & Compliance");
  document.getElementById("browse-form").dispatchEvent(new Event("input"));
  assert.deepEqual(titles(), ["Old Backfill Post"]);
  document.getElementById("browse-reset").click();
  const links = [...document.querySelectorAll("#browse-results .entry-title[href]")];
  assert.equal(links.length, 3);
  for (const link of links) {
    assert.match(link.getAttribute("href"), /^https?:\/\//i);
    assert.equal(link.rel, "noopener noreferrer");
  }
  document.querySelector("#browse-results .topic").click();
  assert.equal(document.getElementById("browse-tag").value, "PostgreSQL");
  assert.match(window.location.search, /tag=PostgreSQL/);
  document.querySelector("#browse-results .category-link").click();
  assert.equal(document.getElementById("browse-category").value, "Engineering");
  console.log("NODE_PROBE_OK");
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
    assert "NODE_PROBE_OK" in result.stdout

    unknown_probe = tmp_path / "unknown_probe.js"
    unknown_probe.write_text(
        'window.location.search = "?tag=nonexistent";\n'
        + BROWSE_JS.replace(
            '  fetch("./browse-index.json")',
            "  var PAYLOAD = " + payload + ";\n  fetch = function () {"
            " return Promise.resolve({ok: true, json: function () {"
            " return Promise.resolve(PAYLOAD); }}); };\n"
            '  fetch("./browse-index.json")',
        )
        + r"""
const assert = require("node:assert/strict");
setTimeout(() => {
  assert.equal(document.getElementById("browse-tag").value, "nonexistent");
  assert.equal(document.querySelectorAll("#browse-results .entry").length, 0);
  assert.match(document.getElementById("browse-status-bar").textContent, /无匹配条目/);
  console.log("UNKNOWN_TAG_OK");
}, 0);
""",
        encoding="utf-8",
    )
    unknown_result = subprocess.run(
        [node, str(Path(__file__).parent / "dom_harness.js"), str(unknown_probe)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert unknown_result.returncode == 0, (
        unknown_result.stdout + unknown_result.stderr
    )
    assert "UNKNOWN_TAG_OK" in unknown_result.stdout


def test_browse_js_batches_large_result_set(tmp_path):
    node = node_binary()
    if node is None:
        return
    out_dir = tmp_path / "site"
    out_dir.mkdir()
    index = {
        "version": 1,
        "sources": [["alpha", "Alpha", "alpha.html"]],
        "tags": [["Storage", 250]],
        "categories": [["Engineering", 250]],
        "entries": [
            ["Post " + str(number), "https://example.com/" + str(number),
             "2026-12-06", 0, 6, [0], [0]]
            for number in range(250)
        ],
    }
    payload = json.dumps(index, ensure_ascii=False)
    probe = tmp_path / "probe.js"
    probe.write_text(
        BROWSE_JS.replace(
            '  fetch("./browse-index.json")',
            "  var PAYLOAD = " + payload + ";\n  fetch = function () {"
            " return Promise.resolve({ok: true, json: function () {"
            " return Promise.resolve(PAYLOAD); }}); };\n"
            '  fetch("./browse-index.json")',
        )
        + r"""
const assert = require("node:assert/strict");
setTimeout(() => {
  const list = document.getElementById("browse-results");
  assert.equal(list.querySelectorAll(".entry").length, 100);
  assert.match(document.getElementById("browse-status-bar").textContent,
    /共命中 250 条 \/ 已显示 100 条/);
  assert.equal(document.getElementById("browse-more").hidden, false);
  document.getElementById("browse-more").click();
  assert.equal(list.querySelectorAll(".entry").length, 200);
  document.getElementById("browse-more").click();
  assert.equal(list.querySelectorAll(".entry").length, 250);
  assert.equal(document.getElementById("browse-more").hidden, true);
  console.log("BATCH_OK");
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
    assert "BATCH_OK" in result.stdout
