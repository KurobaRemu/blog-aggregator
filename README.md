# 后端工程博客聚合器

把仍可订阅的后端工程博客收成一份列表。有 RSS 或 Atom 的源解析 feed。没有 feed 的源按已核实入口轮询：Uber、LinkedIn、Anthropic Engineering 和 Cursor 读 HTML 列表，字节跳动技术团队读页面里的 `articleInfo`，OceanBase 读 markdown，京东云和百度智能云读官方 JSON，小米 MiMo 先从博客页取出当前的路由包再解析中文路由。

X Engineering 的列表和 RSS 都在验证页后面，订不到，这里不实现。腾讯、华为、快手不在范围内。

源配置在仓库根目录的 `sources.toml`，当前 369 个源。其中 130 个标 `judge_backfill = true`（最初 25 个、2026-12 手工追加，以及后来补进判定的源），239 个标 `false`。抓取没有条数上限，也不按日期截断。某个源第一次入库的整批是存量：写入后按发布时间进首页。`judge_backfill = true` 的源会把这批存量送去 LLM 判定；标 `false` 的源不送。13 个源没有上游 RSS/Atom（HTML 或 JSON API），来源页只给主页，不给 RSS 按钮。

## 安装

需要 Python 3.11 或更新版本。

```bash
python3 -m pip install -e ".[dev]"
```

CI 使用非可编辑安装 `python -m pip install .`。`sources.toml` 作为 data-file 装到 `sysconfig.get_path("data")/share/blog-aggregator/sources.toml`，`catalog.py` 会把它作为兜底；工作流仍显式传 `--sources sources.toml`，使用仓库根目录的版本。

## 聚合

```bash
python3 -m blog_aggregator
```

安装后也可以直接运行 `blog-aggregate`。如果这个命令不在 `PATH` 里，用上面的模块方式。

不带子命令时等价于 `blog-aggregate aggregate`，也支持 `--sources PATH` 和 `--max-workers N`。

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
blog-aggregate collect --db data/entries.db --max-workers 16
```

抓取所有源并写入 SQLite，标准输出是一行 JSON 汇总（`sources`、`ok`、`failed`、`added`、`fetched`）。单个源失败不影响其他源，失败原因写入 `source_runs`，退出码为 1。`--now` 可指定抓取时间（ISO-8601），用于测试。`--max-workers` 默认 16、范围为 1–64，抓取约 400 个源时不会无限开线程；`--sources PATH` 可切换源配置。

`entries` 以 `url` 为主键，记录 `title`、`published_at`、`source_id`、`first_seen_at` 和 `backfill`。某个源首次入库的那一批条目标 `backfill=1`，之后新增的条目为 0；已存在条目的 `first_seen_at` 与 `backfill` 不变。feed 的 `tags` / `category` 写入 `categories_json`；源级排除分类在 `sources.toml` 配置，Databricks 排除 `Product`、`Company`、`Customers`，AWS Database 排除 `Announcements`、`Thought Leadership`。命中条目仍会入库，只把 `filter_reason` 记为 `category:<分类>`，不删除；其他源不受影响。`summary` 和剩余的 `filter_reason` 留给后续判定使用。`source_runs` 记录每个源每次抓取的成功/失败、错误、抓取条数和新增条数。

不带子命令时仍输出原来的 JSON 数组。

## 源配置

`sources.toml` 使用 Python 3.11 标准库 `tomllib` 读取，不增加运行时依赖。RSS / Atom 源只需要字段配置；非 feed 源通过 `parser` 引用已注册解析器。

```toml
[[sources]]
id = "example"
name = "Example Engineering"
kind = "feed"
url = "https://example.com/feed"
link_base = "https://example.com/"
link_date = false
excluded_categories = ["Product"]
judge_backfill = true

