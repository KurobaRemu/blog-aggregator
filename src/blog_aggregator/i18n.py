"""站点 UI 文案、领域元信息与标题展示。

`zh` / `en` 两套字典覆盖首页阅读流、主题侧栏、移动抽屉、来源目录与运维健康视图。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from blog_aggregator.taxonomy import CANONICAL_GROUPS

_HAN = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")


@dataclass(frozen=True)
class DomainMeta:
    id: str
    zh: str
    en: str
    short_zh: str
    short_en: str


DOMAIN_META: tuple[DomainMeta, ...] = (
    DomainMeta(
        id="backend",
        zh="后端与架构",
        en="Backend & Architecture",
        short_zh="后端架构",
        short_en="Backend",
    ),
    DomainMeta(
        id="data",
        zh="数据与存储",
        en="Data & Storage",
        short_zh="数据存储",
        short_en="Data",
    ),
    DomainMeta(
        id="infra",
        zh="基础设施与云原生",
        en="Infra & Cloud Native",
        short_zh="基础设施",
        short_en="Infra",
    ),
    DomainMeta(
        id="perf",
        zh="可观测性与性能",
        en="Observability & Perf",
        short_zh="性能观测",
        short_en="Perf",
    ),
    DomainMeta(
        id="ai",
        zh="AI 与机器学习",
        en="AI & Machine Learning",
        short_zh="AI / ML",
        short_en="AI & ML",
    ),
    DomainMeta(
        id="lang",
        zh="编程语言与底层",
        en="Languages & Systems",
        short_zh="语言底层",
        short_en="Languages",
    ),
    DomainMeta(
        id="frontend",
        zh="前端与客户端",
        en="Frontend & Mobile",
        short_zh="前端移动",
        short_en="Frontend",
    ),
    DomainMeta(
        id="eng",
        zh="工程效能与安全",
        en="Eng & Security",
        short_zh="工程安全",
        short_en="Eng & Sec",
    ),
)

_DOMAIN_BY_ZH: dict[str, DomainMeta] = {item.zh: item for item in DOMAIN_META}

if tuple(group for group, _tags in CANONICAL_GROUPS) != tuple(
    item.zh for item in DOMAIN_META
):
    raise ValueError("DOMAIN_META must match CANONICAL_GROUPS order and names")


def domain_meta(group_zh: str) -> DomainMeta:
    return _DOMAIN_BY_ZH[group_zh]


STRINGS: dict[str, dict[str, str]] = {
    "zh": {
        "site_title": "工程博客聚合",
        "site_meta": "{posts:,} 篇 · {sources:,} 源",
        "nav_label": "主导航",
        "nav_home": "文章",
        "nav_sources": "来源",
        "theme_to_dark": "夜间",
        "theme_to_light": "日间",
        "theme_toggle_aria": "切换日间或夜间主题",
        "home_title": "工程博客聚合",
        "home_empty": "暂无可展示的文章。",
        "search_placeholder": "搜索标题、来源、标签…",
        "search_aria": "搜索文章",
        "all_posts": "全部文章",
        "all_short": "全部",
        "type_all": "全部",
        "type_company": "公司团队",
        "type_individual": "个人博客",
        "type_badge_company": "公司",
        "type_badge_individual": "个人",
        "type_filter_label": "来源类型筛选",
        "filter_type": "类型：{name}",
        "tags_btn": "标签",
        "drawer_title": "主题标签",
        "drawer_close": "关闭标签抽屉",
        "clear_filters": "清除",
        "show_results": "查看结果 ({count})",
        "filter_search": "搜索：{q}",
        "filter_source": "来源：{name}",
        "shown_count": "显示 {shown} / {total} 篇",
        "load_next": "加载下一批",
        "load_next_left": "加载下一批（剩余 {left} 篇）",
        "end_of_feed": "已展示全部 {total} 篇文章",
        "empty_match": "没有找到匹配的文章，试试放宽筛选条件。",
        "undated": "更早",
        "noscript_more": "当前静态展示最新 {shown} 篇（共 {total} 篇）；开启 JavaScript 可实时筛选并加载全部文章。",
        "load_error": "文章索引加载失败：",
        "topics_label": "主题标签",
        "domains_label": "领域筛选",
        "unsupported": "不支持的链接协议",
        "sources_title": "工程博客聚合 · 来源",
        "sources_h1": "来源目录",
        "sources_lede": "{count} 个工程博客源 · {active} 个含已收录文章",
        "tab_directory": "阅读目录",
        "tab_health": "运维健康",
        "source_search_ph": "搜索来源名称、域名或标签…",
        "source_search_aria": "搜索来源",
        "source_posts_count": "{count} 篇",
        "source_no_posts": "暂无已收录文章",
        "sources_empty_match": "没有匹配的来源。",
        "col_source": "来源",
        "col_status": "状态",
        "col_cadence": "近90天与频率",
        "col_last_ok": "最近成功",
        "col_last_error": "最近错误",
        "col_count": "总条目",
        "sources_note": "「最近错误」记录最近一次抓取失败原因，后续成功抓取后仍保留备查。",
        "back_to_sources": "← 来源目录",
        "link_home": "主页",
        "link_feed": "RSS",
        "source_meta_posts": "{count} 篇文章",
        "source_ops_summary": "抓取状态与诊断",
        "meta_last_ok": "最近成功抓取",
        "meta_last_error": "最近错误",
        "meta_count": "入库总数",
        "meta_freshness": "活跃状态",
        "empty_visible": "该来源暂无可展示的文章。",
        "filtered_summary": "已收起未收录条目（{count}）",
        "reason_filter": "分类过滤：",
        "reason_drop": "筛除原因：",
        "meta_model": "模型 {model}",
        "meta_prompt": "prompt {version}",
        "meta_input": "输入 {source}",
        "source_title": "{name} · 工程博客聚合",
        "freshness_down": "入口失效",
        "freshness_stale": "疑似停更",
        "freshness_low": "低频",
        "freshness_ok": "正常",
        "freshness_dated": "距今 {days} 天 · 近90天 {count} 篇 · 平均 {avg} 天/篇",
        "freshness_undated": "近90天 {count} 篇 · 无带日期条目",
        "browse_redirect_title": "正在跳转 · 工程博客聚合",
        "browse_redirect_msg": "筛选与搜索已整合至文章首页，正在跳转…",
        "browse_redirect_link": "前往文章首页",
        "footer_brand": "工程博客聚合 · 精选工程技术文章",
        "footer_updated": "更新于 {time}",
    },
    "en": {
        "site_title": "Engineering Blogs",
        "site_meta": "{posts:,} posts · {sources:,} sources",
        "nav_label": "Primary",
        "nav_home": "Feed",
        "nav_sources": "Sources",
        "theme_to_dark": "Dark",
        "theme_to_light": "Light",
        "theme_toggle_aria": "Toggle light or dark theme",
        "home_title": "Engineering Blogs",
        "home_empty": "No posts to show yet.",
        "search_placeholder": "Search titles, sources, tags…",
        "search_aria": "Search posts",
        "all_posts": "All posts",
        "all_short": "All",
        "type_all": "All",
        "type_company": "Teams",
        "type_individual": "Indie",
        "type_badge_company": "Team",
        "type_badge_individual": "Indie",
        "type_filter_label": "Filter by source type",
        "filter_type": "Type: {name}",
        "tags_btn": "Tags",
        "drawer_title": "Topics",
        "drawer_close": "Close tag drawer",
        "clear_filters": "Clear",
        "show_results": "Show results ({count})",
        "filter_search": "Search: {q}",
        "filter_source": "Source: {name}",
        "shown_count": "Showing {shown} / {total}",
        "load_next": "Load next batch",
        "load_next_left": "Load next batch ({left} left)",
        "end_of_feed": "End of feed · {total} posts",
        "empty_match": "No matching posts. Try clearing some filters.",
        "undated": "Undated",
        "noscript_more": "Showing the latest {shown} of {total} posts statically. Enable JavaScript to filter and load more.",
        "load_error": "Failed to load feed index: ",
        "topics_label": "Topics",
        "domains_label": "Domains",
        "unsupported": "Unsupported link",
        "sources_title": "Sources · Engineering Blogs",
        "sources_h1": "Sources",
        "sources_lede": "{count} engineering blogs · {active} with published posts",
        "tab_directory": "Directory",
        "tab_health": "Feed Health",
        "source_search_ph": "Search sources, domains, or tags…",
        "source_search_aria": "Search sources",
        "source_posts_count": "{count} posts",
        "source_no_posts": "No posts yet",
        "sources_empty_match": "No matching sources.",
        "col_source": "Source",
        "col_status": "Status",
        "col_cadence": "90d & Cadence",
        "col_last_ok": "Last success",
        "col_last_error": "Last error",
        "col_count": "Total",
        "sources_note": "“Last error” preserves the latest failed fetch for inspection even after a subsequent success.",
        "back_to_sources": "← Sources",
        "link_home": "Homepage",
        "link_feed": "Feed",
        "source_meta_posts": "{count} posts",
        "source_ops_summary": "Feed health & diagnostics",
        "meta_last_ok": "Last success",
        "meta_last_error": "Last error",
        "meta_count": "Total fetched",
        "meta_freshness": "Status",
        "empty_visible": "No visible posts from this source yet.",
        "filtered_summary": "Omitted posts ({count})",
        "reason_filter": "Category filter: ",
        "reason_drop": "Omitted: ",
        "meta_model": "model {model}",
        "meta_prompt": "prompt {version}",
        "meta_input": "input {source}",
        "source_title": "{name} · Engineering Blogs",
        "freshness_down": "Feed down",
        "freshness_stale": "Likely inactive",
        "freshness_low": "Infrequent",
        "freshness_ok": "Active",
        "freshness_dated": "{days}d ago · {count} in 90d · avg {avg}d",
        "freshness_undated": "{count} in 90d · undated",
        "browse_redirect_title": "Redirecting · Engineering Blogs",
        "browse_redirect_msg": "Search and filtering now live on the main feed. Redirecting…",
        "browse_redirect_link": "Go to feed",
        "footer_brand": "Engineering Blogs · Curated technical writing",
        "footer_updated": "Updated {time}",
    },
}

_JS_KEYS = (
    ("themeToDark", "theme_to_dark"),
    ("themeToLight", "theme_to_light"),
    ("allPosts", "all_posts"),
    ("clearFilters", "clear_filters"),
    ("showResults", "show_results"),
    ("filterSearch", "filter_search"),
    ("filterSource", "filter_source"),
    ("filterType", "filter_type"),
    ("typeCompany", "type_company"),
    ("typeIndividual", "type_individual"),
    ("typeBadgeCompany", "type_badge_company"),
    ("typeBadgeIndividual", "type_badge_individual"),
    ("shownCount", "shown_count"),
    ("loadNext", "load_next"),
    ("loadNextLeft", "load_next_left"),
    ("endOfFeed", "end_of_feed"),
    ("emptyMatch", "empty_match"),
    ("undated", "undated"),
    ("loadError", "load_error"),
    ("topics", "topics_label"),
    ("unsupported", "unsupported"),
)

FRESHNESS_STATUS_KEYS = {
    "入口失效": "freshness_down",
    "疑似停更": "freshness_stale",
    "低频": "freshness_low",
    "正常": "freshness_ok",
}


def normalize_lang(lang: str | None) -> str:
    if lang and str(lang).lower().startswith("en"):
        return "en"
    return "zh"


def t(lang: str, key: str, **kwargs: object) -> str:
    """按语言取 UI 文案。未知语言回退中文。"""
    selected = normalize_lang(lang)
    try:
        template = STRINGS[selected][key]
    except KeyError:
        template = STRINGS["zh"][key]
    if not kwargs:
        return template
    return template.format(**kwargs)


def app_js_messages() -> dict[str, dict[str, str]]:
    """前端交互脚本用的双语文案。"""
    return {
        lang: {js_key: STRINGS[lang][key] for js_key, key in _JS_KEYS}
        for lang in ("zh", "en")
    }


def browse_js_messages() -> dict[str, dict[str, str]]:
    """向后兼容别名。"""
    return app_js_messages()


def is_chinese_title(title: str | None) -> bool:
    """标题里出现汉字则视为中文原题。"""
    return bool(_HAN.search(title or ""))


def html_lang(lang: str) -> str:
    return "en" if normalize_lang(lang) == "en" else "zh-CN"


@dataclass(frozen=True)
class TitleDisplay:
    primary: str
    subtitle: str
    search_extra: str


def title_display(
    title: str | None,
    title_zh: str | None,
    title_en: str | None,
    lang: str,
) -> TitleDisplay:
    """按站点语言选择主标题、可选原题小字和额外搜索文本。"""
    original = (title or "").strip()
    zh = (title_zh or "").strip()
    en = (title_en or "").strip()
    chinese = is_chinese_title(original)
    if normalize_lang(lang) == "en":
        primary = en if chinese and en else original
        extra: list[str] = []
        if original and original != primary:
            extra.append(original)
        if zh and zh not in {primary, original}:
            extra.append(zh)
        return TitleDisplay(primary, "", " ".join(extra))
    if not chinese and zh and zh != original:
        extra = [en] if en and en not in {zh, original} else []
        return TitleDisplay(zh, original, " ".join(extra))
    extra = []
    if zh and zh != original:
        extra.append(zh)
    if en and en != original and en not in extra:
        extra.append(en)
    return TitleDisplay(original, "", " ".join(extra))
