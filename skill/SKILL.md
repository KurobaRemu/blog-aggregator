---
name: blog-aggregator
description: 读取工程博客聚合的 keep 摘要、RSS 与领域切片。定时推送或按领域浏览时使用。不要拉取 data/entries.json。
---

# 工程博客聚合

先读 https://blog-aggregator.pages.dev/llms.txt 。

## 定时

北京时间 10:30 与 22:30 各看一次（站点在 10:00 与 22:00 更新）。
1. GET https://blog-aggregator.pages.dev/digest/fresh.json
2. snapshot_id 与上次相同就停止。
3. 否则 GET https://blog-aggregator.pages.dev/digest/window/48h.json ，只讨论 id 不在已推送列表里的文章。

## 约束

- 条目 id 是文章规范 URL。
- 编辑理由是中文。英文流只是标题语言不同。
- 不要 GET /data/entries.json。
- 只关心一个领域时，读 /digest/domain/{id}/7d.json。id 见 llms.txt。
- 公司或个人用 source_type 在领域文件里过滤，或直接订 /feed/rss/zh/type/company.xml 与 individual。
