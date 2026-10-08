import re
from urllib.parse import urljoin

import feedparser

from blog_aggregator.dates import date_only_iso, struct_to_iso
from blog_aggregator.models import Entry
from blog_aggregator.summary import first_sentence
from blog_aggregator.textutil import clean_text

_LINK_DATE = re.compile(r"/(20\d{2})/(\d{2})/(\d{2})/")


def parse_feed(
    body: bytes,
    *,
    source_name: str,
    link_base: str,
    link_date: bool = False,
) -> list[Entry]:
    head = body.lstrip()[:80].lower()
    if head.startswith(b"<!doctype html") or head.startswith(b"<html"):
        raise RuntimeError("响应是 HTML，不是 feed")
    parsed = feedparser.parse(body)
    entries: list[Entry] = []
    seen: set[str] = set()
    for item in parsed.entries:
        title = clean_text(item.get("title") or "")
        link = urljoin(link_base, (item.get("link") or "").strip())
        if not title or not link:
            continue
        published = _published(item, link, link_date)
        if link in seen:
            continue
        seen.add(link)
        entries.append(
            Entry(
                title=title,
                url=link,
                published_at=published,
                source=source_name,
                blurb=_blurb(item),
            )
        )
    if not entries:
        raise RuntimeError("没有解析到条目")
    return entries


def _blurb(item) -> str:
    summary = item.get("summary") or item.get("description") or ""
    content = ""
    if item.get("content"):
        content = item.content[0].get("value") or ""
    title = clean_text(item.get("title") or "")
    for candidate in (content, summary):
        if first_sentence(candidate, title):
            return candidate
    return ""


def _published(item, link: str, link_date: bool) -> str:
    # 条目自己的 pubDate / published。频道上的 pubDate 是 feed 生成时间，不能当成文章时间。
    parsed = item.get("published_parsed") or item.get("updated_parsed")
    if parsed:
        return struct_to_iso(parsed)
    if link_date:
        match = _LINK_DATE.search(link)
        if match is not None:
            return date_only_iso(int(match.group(1)), int(match.group(2)), int(match.group(3)))
    return ""
