"""订阅流、AI 摘要、归档与 _headers。"""

import json
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from blog_aggregator.catalog import Source
from blog_aggregator.cli import main
from blog_aggregator.models import Entry
from blog_aggregator.site import (
    ARCHIVE_CACHE_CONTROL,
    HTML_CACHE_CONTROL,
    build_site,
)
from blog_aggregator.store import Store
from blog_aggregator.syndication import (
    ARCHIVE_SPECS,
    DAILY_ARCHIVE_DAYS,
    DEFAULT_SITE_ORIGIN,
    DOMAIN_IDS,
    FEED_CAP,
    FEED_MIN,
    SOURCE_TYPES,
    WEEKLY_ARCHIVE_WEEKS,
    SyndicatedItem,
    normalize_origin,
    render_sitemap,
    select_rolling,
    published_day,
    snapshot_id,
    subscribe_link,
    subscribe_links,
    subscribe_manifest,
    syndication_header_specs,
)
from test_site import _header_pattern, _matching_headers

SENTINEL = "RAW-RSS-SUMMARY-SENTINEL"
REASON = "一句编辑理由"
ORIGIN = "https://feed.test"
GENERATED = "2026-12-08T12:00:00Z"
ATOM = "{http://www.w3.org/2005/Atom}"

SOURCES = (
    Source(
        id="netflix",
        name="Netflix TechBlog",
        kind="feed",
        url="https://netflixtechblog.com/feed",
        link_base="https://netflixtechblog.com/",
        source_type="company",
    ),
    Source(
        id="indie",
        name="Simon Willison",
        kind="feed",
        url="https://simonwillison.net/atom/entries/",
        link_base="https://simonwillison.net/",
        source_type="individual",
    ),
)


def _iso(hours_before: float) -> str:
    moment = datetime(2026, 12, 8, 12, tzinfo=timezone.utc) - timedelta(
        hours=hours_before
    )
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _item(url: str, published: datetime) -> SyndicatedItem:
    return SyndicatedItem(
        url=url,
        title_original=url,
        title_zh=url,
        title_en=url,
        published_at=published,
        published_iso=published.strftime("%Y-%m-%dT%H:%M:%SZ"),
        date_only=False,
        first_seen_at=GENERATED,
        source_id="netflix",
        source_name="Netflix TechBlog",
        source_type="company",
        domains=(),
        tags=(),
        reason=REASON,
    )


def _verdict(
    url: str,
    *,
    verdict: str = "keep",
    topics: list[str] | None = None,
    title_zh: str | None = None,
    title_en: str | None = None,
) -> dict:
    record = {
        "url": url,
        "verdict": verdict,
        "reason": REASON,
        "topics": ["数据库"] if topics is None else topics,
    }
    if title_zh:
        record["title_zh"] = title_zh
    if title_en:
        record["title_en"] = title_en
    return record


def _seed(db_path: Path, entries_by_source: dict[str, list[Entry]]) -> None:
    with Store(db_path) as store:
        for source_id, entries in entries_by_source.items():
            store.save_source_result(
                source_id, entries, fetched_at=GENERATED
            )


def _build(tmp_path: Path, entries_by_source, verdicts: list[dict]) -> Path:
    db_path = tmp_path / "entries.db"
    verdicts_path = tmp_path / "verdicts.jsonl"
    out_dir = tmp_path / "site"
    _seed(db_path, entries_by_source)
    verdicts_path.write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in verdicts),
        encoding="utf-8",
    )
    build_site(
        db_path,
        out_dir,
        verdicts_path=verdicts_path,
        sources=SOURCES,
        site_origin=ORIGIN,
    )
    return out_dir


def _load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _rss_titles(path: Path) -> list[str]:
    root = ET.fromstring(path.read_text(encoding="utf-8"))
    return [item.findtext("title") or "" for item in root.findall("./channel/item")]


def _header_blocks(text: str) -> list[tuple[str, dict[str, str]]]:
    blocks: list[tuple[str, dict[str, str]]] = []
    path: str | None = None
    headers: dict[str, str] = {}

    def flush() -> None:
        nonlocal path, headers
        if path is None:
            return
        blocks.append((path, headers))
        path = None
        headers = {}

    for raw in text.splitlines():
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if raw[:1] in {" ", "\t"}:
            name, value = stripped.split(":", 1)
            headers[name.strip()] = value.strip()
            continue
        flush()
        path = stripped
        headers = {}
    flush()
    return blocks


