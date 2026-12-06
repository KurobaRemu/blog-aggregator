import re
from pathlib import Path

from blog_aggregator.pages import parse_oceanbase

FIXTURE = Path(__file__).parent / "fixtures" / "oceanbase.body"


def test_oceanbase_slug_links_and_chinese_dates():
    entries = parse_oceanbase(FIXTURE.read_bytes())
    by_url = {entry.url: entry for entry in entries}
    assert len(entries) == 12
    assert all(
        re.fullmatch(r"https://www\.oceanbase\.com/blog/[a-z0-9][a-z0-9-]*", entry.url)
        for entry in entries
    )
    assert all(entry.published_at for entry in entries)
    assert "https://www.oceanbase.com/conference2026" not in by_url
    assert not any("/blog/author/" in entry.url for entry in entries)
    assert not any("OceanBase AI 数据大会" in entry.title for entry in entries)
    article = by_url[
        "https://www.oceanbase.com/blog/oceanbase-product-evolution-database-ai-data-platform"
    ]
    assert article.title == "OceanBase 产品版图演进：从核心数据库到 AI 数据平台"
    assert article.published_at == "2026-11-30T00:00:00Z"
