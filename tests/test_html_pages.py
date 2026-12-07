"""Anthropic Engineering 与 Cursor 博客的单页 HTML 解析。夹具是实抓页面的片段。"""

from pathlib import Path

import pytest

from blog_aggregator.pages import parse_anthropic, parse_cursor

FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_anthropic_keeps_research_posts_and_drops_team_pages():
    entries = parse_anthropic(
        (FIXTURES / "anthropic-engineering.html").read_bytes()
    )
    by_url = {entry.url: entry for entry in entries}
    assert list(by_url) == [
        "https://www.anthropic.com/research/migrating-api-to-rust",
        "https://www.anthropic.com/research/AI-resistant-technical-evaluations",
    ]
    migrated = by_url["https://www.anthropic.com/research/migrating-api-to-rust"]
    assert migrated.title == "Migrating our Messages API to Rust"
    assert migrated.published_at == "2026-11-25T00:00:00Z"
    assert migrated.source == "Anthropic Engineering"
    resistant = by_url[
        "https://www.anthropic.com/research/AI-resistant-technical-evaluations"
    ]
    assert resistant.title == "Designing AI-resistant technical evaluations"
    assert resistant.published_at == "2026-01-21T00:00:00Z"
    assert all("/research/team/" not in entry.url for entry in entries)
    assert "Alignment" not in {entry.title for entry in entries}


def test_parse_cursor_reads_post_links_and_skips_topics():
    entries = parse_cursor((FIXTURES / "cursor-blog.html").read_bytes())
    by_url = {entry.url: entry for entry in entries}
    assert list(by_url) == [
        "https://cursor.com/blog/joining-spacex",
        "https://cursor.com/blog/security-incident-update",
    ]
    feature = by_url["https://cursor.com/blog/joining-spacex"]
    assert feature.title == "Cursor is now a part of SpaceX"
    assert feature.published_at == "2026-08-14T12:00:00Z"
    assert "acquired by SpaceX" not in feature.title
    listed = by_url["https://cursor.com/blog/security-incident-update"]
    assert listed.title == "An update on our recent security incident"
    assert listed.published_at == "2026-11-13T12:00:00Z"
    assert listed.source == "Cursor"
    assert "https://cursor.com/blog/topic/product" not in by_url
    assert "https://cursor.com/blog/self-driving-codebases" not in by_url
    assert "https://cursor.com/cn/blog" not in by_url


@pytest.mark.parametrize("parse", [parse_anthropic, parse_cursor])
def test_html_page_parser_rejects_empty_document(parse):
    with pytest.raises(RuntimeError, match="没有解析到条目"):
        parse(b"<html><body><p>empty</p></body></html>")
