# Engineering Blogs · Daily · 2026-12-29

Generated: 2026-12-29T09:08:36Z (Asia/Shanghai 2026-12-29 17:08)
Count: 12
snapshot_id: e369172d6a440412
Editor notes are in English.

## Customer Experience (CX) Agents in Production: Lessons from Lyft, Vodafone, and LATAM Airlines
- Source: LangChain (Teams)
- Time: 2026-12-29T03:13:37Z (Asia/Shanghai 2026-12-29 11:13)
- Tags: AI Agent, LLM, AI Engineering
- Domains: AI & Machine Learning
- Link: https://www.langchain.com/blog/customer-experience-cx-agents-in-production-lessons-from-lyft-vodafone-and-latam-airlines
- Editor note: Customer Experience (CX) Agents in Production: Lessons from Lyft, Vodafone, and LATAM Airlines

## Eval Engineering Skill: Build Evals From Repo Context and Traces
- Source: LangChain (Teams)
- Time: 2026-12-29T03:12:48Z (Asia/Shanghai 2026-12-29 11:12)
- Tags: AI Engineering, AI Agent, Testing
- Domains: AI & Machine Learning, Eng & Security
- Link: https://www.langchain.com/blog/towards-automating-eval-engineering
- Editor note: LangChain's Eval Engineering Skill inspects your agent's repo and traces, proposes evals through user interviews, and outputs runnable Harbor tasks.

## vime v0.4.0 — High-Performance, Reliable RL Training Across Hardware Platforms
- Source: vLLM (Teams)
- Time: 2026-12-29T00:00:00Z (date only, Asia/Shanghai 2026-12-29)
- Tags: AI Engineering, Distributed Systems, Performance
- Domains: Backend & Architecture, Observability & Perf, AI & Machine Learning
- Link: https://vllm.ai/blog/2026-12-29-vime-v0-4-0
- Editor note: A detailed engineering account of distributed async rollout, sparse delta weight synchronization, and online speculative decoding in an RL training framework, with concrete benchmarks and consistency verification.

## A New HTTP Method for the Queries GET Couldn’t Handle
- Source: Amit Merchant (Indie)
- Time: 2026-12-29T00:00:00Z (date only, Asia/Shanghai 2026-12-29)
- Tags: API Design, Networking, JavaScript
- Domains: Backend & Architecture, Infra & Cloud Native, Languages & Systems
- Link: https://www.amitmerchant.com/new-http-method-for-the-queries-get-couldnt-handle/
- Editor note: It explains the new HTTP QUERY method from RFC 10008, compares its safety and idempotency semantics with GET and POST, and shows practical JavaScript, PHP, and Cloudflare usage for complex read queries.

## MAGI-2 on vLLM-Omni: Day-0 Support for OpenSource Largest MoE Diffusion Model
- Source: vLLM (Teams)
- Time: 2026-12-29T00:00:00Z (date only, Asia/Shanghai 2026-12-29)
- Tags: AI Engineering, LLM, Performance
- Domains: Observability & Perf, AI & Machine Learning
- Link: https://vllm.ai/blog/2026-12-29-magi2-day0
- Editor note: A detailed engineering account of sharding, all-to-all communication, and expert quantization trade-offs for serving a 482B MoE diffusion model, backed by measured memory and latency results.

## Debug email with webhooks and AI
- Source: Postmark (Teams)
- Time: 2026-12-28T19:12:00Z (Asia/Shanghai 2026-12-29 03:12)
- Tags: Observability, Debugging, Event-Driven
- Domains: Backend & Architecture, Observability & Perf
- Link: https://postmarkapp.com/blog/debug-email-with-webhooks-and-ai
- Editor note: It explains how to build email observability from webhook events and walks through seven root causes for missing email, offering practical, transferable debugging guidance.

