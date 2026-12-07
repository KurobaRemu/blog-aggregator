import pytest

from blog_aggregator.taxonomy import (
    CANONICAL_GROUPS,
    CANONICAL_TAGS,
    CANONICAL_TAG_SET,
    TAG_ALIASES,
    TAG_LABELS_EN,
    format_taxonomy_for_prompt,
    normalize_topics,
    resolve_tag_query,
    tag_label,
    topic_resolution,
)


def test_canonical_tags_are_unique_nonempty_and_grouped() -> None:
    assert len(CANONICAL_TAGS) == 58
    assert len(CANONICAL_TAG_SET) == 58
    assert all(isinstance(tag, str) and tag.strip() and tag == tag.strip() for tag in CANONICAL_TAGS)
    assert [len(tags) for _name, tags in CANONICAL_GROUPS] == [
        8, 8, 8, 5, 5, 11, 6, 7,
    ]
    assert [tag for _name, tags in CANONICAL_GROUPS for tag in tags] == list(
        CANONICAL_TAGS
    )


def test_aliases_target_canonical_tags_without_empty_keys() -> None:
    assert TAG_ALIASES
    for alias, target in TAG_ALIASES.items():
        assert alias.strip()
        assert target in CANONICAL_TAG_SET
        canonical, via = topic_resolution(alias)
        assert canonical == target
        assert via in {"alias", "canonical", "compact"}


@pytest.mark.parametrize(
    ("alias", "expected"),
    [
        ("ai engineering", "AI工程"),
        ("ai agents", "AI Agent"),
        ("debugging", "调试"),
        ("postgres", "PostgreSQL"),
        ("rails", "Ruby"),
        ("aws lambda", "Serverless"),
        ("testing", "测试工程"),
        ("observability", "可观测性"),
        ("security", "安全"),
        ("distributed systems", "分布式系统"),
        ("performance", "性能优化"),
        ("  PostgreSQL  ", "PostgreSQL"),
        ("API 设计", "API设计"),
        ("k8s", "Kubernetes"),
    ],
)
def test_normalize_topics_matches_aliases_and_canonical_forms(
    alias: str, expected: str
) -> None:
    assert normalize_topics([alias]) == (expected,)


def test_normalize_topics_filters_dedupes_and_limits() -> None:
    assert normalize_topics(
        ["postgres", "  性能优化  ", "nope", "debugging", "rails", None, 3],
    ) == ("PostgreSQL", "性能优化", "调试")
    assert normalize_topics(["数据库", "database", "数据库"]) == ("数据库",)
    assert normalize_topics(["完全未知", ""]) == ()
    assert normalize_topics(["PostgreSQL", "Redis"], limit=1) == ("PostgreSQL",)
    assert normalize_topics("postgres") == ("PostgreSQL",)


def test_english_labels_cover_canonical_tags_and_resolve() -> None:
    assert set(TAG_LABELS_EN) == set(CANONICAL_TAGS)
    assert len({label.casefold() for label in TAG_LABELS_EN.values()}) == 58
    for tag, label in TAG_LABELS_EN.items():
        assert label.strip() == label
        assert tag_label(tag, "zh") == tag
        assert tag_label(tag, "en") == label
        assert resolve_tag_query(tag) == tag
        assert resolve_tag_query(f"  {label.upper()}  ") == tag
    assert resolve_tag_query("distributed systems") == "分布式系统"
    assert resolve_tag_query("  api   design ") == "API设计"
    assert resolve_tag_query("完全未知") is None
    assert tag_label("postgres", "en") == "PostgreSQL"


def test_format_taxonomy_for_prompt_lists_every_tag() -> None:
    prompt = format_taxonomy_for_prompt()
    assert "受控标签词表" in prompt
    for group, tags in CANONICAL_GROUPS:
        assert group in prompt
        for tag in tags:
            assert tag in prompt
