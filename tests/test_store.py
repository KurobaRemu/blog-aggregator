import json
from pathlib import Path

from blog_aggregator import cli
from blog_aggregator.catalog import Source, parse_source_body, source_by_id
from blog_aggregator.collect import run_collect
from blog_aggregator.models import Entry
from blog_aggregator.store import Store

FIXTURES = Path(__file__).parent / "fixtures"
FIRST = "2026-12-06T00:00:00Z"
SECOND = "2026-12-07T00:00:00Z"

NEW_META_ITEM = b"""
<item>
  <title>New Engineering Post</title>
  <link>https://engineering.fb.com/2026/12/06/new-engineering-post/</link>
  <pubDate>Sun, 06 Dec 2026 00:00:00 +0000</pubDate>
  <description>Fresh summary for the new post.</description>
  <category>DevInfra</category>
</item>
"""

NEW_NETFLIX_ITEM = b"""
<item>
  <title>A New Netflix Engineering Post</title>
  <link>https://netflixtechblog.com/a-new-netflix-engineering-post</link>
  <pubDate>Sun, 06 Dec 2026 00:00:00 +0000</pubDate>
  <description>Fresh summary for the new Netflix post.</description>
  <category>engineering</category>
</item>
"""


def fixture_entries(source: Source) -> list[Entry]:
    body = (FIXTURES / f"{source.id}.body").read_bytes()
    return parse_source_body(source, body)


def fixture_fetcher(source: Source) -> list[Entry]:
    return fixture_entries(source)


def feed_with_item(source_id: str, item: bytes) -> bytes:
    body = (FIXTURES / f"{source_id}.body").read_bytes()
    marker = b"</channel>"
    assert marker in body
    return body.replace(marker, item + marker, 1)


def fetch_with_item(source_id: str, item: bytes):
    body = feed_with_item(source_id, item)

    def fetch(source: Source) -> list[Entry]:
        if source.id == source_id:
            return parse_source_body(source, body)
        return fixture_entries(source)

    return fetch


def entry_rows(db_path: Path) -> dict[str, dict]:
    with Store(db_path) as store:
        return {row["url"]: dict(row) for row in store.entries()}


def category_names(row: dict) -> list[str]:
    return json.loads(row["categories_json"]) if row["categories_json"] else []


def run_rows(db_path: Path) -> list[dict]:
    with Store(db_path) as store:
        return [dict(row) for row in store.source_runs()]


def test_schema_has_downstream_fields(tmp_path):
    with Store(tmp_path / "entries.db") as store:
        entry_columns = {
            row["name"]
            for row in store.conn.execute("PRAGMA table_info(entries)")
        }
        run_columns = {
            row["name"]
            for row in store.conn.execute("PRAGMA table_info(source_runs)")
        }
        version = store.conn.execute("PRAGMA user_version").fetchone()[0]
    assert {
        "url",
        "title",
        "published_at",
        "source_id",
        "first_seen_at",
        "backfill",
        "summary",
        "categories_json",
        "filter_reason",
    } <= entry_columns
    assert {
        "id",
        "source_id",
        "fetched_at",
        "ok",
        "error",
        "added_count",
        "fetched_count",
    } <= run_columns
    assert version == 1


def test_first_collect_marks_all_entries_backfill_and_records_runs(tmp_path):
    db_path = tmp_path / "entries.db"
    sources = (source_by_id("netflix"), source_by_id("meta"))
    expected_urls = {
        entry.url for source in sources for entry in fixture_entries(source)
    }

    report = run_collect(
        db_path,
        sources=sources,
        fetcher=fixture_fetcher,
        now=FIRST,
        max_workers=1,
    )

    rows = entry_rows(db_path)
    runs = {row["source_id"]: row for row in run_rows(db_path)}
    assert set(rows) == expected_urls
    assert all(row["backfill"] == 1 for row in rows.values())
    assert all(row["first_seen_at"] == FIRST for row in rows.values())
    assert report.added_count == len(expected_urls)
    assert report.fetched_count == len(expected_urls)
    for source in sources:
        run = runs[source.id]
        assert run["ok"] == 1
        assert run["error"] is None
        assert run["fetched_at"] == FIRST
        assert run["fetched_count"] == len(fixture_entries(source))
        assert run["added_count"] == run["fetched_count"]


def test_second_collect_adds_nothing_and_preserves_metadata(tmp_path):
    db_path = tmp_path / "entries.db"
    source = source_by_id("netflix")
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=FIRST,
        max_workers=1,
    )
    before = entry_rows(db_path)

    report = run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=SECOND,
        max_workers=1,
    )

    after = entry_rows(db_path)
    assert report.added_count == 0
    assert set(after) == set(before)
    for url, row in before.items():
        assert after[url]["first_seen_at"] == row["first_seen_at"] == FIRST
        assert after[url]["backfill"] == row["backfill"] == 1

    runs = run_rows(db_path)
    assert len(runs) == 2
    assert runs[0]["added_count"] == len(before)
    assert runs[1]["added_count"] == 0
    assert runs[1]["fetched_count"] == len(before)
    assert runs[1]["ok"] == 1


