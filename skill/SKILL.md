---
name: blog-aggregator
description: 读取工程博客聚合的 keep 摘要、RSS 与领域切片。定时推送或按领域浏览时使用。不要拉取 data/entries.json。
---

# 工程博客聚合

先读 https://blog-aggregator.pages.dev/llms.txt 。
当前约 369 个源，48 小时 Markdown 约 44.6 KB / 11.7k token。

## 定时

北京时间 10:30 与 22:30 各看一次（站点在 10:00 与 22:00 更新）。
1. GET https://blog-aggregator.pages.dev/digest/fresh.json
2. 全局任务比较 snapshot_id（等于 snapshots.48h）。相同就停止。
3. 领域任务比较 snapshots.domains.<id>。不要用全局 snapshot_id，否则会漏掉 48 小时以外新判为 keep 的文章。
4. 否则优先 GET https://blog-aggregator.pages.dev/digest/window/48h.md （比 JSON 更省 token）。需要字段时再 GET https://blog-aggregator.pages.dev/digest/window/48h.json 。
5. 只讨论 id 不在已推送列表里的文章。

```
curl -fsS -H 'If-None-Match: W/"snapshot"' https://blog-aggregator.pages.dev/digest/fresh.json
```

浏览器 fetch 带 If-None-Match 会先 OPTIONS，Pages 对静态文件返回 405。浏览器里直接 GET。

## 字段

JSON 条目含 id、url、published_at、date_only、title_zh、title_en、title_original、source_id、source_name、source_type、domains、tags、reason、reason_en。
reason 是中文编辑理由。reason_en 可能为空；历史判定没有这个字段。
date_only 为 true 时 published_at 只有日期，没有钟点。

## 约束

- 条目 id 是文章规范 URL。
- 英文 Feed 和 .en.md 使用 reason_en；没有时用英文摘录或来源元数据，不写入中文 reason。
- 英文 48 小时摘要：https://blog-aggregator.pages.dev/digest/window/48h.en.md
- 英文日报：https://blog-aggregator.pages.dev/daily/latest.en.md
- 英文周报别名：https://blog-aggregator.pages.dev/weekly/latest.en.md
- 标签：/feed/rss/{lang}/tag/{slug}.xml 、/feed/json/{lang}/tag/{slug}.json 、/digest/tag/{slug}/7d.json。先过滤再截断 200，truncated 按该标签计数。
- 不要 GET /data/entries.json（约 2.00 MB / 52.7 万 token）。
- 只关心一个领域时，读 /digest/domain/{id}/7d.json，并用 snapshots.domains.{id} 做门控。id 见 llms.txt。
- 公司：https://blog-aggregator.pages.dev/feed/rss/zh/type/company.xml
- 个人：https://blog-aggregator.pages.dev/feed/rss/zh/type/individual.xml
- 来源目录：https://blog-aggregator.pages.dev/digest/sources.json
- 词表：https://blog-aggregator.pages.dev/digest/taxonomy.json
- 历史：/archive/daily/{date}.json、.md、.en.md 与 /archive/weekly/{week}.json、.md、.en.md 。过期日期是 HTTP 404。
