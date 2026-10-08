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


_SENTENCE_SPLIT = re.compile(r"(?<=[。！？])|(?<=[.!?])(?=\s|$)")
_SENTENCE_BLOCK = re.compile(r"(?is)<(p|li|blockquote)\b[^>]*>(.*?)</\1>")
_SENTENCE_ABBREV = re.compile(r"\b(?:Mr|Mrs|Ms|Dr|Sr|Jr|Prof|Inc|Ltd|vs|etc|St|Gen)\.")
_SENTENCE_AUTHOR = re.compile(r"^By:?\s+(?:[A-Z][\w.'’\-]+)(?:\s+[A-Z][\w.'’\-]+){0,2}\s+")
_SENTENCE_HEADING = re.compile(r"(?i)^(introduction|overview|abstract|summary|背景|摘要|前言)\b\s*")
_SENTENCE_HEADINGS = {"背景", "introduction", "overview", "摘要", "abstract", "summary", "前言"}


def _sentence_plain(value: str) -> str:
    """去掉标签。紧贴标点的标签不插空格，避免把 nts.meta.com. 拆开。"""
    text = re.sub(r"(?is)<script\b[^>]*>.*?</script>", " ", value or "")
    text = re.sub(r"(?is)<style\b[^>]*>.*?</style>", " ", text)
    text = re.sub(r"(?s)<[^>]+>", "\x00", text)
    text = html.unescape(text).replace("\xa0", " ")
    text = re.sub(r"\x00+(?=[。！？，、；：.!?\s])", "", text)
    text = re.sub(r"(?<=[。！？，、；：.!?\s])\x00+", "", text)
    text = text.replace("\x00", " ")
    return re.sub(r"\s+", " ", text).strip()


def original_sentence(value: str, title: str = "") -> str:
    """从这次抓到的 HTML 或纯文本里独立抽出第一句，不调用聚合器。"""
    text = re.sub(r"(?is)<script\b[^>]*>.*?</script>", " ", value or "")
    text = re.sub(r"(?is)<style\b[^>]*>.*?</style>", " ", text)
    blocks = [_sentence_plain(match.group(2)) for match in _SENTENCE_BLOCK.finditer(text)]
    pieces = blocks if blocks else [_sentence_plain(value or "")]
    prefix = re.sub(r"\s+", " ", title or "").strip().rstrip(".… ")
    for piece in pieces:
        if not piece or _sentence_is_author(piece):
            continue
        if prefix and piece.startswith(prefix):
            piece = piece[len(prefix) :].lstrip(" :—-–")
        piece = _SENTENCE_HEADING.sub("", piece).strip()
        piece = _SENTENCE_AUTHOR.sub("", piece).strip()
        piece = _SENTENCE_HEADING.sub("", piece).strip()
        protected = _SENTENCE_ABBREV.sub(lambda match: match.group(0).replace(".", "\x00"), piece)
        for part in _SENTENCE_SPLIT.split(protected):
            sentence = part.replace("\x00", ".").strip(" \"'“”‘’")
            if _sentence_keep(sentence) and sentence != prefix:
                return sentence
    return ""


def _sentence_is_author(plain: str) -> bool:
    if plain.count("|") >= 2:
        return True
    if re.match(r"(?i)^written by\b", plain) and plain.count(".") <= 1 and len(plain) < 300:
        return True
    if re.match(r"(?i)^by\s*:", plain):
        return True
    if re.match(r"^By\s+[A-Z]", plain) and len(plain) < 180 and plain.count(".") <= 1:
        return True
    if re.match(r"(?i)^(co-authors|authors|author)\s*:", plain):
        return True
    return False


def _sentence_keep(sentence: str) -> bool:
    if len(sentence) < 16:
        return False
    if sentence.lower().strip(" .:：") in _SENTENCE_HEADINGS:
        return False
    if sentence.count("|") >= 2 or sentence.count(";") >= 3:
        return False
    if re.match(r"(?i)^(read more|continue reading|the post .+ appeared first)\b", sentence):
        return False
    if re.search(r"(?i)\bthis post was reviewed and updated\b", sentence):
        return False
    return re.search(r"[A-Za-z\u4e00-\u9fff]", sentence) is not None


def _markup(child) -> str:
    text = child.text or ""
    if "<" in text and len(list(child)) == 0:
        return text
    parts = [text]
    for node in child:
        parts.append(ET.tostring(node, encoding="unicode"))
    return "".join(parts)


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
            title = link = published_raw = content = summary = ""
            for child in item:
                name = _local(child.tag)
                if name == "title" and not title:
                    title = "".join(child.itertext())
                elif name == "link" and not link:
                    link = "".join(child.itertext()).strip()
                elif name == "pubDate" and not published_raw:
                    published_raw = "".join(child.itertext()).strip()
                elif name == "encoded" and not content:
                    content = _markup(child)
                elif name in {"description", "summary"} and not summary:
                    summary = _markup(child)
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
            found.append(
                {
                    "title": title,
                    "url": link,
                    "published_at": published,
                    "sentence": original_sentence(content, title) or original_sentence(summary, title),
                }
            )
        return found

    for entry in root:
        if _local(entry.tag) != "entry":
            continue
        title = link = published_raw = updated_raw = content = summary = ""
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
            elif name == "content" and not content:
                content = _markup(child)
            elif name == "summary" and not summary:
                summary = _markup(child)
        raw = published_raw or updated_raw
        published = to_utc(datetime.fromisoformat(raw.replace("Z", "+00:00"))) if raw else ""
        link = urljoin(base, link)
        title = clean(title)
        if not title or not link or link in seen:
            continue
        seen.add(link)
        found.append(
            {
                "title": title,
                "url": link,
                "published_at": published,
                "sentence": original_sentence(content, title) or original_sentence(summary, title),
            }
        )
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
        found.append({"title": title, "url": url, "published_at": english_day(match.group(0)), "sentence": ""})
    return found