[[sources]]
id = "custom-page"
name = "Custom Page"
kind = "custom"
url = "https://example.com/blog"
parser = "parse_oceanbase"
judge_backfill = true
```

`catalog.py` 保留 `SOURCES`、`source_by_id()`，并新增 `load_sources(path)` / `save_sources(path, sources)`。`save_sources` 使用标准 TOML basic string 转义，写回是可重复的稳定顺序。

## 导入 OPML

```bash
blog-aggregate import-opml engineering_blogs.opml \
  --sources sources.toml \
  --report reports/import.json \
  --max-workers 16
```

`SOURCE` 可以是本地路径或 `http(s)://` URL。命令读取所有带 `xmlUrl` 的 `<outline>`，按标准化 feed URL 与 `sources.toml` 及清单内部去重；标准化会去掉首尾空白和 path 末尾斜杠，并统一 scheme/host 大小写。候选源以有界并发探测，必须 HTTP 200、`parse_feed` 可解析且至少 1 条，才追加为 `kind = "feed"`、`judge_backfill = false`。

失败源不会写入配置。标准输出是一行 JSON 汇总（`total`、`passed`、`failed`、`failure_reasons`）。`--report PATH` 写完整明细；`.json` 生成 JSON，其他后缀生成 Markdown。失败原因包括 `http_status`、`timeout`、`request_error`、`parse_error`、`empty_feed`、`duplicate`。

## 静态站点

```bash
blog-aggregate build --db data/entries.db --out site
```

可选 `--verdicts data/verdicts.jsonl` 合并本机 LLM 判定；文件不存在时按没有外部判定处理。JSONL 按 `url` 匹配，每行使用 `verdict` 或 `decision`（`keep` / `drop`），并支持 `reason`、`topics`、`model`、`prompt_version`、`input_source`，以及可选的 `title_zh`、`title_en`。`--sources PATH` 可切换源配置。

输出是 Astro 静态目录，部署在 Cloudflare Pages 根路径。根路径是中文站，`en/` 是完整英文站。页面资源在 `/_astro/`（React 岛屿与 Tailwind），阅读索引是 `data/entries.json`。站内链接使用 Pages 的无 `.html` 地址（目录带尾斜杠）。`404.html` 让缺失路径返回 HTTP 404，而不是首页。

