from collections.abc import Sequence
from dataclasses import dataclass, replace

from blog_aggregator.feed import parse_feed
from blog_aggregator.models import Entry
from blog_aggregator.net import client, fetch
from blog_aggregator.pages import (
    collect_mimo,
    parse_baidu,
    parse_jdcloud,
    parse_linkedin,
    parse_mimo_js,
    parse_oceanbase,
    parse_uber,
    parse_volcengine,
)
from blog_aggregator.textutil import clean_text


@dataclass(frozen=True)
class Source:
    id: str
    name: str
    kind: str
    url: str
    link_base: str = ""
    link_date: bool = False
    excluded_categories: tuple[str, ...] = ()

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


SOURCES: tuple[Source, ...] = (
    Source("netflix", "Netflix TechBlog", "feed", "https://netflixtechblog.com/feed", "https://netflixtechblog.com/"),
    Source("meta", "Engineering at Meta", "feed", "https://engineering.fb.com/feed/", "https://engineering.fb.com/"),
    Source("airbnb", "The Airbnb Tech Blog", "feed", "https://medium.com/feed/airbnb-engineering", "https://medium.com/"),
    Source("pinterest", "Pinterest Engineering", "feed", "https://medium.com/feed/pinterest-engineering", "https://medium.com/"),
    Source(
        "databricks",
        "Databricks Blog",
        "feed",
        "https://www.databricks.com/feed",
        "https://www.databricks.com/",
        excluded_categories=("Product", "Company", "Customers"),
    ),
    Source("discord", "Discord Blog", "feed", "https://discord.com/blog/rss.xml", "https://discord.com/"),
    Source("cloudflare", "Cloudflare Blog", "feed", "https://blog.cloudflare.com/tag/engineering/rss/", "https://blog.cloudflare.com/"),
    Source("slack", "Engineering at Slack", "feed", "https://slack.engineering/feed/", "https://slack.engineering/"),
    Source("lyft", "Lyft Engineering", "feed", "https://eng.lyft.com/feed", "https://eng.lyft.com/"),
    Source("dropbox", "Dropbox Tech", "feed", "https://dropbox.tech/feed", "https://dropbox.tech/"),
    Source("google-cloud", "Google Cloud Blog", "feed", "https://cloudblog.withgoogle.com/rss/", "https://cloud.google.com/"),
    Source("aws-architecture", "AWS Architecture Blog", "feed", "https://aws.amazon.com/blogs/architecture/feed/", "https://aws.amazon.com/"),
    Source(
        "aws-database",
        "AWS Database Blog",
        "feed",
        "https://aws.amazon.com/blogs/database/feed/",
        "https://aws.amazon.com/",
        excluded_categories=("Announcements", "Thought Leadership"),
    ),
    Source("all-things-distributed", "All Things Distributed", "feed", "https://www.allthingsdistributed.com/atom.xml", "https://www.allthingsdistributed.com/"),
    Source("stripe", "Stripe", "feed", "https://stripe.dev/blog/feed", "https://stripe.dev/"),
    Source("shopify", "Shopify Engineering", "feed", "https://shopify.engineering/blog.atom", "https://shopify.engineering/"),
    Source("aliyun-mysql-monthly", "阿里云数据库内核月报", "feed", "http://mysql.taobao.org/monthly/feed.xml", "http://mysql.taobao.org"),
    Source("meituan", "美团技术团队", "feed", "https://tech.meituan.com/rss.xml", "https://tech.meituan.com/", True),
    Source("uber", "Uber Engineering", "uber", "https://www.uber.com/us/en/blog/engineering/"),
    Source("linkedin", "LinkedIn Engineering", "linkedin", "https://www.linkedin.com/blog/engineering"),
    Source("volcengine", "字节跳动技术团队", "volcengine", "https://developer.volcengine.com/user/2772312065061673"),
    Source("oceanbase", "OceanBase", "oceanbase", "https://www.oceanbase.com/blog/index.md"),
    Source(
        "jdcloud",
        "京东技术",
        "jdcloud",
        "https://developer.jdcloud.com/api/article/list?pageNum=1&pageSize=20&orderByType=2&hasReadNum=2&status=0",
    ),
    Source("baidu-cloud", "百度智能云技术文章", "baidu", "https://cloud.baidu.com/api/bce_developer/article/list?pageNo=1&pageSize=20"),
    Source("mimo", "小米 MiMo", "mimo", "https://mimo.xiaomi.com/zh/blog"),
)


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


def parse_source_body(source: Source, body: bytes) -> list[Entry]:
    if source.kind == "feed":
        return parse_feed(
            body,
            source_name=source.name,
            link_base=source.link_base,
            link_date=source.link_date,
        )
    if source.kind == "uber":
        return parse_uber(body)
    if source.kind == "linkedin":
        return parse_linkedin(body)
    if source.kind == "volcengine":
        return parse_volcengine(body)
    if source.kind == "oceanbase":
        return parse_oceanbase(body)
    if source.kind == "jdcloud":
        return parse_jdcloud(body)
    if source.kind == "baidu":
        return parse_baidu(body)
    if source.kind == "mimo":
        return parse_mimo_js(body)
    raise RuntimeError(f"未知源类型: {source.kind}")


def collect_source(source: Source) -> list[Entry]:
    with client() as http:
        if source.kind == "mimo":
            return collect_mimo(http)
        return parse_source_body(source, fetch(http, source.url))
