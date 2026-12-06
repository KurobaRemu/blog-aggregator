# 后端工程博客聚合器

把仍可订阅的后端工程博客收成一份列表。有 RSS 或 Atom 的源解析 feed。没有 feed 的源按已核实入口轮询：Uber 和 LinkedIn 读 HTML 列表，字节跳动技术团队读页面里的 `articleInfo`，OceanBase 读 markdown，京东云和百度智能云读官方 JSON，小米 MiMo 先从博客页取出当前的路由包再解析中文路由。

X Engineering 的列表和 RSS 都在验证页后面，订不到，这里不实现。腾讯、华为、快手不在范围内。

## 安装

需要 Python 3.11 或更新版本。

```bash
python3 -m pip install -e ".[dev]"
```

## 聚合

```bash
python3 -m blog_aggregator
```

安装后也可以直接运行 `blog-aggregate`。如果这个命令不在 `PATH` 里，用上面的模块方式。

标准输出是一个 JSON 数组。每条有四个字段：

- `title`
- `url`
- `published_at`：ISO-8601 UTC。源只有日期时记成当天 `00:00:00Z`。源没有时间时是空字符串。
- `source`

按 `url` 去重。带时间的条目按时间从新到旧排列。

某个源请求失败、返回验证页或解析不出条目时，其他源继续。失败的源写到标准错误，格式是 `源失败: 源名称: 原因`，进程退出码为 1。全部成功时退出码为 0。

非 RSS 源只轮询文档里的那一个入口（列表第一页或接口第一页），不爬全站。Discord、Databricks、Google Cloud 用的是整站 feed，因为没有单独的工程 feed。美团条目通常没有 `pubDate`，时间取链接路径里的日期，不用频道上的生成时间。

## 增量入库

```bash
blog-aggregate collect --db data/entries.db
```

抓取所有源并写入 SQLite，标准输出是一行 JSON 汇总（`sources`、`ok`、`failed`、`added`、`fetched`）。单个源失败不影响其他源，失败原因写入 `source_runs`，退出码为 1。`--now` 可指定抓取时间（ISO-8601），用于测试。

`entries` 以 `url` 为主键，记录 `title`、`published_at`、`source_id`、`first_seen_at` 和 `backfill`。某个源首次入库的那一批条目标 `backfill=1`，之后新增的条目为 0；已存在条目的 `first_seen_at` 与 `backfill` 不变。feed 的 `tags` / `category` 写入 `categories_json`；源级排除分类在 `catalog.py` 配置，Databricks 排除 `Product`、`Company`、`Customers`，AWS Database 排除 `Announcements`、`Thought Leadership`。命中条目仍会入库，只把 `filter_reason` 记为 `category:<分类>`，不删除；其他源不受影响。`summary` 和剩余的 `filter_reason` 留给后续判定使用。`source_runs` 记录每个源每次抓取的成功/失败、错误、抓取条数和新增条数。

不带子命令时仍输出原来的 JSON 数组。

## 静态站点

```bash
blog-aggregate build --db data/entries.db --out site
```

可选 `--verdicts data/verdicts.jsonl` 合并本机 LLM 判定；文件不存在时按没有外部判定处理。JSONL 按 `url` 匹配，每行使用 `verdict` 或 `decision`（`keep` / `drop`），并支持 `reason`、`topics`、`model`、`prompt_version`、`input_source`。

输出是零 JavaScript 依赖的静态目录，可直接用于 GitHub Pages 的任意子路径，也可以用 `python -m http.server` 预览：

- `index.html`：按 `first_seen_at` 倒序、按 UTC 日分组。只显示非存量（`backfill=0`）、未被分类过滤、未被判 `drop` 的条目。未判定条目带「未判定」标记；`keep` 条目显示最多 3 个主题标签。
- `sources/index.html`：所有配置源（以及数据库中额外出现的源），显示最新文章日期、最近一次成功抓取、最近错误和条目总数。「最近错误」取最近一次失败抓取的原因，之后抓取成功也不会清除该展示。
- `sources/<source_id>.html`：该源全部可见条目（含 `backfill=1`，带「存量」标记）；分类过滤和 LLM `drop` 条目折叠在「已过滤条目」中并附理由。
- `style.css`：响应式排版，移动端可读。

页面全部使用相对链接（`./style.css`、`./sources/...`、`../index.html`），不依赖站点根路径。源新鲜度指标（Issue 13）预留了 `compute_freshness_metrics()` 扩展点，当前不显示。

## 测试

```bash
python3 -m pytest
```

默认测试完全离线。准确性测试读取 `tests/fixtures/` 里 25 个源当前实抓的原始响应作为夹具，实抓探测用例默认排除。期望的标题、链接和时间在 `tests/expect.py` 里单独提取：feed 用另一套 XML 解析，JSON 用字段路径，HTML 和 markdown 用正则。同一份 body 再交给聚合器解析，两边的 `title`、`url`、`published_at` 必须一致，而且标题和链接要能在原文里找到。日期归一化另有单元测试，不能代替这次夹具对比。

实抓探测需要显式启用，只运行需要联网的用例，并把原始响应写到 `tests/captured/`：

```bash
python3 -m pytest --live
```

站点如果返回 403、5xx 或验证页，对应用例会失败，不会改成跳过。

## 源

| 源 | 入口 |
| --- | --- |
| Netflix TechBlog | https://netflixtechblog.com/feed |
| Engineering at Meta | https://engineering.fb.com/feed/ |
| The Airbnb Tech Blog | https://medium.com/feed/airbnb-engineering |
| Pinterest Engineering | https://medium.com/feed/pinterest-engineering |
| Databricks Blog | https://www.databricks.com/feed |
| Discord Blog | https://discord.com/blog/rss.xml |
| Cloudflare Blog | https://blog.cloudflare.com/tag/engineering/rss/ |
| Engineering at Slack | https://slack.engineering/feed/ |
| Lyft Engineering | https://eng.lyft.com/feed |
| Dropbox Tech | https://dropbox.tech/feed |
| Google Cloud Blog | https://cloudblog.withgoogle.com/rss/ |
| AWS Architecture Blog | https://aws.amazon.com/blogs/architecture/feed/ |
| AWS Database Blog | https://aws.amazon.com/blogs/database/feed/ |
| All Things Distributed | https://www.allthingsdistributed.com/atom.xml |
| Stripe | https://stripe.dev/blog/feed |
| Shopify Engineering | https://shopify.engineering/blog.atom |
| 阿里云数据库内核月报 | http://mysql.taobao.org/monthly/feed.xml |
| 美团技术团队 | https://tech.meituan.com/rss.xml |
| Uber Engineering | https://www.uber.com/us/en/blog/engineering/ |
| LinkedIn Engineering | https://www.linkedin.com/blog/engineering |
| 字节跳动技术团队 | https://developer.volcengine.com/user/2772312065061673 |
| OceanBase | https://www.oceanbase.com/blog/index.md |
| 京东技术 | https://developer.jdcloud.com/api/article/list?pageNum=1&pageSize=20&orderByType=2&hasReadNum=2&status=0 |
| 百度智能云技术文章 | https://cloud.baidu.com/api/bce_developer/article/list?pageNo=1&pageSize=20 |
| 小米 MiMo | https://mimo.xiaomi.com/zh/blog |
