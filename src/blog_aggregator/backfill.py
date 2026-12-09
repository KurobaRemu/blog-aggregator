"""历史文章回填：URL 规范化、真实发表日期、精选清单入库。

日期只来自文章页或原始 feed 的发表时间。sitemap 的 lastmod、JSON-LD 的
dateModified、以及这次抓取的当前时间都不能当成 published_at。
"""

from __future__ import annotations

import json
import re
import threading
import time
import tomllib
from collections import defaultdict
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx

from blog_aggregator.catalog import Source, default_sources_path
from blog_aggregator.dates import (
    chinese_date_to_iso,
    date_only_iso,
    english_date_to_iso,
    iso_to_utc,
)
from blog_aggregator.net import client
from blog_aggregator.store import Store

_TRACKING_EXACT = {
    "source",
    "fbclid",
    "gclid",
    "dclid",
    "mc_cid",
    "mc_eid",
    "igshid",
    "mkt_tok",
    "_ga",
    "_gl",
    "oly_enc_id",
    "vero_id",
    "ref_src",
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "utm_id",
    "utm_name",
}
_MONTHS = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "sept": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}
_MDY = re.compile(
    r"\b([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})\b"
)
_DMY = re.compile(
    r"\b(\d{1,2})(?:st|nd|rd|th)?\s+([A-Za-z]+)\s+(\d{4})\b"
)
_CHINESE = re.compile(r"(\d{4})年(\d{1,2})月(\d{1,2})日")
_YMD_MON = re.compile(r"\b(\d{4})-([A-Za-z]{3,9})-(\d{1,2})\b")
_DATE_CLASS_TOKEN = frozenset({"author", "byline", "published", "date", "meta"})
_MAX_BYLINE_CHARS = 160
_JSON_LD = re.compile(
    r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.I | re.S,
)
_META_PUBLISHED = re.compile(
    r'<meta[^>]+(?:property|name|itemprop)=["\'](?:article:published_time|'
    r'og:published_time|pubdate|datePublished|publishDate)["\'][^>]*content=["\']([^"\']+)',
    re.I,
)
_META_PUBLISHED_REVERSED = re.compile(
    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name|itemprop)=["\']'
    r'(?:article:published_time|og:published_time|pubdate|datePublished|publishDate)["\']',
    re.I,
)
_TIME_DATETIME = re.compile(
    r'<time[^>]+datetime=["\']([^"\']+)["\'][^>]*>(.*?)</time>',
    re.I | re.S,
)
_CLASS_VALUE = re.compile(r"""\bclass\s*=\s*(['"])(.*?)\1""", re.I | re.S)
_SVG_BLOCK = re.compile(r"<svg\b[^>]*>.*?</svg>", re.I | re.S)
_DATE_PUBLISHED_FIELD = re.compile(r'"datePublished"\s*:\s*"([^"]+)"')
_PUBLICATION_TEXT = re.compile(
    r'"publicationDateText"\s*:\s*"([^"]+)"'
)
_PUBLISHED_AT_FIELD = re.compile(r'"publishedAt"\s*:\s*"([^"]+)"')
_OG_TITLE = re.compile(
    r'<meta[^>]+(?:property|name)=["\']og:title["\'][^>]*content=["\']([^"\']+)',
    re.I,
)
_OG_TITLE_REVERSED = re.compile(
    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]*(?:property|name)=["\']og:title["\']',
    re.I,
)
_TITLE = re.compile(r"<title[^>]*>(.*?)</title>", re.I | re.S)
_TAG = re.compile(r"<[^>]+>")
_CHALLENGE = re.compile(r"just a moment|attention required", re.I)
_ARTICLE_TYPES = ("article", "post", "blogposting", "newsarticle", "techarticle")


class BackfillError(ValueError):
    """清单、数据库或参数无法继续。"""


@dataclass(frozen=True)
class FetchResult:
    url: str
    final_url: str
    status: int | None
    text: str
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None and self.status is not None and self.status < 400


@dataclass(frozen=True)
class CuratedEntry:
    source_id: str
    url: str
    title: str | None = None
    published_at: str | None = None


