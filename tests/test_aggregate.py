from blog_aggregator.aggregate import merge_results
from blog_aggregator.catalog import SOURCES
from blog_aggregator.cli import render_result
from blog_aggregator.models import Entry


def test_failure_of_one_source_keeps_the_rest_and_exits_nonzero(capsys):
    kept = Entry("保留", "https://example.com/a", "2026-10-01T00:00:00Z", "Netflix TechBlog")
    duplicate = Entry("重复", "https://example.com/a", "2026-10-02T00:00:00Z", "Engineering at Meta")
    undated = Entry("无时间", "https://example.com/b", "", "Engineering at Meta")
    results = []
    for source in SOURCES:
        if source.id == "uber":
            results.append((source, RuntimeError("HTTP 503")))
        elif source.id == "netflix":
            results.append((source, [kept]))
        elif source.id == "meta":
            results.append((source, [duplicate, undated]))
        else:
            results.append((source, []))
    entries, errors = merge_results(results)
    assert [(entry.url, entry.source) for entry in entries] == [
        ("https://example.com/a", "Netflix TechBlog"),
        ("https://example.com/b", "Engineering at Meta"),
    ]
    assert errors == ["Uber Engineering: HTTP 503"]
    assert render_result(entries, errors) == 1
    captured = capsys.readouterr()
    assert "源失败: Uber Engineering: HTTP 503" in captured.err
    assert "https://example.com/b" in captured.out


def test_success_exits_zero(capsys):
    entry = Entry("一篇", "https://example.com/only", "2026-01-02T03:04:05Z", "Stripe")
    assert render_result([entry], []) == 0
    captured = capsys.readouterr()
    assert captured.err == ""
    assert '"published_at": "2026-01-02T03:04:05Z"' in captured.out
