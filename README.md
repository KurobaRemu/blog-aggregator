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

## 测试

```bash
python3 -m pytest
```

准确性测试会自己请求每个源，把原始响应写到 `tests/captured/`。期望的标题、链接和时间在 `tests/expect.py` 里单独提取：feed 用另一套 XML 解析，JSON 用字段路径，HTML 和 markdown 用正则。同一份 body 再交给聚合器解析，两边的 `title`、`url`、`published_at` 必须一致，而且标题和链接要能在原文里找到。日期归一化另有单元测试，不能代替这次实抓对比。

站点如果返回 403、5xx 或验证页，对应用例会失败，不会改成跳过。

准确性测试还会核对早报用的那一句。这句话在测试里单独从同一份正文或 feed 摘要抽出，必须和聚合器给出的句子一致，并且能在抓到的原文里找到。

## 工作日早报

工作日早上把新文章发到企业微信群。用的是群机器人的 Webhook，不是自建应用。

每条有来源、标题、一句原文和链接。这句话从正文或 feed 摘要里原样抽出，不经过模型改写。没有这句原文的条目不会进早报。数据库、存储、中间件和线上系统靠前，AWS Architecture、AWS Database、Google Cloud、Databricks 靠后。一次最多 8 条。只发上次成功推送之后没发过的链接；请求失败或没配置 Webhook 时，这些链接不会记成已读。没有合格新文章时不请求 Webhook，进程退出码为 0。

### 在群里添加机器人

1. 打开要收早报的企业微信群。
2. 电脑端：点右上角进入群设置，选择「群机器人」→「添加」→「新创建一个机器人」。手机端：群聊右上角 →「群机器人」→ 添加。
3. 创建后复制完整的 Webhook 地址。不要把它写进仓库、提交记录或日志。

### GitHub Secret

仓库的 Settings → Secrets and variables → Actions → New repository secret。

名字必须是 `WECOM_WEBHOOK_URL`，值是上面复制的完整 Webhook。定时任务在 `.github/workflows/wecom-digest.yml`，cron 是 `30 0 * * 1-5`，对应北京时间工作日 08:30（UTC 00:30）。GitHub 的定时触发偶尔会晚几分钟。Actions 页也可以手动跑「工作日早报」。

发送成功后，这个 workflow 会把 `state/sent-urls.json` 提交回 `main`，下次用它去重。

### 本地只生成、不发送

```bash
python3 -m blog_aggregator.digest --dry-run
```

这条命令会抓取各源，把早报 markdown 打到标准输出。它不请求 Webhook，也不改 `state/sent-urls.json`。

本机真正发送时，把 Webhook 放在环境变量里再跑，不要写进命令历史以外的文件：

```bash
WECOM_WEBHOOK_URL='完整的 webhook 地址' python3 -m blog_aggregator.digest
```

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
