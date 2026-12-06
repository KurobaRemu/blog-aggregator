import html
import json
from html.parser import HTMLParser
from http.server import SimpleHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit

from blog_aggregator import cli
from blog_aggregator.catalog import (
    SOURCES,
    Source,
    parse_source_body,
    source_by_id,
)
from blog_aggregator.collect import run_collect
from blog_aggregator.models import Entry
from blog_aggregator.site import build_site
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


def test_build_creates_pages_and_home_excludes_backfill(tmp_path):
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

    assert result.home_entries == 1
    assert (out_dir / "index.html").is_file()
    assert (out_dir / "style.css").is_file()
    assert (out_dir / "sources" / "index.html").is_file()
    assert (out_dir / "sources" / "netflix.html").is_file()
    assert (out_dir / "sources" / "extra-source.html").is_file()
    assert (out_dir / "sources" / "extra-failed.html").is_file()
    assert (out_dir / "sources" / "meta.html").is_file()

    index = (out_dir / "index.html").read_text(encoding="utf-8")
    page = (out_dir / "sources" / "netflix.html").read_text(encoding="utf-8")
    assert "Fresh Netflix Post" in index
    assert 'href="./sources/netflix.html"' in index
    assert 'href="./sources/index.html"' in index
    for entry in fixture_entries(source):
        assert html.escape(entry.title, quote=True) not in index
        assert html.escape(entry.title, quote=True) in page
    assert "存量" in page


def test_home_groups_days_desc_and_marks_unjudged(tmp_path):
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
    day_one = rss_item(
        "Day One Post",
        "https://engineering.fb.com/2026/12/07/day-one-post/",
        "Mon, 07 Dec 2026 01:00:00 +0000",
    )
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fetcher_with_items("meta", day_one),
        now=SECOND,
        max_workers=1,
    )
    day_two_early = rss_item(
        "Day Two Earlier",
        "https://engineering.fb.com/2026/12/08/day-two-earlier/",
        "Tue, 08 Dec 2026 01:00:00 +0000",
    )
    day_two_late = rss_item(
        "Day Two Later",
        "https://engineering.fb.com/2026/12/08/day-two-later/",
        "Tue, 08 Dec 2026 03:00:00 +0000",
    )
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fetcher_with_items(
            "meta", day_two_early, day_two_late
        ),
        now=THIRD,
        max_workers=1,
    )

    result = build(db_path, out_dir)

    assert result.home_entries == 3
    index = (out_dir / "index.html").read_text(encoding="utf-8")
    assert index.count('<h2 class="day-heading">') == 2
    heading_08 = index.index(
        '<h2 class="day-heading"><time datetime="2026-12-08">'
    )
    heading_07 = index.index(
        '<h2 class="day-heading"><time datetime="2026-12-07">'
    )
    assert heading_08 < heading_07
    assert index.index("Day Two Later") < index.index("Day Two Earlier")
    assert index.index("Day One Post") > heading_07
    assert index.count("未判定") == 3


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
                            "storage",
                            "backend",
                            "databricks",
                            "zzz-extra-topic",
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

    assert result.home_entries == 1
    index = (out_dir / "index.html").read_text(encoding="utf-8")
    assert "ZZZ Keep This Post" in index
    assert "ZZZ Product Launch Post" not in index
    assert "ZZZ Drop This Post" not in index
    assert "未判定" not in index
    assert "storage" in index
    assert "backend" in index
    assert "databricks" in index
    assert "zzz-extra-topic" not in index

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
    assert len(html_files) == len(SOURCES) + 2
    for html_file in html_files:
        collector = LinkCollector()
        collector.feed(html_file.read_text(encoding="utf-8"))
        for href in collector.hrefs:
            parts = urlsplit(href)
            if parts.scheme or parts.netloc:
                assert parts.scheme in {"http", "https"}
                continue
            target = (html_file.parent / parts.path).resolve()
            if parts.path.endswith("/"):
                target = target / "index.html"
            assert target.is_file(), f"{html_file} 的链接无法解析: {href}"
