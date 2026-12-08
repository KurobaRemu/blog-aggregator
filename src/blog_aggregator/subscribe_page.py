"""站内双语订阅与 AI 接入引导页主体渲染。

全部订阅地址与归档模板均来自 `blog_aggregator.syndication` 单一真源，
不在此模块内硬编码第二套路径。
"""

from __future__ import annotations

import html
import json

from blog_aggregator.i18n import DOMAIN_META, t
from blog_aggregator.syndication import (
    ARCHIVE_SPECS,
    DAILY_ARCHIVE_DAYS,
    WEEKLY_ARCHIVE_WEEKS,
    subscribe_manifest,
)


def _esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def _embed_json(payload: object) -> str:
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return raw.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


def _short_mime(media_type: str) -> str:
    return media_type.split(";", 1)[0].strip()


def _default_prompt(
    lang: str,
    by_id: dict[str, dict[str, object]],
) -> str:
    llms = str(by_id["meta-llms"]["url"])
    fresh = str(by_id["digest-fresh"]["url"])
    digest_md = str(by_id["digest-window-48h-md"]["url"])
    if lang == "en":
        return (
            "Generate a daily Engineering Blogs briefing at 10:30 Asia/Shanghai:\n"
            f"1. Read the agent index first: {llms}\n"
            f"2. Check freshness at {fresh} — if snapshot_id matches your last run, reply \"No new posts\" and stop.\n"
            f"3. Fetch the last 48 hours digest (Markdown): {digest_md}\n"
            "4. Skip any post whose canonical URL (id) you already reported, pick up to 8 high-signal posts, and list: title, source, a short takeaway (note: editor notes in the feed are in Chinese), and link.\n"
            "5. Never fetch /data/entries.json (full browser positional index, ~340k tokens)."
        )
    return (
        "请每天北京时间 10:30 为我生成「工程博客聚合」每日技术简报：\n"
        f"1. 先打开说明文件：{llms}\n"
        f"2. 检查新鲜度：{fresh} ；若 snapshot_id 与上次相同，直接回复「今日无新文章」并结束。\n"
        f"3. 读取最近 48 小时摘要（Markdown）：{digest_md}\n"
        "4. 仅挑选文章规范链接（id）不在你已推送记录中的新文章，精选不超过 8 篇，逐条输出：中文标题、来源、一句话编辑理由、原文链接。\n"
        "5. 不要读取 /data/entries.json（浏览器全量位置数组，约 34 万 token）。"
    )


def _copy_btn(
    text: str,
    label: str,
    *,
    cls: str = "sub-btn",
    btn_id: str | None = None,
) -> str:
    id_attr = f' id="{_esc(btn_id)}"' if btn_id else ""
    return (
        f'<button type="button"{id_attr} class="{_esc(cls)}" '
        f'data-copy-text="{_esc(text)}" data-label-orig="{_esc(label)}">'
        f"{_esc(label)}</button>"
    )


def _open_link(
    url: str,
    label: str,
    *,
    cls: str = "sub-btn sub-btn-ghost",
    link_id: str | None = None,
) -> str:
    id_attr = f' id="{_esc(link_id)}"' if link_id else ""
    return (
        f'<a{id_attr} class="{_esc(cls)}" href="{_esc(url)}" '
        f'target="_blank" rel="noopener noreferrer">{_esc(label)} ↗</a>'
    )


def _link_chip(link: dict[str, object], short_label: str, *, lang: str) -> str:
    url = str(link["url"])
    copy_label = t(lang, "copy_btn")
    return (
        '<span class="sub-chip">'
        f'<a class="sub-chip-link" href="{_esc(url)}" target="_blank" '
        f'rel="noopener noreferrer" title="{_esc(url)}">{_esc(short_label)}</a>'
        f'<button type="button" class="sub-chip-copy" '
        f'data-copy-text="{_esc(url)}" data-label-orig="{_esc(copy_label)}" '
        f'aria-label="{_esc(copy_label)} {_esc(short_label)}">'
        f"{_esc(copy_label)}</button>"
        "</span>"
    )


