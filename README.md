# 工程博客聚合 (blog-aggregator)

**简体中文** | [English](./README.en.md)

**在线站点**：[https://blog-aggregator.pages.dev/](https://blog-aggregator.pages.dev/)（[English](https://blog-aggregator.pages.dev/en/) · [订阅与 AI 接入](https://blog-aggregator.pages.dev/subscribe/) · [llms.txt](https://blog-aggregator.pages.dev/llms.txt)）

面向人类读者与 AI Agent 的高信噪比工程博客聚合站。从 369 个公司工程团队与独立工程师/研究者博客持续抓取文章，经客观 LLM 降噪与标准化标签归类后，输出双语静态阅读站、多维度 RSS/Atom/JSON Feed，以及专为 AI Agent 设计的轻量摘要与增量游标接口。

## 定位与解决的问题

高质量工程文章分散在数百家公司技术站与个人博客里，直接订阅往往会被大量营销稿、公关稿、产品发布公告、changelog、招聘宣传和浅层云厂商教程淹没。

本项目专注做好**聚合、客观降噪与结构化供给**：

- **客观降噪**：基于文章正文做 `keep` / `drop` 二元判定，过滤非技术与浅层推广内容，保留有工程细节的设计说明、架构取舍、事故复盘与实践经验。
- **统一词表**：所有保留文章收口到 **8 大领域、58 个受控标准标签**（`src/blog_aggregator/taxonomy.py`），屏蔽原始 RSS 杂乱分类。
- **双语对等**：自动补齐英文文章的中文译题（`title_zh`）与中文文章的英文译题（`title_en`），中文与英文订阅流/摘要分别提供对应语言说明，互不污染。
- **不替读者做主观排序**：站内不做精选 Top-N 或 tier 分级；个性化的优先级排序、主题筛选与学习进度匹配，交给用户自己的 AI Agent 或 RSS 客户端。

## 当前覆盖

- **369 个工程博客源**（配置于 `sources.toml`）：
  - 按来源类型：**201 个公司工程团队**（`company`）+ **168 个独立工程师与研究者**（`individual`）。
  - 按抓取方式：**356 个标准 RSS/Atom 源** + **13 个自定义解析器源**（覆盖 Uber、LinkedIn、Anthropic Engineering、Cursor、Thinking Machines Lab、Prime Intellect、Langfuse、METR、字节跳动技术团队、OceanBase、京东技术、百度智能云、小米 MiMo；其中 357 个源提供上游 RSS/Atom，12 个无上游 feed）。
- **每日两次自动更新**：每天北京时间 **10:00** 与 **22:00**（`02:00 / 14:00 UTC`）自动增量抓取、客观判定并重建站点。
- **8 大领域 · 58 个标准标签**：

| 领域 ID | 中文 | English |
| --- | --- | --- |
| `backend` | 后端与架构 | Backend & Architecture |
| `data` | 数据与存储 | Data & Storage |
| `infra` | 基础设施与云原生 | Infra & Cloud Native |
| `perf` | 可观测性与性能 | Observability & Perf |
| `ai` | AI 与机器学习 | AI & Machine Learning |
| `lang` | 编程语言与底层 | Languages & Systems |
| `frontend` | 前端与客户端 | Frontend & Mobile |
| `eng` | 工程效能与安全 | Eng & Security |

## 给 AI Agent 使用

你可以把任何支持联网或技能加载的 AI Agent（如 Cursor、OpenClaw、Claude、ChatGPT Tasks 或自定义工作流）直接指向站点入口，让 Agent 按你的技术栈、关注主题或当前学习进度筛选并推荐文章。

### 发现入口与推荐流程

- **首选索引**：`https://blog-aggregator.pages.dev/llms.txt` — 一次说明全部安全端点、去重游标、构建期体积与 token 估算。
- **Agent Skill**：`https://blog-aggregator.pages.dev/skill/SKILL.md` — 可直接加载到 Cursor / OpenClaw，内置两跳查新与去重约束。
- **Prompt 生成器**：访问 [`/subscribe/`](https://blog-aggregator.pages.dev/subscribe/)（英文 [`/en/subscribe/`](https://blog-aggregator.pages.dev/en/subscribe/)），勾选关注的领域或标签即可拼出可直接粘贴的定时推送提示词。

**推荐两跳查新（建议北京时间 10:30 / 22:30 拉取）**：

1. 先 `GET /digest/fresh.json`，对比游标：
   - 全局任务对比 `snapshot_id`（等同于 `snapshots.48h`）；
   - 日报任务对比 `snapshots.daily`；
   - 单领域任务对比 `snapshots.domains.<id>`（不要用全局 `snapshot_id`，避免漏掉 48 小时窗口外新判为 `keep` 的条目）。
2. 游标变化时再拉取对应摘要（默认优先 `.md`，比同窗口 `.json` 更省 token），按条目 `id`（文章规范 URL）做去重。

### 结构化摘要与元数据端点

所有订阅流与摘要**仅收录 `keep` 条目**。

| 路径 | 说明 |
| --- | --- |
| `/digest/fresh.json` | 新鲜度与游标（`snapshot_id`、`snapshots.{24h,48h,7d,daily,domains}` 及窗口计数） |
| `/digest/window/48h.md` · `48h.en.md` · `48h.json` | 最近 48 小时摘要（定时任务默认推荐）；另有 `24h` 与 `7d` 窗口 |
| `/digest/domain/{id}/7d.md` · `.en.md` · `.json` | 按 8 大领域切片的最近 7 天摘要 |
| `/digest/tag/{slug}/7d.md` · `.en.md` · `.json` | 按 58 个标准标签切片的最近 7 天摘要（slug 见 `taxonomy.json`） |
| `/daily/latest.md` · `.en.md` · `.json` | 北京时间当日日报别名 |
| `/weekly/latest.md` · `.en.md` · `.json` | 最近 7 天滚动窗口摘要别名（非 ISO 周） |
| `/archive/daily/{YYYY-MM-DD}.{md,en.md,json}` | 北京时间日报历史归档，保留最近 90 天 |
| `/archive/weekly/{YYYY-Www}.{md,en.md,json}` | 北京时间 ISO 周报历史归档，保留最近 26 周 |
| `/digest/feeds.json` | 机器可读的完整订阅与归档清单 |
| `/digest/sources.json` | 全部 369 个源的元数据（`kind`、`source_type`、主页、上游 RSS、来源页） |
| `/digest/taxonomy.json` | 8 大领域与 58 个标准标签的中英文词表与 slug |

> **调用注意事项**
> - 不要让 Agent 或定时任务读取 `/data/entries.json`：那是给浏览器前端用的全量位置数组（体积大、日期只保留 UTC 日、评判积压时可能含未判定条目）。
> - 在浏览器环境中用 `fetch` 请求静态资源时不要附带 `If-None-Match`（会触发 `OPTIONS` 预检，Cloudflare Pages 对静态文件返回 405）；`curl` 与 RSS 客户端的条件请求不受影响。

## 给人类读者与 RSS 客户端使用

### Web 阅读站

- **双语首页**：[`/`](https://blog-aggregator.pages.dev/)（中文）与 [`/en/`](https://blog-aggregator.pages.dev/en/)（英文），支持按 8 大领域、58 个标准标签、来源类型（公司团队 / 个人博客）与关键词实时组合筛选。
- **键盘导航**：`/` 聚焦搜索框，`j` / `k` 切换条目，`Enter` / `o` 打开原文，`Esc` 复位筛选；筛选条件实时同步到 URL 参数，并在中英文切换时保留。
- **来源目录与健康监控**：[`/sources/`](https://blog-aggregator.pages.dev/sources/) 提供「阅读目录」与「运维健康」双视图，按最近文章与抓取记录自动标注 `正常`、`低频`、`疑似停更`、`入口失效` 四态。

### RSS / Atom / JSON Feed 与 OPML

访问 [`/subscribe/`](https://blog-aggregator.pages.dev/subscribe/) 或 [`/en/subscribe/`](https://blog-aggregator.pages.dev/en/subscribe/) 可通过「按需订阅拼装器」直接生成并复制规范 URL。所有 Feed 均只收录 `keep` 条目，覆盖最近 7 天滚动窗口（全局 40–200 篇；领域、来源类型和标签先在完整 7 天全集上过滤，再各自截到最多 200 篇）。

| 维度 | 可用路径（`{lang}` 为 `zh` 或 `en`） |
| --- | --- |
| 全局流 | `/feed.xml`（中文 RSS）、`/feed/rss/{lang}.xml`、`/feed/atom/{lang}.xml`、`/feed/json/{lang}.json` |
| 来源类型 | `/feed/rss/{lang}/type/{company,individual}.xml`、`/feed/json/{lang}/type/{company,individual}.json` |
| 8 大领域 | `/feed/rss/{lang}/domain/{id}.xml`、`/feed/json/{lang}/domain/{id}.json` |
| 58 个标签 | `/feed/rss/{lang}/tag/{slug}.xml`、`/feed/json/{lang}/tag/{slug}.json` |
| 双语 Markdown | `/daily/latest.{md,en.md}`、`/weekly/latest.{md,en.md}` 及 `/archive/` 下历史归档 |

**OPML 一键导入**：

- **互斥主领域 OPML**：`/opml/curated-zh.opml`（中文）、`/opml/curated-en.opml`（英文）。包含 8 个互斥主领域 RSS，每篇文章只归入词表顺序最靠前的一个主领域，不会重复；**不要**与全局流一起导入。
- **上游原始 RSS 包**：`/opml/sources.opml`（中文分组）、`/opml/sources-en.opml`（英文分组）。仅包含有真实上游 RSS/Atom 且未失效的源，按公司团队与个人博客分组。

## 架构概览

项目采用**Python 数据管线 + Astro SSG / React Islands 静态前端**的两段式架构，无运行期后端服务：

```text
sources.toml (369 源)
  │
  ▼  collect (src/blog_aggregator/collect.py, store.py)
SQLite entries.db (entries + source_runs, 源级 excluded_categories 过滤)
  │
  ▼  judge (src/blog_aggregator/judge.py, taxonomy.py)
verdicts.jsonl (keep/drop + 58 标准标签 + title_zh/title_en + reason/reason_en)
  │
  ├─► export-site (site_export.py) ──► web/.generated/ (contract v1)
  │                                       │
  │                                       ▼  pnpm --dir web build (Astro + React Islands + Tailwind v4)
  │                                    web/dist/ (双语静态 HTML + /_astro/* + 相对路径校验)
  │                                       │
  └─► build (site.py, syndication.py) ◄───┘
        │
        ▼
      _site/ (HTML + /data/entries.json v3 + /icons/* + RSS/Atom/JSON Feed + OPML + Digests + llms.txt + _headers)
```

主要目录：

- `sources.toml`：源配置真相源（Python 3.11 标准库 `tomllib` 解析，无额外配置依赖）。
- `src/blog_aggregator/`：抓取与解析（`catalog.py`、`feed.py`、`pages.py`）、入库与状态（`collect.py`、`store.py`）、LLM 判定与词表（`judge.py`、`taxonomy.py`、`verdicts.py`）、静态站与订阅生成（`site_export.py`、`site_renderer.py`、`site.py`、`syndication.py`）、分支发布与 CLI（`publish.py`、`cli.py`）。
- `web/`：Astro 静态站点工程，包含页面路由（`src/pages/`）、React 19 交互岛屿（`FeedController`、`SourcesController`、`SubscribeStudio`）、Tailwind CSS v4 样式与相对路径检查脚本（`scripts/assert-relative.mjs`）。首页静态预渲染最新 60 篇，滚动或筛选时加载 `/data/entries.json` 分批追加 40 篇。
- `scripts/`：前端本地预览数据导出脚本（`export-preview.sh`）与自托管 32×32 PNG 图标抓取脚本（`fetch_favicons.py`）。
- `tests/`：离线单元测试及 25 个源的实抓夹具解析准确性测试。

## 本地开发

环境要求：**Python >= 3.11**、**Node >= 22**、**pnpm (`10.33.4`)**。

### 安装依赖

```bash
python3 -m pip install -e ".[dev]"   # 也可使用 uv pip install -e ".[dev]"
pnpm --dir web install --frozen-lockfile
```

### 常用 CLI 命令

安装后可使用 `blog-aggregate`（或 `python3 -m blog_aggregator`）：

```bash
# 1. 一次性抓取并输出 JSON 数组到 stdout（等价于 aggregate 子命令）
blog-aggregate --sources sources.toml --max-workers 16

# 2. 增量抓取并写入 SQLite（entries + source_runs）
blog-aggregate collect --db data/entries.db --sources sources.toml --max-workers 16

# 3. 增量 LLM 判定，逐条追加写入 verdicts.jsonl（按 url 断点续跑）
blog-aggregate judge --db data/entries.db --verdicts data/verdicts.jsonl

# 4. 完整构建静态站点（导出 contract → Astro 构建 → 生成索引、图标、Feed、摘要与 _headers）
blog-aggregate build --db data/entries.db --verdicts data/verdicts.jsonl --out _site
```

**LLM 判定参数**：`judge` 默认连接本机 OpenAI 兼容接口 `http://127.0.0.1:3425/v1`（模型 `workbuddy/hy4flash`）。接 DeepSeek 等远程服务时，通过环境变量或对应命令行参数覆盖：

```bash
export JUDGE_BASE_URL=https://api.deepseek.com
export JUDGE_MODEL=deepseek-flash
export JUDGE_API_KEY="your-api-key"
export JUDGE_DISABLE_THINKING=1
export JUDGE_MAX_TOKENS=512
export JUDGE_CONCURRENCY=8

blog-aggregate judge \
  --db data/entries.db \
  --verdicts data/verdicts.jsonl \
  --judge-limit 400 \
  --judge-max-minutes 15
```

> 判定会优先抓取原文正文（截断至 6000 字符），失败时退回 feed 标题、摘要与分类；提示词版本为 `v4`，密钥在日志与异常文本中会自动脱敏为 `[REDACTED]`。

**前端本地开发预览**：

```bash
# 从 origin/data 只读导出 web/.generated/ 与 web/public/{data,icons}
./scripts/export-preview.sh
pnpm --dir web dev
```

如果只有本地数据库，也可手动导出 contract 再启动预览：

```bash
blog-aggregate export-site \
  --db data/entries.db \
  --verdicts data/verdicts.jsonl \
  --out web/.generated \
  --preview-dir web/public
pnpm --dir web dev
```

**其他维护命令**：

- `blog-aggregate publish --repo . --data-dir data-branch --out _site --sources sources.toml`：同步 `data` 分支、抓取并构建站点（附加 `--judge` 启用判定，`--site-dir site-branch --site-branch site` 同时镜像推送 `site` 分支）。
- `blog-aggregate import-opml <SOURCE> --sources sources.toml --report reports/import.json`：探测并批量导入 OPML 源。
- `blog-aggregate eval-judge --dataset eval/judge.jsonl --out-report reports/judge-eval.md`：在带标签评测集上衡量当前判定 prompt 准确率。
- `blog-aggregate clean-tags` / `translate-titles`：分别用于存量 `verdicts.jsonl` 标签词表清洗与标题译文补齐。
- `blog-aggregate backfill-urls` / `backfill-history`：分别按 `curated.toml` 或源的 feed/sitemap/归档页回填历史文章。

### 运行测试

```bash
# Python 离线测试（默认跳过需要联网的 live 用例）
python3 -m pytest

# 实网探测测试（将实抓响应写入 tests/captured/）
python3 -m pytest --live

# 前端类型检查、单元测试与静态构建校验
pnpm --dir web check
pnpm --dir web test
pnpm --dir web build
```

## 自动化工作流与分支模型

仓库使用三分支隔离代码、数据与构建产物：

| 分支 | 用途 | 维护方式 |
| --- | --- | --- |
| `main` | 源码、`sources.toml`、`web/` 与 GitHub Actions 工作流 | 正常开发与 PR 合并 |
| `data` | 孤儿分支，持久化 `entries.db` 与 `verdicts.jsonl` | 仅由工作流/自动化写入，**不要合并回 `main`** |
| `site` | 孤儿分支，存放完整静态构建产物、`.nojekyll` 与 `_headers` | 仅由工作流镜像推送，Cloudflare Pages 监听自动发布，**不要合并回 `main`** |

GitHub Actions 工作流（`.github/workflows/`）：

- **`publish.yml`（定时发布）**：每天 `02:00`、`14:00` UTC（北京时间 10:00、22:00）自动运行，也支持手动触发并覆写 `judge_limit` / `judge_max_minutes`。在互斥组 `blog-aggregator-publish`（`cancel-in-progress: false`）内串行完成：`collect` → 提交 `entries.db` 到 `data` → 调用 DeepSeek (`deepseek-flash`，关闭思考，`max_tokens=512`，默认上限 400 条 / 15 分钟，密钥来自 secret `JUDGE_API_KEY`) 增量判定 → 提交 `verdicts.jsonl` 到 `data` → 构建 `_site` → 镜像推送 `site` 分支。单源抓取失败或判定服务告警均不会阻塞站点发布。
- **`ci.yml`（持续集成）**：在 PR 与推送 `main` 时只读运行 `pytest` 以及 `web` 的 `check`、`test`、`build`。
- **`judge-drain.yml`（积压排空）**：手动触发或推送 `judge-drain-*` tag 时，分批（每批最多 500 条 / 15 分钟，最多 40 批）排空未判定队列，并重建推送 `site` 分支。
- **`probe-sources.yml`（手动探测）**：手动触发，对所有源执行实网 HTTP 探测并统计解析结果。

**Cloudflare Pages 绑定设置**：连接仓库后将 Production branch 设为 `site`，Framework preset 选 `None`，Build command 留空，Build output directory 填 `.`。站点缓存策略由构建生成的 `_headers` 统一管理（HTML / 订阅流 / 摘要 5 分钟，`/data/entries.json` 30 分钟，`/archive/` 1 小时，`/icons/*` 7 天，`/_astro/*` 1 年 `immutable`）。

> 若在无 Actions secret 的本机运行定时判定，可参考 `deploy/com.kurobaremu.blog-aggregator.judge.plist.example` 配置 launchd；启用 GitHub Actions 判定后请停用本机任务，避免并发写入 `data` 分支。

## 添加博客源

### 方式一：编辑 `sources.toml`

标准 RSS / Atom 源直接追加一条 `[[sources]]`：

```toml
[[sources]]
id = "example-eng"
name = "Example Engineering"
kind = "feed"
url = "https://example.com/feed.xml"
link_base = "https://example.com/"
link_date = false
excluded_categories = ["Product", "Company"]
judge_backfill = false
source_type = "company"   # company 或 individual
```

- `judge_backfill`：`true` 表示该源首次入库的存量文章也会进入 LLM 判定；`false` 表示首抓存量暂不送审，之后新增的条目正常进入判定。
- `excluded_categories`：可选，命中指定原始分类的条目会标记 `filter_reason = "category:<分类>"` 并从阅读流与订阅流隐藏，不删除记录。
- 无 RSS 的网页或 JSON API 源需设置 `kind = "custom"` 与 `parser = "parse_xxx"`，并在 `src/blog_aggregator/pages.py` 实现解析函数、在 `src/blog_aggregator/catalog.py` 的 `PARSER_REGISTRY` 中注册。
- 可选为新源放置 32×32 PNG 图标至 `src/blog_aggregator/assets/icons/<id>.png`（也可使用 `scripts/fetch_favicons.py` 抓取并标准化）。

### 方式二：从 OPML 批量导入

```bash
blog-aggregate import-opml path/or/url/to/feeds.opml \
  --sources sources.toml \
  --report reports/import.json \
  --max-workers 16
```

命令会自动对 URL 标准化去重并并发探测，仅将 HTTP 200、可被 `parse_feed` 解析且至少包含 1 篇文章的源以 `kind = "feed"`、`judge_backfill = false` 追加写入 `sources.toml`。

## 贡献指南

本项目已开源，欢迎任何形式的参与。不管是新点子、功能需求，还是小改动、修错别字，都可以直接开 Issue 讨论，或者直接提 PR——拿不准怎么做也没关系，需求与方案都可以一起商量。

### 常见参与方向（不限于此）

- **推荐或补充博客源**：在 `sources.toml` 新增高质量公司团队或独立工程博客，或直接在 Issue 丢个链接推荐。
- **修复与新增解析器**：修复失效源入口，或为没有 RSS 的技术博客在 `src/blog_aggregator/pages.py` 补充自定义解析器。
- **优化前端与订阅体验**：改进 `web/` 下的双语阅读体验、筛选交互、来源目录与订阅拼装器。
- **改进 AI Agent 接入**：优化 `/llms.txt`、`/skill/SKILL.md`、结构化摘要格式或 Prompt 生成器，让各类 Agent 用起来更顺手。
- **修 Bug、补测试与完善文档**：任何让项目更稳定、更易读的改进都很欢迎。

### 提 PR 的基本步骤

1. Fork 本仓库并基于 `main` 创建新分支：
   ```bash
   git checkout -b your-branch-name
   ```
2. 完成修改后，在本地跑一遍测试与校验：
   ```bash
   python3 -m pytest
   pnpm --dir web run check && pnpm --dir web run test
   ```
   如果改动了前端页面、样式或构建脚本，建议再运行 `pnpm --dir web run build` 确认静态产物与相对路径校验通过。
3. 推送分支并向 `main` 提交 PR，简单说明改动目的即可。如果改动较大或不确定做法，可以先开个 Issue 聊聊，再动手会省力很多。
