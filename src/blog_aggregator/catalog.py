from __future__ import annotations

import os
import sysconfig
import tomllib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from blog_aggregator.feed import parse_feed
from blog_aggregator.models import Entry
from blog_aggregator.net import client, fetch
from blog_aggregator.pages import (
    collect_mimo,
    parse_anthropic,
    parse_baidu,
    parse_cursor,
    parse_jdcloud,
    parse_langfuse,
    parse_linkedin,
    parse_metr,
    parse_mimo_js,
    parse_oceanbase,
    parse_prime_intellect,
    parse_thinking_machines,
    parse_uber,
    parse_volcengine,
)
from blog_aggregator.textutil import clean_text


class SourceCatalogError(ValueError):
    """源配置文件不存在、格式错误或字段不合法。"""


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    kind: str
    url: str
    link_base: str = ""
    link_date: bool = False
    excluded_categories: tuple[str, ...] = ()
    parser: str | None = None
    judge_backfill: bool = False
    source_type: str = "company"

    def excluded_category(self, categories: Sequence[str]) -> str | None:
        """返回命中的排除分类，保留 catalog 里配置的规范名。"""
        if not self.excluded_categories:
            return None
        canonical_by_key = {
            clean_text(category).casefold(): category
            for category in self.excluded_categories
        }
        for category in categories:
            canonical = canonical_by_key.get(clean_text(category).casefold())
            if canonical is not None:
                return canonical
        return None


PARSER_REGISTRY: dict[str, Callable[[bytes], list[Entry]]] = {
    "parse_uber": parse_uber,
    "parse_linkedin": parse_linkedin,
    "parse_anthropic": parse_anthropic,
    "parse_cursor": parse_cursor,
    "parse_volcengine": parse_volcengine,
    "parse_oceanbase": parse_oceanbase,
    "parse_jdcloud": parse_jdcloud,
    "parse_baidu": parse_baidu,
    "parse_mimo_js": parse_mimo_js,
    "parse_thinking_machines": parse_thinking_machines,
    "parse_prime_intellect": parse_prime_intellect,
    "parse_langfuse": parse_langfuse,
    "parse_metr": parse_metr,
}

_KIND_PARSERS: dict[str, Callable[[bytes], list[Entry]]] = {
    "uber": parse_uber,
    "linkedin": parse_linkedin,
    "volcengine": parse_volcengine,
    "oceanbase": parse_oceanbase,
    "jdcloud": parse_jdcloud,
    "baidu": parse_baidu,
    "mimo": parse_mimo_js,
}

SUPPORTED_KINDS = frozenset({"feed", "custom", *_KIND_PARSERS})
SOURCE_TYPES = frozenset({"company", "individual"})

_SOURCE_FIELDS = {
    "id",
    "name",
    "kind",
    "url",
    "link_base",
    "link_date",
    "excluded_categories",
    "parser",
    "judge_backfill",
    "source_type",
}


def _installed_sources_candidates() -> list[Path]:
    candidates: list[Path] = []
    for key in ("data", "purelib", "platlib"):
        base = sysconfig.get_path(key)
        if not base:
            continue
        root = Path(base)
        candidates.extend(
            (
                root / "share" / "blog-aggregator" / "sources.toml",
                root / "blog_aggregator" / "sources.toml",
            )
        )
    return candidates


def default_sources_path() -> Path:
    """返回可写的主配置路径；安装后回退到打包的 data-file。"""
    configured = os.environ.get("BLOG_AGGREGATOR_SOURCES")
    if configured:
        return Path(configured).expanduser()

    repo_path = Path(__file__).resolve().parents[2] / "sources.toml"
    if repo_path.is_file():
        return repo_path

    cwd_path = Path.cwd() / "sources.toml"
    if cwd_path.is_file():
        return cwd_path

    package_path = Path(__file__).with_name("sources.toml")
    if package_path.is_file():
        return package_path

    for candidate in _installed_sources_candidates():
        if candidate.is_file():
            return candidate
    return repo_path


def _require_string(
    raw: Mapping[str, Any], key: str, *, source_index: int
) -> str:
    value = raw.get(key)
    if not isinstance(value, str) or not value.strip():
        raise SourceCatalogError(
            f"sources[{source_index}].{key} 必须是非空字符串"
        )
    return value.strip()


