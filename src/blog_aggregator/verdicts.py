"""读取本机 LLM 判定输出的 JSONL（verdicts.jsonl）。"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DECISIONS = ("keep", "drop")


@dataclass(frozen=True)
class Verdict:
    url: str
    verdict: str
    reason: str | None = None
    topics: tuple[str, ...] = ()
    model: str | None = None
    prompt_version: str | None = None
    input_source: str | None = None
    title_zh: str | None = None
    title_en: str | None = None
    reason_en: str | None = None


def _optional_str(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _topics(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        text = value.strip()
        return (text,) if text else ()
    if isinstance(value, (list, tuple)):
        topics: list[str] = []
        for item in value:
            text = _optional_str(item)
            if text is not None:
                topics.append(text)
        return tuple(topics)
    return ()


def verdict_from_record(record: dict[str, Any]) -> Verdict | None:
    """把一行 JSON 归一化为 Verdict；缺 URL 或判定值非法时返回 None。"""
    url = _optional_str(record.get("url"))
    decision = _optional_str(record.get("verdict")) or _optional_str(
        record.get("decision")
    )
    if url is None or decision is None:
        return None
    decision = decision.lower()
    if decision not in DECISIONS:
        return None
    return Verdict(
        url=url,
        verdict=decision,
        reason=_optional_str(record.get("reason")),
        topics=_topics(record.get("topics")),
        model=_optional_str(record.get("model")),
        prompt_version=_optional_str(record.get("prompt_version")),
        input_source=_optional_str(record.get("input_source")),
        title_zh=_optional_str(record.get("title_zh")),
        title_en=_optional_str(record.get("title_en")),
        reason_en=_optional_str(record.get("reason_en")),
    )


def load_verdicts(path: str | Path | None) -> dict[str, Verdict]:
    """读取 JSONL 判定文件。

    路径为空或文件不存在时返回空字典，等同于没有外部判定。重复 URL
    以后出现的记录为准；空行、非法 JSON 和未知判定值会被跳过。
    """
    if path is None:
        return {}
    verdict_path = Path(path).expanduser()
    if not verdict_path.is_file():
        return {}

    verdicts: dict[str, Verdict] = {}
    with verdict_path.open("r", encoding="utf-8-sig") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(record, dict):
                continue
            verdict = verdict_from_record(record)
            if verdict is not None:
                verdicts[verdict.url] = verdict
    return verdicts
