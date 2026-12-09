"""导出 Astro 用的 contract v1。不写 HTML，不推送分支。

`/data/entries.json` 仍由 `_entries_json_payload` 生成 version 3 位置数组，
不加入 `reason`。推荐理由只出现在 `home-initial.json` 和来源页可见条目里。
"""

from __future__ import annotations

import json
import shutil
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from blog_aggregator.catalog import SOURCES, Source
from blog_aggregator.i18n import (
    DOMAIN_META,
    FRESHNESS_STATUS_KEYS,
    STRINGS,
    app_js_messages,
    domain_meta,
    title_display,
)
from blog_aggregator.site import (
    INITIAL_FEED_LIMIT,
    EntryRecord,
    SourceView,
    _compute_taxonomy_counts,
    _copy_site_icons,
    _entries_json_payload,
    _entry_topics,
    _format_updated_label,
    _freshness_text,
    _host_of,
    _is_kept_visible,
    _latest_data_timestamp,
    _normalize_name,
    _source_infos,
    _source_page_names,
    _source_top_tags,
    _source_view,
    sort_home_entries,
)
from blog_aggregator.store import Store
from blog_aggregator.syndication import (
    normalize_origin,
    published_day,
    subscribe_manifest,
    subscription_metrics,
)
from blog_aggregator.taxonomy import (
    CANONICAL_GROUPS,
    CANONICAL_TAGS,
    TAG_LABELS_EN,
    TAG_SLUGS,
)
from blog_aggregator.verdicts import Verdict, load_verdicts

# 与首页每批追加条数一致。只写进 contract。
FEED_BATCH_SIZE = 40
# 来源页静态 HTML 只渲染最近一批，其余收录文章仍在首页按来源筛选。
SOURCE_PAGE_VISIBLE_CAP = 80
SOURCE_PAGE_FILTERED_CAP = 40

CONTRACT_FILES = (
    "manifest.json",
    "i18n.json",
    "taxonomy.json",
    "sources.json",
    "home-initial.json",
    "subscribe.json",
)


@dataclass(frozen=True)
class ExportResult:
    out_dir: Path
    visible_count: int
    source_count: int
    preview_dir: Path | None = None