def _matched_block(blocks, url: str):
    matched = [
        (pattern, headers)
        for pattern, headers in blocks
        if _header_pattern(pattern).fullmatch(url)
    ]
    assert len(matched) == 1, url
    return matched[0]


def test_select_rolling_caps_at_200_and_pads_to_40():
    generated = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
    recent = [
        _item(f"https://example.com/{index:03d}", generated - timedelta(minutes=index))
        for index in range(210)
    ]
    capped, truncated = select_rolling(recent, generated_at=generated)
    assert truncated is True
    assert len(capped) == FEED_CAP
    assert capped[0].url.endswith("/000")
    assert "https://example.com/200" not in {item.url for item in capped}

    inside = [
        _item(f"https://example.com/new-{index}", generated - timedelta(hours=index))
        for index in range(5)
    ]
    older = [
        _item(
            f"https://example.com/old-{index:02d}",
            generated - timedelta(days=30, hours=index),
        )
        for index in range(50)
    ]
    padded, padded_truncated = select_rolling(inside + older, generated_at=generated)
    assert padded_truncated is False
    assert len(padded) == FEED_MIN
    assert [item.url for item in padded[:5]] == [item.url for item in inside]
    assert padded[5].url.endswith("old-00")
    assert padded[-1].url.endswith("old-34")

    exact = [
        _item(f"https://example.com/exact-{index}", generated - timedelta(hours=1))
        for index in range(FEED_MIN)
    ]
    exact.append(
        _item("https://example.com/too-old", generated - timedelta(days=30))
    )
    chosen, chosen_truncated = select_rolling(exact, generated_at=generated)
    assert chosen_truncated is False
    assert len(chosen) == FEED_MIN
    assert all(item.url != "https://example.com/too-old" for item in chosen)


def test_snapshot_id_ignores_order_and_changes_with_reason():
    generated = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
    first = _item("https://example.com/a", generated)
    second = _item("https://example.com/b", generated - timedelta(hours=1))
    assert snapshot_id([first, second]) == snapshot_id([second, first])
    changed = SyndicatedItem(
        **{**first.__dict__, "reason": "另一句"}
    )
    assert snapshot_id([changed, second]) != snapshot_id([first, second])


def test_origin_and_manifest_contract(monkeypatch):
    monkeypatch.delenv("SITE_ORIGIN", raising=False)
    assert normalize_origin(None) == DEFAULT_SITE_ORIGIN
    assert normalize_origin("https://feed.test/") == ORIGIN
    monkeypatch.setenv("SITE_ORIGIN", "https://env.example/root/")
    assert normalize_origin(None) == "https://env.example/root"
    assert normalize_origin("https://cli.example") == "https://cli.example"
    with pytest.raises(ValueError):
        normalize_origin("ftp://feed.test")

    links = subscribe_links()
    # 98 是标签流之前的清单。每个标准标签增加双语 RSS/JSON（4）和三种 7 天摘要（3），
    # 另外补英文周报与英文分组上游 OPML。
    from blog_aggregator.taxonomy import CANONICAL_TAGS

    assert len(links) == 98 + len(CANONICAL_TAGS) * 7 + 2
    assert len({link.id for link in links}) == len(links)
    manifest = subscribe_manifest(ORIGIN)
    assert manifest["version"] == 1
    assert manifest["origin"] == ORIGIN
    assert manifest["archives"] == list(ARCHIVE_SPECS)
    assert {spec["id"] for spec in ARCHIVE_SPECS} == {
        "archive-daily",
        "archive-weekly",
    }
    groups = {link.group for link in links}
    assert groups == {"feed", "digest", "meta", "page", "opml"}
    for domain in DOMAIN_IDS:
        assert subscribe_link(f"feed-rss-zh-domain-{domain}").path.endswith(
            f"/domain/{domain}.xml"
        )
        assert subscribe_link(f"digest-domain-{domain}-7d-md").url(ORIGIN).startswith(
            ORIGIN
        )
    for source_type in SOURCE_TYPES:
        assert subscribe_link(f"feed-json-en-type-{source_type}").path.endswith(
            f"/type/{source_type}.json"
        )
    assert subscribe_link("page-subscribe-zh").path == "/subscribe/"
    assert subscribe_link("page-subscribe-en").path == "/en/subscribe/"
    monkeypatch.delenv("SITE_ORIGIN", raising=False)
    assert subscribe_link("digest-window-48h-json").url() == (
        DEFAULT_SITE_ORIGIN + "/digest/window/48h.json"
    )


