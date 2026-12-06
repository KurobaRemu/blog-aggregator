"""把存量 verdicts.jsonl 的 topics 收口到受控词表。

只改写每条记录的 ``topics``。先做词表与别名的确定性归并，剩余旧标签
按批请求本机 magpie，再为清洗后失去标签的 keep 条目补打 1–3 个标准标签。
"""

from __future__ import annotations

import json
import re
import sqlite3
import sys
import time
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from blog_aggregator.judge import (
    DEFAULT_BASE_URL,
    DEFAULT_MODEL,
    JudgeResponseError,
    MagpieClient,
    MagpieUnavailableError,
    html_to_text,
)
from blog_aggregator.store import utc_now_iso
from blog_aggregator.taxonomy import (
    CANONICAL_TAG_SET,
    format_taxonomy_for_prompt,
    normalize_topics,
    topic_resolution,
)

BATCH_SIZE_MIN = 80
BATCH_SIZE_MAX = 100
DEFAULT_BATCH_SIZE = 80
DEFAULT_CONCURRENCY = 4
DEFAULT_TIMEOUT = 180.0
BACKFILL_BATCH_SIZE = 8
MAP_ATTEMPTS = 2
BACKFILL_ATTEMPTS = 2

_DECISIONS = frozenset({"keep", "drop"})

MAP_SYSTEM_PROMPT = f"""\
你是工程博客标签归一器。把每个旧标签映射到唯一的标准标签，或 null。

{format_taxonomy_for_prompt()}

输出规则：
- 只输出一个 JSON 对象。键必须是用户给出的旧标签原文，一个都不能改写或遗漏。
- 值必须是词表中的标准标签原文，或 null。
- 中英同义、单复数、大小写、产品与其父技术都要归并。例如 postgres→PostgreSQL，
  debugging→调试，ai agents→AI Agent，rails→Ruby，aws lambda→Serverless，
  k8s→Kubernetes，golang→Go。
- 工程技术、语言、协议、平台、框架、设备、方法论都必须归到最接近的标准标签，
  不能因为词表里没有同名条目就返回 null。
- 只有营销、招聘、活动、获奖、榜单、Release Notes、changelog、patch notes，
  以及纯支付/金融/会计/发票等业务词才返回 null。
- 不要输出 Markdown，不要解释。"""

BACKFILL_SYSTEM_PROMPT = f"""\
你是工程博客编辑。根据标题、摘要、原判定理由和原标签，从受控词表中为每篇文章选择 1–3 个最贴切的标准标签。

{format_taxonomy_for_prompt()}

只输出 JSON 数组，元素形如 {{"url":"...","topics":["标准标签"]}}。
每篇必须有 1–3 个 topics，且每个都与词表原文完全一致。
领域不明确时选择最接近的一个标准标签，不要留空，不要发明词表外标签。
不要输出 Markdown，不要解释。"""


class TagCleanupError(RuntimeError):
    """清洗无法在不改写判定字段的前提下完成。"""


@dataclass(frozen=True)
class TagCleanupResult:
    verdicts_path: Path
    mapping_path: Path
    lines: int
    urls: int
    keep: int
    drop: int
    unique_before: int
    unique_after: int
    deterministic_tags: int
    llm_mapped_tags: int
    llm_null_tags: int
    backfilled_keeps: int
    out_of_vocab: int
    empty_keeps: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "verdicts": str(self.verdicts_path),
            "mapping": str(self.mapping_path),
            "lines": self.lines,
            "urls": self.urls,
            "keep": self.keep,
            "drop": self.drop,
            "unique_before": self.unique_before,
            "unique_after": self.unique_after,
            "deterministic_tags": self.deterministic_tags,
            "llm_mapped_tags": self.llm_mapped_tags,
            "llm_null_tags": self.llm_null_tags,
            "backfilled_keeps": self.backfilled_keeps,
            "out_of_vocab": self.out_of_vocab,
            "empty_keeps": self.empty_keeps,
        }


