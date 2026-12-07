import json
import subprocess
from pathlib import Path

from blog_aggregator.i18n import (
    DOMAIN_META,
    STRINGS,
    is_chinese_title,
    title_display,
)
from blog_aggregator.models import Entry
from blog_aggregator.site import APP_JS, build_site
from blog_aggregator.store import Store
from blog_aggregator.taxonomy import CANONICAL_GROUPS

from test_site import node_binary


def test_ui_dictionaries_cover_the_same_keys() -> None:
    assert set(STRINGS["zh"]) == set(STRINGS["en"])
    for key, value in STRINGS["zh"].items():
        assert value.strip()
        assert STRINGS["en"][key].strip()
        assert value != STRINGS["en"][key] or key in {"meta_prompt"}
    assert len(DOMAIN_META) == len(CANONICAL_GROUPS) == 8
    for meta in DOMAIN_META:
        assert meta.id and meta.zh and meta.en
        assert meta.short_zh and meta.short_en
    for key in (
        "freshness_down",
        "freshness_stale",
        "freshness_low",
        "freshness_ok",
    ):
        assert STRINGS["zh"][key]
        assert STRINGS["en"][key]


def test_title_display_follows_language_rules() -> None:
    assert is_chinese_title("数据库内核")
    assert not is_chinese_title("How We Scale PostgreSQL")

    translated = title_display(
        "How We Scale PostgreSQL",
        "如何扩展 PostgreSQL",
        None,
        "zh",
    )
    assert translated.primary == "如何扩展 PostgreSQL"
    assert translated.subtitle == "How We Scale PostgreSQL"

    same = title_display(
        "如何扩展 PostgreSQL",
        "如何扩展 PostgreSQL",
        "Scaling PostgreSQL",
        "zh",
    )
    assert same.primary == "如何扩展 PostgreSQL"
    assert same.subtitle == ""

    pending = title_display("How We Scale PostgreSQL", None, None, "zh")
    assert pending.primary == "How We Scale PostgreSQL"
    assert pending.subtitle == ""

    english_original = title_display(
        "How We Scale PostgreSQL",
        "如何扩展 PostgreSQL",
        None,
        "en",
    )
    assert english_original.primary == "How We Scale PostgreSQL"
    assert english_original.subtitle == ""
    assert "如何扩展 PostgreSQL" in english_original.search_extra

    chinese_original = title_display(
        "数据库内核",
        None,
        "Database Internals",
        "en",
    )
    assert chinese_original.primary == "Database Internals"
    assert chinese_original.subtitle == ""
    assert chinese_original.search_extra == "数据库内核"

    fallback = title_display("数据库内核", "", None, "en")
    assert fallback.primary == "数据库内核"