@dataclass
class BackfillStats:
    added: int = 0
    skipped_existing: int = 0
    skipped_undated: int = 0
    skipped_future: int = 0
    skipped_before_year: int = 0
    skipped_filtered: int = 0
    failed: int = 0
    dry_run: bool = False
    by_source: dict[str, int] = field(default_factory=dict)
    by_year: dict[str, int] = field(default_factory=dict)
    errors: list[str] = field(default_factory=list)

    def note_error(self, message: str) -> None:
        self.failed += 1
        if len(self.errors) < 40:
            self.errors.append(message)

    def note_added(self, source_id: str, published_at: str) -> None:
        self.added += 1
        self.by_source[source_id] = self.by_source.get(source_id, 0) + 1
        year = published_at[:4]
        self.by_year[year] = self.by_year.get(year, 0) + 1

    def as_dict(self) -> dict[str, object]:
        return {
            "added": self.added,
            "skipped_existing": self.skipped_existing,
            "skipped_undated": self.skipped_undated,
            "skipped_future": self.skipped_future,
            "skipped_before_year": self.skipped_before_year,
            "skipped_filtered": self.skipped_filtered,
            "failed": self.failed,
            "dry_run": self.dry_run,
            "by_source": dict(sorted(self.by_source.items())),
            "by_year": dict(sorted(self.by_year.items())),
            "errors": list(self.errors),
        }


def default_curated_path() -> Path:
    return default_sources_path().with_name("curated.toml")


def canonical_url(url: str) -> str:
    """去掉追踪参数、片段和尾部斜杠，并把 http/https 收成同一个 https 键。"""
    raw = unescape(url.strip())
    parts = urlsplit(raw)
    scheme = parts.scheme.lower()
    if scheme not in {"http", "https"}:
        raise ValueError(f"无法规范化 URL: {url}")
    host = (parts.hostname or "").lower().rstrip(".")
    if not host:
        raise ValueError(f"无法规范化 URL: {url}")
    port = parts.port
    netloc = host
    if port and not ((scheme == "https" and port == 443) or (scheme == "http" and port == 80)):
        netloc = f"{host}:{port}"
    path = re.sub(r"/{2,}", "/", parts.path or "/")
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    kept: list[tuple[str, str]] = []
    for key, value in parse_qsl(parts.query, keep_blank_values=False):
        lowered = key.lower()
        if lowered in _TRACKING_EXACT or lowered.startswith("utm_"):
            continue
        kept.append((key, value))
    kept.sort()
    return urlunsplit(("https", netloc, path, urlencode(kept), ""))


def _month(name: str) -> int | None:
    return _MONTHS.get(name.lower())