def _log(message: str) -> None:
    print(message, file=sys.stderr, flush=True)


def _dump_line(record: dict[str, Any]) -> str:
    return json.dumps(record, ensure_ascii=False)


def _topic_strings(value: Any) -> list[str]:
    if isinstance(value, str):
        text = value.strip()
        return [text] if text else []
    if isinstance(value, list):
        topics: list[str] = []
        for item in value:
            if isinstance(item, str) and item.strip():
                topics.append(item.strip())
        return topics
    return []


def _decision(record: dict[str, Any]) -> str | None:
    raw = record.get("verdict")
    if not isinstance(raw, str) or not raw.strip():
        raw = record.get("decision")
    if not isinstance(raw, str):
        return None
    value = raw.strip().lower()
    return value if value in _DECISIONS else None


def _without_topics(record: dict[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in record.items() if key != "topics"}


def _read_rows(path: Path) -> tuple[list[tuple[str, dict[str, Any] | None]], bool]:
    raw_bytes = path.read_bytes()
    text = raw_bytes.decode("utf-8-sig")
    ends_with_newline = text.endswith("\n")
    rows: list[tuple[str, dict[str, Any] | None]] = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped:
            rows.append((line, None))
            continue
        try:
            record = json.loads(stripped)
        except json.JSONDecodeError:
            rows.append((line, None))
            continue
        if not isinstance(record, dict):
            rows.append((line, None))
            continue
        rows.append((line, record))
    return rows, ends_with_newline


def _distribution(
    rows: Sequence[tuple[str, dict[str, Any] | None]],
) -> tuple[list[str], int, int]:
    urls: list[str] = []
    keep = 0
    drop = 0
    for _line, record in rows:
        if record is None:
            continue
        url = record.get("url")
        if isinstance(url, str):
            urls.append(url)
        decision = _decision(record)
        if decision == "keep":
            keep += 1
        elif decision == "drop":
            drop += 1
    return urls, keep, drop


def _unique_topics(
    rows: Sequence[tuple[str, dict[str, Any] | None]],
) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for _line, record in rows:
        if record is None:
            continue
        for topic in _topic_strings(record.get("topics")):
            if topic in seen:
                continue
            seen.add(topic)
            ordered.append(topic)
    return ordered


def _extract_json_text(raw: str) -> str:
    text = (raw or "").lstrip("\ufeff").strip()
    fence = re.search(
        r"```(?:json)?\s*(.*?)\s*```",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if fence is not None:
        text = fence.group(1).strip()
    start_candidates = [index for index in (text.find("{"), text.find("[")) if index >= 0]
    if not start_candidates:
        raise TagCleanupError("模型响应不是 JSON")
    start = min(start_candidates)
    end = max(text.rfind("}"), text.rfind("]"))
    if end <= start:
        raise TagCleanupError("模型响应不是 JSON")
    return text[start : end + 1]


def _parse_json_value(raw: str) -> Any:
    snippet = _extract_json_text(raw)
    try:
        return json.loads(snippet)
    except json.JSONDecodeError:
        repaired = re.sub(r",\s*([}\]])", r"\1", snippet)
        try:
            return json.loads(repaired)
        except json.JSONDecodeError as exc:
            raise TagCleanupError(f"模型响应 JSON 无效: {exc}") from exc


def _coerce_canonical(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str):
        text = value.strip()
        if not text or text.casefold() in {"null", "none", "n/a", "无"}:
            return None
        if text in CANONICAL_TAG_SET:
            return text
        normalized = normalize_topics([text], limit=1)
        return normalized[0] if normalized else None
    return None


def _pairs_from_payload(payload: Any) -> list[tuple[str, Any]]:
    if isinstance(payload, dict):
        return [(str(key), value) for key, value in payload.items()]
    if isinstance(payload, list):
        pairs: list[tuple[str, Any]] = []
        for item in payload:
            if isinstance(item, dict):
                key = item.get("old", item.get("tag", item.get("source")))
                value = item.get("to", item.get("canonical", item.get("value")))
                if "topics" in item and value is None:
                    value = item.get("topics")
                if isinstance(key, str):
                    pairs.append((key, value))
            elif (
                isinstance(item, (list, tuple))
                and len(item) == 2
                and isinstance(item[0], str)
            ):
                pairs.append((item[0], item[1]))
        return pairs
    raise TagCleanupError("模型响应必须是 JSON 对象或数组")


def _align_mapping(
    payload: Any, expected: Sequence[str]
) -> dict[str, str | None]:
    exact: dict[str, Any] = {}
    folded: dict[str, list[Any]] = {}
    for key, value in _pairs_from_payload(payload):
        exact.setdefault(key, value)
        exact.setdefault(key.strip(), value)
        folded.setdefault(" ".join(key.split()).casefold(), []).append(value)
    aligned: dict[str, str | None] = {}
    matched = 0
    for tag in expected:
        if tag in exact:
            raw_value = exact[tag]
            matched += 1
        else:
            values = folded.get(" ".join(tag.split()).casefold(), [])
            if len(values) == 1:
                raw_value = values[0]
                matched += 1
            else:
                raw_value = None
        aligned[tag] = _coerce_canonical(raw_value)
    if expected and matched == 0:
        raise TagCleanupError(
            f"模型映射没有命中任何旧标签（共 {len(expected)} 个）"
        )
    return aligned


def _mapping_user_prompt(tags: Sequence[str]) -> str:
    return "映射以下旧标签：\n" + json.dumps(list(tags), ensure_ascii=False)


def _backfill_user_prompt(items: Sequence[dict[str, Any]]) -> str:
    return "为以下文章补打标签：\n" + json.dumps(
        list(items), ensure_ascii=False
    )


def _complete_text(client: Any, *, system_prompt: str, user_prompt: str) -> str:
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            return client.complete(
                system_prompt=system_prompt, user_prompt=user_prompt
            )
        except MagpieUnavailableError as exc:
            last_error = exc
            if attempt == 2:
                raise
            time.sleep(1.5 * (attempt + 1))
        except JudgeResponseError as exc:
            raise TagCleanupError(str(exc)) from exc
    raise TagCleanupError(str(last_error) if last_error else "模型调用失败")


def _map_batch(client: Any, tags: Sequence[str], *, attempts: int) -> dict[str, str | None]:
    last_error: Exception | None = None
    for _attempt in range(max(1, attempts + 1)):
        try:
            raw = _complete_text(
                client,
                system_prompt=MAP_SYSTEM_PROMPT,
                user_prompt=_mapping_user_prompt(tags),
            )
            return _align_mapping(_parse_json_value(raw), tags)
        except (TagCleanupError, MagpieUnavailableError) as exc:
            last_error = exc
            if isinstance(exc, MagpieUnavailableError):
                raise
    if len(tags) > 16:
        midpoint = max(1, len(tags) // 2)
        left = _map_batch(client, tags[:midpoint], attempts=attempts)
        right = _map_batch(client, tags[midpoint:], attempts=attempts)
        return {**left, **right}
    detail = str(last_error).strip() if last_error else "未知错误"
    raise TagCleanupError(f"旧标签映射失败（{len(tags)} 个）: {detail}")


def _run_mapping(
    client: Any,
    tags: Sequence[str],
    *,
    batch_size: int,
    concurrency: int,
    attempts: int,
) -> dict[str, str | None]:
    if not tags:
        return {}
    batches = [
        list(tags[index : index + batch_size])
        for index in range(0, len(tags), batch_size)
    ]
    _log(
        f"clean-tags: 并发映射 {len(tags)} 个未命中旧标签，"
        f"{len(batches)} 批，每批最多 {batch_size}"
    )
    mapped: dict[str, str | None] = {}
    completed = 0
    with ThreadPoolExecutor(
        max_workers=min(concurrency, len(batches)),
        thread_name_prefix="tag-cleanup",
    ) as executor:
        futures = {
            executor.submit(
                _map_batch, client, batch, attempts=attempts
            ): batch
            for batch in batches
        }
        try:
            for future in as_completed(futures):
                mapped.update(future.result())
                completed += 1
                _log(
                    f"clean-tags: 映射进度 {completed}/{len(batches)}"
                )
        except Exception:
            for pending in futures:
                pending.cancel()
            raise
    missing = [tag for tag in tags if tag not in mapped]
    if missing:
        raise TagCleanupError(
            f"映射结果缺少 {len(missing)} 个旧标签，例如 {missing[0]!r}"
        )
    return mapped


def _load_entry_context(
    db_path: Path, urls: set[str]
) -> dict[str, tuple[str, str]]:
    if not db_path.is_file():
        raise TagCleanupError(f"数据库不存在: {db_path}")
    found: dict[str, tuple[str, str]] = {}
    uri = f"{db_path.resolve().as_uri()}?mode=ro"
    try:
        connection = sqlite3.connect(uri, uri=True)
    except sqlite3.Error as exc:
        raise TagCleanupError(f"无法读取数据库 {db_path}: {exc}") from exc
    try:
        try:
            cursor = connection.execute(
                "SELECT url, title, summary FROM entries"
            )
        except sqlite3.Error as exc:
            raise TagCleanupError(
                f"数据库缺少 entries 表: {exc}"
            ) from exc
        for url, title, summary in cursor:
            if url in urls and url not in found:
                found[url] = (
                    str(title or ""),
                    html_to_text(summary or "")[:600],
                )
    finally:
        connection.close()
    return found


def _backfill_items(
    pending: Sequence[dict[str, Any]],
    context: dict[str, tuple[str, str]],
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for record in pending:
        url = record.get("url")
        title, summary = context.get(url, ("", ""))
        if not title:
            title = str(record.get("_title") or "")
        reason = record.get("reason")
        items.append(
            {
                "url": url,
                "title": (title or "（无标题）")[:180],
                "summary": summary or "（无摘要）",
                "reason": (
                    reason.strip()[:300]
                    if isinstance(reason, str) and reason.strip()
                    else "（无理由）"
                ),
                "old_topics": record.get("_old_topics") or [],
            }
        )
    return items


def _align_backfill(
    payload: Any, expected_urls: Sequence[str]
) -> dict[str, tuple[str, ...]]:
    if isinstance(payload, dict) and "items" in payload:
        payload = payload["items"]
    if isinstance(payload, dict):
        entries = [
            {"url": key, "topics": value} for key, value in payload.items()
        ]
    elif isinstance(payload, list):
        entries = payload
    else:
        raise TagCleanupError("补打响应必须是 JSON 数组")
    by_url: dict[str, tuple[str, ...]] = {}
    for item in entries:
        if not isinstance(item, dict):
            continue
        url = item.get("url")
        if not isinstance(url, str):
            continue
        topics = item.get("topics")
        if isinstance(topics, str):
            topics = [topics]
        if not isinstance(topics, list):
            continue
        normalized = normalize_topics(
            topic for topic in topics if isinstance(topic, str)
        )
        if normalized:
            by_url[url] = normalized
    if expected_urls and len(by_url) < len(expected_urls) * 0.8:
        raise TagCleanupError(
            f"补打响应缺少文章：命中 {len(by_url)}/{len(expected_urls)}"
        )
    return by_url


def _backfill_batch(
    client: Any,
    items: Sequence[dict[str, Any]],
    *,
    attempts: int,
) -> dict[str, tuple[str, ...]]:
    urls = [str(item["url"]) for item in items]
    last_error: Exception | None = None
    for _attempt in range(max(1, attempts + 1)):
        try:
            raw = _complete_text(
                client,
                system_prompt=BACKFILL_SYSTEM_PROMPT,
                user_prompt=_backfill_user_prompt(items),
            )
            aligned = _align_backfill(_parse_json_value(raw), urls)
            if all(url in aligned for url in urls):
                return aligned
            last_error = TagCleanupError("补打响应存在空标签")
        except (TagCleanupError, MagpieUnavailableError) as exc:
            last_error = exc
            if isinstance(exc, MagpieUnavailableError):
                raise
    if len(items) > 1:
        midpoint = max(1, len(items) // 2)
        left = _backfill_batch(
            client, items[:midpoint], attempts=attempts
        )
        right = _backfill_batch(
            client, items[midpoint:], attempts=attempts
        )
        return {**left, **right}
    detail = str(last_error).strip() if last_error else "未知错误"
    raise TagCleanupError(f"空标签补打失败 {urls[0]}: {detail}")


def _run_backfill(
    client: Any,
    pending: Sequence[dict[str, Any]],
    context: dict[str, tuple[str, str]],
    *,
    concurrency: int,
    attempts: int,
) -> dict[str, tuple[str, ...]]:
    items = _backfill_items(pending, context)
    batches = [
        items[index : index + BACKFILL_BATCH_SIZE]
        for index in range(0, len(items), BACKFILL_BATCH_SIZE)
    ]
    _log(
        f"clean-tags: 为 {len(items)} 篇空标签 keep 补打，"
        f"{len(batches)} 批"
    )
    found: dict[str, tuple[str, ...]] = {}
    completed = 0
    with ThreadPoolExecutor(
        max_workers=min(concurrency, len(batches)),
        thread_name_prefix="tag-backfill",
    ) as executor:
        futures = [
            executor.submit(
                _backfill_batch, client, batch, attempts=attempts
            )
            for batch in batches
        ]
        try:
            for future in as_completed(futures):
                found.update(future.result())
                completed += 1
                _log(
                    f"clean-tags: 补打进度 {completed}/{len(batches)}"
                )
        except Exception:
            for pending_future in futures:
                pending_future.cancel()
            raise
    return found


def _apply_topics(
    record: dict[str, Any], table: dict[str, str | None]
) -> list[str]:
    chosen: list[str] = []
    seen: set[str] = set()
    for topic in _topic_strings(record.get("topics")):
        mapped = table.get(topic)
        if not mapped or mapped in seen:
            continue
        if mapped not in CANONICAL_TAG_SET:
            continue
        seen.add(mapped)
        chosen.append(mapped)
        if len(chosen) >= 3:
            break
    return chosen


def _validate(
    before: Sequence[tuple[str, dict[str, Any] | None]],
    after: Sequence[tuple[str, dict[str, Any] | None]],
) -> tuple[int, int, int, int]:
    if len(before) != len(after):
        raise TagCleanupError(
            f"行数变化: {len(before)} -> {len(after)}"
        )
    before_urls, before_keep, before_drop = _distribution(before)
    after_urls, after_keep, after_drop = _distribution(after)
    if before_urls != after_urls:
        raise TagCleanupError("url 顺序或集合发生变化")
    if before_keep != after_keep or before_drop != after_drop:
        raise TagCleanupError(
            "keep/drop 分布变化: "
            f"{before_keep}/{before_drop} -> {after_keep}/{after_drop}"
        )
    unique: set[str] = set()
    out_of_vocab = 0
    empty_keeps = 0
    for (before_line, before_record), (_after_line, after_record) in zip(
        before, after
    ):
        if (before_record is None) != (after_record is None):
            raise TagCleanupError("可解析行集合发生变化")
        if before_record is None or after_record is None:
            if before_line != _after_line:
                raise TagCleanupError("无法解析的行被改写")
            continue
        if _without_topics(before_record) != _without_topics(after_record):
            raise TagCleanupError(
                f"非 topics 字段被改写: {before_record.get('url')}"
            )
        raw_topics = after_record.get("topics")
        if not isinstance(raw_topics, list):
            raise TagCleanupError(
                f"topics 必须写成数组: {after_record.get('url')}"
            )
        topics = _topic_strings(raw_topics)
        if topics != raw_topics:
            raise TagCleanupError(
                f"topics 含有空白或非字符串: {after_record.get('url')}"
            )
        for topic in topics:
            if topic not in CANONICAL_TAG_SET:
                out_of_vocab += 1
            unique.add(topic)
        if len(topics) > 3:
            raise TagCleanupError(
                f"topics 超过 3 个: {after_record.get('url')}"
            )
        if _decision(after_record) == "keep" and not topics:
            empty_keeps += 1
    if out_of_vocab:
        raise TagCleanupError(f"仍有 {out_of_vocab} 个词表外标签")
    if empty_keeps:
        raise TagCleanupError(f"仍有 {empty_keeps} 篇 keep 没有标签")
    if len(unique) > len(CANONICAL_TAG_SET):
        raise TagCleanupError(
            f"唯一标签数 {len(unique)} 超过词表"
        )
    return len(unique), out_of_vocab, empty_keeps, before_keep


def _write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(text, encoding="utf-8", newline="\n")
    temporary.replace(path)


def clean_verdict_tags(
    verdicts_path: str | Path,
    db_path: str | Path,
    *,
    mapping_path: str | Path | None = None,
    client: Any | None = None,
    base_url: str = DEFAULT_BASE_URL,
    model: str = DEFAULT_MODEL,
    concurrency: int = DEFAULT_CONCURRENCY,
    batch_size: int = DEFAULT_BATCH_SIZE,
    timeout: float = DEFAULT_TIMEOUT,
    map_attempts: int = MAP_ATTEMPTS,
    backfill_attempts: int = BACKFILL_ATTEMPTS,
    clock: Callable[[], str] = utc_now_iso,
) -> TagCleanupResult:
    """清洗 ``verdicts_path`` 的 topics，并把完整映射表写到同目录。"""
    if concurrency < 1:
        raise TagCleanupError("concurrency 必须大于 0")
    if batch_size < BATCH_SIZE_MIN or batch_size > BATCH_SIZE_MAX:
        raise TagCleanupError(
            f"batch_size 必须在 {BATCH_SIZE_MIN} 到 {BATCH_SIZE_MAX} 之间"
        )
    verdicts = Path(verdicts_path).expanduser()
    database = Path(db_path).expanduser()
    if not verdicts.is_file():
        raise TagCleanupError(f"判定文件不存在: {verdicts}")
    mapping = (
        Path(mapping_path).expanduser()
        if mapping_path is not None
        else verdicts.with_name("tag-mapping.json")
    )
    before, ends_with_newline = _read_rows(verdicts)
    before_urls, before_keep, before_drop = _distribution(before)
    unique_before = _unique_topics(before)
    resolutions: dict[str, tuple[str | None, str]] = {}
    pending: list[str] = []
    for topic in unique_before:
        canonical, via = topic_resolution(topic)
        if canonical is None:
            pending.append(topic)
            continue
        resolutions[topic] = (canonical, via)

    _log(
        "clean-tags: "
        f"唯一旧标签 {len(unique_before)}，"
        f"确定性归并 {len(resolutions)}，待模型映射 {len(pending)}"
    )

    owned_client: MagpieClient | None = None
    active = client
    probed = False

    def ensure_client() -> Any:
        nonlocal active, owned_client, probed
        if active is None:
            owned_client = MagpieClient(
                base_url=base_url,
                model=model,
                timeout=timeout,
                retry_attempts=4,
                retry_delay=1.0,
            )
            active = owned_client
        if not probed:
            active.ensure_available()
            probed = True
        return active

    backfill_records: list[dict[str, Any]] = []
    try:
        if pending:
            llm_map = _run_mapping(
                ensure_client(),
                pending,
                batch_size=batch_size,
                concurrency=concurrency,
                attempts=map_attempts,
            )
            for topic, canonical in llm_map.items():
                resolutions[topic] = (canonical, "llm")

        table = {topic: canonical for topic, (canonical, _via) in resolutions.items()}
        rewritten: list[tuple[str, dict[str, Any] | None]] = []
        empty_keep_slots: list[dict[str, Any]] = []
        for line, record in before:
            if record is None:
                rewritten.append((line, None))
                continue
            updated = dict(record)
            old_topics = _topic_strings(record.get("topics"))
            updated["topics"] = _apply_topics(record, table)
            if _decision(updated) == "keep" and not updated["topics"]:
                empty_keep_slots.append(
                    {
                        "record": updated,
                        "url": updated.get("url"),
                        "reason": updated.get("reason"),
                        "_old_topics": old_topics,
                    }
                )
            rewritten.append((_dump_line(updated), updated))

        backfilled = 0
        backfill_audit: list[dict[str, Any]] = []
        if empty_keep_slots:
            urls = {
                slot["url"]
                for slot in empty_keep_slots
                if isinstance(slot["url"], str)
            }
            context = _load_entry_context(database, urls)
            found = _run_backfill(
                ensure_client(),
                empty_keep_slots,
                context,
                concurrency=concurrency,
                attempts=backfill_attempts,
            )
            for slot in empty_keep_slots:
                url = slot["url"]
                topics = found.get(url) if isinstance(url, str) else None
                if not topics:
                    raise TagCleanupError(f"keep 条目未能补打标签: {url}")
                slot["record"]["topics"] = list(topics)
                backfilled += 1
                title = context.get(url, ("", ""))[0] if isinstance(url, str) else ""
                backfill_audit.append(
                    {
                        "url": url,
                        "title": title[:180],
                        "topics": list(topics),
                        "old_topics": slot["_old_topics"],
                    }
                )
            # 补打改的是 record 对象；按记录重写行文本。
            rewritten = [
                (
                    line if record is None else _dump_line(record),
                    record,
                )
                for line, record in rewritten
            ]
            backfill_records = backfill_audit

        unique_after, out_of_vocab, empty_keeps, _keep = _validate(
            before, rewritten
        )
        body = "\n".join(line for line, _record in rewritten)
        if ends_with_newline or body:
            body += "\n"
        backup = verdicts.with_name(verdicts.name + ".bak")
        backup.write_bytes(verdicts.read_bytes())
        try:
            _write_text(verdicts, body)
            reread, _newline = _read_rows(verdicts)
            _validate(before, reread)
        except Exception:
            verdicts.write_bytes(backup.read_bytes())
            raise
        else:
            backup.unlink(missing_ok=True)

        deterministic_tags = sum(
            1 for _canonical, via in resolutions.values() if via != "llm"
        )
        llm_mapped_tags = sum(
            1
            for canonical, via in resolutions.values()
            if via == "llm" and canonical
        )
        llm_null_tags = sum(
            1
            for canonical, via in resolutions.values()
            if via == "llm" and not canonical
        )
        mapping_payload = {
            "version": 1,
            "generated_at": clock(),
            "model": model,
            "verdicts": str(verdicts),
            "unique_before": len(unique_before),
            "unique_after": unique_after,
            "deterministic_tags": deterministic_tags,
            "llm_mapped_tags": llm_mapped_tags,
            "llm_null_tags": llm_null_tags,
            "backfilled_keeps": backfilled,
            "mappings": {
                topic: {
                    "to": resolutions[topic][0],
                    "via": resolutions[topic][1],
                }
                for topic in sorted(
                    resolutions, key=lambda item: item.casefold()
                )
            },
            "backfill": backfill_records,
        }
        _write_text(
            mapping,
            json.dumps(mapping_payload, ensure_ascii=False, indent=2) + "\n",
        )
    finally:
        if owned_client is not None:
            owned_client.close()

    return TagCleanupResult(
        verdicts_path=verdicts,
        mapping_path=mapping,
        lines=len(before),
        urls=len(before_urls),
        keep=before_keep,
        drop=before_drop,
        unique_before=len(unique_before),
        unique_after=unique_after,
        deterministic_tags=deterministic_tags,
        llm_mapped_tags=llm_mapped_tags,
        llm_null_tags=llm_null_tags,
        backfilled_keeps=backfilled,
        out_of_vocab=out_of_vocab,
        empty_keeps=empty_keeps,
    )
