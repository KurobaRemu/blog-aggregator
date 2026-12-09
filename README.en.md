# Engineering Blogs Aggregator (blog-aggregator)

[简体中文](./README.md) | **English**

**Live Site**: [https://blog-aggregator.pages.dev/en/](https://blog-aggregator.pages.dev/en/) ([中文](https://blog-aggregator.pages.dev/) · [Subscribe & AI](https://blog-aggregator.pages.dev/en/subscribe/) · [llms.txt](https://blog-aggregator.pages.dev/llms.txt))

A high-signal engineering blog aggregator built for both human readers and AI Agents. It continuously collects articles from 369 company engineering blogs and independent engineers/researchers, applies objective LLM-based noise reduction and canonical tagging, and publishes a bilingual static reading site, multi-dimensional RSS/Atom/JSON feeds, and lightweight digests with incremental cursors tailored for AI Agents.

## Positioning & Problem Solved

Great engineering writing is scattered across hundreds of company engineering sites and independent blogs. Subscribing to raw upstream feeds often floods readers with marketing posts, PR announcements, changelogs, recruiting pitches, and shallow vendor tutorials.

This project focuses strictly on **aggregation, objective noise reduction, and structured syndication**:

- **Objective noise reduction**: Evaluates articles from their full text with a binary `keep` / `drop` verdict, filtering out non-technical and promotional fluff while preserving deep design write-ups, architecture trade-offs, incident postmortems, and hands-on engineering lessons.
- **Controlled taxonomy**: Normalizes every kept article into **8 domains and 58 canonical tags** (`src/blog_aggregator/taxonomy.py`), hiding noisy upstream RSS categories.
- **Bilingual parity**: Automatically generates Chinese titles (`title_zh`) for English posts and English titles (`title_en`) for Chinese posts, with language-matched notes in English and Chinese feeds/digests so the two languages never bleed into each other.
- **No subjective editorial ranking**: There is no Top-N list or tier ranking on the site. Personalized prioritization, topic filtering, and learning-path matching are left to you—or your AI Agent and RSS reader.

## Current Coverage

- **369 engineering blog sources** (configured in `sources.toml`):
  - By source type: **201 company engineering teams** (`company`) + **168 independent engineers & researchers** (`individual`).
  - By ingestion method: **356 standard RSS/Atom feeds** + **13 custom-parser sources** (Uber, LinkedIn, Anthropic Engineering, Cursor, Thinking Machines Lab, Prime Intellect, Langfuse, METR, ByteDance Tech, OceanBase, JD Cloud Tech, Baidu AI Cloud, and Xiaomi MiMo; 357 sources expose an upstream RSS/Atom feed and 12 have no upstream feed).
- **Twice-daily automated updates**: Incrementally collects, judges, and rebuilds the site every day at **10:00 and 22:00 UTC+8** (`02:00 / 14:00 UTC`, `Asia/Shanghai`).
- **8 domains · 58 canonical tags**:

| Domain ID | English | 中文 |
| --- | --- | --- |
| `backend` | Backend & Architecture | 后端与架构 |
| `data` | Data & Storage | 数据与存储 |
| `infra` | Infra & Cloud Native | 基础设施与云原生 |
| `perf` | Observability & Perf | 可观测性与性能 |
| `ai` | AI & Machine Learning | AI 与机器学习 |
| `lang` | Languages & Systems | 编程语言与底层 |
| `frontend` | Frontend & Mobile | 前端与客户端 |
| `eng` | Eng & Security | 工程效能与安全 |

## For AI Agents

Point any web-enabled or skill-capable AI Agent (such as Cursor, OpenClaw, Claude, ChatGPT Tasks, or a custom workflow) at the site endpoints so it can filter, rank, and summarize new articles around your stack, interests, or current study goals.

### Discovery & Recommended Polling Flow

- **Primary index**: `https://blog-aggregator.pages.dev/llms.txt` — lists all safe endpoints, deduplication cursors, build-time payload sizes, and token estimates in one place.
- **Agent Skill**: `https://blog-aggregator.pages.dev/skill/SKILL.md` — drop-in skill for Cursor / OpenClaw with built-in two-hop freshness checks and deduplication rules.
- **Prompt Builder**: Visit [`/en/subscribe/`](https://blog-aggregator.pages.dev/en/subscribe/) (Chinese: [`/subscribe/`](https://blog-aggregator.pages.dev/subscribe/)), select your domains or tags, and copy a ready-to-paste scheduled briefing prompt.

**Recommended two-hop polling (suggested poll times: 10:30 / 22:30 UTC+8, i.e., `02:30 / 14:30 UTC`)**:

1. `GET /digest/fresh.json` and check the relevant cursor:
   - Global jobs: compare `snapshot_id` (equivalent to `snapshots.48h`);
   - Daily jobs: compare `snapshots.daily`;
   - Domain-specific jobs: compare `snapshots.domains.<id>` (do not use the global `snapshot_id`, or you may miss newly judged `keep` posts published outside the 48-hour window).
2. Only when the cursor changes, fetch the corresponding digest (prefer `.en.md` / `.md` over `.json` to save tokens) and deduplicate by item `id` (the canonical article URL).

### Structured Digests & Metadata Endpoints

All feeds and digests include **`keep` posts only**.

| Path | Description |
| --- | --- |
| `/digest/fresh.json` | Freshness & cursors (`snapshot_id`, `snapshots.{24h,48h,7d,daily,domains}`, and window counts) |
| `/digest/window/48h.en.md` · `48h.md` · `48h.json` | Last 48 hours digest (default for scheduled jobs); `24h` and `7d` windows are also available |
| `/digest/domain/{id}/7d.en.md` · `.md` · `.json` | Rolling 7-day digest sliced by the 8 domains |
| `/digest/tag/{slug}/7d.en.md` · `.md` · `.json` | Rolling 7-day digest sliced by the 58 canonical tags (see `taxonomy.json` for slugs) |
| `/daily/latest.en.md` · `.md` · `.json` | Current `Asia/Shanghai` (UTC+8) calendar day digest alias |
| `/weekly/latest.en.md` · `.md` · `.json` | Rolling 7-day digest alias (not an ISO week) |
| `/archive/daily/{YYYY-MM-DD}.{en.md,md,json}` | Daily archive partitioned by `Asia/Shanghai` date, retained for 90 days |
| `/archive/weekly/{YYYY-Www}.{en.md,md,json}` | Weekly archive partitioned by `Asia/Shanghai` ISO week, retained for 26 weeks |
| `/digest/feeds.json` | Machine-readable manifest of all feed, digest, and archive URLs |
| `/digest/sources.json` | Metadata for all 369 sources (`kind`, `source_type`, homepage, upstream RSS, source page) |
| `/digest/taxonomy.json` | Bilingual glossary and slugs for all 8 domains and 58 canonical tags |

> **Integration Notes**
> - Do not point agents or cron jobs at `/data/entries.json`: it is a browser-only full positional index (large payload, dates truncated to UTC days, and may contain unjudged entries during judging backlogs).
> - Avoid sending `If-None-Match` in browser `fetch` requests (it triggers an `OPTIONS` preflight, which Cloudflare Pages rejects with HTTP 405 on static assets). Conditional requests from `curl` and RSS clients work as expected.

## For Human Readers & RSS Clients

### Web Reader

- **Bilingual homepage**: [`/en/`](https://blog-aggregator.pages.dev/en/) (English) and [`/`](https://blog-aggregator.pages.dev/) (Chinese), supporting real-time combined filtering across 8 domains, 58 canonical tags, source type (Teams / Indie), and keyword search.
- **Keyboard navigation**: `/` focuses search, `j` / `k` moves between posts, `Enter` / `o` opens the original article, and `Esc` resets filters. Active filters stay synced to URL query parameters and are preserved when switching languages.
- **Sources directory & health monitor**: [`/en/sources/`](https://blog-aggregator.pages.dev/en/sources/) (Chinese: [`/sources/`](https://blog-aggregator.pages.dev/sources/)) offers both **Directory** and **Feed Health** views, automatically labeling sources as `Active`, `Infrequent`, `Likely inactive`, or `Feed down` based on recent posts and fetch history.

### RSS / Atom / JSON Feed & OPML

Visit [`/en/subscribe/`](https://blog-aggregator.pages.dev/en/subscribe/) (Chinese: [`/subscribe/`](https://blog-aggregator.pages.dev/subscribe/)) to assemble and copy canonical URLs with the **Custom Feed Builder**. Every feed contains `keep` entries only over a rolling 7-day window (40–200 items globally; domain, source-type, and tag feeds filter across the full 7-day set before capping at 200 items each).

| Dimension | Available Paths (`{lang}` is `en` or `zh`) |
| --- | --- |
| Global feeds | `/feed/rss/{lang}.xml`, `/feed/atom/{lang}.xml`, `/feed/json/{lang}.json` (plus `/feed.xml` as a Chinese RSS alias) |
| Source types | `/feed/rss/{lang}/type/{company,individual}.xml`, `/feed/json/{lang}/type/{company,individual}.json` |
| 8 domains | `/feed/rss/{lang}/domain/{id}.xml`, `/feed/json/{lang}/domain/{id}.json` |
| 58 tags | `/feed/rss/{lang}/tag/{slug}.xml`, `/feed/json/{lang}/tag/{slug}.json` |
| Bilingual Markdown | `/daily/latest.{en.md,md}`, `/weekly/latest.{en.md,md}`, and dated archives under `/archive/` |

**One-click OPML imports**:

- **Curated primary-domain OPML**: `/opml/curated-en.opml` (English), `/opml/curated-zh.opml` (Chinese). Bundles 8 mutually exclusive primary-domain RSS feeds where each article appears once (assigned to its earliest domain in taxonomy order). **Do not** import alongside global feeds.
- **Upstream raw RSS bundle**: `/opml/sources-en.opml` (English groups: Company teams / Personal blogs), `/opml/sources.opml` (Chinese groups). Contains only active sources with genuine upstream RSS/Atom feeds.

## Architecture Overview

The project uses a two-stage **Python data pipeline + Astro SSG / React Islands static frontend** architecture with no runtime backend:

```text
sources.toml (369 sources)
  │
  ▼  collect (src/blog_aggregator/collect.py, store.py)
SQLite entries.db (entries + source_runs, source-level excluded_categories filtering)
  │
  ▼  judge (src/blog_aggregator/judge.py, taxonomy.py)
verdicts.jsonl (keep/drop + 58 canonical tags + title_zh/title_en + reason/reason_en)
  │
  ├─► export-site (site_export.py) ──► web/.generated/ (contract v1)
  │                                       │
  │                                       ▼  pnpm --dir web build (Astro + React Islands + Tailwind v4)
  │                                    web/dist/ (bilingual static HTML + /_astro/* + relative-path check)
  │                                       │
  └─► build (site.py, syndication.py) ◄───┘
        │
        ▼
      _site/ (HTML + /data/entries.json v3 + /icons/* + RSS/Atom/JSON Feeds + OPML + Digests + llms.txt + _headers)
```

Key paths:

- `sources.toml`: Single source of truth for blog sources (parsed via Python 3.11 stdlib `tomllib`, zero extra config dependencies).
- `src/blog_aggregator/`: Fetching & parsing (`catalog.py`, `feed.py`, `pages.py`), storage & state (`collect.py`, `store.py`), LLM judging & taxonomy (`judge.py`, `taxonomy.py`, `verdicts.py`), static site & syndication generation (`site_export.py`, `site_renderer.py`, `site.py`, `syndication.py`), branch publishing & CLI (`publish.py`, `cli.py`).
- `web/`: Astro static site project with routes (`src/pages/`), React 19 islands (`FeedController`, `SourcesController`, `SubscribeStudio`), Tailwind CSS v4 styles, and a relative-path assertion script (`scripts/assert-relative.mjs`). The homepage statically pre-renders the latest 60 posts and loads `/data/entries.json` in batches of 40 on scroll or filter.
- `scripts/`: Local preview data exporter (`export-preview.sh`) and self-hosted 32×32 PNG favicon fetcher (`fetch_favicons.py`).
- `tests/`: Offline unit tests plus fixture-based parsing accuracy tests captured from 25 real sources.

## Local Development

Requirements: **Python >= 3.11**, **Node >= 22**, **pnpm (`10.33.4`)**.

### Install Dependencies

```bash
python3 -m pip install -e ".[dev]"   # or: uv pip install -e ".[dev]"
pnpm --dir web install --frozen-lockfile
```

### Common CLI Commands

Once installed, invoke `blog-aggregate` (or `python3 -m blog_aggregator`):

```bash
# 1. One-shot fetch and print a JSON array to stdout (equivalent to `aggregate`)
blog-aggregate --sources sources.toml --max-workers 16

# 2. Incremental collection into SQLite (entries + source_runs)
blog-aggregate collect --db data/entries.db --sources sources.toml --max-workers 16

# 3. Incremental LLM judging, appending line-by-line to verdicts.jsonl (resumable by url)
blog-aggregate judge --db data/entries.db --verdicts data/verdicts.jsonl

# 4. Full static site build (export contract → Astro build → index, icons, feeds, digests & _headers)
blog-aggregate build --db data/entries.db --verdicts data/verdicts.jsonl --out _site
```

**LLM judging configuration**: By default, `judge` connects to a local OpenAI-compatible endpoint at `http://127.0.0.1:3425/v1` (`workbuddy/hy4flash`). To use a remote provider such as DeepSeek, override via environment variables or matching CLI flags:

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

> Judging fetches full article text first (truncated to 6,000 characters) and falls back to feed title, summary, and categories on fetch/parse failures. Prompt version is `v4`, and API keys are automatically scrubbed as `[REDACTED]` in logs and exception messages.

**Local frontend dev preview**:

```bash
# Read-only export of web/.generated/ and web/public/{data,icons} from origin/data
./scripts/export-preview.sh
pnpm --dir web dev
```

If you only have a local database, export the contract manually before starting the dev server:

```bash
blog-aggregate export-site \
  --db data/entries.db \
  --verdicts data/verdicts.jsonl \
  --out web/.generated \
  --preview-dir web/public
pnpm --dir web dev
```

**Other maintenance commands**:

- `blog-aggregate publish --repo . --data-dir data-branch --out _site --sources sources.toml`: Syncs the `data` branch, collects, and builds the site (add `--judge` to run judging, and `--site-dir site-branch --site-branch site` to mirror-push the `site` branch).
- `blog-aggregate import-opml <SOURCE> --sources sources.toml --report reports/import.json`: Probes and bulk-imports feeds from an OPML file or URL.
- `blog-aggregate eval-judge --dataset eval/judge.jsonl --out-report reports/judge-eval.md`: Evaluates current judge prompt accuracy against a labeled dataset.
- `blog-aggregate clean-tags` / `translate-titles`: Normalizes legacy `verdicts.jsonl` tags against the canonical taxonomy or backfills missing title translations.
- `blog-aggregate backfill-urls` / `backfill-history`: Backfills historical posts from `curated.toml` or upstream feeds/sitemaps/archive pages.

### Running Tests

```bash
# Offline Python tests (skips live network probes by default)
python3 -m pytest

# Live network probe tests (writes raw responses to tests/captured/)
python3 -m pytest --live

# Frontend typecheck, unit tests, and static build verification
pnpm --dir web check
pnpm --dir web test
pnpm --dir web build
```

## Automation Workflows & Branch Model

The repository isolates source code, persisted data, and static build artifacts across three branches:

| Branch | Purpose | Maintenance |
| --- | --- | --- |
| `main` | Source code, `sources.toml`, `web/`, and GitHub Actions workflows | Normal development & PR merges |
| `data` | Orphan branch persisting `entries.db` and `verdicts.jsonl` | Written only by workflows/automation; **do not merge into `main`** |
| `site` | Orphan branch holding the full static build output, `.nojekyll`, and `_headers` | Mirror-pushed by workflows and deployed via Cloudflare Pages; **do not merge into `main`** |

GitHub Actions workflows (`.github/workflows/`):

- **`publish.yml` (Scheduled publish)**: Runs daily at `02:00` and `14:00` UTC (`10:00` and `22:00` UTC+8) and supports manual dispatch with `judge_limit` / `judge_max_minutes` overrides. Inside the serialized concurrency group `blog-aggregator-publish` (`cancel-in-progress: false`), it runs: `collect` → commit `entries.db` to `data` → incremental judging via DeepSeek (`deepseek-flash`, thinking disabled, `max_tokens=512`, default cap 400 items / 15 min, key from secret `JUDGE_API_KEY`) → commit `verdicts.jsonl` to `data` → build `_site` → mirror-push `site`. Individual source fetch errors or judging warnings never block site publication.
- **`ci.yml` (Continuous integration)**: Runs read-only `pytest` along with `web` `check`, `test`, and `build` on PRs and pushes to `main`.
- **`judge-drain.yml` (Backlog drainer)**: Triggered manually or on `judge-drain-*` tags to drain the unjudged queue in batches (up to 500 items / 15 min per batch, up to 40 batches), then rebuilds and pushes `site`.
- **`probe-sources.yml` (Manual probe)**: Manually probes every configured source over live HTTP and summarizes parsing results.

**Cloudflare Pages setup**: Connect the repository with Production branch set to `site`, Framework preset `None`, Build command left blank, and Build output directory set to `.`. Cache lifetimes are managed by the generated `_headers` file (5 min for HTML, feeds, and digests; 30 min for `/data/entries.json`; 1 hour for `/archive/`; 7 days for `/icons/*`; 1 year `immutable` for `/_astro/*`).

> For local scheduled judging without GitHub Actions secrets, see `deploy/com.kurobaremu.blog-aggregator.judge.plist.example` for a macOS `launchd` template. Disable the local job once GitHub Actions judging is active to avoid concurrent writes to `data`.

## Adding Blog Sources

### Option 1: Edit `sources.toml`

Append a `[[sources]]` entry for any standard RSS or Atom feed:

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
source_type = "company"   # company or individual
```

- `judge_backfill`: Set `true` to send the source's initial backlog to LLM judging; `false` skips initial backlog judging while still judging all newly discovered posts going forward.
- `excluded_categories`: Optional. Entries matching any listed raw category are tagged `filter_reason = "category:<name>"` and hidden from reader views and feeds without deleting the row.
- Non-RSS HTML or JSON API sources use `kind = "custom"` and `parser = "parse_xxx"`, implemented in `src/blog_aggregator/pages.py` and registered in `PARSER_REGISTRY` in `src/blog_aggregator/catalog.py`.
- Optionally add a 32×32 PNG icon at `src/blog_aggregator/assets/icons/<id>.png` (or run `scripts/fetch_favicons.py` to fetch and normalize icons).

### Option 2: Bulk Import from OPML

```bash
blog-aggregate import-opml path/or/url/to/feeds.opml \
  --sources sources.toml \
  --report reports/import.json \
  --max-workers 16
```

The command normalizes and deduplicates URLs, probes candidates concurrently, and appends only feeds returning HTTP 200 that parse cleanly via `parse_feed` with at least one entry (`kind = "feed"`, `judge_backfill = false`).

## Contributing

This project is open source and welcomes contributions of every kind—whether it's a new idea, a feature request, a small tweak, or a typo fix. Feel free to open an issue to discuss or submit a PR directly; if you're unsure about the best approach, we're happy to figure it out together.

### Ways to Contribute (Not Limited To)

- **Suggest or add blog sources**: Add high-signal company or independent engineering blogs to `sources.toml`, or drop a link in an issue.
- **Fix or add parsers**: Repair broken source endpoints, or add custom parsers in `src/blog_aggregator/pages.py` for great engineering blogs without RSS.
- **Improve the frontend & subscription experience**: Enhance the bilingual reading UI, filtering interactions, sources directory, or feed builder under `web/`.
- **Improve AI Agent integration**: Refine `/llms.txt`, `/skill/SKILL.md`, structured digest formats, or the Prompt Builder so agents work even more smoothly.
- **Fix bugs, add tests, and polish docs**: Anything that makes the project more reliable or easier to use is warmly appreciated.

### Basic PR Workflow

1. Fork the repository and create a branch off `main`:
   ```bash
   git checkout -b your-branch-name
   ```
2. After making your changes, run the local tests and checks:
   ```bash
   python3 -m pytest
   pnpm --dir web run check && pnpm --dir web run test
   ```
   If you modified frontend pages, styles, or build scripts, also run `pnpm --dir web run build` to verify the static output and relative-path checks pass.
3. Push your branch and open a pull request against `main` with a brief summary of your changes. For larger changes or open design questions, opening an issue first can save time.