def parse_human_date(text: str) -> str | None:
    """从一小段可见文本里取一个公历日期。不扫描整篇文章。"""
    cleaned = _TAG.sub(" ", unescape(text))
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    if not cleaned:
        return None
    try:
        return english_date_to_iso(cleaned)
    except ValueError:
        pass
    try:
        return chinese_date_to_iso(cleaned)
    except ValueError:
        pass
    match = _MDY.search(cleaned)
    if match is not None:
        month = _month(match.group(1))
        if month is not None:
            return date_only_iso(int(match.group(3)), month, int(match.group(2)))
    match = _DMY.search(cleaned)
    if match is not None:
        month = _month(match.group(2))
        if month is not None:
            return date_only_iso(int(match.group(3)), month, int(match.group(1)))
    match = _CHINESE.search(cleaned)
    if match is not None:
        return date_only_iso(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    match = _YMD_MON.search(cleaned)
    if match is not None:
        month = _month(match.group(2))
        if month is not None:
            return date_only_iso(int(match.group(1)), month, int(match.group(3)))
    day = re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", cleaned)
    if day is not None:
        return date_only_iso(int(day.group(1)), int(day.group(2)), int(day.group(3)))
    return None


def coerce_timestamp(value: str) -> str | None:
    text = unescape(value).strip()
    if not text:
        return None
    try:
        return iso_to_utc(text)
    except ValueError:
        return parse_human_date(text)


def _type_names(raw: object) -> str:
    if isinstance(raw, str):
        return raw
    if isinstance(raw, list):
        return " ".join(str(item) for item in raw)
    return ""


def _json_ld_dates(data: object, found: list[tuple[str, str]]) -> None:
    if isinstance(data, dict):
        published = data.get("datePublished")
        if isinstance(published, str) and published.strip():
            found.append((_type_names(data.get("@type")), published.strip()))
        for value in data.values():
            _json_ld_dates(value, found)
    elif isinstance(data, list):
        for item in data:
            _json_ld_dates(item, found)


def _json_ld_published(html: str) -> str | None:
    found: list[tuple[str, str]] = []
    for match in _JSON_LD.finditer(html):
        blob = unescape(match.group(1)).strip()
        try:
            data = json.loads(blob)
        except json.JSONDecodeError:
            # 描述里的裸换行会让整段 JSON 失效，日期字段本身仍然可读。
            loose = _DATE_PUBLISHED_FIELD.search(blob)
            if loose is not None:
                found.append(("article", loose.group(1).strip()))
            continue
        _json_ld_dates(data, found)
    for type_name, value in found:
        lowered = type_name.lower()
        if any(token in lowered for token in _ARTICLE_TYPES):
            return value
    if found:
        return found[0][1]
    return None


def _meta_published(html: str) -> str | None:
    for pattern in (_META_PUBLISHED, _META_PUBLISHED_REVERSED):
        match = pattern.search(html)
        if match is not None:
            return match.group(1).strip()
    return None


def _datey_class(attrs: str) -> bool:
    """class 的最后一段是 date/meta/author 才算署名行。

    `date-color`、`date-outer` 这种前缀不算。评论区的 class 也不算，
    避免把评论时间当成发表时间。
    """
    match = _CLASS_VALUE.search(attrs)
    if match is None:
        return False
    tokens = match.group(2).split()
    if any("comment" in token.lower() for token in tokens):
        return False
    for token in tokens:
        lowered = token.lower()
        # date-color / date-outer 是样式名，不是署名行。
        if lowered.startswith(("date-", "meta-")):
            continue
        parts = [part for part in re.split(r"[-_]", lowered) if part]
        if any(part in _DATE_CLASS_TOKEN for part in parts):
            return True
    return False


def _byline_after(html: str, start: int) -> str | None:
    """只看开标签后面很短的一段可见文字，不扫整篇文章或评论。

    署名行里的图标 SVG 先去掉，避免日期被挡在图标后面。
    """
    window = _SVG_BLOCK.sub(" ", html[start : start + 6000])
    text = _TAG.sub(" ", unescape(window))
    text = re.sub(r"\s+", " ", text).strip()[:_MAX_BYLINE_CHARS]
    if not text:
        return None
    return parse_human_date(text)


def _scoped_date(html: str) -> str | None:
    for match in re.finditer(r"<[a-z0-9]+\b([^>]*)>", html, re.I):
        if not _datey_class(match.group(1)):
            continue
        human = _byline_after(html, match.end())
        if human is not None:
            return human
    return None


def _author_date(html: str) -> str | None:
    """作者行旁边的短日期。评论里的 comment-author 不算。"""
    for match in re.finditer(r"<[a-z0-9]+\b([^>]*)>", html, re.I):
        attrs = match.group(1)
        if not _datey_class(attrs):
            continue
        class_match = _CLASS_VALUE.search(attrs)
        tokens = class_match.group(2).split() if class_match else []
        if not any(
            part == "author"
            for token in tokens
            for part in re.split(r"[-_]", token.lower())
            if part
        ):
            continue
        human = _byline_after(html, match.end())
        if human is not None:
            return human
    return None


def _time_outside_anchor(html: str) -> str | None:
    for match in _TIME_DATETIME.finditer(html):
        window = html[max(0, match.start() - 400) : match.start()]
        last_open = window.rfind("<a")
        last_close = window.rfind("</a")
        if last_open > last_close and "href" in window[last_open:].lower():
            continue
        raw = match.group(1).strip()
        if raw:
            return raw
        human = parse_human_date(match.group(2))
        if human is not None:
            return human
    return None


def _much_earlier(earlier: str, later: str) -> bool:
    earlier_iso = coerce_timestamp(earlier)
    later_iso = coerce_timestamp(later)
    if earlier_iso is None or later_iso is None or earlier_iso >= later_iso:
        return False
    early = datetime.strptime(earlier_iso, "%Y-%m-%dT%H:%M:%SZ")
    late = datetime.strptime(later_iso, "%Y-%m-%dT%H:%M:%SZ")
    return (late - early) > timedelta(days=400)


def extract_published_raw(html: str) -> str | None:
    """从文章 HTML 取发表时间原文。不读 lastmod，也不读 dateModified。

    推荐卡片里的 `<time>`、以及比作者行晚好几年的转载 datePublished，都不采用。
    """
    hero = _PUBLICATION_TEXT.search(html)
    if hero is not None and parse_human_date(hero.group(1)) is not None:
        return hero.group(1).strip()
    scoped = _scoped_date(html)
    if scoped is not None:
        return scoped
    structured = _json_ld_published(html)
    author = _author_date(html)
    if structured and author and _much_earlier(author, structured):
        return author
    if structured:
        return structured
    published_at = _PUBLISHED_AT_FIELD.search(unescape(html))
    if published_at is not None and coerce_timestamp(published_at.group(1)) is not None:
        return published_at.group(1).strip()
    if author:
        return author
    meta = _meta_published(html)
    if meta is not None:
        return meta
    return _time_outside_anchor(html)


def classify_published(
    raw: str | None,
    *,
    now: datetime,
) -> tuple[str, str | None]:
    """返回 ok / undated / future，以及可用的 UTC 时间。"""
    if raw is None or not str(raw).strip():
        return "undated", None
    iso = coerce_timestamp(str(raw))
    if iso is None:
        return "undated", None
    moment = datetime.strptime(iso, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
    current = now if now.tzinfo is not None else now.replace(tzinfo=timezone.utc)
    current = current.astimezone(timezone.utc)
    if moment.year < 1990:
        return "undated", None
    if moment > current + timedelta(hours=36):
        return "future", iso
    return "ok", iso


def extract_title(html: str) -> str | None:
    for pattern in (_OG_TITLE, _OG_TITLE_REVERSED):
        match = pattern.search(html)
        if match is not None:
            title = _clean_title(match.group(1))
            if title:
                return title
    for match in _JSON_LD.finditer(html):
        try:
            data = json.loads(unescape(match.group(1)).strip())
        except json.JSONDecodeError:
            continue
        headline = _headline(data)
        if headline:
            return headline
    match = _TITLE.search(html)
    if match is None:
        return None
    return _clean_title(match.group(1))


def _headline(data: object) -> str | None:
    if isinstance(data, dict):
        headline = data.get("headline") or data.get("name")
        type_name = _type_names(data.get("@type")).lower()
        if isinstance(headline, str) and any(token in type_name for token in _ARTICLE_TYPES):
            cleaned = _clean_title(headline)
            if cleaned:
                return cleaned
        for value in data.values():
            found = _headline(value)
            if found:
                return found
    elif isinstance(data, list):
        for item in data:
            found = _headline(item)
            if found:
                return found
    return None


def _clean_title(value: str) -> str:
    text = _TAG.sub("", unescape(value))
    text = re.sub(r"\s+", " ", text).strip()
    return text[:300]


def fallback_title(url: str) -> str:
    path = urlsplit(url).path.rstrip("/").rsplit("/", 1)[-1]
    return unescape(path) or url


def path_year(url: str) -> int | None:
    match = re.search(r"/(19\d{2}|20\d{2})(?:/|-)", url)
    if match is None:
        return None
    return int(match.group(1))


def load_curated(path: str | Path) -> tuple[CuratedEntry, ...]:
    manifest = Path(path).expanduser()
    if not manifest.is_file():
        raise BackfillError(f"精选清单不存在: {manifest}")
    try:
        document = tomllib.loads(manifest.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise BackfillError(f"精选清单 TOML 无效: {exc}") from exc
    raw_sources = document.get("sources")
    if not isinstance(raw_sources, list) or not raw_sources:
        raise BackfillError("curated.toml 必须包含 [[sources]]")
    entries: list[CuratedEntry] = []
    for index, raw in enumerate(raw_sources):
        if not isinstance(raw, dict):
            raise BackfillError(f"sources[{index}] 必须是表")
        unknown = set(raw) - {"source_id", "entries"}
        if unknown:
            raise BackfillError(
                f"sources[{index}] 含未知字段: {', '.join(sorted(unknown))}"
            )
        source_id = raw.get("source_id")
        if not isinstance(source_id, str) or not source_id.strip():
            raise BackfillError(f"sources[{index}].source_id 必须是字符串")
        raw_entries = raw.get("entries")
        if not isinstance(raw_entries, list):
            raise BackfillError(f"sources[{index}].entries 必须是数组")
        for entry_index, item in enumerate(raw_entries):
            if not isinstance(item, dict):
                raise BackfillError(
                    f"sources[{index}].entries[{entry_index}] 必须是表"
                )
            extra = set(item) - {"url", "title", "published_at"}
            if extra:
                raise BackfillError(
                    "sources[{0}].entries[{1}] 含未知字段: {2}".format(
                        index, entry_index, ", ".join(sorted(extra))
                    )
                )
            url = item.get("url")
            if not isinstance(url, str) or not url.strip():
                raise BackfillError(
                    f"sources[{index}].entries[{entry_index}].url 必须是字符串"
                )
            title = item.get("title")
            published = item.get("published_at")
            if title is not None and not isinstance(title, str):
                raise BackfillError(
                    f"sources[{index}].entries[{entry_index}].title 必须是字符串"
                )
            if published is not None and not isinstance(published, str):
                raise BackfillError(
                    f"sources[{index}].entries[{entry_index}].published_at 必须是字符串"
                )
            entries.append(
                CuratedEntry(
                    source_id=source_id.strip(),
                    url=url.strip(),
                    title=title.strip() if isinstance(title, str) and title.strip() else None,
                    published_at=(
                        published.strip()
                        if isinstance(published, str) and published.strip()
                        else None
                    ),
                )
            )
    if not entries:
        raise BackfillError("curated.toml 没有文章 URL")
    return tuple(entries)


def known_canonical_urls(store: Store) -> set[str]:
    keys: set[str] = set()
    for url in store.entry_urls():
        try:
            keys.add(canonical_url(url))
        except ValueError:
            continue
    return keys


def _remember(url: str, chosen: dict[str, str]) -> str | None:
    try:
        key = canonical_url(url)
    except ValueError:
        return None
    current = chosen.get(key)
    if current is None or (
        current.startswith("http://") and url.startswith("https://")
    ):
        chosen[key] = url
    return key


class PoliteFetcher:
    """全局限流、按主机限流，并对 429/5xx 和传输错误重试。"""

    def __init__(
        self,
        *,
        concurrency: int = 6,
        per_host: int = 2,
        delay: float = 0.12,
        retries: int = 3,
        timeout: float = 40.0,
    ) -> None:
        self._concurrency = threading.BoundedSemaphore(max(1, concurrency))
        self._per_host = max(1, per_host)
        self._delay = delay
        self._retries = max(1, retries)
        self._timeout = timeout
        self._host_slots: dict[str, threading.BoundedSemaphore] = defaultdict(
            lambda: threading.BoundedSemaphore(self._per_host)
        )
        self._host_lock = threading.Lock()
        self._next_ok: dict[str, float] = {}
        self._pace = threading.Lock()
        self._http = client(timeout=timeout)

    def close(self) -> None:
        self._http.close()

    def __call__(self, url: str) -> FetchResult:
        host = urlsplit(url).netloc.lower()
        with self._host_lock:
            slot = self._host_slots[host]
        with self._concurrency, slot:
            self._pace_host(host)
            return self._fetch(url)

    def _pace_host(self, host: str) -> None:
        with self._pace:
            wait = self._next_ok.get(host, 0.0) - time.monotonic()
            if wait > 0:
                time.sleep(wait)
            self._next_ok[host] = time.monotonic() + self._delay

    def _fetch(self, url: str) -> FetchResult:
        last_error = "请求失败"
        for attempt in range(self._retries):
            try:
                response = self._http.get(url)
            except httpx.TransportError as exc:
                last_error = f"传输失败 {url}: {exc}"
                if attempt + 1 < self._retries:
                    time.sleep(0.4 * (2**attempt))
                    continue
                return FetchResult(url, url, None, "", last_error)
            if response.status_code in {429, 500, 502, 503, 504}:
                last_error = f"HTTP {response.status_code} {url}"
                if attempt + 1 < self._retries:
                    time.sleep(0.4 * (2**attempt))
                    continue
            text = response.text
            if response.status_code >= 400:
                return FetchResult(
                    url,
                    str(response.url),
                    response.status_code,
                    text,
                    f"HTTP {response.status_code} {url}",
                )
            title = _TITLE.search(text[:4000])
            if title is not None and _CHALLENGE.search(title.group(1)):
                return FetchResult(
                    url,
                    str(response.url),
                    response.status_code,
                    text,
                    f"挑战页 {url}",
                )
            return FetchResult(url, str(response.url), response.status_code, text, None)
        return FetchResult(url, url, None, "", last_error)


def _sources_by_id(sources: Sequence[Source]) -> dict[str, Source]:
    return {source.id: source for source in sources}


def _stamp(now: datetime) -> str:
    current = now if now.tzinfo is not None else now.replace(tzinfo=timezone.utc)
    return current.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _year_status(iso: str, since_year: int | None) -> str | None:
    if since_year is None:
        return None
    try:
        year = int(iso[:4])
    except ValueError:
        return "undated"
    if year < since_year:
        return "before"
    return None


def accept_article(
    *,
    source_id: str,
    stored_url: str,
    title: str,
    published_raw: str | None,
    now: datetime,
    since_year: int | None,
    known: set[str],
    stats: BackfillStats,
    store: Store | None,
    dry_run: bool,
    first_seen_at: str,
) -> None:
    try:
        key = canonical_url(stored_url)
        stored = canonical_url(stored_url)
    except ValueError:
        stats.note_error(f"无法规范化 {stored_url}")
        return
    if key in known:
        stats.skipped_existing += 1
        return
    status, iso = classify_published(published_raw, now=now)
    if status == "undated" or iso is None:
        stats.skipped_undated += 1
        return
    if status == "future":
        stats.skipped_future += 1
        return
    year_status = _year_status(iso, since_year)
    if year_status == "before":
        stats.skipped_before_year += 1
        return
    if year_status == "undated":
        stats.skipped_undated += 1
        return
    cleaned_title = title.strip() or fallback_title(stored)
    known.add(key)
    if dry_run or store is None:
        stats.note_added(source_id, iso)
        return
    inserted = store.insert_historical_entry(
        url=stored,
        title=cleaned_title,
        published_at=iso,
        source_id=source_id,
        first_seen_at=first_seen_at,
    )
    if not inserted:
        known.discard(key)
        stats.skipped_existing += 1
        return
    stats.note_added(source_id, iso)


def backfill_urls(
    *,
    db_path: str | Path,
    manifest: str | Path,
    sources: Sequence[Source],
    dry_run: bool = False,
    now: datetime | None = None,
    fetcher: Callable[[str], FetchResult] | None = None,
    concurrency: int = 6,
) -> BackfillStats:
    """按 curated.toml 抓文章页，规范化后写入 entries.db。"""
    moment = now or datetime.now(timezone.utc)
    curated = load_curated(manifest)
    catalog = _sources_by_id(sources)
    missing = sorted({item.source_id for item in curated if item.source_id not in catalog})
    if missing:
        raise BackfillError("精选清单引用了未知 source_id: " + ", ".join(missing))
    stats = BackfillStats(dry_run=dry_run)
    database = Path(db_path).expanduser()
    if not database.is_file() and not dry_run:
        raise BackfillError(f"数据库不存在: {database}")
    owned_fetcher = fetcher is None
    getter = fetcher or PoliteFetcher(concurrency=concurrency)
    first_seen_at = _stamp(moment)
    store: Store | None = None
    if not dry_run:
        store = Store(database)
    try:
        known = known_canonical_urls(store) if store is not None else set()
        if dry_run and database.is_file():
            with Store(database) as existing:
                known = known_canonical_urls(existing)
        for item in curated:
            try:
                requested = canonical_url(item.url)
            except ValueError:
                stats.note_error(f"无法规范化 {item.url}")
                continue
            if requested in known:
                stats.skipped_existing += 1
                continue
            result = getter(item.url)
            if not result.ok:
                stats.note_error(result.error or f"抓取失败 {item.url}")
                continue
            final_url = result.final_url or item.url
            title = item.title or extract_title(result.text) or fallback_title(final_url)
            published_raw = item.published_at or extract_published_raw(result.text)
            accept_article(
                source_id=item.source_id,
                stored_url=final_url,
                title=title,
                published_raw=published_raw,
                now=moment,
                since_year=None,
                known=known,
                stats=stats,
                store=store,
                dry_run=dry_run,
                first_seen_at=first_seen_at,
            )
    finally:
        if store is not None:
            store.close()
        if owned_fetcher:
            getter.close()
    return stats


def map_fetch(
    urls: Iterable[str],
    fetcher: Callable[[str], FetchResult],
    *,
    concurrency: int,
) -> list[FetchResult]:
    pending = list(urls)
    if not pending:
        return []
    if concurrency <= 1 or len(pending) == 1:
        return [fetcher(url) for url in pending]
    from concurrent.futures import ThreadPoolExecutor

    workers = min(concurrency, len(pending))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return list(pool.map(fetcher, pending))