def _coerce_now(now: datetime | str | None) -> datetime | None:
    if now is None or isinstance(now, datetime):
        return now
    text = now.strip()
    if not text:
        return None
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _write_json(path: Path, payload: object, *, compact: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if compact:
        text = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    else:
        text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    path.write_text(text, encoding="utf-8")


def _page_stem(page_name: str) -> str:
    if page_name.endswith(".html"):
        return page_name[: -len(".html")]
    return page_name


def _recommend_reason(verdict: Verdict | None) -> str | None:
    """只透传 keep 的推荐理由。丢弃理由留在折叠区的 drop.reason。"""
    if verdict is None or verdict.verdict != "keep":
        return None
    text = (verdict.reason or "").strip()
    return text or None


def _titles(entry: EntryRecord, verdict: Verdict | None) -> dict[str, dict[str, str]]:
    raw_zh = None if verdict is None else verdict.title_zh
    raw_en = None if verdict is None else verdict.title_en
    shown = {
        lang: title_display(entry.title, raw_zh, raw_en, lang) for lang in ("zh", "en")
    }
    return {
        lang: {"primary": item.primary, "subtitle": item.subtitle}
        for lang, item in shown.items()
    }


def _tags(entry: EntryRecord, verdicts: dict[str, Verdict]) -> list[str]:
    return list(_entry_topics(entry, verdicts))


def _public_url(url: str) -> str:
    from blog_aggregator.site import safe_href

    return safe_href(url) or ""


def _public_day(entry: EntryRecord, generated_at: str) -> str:
    return published_day(entry.published_at, entry.first_seen_at, generated_at)


def _visible_entry(
    entry: EntryRecord,
    verdicts: dict[str, Verdict],
    view: SourceView | None,
    generated_at: str,
) -> dict[str, object]:
    verdict = verdicts.get(entry.url)
    info = None if view is None else view.info
    return {
        "url": _public_url(entry.url),
        "published_day": _public_day(entry, generated_at),
        "source_id": entry.source_id,
        "source_name": entry.source_id if info is None else info.name,
        "page_name": "" if view is None else view.page_name,
        "page_stem": "" if view is None else _page_stem(view.page_name),
        "source_type": "company" if info is None else info.source_type,
        "has_icon": False if info is None else info.has_icon,
        "tags": _tags(entry, verdicts),
        "reason": _recommend_reason(verdict),
        "title": _titles(entry, verdict),
    }


def _source_entry(
    entry: EntryRecord, verdicts: dict[str, Verdict], generated_at: str
) -> dict[str, object]:
    verdict = verdicts.get(entry.url)
    return {
        "url": _public_url(entry.url),
        "published_day": _public_day(entry, generated_at),
        "tags": _tags(entry, verdicts),
        "reason": _recommend_reason(verdict),
        "title": _titles(entry, verdict),
    }


def _filtered_entry(
    entry: EntryRecord, verdicts: dict[str, Verdict], generated_at: str
) -> dict[str, object]:
    verdict = verdicts.get(entry.url)
    drop = None
    if verdict is not None and verdict.verdict == "drop":
        drop = {
            "reason": (verdict.reason or "").strip(),
            "model": verdict.model,
            "prompt_version": verdict.prompt_version,
            "input_source": verdict.input_source,
        }
    payload = _source_entry(entry, verdicts, generated_at)
    payload["filter_reason"] = entry.filter_reason
    payload["drop"] = drop
    return payload


def _directory_views(views: Sequence[SourceView]) -> list[SourceView]:
    active = sorted(
        (view for view in views if view.visible_entries),
        key=lambda view: (
            max(
                (
                    entry.published_at
                    for entry in view.visible_entries
                    if entry.published_at
                ),
                default="",
            ),
            len(view.visible_entries),
        ),
        reverse=True,
    )
    inactive = sorted(
        (view for view in views if not view.visible_entries),
        key=lambda view: view.info.name.casefold(),
    )
    return [*active, *inactive]


def _search_blobs(
    view: SourceView, verdicts: dict[str, Verdict]
) -> dict[str, dict[str, str]]:
    host = _host_of(view.info)
    directory: dict[str, str] = {}
    health: dict[str, str] = {}
    for lang in ("zh", "en"):
        latest = view.visible_entries[0] if view.visible_entries else None
        latest_title = ""
        if latest is not None:
            latest_title = _titles(latest, verdicts.get(latest.url))[lang]["primary"]
        top_tags = _source_top_tags(view, verdicts, limit=3)
        directory[lang] = _normalize_name(
            " ".join(
                [
                    view.info.name,
                    view.info.id,
                    host,
                    latest_title,
                    " ".join(
                        f"{tag} {TAG_LABELS_EN.get(tag, '')}" for tag in top_tags
                    ),
                ]
            )
        )
        status_text = ""
        if view.freshness is not None:
            status_text, _detail = _freshness_text(view.freshness, lang)
        health[lang] = _normalize_name(
            " ".join(
                [
                    view.info.name,
                    view.info.id,
                    host,
                    status_text,
                    view.last_error or "",
                ]
            )
        )
    return {"directory": directory, "health": health}


def _freshness_payload(view: SourceView) -> dict[str, object] | None:
    metrics = view.freshness
    if metrics is None:
        return None
    _zh_status, zh_detail = _freshness_text(metrics, "zh")
    _en_status, en_detail = _freshness_text(metrics, "en")
    return {
        "status": metrics.status,
        "latest_age_days": metrics.latest_age_days,
        "entries_90d": metrics.entries_90d,
        "average_interval_days": metrics.average_interval_days,
        "detail": {"zh": zh_detail, "en": en_detail},
    }


def _prepare(
    db_path: str | Path,
    *,
    verdicts_path: str | Path | None,
    sources: Sequence[Source] | None,
    now: datetime | None,
    preview_dir: Path | None,
):
    verdicts = load_verdicts(verdicts_path)
    with Store(db_path) as store:
        entry_rows = store.entries()
        run_rows = store.source_runs()

    entries = [EntryRecord.from_row(row) for row in entry_rows]
    entries_by_source: dict[str, list[EntryRecord]] = {}
    for entry in entries:
        entries_by_source.setdefault(entry.source_id, []).append(entry)
    runs_by_source: dict[str, list] = {}
    for run in run_rows:
        runs_by_source.setdefault(run["source_id"], []).append(run)

    catalog_sources = tuple(SOURCES if sources is None else sources)
    known_ids = {source.id for source in catalog_sources}
    all_source_ids = [source.id for source in catalog_sources] + sorted(
        (set(entries_by_source) | set(runs_by_source)) - known_ids
    )
    if preview_dir is None:
        from blog_aggregator.site import _available_icon_ids

        copied_icons = _available_icon_ids()
    else:
        copied_icons = _copy_site_icons(preview_dir, all_source_ids)
    source_infos = _source_infos(
        set(entries_by_source) | set(runs_by_source),
        catalog_sources,
        available_icons=copied_icons,
    )
    page_names = _source_page_names([info.id for info in source_infos])
    freshness_now = now or datetime.now(timezone.utc)
    generated_iso = _latest_data_timestamp(run_rows, entries, now)
    views = [
        _source_view(
            info,
            page_names[info.id],
            entries_by_source.get(info.id, ()),
            runs_by_source.get(info.id, ()),
            verdicts,
            freshness_now,
        )
        for info in source_infos
    ]
    visible = [entry for entry in entries if _is_kept_visible(entry, verdicts)]
    home_entries = sort_home_entries(visible)
    tag_counts, domain_counts = _compute_taxonomy_counts(home_entries, verdicts)
    return {
        "verdicts": verdicts,
        "views": views,
        "home_entries": home_entries,
        "tag_counts": tag_counts,
        "domain_counts": domain_counts,
        "generated_iso": generated_iso,
        "updated_label": _format_updated_label(generated_iso),
        "copied_icons": copied_icons,
        "entries": entries,
    }


def export_site(
    db_path: str | Path,
    out_dir: str | Path,
    *,
    verdicts_path: str | Path | None = None,
    sources: Sequence[Source] | None = None,
    now: datetime | str | None = None,
    site_origin: str | None = None,
    preview_dir: str | Path | None = None,
) -> ExportResult:
    """把 contract v1 写到 out_dir。preview_dir 额外接收 v3 索引和图标。"""
    moment = _coerce_now(now)
    origin = normalize_origin(site_origin)
    out = Path(out_dir).expanduser()
    preview = None if preview_dir is None else Path(preview_dir).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    pages_dir = out / "source-pages"
    if pages_dir.exists():
        shutil.rmtree(pages_dir)
    pages_dir.mkdir(parents=True)

    prepared = _prepare(
        db_path,
        verdicts_path=verdicts_path,
        sources=sources,
        now=moment,
        preview_dir=preview,
    )
    verdicts: dict[str, Verdict] = prepared["verdicts"]
    views: list[SourceView] = prepared["views"]
    home_entries: list[EntryRecord] = prepared["home_entries"]
    tag_counts: dict[str, int] = prepared["tag_counts"]
    domain_counts: dict[str, int] = prepared["domain_counts"]
    views_by_id = {view.info.id: view for view in views}
    active_tag_count = sum(1 for count in tag_counts.values() if count > 0)
    type_counts = {"company": 0, "individual": 0}
    for entry in home_entries:
        view = views_by_id.get(entry.source_id)
        source_type = view.info.source_type if view else "company"
        type_counts[source_type] = type_counts.get(source_type, 0) + 1

    _write_json(
        out / "manifest.json",
        {
            "contract": 1,
            "generated_at": prepared["generated_iso"],
            "updated_label": prepared["updated_label"],
            "origin": origin,
            "visible_count": len(home_entries),
            "source_count": len(views),
            "active_tag_count": active_tag_count,
            "initial_feed_limit": INITIAL_FEED_LIMIT,
            "feed_batch_size": FEED_BATCH_SIZE,
        },
    )
    _write_json(
        out / "i18n.json",
        {
            "strings": STRINGS,
            "domains": [
                {
                    "id": item.id,
                    "zh": item.zh,
                    "en": item.en,
                    "short_zh": item.short_zh,
                    "short_en": item.short_en,
                }
                for item in DOMAIN_META
            ],
            "js_messages": app_js_messages(),
            "freshness_status_keys": dict(FRESHNESS_STATUS_KEYS),
            "html_lang": {"zh": "zh-CN", "en": "en"},
        },
    )
    _write_json(
        out / "taxonomy.json",
        {
            "groups": [
                {
                    "id": domain_meta(group_zh).id,
                    "zh": domain_meta(group_zh).zh,
                    "en": domain_meta(group_zh).en,
                    "short_zh": domain_meta(group_zh).short_zh,
                    "short_en": domain_meta(group_zh).short_en,
                    "tags": [
                        {
                            "zh": tag,
                            "en": TAG_LABELS_EN[tag],
                            "slug": TAG_SLUGS[tag],
                            "count": tag_counts[tag],
                        }
                        for tag in group_tags
                    ],
                }
                for group_zh, group_tags in CANONICAL_GROUPS
            ]
        },
    )

    ordered_directory = _directory_views(views)
    directory_rank = {
        view.info.id: index for index, view in enumerate(ordered_directory)
    }
    source_rows = []
    for index, view in enumerate(views):
        latest = view.visible_entries[0] if view.visible_entries else None
        latest_title = (
            {"zh": "", "en": ""}
            if latest is None
            else {
                lang: _titles(latest, verdicts.get(latest.url))[lang]["primary"]
                for lang in ("zh", "en")
            }
        )
        latest_day = ""
        if latest is not None and latest.published_at:
            latest_day = _public_day(latest, prepared["generated_iso"])
        source_rows.append(
            {
                "id": view.info.id,
                "name": view.info.name,
                "source_type": view.info.source_type,
                "page_name": view.page_name,
                "page_stem": _page_stem(view.page_name),
                "host": _host_of(view.info),
                "kind": view.info.kind,
                "has_upstream_feed": view.info.has_upstream_feed,
                "homepage_url": view.info.homepage_url,
                "feed_url": view.info.feed_url,
                "has_icon": view.info.has_icon,
                "visible_count": len(view.visible_entries),
                "total_count": len(view.entries),
                "latest_day": latest_day,
                "latest_title": latest_title,
                "top_tags": list(_source_top_tags(view, verdicts, limit=3)),
                "freshness": _freshness_payload(view),
                "last_ok_at": view.last_ok_at,
                "last_error": view.last_error,
                "last_error_at": view.last_error_at,
                "search": _search_blobs(view, verdicts),
                "catalog_index": index,
                "directory_rank": directory_rank[view.info.id],
                "has_visible": bool(view.visible_entries),
            }
        )
    _write_json(
        out / "sources.json",
        {
            "generated_at": prepared["generated_iso"],
            "active_count": sum(1 for view in views if view.visible_entries),
            "sources": source_rows,
        },
    )
    _write_json(
        out / "home-initial.json",
        {
            "limit": INITIAL_FEED_LIMIT,
            "visible_count": len(home_entries),
            "type_counts": type_counts,
            "tag_counts": {tag: tag_counts[tag] for tag in CANONICAL_TAGS},
            "domain_counts": {
                item.id: domain_counts[item.id] for item in DOMAIN_META
            },
            "entries": [
                _visible_entry(
                    entry,
                    verdicts,
                    views_by_id.get(entry.source_id),
                    prepared["generated_iso"],
                )
                for entry in home_entries[:INITIAL_FEED_LIMIT]
            ],
        },
    )
    entries_payload = _entries_json_payload(
        home_entries,
        views,
        verdicts,
        tag_counts,
        prepared["generated_iso"],
    )
    entries_json = json.dumps(
        entries_payload, ensure_ascii=False, separators=(",", ":")
    )
    manifest = subscribe_manifest(origin)
    manifest["metrics"] = subscription_metrics(
        prepared["entries"],
        verdicts,
        views,
        prepared["generated_iso"],
        entries_json_bytes=len(entries_json.encode("utf-8")),
        entries_count=len(home_entries),
        origin=origin,
        now=moment,
    )
    _write_json(out / "subscribe.json", manifest)

    for view in views:
        _write_json(
            pages_dir / f"{_page_stem(view.page_name)}.json",
            {
                "id": view.info.id,
                "name": view.info.name,
                "source_type": view.info.source_type,
                "page_name": view.page_name,
                "page_stem": _page_stem(view.page_name),
                "host": _host_of(view.info),
                "kind": view.info.kind,
                "has_upstream_feed": view.info.has_upstream_feed,
                "homepage_url": view.info.homepage_url,
                "feed_url": view.info.feed_url,
                "has_icon": view.info.has_icon,
                "visible_count": len(view.visible_entries),
                "total_count": len(view.entries),
                "visible_shown": min(
                    len(view.visible_entries), SOURCE_PAGE_VISIBLE_CAP
                ),
                "filtered_count": len(view.filtered_entries),
                "filtered_shown": min(
                    len(view.filtered_entries), SOURCE_PAGE_FILTERED_CAP
                ),
                "freshness": _freshness_payload(view),
                "last_ok_at": view.last_ok_at,
                "last_error": view.last_error,
                "last_error_at": view.last_error_at,
                "visible": [
                    _source_entry(entry, verdicts, prepared["generated_iso"])
                    for entry in view.visible_entries[:SOURCE_PAGE_VISIBLE_CAP]
                ],
                "filtered": [
                    _filtered_entry(entry, verdicts, prepared["generated_iso"])
                    for entry in view.filtered_entries[:SOURCE_PAGE_FILTERED_CAP]
                ],
            },
        )

    if preview is not None:
        payload = _entries_json_payload(
            home_entries,
            views,
            verdicts,
            tag_counts,
            prepared["generated_iso"],
        )
        _write_json(preview / "data" / "entries.json", payload, compact=True)

    return ExportResult(
        out_dir=out,
        visible_count=len(home_entries),
        source_count=len(views),
        preview_dir=preview,
    )
