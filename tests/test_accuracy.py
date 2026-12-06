"""用独立提取的期望值和聚合器解析结果对比，离线读夹具，实抓需 --live。"""

import html
import re
from pathlib import Path
from urllib.parse import urlparse

import httpx
import pytest

from blog_aggregator.catalog import SOURCES
from blog_aggregator.feed import parse_feed
from blog_aggregator.pages import (
    find_mimo_script_urls,
    parse_baidu,
    parse_jdcloud,
    parse_linkedin,
    parse_mimo_js,
    parse_oceanbase,
    parse_uber,
    parse_volcengine,
)
from expect import (
    expect_baidu,
    expect_feed,
    expect_jdcloud,
    expect_linkedin,
    expect_mimo,
    expect_mimo_script,
    expect_oceanbase,
    expect_uber,
    expect_volcengine,
)

FIXTURES = Path(__file__).parent / "fixtures"
CAPTURE = Path(__file__).parent / "captured"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9,zh-CN;q=0.8,zh;q=0.7",
}


def _feed(name: str, url: str, base: str, link_date: bool = False) -> dict:
    return {
        "kind": "feed",
        "name": name,
        "url": url,
        "link_date": link_date,
        "expect": lambda body, base=base, link_date=link_date: expect_feed(body, base, link_date),
        "parse": lambda body, name=name, base=base, link_date=link_date: parse_feed(
            body, source_name=name, link_base=base, link_date=link_date
        ),
    }


def _page(kind: str, name: str, url: str, expect, parse) -> dict:
    return {"kind": kind, "name": name, "url": url, "expect": expect, "parse": parse}


SPECS = {
    "netflix": _feed("Netflix TechBlog", "https://netflixtechblog.com/feed", "https://netflixtechblog.com/"),
    "meta": _feed("Engineering at Meta", "https://engineering.fb.com/feed/", "https://engineering.fb.com/"),
    "airbnb": _feed("The Airbnb Tech Blog", "https://medium.com/feed/airbnb-engineering", "https://medium.com/"),
    "pinterest": _feed("Pinterest Engineering", "https://medium.com/feed/pinterest-engineering", "https://medium.com/"),
    "databricks": _feed("Databricks Blog", "https://www.databricks.com/feed", "https://www.databricks.com/"),
    "discord": _feed("Discord Blog", "https://discord.com/blog/rss.xml", "https://discord.com/"),
    "cloudflare": _feed("Cloudflare Blog", "https://blog.cloudflare.com/tag/engineering/rss/", "https://blog.cloudflare.com/"),
    "slack": _feed("Engineering at Slack", "https://slack.engineering/feed/", "https://slack.engineering/"),
    "lyft": _feed("Lyft Engineering", "https://eng.lyft.com/feed", "https://eng.lyft.com/"),
    "dropbox": _feed("Dropbox Tech", "https://dropbox.tech/feed", "https://dropbox.tech/"),
    "google-cloud": _feed("Google Cloud Blog", "https://cloudblog.withgoogle.com/rss/", "https://cloud.google.com/"),
    "aws-architecture": _feed("AWS Architecture Blog", "https://aws.amazon.com/blogs/architecture/feed/", "https://aws.amazon.com/"),
    "aws-database": _feed("AWS Database Blog", "https://aws.amazon.com/blogs/database/feed/", "https://aws.amazon.com/"),
    "all-things-distributed": _feed(
        "All Things Distributed",
        "https://www.allthingsdistributed.com/atom.xml",
        "https://www.allthingsdistributed.com/",
    ),
    "stripe": _feed("Stripe", "https://stripe.dev/blog/feed", "https://stripe.dev/"),
    "shopify": _feed("Shopify Engineering", "https://shopify.engineering/blog.atom", "https://shopify.engineering/"),
    "aliyun-mysql-monthly": _feed(
        "阿里云数据库内核月报",
        "http://mysql.taobao.org/monthly/feed.xml",
        "http://mysql.taobao.org",
    ),
    "meituan": _feed(
        "美团技术团队",
        "https://tech.meituan.com/rss.xml",
        "https://tech.meituan.com/",
        True,
    ),
    "uber": _page("uber", "Uber Engineering", "https://www.uber.com/us/en/blog/engineering/", expect_uber, parse_uber),
    "linkedin": _page(
        "linkedin",
        "LinkedIn Engineering",
        "https://www.linkedin.com/blog/engineering",
        expect_linkedin,
        parse_linkedin,
    ),
    "volcengine": _page(
        "volcengine",
        "字节跳动技术团队",
        "https://developer.volcengine.com/user/2772312065061673",
        expect_volcengine,
        parse_volcengine,
    ),
    "oceanbase": _page(
        "oceanbase",
        "OceanBase",
        "https://www.oceanbase.com/blog/index.md",
        expect_oceanbase,
        parse_oceanbase,
    ),
    "jdcloud": _page(
        "jdcloud",
        "京东技术",
        "https://developer.jdcloud.com/api/article/list?pageNum=1&pageSize=20&orderByType=2&hasReadNum=2&status=0",
        expect_jdcloud,
        parse_jdcloud,
    ),
    "baidu-cloud": _page(
        "baidu",
        "百度智能云技术文章",
        "https://cloud.baidu.com/api/bce_developer/article/list?pageNo=1&pageSize=20",
        expect_baidu,
        parse_baidu,
    ),
    "mimo": {
        "kind": "mimo",
        "name": "小米 MiMo",
        "url": "https://mimo.xiaomi.com/zh/blog",
    },
}