def _optional_string(
    raw: Mapping[str, Any], key: str, *, source_index: int
) -> str:
    value = raw.get(key, "")
    if not isinstance(value, str):
        raise SourceCatalogError(
            f"sources[{source_index}].{key} 必须是字符串"
        )
    return value


def _boolean(
    raw: Mapping[str, Any], key: str, *, source_index: int, default: bool
) -> bool:
    value = raw.get(key, default)
    if not isinstance(value, bool):
        raise SourceCatalogError(
            f"sources[{source_index}].{key} 必须是布尔值"
        )
    return value


def load_sources(path: str | Path) -> tuple[Source, ...]:
    """读取并校验 TOML 源配置。"""
    config_path = Path(path).expanduser()
    try:
        with config_path.open("rb") as file:
            document = tomllib.load(file)
    except FileNotFoundError as exc:
        raise SourceCatalogError(f"源配置文件不存在: {config_path}") from exc
    except OSError as exc:
        raise SourceCatalogError(
            f"无法读取源配置文件 {config_path}: {exc}"
        ) from exc
    except tomllib.TOMLDecodeError as exc:
        raise SourceCatalogError(
            f"源配置文件 TOML 无效 {config_path}: {exc}"
        ) from exc

    raw_sources = document.get("sources")
    if not isinstance(raw_sources, list):
        raise SourceCatalogError("sources.toml 必须包含 [[sources]] 数组")

    sources: list[Source] = []
    seen_ids: set[str] = set()
    for index, raw in enumerate(raw_sources):
        if not isinstance(raw, dict):
            raise SourceCatalogError(f"sources[{index}] 必须是表")
        unknown = set(raw) - _SOURCE_FIELDS
        if unknown:
            names = ", ".join(sorted(unknown))
            raise SourceCatalogError(
                f"sources[{index}] 含未知字段: {names}"
            )

        source_id = _require_string(raw, "id", source_index=index)
        if source_id in seen_ids:
            raise SourceCatalogError(f"重复的 source id: {source_id}")
        seen_ids.add(source_id)

        name = _require_string(raw, "name", source_index=index)
        kind = _require_string(raw, "kind", source_index=index)
        url = _require_string(raw, "url", source_index=index)
        link_base = _optional_string(raw, "link_base", source_index=index)
        link_date = _boolean(
            raw, "link_date", source_index=index, default=False
        )
        judge_backfill = _boolean(
            raw, "judge_backfill", source_index=index, default=False
        )
        raw_source_type = raw.get("source_type", "company")
        if not isinstance(raw_source_type, str) or raw_source_type.strip() not in SOURCE_TYPES:
            raise SourceCatalogError(
                f"sources[{index}].source_type 必须是 company 或 individual: {raw_source_type!r}"
            )
        source_type = raw_source_type.strip()

        raw_categories = raw.get("excluded_categories", [])
        if not isinstance(raw_categories, list) or not all(
            isinstance(item, str) for item in raw_categories
        ):
            raise SourceCatalogError(
                f"sources[{index}].excluded_categories 必须是字符串数组"
            )
        excluded_categories = tuple(
            item.strip() for item in raw_categories if item.strip()
        )

        parser = raw.get("parser")
        if parser is not None and not isinstance(parser, str):
            raise SourceCatalogError(
                f"sources[{index}].parser 必须是字符串"
            )
        parser = parser.strip() if isinstance(parser, str) else None
        if parser == "":
            parser = None

        if kind not in SUPPORTED_KINDS:
            raise SourceCatalogError(
                f"sources[{index}].kind 不支持: {kind}"
            )
        if parser is not None and parser not in PARSER_REGISTRY:
            raise SourceCatalogError(
                f"sources[{index}].parser 未注册: {parser}"
            )
        if kind == "feed" and parser is not None:
            raise SourceCatalogError(
                f"sources[{index}] 是 feed，不能指定 parser"
            )
        if kind == "custom" and parser is None:
            raise SourceCatalogError(
                f"sources[{index}] 的 kind=custom 必须指定 parser"
            )

        sources.append(
            Source(
                id=source_id,
                name=name,
                kind=kind,
                url=url,
                link_base=link_base,
                link_date=link_date,
                excluded_categories=excluded_categories,
                parser=parser,
                judge_backfill=judge_backfill,
                source_type=source_type,
            )
        )
    return tuple(sources)


