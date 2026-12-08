"""contract v1 导出。entries.json 必须与 build_site 的 v3 字节一致。"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from blog_aggregator.catalog import Source
from blog_aggregator.cli import main
from blog_aggregator.i18n import DOMAIN_META, STRINGS
from blog_aggregator.models import Entry
from blog_aggregator.site import INITIAL_FEED_LIMIT, build_site
from blog_aggregator.site_export import CONTRACT_FILES, FEED_BATCH_SIZE, export_site
from blog_aggregator.store import Store
from blog_aggregator.taxonomy import CANONICAL_TAGS

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "web" / "fixtures" / "sample"
NOW = datetime(2026, 12, 8, tzinfo=timezone.utc)
ORIGIN = "https://preview.example"


def _source(source_id: str, name: str, source_type: str = "company") -> Source:
    return Source(
        id=source_id,
        name=name,
        kind="feed",
        url=f"https://{source_id}.example/feed",
        link_base=f"https://{source_id}.example/",
        source_type=source_type,
    )


def _write_db(path: Path, batches: list[tuple[str, list[Entry], str]]) -> None:
    with Store(path) as store:
        for source_id, entries, fetched_at in batches:
            store.save_source_result(
                source_id, entries, fetched_at=fetched_at
            )


def _verdicts(path: Path, records: list[dict]) -> None:
    path.write_text(
        "".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records),
        encoding="utf-8",
    )


def test_contract_keeps_entries_v3_and_passes_reason(tmp_path: Path) -> None:
    db_path = tmp_path / "entries.db"
    verdicts_path = tmp_path / "verdicts.jsonl"
    keep_url = "https://alpha.example/keep"
    pending_url = "https://alpha.example/pending"
    drop_url = "https://alpha.example/drop"
    filtered_url = "https://alpha.example/filtered"
    zh_url = "https://beta.example/zh"
    unsafe_url = "javascript:alert(1)"
    _write_db(
        db_path,
        [
            (
                "alpha-co",
                [
                    Entry("Cache Layers", keep_url, "2026-12-07T00:00:00Z", "Alpha"),
                    Entry("Pending Post", pending_url, "2026-12-06T00:00:00Z", "Alpha"),
                    Entry("Dropped Post", drop_url, "2026-12-05T00:00:00Z", "Alpha"),
                    Entry(
                        "Filtered Post",
                        filtered_url,
                        "2026-12-04T00:00:00Z",
                        "Alpha",
                        filter_reason="category:Product",
                    ),
                    Entry("Bad Link", unsafe_url, "2026-12-03T00:00:00Z", "Alpha"),
                ],
                "2026-12-08T03:04:05Z",
            ),
            (
                "beta person",
                [
                    Entry(
                        "数据库内核月报",
                        zh_url,
                        "2026-12-02T00:00:00Z",
                        "Beta",
                    )
                ],
                "2026-12-08T03:04:05Z",
            ),
        ],
    )
    _verdicts(
        verdicts_path,
        [
            {
                "url": keep_url,
                "verdict": "keep",
                "reason": "  一句推荐  ",
                "topics": ["数据库", "不存在的标签"],
                "title_zh": "缓存分层",
            },
            {
                "url": drop_url,
                "verdict": "drop",
                "reason": "产品公告",
                "topics": ["数据库"],
            },
            {
                "url": zh_url,
                "verdict": "keep",
                "reason": "内核笔记",
                "topics": ["MySQL"],
                "title_en": "Database Kernel Monthly",
            },
            {
                "url": unsafe_url,
                "verdict": "keep",
                "reason": "链接无效",
                "topics": ["安全"],
            },
        ],
    )
    sources = (
        _source("alpha-co", "Alpha Co"),
        _source("beta person", "Beta Person", "individual"),
    )
    out_dir = tmp_path / "generated"
    preview = tmp_path / "preview"
    result = export_site(
        db_path,
        out_dir,
        verdicts_path=verdicts_path,
        sources=sources,
        now=NOW,
        site_origin=ORIGIN,
        preview_dir=preview,
    )
    assert result.visible_count == 4
    assert result.source_count == 2

    for name in CONTRACT_FILES:
        assert (out_dir / name).is_file(), name
    stems = sorted(path.stem for path in (out_dir / "source-pages").glob("*.json"))
    assert stems == ["alpha-co", "beta-person"]

    manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["contract"] == 1
    assert manifest["origin"] == ORIGIN
    assert manifest["visible_count"] == 4
    assert manifest["initial_feed_limit"] == INITIAL_FEED_LIMIT
    assert manifest["feed_batch_size"] == FEED_BATCH_SIZE
    assert manifest["generated_at"] == "2026-12-08T03:04:05Z"

    i18n = json.loads((out_dir / "i18n.json").read_text(encoding="utf-8"))
    assert set(i18n["strings"]) == {"zh", "en"}
    assert set(i18n["strings"]["zh"]) == set(STRINGS["zh"])
    assert set(i18n["strings"]["en"]) == set(STRINGS["en"])
    assert len(i18n["domains"]) == len(DOMAIN_META)

    taxonomy = json.loads((out_dir / "taxonomy.json").read_text(encoding="utf-8"))
    exported_tags = [tag["zh"] for group in taxonomy["groups"] for tag in group["tags"]]
    assert exported_tags == list(CANONICAL_TAGS)
    assert sum(tag["count"] for tag in (item for group in taxonomy["groups"] for item in group["tags"])) >= 1

    home = json.loads((out_dir / "home-initial.json").read_text(encoding="utf-8"))
    assert home["visible_count"] == 4
    assert len(home["entries"]) == 4
    by_url = {entry["url"]: entry for entry in home["entries"]}
    assert pending_url in by_url
    assert by_url[keep_url]["reason"] == "一句推荐"
    assert by_url[keep_url]["title"]["zh"]["primary"] == "缓存分层"
    assert by_url[keep_url]["title"]["zh"]["subtitle"] == "Cache Layers"
    assert by_url[keep_url]["tags"] == ["数据库"]
    assert by_url[pending_url]["reason"] is None
    assert by_url[zh_url]["title"]["en"]["primary"] == "Database Kernel Monthly"
    assert by_url[zh_url]["reason"] == "内核笔记"
    assert by_url[""]["reason"] == "链接无效" or any(
        entry["reason"] == "链接无效" and entry["url"] == "" for entry in home["entries"]
    )
    assert drop_url not in by_url
    assert filtered_url not in by_url

    alpha = json.loads(
        (out_dir / "source-pages" / "alpha-co.json").read_text(encoding="utf-8")
    )
    visible_urls = [entry["url"] for entry in alpha["visible"]]
    assert drop_url not in visible_urls
    assert filtered_url not in visible_urls
    kept = next(entry for entry in alpha["visible"] if entry["url"] == keep_url)
    assert kept["reason"] == "一句推荐"
    filtered = {entry["url"]: entry for entry in alpha["filtered"]}
    assert filtered[drop_url]["reason"] is None
    assert filtered[drop_url]["drop"]["reason"] == "产品公告"
    assert filtered[filtered_url]["filter_reason"] == "category:Product"
    assert filtered[filtered_url]["reason"] is None

    beta = json.loads(
        (out_dir / "source-pages" / "beta-person.json").read_text(encoding="utf-8")
    )
    assert beta["page_name"] == "beta-person.html"
    assert beta["source_type"] == "individual"
    assert beta["visible"][0]["reason"] == "内核笔记"

    sources_doc = json.loads((out_dir / "sources.json").read_text(encoding="utf-8"))
    assert [row["id"] for row in sources_doc["sources"]] == ["alpha-co", "beta person"]
    assert sources_doc["sources"][1]["page_stem"] == "beta-person"

    subscribe = json.loads((out_dir / "subscribe.json").read_text(encoding="utf-8"))
    paths = {link["path"] for link in subscribe["links"]}
    assert "/llms.txt" in paths
    assert "/feed/rss/zh.xml" in paths
    assert subscribe["origin"] == ORIGIN

    site_dir = tmp_path / "site"
    build_site(
        db_path,
        site_dir,
        verdicts_path=verdicts_path,
        sources=sources,
        now=NOW,
        site_origin=ORIGIN,
    )
    exported_index = (preview / "data" / "entries.json").read_bytes()
    built_index = (site_dir / "data" / "entries.json").read_bytes()
    assert exported_index == built_index
    parsed = json.loads(exported_index)
    assert parsed["version"] == 3
    assert all(len(row) == 8 for row in parsed["entries"])
    assert b"reason" not in exported_index
    assert "一句推荐" not in exported_index.decode("utf-8")


def test_home_initial_stops_at_sixty(tmp_path: Path) -> None:
    db_path = tmp_path / "entries.db"
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    entries = [
        Entry(
            f"Post {index}",
            f"https://alpha.example/{index}",
            (start + timedelta(days=index)).strftime("%Y-%m-%dT00:00:00Z"),
            "Alpha",
        )
        for index in range(INITIAL_FEED_LIMIT + 5)
    ]
    _write_db(db_path, [("alpha-co", entries, "2026-12-08T00:00:00Z")])
    out_dir = tmp_path / "generated"
    result = export_site(
        db_path,
        out_dir,
        sources=(_source("alpha-co", "Alpha Co"),),
        now=NOW,
        site_origin=ORIGIN,
    )
    home = json.loads((out_dir / "home-initial.json").read_text(encoding="utf-8"))
    assert result.visible_count == INITIAL_FEED_LIMIT + 5
    assert len(home["entries"]) == INITIAL_FEED_LIMIT
    assert home["entries"][0]["url"] == "https://alpha.example/64"
    assert all(entry["reason"] is None for entry in home["entries"])


def test_cli_export_site_rejects_bad_origin(tmp_path: Path, capsys) -> None:
    db_path = tmp_path / "entries.db"
    _write_db(db_path, [])
    code = main(
        [
            "export-site",
            "--db",
            str(db_path),
            "--out",
            str(tmp_path / "generated"),
            "--sources",
            str(ROOT / "sources.toml"),
            "--site-origin",
            "not a url",
        ]
    )
    captured = capsys.readouterr()
    assert code == 2
    assert "导出参数无效" in captured.err


def test_cli_export_site_writes_summary(tmp_path: Path, capsys) -> None:
    db_path = tmp_path / "entries.db"
    _write_db(
        db_path,
        [
            (
                "alpha-co",
                [Entry("Hello", "https://alpha.example/a", "2026-12-01T00:00:00Z", "A")],
                "2026-12-08T00:00:00Z",
            )
        ],
    )
    out_dir = tmp_path / "generated"
    code = main(
        [
            "export-site",
            "--db",
            str(db_path),
            "--out",
            str(out_dir),
            "--sources",
            str(ROOT / "sources.toml"),
            "--now",
            "2026-12-08T00:00:00Z",
        ]
    )
    captured = capsys.readouterr()
    assert code == 0, captured.err
    summary = json.loads(captured.out)
    assert summary["entries"] == 1
    assert summary["preview"] is None
    assert (out_dir / "manifest.json").is_file()
    # 全量 sources.toml 里没有 alpha-co 时，未知源仍要有页面。
    assert (out_dir / "source-pages" / "alpha-co.json").is_file()


def write_sample_fixture() -> None:
    """生成提交到仓库的离线样例，供没有 data 分支时 astro build 使用。"""
    import tempfile

    with tempfile.TemporaryDirectory() as raw:
        root = Path(raw)
        db_path = root / "entries.db"
        verdicts_path = root / "verdicts.jsonl"
        _write_db(
            db_path,
            [
                (
                    "alpha-co",
                    [
                        Entry(
                            "Cache Layers",
                            "https://alpha.example/keep",
                            "2026-12-07T00:00:00Z",
                            "Alpha",
                        ),
                        Entry(
                            "Pending Post",
                            "https://alpha.example/pending",
                            "2026-12-06T00:00:00Z",
                            "Alpha",
                        ),
                    ],
                    "2026-12-08T03:04:05Z",
                ),
                (
                    "beta-person",
                    [
                        Entry(
                            "数据库内核月报",
                            "https://beta.example/zh",
                            "2026-12-02T00:00:00Z",
                            "Beta",
                        )
                    ],
                    "2026-12-08T03:04:05Z",
                ),
            ],
        )
        _verdicts(
            verdicts_path,
            [
                {
                    "url": "https://alpha.example/keep",
                    "verdict": "keep",
                    "reason": "一句推荐",
                    "topics": ["数据库"],
                    "title_zh": "缓存分层",
                },
                {
                    "url": "https://beta.example/zh",
                    "verdict": "keep",
                    "reason": "内核笔记",
                    "topics": ["MySQL"],
                    "title_en": "Database Kernel Monthly",
                },
            ],
        )
        if SAMPLE.exists():
            for child in SAMPLE.iterdir():
                if child.is_dir():
                    import shutil

                    shutil.rmtree(child)
                else:
                    child.unlink()
        SAMPLE.mkdir(parents=True, exist_ok=True)
        export_site(
            db_path,
            SAMPLE,
            verdicts_path=verdicts_path,
            sources=(
                _source("alpha-co", "Alpha Co"),
                _source("beta-person", "Beta Person", "individual"),
            ),
            now=NOW,
            site_origin="https://blog-aggregator.pages.dev",
        )


def test_sample_fixture_matches_exporter() -> None:
    import tempfile

    with tempfile.TemporaryDirectory() as raw:
        root = Path(raw)
        db_path = root / "entries.db"
        verdicts_path = root / "verdicts.jsonl"
        _write_db(
            db_path,
            [
                (
                    "alpha-co",
                    [
                        Entry(
                            "Cache Layers",
                            "https://alpha.example/keep",
                            "2026-12-07T00:00:00Z",
                            "Alpha",
                        ),
                        Entry(
                            "Pending Post",
                            "https://alpha.example/pending",
                            "2026-12-06T00:00:00Z",
                            "Alpha",
                        ),
                    ],
                    "2026-12-08T03:04:05Z",
                ),
                (
                    "beta-person",
                    [
                        Entry(
                            "数据库内核月报",
                            "https://beta.example/zh",
                            "2026-12-02T00:00:00Z",
                            "Beta",
                        )
                    ],
                    "2026-12-08T03:04:05Z",
                ),
            ],
        )
        _verdicts(
            verdicts_path,
            [
                {
                    "url": "https://alpha.example/keep",
                    "verdict": "keep",
                    "reason": "一句推荐",
                    "topics": ["数据库"],
                    "title_zh": "缓存分层",
                },
                {
                    "url": "https://beta.example/zh",
                    "verdict": "keep",
                    "reason": "内核笔记",
                    "topics": ["MySQL"],
                    "title_en": "Database Kernel Monthly",
                },
            ],
        )
        fresh = root / "generated"
        export_site(
            db_path,
            fresh,
            verdicts_path=verdicts_path,
            sources=(
                _source("alpha-co", "Alpha Co"),
                _source("beta-person", "Beta Person", "individual"),
            ),
            now=NOW,
            site_origin="https://blog-aggregator.pages.dev",
        )
        assert SAMPLE.is_dir(), "缺少 web/fixtures/sample，先运行 write_sample_fixture()"
        for path in fresh.rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(fresh)
            committed = SAMPLE / relative
            assert committed.is_file(), relative
            assert committed.read_bytes() == path.read_bytes(), relative
        extra = []
        for path in SAMPLE.rglob("*"):
            if path.is_file() and not (fresh / path.relative_to(SAMPLE)).is_file():
                extra.append(path)
        assert extra == []