- `index.html` 与 `en/index.html`：静态优先预渲染最新 60 篇可见文章（按日期分组，排除 `filter_reason IS NOT NULL` 与 LLM `drop`），桌面端为 236px  sticky 侧栏（8 大领域折叠手风琴 + 58 个标准标签）+ 740px 阅读流；移动端（`< 960px`）为双行吸顶导航、单行 8 领域快选条与底部滑出标签抽屉。滚动到底自动经 `IntersectionObserver` 每批追加 40 篇（附回退按钮与 `<noscript>` 提示），支持 `/` 聚焦搜索、`j`/`k`/`Enter`/`o` 键盘导航、`Esc` 复位，以及 `?q=&domain=&tag=&source=` URL 同步与语言切换参数保留。
- 阅读视图严格降噪：全站读者视图只展示 58 个受控标准标签，不展示 1,449 个原始 RSS `categories`，也不暴露「存量」「未判定」「LLM drop」等内部运维词。
- 标题展示：中文站里，英文原题用中文译题做主链接，并在下方附英文原题小字；原题本身是中文或尚无译文时只显示原题。英文站直接显示英文原题；中文原题显示 `title_en`，没有则回退原题。
- `data/entries.json`：`version` 为 3，全站共享一份紧凑双语 JSON 索引（`/` 走 `./data/entries.json`，`/en/` 走 `../data/entries.json`），顶层包含 `version`、`generated_at`、`sources`、`domains`、`tags`、`entries`，只含 58 个标准标签与可见条目，不含原始分类。
- `browse.html` 与 `en/browse.html`：轻量兼容跳转页，将既有 `?q=...&tag=...&source=...` 书签链接转发到同语言首页 `/` 或 `/en/`。
- `sources/index.html` 与 `en/sources/index.html`：顶部内联搜索 + 分段切换「阅读目录」（默认，响应式来源卡片展示域名、最新日期、最新译题与 Top 3 标准标签）与「运维健康」（桌面表格 / `< 768px` 堆叠状态卡，展示四态新鲜度、近 90 天统计、最近成功与最近错误）。
- `sources/<source_id>.html` 与 `en/sources/<source_id>.html`：简洁来源页头（主页 / RSS 链接、域名、可见篇数与最新日期）+ 细线分隔的文章列表；分类过滤与 LLM `drop` 条目以及抓取诊断信息折叠在页底低对比度 `<details>` 中。
- `/_astro/*`：Astro 构建出的样式与岛屿脚本。阅读流仍只用 `textContent` 写进 DOM，外链校验 `^https?://`。
- `_headers`：Cloudflare Pages 缓存规则。HTML 为 5 分钟，`data/entries.json` 为 30 分钟，带哈希的 JS/CSS 为一年且 `immutable`，`icons/*` 为 7 天。订阅流、`llms.txt` 和 digest 与 HTML 同为 5 分钟；`/archive/` 下的日期归档为 1 小时。路径互不重叠，避免同一 URL 带上多条 `Cache-Control`。不在这里写 `Access-Control-Allow-Origin`。Publish 把构建目录原样镜像到 `site` 分支，这个文件会一起发布。
- 订阅与 AI 摘要：只收录 keep。`/feed.xml` 与 `/feed/rss/zh.xml` 是中文 RSS，`/feed/rss/en.xml` 是英文标题与英文说明。另有 Atom 与 JSON Feed。领域、来源类型和 58 个标准标签先在完整 7 天窗口里过滤，再各自截到 200 篇。`/llms.txt`、`/skill/SKILL.md`、`/digest/fresh.json`（含 `snapshots.48h` 与 `snapshots.domains`）和 `/digest/window/48h.md` 给定时任务；英文对应 `48h.en.md`、`/daily/latest.en.md`、`/weekly/latest.en.md`。`/opml/curated-zh.opml` 与 `/opml/curated-en.opml` 只含 8 个互斥主领域 RSS，每篇文章只出现一次。`/opml/sources.opml` 与 `/opml/sources-en.opml` 只含上游 RSS/Atom。源数量、`entries.json` 体积和 48 小时摘要的 token 估算在构建时写入 `llms.txt` 与订阅页。日报归档 90 天，周报归档 26 周，中英文 Markdown 都有。绝对地址默认 `https://blog-aggregator.pages.dev`，可用 `--site-origin` 或 `SITE_ORIGIN` 覆盖。订阅页在 `/subscribe/` 与 `/en/subscribe/`。页面 `<head>` 声明 RSS、Atom 和 JSON Feed。

导航使用相对的干净地址（`./sources/`、`../subscribe/`、`./en/`）。`/_astro/` 资源按 HTML 文件深度改成相对路径。构建时会清除输出目录和 `en/` 下残留的 `tags/` 与 `categories/`。

每个源显示最近一篇距今天数、近 90 天篇数和平均发文间隔，状态规则：

- `入口失效`：最近 3 次抓取都失败，或最近一次成功抓取返回 0 条。
- `疑似停更`：至少 60 天无新文，且距今天数超过平均发文间隔的 3 倍。
- `低频`：未失效且未疑似停更，但近 90 天 0 篇、平均间隔至少 30 天，或只有单篇且已至少 45 天。
- `正常`：其他情况；尚无抓取记录和条目时也显示正常。

LLM 判定队列通过 `Store.judge_candidates(sources)` 排除分类过滤、已判定和 `judge_backfill=false` 源的首抓存量。新源之后抓到的新条目仍会正常进入判定。

## LLM 判定

