"""没有 RSS 的源：HTML 列表、官方 JSON、markdown、MiMo 路由包。"""

import json
import re
from dataclasses import replace
from html.parser import HTMLParser

import httpx

from blog_aggregator.dates import (
    calendar_day_to_iso,
    chinese_date_to_iso,
    english_date_to_iso,
    unix_millis_to_iso,
    unix_seconds_to_iso,
)
from blog_aggregator.models import Entry
from blog_aggregator.net import fetch
from blog_aggregator.textutil import clean_text

UBER_NAME = "Uber Engineering"
LINKEDIN_NAME = "LinkedIn Engineering"
VOLC_NAME = "字节跳动技术团队"
OCEANBASE_NAME = "OceanBase"
JD_NAME = "京东技术"
BAIDU_NAME = "百度智能云技术文章"
MIMO_NAME = "小米 MiMo"

_UBER_ANCHOR = re.compile(
    r'<a\b[^>]*href="(https://www\.uber\.com/us/en/blog/[^"/]+/)"[^>]*>(.*?)</a>',
    re.S,
)
_UBER_DATE = re.compile(
    r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}"
)
_OCEANBASE_ARTICLE = re.compile(
    r"\[#{2,3}\s+(.+?)\]\((https://www\.oceanbase\.com/blog/\d+)\)",
    re.S,
)
_CHINESE_DATE = re.compile(r"20\d{2}年\d{1,2}月\d{1,2}日")
_MIMO_ROUTE = re.compile(r'routePath:"(/zh/blog/[^"/]+)",lang:"zh"')
_MIMO_SCRIPT = re.compile(
    r"https://cdn\.cnbj1\.fds\.api\.mi-img\.com/aife/mimo-blog-fe/doc_build/static/js/\d+\.[a-f0-9]+\.js"
)
_MIMO_ANY_SCRIPT = re.compile(
    "https://cdn\\.cnbj1\\.fds\\.api\\.mi-img\\.com/aife/mimo-blog-fe/doc_build/static/js/[^\"']+\\.js"
)


def parse_uber(body: bytes) -> list[Entry]:
    text = body.decode("utf-8", "replace")
    entries: list[Entry] = []
    seen: set[str] = set()
    for match in _UBER_ANCHOR.finditer(text):
        url = match.group(1)
        title = clean_text(re.sub(r"<[^>]+>", "", match.group(2)))
        if not title or url in seen:
            continue
        after = text[match.end() : match.end() + 200]
        date = _UBER_DATE.search(after)
        if date is None:
            continue
        seen.add(url)
        entries.append(
            Entry(
                title=title,
                url=url,
                published_at=english_date_to_iso(date.group(0)),
                source=UBER_NAME,
            )
        )
    if not entries:
        raise RuntimeError("没有解析到条目")
    return entries


class _LinkedInHTML(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.entries: list[Entry] = []
        self._mode: str | None = None
        self._href = ""
        self._buf: list[str] = []
        self._pending: Entry | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: value or "" for key, value in attrs}
        classes = set(values.get("class", "").split())
        if tag == "a" and "featured-post__headline" in classes:
            self._mode = "featured"
            self._href = values.get("href", "")
            self._buf = []
        elif tag == "a" and "grid-post__link" in classes:
            self._mode = "grid"
            self._href = values.get("href", "")
            self._buf = []
        elif tag == "p" and "featured-post__description" in classes:
            self._mode = "featured-desc"
            self._buf = []
        elif tag == "p" and "grid-post__date" in classes:
            self._mode = "date"
            self._buf = []

    def handle_data(self, data: str) -> None:
        if self._mode:
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        if self._mode in {"featured", "grid"} and tag == "a":
            title = clean_text("".join(self._buf))
            if self._mode == "featured" and title and self._href:
                self.entries.append(Entry(title, self._href, "", LINKEDIN_NAME))
            elif self._mode == "grid" and title and self._href:
                self._pending = Entry(title, self._href, "", LINKEDIN_NAME)
            self._mode = None
        elif self._mode == "featured-desc" and tag == "p":
            blurb = clean_text("".join(self._buf))
            if blurb and self.entries:
                self.entries[-1] = replace(self.entries[-1], blurb=blurb)
            self._mode = None
        elif self._mode == "date" and tag == "p":
            published = english_date_to_iso(clean_text("".join(self._buf)))
            if self._pending is not None:
                self.entries.append(
                    Entry(self._pending.title, self._pending.url, published, LINKEDIN_NAME)
                )
                self._pending = None
            self._mode = None