def test_sitemap_lists_subscribe_pages_only_after_they_exist(tmp_path):
    generated = datetime(2026, 12, 8, tzinfo=timezone.utc)
    missing = render_sitemap(ORIGIN, (), generated, tmp_path)
    assert "https://feed.test/subscribe/" not in missing
    (tmp_path / "subscribe").mkdir()
    (tmp_path / "subscribe" / "index.html").write_text(
        "<!DOCTYPE html><title>订阅</title>", encoding="utf-8"
    )
    (tmp_path / "en" / "subscribe").mkdir(parents=True)
    (tmp_path / "en" / "subscribe" / "index.html").write_text(
        "<!DOCTYPE html><title>Subscribe</title>", encoding="utf-8"
    )
    present = render_sitemap(ORIGIN, (), generated, tmp_path)
    assert "https://feed.test/subscribe/" in present
    assert "https://feed.test/en/subscribe/" in present


def test_keep_only_windows_slices_and_archives(tmp_path):
    netflix: list[Entry] = []
    verdicts: list[dict] = []
    for index in range(30):
        url = f"https://example.com/recent/{index}"
        netflix.append(
            Entry(f"Recent {index}", url, _iso(2), "netflix", summary=SENTINEL)
        )
        verdicts.append(_verdict(url))
    for index in range(10):
        url = f"https://example.com/older/{index}"
        netflix.append(
            Entry(f"Older {index}", url, _iso(72), "netflix", summary=SENTINEL)
        )
        verdicts.append(_verdict(url))
    netflix.extend(
        [
            Entry("内核笔记", "https://example.com/kernel", _iso(1), "netflix", summary=SENTINEL),
            Entry(
                "Midnight Note",
                "https://example.com/midnight",
                "2026-12-07T00:00:00Z",
                "netflix",
                summary=SENTINEL,
            ),
            Entry(
                "November Keep",
                "https://example.com/november",
                "2026-11-01T08:00:00Z",
                "netflix",
                summary=SENTINEL,
            ),
            Entry(
                "September Keep",
                "https://example.com/september",
                "2026-09-01T08:00:00Z",
                "netflix",
                summary=SENTINEL,
            ),
            Entry("Marketing Drop", "https://example.com/drop", _iso(1), "netflix", summary=SENTINEL),
            Entry("Silent Unjudged", "https://example.com/silent", _iso(1), "netflix", summary=SENTINEL),
            Entry(
                "Filtered Keep",
                "https://example.com/filtered",
                _iso(1),
                "netflix",
                summary=SENTINEL,
                filter_reason="excluded",
            ),
            Entry("Undated Keep", "https://example.com/undated", "", "netflix", summary=SENTINEL),
        ]
    )
    verdicts.extend(
        [
            _verdict(
                "https://example.com/kernel",
                topics=["AI工程"],
                title_en="Kernel Notes",
            ),
            _verdict("https://example.com/midnight"),
            _verdict("https://example.com/november"),
            _verdict("https://example.com/september"),
            _verdict("https://example.com/drop", verdict="drop"),
            _verdict("https://example.com/filtered"),
            _verdict("https://example.com/undated"),
        ]
    )
    indie = [
        Entry(
            "Personal Post",
            "https://example.com/personal",
            _iso(1),
            "indie",
            summary=SENTINEL,
        )
    ]
    verdicts.append(
        _verdict(
            "https://example.com/personal",
            topics=["AI工程"],
            title_zh="个人文章",
        )
    )
    out_dir = _build(
        tmp_path, {"netflix": netflix, "indie": indie}, verdicts
    )

    needle = SENTINEL.encode()
    reason = REASON.encode()
    for path in out_dir.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(out_dir).as_posix()
        data = path.read_bytes()
        english_body = (
            path.name.endswith(".en.md")
            or rel.startswith("feed/rss/en")
            or rel.startswith("feed/atom/en")
            or rel.startswith("feed/json/en")
        )
        if english_body:
            assert reason not in data, path
            continue
        assert needle not in data, path

    zh_rss = ET.fromstring((out_dir / "feed/rss/zh.xml").read_text(encoding="utf-8"))
    channel = zh_rss.find("channel")
    assert channel is not None
    assert channel.findtext("title") == "工程博客聚合"
    assert channel.findtext("link") == "https://feed.test/"
    assert channel.findtext("language") == "zh-CN"
    self_link = channel.find("atom:link", {"atom": "http://www.w3.org/2005/Atom"})
    assert self_link is not None
    assert self_link.attrib["href"] == "https://feed.test/feed/rss/zh.xml"
    zh_titles = _rss_titles(out_dir / "feed/rss/zh.xml")
    assert "内核笔记" in zh_titles
    assert "个人文章" in zh_titles
    assert "Kernel Notes" not in zh_titles
    assert "Marketing Drop" not in zh_titles
    assert "Silent Unjudged" not in zh_titles
    assert "Filtered Keep" not in zh_titles
    assert "November Keep" not in zh_titles
    assert "September Keep" not in zh_titles
    assert "Undated Keep" not in zh_titles
    assert len(zh_titles) == 43
    descriptions = [
        item.findtext("description") for item in channel.findall("item")
    ]
    assert descriptions
    assert REASON in descriptions
    assert f"{REASON}\n原题：Personal Post" in descriptions
    guids = [item.findtext("guid") for item in channel.findall("item")]
    assert all(guid and guid.startswith("https://") for guid in guids)

    en_titles = _rss_titles(out_dir / "feed/rss/en.xml")
    assert "Kernel Notes" in en_titles
    assert "Personal Post" in en_titles
    assert "内核笔记" not in en_titles
    assert "个人文章" not in en_titles
    en_channel = ET.fromstring(
        (out_dir / "feed/rss/en.xml").read_text(encoding="utf-8")
    ).find("channel")
    assert en_channel is not None
    assert en_channel.findtext("title") == "Engineering Blogs"
    assert en_channel.findtext("link") == "https://feed.test/en/"
    en_descriptions = [
        item.findtext("description") or "" for item in en_channel.findall("item")
    ]
    assert en_descriptions
    assert all(REASON not in text for text in en_descriptions)
    assert any(text.startswith(SENTINEL) for text in en_descriptions)

    atom = ET.fromstring((out_dir / "feed/atom/en.xml").read_text(encoding="utf-8"))
    assert atom.findtext(f"{ATOM}updated") == GENERATED
    self_atom = atom.find(f"{ATOM}link[@rel='self']")
    assert self_atom is not None
    assert self_atom.attrib["href"] == "https://feed.test/feed/atom/en.xml"
    atom_titles = [node.text for node in atom.findall(f"{ATOM}entry/{ATOM}title")]
    assert "Kernel Notes" in atom_titles
    summaries = [node.text or "" for node in atom.findall(f"{ATOM}entry/{ATOM}summary")]
    assert summaries
    assert all(text.startswith(SENTINEL) for text in summaries)
    assert all(REASON not in text for text in summaries)
    assert any("Original title: 内核笔记" in text for text in summaries)

    en_json = _load(out_dir / "feed/json/en.json")
    assert en_json["version"] == "https://jsonfeed.org/version/1.1"
    assert en_json["feed_url"] == "https://feed.test/feed/json/en.json"
    assert en_json["home_page_url"] == "https://feed.test/en/"
    kernel = next(item for item in en_json["items"] if item["title"] == "Kernel Notes")
    assert kernel["content_text"] == SENTINEL
    assert kernel["language"] == "en"
    assert "summary" not in kernel
    assert kernel["url"] == "https://example.com/kernel"
    assert kernel["_blog_aggregator"]["date_only"] is False
    assert "ai" in kernel["_blog_aggregator"]["domains"]
    personal = next(item for item in en_json["items"] if item["title"] == "Personal Post")
    assert personal["_blog_aggregator"]["source_type"] == "individual"

    window_24h = _load(out_dir / "digest/window/24h.json")
    window_48h = _load(out_dir / "digest/window/48h.json")
    window_7d = _load(out_dir / "digest/window/7d.json")
    assert window_24h["count"] == 32
    assert window_48h["count"] == 33
    assert window_7d["count"] == 43
    assert window_24h["truncated"] is False
    ids_48h = {item["id"] for item in window_48h["items"]}
    assert "https://example.com/midnight" in ids_48h
    assert "https://example.com/older/0" not in ids_48h
    assert "https://example.com/november" not in ids_48h
    midnight = next(
        item for item in window_48h["items"] if item["id"].endswith("/midnight")
    )
    assert midnight["date_only"] is True
    assert "summary" not in midnight
    for item in window_7d["items"]:
        assert set(item) >= {
            "id",
            "url",
            "published_at",
            "title_zh",
            "title_en",
            "title_original",
            "tags",
            "reason",
        }
        assert "summary" not in item

    fresh = _load(out_dir / "digest/fresh.json")
    assert fresh["snapshot_id"] == window_48h["snapshot_id"]
    assert fresh["counts"] == {"keep_24h": 32, "keep_48h": 33, "keep_7d": 43}
    assert fresh["undated_excluded"] == 1
    assert fresh["next"]["48h"] == "https://feed.test/digest/window/48h.json"
    weekly = _load(out_dir / "weekly/latest.json")
    assert weekly["count"] == 43
    assert weekly["snapshot_id"] == window_7d["snapshot_id"]
    daily = _load(out_dir / "daily/latest.json")
    assert daily["date"] == "2026-12-08"
    assert daily["count"] == 32
    assert "https://example.com/midnight" not in {item["id"] for item in daily["items"]}

    ai = _load(out_dir / "digest/domain/ai/7d.json")
    data = _load(out_dir / "digest/domain/data/7d.json")
    backend = _load(out_dir / "digest/domain/backend/7d.json")
    assert {item["id"] for item in ai["items"]} == {
        "https://example.com/kernel",
        "https://example.com/personal",
    }
    assert data["count"] == 41
    assert backend["count"] == 0
    assert "这一窗口没有 keep 文章。" in (
        out_dir / "digest/domain/backend/7d.md"
    ).read_text(encoding="utf-8")
    company = _rss_titles(out_dir / "feed/rss/zh/type/company.xml")
    individual = _rss_titles(out_dir / "feed/rss/zh/type/individual.xml")
    assert len(company) == 42
    assert individual == ["个人文章"]
    assert (out_dir / "feed/rss/en/domain/lang.xml").is_file()
    assert (out_dir / "feed/json/zh/domain/frontend.json").is_file()

    daily_files = list((out_dir / "archive/daily").glob("*.json"))
    weekly_files = list((out_dir / "archive/weekly").glob("*.json"))
    assert len(daily_files) == DAILY_ARCHIVE_DAYS == 90
    assert len(weekly_files) == WEEKLY_ARCHIVE_WEEKS == 26
    daily_md = list((out_dir / "archive/daily").glob("*.md"))
    assert len([path for path in daily_md if not path.name.endswith(".en.md")]) == 90
    assert len([path for path in daily_md if path.name.endswith(".en.md")]) == 90
    november = _load(out_dir / "archive/daily/2026-11-01.json")
    assert november["items"][0]["title_original"] == "November Keep"
    assert not (out_dir / "archive/daily/2026-09-01.json").exists()

    llms = (out_dir / "llms.txt").read_text(encoding="utf-8")
    assert llms.startswith("# 工程博客聚合")
    assert "https://feed.test/digest/window/48h.json" in llms
    assert "不要读取 /data/entries.json" in llms
    for domain in DOMAIN_IDS:
        assert f"/digest/domain/{domain}/7d.json" in llms
    assert "https://feed.test/feed/rss/zh/type/individual.xml" in llms
    assert "与 individual" not in llms
    assert "snapshots.domains" in llms
    skill = (out_dir / "skill/SKILL.md").read_text(encoding="utf-8")
    assert "/feed/rss/zh/type/individual.xml" in skill
    assert "与 individual" not in skill
    fresh = _load(out_dir / "digest/fresh.json")
    assert fresh["snapshot_id"] == fresh["snapshots"]["48h"]
    assert set(fresh["snapshots"]) == {"24h", "48h", "7d", "daily", "domains"}
    assert (out_dir / "404.html").is_file()
    assert "/_astro/" not in (out_dir / "404.html").read_text(encoding="utf-8")
    assert (out_dir / "opml/sources.opml").is_file()
    assert (out_dir / "digest/window/48h.en.md").is_file()
    robots = (out_dir / "robots.txt").read_text(encoding="utf-8")
    assert "Sitemap: https://feed.test/sitemap.xml" in robots
    sitemap = (out_dir / "sitemap.xml").read_text(encoding="utf-8")
    assert "netflix.html" not in sitemap
    assert "https://feed.test/sources/netflix" in sitemap
    assert "https://feed.test/llms.txt" in sitemap
    assert "https://feed.test/subscribe/" in sitemap
    assert "https://feed.test/en/subscribe/" in sitemap
    feeds = _load(out_dir / "digest/feeds.json")
    for link in feeds["links"]:
        assert link["url"].startswith(ORIGIN + "/")
        if link["group"] == "page":
            assert (out_dir / link["path"].lstrip("/") / "index.html").is_file(), link["path"]
            continue
        assert (out_dir / link["path"].lstrip("/")).is_file(), link["path"]
    sources = _load(out_dir / "digest/sources.json")
    by_id = {row["id"]: row for row in sources["sources"]}
    assert by_id["netflix"]["source_type"] == "company"
    assert by_id["indie"]["source_type"] == "individual"
    assert by_id["netflix"]["page_zh"] == "/sources/netflix"
    assert by_id["netflix"]["has_upstream_feed"] is True
    taxonomy = _load(out_dir / "digest/taxonomy.json")
    assert [row["id"] for row in taxonomy["domains"]] == list(DOMAIN_IDS)
    assert sum(len(row["tags"]) for row in taxonomy["domains"]) == 58

    index = (out_dir / "index.html").read_text(encoding="utf-8")
    assert 'type="application/rss+xml"' in index
    assert 'href="./feed/rss/zh.xml"' in index
    assert 'type="application/atom+xml"' in index
    assert 'type="application/feed+json"' in index
    english = (out_dir / "en/index.html").read_text(encoding="utf-8")
    assert 'href="../feed/rss/en.xml"' in english
    source_page = (out_dir / "sources/netflix.html").read_text(encoding="utf-8")
    assert 'href="../feed/atom/zh.xml"' in source_page
    english_source = (out_dir / "en/sources/indie.html").read_text(encoding="utf-8")
    assert 'href="../../feed/json/en.json"' in english_source

    headers = (out_dir / "_headers").read_text(encoding="utf-8")
    assert "access-control-allow-origin" not in headers.lower()
    blocks = _header_blocks(headers)
    assert len(blocks) == len(syndication_header_specs()) + 16
    assert len(blocks) < 100
    samples = {
        "/llms.txt": (HTML_CACHE_CONTROL, "text/plain; charset=utf-8"),
        "/robots.txt": (HTML_CACHE_CONTROL, "text/plain; charset=utf-8"),
        "/sitemap.xml": (HTML_CACHE_CONTROL, "application/xml; charset=utf-8"),
        "/feed/rss/zh.xml": (HTML_CACHE_CONTROL, "application/rss+xml; charset=utf-8"),
        "/feed/rss/en/domain/ai.xml": (
            HTML_CACHE_CONTROL,
            "application/rss+xml; charset=utf-8",
        ),
        "/feed/atom/en.xml": (HTML_CACHE_CONTROL, None),
        "/feed/json/zh/type/company.json": (HTML_CACHE_CONTROL, None),
        "/digest/fresh.json": (HTML_CACHE_CONTROL, None),
        "/digest/window/48h.md": (HTML_CACHE_CONTROL, "text/plain; charset=utf-8"),
        "/daily/latest.md": (HTML_CACHE_CONTROL, "text/plain; charset=utf-8"),
        "/daily/latest.en.md": (HTML_CACHE_CONTROL, "text/plain; charset=utf-8"),
        "/weekly/latest.en.md": (HTML_CACHE_CONTROL, "text/plain; charset=utf-8"),
        "/weekly/latest.json": (HTML_CACHE_CONTROL, "application/json; charset=utf-8"),
        "/archive/daily/2026-12-08.json": (ARCHIVE_CACHE_CONTROL, None),
        "/archive/weekly/2026-W50.md": (
            ARCHIVE_CACHE_CONTROL,
            "text/plain; charset=utf-8",
        ),
        "/subscribe/index.html": (HTML_CACHE_CONTROL, None),
        "/en/subscribe": (HTML_CACHE_CONTROL, None),
        "/data/entries.json": (
            "public, max-age=1800, stale-while-revalidate=86400",
            "application/json; charset=utf-8",
        ),
    }
    cache_rules = [(pattern, headers["Cache-Control"]) for pattern, headers in blocks]
    for url, (cache_control, content_type) in samples.items():
        pattern, matched = _matched_block(blocks, url)
        assert matched["Cache-Control"] == cache_control, url
        assert matched.get("Content-Type") == content_type, url
        assert len(_matching_headers(cache_rules, url)) == 1
        assert pattern
    for path in out_dir.rglob("*"):
        if not path.is_file() or path.name == "_headers":
            continue
        url = "/" + path.relative_to(out_dir).as_posix()
        assert len(_matching_headers(cache_rules, url)) <= 1, url
    for missing in (
        "/feed/rss/nonexistent.xml",
        "/opml/nonexistent.opml",
        "/digest/nonexistent.md",
    ):
        assert _matching_headers(cache_rules, missing) == []
    tag_pattern, tag_headers = _matched_block(
        blocks, "/feed/rss/zh/tag/postgresql.xml"
    )
    assert tag_pattern == "/feed/rss/zh/tag/*"
    assert tag_headers["Content-Type"].startswith("application/rss+xml")
    assert len(_matching_headers(cache_rules, "/feed/rss/zh/tag/postgresql.xml")) == 1