## Inside WalListener: Open sourcing and technical deep-dive
- Source: ClickHouse (Teams)
- Time: 2026-12-28T18:42:51Z (Asia/Shanghai 2026-12-29 02:42)
- Tags: PostgreSQL, Databases, Kubernetes
- Domains: Data & Storage, Infra & Cloud Native
- Link: https://clickhouse.com/blog/inside-wallistener-open-source-technical-deep-dive
- Editor note: A detailed engineering deep-dive into WalListener's WAL persistence design, the latency-versus-IOPS trade-off between batching and sole-acker mode, and its Kubernetes deployment for managed Postgres.

## Why position: sticky Stops Working With overflow-x: hidden
- Source: SitePoint (Teams)
- Time: 2026-12-28T17:34:30Z (Asia/Shanghai 2026-12-29 01:34)
- Tags: CSS, Frontend, Debugging
- Domains: Observability & Perf, Frontend & Mobile
- Link: https://www.sitepoint.com/css-position-sticky-overflow-x-hidden/?utm_source=rss
- Editor note: A focused CSS debugging piece that reproduces the sticky-positioning failure, explains the scrollport mechanics behind it, and compares fixes with measured browser results.

## Know when to switch Amazon Aurora MySQL-Compatible Edition to Aurora I/O-Optimized
- Source: AWS Database Blog (Teams)
- Time: 2026-12-28T17:00:33Z (Asia/Shanghai 2026-12-29 01:00)
- Tags: Databases, Performance, Observability
- Domains: Data & Storage, Observability & Perf
- Link: https://aws.amazon.com/blogs/database/know-when-to-switch-amazon-aurora-mysql-compatible-edition-to-aurora-i-o-optimized/
- Editor note: It provides a concrete, signal-driven method for deciding whether to switch Aurora storage configurations, combining cost thresholds with commit-path wait events and CPU saturation checks to separate storage bottlenecks from compute limits.

## From Nine Hours to One: Rethinking How Netflix Runs Machine Learning on its Catalog
- Source: Netflix TechBlog (Teams)
- Time: 2026-12-28T16:47:45Z (Asia/Shanghai 2026-12-29 00:47)
- Tags: AI Engineering, Performance, System Design
- Domains: Backend & Architecture, Observability & Perf, AI & Machine Learning
- Link: https://netflixtechblog.com/from-nine-hours-to-one-rethinking-how-netflix-runs-machine-learning-on-its-catalog-3c697eeed4e4?source=rss----2615bd06b42e---4
- Editor note: A detailed engineering case study of rebuilding Netflix's media ML pipeline, showing how profiling revealed that most latency was waiting rather than compute and how the platform was redesigned around skipping redundant work and isolated testing.

## Keep logical replication slots across RDS for PostgreSQL upgrades
- Source: AWS Database Blog (Teams)
- Time: 2026-12-28T16:36:23Z (Asia/Shanghai 2026-12-29 00:36)
- Tags: PostgreSQL, Databases, AWS
- Domains: Data & Storage, Infra & Cloud Native
- Link: https://aws.amazon.com/blogs/database/keep-logical-replication-slots-across-rds-for-postgresql-upgrades/
- Editor note: It explains how PostgreSQL 17+ preserves logical replication slots during major version upgrades and walks through native replication and AWS DMS scenarios with concrete prerequisites and steps.

## Re-architecting GitHub’s DNS: Building a simpler, more resilient stack
- Source: GitHub Blog (Teams)
- Time: 2026-12-28T16:00:00Z (Asia/Shanghai 2026-12-29 00:00)
- Tags: System Design, Networking, SRE
- Domains: Backend & Architecture, Infra & Cloud Native
- Link: https://blog.github.com/engineering/architecture-optimization/re-architecting-githubs-dns-building-a-simpler-more-resilient-stack/
- Editor note: A detailed engineering account of GitHub's internal DNS re-architecture, covering component consolidation, the trade-offs of abandoning zone transfers, state replication with Lightning Stream, and safe validation via dnstap shadow traffic.