def parse_linkedin(body: bytes) -> list[Entry]:
    parser = _LinkedInHTML()
    parser.feed(body.decode("utf-8", "replace"))
    entries: list[Entry] = []
    seen: set[str] = set()
    for entry in parser.entries:
        if entry.url in seen:
            continue
        seen.add(entry.url)
        entries.append(entry)
    if not entries:
        raise RuntimeError("没有解析到条目")
    return entries


def _extract_object(text: str, start: int) -> str:
    if start < 0 or start >= len(text) or text[start] != "{":
        raise RuntimeError("找不到对象")
    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    raise RuntimeError("对象没有结束")


def parse_volcengine(body: bytes) -> list[Entry]:
    text = body.decode("utf-8", "replace")
    marker = "window._ROUTER_DATA = "
    marker_at = text.find(marker)
    if marker_at < 0:
        raise RuntimeError("页面里没有 articleInfo")
    payload = json.loads(_extract_object(text, text.find("{", marker_at)))
    articles = None
    for value in payload.get("loaderData", {}).values():
        if isinstance(value, dict) and "articleInfo" in value:
            articles = value["articleInfo"].get("data") or []
            break
    if not articles:
        raise RuntimeError("没有 articleInfo.data")
    entries: list[Entry] = []
    seen: set[str] = set()
    for row in articles:
        content = row["content"]
        title = clean_text(str(content.get("name") or ""))
        item_id = str(content.get("item_id") or "")
        if not title or not item_id:
            continue
        url = f"https://developer.volcengine.com/articles/{item_id}"
        if url in seen:
            continue
        seen.add(url)
        entries.append(
            Entry(
                title=title,
                url=url,
                published_at=unix_seconds_to_iso(content["publish_time"]),
                source=VOLC_NAME,
                blurb=clean_text(str(content.get("abstract") or "")),
            )
        )
    if not entries:
        raise RuntimeError("没有解析到条目")
    return entries


def parse_oceanbase(body: bytes) -> list[Entry]:
    text = body.decode("utf-8", "replace")
    matches = list(_OCEANBASE_ARTICLE.finditer(text))
    entries: list[Entry] = []
    seen: set[str] = set()
    for index, match in enumerate(matches):
        lines = [line.strip() for line in match.group(1).splitlines() if line.strip()]
        title = clean_text(lines[0]) if lines else ""
        url = match.group(2)
        if not title or url in seen:
            continue
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        date = _CHINESE_DATE.search(text[match.end() : end])
        published = chinese_date_to_iso(date.group(0)) if date else ""
        seen.add(url)
        entries.append(
            Entry(
                title=title,
                url=url,
                published_at=published,
                source=OCEANBASE_NAME,
                blurb=_oceanbase_blurb(" ".join(lines[1:]), text[match.end() : end]),
            )
        )
    if not entries:
        raise RuntimeError("没有解析到条目")
    return entries


def _oceanbase_blurb(inside: str, after: str) -> str:
    if clean_text(inside):
        return clean_text(inside)
    # 下一段作者卡片用链接接上。删掉链接再拼接会把后面的栏目名粘进这句话。
    plain = re.split(r"!\[|\[", after, maxsplit=1)[0]
    plain = _CHINESE_DATE.sub(" ", plain)
    return clean_text(plain)


def _json_document(body: bytes) -> dict:
    text = body.decode("utf-8-sig", "replace").strip()
    if not text.startswith("{") and not text.startswith("["):
        raise RuntimeError("响应不是 JSON")
    data = json.loads(text)
    if not isinstance(data, dict):
        raise RuntimeError("响应不是 JSON 对象")
    return data