def test_new_entry_in_known_source_is_not_backfill(tmp_path):
    db_path = tmp_path / "entries.db"
    source = source_by_id("meta")
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=FIRST,
        max_workers=1,
    )
    before = entry_rows(db_path)

    report = run_collect(
        db_path,
        sources=(source,),
        fetcher=fetch_with_item("meta", NEW_META_ITEM),
        now=SECOND,
        max_workers=1,
    )

    after = entry_rows(db_path)
    new_urls = set(after) - set(before)
    assert len(new_urls) == 1
    new_url = new_urls.pop()
    assert after[new_url]["title"] == "New Engineering Post"
    assert after[new_url]["backfill"] == 0
    assert after[new_url]["first_seen_at"] == SECOND
    assert after[new_url]["summary"] == "Fresh summary for the new post."
    assert json.loads(after[new_url]["categories_json"]) == ["DevInfra"]
    for url in before:
        assert after[url]["first_seen_at"] == FIRST
        assert after[url]["backfill"] == 1
    assert report.added_count == 1


def test_source_failure_does_not_stop_other_sources(tmp_path):
    db_path = tmp_path / "entries.db"
    meta = source_by_id("meta")
    netflix = source_by_id("netflix")

    def fetcher(source: Source) -> list[Entry]:
        if source.id == "meta":
            raise RuntimeError("HTTP 503")
        return fixture_entries(source)

    report = run_collect(
        db_path,
        sources=(meta, netflix),
        fetcher=fetcher,
        now=FIRST,
        max_workers=1,
    )

    assert [result.source.id for result in report.results] == ["meta", "netflix"]
    assert [result.run.ok for result in report.results] == [False, True]
    assert [result.source.id for result in report.failures] == ["meta"]
    assert report.failures[0].run.error == "HTTP 503"
    assert report.failures[0].run.added_count == 0
    assert report.failures[0].run.fetched_count == 0

    rows = entry_rows(db_path)
    assert len(rows) == len(fixture_entries(netflix))
    assert all(row["source_id"] == "netflix" for row in rows.values())

    runs = {row["source_id"]: row for row in run_rows(db_path)}
    assert runs["meta"]["ok"] == 0
    assert runs["meta"]["error"] == "HTTP 503"
    assert runs["meta"]["added_count"] == 0
    assert runs["meta"]["fetched_count"] == 0
    assert runs["meta"]["fetched_at"] == FIRST
    assert runs["netflix"]["ok"] == 1
    assert runs["netflix"]["added_count"] == len(rows)


def test_first_success_after_failure_is_still_backfill(tmp_path):
    db_path = tmp_path / "entries.db"
    source = source_by_id("meta")

    def failing(source: Source) -> list[Entry]:
        raise RuntimeError("HTTP 503")

    run_collect(
        db_path,
        sources=(source,),
        fetcher=failing,
        now=FIRST,
        max_workers=1,
    )
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=SECOND,
        max_workers=1,
    )

    rows = entry_rows(db_path)
    assert len(rows) == len(fixture_entries(source))
    assert all(row["backfill"] == 1 for row in rows.values())
    assert all(row["first_seen_at"] == SECOND for row in rows.values())


def test_zero_entry_success_then_first_entries_are_backfill(tmp_path):
    db_path = tmp_path / "entries.db"
    source = source_by_id("meta")

    first = run_collect(
        db_path,
        sources=(source,),
        fetcher=lambda source: [],
        now=FIRST,
        max_workers=1,
    )
    assert first.fetched_count == 0
    assert first.runs[0].ok

    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=SECOND,
        max_workers=1,
    )

    rows = entry_rows(db_path)
    assert rows
    assert all(row["backfill"] == 1 for row in rows.values())
    assert all(row["first_seen_at"] == SECOND for row in rows.values())


