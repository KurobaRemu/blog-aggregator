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
        "nav_subscribe": "订阅 / AI",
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
        "subscribe_title": "订阅与 AI 接入 · 工程博客聚合",
        "subscribe_kicker": "订阅与 AI 接入",
        "subscribe_h1": "订阅与 AI 接入",
        "subscribe_lede": "仅收录精选 keep 文章，每日北京时间 10:00 与 22:00 更新（建议 10:30 / 22:30 拉取）。编辑理由为中文。",
        "subscribe_meta_window": "订阅流 7 天（40–200 篇）",
        "subscribe_meta_daily": "日报归档 {days} 天",
        "subscribe_meta_weekly": "周报归档 {weeks} 周",
        "subscribe_guard": "定时任务请勿读取 /data/entries.json（浏览器全量位置数组，{entries_size} / {entries_tokens} / {entries_count} 篇，日期只有 UTC 的日）；优先使用下方轻量摘要与新鲜度接口。",
        "sub_ai_heading": "给你的 AI 订阅",
        "sub_ai_sub": "轻量、自带去重游标，可直接交给 ChatGPT Tasks、Claude、Cursor、OpenClaw 或自动化工作流。",
        "sub_badge_start": "首选入口",
        "sub_badge_llm": "推荐给模型",
        "sub_badge_cron": "定时默认",
        "sub_badge_skill": "Agent 技能",
        "sub_desc_llms": "Agent 发现索引与使用约束，一次告知所有安全地址与去重规则。",
        "sub_desc_48h_md": "最近 48 小时轻量纯文本摘要（{count} 篇，{size}，约 {tokens}），含中文编辑理由与 snapshot_id。",
        "sub_desc_48h_json": "最近 48 小时具名结构化 JSON（{count} 篇，{size}，约 {tokens}），适合工作流与脚本解析。",
        "sub_desc_skill": "可直接加载的 Cursor / OpenClaw Skill，内置两跳查新与去重流程。",
        "sub_quick_strip_label": "推荐两跳：",
        "sub_prompt_heading": "AI 每日推送 Prompt 生成器",
        "sub_prompt_sub": "勾选关注领域、标签与格式，实时拼出可直接粘贴给 ChatGPT Tasks、Claude、Cursor 或 OpenClaw 的提示词。",
        "sub_prompt_domains_label": "关注领域（可多选）",
        "sub_prompt_all_domains": "全部领域（48h 摘要）",
        "sub_prompt_format_label": "偏好格式",
        "sub_prompt_fmt_md": "Markdown（默认）",
        "sub_prompt_fmt_json": "JSON 结构化",
        "sub_prompt_copy": "复制提示词",
        "sub_prompt_summary_all": "全部领域 · 48h {fmt}",
        "sub_prompt_summary_domains": "已选 {count} 个领域 · 7d {fmt}（按 id 去重）",
        "sub_prompt_summary_tags": "已选 {count} 个标签 · 7d {fmt}",
        "sub_prompt_tags_label": "关注标签（可多选，可搜索）",
        "sub_prompt_tag_placeholder": "搜索标签，例如 PostgreSQL",
        "sub_prompt_textarea_aria": "生成的 AI 每日推送提示词",
        "sub_builder_heading": "按需订阅拼装器",
        "sub_builder_sub": "切换维度、格式与语言，实时获取规范绝对地址，适用于阅读器、自动化平台与自定义脚本。",
        "sub_builder_scope_label": "维度",
        "sub_builder_format_label": "格式",
        "sub_builder_lang_label": "语言",
        "sub_builder_scope_all": "全部",
        "sub_builder_tag_label": "或选择一个标签",
        "sub_builder_tag_placeholder": "搜索 58 个标准标签",
        "sub_builder_tag_clear": "清除标签",
        "sub_builder_fmt_rss": "RSS 订阅",
        "sub_builder_fmt_atom": "Atom 订阅",
        "sub_builder_fmt_json_feed": "JSON Feed 流",
        "sub_builder_fmt_digest_md": "Markdown 摘要",
        "sub_builder_fmt_digest_json": "JSON 摘要",
        "sub_builder_lang_zh": "中文",
        "sub_builder_lang_en": "英文",
        "sub_builder_lang_note_digest": "JSON 摘要同时含中文 reason 与可选 reason_en。Markdown 跟随语言开关。",
        "sub_builder_hint_rss": "适用于 Follow、Readwise Reader、Inoreader、n8n / Zapier RSS 节点（最近 7 天，40–200 篇）。",
        "sub_builder_hint_atom": "适用于支持 Atom 1.0 的阅读器与客户端（全局最近 7 天，40–200 篇）。",
        "sub_builder_hint_json_feed": "JSON Feed 1.1 规范，附 source_type、domains 与 tags_zh 扩展字段，适合脚本消费。",
        "sub_builder_hint_digest_md": "轻量纯文本 Markdown 摘要，带 snapshot_id 与北京时间，最省 token，适合直接交给大模型。",
        "sub_builder_hint_digest_json": "具名结构化 JSON 摘要，含 id、published_at、date_only、tags 与中文编辑理由。",
        "sub_builder_fallback_atom": "细分切片仅提供 RSS 与 JSON Feed（不含 Atom）；已为你定位同维度 RSS 地址。",
        "sub_builder_fallback_type_digest": "来源类型切片提供 RSS / JSON Feed；摘要文件已含 source_type 字段，已为你定位 48h 全局摘要便于过滤。",
        "sub_builder_result_aria": "拼装后的规范订阅地址",
        "sub_ref_heading": "完整接口与归档速查",
        "sub_ref_sub": "全部地址由构建清单单一真源生成，覆盖全局流、8 大领域、58 个标签、历史归档与元数据接口。",
        "sub_ref_global": "全局流、来源类型与时间窗口",
        "sub_ref_domains": "8 大领域订阅与 7 天摘要",
        "sub_ref_tags": "58 个标准标签订阅与 7 天摘要",
        "sub_ref_archives": "历史归档规则",
        "sub_ref_meta": "元数据与发现接口",
        "sub_col_scope": "范围 / 窗口",
        "sub_col_links": "可用地址",
        "sub_col_domain": "领域",
        "sub_col_digest_7d": "7 天摘要",
        "sub_col_feed_zh": "中文流",
        "sub_col_feed_en": "英文流",
        "sub_col_endpoint": "接口",
        "sub_col_purpose": "用途说明",
        "sub_global_feeds_row": "全局 7 天流",
        "sub_type_company_row": "公司团队流",
        "sub_type_individual_row": "个人博客流",
        "sub_win_24h": "最近 24 小时",
        "sub_win_48h": "最近 48 小时（推荐）",
        "sub_win_7d": "最近 7 天",
        "sub_win_daily": "今日日报别名",
        "sub_win_weekly": "最近 7 天周报别名",
        "sub_archive_daily_rule": "按北京时间（Asia/Shanghai）日历日 YYYY-MM-DD 切分，保留最近 {retain} 天；历史可能因补录微调，缓存 1 小时。",
        "sub_archive_weekly_rule": "按北京时间 ISO 周 YYYY-Www 切分，保留最近 {retain} 周；历史可能因补录微调，缓存 1 小时。",
        "sub_archive_retain_days": "保留 {retain} 天",
        "sub_archive_retain_weeks": "保留 {retain} 周",
        "sub_reader_heading": "阅读器订阅",
        "sub_reader_sub": "RSS、Atom、JSON Feed 与 OPML。复制按钮需要脚本；地址本身始终可见，也可直接拖进阅读器。",
        "sub_opml_curated": "8 个互斥主领域 RSS。每篇文章只出现一次，不要和全局流一起导入。",
        "sub_opml_sources": "上游 RSS OPML",
        "sub_opml_sources_en": "同一批上游源，分组为 Company teams / Personal blogs，地址不重复。",
        "sub_reader_import": "导入阅读器",
        "sub_filter_subscribe": "订阅此筛选",
        "sub_meta_fresh": "{size}；snapshot_id 等于最近 48 小时，另有 snapshots.daily 与 snapshots.domains 游标。",
        "sub_meta_feeds": "机器可读清单，包含全部 {count} 条订阅链接与归档模板。",
        "sub_meta_sources": "全部 {count} 个源的元数据（kind、source_type、主页、上游 RSS 与来源页）。",
        "sub_meta_taxonomy": "{domains} 个领域与 {tags} 个标准标签的中英双语词表。",
        "sub_meta_llms": "面向 LLM / Agent 的站点说明与推荐拉取顺序。",
        "sub_meta_skill": "可直接安装给 Cursor / OpenClaw 的 Agent Skill 说明。",
        "sub_meta_robots": "爬虫声明与 Sitemap 入口。",
        "sub_meta_sitemap": "全站 XML 站点地图（含首页、来源页、llms.txt 与订阅页）。",
        "copy_btn": "复制",
        "copy_url_btn": "复制地址",
        "copied_btn": "已复制",
        "open_btn": "打开",
        "copy_failed": "请手动复制",
    },
    "en": {
        "site_title": "Engineering Blogs",
        "site_meta": "{posts:,} posts · {sources:,} sources",
        "nav_label": "Primary",
        "nav_home": "Feed",
        "nav_sources": "Sources",
        "nav_subscribe": "Subscribe / AI",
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
        "subscribe_title": "Subscribe & AI · Engineering Blogs",
        "subscribe_kicker": "Syndication & AI",
        "subscribe_h1": "Subscribe & Connect AI",
        "subscribe_lede": "Curated keep-only posts, updated at 10:00 & 22:00 Asia/Shanghai (poll at 10:30 / 22:30). English feeds use English notes.",
        "subscribe_meta_window": "7d feeds (40–200 items)",
        "subscribe_meta_daily": "{days}d daily archive",
        "subscribe_meta_weekly": "{weeks}w weekly archive",
        "subscribe_guard": "Avoid fetching /data/entries.json in agents or cron (browser positional array, {entries_size} / {entries_tokens} / {entries_count} posts, dates truncated to UTC days). Use the lightweight digests below.",
        "sub_ai_heading": "Connect Your AI",
        "sub_ai_sub": "Compact, deduplication-ready endpoints for ChatGPT Tasks, Claude, Cursor, OpenClaw, and scheduled workflows.",
        "sub_badge_start": "Start here",
        "sub_badge_llm": "Best for LLMs",
        "sub_badge_cron": "Cron default",
        "sub_badge_skill": "Agent skill",
        "sub_desc_llms": "Agent discovery map with canonical endpoints, rules, and anti-bloat guardrails.",
        "sub_desc_48h_md": "Last 48 hours plain-text digest ({count} posts, {size}, {tokens}) with editor notes and snapshot_id.",
        "sub_desc_48h_json": "Last 48 hours named-field JSON ({count} posts, {size}, {tokens}) for cron, n8n, Coze, and scripts.",
        "sub_desc_skill": "Drop-in Cursor / OpenClaw skill with check-then-fetch freshness and deduplication.",
        "sub_quick_strip_label": "Check first:",
        "sub_prompt_heading": "Daily AI Briefing Prompt Builder",
        "sub_prompt_sub": "Pick domains, tags, and a format to generate a ready-to-paste prompt for ChatGPT Tasks, Claude, Cursor, or OpenClaw.",
        "sub_prompt_domains_label": "Topics (multi-select)",
        "sub_prompt_all_domains": "All domains (48h digest)",
        "sub_prompt_format_label": "Format",
        "sub_prompt_fmt_md": "Markdown (default)",
        "sub_prompt_fmt_json": "Structured JSON",
        "sub_prompt_copy": "Copy prompt",
        "sub_prompt_summary_all": "All domains · 48h {fmt}",
        "sub_prompt_summary_domains": "{count} domain(s) · 7d {fmt} (dedupe by id)",
        "sub_prompt_summary_tags": "{count} tags · 7d {fmt}",
        "sub_prompt_tags_label": "Tags (multi-select, searchable)",
        "sub_prompt_tag_placeholder": "Search tags, for example PostgreSQL",
        "sub_prompt_textarea_aria": "Generated daily AI briefing prompt",
        "sub_builder_heading": "Custom Feed Builder",
        "sub_builder_sub": "Switch scope, format, and language to assemble the canonical URL for readers, automations, or scripts.",
        "sub_builder_scope_label": "Scope",
        "sub_builder_format_label": "Format",
        "sub_builder_lang_label": "Language",
        "sub_builder_scope_all": "All",
        "sub_builder_tag_label": "Or pick one tag",
        "sub_builder_tag_placeholder": "Search the 58 canonical tags",
        "sub_builder_tag_clear": "Clear tag",
        "sub_builder_fmt_rss": "RSS 2.0",
        "sub_builder_fmt_atom": "Atom 1.0",
        "sub_builder_fmt_json_feed": "JSON Feed 1.1",
        "sub_builder_fmt_digest_md": "Markdown Digest",
        "sub_builder_fmt_digest_json": "JSON Digest",
        "sub_builder_lang_zh": "Chinese",
        "sub_builder_lang_en": "English",
        "sub_builder_lang_note_digest": "JSON digests keep the Chinese reason plus optional reason_en. Markdown follows the language toggle.",
        "sub_builder_hint_rss": "For Follow, Readwise Reader, Inoreader, and n8n / Zapier RSS nodes (last 7d, 40–200 items).",
        "sub_builder_hint_atom": "For Atom 1.0 readers and syndication clients (global last 7d, 40–200 items).",
        "sub_builder_hint_json_feed": "JSON Feed 1.1 with source_type, domains, and tags_zh extensions for scripts.",
        "sub_builder_hint_digest_md": "Plain-text Markdown digest with snapshot_id and Asia/Shanghai timestamps; lowest token footprint.",
        "sub_builder_hint_digest_json": "Named-field JSON digest with id, published_at, date_only, tags, and editor notes.",
        "sub_builder_fallback_atom": "Slices publish RSS and JSON Feed (no Atom); showing the matching RSS feed instead.",
        "sub_builder_fallback_type_digest": "Source-type slices publish RSS & JSON Feed; digests already include source_type, so the 48h digest is shown below.",
        "sub_builder_result_aria": "Assembled canonical subscription URL",
        "sub_ref_heading": "Endpoints & Archive Reference",
        "sub_ref_sub": "Every endpoint comes from one syndication manifest: global feeds, 8 domains, 58 tags, archives, and metadata.",
        "sub_ref_global": "Global Feeds, Types & Time Windows",
        "sub_ref_domains": "8 Domain Feeds & 7d Digests",
        "sub_ref_tags": "58 tag feeds and 7-day digests",
        "sub_ref_archives": "Archive Rules",
        "sub_ref_meta": "Metadata & Discovery",
        "sub_col_scope": "Scope / Window",
        "sub_col_links": "Endpoints",
        "sub_col_domain": "Domain",
        "sub_col_digest_7d": "7d Digest",
        "sub_col_feed_zh": "Chinese Feeds",
        "sub_col_feed_en": "English Feeds",
        "sub_col_endpoint": "Endpoint",
        "sub_col_purpose": "Purpose",
        "sub_global_feeds_row": "Global 7d feeds",
        "sub_type_company_row": "Team blogs",
        "sub_type_individual_row": "Indie blogs",
        "sub_win_24h": "Last 24 hours",
        "sub_win_48h": "Last 48 hours (default)",
        "sub_win_7d": "Last 7 days",
        "sub_win_daily": "Today alias",
        "sub_win_weekly": "Weekly alias",
        "sub_archive_daily_rule": "Partitioned by Asia/Shanghai calendar date (YYYY-MM-DD), retaining the last {retain} days; cached for 1 hour as backfills may append.",
        "sub_archive_weekly_rule": "Partitioned by Asia/Shanghai ISO week (YYYY-Www), retaining the last {retain} weeks; cached for 1 hour as backfills may append.",
        "sub_archive_retain_days": "{retain} days retained",
        "sub_archive_retain_weeks": "{retain} weeks retained",
        "sub_reader_heading": "Reader feeds",
        "sub_reader_sub": "RSS, Atom, JSON Feed, and OPML. Copy buttons need JavaScript; the URLs stay visible and can be dragged into a reader.",
        "sub_opml_curated": "Eight mutually exclusive primary-domain RSS feeds. Each post appears once.",
        "sub_opml_sources": "Upstream RSS OPML",
        "sub_opml_sources_en": "The same upstream feeds, grouped as Company teams and Personal blogs, with no duplicate URLs.",
        "sub_reader_import": "Add to reader",
        "sub_filter_subscribe": "Subscribe to this filter",
        "sub_meta_fresh": "{size}; snapshot_id matches the last 48 hours, with snapshots.daily and snapshots.domains cursors.",
        "sub_meta_feeds": "Machine-readable manifest listing all {count} feed and digest URLs plus archive templates.",
        "sub_meta_sources": "Metadata for all {count} sources (kind, source_type, homepage, upstream RSS, and source page).",
        "sub_meta_taxonomy": "Bilingual glossary of {domains} domains and {tags} canonical tags.",
        "sub_meta_llms": "LLM / Agent overview with recommended polling order and constraints.",
        "sub_meta_skill": "Drop-in Agent Skill file for Cursor and OpenClaw.",
        "sub_meta_robots": "Crawler directives and Sitemap location.",
        "sub_meta_sitemap": "XML sitemap covering home, source pages, llms.txt, and subscribe pages.",
        "copy_btn": "Copy",
        "copy_url_btn": "Copy URL",
        "copied_btn": "Copied",
        "open_btn": "Open",
        "copy_failed": "Select & copy",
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
    ("copiedBtn", "copied_btn"),
    ("copyFailed", "copy_failed"),
    ("promptSummaryAll", "sub_prompt_summary_all"),
    ("promptSummaryDomains", "sub_prompt_summary_domains"),
    ("promptSummaryTags", "sub_prompt_summary_tags"),
    ("builderHintRss", "sub_builder_hint_rss"),
    ("builderHintAtom", "sub_builder_hint_atom"),
    ("builderHintJsonFeed", "sub_builder_hint_json_feed"),
    ("builderHintDigestMd", "sub_builder_hint_digest_md"),
    ("builderHintDigestJson", "sub_builder_hint_digest_json"),
    ("builderFallbackAtom", "sub_builder_fallback_atom"),
    ("builderFallbackTypeDigest", "sub_builder_fallback_type_digest"),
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