def parse_jdcloud(body: bytes) -> list[Entry]:
    data = _json_document(body)
    if data.get("code") not in (0, "0"):
        raise RuntimeError(f"接口 code={data.get('code')}")
    rows = data.get("result", {}).get("rows") or []
    entries: list[Entry] = []
    seen: set[str] = set()
    for row in rows:
        title = clean_text(str(row.get("name") or ""))
        article_id = row.get("id")
        if not title or article_id is None:
            continue
        url = f"https://developer.jdcloud.com/article/{article_id}"
        if url in seen:
            continue
        seen.add(url)
        entries.append(
            Entry(
                title=title,
                url=url,
                published_at=unix_millis_to_iso(row["releaseTime"]),
                source=JD_NAME,
            )
        )
    if not entries:
        raise RuntimeError("没有解析到条目")
    return entries


def parse_baidu(body: bytes) -> list[Entry]:
    data = _json_document(body)
    if data.get("success") is not True:
        raise RuntimeError("接口 success 不是 true")
    rows = data.get("page", {}).get("result") or []
    entries: list[Entry] = []
    seen: set[str] = set()
    for row in rows:
        title = clean_text(str(row.get("title") or ""))
        article_id = row.get("id")
        if not title or article_id is None:
            continue
        url = f"https://cloud.baidu.com/article/{article_id}"
        if url in seen:
            continue
        seen.add(url)
        updated = str(row.get("updatedAt") or "")
        published = _iso_or_blank(updated)
        entries.append(
            Entry(
                title=title,
                url=url,
                published_at=published,
                source=BAIDU_NAME,
                blurb=clean_text(str(row.get("introduction") or "")),
            )
        )
    if not entries:
        raise RuntimeError("没有解析到条目")
    return entries


def _iso_or_blank(value: str) -> str:
    if not value:
        return ""
    from blog_aggregator.dates import iso_to_utc

    return iso_to_utc(value)


def find_mimo_script_urls(html: str) -> list[str]:
    numbered = []
    for match in _MIMO_SCRIPT.finditer(html):
        if match.group(0) not in numbered:
            numbered.append(match.group(0))
    if numbered:
        return numbered
    fallback = []
    for match in _MIMO_ANY_SCRIPT.finditer(html):
        if match.group(0) not in fallback:
            fallback.append(match.group(0))
    return fallback


def _decode_js_string(raw: str) -> str:
    def replace(match: re.Match[str]) -> str:
        token = match.group(0)
        simple = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\", '"': '"', "'": "'", "/": "/"}
        if token[1] in simple:
            return simple[token[1]]
        if token[1] in {"x", "u"}:
            return chr(int(token[2:], 16))
        return token[1]

    return re.sub(r"\\(?:u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|.)", replace, raw)


def _js_top_level_strings(obj: str) -> dict[str, str]:
    """读 JS 对象字面量顶层的字符串字段。键可以不带引号。"""
    if not obj.startswith("{"):
        return {}
    fields: dict[str, str] = {}
    index = 1
    length = len(obj)

    def skip_ws(pos: int) -> int:
        while pos < length and obj[pos] in " \n\r\t":
            pos += 1
        return pos

    def skip_balanced(pos: int, open_char: str, close_char: str) -> int:
        depth = 0
        in_string = False
        escaped = False
        while pos < length:
            char = obj[pos]
            if in_string:
                if escaped:
                    escaped = False
                elif char == "\\":
                    escaped = True
                elif char == '"':
                    in_string = False
            else:
                if char == '"':
                    in_string = True
                elif char == open_char:
                    depth += 1
                elif char == close_char:
                    depth -= 1
                    if depth == 0:
                        return pos + 1
            pos += 1
        return pos

    while index < length:
        index = skip_ws(index)
        if index >= length or obj[index] == "}":
            break
        if obj[index] == '"':
            end = index + 1
            escaped = False
            while end < length:
                if escaped:
                    escaped = False
                elif obj[end] == "\\":
                    escaped = True
                elif obj[end] == '"':
                    break
                end += 1
            key = _decode_js_string(obj[index + 1 : end])
            index = end + 1
        else:
            end = index
            while end < length and (obj[end].isalnum() or obj[end] in "_$"):
                end += 1
            key = obj[index:end]
            index = end
        index = skip_ws(index)
        if index >= length or obj[index] != ":":
            break
        index = skip_ws(index + 1)
        if index < length and obj[index] == '"':
            end = index + 1
            escaped = False
            while end < length:
                if escaped:
                    escaped = False
                elif obj[end] == "\\":
                    escaped = True
                elif obj[end] == '"':
                    break
                end += 1
            fields[key] = _decode_js_string(obj[index + 1 : end])
            index = end + 1
        elif index < length and obj[index] == "{":
            index = skip_balanced(index, "{", "}")
        elif index < length and obj[index] == "[":
            index = skip_balanced(index, "[", "]")
        else:
            while index < length and obj[index] not in ",}":
                index += 1
        index = skip_ws(index)
        if index < length and obj[index] == ",":
            index += 1
    return fields