`judge` 默认仍走本机 magpie 的 OpenAI 兼容接口 `http://127.0.0.1:3425/v1`，模型 `workbuddy/hy4flash`。命令行参数优先于环境变量；都没设置时不会改这组默认值，也不会发送 `Authorization`、`max_tokens` 或 `thinking`。需要改用 DeepSeek 等远程接口时，设置 `JUDGE_BASE_URL`、`JUDGE_MODEL`、`JUDGE_API_KEY`，以及按服务需要设置 `JUDGE_DISABLE_THINKING=1` 和 `JUDGE_MAX_TOKENS`（例如 512）。对应的命令行是 `--base-url`、`--model`、`--api-key`、`--disable-thinking` / `--no-disable-thinking`、`--max-tokens`、`--concurrency`（`JUDGE_CONCURRENCY`）。密钥只放在环境变量或 GitHub Actions secret `JUDGE_API_KEY` 里，异常文本和日志会把密钥抹成 `[REDACTED]`。

`deepseek-flash` 默认会思考。Publish 使用的配置会带上 `thinking: {"type": "disabled"}`，让 512 个生成 token 留给判定 JSON。本机 magpie 不传这个字段。

每条先抓原文正文；抓取、HTTP 或解码失败时退回标题、摘要和分类，并在结果中记 `input_source=feed`。正文最多送入 6000 字符。提示词版本是 `v4`：`topics` 必须从 `taxonomy.py` 的 58 个标准标签里原样选择，别名会归一，全不在词表内则整条重试。非中文原题同时给 `title_zh`，中文原题给 `title_en`；可选 `reason_en` 是一句英文编辑说明。译文或英文说明为空、过长或语言不对时丢掉该字段，保留判定。判定写在 `verdicts.jsonl`，不进 SQLite。续判按 `url`，不因提示词版本变化重判已有记录。英文 Feed 和 `.en.md` 优先用 `reason_en`；历史记录没有该字段时，使用清洗后的非中文原文摘录，否则用来源、领域和标签组成英文说明，不把中文 `reason` 写入英文正文。

本地文件模式：

```bash
blog-aggregate judge \
  --db data/entries.db \
  --verdicts data/verdicts.jsonl
```

`data` 分支模式用于每日任务，先检出已有 `data` 分支，再判定并回写：

```bash
blog-aggregate judge \
  --repo . \
  --data-dir data-branch \
  --sources sources.toml \
  --concurrency 4 \
  --push
```

`--push` 只在有新判定时提交，且只提交 `verdicts.jsonl`，随后沿用发布流程的推送失败 rebase 重试。远端 `data` 分支或其中的 `entries.db` 不存在时会报错退出，不会创建空分支或推送。

可用参数还有 `--model`、`--base-url`、`--api-key`、`--max-tokens`、`--disable-thinking`、`--concurrency`、`--judge-limit`、`--judge-max-minutes`、`--remote`、`--branch`。`judge` 与 `publish --judge` 都不传这两个上限时一次判完当前队列。传入后按发布时间从新到旧取前 N 条，或在时间预算到达后停止派发；在途请求会跑完，成功结果照常写入。每条成功结果立即追加并 flush 到 JSONL：

```json
{"url":"https://example.com/post","verdict":"keep","reason":"一句中文理由","reason_en":"optional English note","topics":["数据库","PostgreSQL"],"title_zh":"可选的中文译题","model":"workbuddy/hy4flash","prompt_version":"v4","input_source":"article","judged_at":"2026-12-06T00:00:00Z"}
```

JSONL 按 `url` 增量续跑：已写入的条目不会再判；单条调用或 JSON 解析失败只计入错误、不写行，下次重试。HTTP 429 会按 `Retry-After` 退避，没有这个头时按指数退避，单次等待不超过 30 秒；重试仍失败则跳过该条。401 或 402 立即中止整批。连接失败、5xx，或连续 3 次不可用时，单独的 `judge` 命令以退出码 2 结束，不提交、不推送。`publish` 里的判定不会因此失败，见下面的定时发布。`drop` 的条目保留在库中，只在站点中折叠展示。

## 标签词表与存量清洗