def test_new_source_first_ingest_after_existing_collect(tmp_path):
    db_path = tmp_path / "entries.db"
    netflix = source_by_id("netflix")
    databricks = source_by_id("databricks")
    run_collect(
        db_path,
        sources=(netflix,),
        fetcher=fixture_fetcher,
        now=FIRST,
        max_workers=1,
    )
    before = entry_rows(db_path)

    report = run_collect(
        db_path,
        sources=(netflix, databricks),
        fetcher=fetch_with_item("netflix", NEW_NETFLIX_ITEM),
        now=SECOND,
        max_workers=1,
    )

    after = entry_rows(db_path)
    databricks_rows = [
        row for row in after.values() if row["source_id"] == "databricks"
    ]
    netflix_rows = [
        row for row in after.values() if row["source_id"] == "netflix"
    ]
    assert databricks_rows
    assert all(row["backfill"] == 1 for row in databricks_rows)
    assert all(row["first_seen_at"] == SECOND for row in databricks_rows)
    assert len(netflix_rows) == len(before) + 1
    for url, row in before.items():
        assert after[url]["backfill"] == 1
        assert after[url]["first_seen_at"] == FIRST
    new_netflix = [
        row for row in netflix_rows if row["first_seen_at"] == SECOND
    ]
    assert len(new_netflix) == 1
    assert new_netflix[0]["backfill"] == 0
    assert report.added_count == 1 + len(databricks_rows)


def test_feed_summary_categories_and_filter_reason_are_preserved(tmp_path):
    db_path = tmp_path / "entries.db"
    source = source_by_id("databricks")
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=FIRST,
        max_workers=1,
    )
    url = fixture_entries(source)[0].url
    with Store(db_path) as store:
        row = store.conn.execute(
            "SELECT * FROM entries WHERE url = ?", (url,)
        ).fetchone()
        assert row["summary"].startswith("Every data collaboration conversation")
        assert json.loads(row["categories_json"]) == [
            "Platform",
            "Solutions",
            "Best Practices",
        ]
        assert row["filter_reason"] is None
        with store.conn:
            store.conn.execute(
                "UPDATE entries SET filter_reason = ? WHERE url = ?",
                ("category:Product", url),
            )

    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=SECOND,
        max_workers=1,
    )
    with Store(db_path) as store:
        row = store.conn.execute(
            "SELECT * FROM entries WHERE url = ?", (url,)
        ).fetchone()
    assert row["filter_reason"] == "category:Product"
    assert row["first_seen_at"] == FIRST
    assert row["backfill"] == 1


def test_databricks_excluded_categories_marked_but_kept(tmp_path):
    db_path = tmp_path / "entries.db"
    source = source_by_id("databricks")
    expected = fixture_entries(source)

    report = run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=FIRST,
        max_workers=1,
    )

    rows = entry_rows(db_path)
    assert len(rows) == len(expected) == 10
    assert report.filtered_count == 3
    filtered = {
        row["title"]: row["filter_reason"]
        for row in rows.values()
        if row["filter_reason"] is not None
    }
    assert filtered == {
        "How OpenAlex went from week-long batches to daily releases on Databricks": (
            "category:Company"
        ),
        "How we ship terabyte LLM models 50x faster": "category:Product",
        "Scaling oncology data extraction with Databricks": "category:Customers",
    }
    for row in rows.values():
        categories = category_names(row)
        assert categories
        if row["filter_reason"] is not None:
            name = row["filter_reason"].removeprefix("category:")
            assert name in categories
        else:
            assert not {"Product", "Company", "Customers"} & set(categories)
    kept = [row for row in rows.values() if row["filter_reason"] is None]
    assert len(kept) == 7


def test_aws_database_excluded_categories_marked_but_kept(tmp_path):
    db_path = tmp_path / "entries.db"
    source = source_by_id("aws-database")
    expected = fixture_entries(source)

    report = run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=FIRST,
        max_workers=1,
    )

    rows = entry_rows(db_path)
    assert len(rows) == len(expected) == 20
    assert report.filtered_count == 8
    reasons = [
        row["filter_reason"]
        for row in rows.values()
        if row["filter_reason"] is not None
    ]
    assert sorted(reasons) == sorted(
        ["category:Announcements"] * 6 + ["category:Thought Leadership"] * 2
    )
    for row in rows.values():
        categories = category_names(row)
        assert categories
        if row["filter_reason"] is not None:
            name = row["filter_reason"].removeprefix("category:")
            assert name in categories
        else:
            assert not {
                "Announcements",
                "Thought Leadership",
            } & set(categories)
    technical = [
        row for row in rows.values() if "Technical How-to" in category_names(row)
    ]
    assert technical
    assert all(row["filter_reason"] is None for row in technical)
    kept = [row for row in rows.values() if row["filter_reason"] is None]
    assert len(kept) == 12


def test_sources_without_excluded_categories_are_unaffected(tmp_path):
    db_path = tmp_path / "entries.db"
    sources = (
        source_by_id("netflix"),
        source_by_id("meta"),
        source_by_id("aws-architecture"),
        source_by_id("google-cloud"),
    )
    expected = [entry for source in sources for entry in fixture_entries(source)]

    report = run_collect(
        db_path,
        sources=sources,
        fetcher=fixture_fetcher,
        now=FIRST,
        max_workers=1,
    )

    rows = entry_rows(db_path)
    assert len(rows) == len(expected)
    assert report.filtered_count == 0
    assert all(row["filter_reason"] is None for row in rows.values())
    for entry in expected:
        categories_json = (
            json.dumps(list(entry.categories), ensure_ascii=False)
            if entry.categories
            else None
        )
        assert rows[entry.url]["categories_json"] == categories_json
    architecture_categories = {
        category
        for row in rows.values()
        if row["source_id"] == "aws-architecture"
        for category in category_names(row)
    }
    assert {"Announcements", "Thought Leadership"} <= architecture_categories