def test_feed_cap_and_pad_are_visible_on_disk(tmp_path):
    generated = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)
    capped_entries = []
    capped_verdicts = []
    for index in range(201):
        published = (generated - timedelta(minutes=index)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        url = f"https://example.com/cap/{index:03d}"
        capped_entries.append(
            Entry(f"Cap {index}", url, published, "netflix", summary=SENTINEL)
        )
        capped_verdicts.append(_verdict(url, topics=["数据库"]))
    capped_dir = _build(
        tmp_path / "cap", {"netflix": capped_entries}, capped_verdicts
    )
    capped_feed = _load(capped_dir / "digest/window/7d.json")
    assert capped_feed["count"] == 200
    assert capped_feed["truncated"] is True
    assert "https://example.com/cap/200" not in {
        item["id"] for item in capped_feed["items"]
    }
    assert "https://example.com/cap/000" in {
        item["id"] for item in capped_feed["items"]
    }
    assert "只保留最新 200 篇" in (
        capped_dir / "feed/rss/zh.xml"
    ).read_text(encoding="utf-8")
    assert _load(capped_dir / "digest/window/24h.json")["truncated"] is True
    assert SENTINEL not in (capped_dir / "feed/json/zh.json").read_text(
        encoding="utf-8"
    )

    padded_entries = []
    padded_verdicts = []
    for index in range(5):
        url = f"https://example.com/new/{index}"
        padded_entries.append(
            Entry(f"New {index}", url, _iso(1), "netflix", summary=SENTINEL)
        )
        padded_verdicts.append(_verdict(url))
    for index in range(50):
        published = (
            datetime(2026, 11, 1, tzinfo=timezone.utc) + timedelta(hours=index)
        ).strftime("%Y-%m-%dT%H:%M:%SZ")
        url = f"https://example.com/old/{index:02d}"
        padded_entries.append(
            Entry(f"Old {index}", url, published, "netflix", summary=SENTINEL)
        )
        padded_verdicts.append(_verdict(url))
    padded_dir = _build(
        tmp_path / "pad", {"netflix": padded_entries}, padded_verdicts
    )
    padded = _load(padded_dir / "digest/window/7d.json")
    assert padded["count"] == 40
    assert padded["truncated"] is False
    ids = [item["id"] for item in padded["items"]]
    assert len([item for item in ids if "/new/" in item]) == 5
    assert "https://example.com/old/49" in ids
    assert "https://example.com/old/00" not in ids
    assert _load(padded_dir / "digest/window/48h.json")["count"] == 5


def test_cli_rejects_invalid_site_origin(tmp_path, capsys):
    sources = tmp_path / "sources.toml"
    sources.write_text(
        """
[[sources]]
id = "netflix"
name = "Netflix TechBlog"
kind = "feed"
url = "https://netflixtechblog.com/feed"
link_base = "https://netflixtechblog.com/"
source_type = "company"
""".strip()
        + "\n",
        encoding="utf-8",
    )
    code = main(
        [
            "build",
            "--db",
            str(tmp_path / "entries.db"),
            "--out",
            str(tmp_path / "site"),
            "--sources",
            str(sources),
            "--site-origin",
            "ftp://feed.test",
        ]
    )
    assert code == 2
    assert "站点地址无效" in capsys.readouterr().err


def test_slices_future_stamps_and_real_source_urls(tmp_path):
    from blog_aggregator.site import SourceInfo, SourceView
    from blog_aggregator.syndication import build_items, write_syndication
    from blog_aggregator.verdicts import Verdict

    generated = datetime(2026, 12, 8, 12, tzinfo=timezone.utc)

    class Row:
        def __init__(self, title, url, published, source_id, first_seen):
            self.title = title
            self.url = url
            self.published_at = published
            self.source_id = source_id
            self.first_seen_at = first_seen
            self.filter_reason = None

    def view(source_id, name, *, kind, url, homepage, upstream, source_type="company"):
        return SourceView(
            info=SourceInfo(
                id=source_id,
                name=name,
                feed_url=url if upstream else None,
                homepage_url=homepage,
                source_type=source_type,
                kind=kind,
                has_upstream_feed=upstream,
            ),
            page_name=f"{source_id}.html",
            entries=(),
            visible_entries=(),
            filtered_entries=(),
            latest_published_at="",
            last_ok_at=None,
            last_error=None,
            last_error_at=None,
        )

    rows = []
    verdicts = {}
    for index in range(201):
        url = f"https://example.com/backend/{index}"
        published = (generated - timedelta(minutes=index + 1)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        rows.append(Row(f"Backend {index}", url, published, "backend-src", published))
        verdicts[url] = Verdict(url, "keep", REASON, ("数据库",))
    early = "https://example.com/ai/only"
    rows.append(
        Row("AI Only", early, _iso(24), "ai-src", _iso(24))
    )
    verdicts[early] = Verdict(early, "keep", REASON, ("AI工程",))
    future = "https://example.com/backend/future"
    rows.append(
        Row(
            "Future",
            future,
            "2026-12-20T00:00:00Z",
            "backend-src",
            "2026-12-08T09:00:00Z",
        )
    )
    verdicts[future] = Verdict(future, "keep", REASON, ("数据库",))
    crawler = "https://example.com/crawler/post"
    rows.append(Row("Crawler", crawler, _iso(2), "crawler-src", _iso(2)))
    verdicts[crawler] = Verdict(crawler, "keep", REASON, ("数据库",))

    views = [
        view(
            "backend-src",
            "Backend",
            kind="feed",
            url="https://example.com/backend/feed.xml",
            homepage="https://example.com/backend/",
            upstream=True,
        ),
        view(
            "ai-src",
            "AI",
            kind="feed",
            url="https://example.com/ai/feed.xml",
            homepage="https://example.com/ai/",
            upstream=True,
        ),
        view(
            "crawler-src",
            "Crawler",
            kind="custom",
            url=None,
            homepage="https://example.com/crawler/",
            upstream=False,
        ),
    ]
    out = tmp_path / "site"
    out.mkdir()
    write_syndication(
        out,
        entries=rows,
        verdicts=verdicts,
        views=views,
        generated_at=GENERATED,
        origin=ORIGIN,
    )
    data = _load(out / "digest/domain/data/7d.json")
    ai = _load(out / "digest/domain/ai/7d.json")
    assert data["truncated"] is True
    assert data["count"] == 200
    assert ai["truncated"] is False
    assert ai["count"] == 1
    assert ai["items"][0]["id"] == early
    fresh = _load(out / "digest/fresh.json")
    assert fresh["newest_published_at"] <= GENERATED
    future_row = next(item for item in data["items"] if item["id"] == future)
    assert future_row["published_at"] == "2026-12-08T09:00:00Z"
    daily = _load(out / "archive/daily/2026-12-08.json")
    assert future in {item["id"] for item in daily["items"]}
    rss = (out / "feed.xml").read_text(encoding="utf-8")
    assert "<lastBuildDate>" in rss
    assert "<ttl>360</ttl>" in rss
    assert 'rel="self" type="application/rss+xml" href="https://feed.test/feed.xml"' in rss or (
        'href="https://feed.test/feed.xml"' in rss and 'rel="self"' in rss
    )
    assert "https://example.com/backend/feed.xml" in rss
    crawler_item = rss.split("https://example.com/crawler/post", 1)[1].split("</item>", 1)[0]
    assert "<source" not in crawler_item
    opml = (out / "opml/sources.opml").read_text(encoding="utf-8")
    assert "https://example.com/backend/feed.xml" in opml
    assert "crawler" not in opml.lower()
    curated_zh = (out / "opml/curated-zh.opml").read_text(encoding="utf-8")
    curated_en = (out / "opml/curated-en.opml").read_text(encoding="utf-8")
    zh_urls = re.findall(r'xmlUrl="([^"]+)"', curated_zh)
    en_urls = re.findall(r'xmlUrl="([^"]+)"', curated_en)
    assert zh_urls and len(zh_urls) == len(set(zh_urls))
    assert len(en_urls) == len(set(en_urls)) == len(zh_urls)
    assert all("/primary/" in url for url in zh_urls + en_urls)
    assert not re.search(r"[\u4e00-\u9fff]", curated_en)
    assert published_day(
        "2026-12-20T00:00:00Z", "2026-12-08T09:00:00Z", GENERATED
    ) == "2026-12-08"
    items = build_items(rows, verdicts, views, generated_at=generated)
    crawler_built = next(item for item in items if item.url == crawler)
    assert crawler_built.source_url is None
    assert crawler_built.source_homepage == "https://example.com/crawler/"
