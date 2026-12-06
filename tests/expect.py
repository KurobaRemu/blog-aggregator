"""准确性测试用的独立提取。这里不导入聚合器的解析函数。"""

import html
import json
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urljoin
from xml.etree import ElementTree as ET

_ENGLISH_MONTHS = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
    "jan": 1,
    "feb": 2,
    "mar": 3,
    "apr": 4,
    "jun": 6,
    "jul": 7,
    "aug": 8,
    "sep": 9,
    "sept": 9,
    "oct": 10,
    "nov": 11,
    "dec": 12,
}


def clean(value: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(value or "")).strip()


def to_utc(moment: datetime) -> str:
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    moment = moment.astimezone(timezone.utc).replace(microsecond=0)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def day(year: int, month: int, day_of_month: int) -> str:
    return f"{year:04d}-{month:02d}-{day_of_month:02d}T00:00:00Z"


def english_day(value: str) -> str:
    match = re.fullmatch(r"([A-Za-z]+)\s+(\d{1,2}),\s*(\d{4})", value.strip())
    if match is None:
        raise AssertionError(f"英文日期无法提取: {value}")
    month = _ENGLISH_MONTHS[match.group(1).lower()]
    return day(int(match.group(3)), month, int(match.group(2)))


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def expect_feed(body: bytes, base: str, link_date: bool = False) -> list[dict[str, str]]:
    text = body.decode("utf-8", "replace")
    if text.startswith("\ufeff"):
        text = text[1:]
    text = re.sub(r"<\?xml-stylesheet[^?]*\?>", "", text)
    root = ET.fromstring(text)
    found: list[dict[str, str]] = []
    seen: set[str] = set()
    if _local(root.tag) == "rss":
        channel = next(child for child in root if _local(child.tag) == "channel")
        for item in channel:
            if _local(item.tag) != "item":
                continue
            title = link = published_raw = ""
            for child in item:
                name = _local(child.tag)
                if name == "title" and not title:
                    title = "".join(child.itertext())
                elif name == "link" and not link:
                    link = "".join(child.itertext()).strip()
                elif name == "pubDate" and not published_raw:
                    published_raw = "".join(child.itertext()).strip()
            link = urljoin(base, link)
            if published_raw:
                published = to_utc(parsedate_to_datetime(published_raw))
            elif link_date:
                match = re.search(r"/(20\d{2})/(\d{2})/(\d{2})/", link)
                published = day(int(match.group(1)), int(match.group(2)), int(match.group(3))) if match else ""
            else:
                published = ""
            title = clean(title)
            if not title or not link or link in seen:
                continue
            seen.add(link)
            found.append({"title": title, "url": link, "published_at": published})
        return found

    for entry in root:
        if _local(entry.tag) != "entry":
            continue
        title = link = published_raw = updated_raw = ""
        for child in entry:
            name = _local(child.tag)
            if name == "title" and not title:
                title = "".join(child.itertext())
            elif name == "link" and not link:
                relation = child.attrib.get("rel", "alternate")
                href = child.attrib.get("href", "")
                if href and relation in {"alternate", ""}:
                    link = href.strip()
            elif name == "published":
                published_raw = "".join(child.itertext()).strip()
            elif name == "updated":
                updated_raw = "".join(child.itertext()).strip()
        raw = published_raw or updated_raw
        published = to_utc(datetime.fromisoformat(raw.replace("Z", "+00:00"))) if raw else ""
        link = urljoin(base, link)
        title = clean(title)
        if not title or not link or link in seen:
            continue
        seen.add(link)
        found.append({"title": title, "url": link, "published_at": published})
    return found


def expect_uber(body: bytes) -> list[dict[str, str]]:
    text = body.decode("utf-8", "replace")
    found: list[dict[str, str]] = []
    seen: set[str] = set()
    dates = re.compile(
        r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},\s+\d{4}"
    )
    for match in dates.finditer(text):
        window = text[max(0, match.start() - 600) : match.start()]
        anchors = list(
            re.finditer(
                r'href="(https://www\.uber\.com/us/en/blog/[^"/]+/)"[^>]*>([^<]+)',
                window,
            )
        )
        if not anchors:
            continue
        url = anchors[-1].group(1)
        title = clean(anchors[-1].group(2))
        if not title or url in seen:
            continue
        seen.add(url)
        found.append({"title": title, "url": url, "published_at": english_day(match.group(0))})
    return found