def test_catalog_lists_every_verified_source():
    by_id = {source.id: source for source in SOURCES}
    for spec_id, spec in SPECS.items():
        assert spec_id in by_id, f"缺少已验证源: {spec_id}"
        source = by_id[spec_id]
        assert source.name == spec["name"]
        assert source.url == spec["url"]
        assert source.kind == spec["kind"]
        assert source.link_date is spec.get("link_date", False)
    assert [source.id for source in SOURCES if source.id in SPECS] == list(SPECS)

    for domain in ("blog.x.com", "blog.twitter.com", "huawei", "kuaishou"):
        matches = [
            f"{source.id}={source.url}"
            for source in SOURCES
            if domain in source.url.lower()
        ]
        assert not matches, f"仍含失效域名 {domain}: {matches}"


def _request(url: str) -> tuple[int, bytes]:
    last_error: Exception | None = None
    for attempt in range(2):
        try:
            with httpx.Client(
                headers=HEADERS,
                follow_redirects=True,
                timeout=httpx.Timeout(40.0, connect=15.0),
            ) as http:
                response = http.get(url)
                return response.status_code, response.content
        except httpx.TransportError as exc:
            last_error = exc
            if attempt == 0:
                continue
            raise
    raise AssertionError(last_error)


def _save(name: str, body: bytes) -> None:
    CAPTURE.mkdir(parents=True, exist_ok=True)
    (CAPTURE / f"{name}.body").write_bytes(body)


def _reject_block(source_id: str, status: int, body: bytes) -> None:
    if status != 200:
        pytest.fail(f"{source_id} HTTP {status}")
    head = body[:4000].decode("utf-8", "replace")
    title = re.search(r"<title[^>]*>(.*?)</title>", head, re.I | re.S)
    label = title.group(1).lower() if title else head[:200].lower()
    if "just a moment" in label or "attention required" in label:
        pytest.fail(f"{source_id} 验证页")


def _compare(expected: list[dict[str, str]], actual, body: bytes, source_name: str) -> None:
    assert expected, "独立提取没有得到条目"
    assert actual, "聚合器没有解析出条目"
    assert any(item["title"] and item["url"] for item in expected)
    assert any(item["published_at"] for item in expected), "至少应该有一条带时间的真实条目"
    assert all(item.source == source_name for item in actual)
    expected_keys = sorted((item["url"], item["title"], item["published_at"]) for item in expected)
    actual_keys = sorted((item.url, item.title, item.published_at) for item in actual)
    if expected_keys != actual_keys:
        missing = [item for item in expected_keys if item not in set(actual_keys)][:3]
        extra = [item for item in actual_keys if item not in set(expected_keys)][:3]
        pytest.fail(
            f"条目不一致 expected={len(expected_keys)} actual={len(actual_keys)}\n"
            f"缺少 {missing}\n多出 {extra}"
        )
    raw = body.decode("utf-8", "replace")
    readable = _readable_body(raw)
    for item in actual:
        assert item.title in raw or item.title in readable, item.title
        path = urlparse(item.url).path
        slug = path.rstrip("/").split("/")[-1]
        assert item.url in raw or item.url in readable or (path and path in raw) or (slug and slug in raw), item.url


def _readable_body(raw: str) -> str:
    """原文里的标题可能经过 XML/HTML 或 JSON 转义。解开之后仍必须是原文里的那一串字。"""
    text = raw
    for _ in range(5):
        decoded = html.unescape(text)
        if decoded == text:
            break
        text = decoded
    text = text.replace('\\"', '"').replace("\\/", "/")
    text = re.sub(r"\\u([0-9a-fA-F]{4})", lambda match: chr(int(match.group(1), 16)), text)
    return re.sub(r"\s+", " ", text)


def _compare_mimo(spec: dict, page: bytes, bundle: bytes, script: str) -> None:
    html_text = page.decode("utf-8", "replace")
    assert find_mimo_script_urls(html_text)[0] == script
    _compare(expect_mimo(bundle), parse_mimo_js(bundle), bundle, spec["name"])


@pytest.mark.parametrize("source_id", list(SPECS))
def test_source_accuracy(source_id: str):
    spec = SPECS[source_id]
    if spec["kind"] == "mimo":
        page = (FIXTURES / "mimo-page.body").read_bytes()
        bundle = (FIXTURES / "mimo-bundle.body").read_bytes()
        _compare_mimo(spec, page, bundle, expect_mimo_script(page.decode("utf-8", "replace")))
        return
    body = (FIXTURES / f"{source_id}.body").read_bytes()
    _compare(spec["expect"](body), spec["parse"](body), body, spec["name"])


@pytest.mark.live
@pytest.mark.parametrize("source_id", list(SPECS))
def test_live_source_accuracy(source_id: str):
    spec = SPECS[source_id]
    if spec["kind"] == "mimo":
        status, page = _request(spec["url"])
        _save("mimo-page", page)
        _reject_block("mimo", status, page)
        script = expect_mimo_script(page.decode("utf-8", "replace"))
        bundle_status, bundle = _request(script)
        _save("mimo-bundle", bundle)
        _reject_block("mimo-bundle", bundle_status, bundle)
        _compare_mimo(spec, page, bundle, script)
        return
    status, body = _request(spec["url"])
    _save(source_id, body)
    _reject_block(source_id, status, body)
    _compare(spec["expect"](body), spec["parse"](body), body, spec["name"])