def mimo_routes(body: bytes) -> list[dict[str, str]]:
    text = body.decode("utf-8", "replace")
    routes: list[dict[str, str]] = []
    for match in _MIMO_ROUTE.finditer(text):
        window = text[match.end() : match.end() + 12000]
        marker = window.find("frontmatter:")
        if marker < 0:
            continue
        brace = window.find("{", marker)
        try:
            fields = _js_top_level_strings(_extract_object(window, brace))
        except RuntimeError:
            continue
        published = ""
        if fields.get("date"):
            raw_date = fields["date"].strip()
            published = (
                calendar_day_to_iso(raw_date) if len(raw_date) == 10 else _iso_or_blank(raw_date)
            )
        routes.append(
            {
                "path": match.group(1),
                "title": clean_text(fields.get("title") or ""),
                "published_at": published,
                "blurb": clean_text(fields.get("description") or ""),
            }
        )
    return routes


def parse_mimo_js(body: bytes) -> list[Entry]:
    entries: list[Entry] = []
    seen: set[str] = set()
    for route in mimo_routes(body):
        if not route["title"]:
            continue
        url = "https://mimo.xiaomi.com" + route["path"]
        if url in seen:
            continue
        seen.add(url)
        entries.append(
            Entry(
                title=route["title"],
                url=url,
                published_at=route["published_at"],
                source=MIMO_NAME,
                blurb=route.get("blurb") or "",
            )
        )
    if not entries:
        raise RuntimeError("没有解析到条目")
    return entries


_MIMO_H1 = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S | re.I)
_MIMO_TIME = re.compile(r'<time[^>]*\bdatetime="(\d{4}-\d{2}-\d{2})"', re.I)
_MIMO_VISIBLE_DATE = re.compile(r"(20\d{2})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日")


def parse_mimo_article(body: bytes) -> tuple[str, str]:
    text = body.decode("utf-8", "replace")
    heading = _MIMO_H1.search(text)
    title = clean_text(re.sub(r"<[^>]+>", "", heading.group(1))) if heading else ""
    stamp = _MIMO_TIME.search(text)
    if stamp:
        return title, calendar_day_to_iso(stamp.group(1))
    visible = _MIMO_VISIBLE_DATE.search(text)
    if visible:
        from blog_aggregator.dates import date_only_iso

        return title, date_only_iso(int(visible.group(1)), int(visible.group(2)), int(visible.group(3)))
    return title, ""


def collect_mimo(http: httpx.Client) -> list[Entry]:
    page = fetch(http, "https://mimo.xiaomi.com/zh/blog").decode("utf-8", "replace")
    scripts = find_mimo_script_urls(page)
    if not scripts:
        raise RuntimeError("没有找到路由包")
    bundle: bytes | None = None
    for url in scripts:
        body = fetch(http, url)
        if 'routePath:"/zh/blog/' in body.decode("utf-8", "replace"):
            bundle = body
            break
    if bundle is None:
        raise RuntimeError("路由包里没有中文博客路由")
    routes = mimo_routes(bundle)
    entries: list[Entry] = []
    seen: set[str] = set()
    for route in routes:
        url = "https://mimo.xiaomi.com" + route["path"]
        if url in seen:
            continue
        title = route["title"]
        published = route["published_at"]
        if not published or not title:
            article = fetch(http, url)
            article_title, article_date = parse_mimo_article(article)
            title = title or article_title
            published = published or article_date
        if not title:
            continue
        seen.add(url)
        entries.append(
            Entry(
                title=title,
                url=url,
                published_at=published,
                source=MIMO_NAME,
                blurb=route.get("blurb") or "",
            )
        )
    if not entries:
        raise RuntimeError("没有解析到条目")
    return entries
