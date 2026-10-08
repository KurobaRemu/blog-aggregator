from blog_aggregator.dates import (
    chinese_date_to_iso,
    english_date_to_iso,
    iso_to_utc,
    rfc822_to_iso,
    unix_millis_to_iso,
    unix_seconds_to_iso,
)
from blog_aggregator.feed import parse_feed


def test_rfc822_offsets_become_utc():
    assert rfc822_to_iso("Tue, 29 Sep 2026 06:00:00 -0700") == "2026-09-29T13:00:00Z"
    assert rfc822_to_iso("Tue, 08 Sep 2026 06:00:00 -0800") == "2026-09-08T14:00:00Z"
    assert rfc822_to_iso("Fri, 25 Sep 2026 16:01:03 GMT") == "2026-09-25T16:01:03Z"
    assert rfc822_to_iso("Tue, 06 Oct 2026 16:00:06 +0000") == "2026-10-06T16:00:06Z"


def test_iso_offset_and_date_only_stay_on_the_calendar_day():
    assert iso_to_utc("2026-08-01T00:00:00-05:00") == "2026-08-01T05:00:00Z"
    assert iso_to_utc("2026-09-21T10:19:01Z") == "2026-09-21T10:19:01Z"
    assert english_date_to_iso("October 1, 2026") == "2026-10-01T00:00:00Z"
    assert english_date_to_iso("Sep 14, 2026") == "2026-09-14T00:00:00Z"
    assert chinese_date_to_iso("2026年9月18日") == "2026-09-18T00:00:00Z"


def test_unix_seconds_and_millis():
    assert unix_seconds_to_iso(1782322083) == "2026-06-24T17:28:03Z"
    assert unix_millis_to_iso(1776166747000) == "2026-04-14T11:39:07Z"


def test_feed_uses_pubdate_not_channel_date_and_resolves_relative_links():
    meituan = """<?xml version="1.0"?>
    <rss version="2.0"><channel>
      <title>美团技术团队</title>
      <pubDate>Tue, 22 Sep 2026 07:01:37 GMT</pubDate>
      <item>
        <title>示例</title>
        <link>https://tech.meituan.com/2026/09/22/example.html</link>
      </item>
    </channel></rss>""".encode()
    entries = parse_feed(
        meituan,
        source_name="美团技术团队",
        link_base="https://tech.meituan.com/",
        link_date=True,
    )
    assert entries[0].published_at == "2026-09-22T00:00:00Z"
    assert entries[0].url == "https://tech.meituan.com/2026/09/22/example.html"

    aliyun = """<?xml version="1.0"?>
    <feed xmlns="http://www.w3.org/2005/Atom"><entry>
      <title>白话</title>
      <link href="/monthly/2026/08/01/" rel="alternate"/>
      <published>2026-08-01T00:00:00-05:00</published>
    </entry></feed>""".encode()
    entries = parse_feed(
        aliyun,
        source_name="阿里云数据库内核月报",
        link_base="http://mysql.taobao.org",
    )
    assert entries[0].url == "http://mysql.taobao.org/monthly/2026/08/01/"
    assert entries[0].published_at == "2026-08-01T05:00:00Z"