def _toml_string(value: str) -> str:
    escaped: list[str] = ['"']
    replacements = {
        "\b": "\\b",
        "\t": "\\t",
        "\n": "\\n",
        "\f": "\\f",
        "\r": "\\r",
        '"': '\\"',
        "\\": "\\\\",
    }
    for char in value:
        replacement = replacements.get(char)
        if replacement is not None:
            escaped.append(replacement)
        elif ord(char) < 0x20 or ord(char) == 0x7F:
            escaped.append(f"\\u{ord(char):04X}")
        else:
            escaped.append(char)
    escaped.append('"')
    return "".join(escaped)


def _toml_string_array(values: Sequence[str]) -> str:
    return "[" + ", ".join(_toml_string(value) for value in values) + "]"


def save_sources(path: str | Path, sources: Sequence[Source]) -> None:
    """按稳定字段顺序写回 TOML，字符串使用标准 basic string 转义。"""
    config_path = Path(path).expanduser()
    config_path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# 工程博客源配置。可由 import-opml 追加新源。",
        "",
    ]
    for source in sources:
        lines.extend(
            (
                "[[sources]]",
                f"id = {_toml_string(source.id)}",
                f"name = {_toml_string(source.name)}",
                f"kind = {_toml_string(source.kind)}",
                f"url = {_toml_string(source.url)}",
            )
        )
        if source.link_base:
            lines.append(f"link_base = {_toml_string(source.link_base)}")
        lines.append(f"link_date = {'true' if source.link_date else 'false'}")
        if source.excluded_categories:
            lines.append(
                "excluded_categories = "
                + _toml_string_array(source.excluded_categories)
            )
        if source.parser:
            lines.append(f"parser = {_toml_string(source.parser)}")
        lines.append(
            "judge_backfill = "
            + ("true" if source.judge_backfill else "false")
        )
        lines.append(f"source_type = {_toml_string(source.source_type)}")
        lines.append("")

    temporary = config_path.with_name(f".{config_path.name}.tmp")
    try:
        temporary.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
        temporary.replace(config_path)
    finally:
        if temporary.exists():
            temporary.unlink()


SOURCES: tuple[Source, ...] = load_sources(default_sources_path())


def source_by_id(source_id: str) -> Source:
    for source in SOURCES:
        if source.id == source_id:
            return source
    raise KeyError(source_id)


def apply_category_filters(source: Source, entries: Sequence[Entry]) -> list[Entry]:
    """给命中源级排除分类的条目打标，不改动条目集合。"""
    if not source.excluded_categories:
        return list(entries)
    filtered: list[Entry] = []
    for entry in entries:
        if entry.filter_reason is not None:
            filtered.append(entry)
            continue
        category = source.excluded_category(entry.categories)
        if category is None:
            filtered.append(entry)
        else:
            filtered.append(replace(entry, filter_reason=f"category:{category}"))
    return filtered


def _source_parser(source: Source) -> Callable[[bytes], list[Entry]]:
    if source.parser is not None:
        parser = PARSER_REGISTRY.get(source.parser)
        if parser is None:
            raise RuntimeError(f"未知解析器: {source.parser}")
        return parser
    parser = _KIND_PARSERS.get(source.kind)
    if parser is None:
        raise RuntimeError(f"未知源类型: {source.kind}")
    return parser


def parse_source_body(source: Source, body: bytes) -> list[Entry]:
    if source.kind == "feed":
        return parse_feed(
            body,
            source_name=source.name,
            link_base=source.link_base,
            link_date=source.link_date,
        )
    return _source_parser(source)(body)


def collect_source(source: Source) -> list[Entry]:
    with client() as http:
        if source.kind == "mimo" or source.parser == "parse_mimo_js":
            return collect_mimo(http)
        return parse_source_body(source, fetch(http, source.url))