标准标签与别名的唯一真相源是 `src/blog_aggregator/taxonomy.py`（8 组、58 个标签）。`normalize_topics()` 按空白折叠、大小写和别名归并，丢弃词表外标签，保序去重，默认最多 3 个。`judge` 与 `build` 都走这条路径。`TAG_LABELS_EN` 给每个标准标签一个英文展示名；URL 和 `topics` 仍写规范 key。`tag_label()` 按语言取展示名，`resolve_tag_query()` 把规范 key、中文名或英文名还原成 key。

存量 `verdicts.jsonl` 用一次性命令清洗：先按词表和别名确定性归并，未命中的旧标签按每批 80–100 个并发请求本机 magpie 映射到标准标签或 `null`，映射值再经词表校验。只改每行的 `topics`。清洗后 `topics` 变空的 `keep` 会结合 `entries.db` 的标题、摘要和原理由补打 1–3 个标准标签。magpie 不可达时命令以退出码 2 结束，不改写文件。

```bash
blog-aggregate clean-tags \
  --verdicts data-branch/verdicts.jsonl \
  --db data-branch/entries.db \
  --mapping data-branch/tag-mapping.json
```

完整映射表默认写到 `verdicts.jsonl` 旁的 `tag-mapping.json`。`--concurrency` 默认 4，`--batch-size` 必须在 80–100。该命令不推送。

## 标题译文

`translate-titles` 给已有 `keep` 补标题，不改判定。原题不含汉字时补 `title_zh`，含汉字时补 `title_en`。已经有非空译文的条目会跳过，所以可以中断后续跑。

```bash
blog-aggregate translate-titles \
  --verdicts data-branch/verdicts.jsonl \
  --db data-branch/entries.db
```

默认模型 `workbuddy/hy4flash`，`--concurrency` 默认 8，`--batch-size` 默认 16。回写只新增或更新 `title_zh` / `title_en`，行数、顺序和既有判定字段保持不变。magpie 不可达时退出码 2，不改文件。该命令不推送。

## 判定评测

评测集是带标签的 JSONL，每行包含 `url`、`title`、`source`、`categories`、`summary` 和 `label`（`keep` / `drop`）：

```bash
blog-aggregate eval-judge \
  --dataset eval/judge.jsonl \
  --model workbuddy/hy4flash \
  --concurrency 4 \
  --out-report reports/judge-eval.md
```

默认只使用 feed 元数据，方便离线、可重复比较；加 `--fetch-article` 会额外抓原文。命令输出总体准确率、keep / drop 的准确率、精确率、召回率，以及每个不一致条目的预期、预测、理由和 URL。`--limit N` 可先跑子集；`--out-report` 为 `.json` 时写 JSON，其他后缀写 Markdown。

## launchd 每日判定

`deploy/com.kurobaremu.blog-aggregator.judge.plist.example` 是每日 03:15 调用 `judge --push` 的模板。定时发布改到 GitHub Actions 里的 DeepSeek 判定之后，本机这条任务会和 Publish 同时写 `data` 分支。Actions 判定确认可用后，停用已加载的任务：

```bash
launchctl bootout gui/"$(id -u)" \
  ~/Library/LaunchAgents/com.kurobaremu.blog-aggregator.judge.plist
```

模板本身仍可供没有 Actions secret 的本机使用。使用时替换 `YOUR_USER` 和仓库路径，并确保 `~/Library/Logs`、`data-branch` 的父目录存在；模板依赖绝对路径的 `blog-aggregate`。安装 launchd 任务属于单独的系统变更，需要手动确认后执行：

```bash
cp deploy/com.kurobaremu.blog-aggregator.judge.plist.example \
  ~/Library/LaunchAgents/com.kurobaremu.blog-aggregator.judge.plist
launchctl bootstrap gui/"$(id -u)" \
  ~/Library/LaunchAgents/com.kurobaremu.blog-aggregator.judge.plist
```

## 定时发布到 Cloudflare Pages