def test_bilingual_pages_render_editorial_feed_and_preserve_query(
    tmp_path: Path,
) -> None:
    db_path = tmp_path / "entries.db"
    verdicts_path = tmp_path / "verdicts.jsonl"
    out_dir = tmp_path / "site"
    with Store(db_path) as store:
        store.save_source_result(
            "alpha",
            [
                Entry(
                    "How We Scale PostgreSQL",
                    "https://example.com/en",
                    "2026-12-06T00:00:00Z",
                    "Alpha",
                    categories=("RawRSSCategoryShouldHide",),
                ),
                Entry(
                    "数据库内核随笔",
                    "https://example.com/zh",
                    "2026-12-07T00:00:00Z",
                    "Alpha",
                    categories=("AnotherRawCat",),
                ),
                Entry(
                    "Unreviewed English Post",
                    "https://example.com/unreviewed",
                    "2026-12-08T00:00:00Z",
                    "Alpha",
                ),
            ],
            fetched_at="2026-12-08T00:00:00Z",
        )
    verdicts_path.write_text(
        "\n".join(
            json.dumps(record, ensure_ascii=False)
            for record in (
                {
                    "url": "https://example.com/en",
                    "verdict": "keep",
                    "reason": "内核",
                    "topics": ["分布式系统"],
                    "title_zh": "如何扩展 PostgreSQL",
                    "model": "fake",
                    "prompt_version": "v1",
                    "input_source": "article",
                    "judged_at": "2026-12-08T00:00:00Z",
                },
                {
                    "url": "https://example.com/zh",
                    "verdict": "keep",
                    "reason": "内核",
                    "topics": ["数据库"],
                    "title_en": "Database Kernel Notes",
                    "model": "fake",
                    "prompt_version": "v1",
                    "input_source": "article",
                    "judged_at": "2026-12-08T00:00:00Z",
                },
            )
        )
        + "\n",
        encoding="utf-8",
    )
    result = build_site(
        db_path, out_dir, verdicts_path=verdicts_path, sources=()
    )
    assert result.tag_count == 2

    zh_home = (out_dir / "index.html").read_text(encoding="utf-8")
    en_home = (out_dir / "en" / "index.html").read_text(encoding="utf-8")
    zh_source = (out_dir / "sources" / "alpha.html").read_text(encoding="utf-8")
    en_source = (out_dir / "en" / "sources" / "alpha.html").read_text(
        encoding="utf-8"
    )

    # Anti-FOUC theme script & reader hygiene across all bilingual pages
    for document in (zh_home, en_home, zh_source, en_source):
        assert "data-theme-init" in document
        assert "ba_theme" in document
        assert 'id="theme-toggle"' in document
        assert "RawRSSCategoryShouldHide" not in document
        assert "AnotherRawCat" not in document
        for ops_term in ("存量", "未判定", "LLM drop", "Archived", "Pending"):
            assert ops_term not in document

    assert 'lang="zh-CN"' in zh_home
    assert 'lang="en"' in en_home
    assert 'data-index-url="./data/entries.json"' in zh_home
    assert 'data-index-url="../data/entries.json"' in en_home
    assert ">EN</a>" in zh_home
    assert 'href="./en/index.html"' in zh_home
    assert ">中文</a>" in en_home
    assert 'href="../index.html"' in en_home
    assert "如何扩展 PostgreSQL" in zh_home
    assert 'class="feed-subtitle">How We Scale PostgreSQL</div>' in zh_home
    assert "数据库内核随笔" in zh_home
    assert "Database Kernel Notes" not in zh_home
    assert "Unreviewed English Post" in zh_home
    assert "How We Scale PostgreSQL" in en_home
    assert "Database Kernel Notes" in en_home
    assert "数据库内核随笔" not in en_home
    assert 'href="../en/sources/alpha.html"' in zh_source
    assert 'href="../../sources/alpha.html"' in en_source
    assert "Distributed Systems" in en_home
    assert "tag=%E5%88%86%E5%B8%83%E5%BC%8F%E7%B3%BB%E7%BB%9F" in en_home
    assert "All posts" in en_home
    assert "全部文章" in zh_home

    entries_json = json.loads(
        (out_dir / "data" / "entries.json").read_text(encoding="utf-8")
    )
    assert entries_json["version"] == 3
    assert len(entries_json["domains"]) == 8
    assert len(entries_json["tags"]) == 58
    assert "categories" not in entries_json
    by_orig = {row[0]: row for row in entries_json["entries"]}
    assert by_orig["How We Scale PostgreSQL"][1] == "如何扩展 PostgreSQL"
    assert by_orig["数据库内核随笔"][2] == "Database Kernel Notes"
    assert by_orig["Unreviewed English Post"][1] == ""

    node = node_binary()
    if node is None:
        return
    payload = json.dumps(entries_json, ensure_ascii=False)
    probe = tmp_path / "probe.js"
    probe.write_text(
        'document.documentElement.lang = "zh-CN";\n'
        'window.location.search = "?tag=Distributed%20Systems&q=Scale";\n'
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
  const titles = [...document.querySelectorAll("#feed-list .feed-title")]
    .map((node) => node.textContent);
  assert.deepEqual(titles, ["如何扩展 PostgreSQL"]);
  const sub = document.querySelector("#feed-list .feed-subtitle");
  assert.equal(sub.textContent, "How We Scale PostgreSQL");
  assert.match(window.location.search, /tag=%E5%88%86%E5%B8%83%E5%BC%8F%E7%B3%BB%E7%BB%9F/);
  assert.match(window.location.search, /q=Scale/);
  const href = document.getElementById("lang-switch").getAttribute("href");
  assert.match(href, /^\.\/en\/index\.html\?/);
  assert.match(href, /tag=%E5%88%86%E5%B8%83%E5%BC%8F%E7%B3%BB%E7%BB%9F/);
  assert.match(href, /q=Scale/);
  console.log("I18N_FEED_OK");
}, 0);
""",
        encoding="utf-8",
    )
    result_probe = subprocess.run(
        [node, str(Path(__file__).parent / "dom_harness.js"), str(probe)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result_probe.returncode == 0, result_probe.stdout + result_probe.stderr
    assert "I18N_FEED_OK" in result_probe.stdout