def render_subscribe_main(*, lang: str, origin: str | None = None) -> str:
    """渲染 `/subscribe/` 或 `/en/subscribe/` 的主体 HTML。"""
    manifest = subscribe_manifest(origin)
    base = str(manifest["origin"])
    raw_links = list(manifest["links"])  # type: ignore[arg-type]
    by_id: dict[str, dict[str, object]] = {
        str(item["id"]): item for item in raw_links
    }

    copy_label = t(lang, "copy_btn")
    copy_url_label = t(lang, "copy_url_btn")
    open_label = t(lang, "open_btn")

    # ---- Section 1A: Featured AI Cards ----
    featured_specs = (
        ("meta-llms", "sub_badge_start", "sub_desc_llms", True),
        ("digest-window-48h-md", "sub_badge_llm", "sub_desc_48h_md", False),
        ("digest-window-48h-json", "sub_badge_cron", "sub_desc_48h_json", False),
        ("meta-skill", "sub_badge_skill", "sub_desc_skill", False),
    )
    ai_cards: list[str] = []
    for link_id, badge_key, desc_key, is_primary in featured_specs:
        item = by_id[link_id]
        title = str(item["label_en"] if lang == "en" else item["label_zh"])
        url = str(item["url"])
        card_cls = "sub-card sub-card-featured" if is_primary else "sub-card"
        ai_cards.append(
            f'<article class="{card_cls}">'
            '<div class="sub-card-head">'
            f'<h3 class="sub-card-title">{_esc(title)}</h3>'
            f'<span class="sub-badge">{_esc(t(lang, badge_key))}</span>'
            "</div>"
            f'<p class="sub-card-desc">{_esc(t(lang, desc_key))}</p>'
            '<div class="sub-url-row">'
            f'<code class="sub-url-code">{_esc(url)}</code>'
            "</div>"
            '<div class="sub-card-actions">'
            f'{_copy_btn(url, copy_url_label, cls="sub-btn sub-btn-primary" if is_primary else "sub-btn")}'
            f"{_open_link(url, open_label)}"
            "</div>"
            "</article>"
        )

    fresh_item = by_id["digest-fresh"]
    daily_item = by_id["daily-latest-md"]
    quick_strip = (
        '<div class="sub-quick-strip">'
        f'<span class="sub-quick-label">{_esc(t(lang, "sub_quick_strip_label"))}</span>'
        f'{_link_chip(fresh_item, str(fresh_item["path"]), lang=lang)}'
        f'{_link_chip(daily_item, str(daily_item["path"]), lang=lang)}'
        "</div>"
    )

    # ---- Section 1B: Interactive AI Daily Briefing Prompt Generator ----
    domain_pills = [
        '<button type="button" class="sub-pill is-active" '
        'data-prompt-domain="" aria-pressed="true">'
        f'{_esc(t(lang, "sub_prompt_all_domains"))}</button>'
    ]
    for meta in DOMAIN_META:
        label = meta.short_en if lang == "en" else meta.zh
        domain_pills.append(
            f'<button type="button" class="sub-pill" '
            f'data-prompt-domain="{_esc(meta.id)}" aria-pressed="false">'
            f"{_esc(label)}</button>"
        )

    default_prompt = _default_prompt(lang, by_id)
    default_summary = t(lang, "sub_prompt_summary_all", fmt="Markdown")
    prompt_panel = (
        '<div class="sub-panel sub-prompt-panel">'
        '<div class="sub-panel-head">'
        "<div>"
        f'<h3 class="sub-panel-title">{_esc(t(lang, "sub_prompt_heading"))}</h3>'
        f'<p class="sub-panel-sub">{_esc(t(lang, "sub_prompt_sub"))}</p>'
        "</div>"
        "</div>"
        '<div class="sub-controls">'
        '<div class="sub-control-row">'
        f'<span class="sub-control-label">{_esc(t(lang, "sub_prompt_domains_label"))}</span>'
        f'<div class="sub-pill-group" role="group" aria-label="{_esc(t(lang, "sub_prompt_domains_label"))}">'
        f'{"".join(domain_pills)}</div>'
        "</div>"
        '<div class="sub-control-row sub-control-inline">'
        f'<span class="sub-control-label">{_esc(t(lang, "sub_prompt_format_label"))}</span>'
        f'<div class="segmented-tabs" role="group" aria-label="{_esc(t(lang, "sub_prompt_format_label"))}">'
        '<button type="button" class="seg-tab is-active" data-prompt-format="md" aria-pressed="true">'
        f'{_esc(t(lang, "sub_prompt_fmt_md"))}</button>'
        '<button type="button" class="seg-tab" data-prompt-format="json" aria-pressed="false">'
        f'{_esc(t(lang, "sub_prompt_fmt_json"))}</button>'
        "</div>"
        "</div>"
        "</div>"
        '<div class="sub-prompt-bar">'
        f'<span id="prompt-summary" class="sub-prompt-summary num">{_esc(default_summary)}</span>'
        f'{_copy_btn(default_prompt, t(lang, "sub_prompt_copy"), cls="sub-btn sub-btn-primary", btn_id="prompt-copy-btn")}'
        "</div>"
        f'<textarea id="prompt-output" class="sub-prompt-box" rows="8" readonly '
        f'aria-label="{_esc(t(lang, "sub_prompt_textarea_aria"))}">{_esc(default_prompt)}</textarea>'
        "</div>"
    )

    # ---- Section 2: Interactive Custom Feed Builder ----
    scope_buttons = [
        '<button type="button" class="sub-pill is-active" data-builder-scope="all" aria-pressed="true">'
        f'{_esc(t(lang, "sub_builder_scope_all"))}</button>',
        '<button type="button" class="sub-pill" data-builder-scope="company" aria-pressed="false">'
        f'{_esc(t(lang, "type_company"))}</button>',
        '<button type="button" class="sub-pill" data-builder-scope="individual" aria-pressed="false">'
        f'{_esc(t(lang, "type_individual"))}</button>',
    ]
    for meta in DOMAIN_META:
        label = meta.short_en if lang == "en" else meta.short_zh
        scope_buttons.append(
            f'<button type="button" class="sub-pill" '
            f'data-builder-scope="{_esc(meta.id)}" aria-pressed="false">'
            f"{_esc(label)}</button>"
        )

    fmt_specs = (
        ("rss", "sub_builder_fmt_rss"),
        ("atom", "sub_builder_fmt_atom"),
        ("json_feed", "sub_builder_fmt_json_feed"),
        ("digest_md", "sub_builder_fmt_digest_md"),
        ("digest_json", "sub_builder_fmt_digest_json"),
    )
    fmt_buttons = "".join(
        f'<button type="button" class="seg-tab{" is-active" if fid == "rss" else ""}" '
        f'data-builder-format="{fid}" aria-pressed="{"true" if fid == "rss" else "false"}">'
        f"{_esc(t(lang, fkey))}</button>"
        for fid, fkey in fmt_specs
    )

    zh_active = lang != "en"
    lang_buttons = (
        f'<button type="button" class="seg-tab{" is-active" if zh_active else ""}" '
        f'data-builder-lang="zh" aria-pressed="{"true" if zh_active else "false"}">'
        f'{_esc(t(lang, "sub_builder_lang_zh"))}</button>'
        f'<button type="button" class="seg-tab{" is-active" if not zh_active else ""}" '
        f'data-builder-lang="en" aria-pressed="{"true" if not zh_active else "false"}">'
        f'{_esc(t(lang, "sub_builder_lang_en"))}</button>'
    )

    default_link = by_id[f"feed-rss-{lang}"]
    default_url = str(default_link["url"])
    default_label = str(
        default_link["label_en"] if lang == "en" else default_link["label_zh"]
    )
    default_mime = _short_mime(str(default_link["media_type"]))

    builder_section = (
        '<section class="sub-section">'
        '<div class="sub-section-head">'
        f'<h2>{_esc(t(lang, "sub_builder_heading"))}</h2>'
        f'<p class="sub-section-sub">{_esc(t(lang, "sub_builder_sub"))}</p>'
        "</div>"
        '<div class="sub-panel">'
        '<div class="sub-controls">'
        '<div class="sub-control-row">'
        f'<span class="sub-control-label">{_esc(t(lang, "sub_builder_scope_label"))}</span>'
        f'<div class="sub-pill-group" role="group" aria-label="{_esc(t(lang, "sub_builder_scope_label"))}">'
        f'{"".join(scope_buttons)}</div>'
        "</div>"
        '<div class="sub-control-row sub-control-inline">'
        f'<span class="sub-control-label">{_esc(t(lang, "sub_builder_format_label"))}</span>'
        f'<div class="segmented-tabs sub-wrap-tabs" role="group" aria-label="{_esc(t(lang, "sub_builder_format_label"))}">'
        f"{fmt_buttons}</div>"
        "</div>"
        '<div class="sub-control-row sub-control-inline">'
        f'<span class="sub-control-label">{_esc(t(lang, "sub_builder_lang_label"))}</span>'
        f'<div class="segmented-tabs" role="group" aria-label="{_esc(t(lang, "sub_builder_lang_label"))}">'
        f"{lang_buttons}</div>"
        f'<span id="builder-lang-note" class="sub-inline-note" hidden>{_esc(t(lang, "sub_builder_lang_note_digest"))}</span>'
        "</div>"
        "</div>"
        '<div class="sub-builder-result">'
        '<div class="sub-result-meta">'
        f'<strong id="builder-label" class="sub-result-title">{_esc(default_label)}</strong>'
        f'<span id="builder-mime" class="sub-mime-pill">{_esc(default_mime)}</span>'
        "</div>"
        '<div class="sub-result-bar">'
        f'<code id="builder-url" class="sub-url-code sub-url-lg" aria-label="{_esc(t(lang, "sub_builder_result_aria"))}">{_esc(default_url)}</code>'
        '<div class="sub-result-actions">'
        f'{_copy_btn(default_url, copy_url_label, cls="sub-btn sub-btn-primary", btn_id="builder-copy-btn")}'
        f'{_open_link(default_url, open_label, link_id="builder-open-link")}'
        "</div>"
        "</div>"
        f'<p id="builder-note" class="sub-builder-note" hidden></p>'
        f'<p id="builder-hint" class="sub-builder-hint">{_esc(t(lang, "sub_builder_hint_rss"))}</p>'
        "</div>"
        "</div>"
        "</section>"
    )

    # ---- Section 3: Complete Reference & Archives ----
    col_scope = _esc(t(lang, "sub_col_scope"))
    col_links = _esc(t(lang, "sub_col_links"))
    global_rows_spec = (
        (
            t(lang, "sub_global_feeds_row"),
            (
                ("feed-rss-zh", "ZH RSS"),
                ("feed-atom-zh", "ZH Atom"),
                ("feed-json-zh", "ZH JSON"),
                ("feed-rss-en", "EN RSS"),
                ("feed-atom-en", "EN Atom"),
                ("feed-json-en", "EN JSON"),
            ),
        ),
        (
            t(lang, "sub_type_company_row"),
            (
                ("feed-rss-zh-type-company", "ZH RSS"),
                ("feed-json-zh-type-company", "ZH JSON"),
                ("feed-rss-en-type-company", "EN RSS"),
                ("feed-json-en-type-company", "EN JSON"),
            ),
        ),
        (
            t(lang, "sub_type_individual_row"),
            (
                ("feed-rss-zh-type-individual", "ZH RSS"),
                ("feed-json-zh-type-individual", "ZH JSON"),
                ("feed-rss-en-type-individual", "EN RSS"),
                ("feed-json-en-type-individual", "EN JSON"),
            ),
        ),
        (
            t(lang, "sub_win_24h"),
            (
                ("digest-window-24h-md", "Markdown"),
                ("digest-window-24h-json", "JSON"),
            ),
        ),
        (
            t(lang, "sub_win_48h"),
            (
                ("digest-window-48h-md", "Markdown"),
                ("digest-window-48h-json", "JSON"),
            ),
        ),
        (
            t(lang, "sub_win_7d"),
            (
                ("digest-window-7d-md", "Markdown"),
                ("digest-window-7d-json", "JSON"),
            ),
        ),
        (
            t(lang, "sub_win_daily"),
            (
                ("daily-latest-md", "Markdown"),
                ("daily-latest-json", "JSON"),
            ),
        ),
        (
            t(lang, "sub_win_weekly"),
            (
                ("weekly-latest-md", "Markdown"),
                ("weekly-latest-json", "JSON"),
            ),
        ),
    )
    global_rows = "".join(
        "<tr>"
        f'<td data-label="{col_scope}" class="sub-td-lead">{_esc(row_label)}</td>'
        f'<td data-label="{col_links}"><div class="sub-chip-list">'
        + "".join(_link_chip(by_id[lid], chip_txt, lang=lang) for lid, chip_txt in items)
        + "</div></td></tr>"
        for row_label, items in global_rows_spec
    )

    col_domain = _esc(t(lang, "sub_col_domain"))
    col_digest = _esc(t(lang, "sub_col_digest_7d"))
    col_zh = _esc(t(lang, "sub_col_feed_zh"))
    col_en = _esc(t(lang, "sub_col_feed_en"))
    domain_rows: list[str] = []
    for meta in DOMAIN_META:
        d_title = meta.en if lang == "en" else meta.zh
        domain_rows.append(
            "<tr>"
            f'<td data-label="{col_domain}" class="sub-td-lead">'
            f'<span>{_esc(d_title)}</span> '
            f'<code class="sub-id-tag">{_esc(meta.id)}</code></td>'
            f'<td data-label="{col_digest}"><div class="sub-chip-list">'
            f'{_link_chip(by_id[f"digest-domain-{meta.id}-7d-md"], "MD", lang=lang)}'
            f'{_link_chip(by_id[f"digest-domain-{meta.id}-7d-json"], "JSON", lang=lang)}'
            "</div></td>"
            f'<td data-label="{col_zh}"><div class="sub-chip-list">'
            f'{_link_chip(by_id[f"feed-rss-zh-domain-{meta.id}"], "RSS", lang=lang)}'
            f'{_link_chip(by_id[f"feed-json-zh-domain-{meta.id}"], "JSON", lang=lang)}'
            "</div></td>"
            f'<td data-label="{col_en}"><div class="sub-chip-list">'
            f'{_link_chip(by_id[f"feed-rss-en-domain-{meta.id}"], "RSS", lang=lang)}'
            f'{_link_chip(by_id[f"feed-json-en-domain-{meta.id}"], "JSON", lang=lang)}'
            "</div></td>"
            "</tr>"
        )

    archive_cards: list[str] = []
    for spec in ARCHIVE_SPECS:
        spec_id = str(spec["id"])
        retain = int(spec["retain"])  # type: ignore[arg-type]
        label = str(spec["label_en"] if lang == "en" else spec["label_zh"])
        is_daily = spec_id == "archive-daily"
        rule = t(
            lang,
            "sub_archive_daily_rule" if is_daily else "sub_archive_weekly_rule",
            retain=retain,
        )
        retain_badge = t(
            lang,
            "sub_archive_retain_days" if is_daily else "sub_archive_retain_weeks",
            retain=retain,
        )
        md_tpl = base + str(spec["path_md"])
        json_tpl = base + str(spec["path_json"])
        archive_cards.append(
            '<article class="sub-archive-card">'
            '<div class="sub-card-head">'
            f'<h4 class="sub-card-title">{_esc(label)}</h4>'
            f'<span class="sub-badge num">{_esc(retain_badge)}</span>'
            "</div>"
            f'<p class="sub-card-desc">{_esc(rule)}</p>'
            '<div class="sub-tpl-list">'
            '<div class="sub-tpl-item">'
            f'<code class="sub-url-code">{_esc(md_tpl)}</code>'
            f'{_copy_btn(md_tpl, copy_label, cls="sub-btn sub-btn-sm")}'
            "</div>"
            '<div class="sub-tpl-item">'
            f'<code class="sub-url-code">{_esc(json_tpl)}</code>'
            f'{_copy_btn(json_tpl, copy_label, cls="sub-btn sub-btn-sm")}'
            "</div>"
            "</div>"
            "</article>"
        )

    col_endpoint = _esc(t(lang, "sub_col_endpoint"))
    col_purpose = _esc(t(lang, "sub_col_purpose"))
    meta_specs = (
        ("digest-fresh", "sub_meta_fresh"),
        ("digest-feeds", "sub_meta_feeds"),
        ("digest-sources", "sub_meta_sources"),
        ("digest-taxonomy", "sub_meta_taxonomy"),
        ("meta-llms", "sub_meta_llms"),
        ("meta-skill", "sub_meta_skill"),
        ("meta-robots", "sub_meta_robots"),
        ("meta-sitemap", "sub_meta_sitemap"),
    )
    meta_rows: list[str] = []
    for lid, desc_key in meta_specs:
        item = by_id[lid]
        url = str(item["url"])
        path = str(item["path"])
        meta_rows.append(
            "<tr>"
            f'<td data-label="{col_endpoint}" class="sub-td-endpoint">'
            f'<a class="sub-endpoint-link" href="{_esc(url)}" target="_blank" '
            f'rel="noopener noreferrer"><code>{_esc(path)}</code></a></td>'
            f'<td data-label="{col_purpose}" class="sub-td-desc">{_esc(t(lang, desc_key))}</td>'
            '<td class="sub-td-actions">'
            f'{_copy_btn(url, copy_label, cls="sub-btn sub-btn-sm")}'
            "</td>"
            "</tr>"
        )

    # Embedded single-source-of-truth manifest payload for APP_JS
    client_payload = {
        "origin": base,
        "domains": [
            {
                "id": meta.id,
                "zh": meta.zh,
                "en": meta.en,
                "short_zh": meta.short_zh,
                "short_en": meta.short_en,
            }
            for meta in DOMAIN_META
        ],
        "links": {
            str(item["id"]): {
                "url": item["url"],
                "path": item["path"],
                "media_type": _short_mime(str(item["media_type"])),
                "label_zh": item["label_zh"],
                "label_en": item["label_en"],
            }
            for item in raw_links
        },
    }

    return f"""\
<div id="subscribe-app" class="page-shell sub-shell">
  <header class="sub-hero">
    <p class="sub-kicker">{_esc(t(lang, "subscribe_kicker"))}</p>
    <h1>{_esc(t(lang, "subscribe_h1"))}</h1>
    <p class="sub-lede">{_esc(t(lang, "subscribe_lede"))}</p>
    <div class="sub-meta-row num">
      <span>{_esc(t(lang, "subscribe_meta_window"))}</span>
      <span class="meta-sep" aria-hidden="true">·</span>
      <span>{_esc(t(lang, "subscribe_meta_daily", days=DAILY_ARCHIVE_DAYS))}</span>
      <span class="meta-sep" aria-hidden="true">·</span>
      <span>{_esc(t(lang, "subscribe_meta_weekly", weeks=WEEKLY_ARCHIVE_WEEKS))}</span>
    </div>
    <p class="sub-guard">{_esc(t(lang, "subscribe_guard"))}</p>
  </header>

  <section class="sub-section">
    <div class="sub-section-head">
      <h2>{_esc(t(lang, "sub_ai_heading"))}</h2>
      <p class="sub-section-sub">{_esc(t(lang, "sub_ai_sub"))}</p>
    </div>
    <div class="sub-card-grid">
      {"".join(ai_cards)}
    </div>
    {quick_strip}
    {prompt_panel}
  </section>

  {builder_section}

  <section class="sub-section">
    <div class="sub-section-head">
      <h2>{_esc(t(lang, "sub_ref_heading"))}</h2>
      <p class="sub-section-sub">{_esc(t(lang, "sub_ref_sub"))}</p>
    </div>

    <div class="sub-ref-block">
      <h3 class="sub-ref-title">{_esc(t(lang, "sub_ref_global"))}</h3>
      <div class="sub-table-wrap">
        <table class="sub-table">
          <thead>
            <tr>
              <th>{col_scope}</th>
              <th>{col_links}</th>
            </tr>
          </thead>
          <tbody>{global_rows}</tbody>
        </table>
      </div>
    </div>

    <div class="sub-ref-block">
      <h3 class="sub-ref-title">{_esc(t(lang, "sub_ref_domains"))}</h3>
      <div class="sub-table-wrap">
        <table class="sub-table sub-table-domains">
          <thead>
            <tr>
              <th>{col_domain}</th>
              <th>{col_digest}</th>
              <th>{col_zh}</th>
              <th>{col_en}</th>
            </tr>
          </thead>
          <tbody>{"".join(domain_rows)}</tbody>
        </table>
      </div>
    </div>

    <div class="sub-ref-block">
      <h3 class="sub-ref-title">{_esc(t(lang, "sub_ref_archives"))}</h3>
      <div class="sub-archive-grid">
        {"".join(archive_cards)}
      </div>
    </div>

    <div class="sub-ref-block">
      <h3 class="sub-ref-title">{_esc(t(lang, "sub_ref_meta"))}</h3>
      <div class="sub-table-wrap">
        <table class="sub-table sub-table-meta">
          <thead>
            <tr>
              <th>{col_endpoint}</th>
              <th>{col_purpose}</th>
              <th></th>
            </tr>
          </thead>
          <tbody>{"".join(meta_rows)}</tbody>
        </table>
      </div>
    </div>
  </section>

  <script type="application/json" id="subscribe-data">{_embed_json(client_payload)}</script>
</div>"""