def test_conflict_backfills_missing_category_reason(tmp_path):
    db_path = tmp_path / "entries.db"
    source = source_by_id("databricks")
    product = next(
        entry for entry in fixture_entries(source) if "Product" in entry.categories
    )
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=FIRST,
        max_workers=1,
    )
    with Store(db_path) as store:
        with store.conn:
            store.conn.execute(
                "UPDATE entries SET filter_reason = NULL WHERE url = ?",
                (product.url,),
            )

    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=SECOND,
        max_workers=1,
    )

    row = entry_rows(db_path)[product.url]
    assert row["filter_reason"] == "category:Product"
    assert row["first_seen_at"] == FIRST


def test_conflict_preserves_existing_filter_reason(tmp_path):
    db_path = tmp_path / "entries.db"
    source = source_by_id("databricks")
    product = next(
        entry for entry in fixture_entries(source) if "Product" in entry.categories
    )
    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=FIRST,
        max_workers=1,
    )
    with Store(db_path) as store:
        with store.conn:
            store.conn.execute(
                "UPDATE entries SET filter_reason = ? WHERE url = ?",
                ("manual:keep", product.url),
            )

    run_collect(
        db_path,
        sources=(source,),
        fetcher=fixture_fetcher,
        now=SECOND,
        max_workers=1,
    )

    assert entry_rows(db_path)[product.url]["filter_reason"] == "manual:keep"


def test_cli_collect_writes_db_and_prints_summary(tmp_path, monkeypatch, capsys):
    db_path = tmp_path / "cli.db"
    source = source_by_id("netflix")
    seen = {}

    def fake_run_collect(path, *, now=None):
        seen["now"] = now
        return run_collect(
            path,
            sources=(source,),
            fetcher=fixture_fetcher,
            now=now or FIRST,
            max_workers=1,
        )

    monkeypatch.setattr(cli, "run_collect", fake_run_collect)
    exit_code = cli.main(
        [
            "collect",
            "--db",
            str(db_path),
            "--now",
            "2026-12-06T08:00:00+08:00",
        ]
    )

    captured = capsys.readouterr()
    summary = json.loads(captured.out)
    assert exit_code == 0
    assert captured.err == ""
    assert seen["now"] == "2026-12-06T08:00:00+08:00"
    assert summary == {
        "sources": 1,
        "ok": 1,
        "failed": 0,
        "added": len(fixture_entries(source)),
        "fetched": len(fixture_entries(source)),
    }
    rows = entry_rows(db_path)
    assert len(rows) == len(fixture_entries(source))
    assert all(row["first_seen_at"] == FIRST for row in rows.values())


def test_cli_collect_reports_failure_and_exits_nonzero(
    tmp_path, monkeypatch, capsys
):
    db_path = tmp_path / "cli.db"
    meta = source_by_id("meta")
    netflix = source_by_id("netflix")

    def fake_run_collect(path, *, now=None):
        def fetcher(source: Source) -> list[Entry]:
            if source.id == "meta":
                raise RuntimeError("HTTP 503")
            return fixture_entries(source)

        return run_collect(
            path,
            sources=(meta, netflix),
            fetcher=fetcher,
            now=now or FIRST,
            max_workers=1,
        )

    monkeypatch.setattr(cli, "run_collect", fake_run_collect)
    exit_code = cli.main(["collect", "--db", str(db_path)])

    captured = capsys.readouterr()
    summary = json.loads(captured.out)
    assert exit_code == 1
    assert summary["failed"] == 1
    assert "源失败: Engineering at Meta: HTTP 503" in captured.err
    runs = {row["source_id"]: row for row in run_rows(db_path)}
    assert runs["meta"]["ok"] == 0
    assert runs["netflix"]["ok"] == 1


def test_cli_default_json_output_is_unchanged(monkeypatch, capsys):
    entry = Entry(
        "一篇",
        "https://example.com/only",
        "2026-01-02T03:04:05Z",
        "Stripe",
        summary="内部摘要",
        categories=("工程",),
    )
    monkeypatch.setattr(cli, "aggregate", lambda: ([entry], []))

    assert cli.main([]) == 0
    captured = capsys.readouterr()
    assert json.loads(captured.out) == [
        {
            "title": "一篇",
            "url": "https://example.com/only",
            "published_at": "2026-01-02T03:04:05Z",
            "source": "Stripe",
        }
    ]
    assert captured.err == ""