def expect_linkedin(body: bytes) -> list[dict[str, str]]:
    text = body.decode("utf-8", "replace")
    found: list[dict[str, str]] = []
    featured = re.search(
        r'<a href="([^"]+)" class="featured-post__headline[^"]*">\s*([^<]+?)\s*</a>',
        text,
    )
    description = re.search(
        r'<p[^>]*class="[^"]*featured-post__description[^"]*"[^>]*>(.*?)</p>',
        text,
        re.S,
    )
    featured_sentence = original_sentence(description.group(1), clean(featured.group(2))) if featured and description else ""
    if featured:
        found.append(
            {
                "title": clean(featured.group(2)),
                "url": featured.group(1),
                "published_at": "",
                "sentence": featured_sentence,
            }
        )
    for url, title, raw_date in re.findall(
        r'<a class="grid-post__link[^"]*" href="([^"]+)">\s*([^<]+?)\s*</a>.*?grid-post__date[^>]*>\s*([^<]+?)\s*<',
        text,
        re.S,
    ):
        found.append(
            {
                "title": clean(title),
                "url": url,
                "published_at": english_day(clean(raw_date)),
                "sentence": "",
            }
        )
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
        title = clean(content["name"])
        found.append(
            {
                "title": title,
                "url": f"https://developer.volcengine.com/articles/{item_id}",
                "published_at": published,
                "sentence": original_sentence(clean(str(content.get("abstract") or "")), title),
            }
        )
    return found


def expect_oceanbase(body: bytes) -> list[dict[str, str]]:
    text = body.decode("utf-8", "replace")
    found: list[dict[str, str]] = []
    seen: set[str] = set()
    headings = list(
        re.finditer(
            r"\[#{2,3}\s+([^\n\]]+)[^\]]*\]\((https://www\.oceanbase\.com/blog/\d+)\)",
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
        title = clean(match.group(1))
        found.append(
            {
                "title": title,
                "url": url,
                "published_at": published,
                "sentence": original_sentence(_oceanbase_blurb(text, url), title),
            }
        )
    return found


def _oceanbase_blurb(text: str, url: str) -> str:
    matches = list(
        re.finditer(
            r"\[#{2,3}\s+(.+?)\]\((https://www\.oceanbase\.com/blog/\d+)\)",
            text,
            re.S,
        )
    )
    for index, match in enumerate(matches):
        if match.group(2) != url:
            continue
        lines = [line.strip() for line in match.group(1).splitlines() if line.strip()]
        inside = " ".join(lines[1:])
        if clean(inside):
            return clean(inside)
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        after = text[match.end() : end]
        after = re.split(r"!\[|\[", after, maxsplit=1)[0]
        after = re.sub(r"20\d{2}年\d{1,2}月\d{1,2}日", " ", after)
        return clean(after)
    return ""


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
                "sentence": "",
            }
        )
    return found


def expect_baidu(body: bytes) -> list[dict[str, str]]:
    rows = json.loads(body.decode("utf-8"))["page"]["result"]
    found = []
    for row in rows:
        moment = datetime.fromisoformat(str(row["updatedAt"]).replace("Z", "+00:00")).astimezone(timezone.utc)
        title = clean(row["title"])
        found.append(
            {
                "title": title,
                "url": f"https://cloud.baidu.com/article/{row['id']}",
                "published_at": moment.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "sentence": original_sentence(clean(str(row.get("introduction") or "")), title),
            }
        )
    return found


def _js_unescape(raw: str) -> str:
    def replace(match: re.Match[str]) -> str:
        token = match.group(0)
        simple = {"n": "\n", "r": "\r", "t": "\t", "\\": "\\", '"': '"', "'": "'", "/": "/"}
        if len(token) > 1 and token[1] in simple:
            return simple[token[1]]
        if len(token) > 1 and token[1] in {"x", "u"}:
            return chr(int(token[2:], 16))
        return token[-1]

    return re.sub(r"\\(?:u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|.)", replace, raw)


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
        title = clean(_js_unescape(title_match.group(1)))
        description = re.search(r'(?:^|,)description:"((?:\\.|[^"\\])*)"', block)
        blurb = clean(_js_unescape(description.group(1))) if description else ""
        found.append(
            {
                "title": title,
                "url": url,
                "published_at": published,
                "sentence": original_sentence(blurb, title),
            }
        )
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