仓库是私有仓库，免费版 GitHub Pages 不支持，因此静态站点发布到 Cloudflare Pages。`.github/workflows/publish.yml` 每天 02:00、14:00 UTC（北京时间 10:00、22:00）运行，也可在 Actions 页手动触发。并发组 `blog-aggregator-publish` 固定为排队等待（`cancel-in-progress: false`），不会中断正在推送分支的运行。

发布流程在同一个 `build` job、同一个并发组 `blog-aggregator-publish` 里完成，不会另开一个写 `data` 分支的 job：

1. 检出 `main`，`pip install .` 安装包，并用仓库根目录的 `sources.toml` 抓取。
2. `blog-aggregate publish --judge` 把 `data` 分支检出到独立 worktree `data-branch/`。远端没有 `data` 时创建孤儿分支；分支保存 `entries.db` 和 `verdicts.jsonl`。
3. 增量 collect 后，`entries.db` 有变化才提交并推回 `data`。单源失败等价于 `collect` 退出码 1，只写入 job summary，不中断提交和发布；配置或参数错误等价于退出码 2，才会失败。
4. 用同一份 worktree 里刚更新的 `entries.db` 做增量判定，把新抓到的文章写成带 58 个标准标签和中英标题的 `verdicts.jsonl` 行，有变化再单独提交并推回 `data`。模型是 `deepseek-flash`，`JUDGE_BASE_URL=https://api.deepseek.com`，思考关闭，`max_tokens=512`，并发 8。单轮默认 `--judge-limit 400`、`--judge-max-minutes 15`，按发布时间从新到旧截取；到点或到条数后停止派发，在途请求收尾，然后照常提交 `verdicts.jsonl` 并构建站点。手动触发可以覆写这两个输入。密钥来自 Actions secret `JUDGE_API_KEY`。
5. 密钥未配置、余额不足（HTTP 402）、鉴权失败（HTTP 401）、限流重试后仍失败，或其他判定异常时，已经写入的判定行保留并尽量提交；命令继续用现有 `verdicts.jsonl` 构建和发布站点。未判定文章仍显示「未判定」。job summary 和 Actions 日志里会有 `判定告警`。
6. 用同一份数据库和判定文件构建 `_site`。
7. 把 `site` 分支检出到 `site-branch/`；远端没有时创建孤儿分支。先清空旧的受控/未受控文件，再把 `_site/` 完整镜像过去并补 `.nojekyll`，有变化才提交并推回 `site`。worktree 标记 `.blog-aggregator-data-worktree` 不会进入 `data` 或 `site` 分支。

首次运行时每个源都是首抓存量（`backfill=1`），首页按发布时间线展示这些条目，新抓到的条目也并入同一列表；`sources/` 页按源分组展示并附「存量」标记。先在 Actions 手动运行一次 workflow，确认 `data` 和 `site` 分支已创建，再到 Cloudflare 控制台的 Workers & Pages → Create → Pages → Connect to Git 选择本仓库：

- Production branch：`site`
- Framework preset：None
- Build command：留空
- Build output directory：`.`（或 `/`）

之后每次推送 `site` 分支都会触发 Cloudflare Pages 发布。`data` 和 `site` 分支只由发布流程与判定任务写入，不要合并回 `main`。

本地只构建、不推送 `site` 分支：

```bash
blog-aggregate publish \
  --repo . \
  --data-dir data-branch \
  --out _site \
  --sources sources.toml \
  --summary /tmp/publish-summary.md
```

加上 `--site-dir site-branch --site-branch site` 会同时推送 `site` 分支。不带 `--judge`、也没有 `JUDGE_API_KEY` 时，本地发布不调用模型。加上 `--judge` 后，判定发生在 `entries.db` 提交之后、站点构建之前；本机 magpie 不可用时只告警，站点仍然生成。

## 测试

```bash
PYTHONPATH=src:tests .venv/bin/python -m pytest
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