def expect_linkedin(body: bytes) -> list[dict[str, str]]:
    text = body.decode("utf-8", "replace")
    found: list[dict[str, str]] = []
    featured = re.search(
        r'<a href="([^"]+)" class="featured-post__headline[^"]*">\s*([^<]+?)\s*</a>',
        text,
    )
    if featured:
        found.append({"title": clean(featured.group(2)), "url": featured.group(1), "published_at": ""})
    for url, title, raw_date in re.findall(
        r'<a class="grid-post__link[^"]*" href="([^"]+)">\s*([^<]+?)\s*</a>.*?grid-post__date[^>]*>\s*([^<]+?)\s*<',
        text,
        re.S,
    ):
        found.append({"title": clean(title), "url": url, "published_at": english_day(clean(raw_date))})
    return found


def expect_volcengine(body: bytes) -> list[dict[str, str]]:
    text = body.decode("utf-8", "replace")
    marker = text.find("window._ROUTER_DATA = ")
    start = text.find("{", marker)
    payload = json.loads(_balanced(text, start))
    rows = None
    for value in payload["loaderData"].values():
        if isinstance(value, dict) and "articleInfo" in value:
            rows = value["articleInfo"]["data"]
            break
    found = []
    for row in rows:
        content = row["content"]
        item_id = str(content["item_id"])
        published = datetime.fromtimestamp(int(content["publish_time"]), timezone.utc).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        found.append(
            {
                "title": clean(content["name"]),
                "url": f"https://developer.volcengine.com/articles/{item_id}",
                "published_at": published,
            }
        )
    return found


def expect_oceanbase(body: bytes) -> list[dict[str, str]]:
    text = body.decode("utf-8", "replace")
    found: list[dict[str, str]] = []
    seen: set[str] = set()
    headings = list(
        re.finditer(
            r"\[#{2,3}\s+([^\n\]]+)[^\]]*\]\((https://www\.oceanbase\.com/blog/[A-Za-z0-9][A-Za-z0-9-]*)\)",
            text,
            re.S,
        )
    )
    for index, match in enumerate(headings):
        url = match.group(2)
        if url in seen:
            continue
        end = headings[index + 1].start() if index + 1 < len(headings) else len(text)
        date = re.search(r"(20\d{2})年(\d{1,2})月(\d{1,2})日", text[match.end() : end])
        published = day(int(date.group(1)), int(date.group(2)), int(date.group(3))) if date else ""
        seen.add(url)
        found.append({"title": clean(match.group(1)), "url": url, "published_at": published})
    return found


def expect_jdcloud(body: bytes) -> list[dict[str, str]]:
    rows = json.loads(body.decode("utf-8"))["result"]["rows"]
    found = []
    for row in rows:
        moment = datetime.fromtimestamp(int(row["releaseTime"]) // 1000, timezone.utc)
        found.append(
            {
                "title": clean(row["name"]),
                "url": f"https://developer.jdcloud.com/article/{row['id']}",
                "published_at": moment.strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        )
    return found


def expect_baidu(body: bytes) -> list[dict[str, str]]:
    rows = json.loads(body.decode("utf-8"))["page"]["result"]
    found = []
    for row in rows:
        moment = datetime.fromisoformat(str(row["updatedAt"]).replace("Z", "+00:00")).astimezone(timezone.utc)
        found.append(
            {
                "title": clean(row["title"]),
                "url": f"https://cloud.baidu.com/article/{row['id']}",
                "published_at": moment.strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        )
    return found


def expect_mimo_script(html: str) -> str:
    match = re.search(
        r"https://cdn\.cnbj1\.fds\.api\.mi-img\.com/aife/mimo-blog-fe/doc_build/static/js/\d+\.[a-f0-9]+\.js",
        html,
    )
    if match is None:
        raise AssertionError("页面里没有路由包地址")
    return match.group(0)


def expect_mimo(body: bytes) -> list[dict[str, str]]:
    text = body.decode("utf-8", "replace")
    found: list[dict[str, str]] = []
    seen: set[str] = set()
    for match in re.finditer(r'routePath:"(/zh/blog/[^"/]+)",lang:"zh"', text):
        window = text[match.end() : match.end() + 12000]
        nxt = window.find("routePath:")
        if nxt != -1:
            window = window[:nxt]
        frontmatter = re.search(r"frontmatter:\{(.*)\}\s*,\s*version:", window, re.S)
        if frontmatter is None:
            continue
        block = frontmatter.group(1)
        title_match = re.search(r'(?:^|,)title:"((?:\\.|[^"\\])*)"', block)
        if title_match is None:
            continue
        date_match = re.search(r'(?:^|,)date:"(\d{4}-\d{2}-\d{2})"', block)
        url = "https://mimo.xiaomi.com" + match.group(1)
        if url in seen:
            continue
        seen.add(url)
        published = ""
        if date_match:
            year, month, day_of_month = (int(part) for part in date_match.group(1).split("-"))
            published = day(year, month, day_of_month)
        found.append({"title": clean(title_match.group(1)), "url": url, "published_at": published})
    return found


def _balanced(text: str, start: int) -> str:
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
    raise AssertionError("JSON 对象没有结束")
