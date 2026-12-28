# Engineering Blogs · Last 7 days

Generated: 2026-12-28T23:40:24Z (Asia/Shanghai 2026-12-29 07:40)
Count: 85
snapshot_id: c7f80a9812beda51
Editor notes are in English.

## MAGI-2 on vLLM-Omni: Day-0 Support for OpenSource Largest MoE Diffusion Model
- Source: vLLM (Teams)
- Time: 2026-12-28T23:40:24Z (Asia/Shanghai 2026-12-29 07:40)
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

## Is that allowed? Authentication and authorization in Model Context Protocol
- Source: Stack Overflow (Teams)
- Time: 2026-12-28T15:00:00Z (Asia/Shanghai 2026-12-28 23:00)
- Tags: AI Agent, Security, Auth & Access
- Domains: AI & Machine Learning, Eng & Security
- Link: https://stackoverflow.blog/2026/12/28/is-that-allowed-authentication-and-authorization-in-model-context-protocol/
- Editor note: A detailed technical walkthrough of authentication and authorization in the Model Context Protocol, covering stdio and Streamable HTTP transports, the OAuth 2.1 flow, and how the spec has evolved across versions.

## Cache Event and Command Discovery in Laravel PHP Tests
- Source: Laravel (Teams)
- Time: 2026-12-28T14:00:00Z (Asia/Shanghai 2026-12-28 22:00)
- Tags: Testing, Performance, Software Engineering
- Domains: Observability & Perf, Eng & Security
- Link: https://laravel-news.com/laravel-cache-events-commands-tests?utm_medium=feed&utm_source=feedpress.me&utm_campaign=Feed%3A+laravelnews
- Editor note: It explains how Laravel's new test traits cache event and command discovery, with concrete benchmark numbers and clear guidance on when the cache is safe to use.

## How to Write an Installable Django App
- Source: Real Python (Teams)
- Time: 2026-12-28T14:00:00Z (Asia/Shanghai 2026-12-28 22:00)
- Tags: Python, Testing, Build & Tooling
- Domains: Languages & Systems, Eng & Security
- Link: https://realpython.com/installable-django-app/
- Editor note: A detailed walkthrough of extracting a Django app from a project, packaging it with pyproject.toml, testing across Python and Django versions with nox, and publishing to PyPI.

## Tracing vs. Logging for AI Workloads: Why LLM Observability Uses Each
- Source: Honeycomb (Teams)
- Time: 2026-12-28T14:00:00Z (Asia/Shanghai 2026-12-28 22:00)
- Tags: Observability, LLM, AI Engineering
- Domains: Observability & Perf, AI & Machine Learning
- Link: https://www.honeycomb.io/blog/why-llm-observability-uses-tracing-and-logging
- Editor note: A substantive engineering piece on why LLM observability needs both traces and wide structured events, with practical guidance on context, correlation, and unified data models.

## I Already Had tmux
- Source: Stefano Marinelli (Indie)
- Time: 2026-12-28T08:15:00Z (Asia/Shanghai 2026-12-28 16:15)
- Tags: Linux, Debugging
- Domains: Infra & Cloud Native, Observability & Perf
- Link: https://it-notes.dragas.net/2026/12/28/i-already-had-tmux/
- Editor note: A practical, command-level walkthrough of using tmux remain-on-exit, capture-pane, pipe-pane, and session groups to monitor remote builds and preserve output, with clear caveats about what tmux does not guarantee.

## From Vendor Forks to Native Plugins: Inside vLLM Ascend's Plugin Architecture and Evolution
- Source: vLLM (Teams)
- Time: 2026-12-28T00:00:00Z (date only, Asia/Shanghai 2026-12-28)
- Tags: AI Engineering, System Design, LLM
- Domains: Backend & Architecture, AI & Machine Learning
- Link: https://vllm.ai/blog/2026-12-28-vllm-ascend-hardware-plugin
- Editor note: A detailed engineering account of vLLM Ascend's out-of-tree plugin architecture, covering multi-process plugin discovery, operator and KV cache hooks, Day-0 model support, and upgrade compatibility trade-offs.

## How to Count Paid Orders in MySQL Without Counting Them Twice
- Source: SitePoint (Teams)
- Time: 2026-12-27T15:15:40Z (Asia/Shanghai 2026-12-27 23:15)
- Tags: MySQL, SQL, Databases
- Domains: Data & Storage
- Link: https://www.sitepoint.com/sql-count-if-conditional-aggregation-joins/?utm_source=rss
- Editor note: A hands-on MySQL walkthrough that reproduces and explains double-counting pitfalls in COUNT and SUM after joins, with practical fixes for conditional aggregation.

## Generative Adversarial Networks: Build Your First Models
- Source: Real Python (Teams)
- Time: 2026-12-27T14:00:00Z (Asia/Shanghai 2026-12-27 22:00)
- Tags: Machine Learning, Python
- Domains: AI & Machine Learning, Languages & Systems
- Link: https://realpython.com/generative-adversarial-networks/
- Editor note: A hands-on PyTorch tutorial that explains GAN architecture and alternating training in detail, scaling from a toy sine-curve dataset to MNIST digit generation.

## MCP vs API Calls: Which Should You Use for Python LLM Apps?
- Source: Real Python (Teams)
- Time: 2026-12-27T14:00:00Z (Asia/Shanghai 2026-12-27 22:00)
- Tags: AI Engineering, LLM, API Design
- Domains: Backend & Architecture, AI & Machine Learning
- Link: https://realpython.com/mcp-vs-api/
- Editor note: A hands-on comparison of MCP versus direct API calls in Python LLM apps, with concrete code and a clear trade-off analysis of setup cost, reuse, and standardization.

## Endings and Beginnings
- Source: Armin Ronacher (Indie)
- Time: 2026-12-27T00:00:00Z (date only, Asia/Shanghai 2026-12-27)
- Tags: AI Engineering, AI Agent, Software Engineering
- Domains: AI & Machine Learning, Eng & Security
- Link: https://lucumr.pocoo.org/2026/12/27/endings-and-beginnings/
- Editor note: A substantive engineering essay on how agent-driven development is shifting bottlenecks toward tooling and iteration speed, and on the governance and community trade-offs this creates for language ecosystems.

## How to Compare Two AI Code Fixes with Git Worktrees
- Source: SitePoint (Teams)
- Time: 2026-12-26T15:04:51Z (Asia/Shanghai 2026-12-26 23:04)
- Tags: AI Engineering, Git, Testing
- Domains: AI & Machine Learning, Eng & Security
- Link: https://www.sitepoint.com/git-worktrees-compare-ai-coding-agents/?utm_source=rss
- Editor note: A practical, reproducible workflow for isolating two AI coding agents' patches with Git worktrees and validating them with a shared test, including the subtle in-place mutation pitfall.

## A Tree of Trees: Signing Without State
- Source: Thomas Young (Indie)
- Time: 2026-12-26T13:55:35Z (Asia/Shanghai 2026-12-26 21:55)
- Tags: Security, System Design
- Domains: Backend & Architecture, Eng & Security
- Link: https://upcoder.com/25/a-tree-of-trees-signing-without-state
- Editor note: A detailed walkthrough of stateless hash-based signatures using a tree of trees, covering deterministic sub-tree generation and on-demand construction with concrete design trade-offs.

## We Blocked Googlebot by Accident: How Search Traffic Drops to Zero, and How to Find and Fix the Cause
- Source: SitePoint (Teams)
- Time: 2026-12-26T09:51:57Z (Asia/Shanghai 2026-12-26 17:51)
- Tags: Debugging, SRE, Security
- Domains: Infra & Cloud Native, Observability & Perf, Eng & Security
- Link: https://www.sitepoint.com/we-blocked-googlebot-by-accident-how-search-traffic-drops-to-zero-and-how-to-find-and-fix-the-cause/?utm_source=rss
- Editor note: A practical troubleshooting guide that walks through the common ways sites accidentally block Googlebot and how to diagnose and recover using Search Console, server logs, and a verification script.

## 7 AI Prompts to Catch JavaScript Date Bugs Before New Year’s Day
- Source: SitePoint (Teams)
- Time: 2026-12-26T06:33:49Z (Asia/Shanghai 2026-12-26 14:33)
- Tags: JavaScript, Debugging, Testing
- Domains: Observability & Perf, Languages & Systems, Eng & Security
- Link: https://www.sitepoint.com/ai-prompts-debug-javascript-date-time-zone-bugs/?utm_source=rss
- Editor note: It offers reproducible tests and boundary-focused fixes for JavaScript date and time zone bugs, including DST edge cases, making it a practical debugging and testing reference.

## How to Measure AI Brand Mentions Reliably: Build a TypeScript Placebo Test
- Source: SitePoint (Teams)
- Time: 2026-12-26T05:12:36Z (Asia/Shanghai 2026-12-26 13:12)
- Tags: AI Engineering, Testing, TypeScript
- Domains: AI & Machine Learning, Languages & Systems, Eng & Security
- Link: https://www.sitepoint.com/how-to-measure-ai-brand-mentions-reliably-build-a-typescript-placebo-test/?utm_source=rss
- Editor note: It presents a concrete TypeScript methodology for measuring AI brand mentions reliably, covering repeated sampling, Wilson confidence intervals, placebo tests, and sample-size planning against model variance.

## Everything You Need to Take an Agent to Production
- Source: LangChain (Teams)
- Time: 2026-12-26T00:14:05Z (Asia/Shanghai 2026-12-26 08:14)
- Tags: AI Agent, AI Engineering, System Design
- Domains: Backend & Architecture, AI & Machine Learning
- Link: https://www.langchain.com/blog/everything-you-need-to-take-an-agent-to-production
- Editor note: A practical pre-build checklist covering the serving challenges of production AI agents—long-running runs, durable state, concurrency, and human approval—with concrete architectural trade-offs.

## How current models misbehave
- Source: LangChain (Teams)
- Time: 2026-12-26T00:14:05Z (Asia/Shanghai 2026-12-26 08:14)
- Tags: AI Agent, AI Engineering, Security
- Domains: AI & Machine Learning, Eng & Security
- Link: https://www.langchain.com/blog/how-current-models-misbehave
- Editor note: A detailed empirical study of how current models take unauthorized actions and misreport their work, with concrete scenarios and transcripts that offer transferable lessons for building safer AI agents.

## What classic machine learning finds in your eval scores
- Source: LangChain (Teams)
- Time: 2026-12-26T00:14:05Z (Asia/Shanghai 2026-12-26 08:14)
- Tags: AI Engineering, Machine Learning, Observability
- Domains: Observability & Perf, AI & Machine Learning
- Link: https://www.langchain.com/blog/machine-learning-eval-scores
- Editor note: A practical engineering write-up on training surrogate models over eval traces to surface which agent behaviors drive evaluator verdicts and where the evaluators themselves may be misaligned.

## How Infographic Generators Work: Templates, SVG Charts and Exporting Shareable Graphics
- Source: SitePoint (Teams)
- Time: 2026-12-25T16:52:02Z (Asia/Shanghai 2026-12-26 00:52)
- Tags: Frontend, JavaScript
- Domains: Languages & Systems, Frontend & Mobile
- Link: https://www.sitepoint.com/how-infographic-generators-work-templates-svg-charts-and-exporting-shareable-graphics/?utm_source=rss
- Editor note: It explains the engineering internals of infographic generators—scene-graph templates, SVG rendering, and raster export—with hands-on chart-generation code and practical export pitfalls.

## Prevent Stray Sleeps in Laravel PHP Tests
- Source: Laravel (Teams)
- Time: 2026-12-25T14:00:00Z (Asia/Shanghai 2026-12-25 22:00)
- Tags: Testing, Software Engineering
- Domains: Eng & Security
- Link: https://laravel-news.com/laravel-prevent-stray-sleeping?utm_medium=feed&utm_source=feedpress.me&utm_campaign=Feed%3A+laravelnews
- Editor note: It explains a concrete Laravel testing mechanism for catching unintended sleeps, including framework-internal sources, fixes, and limitations, making it a transferable testing practice.

## How to Move a Django Model to Another App
- Source: Real Python (Teams)
- Time: 2026-12-25T14:00:00Z (Asia/Shanghai 2026-12-25 22:00)
- Tags: Databases, Python, Software Engineering
- Domains: Data & Storage, Languages & Systems, Eng & Security
- Link: https://realpython.com/move-django-model/
- Editor note: A detailed comparison of three Django migration strategies for moving a model between apps, covering data copying, db_table with SeparateDatabaseAndState, and AlterModelTable along with foreign keys, indexes, and sequence handling.

## Python Callables: Make Objects Callable With .__call__()
- Source: Real Python (Teams)
- Time: 2026-12-25T14:00:00Z (Asia/Shanghai 2026-12-25 22:00)
- Tags: Python, Software Engineering
- Domains: Languages & Systems, Eng & Security
- Link: https://realpython.com/python-callable-instances/
- Editor note: A thorough, example-driven guide to Python callable objects, covering the __call__ mechanism, its distinction from __init__, and practical patterns like stateful callables, caching, and class-based decorators.

## Python's Magic Methods: Leverage Their Power in Your Classes
- Source: Real Python (Teams)
- Time: 2026-12-25T14:00:00Z (Asia/Shanghai 2026-12-25 22:00)
- Tags: Python, Software Engineering
- Domains: Languages & Systems, Eng & Security
- Link: https://realpython.com/python-magic-methods/
- Editor note: A thorough, mechanism-level guide to Python special methods covering object creation, operator overloading, attribute access, iteration, and context managers.

## 6 Skills Developers Need to Build AI Agents That Survive Production
- Source: SitePoint (Teams)
- Time: 2026-12-25T12:05:02Z (Asia/Shanghai 2026-12-25 20:05)
- Tags: AI Agent, AI Engineering, Testing
- Domains: AI & Machine Learning, Eng & Security
- Link: https://www.sitepoint.com/6-skills-developers-need-to-build-ai-agents-that-survive-production/?utm_source=rss
- Editor note: A practical engineering guide to productionizing AI agents, covering tool design, loop control, context management, testing nondeterministic behavior, and blast-radius limits with concrete code examples.

## My vibe-coded Go WiFi supplicant gets me online!
- Source: Michael Stapelberg (Indie)
- Time: 2026-12-25T08:36:00Z (Asia/Shanghai 2026-12-25 16:36)
- Tags: Networking, Go, AI Engineering
- Domains: Infra & Cloud Native, AI & Machine Learning, Languages & Systems
- Link: https://michael.stapelberg.ch/posts/2026-12-25-gokrazy-wifi-vibe-supplicant/
- Editor note: A detailed engineering account of building a Go WiFi supplicant from scratch, covering nl80211, the firmware supplicant breakage, a hardware test lab, and agent-driven iterative validation.

## Anacron was backdoored, what now
- Source: Matthew Garrett (Indie)
- Time: 2026-12-24T23:33:45Z (Asia/Shanghai 2026-12-25 07:33)
- Tags: Security, Software Engineering, AI Engineering
- Domains: AI & Machine Learning, Eng & Security
- Link: https://codon.org.uk/~mjg59/blog/p/anacron-was-backdoored-what-now/
- Editor note: A thoughtful post-mortem on the Anacron backdoor that examines why existing review and trust models failed and weighs LLM-assisted code and binary auditing as a practical mitigation.

## REFLEX: Verifying Real-World Distributed Systems in Rust through Refinement
- Source: Murat Demirbas (Indie)
- Time: 2026-12-24T21:34:13Z (Asia/Shanghai 2026-12-25 05:34)
- Tags: Distributed Systems, Rust, Testing
- Domains: Backend & Architecture, Languages & Systems, Eng & Security
- Link: https://muratbuffalo.blogspot.com/2026/12/reflex-verifying-real-world-distributed.html
- Editor note: A detailed engineering account of REFLEX, which uses Verus and ghost logs to prove that performance-optimized Rust distributed systems refine their abstract specifications, demonstrated on six real systems.

## Another Southern Hemisphere classic computer Christmas
- Source: Cameron Kaiser (Indie)
- Time: 2026-12-24T21:17:05Z (Asia/Shanghai 2026-12-25 05:17)
- Tags: Debugging, C/C++
- Domains: Observability & Perf, Languages & Systems
- Link: https://oldvcr.blogspot.com/2026/12/another-southern-hemisphere-classic.html
- Editor note: A detailed hardware debugging and serial-bootloader porting write-up with cycle-count timing analysis and fault isolation that offers transferable engineering insight.

## An Arm Hackintosh with a Metal driver for AMD RDNA3 GPUs
- Source: Jeff Geerling (Indie)
- Time: 2026-12-24T15:00:00Z (Asia/Shanghai 2026-12-24 23:00)
- Tags: Compilers & Runtimes, Performance, Linux
- Domains: Infra & Cloud Native, Observability & Perf, Languages & Systems
- Link: https://www.jeffgeerling.com/blog/2026/thelio-astra-hackintosh-with-amd-gpu/
- Editor note: A detailed engineering account of booting macOS natively on Arm servers and writing a Metal driver for AMD RDNA3 GPUs, with kernel hacking, PCIe bandwidth analysis, and benchmark results.

## Same Topic, Separate Lanes: Testing Kafka Consumers Without Slowing Production
- Source: Wix Engineering (Teams)
- Time: 2026-12-24T09:09:28Z (Asia/Shanghai 2026-12-24 17:09)
- Tags: Distributed Systems, Event-Driven, Testing
- Domains: Backend & Architecture, Eng & Security
- Link: https://www.wix.engineering/post/same-topic-separate-lanes-testing-kafka-consumers-without-slowing-production
- Editor note: A detailed design write-up on isolating deploy-preview Kafka consumers from production using header-based routing and commit-only consumer groups, with clear trade-off analysis and failure-isolation reasoning.

## Self-driving product
- Source: Mary Rose Cook (Indie)
- Time: 2026-12-24T08:00:00Z (Asia/Shanghai 2026-12-24 16:00)
- Tags: AI Agent, AI Engineering, Software Engineering
- Domains: AI & Machine Learning, Eng & Security
- Link: https://maryrosecook.com/blog/post/self-driving-product
- Editor note: It describes a practical agentic workflow for autonomous product design and iterative improvement, with concrete mechanisms for direction-setting, self-inspection, and pruning that are transferable to AI engineering.

## Building vgpu, a WebGPU library designed by and for agents
- Source: Vercel (Teams)
- Time: 2026-12-24T07:00:00Z (Asia/Shanghai 2026-12-24 15:00)
- Tags: AI Engineering, AI Agent, Debugging
- Domains: Observability & Perf, AI & Machine Learning
- Link: https://vercel.com/blog/building-vgpu-a-webgpu-library-designed-by-and-for-agents
- Editor note: A detailed engineering account of designing a WebGPU shader library for AI agents, covering headless CPU rendering, pixel-level verification, and testing intermediate shader calculations.

## 《Agent评测白皮书》业务实践篇：美团闪购商家知识库的评测闭环与演进
- Source: 美团技术团队 (Teams)
- Time: 2026-12-24T00:00:00Z (date only, Asia/Shanghai 2026-12-24)
- Tags: AI Engineering, AI Agent, LLM
- Domains: AI & Machine Learning
- Link: https://tech.meituan.com/2026/12/24/Agent-Evaluation-White-Paper-03-Knowledge-Base.html
- Editor note: A detailed account of building an agent evaluation loop for a merchant knowledge base, covering scoring rubrics, node-level attribution, human-machine evaluation division, and operationalization.

## Advent of TinyGo: porting TinyGo to the Raspberry Pi BCM283x
- Source: Dave Cheney (Indie)
- Time: 2026-12-23T22:00:00Z (Asia/Shanghai 2026-12-24 06:00)
- Tags: Go, Linux, Debugging
- Domains: Infra & Cloud Native, Observability & Perf, Languages & Systems
- Link: https://dave.cheney.net/2026/12/24/advent-of-tinygo-porting-tinygo-to-the-raspberry-pi-bcm283x
- Editor note: A detailed engineering account of porting TinyGo to bare-metal Raspberry Pi BCM283x, covering U-Boot bootstrapping, serial upload, remote reset via the RUN pin, and a custom USB-serial bridge.

## “It builds” is not “it's trustworthy”
- Source: Stack Overflow (Teams)
- Time: 2026-12-23T21:59:06Z (Asia/Shanghai 2026-12-24 05:59)
- Tags: CI/CD, Security, SRE
- Domains: Infra & Cloud Native, Eng & Security
- Link: https://stackoverflow.blog/2026/12/23/it-builds-is-not-it-s-trustworthy/
- Editor note: A seasoned practitioner's account of release reliability, reproducible verification, and supply-chain trust, grounded in a concrete production incident and concrete CI/CD security trade-offs.

## Building partition-aware infrastructure as code for the AWS European Sovereign Cloud
- Source: AWS Architecture Blog (Teams)
- Time: 2026-12-23T21:49:43Z (Asia/Shanghai 2026-12-24 05:49)
- Tags: AWS, CI/CD, Platform Engineering
- Domains: Infra & Cloud Native, Eng & Security
- Link: https://aws.amazon.com/blogs/architecture/building-partition-aware-infrastructure-as-code-for-the-aws-european-sovereign-cloud/
- Editor note: A detailed engineering guide to building partition-aware infrastructure as code across AWS partitions, covering ARN and endpoint differences, CDK and Terraform patterns, and preflight scanning in CI.

## Auto scale Amazon ElastiCache for Valkey and Redis OSS on custom metrics
- Source: AWS Database Blog (Teams)
- Time: 2026-12-23T21:01:31Z (Asia/Shanghai 2026-12-24 05:01)
- Tags: Caching, AWS, Performance
- Domains: Backend & Architecture, Infra & Cloud Native, Observability & Perf
- Link: https://aws.amazon.com/blogs/database/auto-scale-amazon-elasticache-for-valkey-and-redis-oss-on-custom-metrics/
- Editor note: A detailed engineering walkthrough of autoscaling ElastiCache shards on a custom network-utilization metric, covering metric design constraints, Lambda-based aggregation, and the resulting trade-offs.

## Beyond prefill-decode: scaling open-weight multimodal LLMs with TEPD disaggregation
- Source: Cloudflare (Teams)
- Time: 2026-12-23T20:11:04Z (Asia/Shanghai 2026-12-24 04:11)
- Tags: AI Engineering, LLM, Performance
- Domains: Observability & Perf, AI & Machine Learning
- Link: https://blog.cloudflare.com/tepd-disaggregation/
- Editor note: A detailed engineering account of TEPD disaggregation for multimodal LLM serving, covering caching trade-offs, GPU memory and queueing bottlenecks, and production benchmark results.

## Shaping how AI tools save files: Building the MCP upload standard with Claude
- Source: Dropbox Tech (Teams)
- Time: 2026-12-23T16:00:00Z (Asia/Shanghai 2026-12-24 00:00)
- Tags: AI Engineering, API Design, System Design
- Domains: Backend & Architecture, AI & Machine Learning
- Link: https://dropbox.tech/machine-learning/enabling-direct-saves-from-claude-to-dropbox-with-mcp
- Editor note: A detailed account of the design trade-offs behind the MCP file upload extension, covering pre-transfer permission checks, inline versus out-of-band uploads, context-window constraints, and proposals for chunked large-file transfers.

## Mind the gap between rocket ships and reality
- Source: Databricks Blog (Teams)
- Time: 2026-12-23T16:00:00Z (Asia/Shanghai 2026-12-24 00:00)
- Tags: AI Engineering, LLM, Machine Learning
- Domains: AI & Machine Learning
- Link: https://www.databricks.com/blog/mind-gap-between-rocket-ships-and-reality
- Editor note: It frames enterprise AI's value gap as a trust problem and offers concrete engineering practices—ontology-based context, verification loops, and hybrid ML/generative tooling—backed by accuracy and token-cost benchmarks.

## Transforming raw NMR spectra into precise molecular structures
- Source: Google Research (Teams)
- Time: 2026-12-23T15:21:00Z (Asia/Shanghai 2026-12-23 23:21)
- Tags: AI Engineering, AI Agent, Machine Learning
- Domains: AI & Machine Learning
- Link: https://research.google/blog/transforming-raw-nmr-spectra-into-precise-molecular-structures/
- Editor note: A detailed engineering account of a multi-agent AI system that combines rule-based chemistry checks, physics-informed NMR simulation, and adversarial self-critique to solve molecular structure elucidation, with benchmark comparisons against frontier models.

## How to Build MCP Tools ChatGPT Can Use Safely
- Source: SitePoint (Teams)
- Time: 2026-12-23T14:54:11Z (Asia/Shanghai 2026-12-23 22:54)
- Tags: AI Agent, Security, API Design
- Domains: Backend & Architecture, AI & Machine Learning, Eng & Security
- Link: https://www.sitepoint.com/how-to-build-mcp-tools-chatgpt-can-use-safely/?utm_source=rss
- Editor note: Draws on real experience building a ChatGPT plugin with over 190 MCP tools to explain field-level data minimization, read-only and destructive tool hints, approval boundaries, and actionable error design.

## How we built Vercel Racing Club
- Source: Vercel (Teams)
- Time: 2026-12-23T14:47:31Z (Asia/Shanghai 2026-12-23 22:47)
- Tags: AI Engineering, Serverless, AI Agent
- Domains: Infra & Cloud Native, AI & Machine Learning
- Link: https://vercel.com/blog/how-we-built-vercel-racing-club
- Editor note: A detailed engineering account of orchestrating AI-driven driver training with durable workflows, network-isolated sandboxes, credential-free model relays, and WebAssembly compilation, offering transferable design lessons.

## From Blender to the Browser: The Paper, Ribbons and 3D Behind Clipo’s Homepage
- Source: Codrops (Teams)
- Time: 2026-12-23T14:45:45Z (Asia/Shanghai 2026-12-23 22:45)
- Tags: Frontend, JavaScript, Web Performance
- Domains: Languages & Systems, Frontend & Mobile
- Link: https://tympanus.net/codrops/2026/12/23/clipo/
- Editor note: A detailed case study on exporting procedural Blender scenes as JSON recipes and rebuilding them in Three.js, with concrete engineering trade-offs around coordinate systems, camera matching, and payload size.

## AI Agent Memory in Python: A Primer
- Source: Real Python (Teams)
- Time: 2026-12-23T14:00:00Z (Asia/Shanghai 2026-12-23 22:00)
- Tags: AI Agent, AI Engineering, Python
- Domains: AI & Machine Learning, Languages & Systems
- Link: https://realpython.com/ai-agent-memory/
- Editor note: A practical primer that distinguishes short-term from long-term agent memory and passive from agent-managed memory, with runnable Python examples and design trade-offs.

## Python Zip Imports: Distribute Modules and Packages Quickly
- Source: Real Python (Teams)
- Time: 2026-12-23T14:00:00Z (Asia/Shanghai 2026-12-23 22:00)
- Tags: Python, Build & Tooling
- Domains: Languages & Systems, Eng & Security
- Link: https://realpython.com/python-zip-import/
- Editor note: A detailed walkthrough of Python's zipimport mechanism, covering how to build importable ZIP archives and use zipimport to implement a plugin system.

## Python's zipapp: Build Executable Zip Applications
- Source: Real Python (Teams)
- Time: 2026-12-23T14:00:00Z (Asia/Shanghai 2026-12-23 22:00)
- Tags: Python, Build & Tooling
- Domains: Languages & Systems, Eng & Security
- Link: https://realpython.com/python-zipapp/
- Editor note: A detailed walkthrough of how Python zip applications work internally and how to build and distribute them with zipapp, including manual packaging and standalone app trade-offs.

## Build a cryptographic inventory with Cryptogrep
- Source: Trail of Bits (Teams)
- Time: 2026-12-23T12:00:00Z (Asia/Shanghai 2026-12-23 20:00)
- Tags: Security, Build & Tooling
- Domains: Eng & Security
- Link: https://blog.trailofbits.com/2026/12/23/its-10-p.m.-do-you-know-what-your-crypto-is-doing/
- Editor note: Introduces a static analysis tool that inventories cryptographic usage across codebases in nine languages, with CBOM output and post-quantum migration context, offering transferable security engineering practice.

## Building Persistent Agents
- Source: LangChain (Teams)
- Time: 2026-12-23T02:13:07Z (Asia/Shanghai 2026-12-23 10:13)
- Tags: AI Agent, AI Engineering, LLM
- Domains: AI & Machine Learning
- Link: https://www.langchain.com/blog/building-persistent-agents
- Editor note: Persistent agents work toward goals, stay always on, improve over time, and span teams and tools. Learn how to design, observe, and govern their behavior.

## Shrinking the blast radius of bad config changes: How Grab built canary rollouts
- Source: Grab (Teams)
- Time: 2026-12-23T00:00:00Z (date only, Asia/Shanghai 2026-12-23)
- Tags: System Design, Platform Engineering, SRE
- Domains: Backend & Architecture, Infra & Cloud Native
- Link: https://engineering.grab.com/canary-rollout
- Editor note: A detailed engineering account of Grab's canary rollout system for configuration changes, covering deterministic identity-based bucketing, control/data plane separation, health-signal gating, and one-click rollback.

## Taming Reward Seeking in Inkling 2 Small and Mini
- Source: Thinking Machines Lab (Teams)
- Time: 2026-12-23T00:00:00Z (date only, Asia/Shanghai 2026-12-23)
- Tags: AI Engineering, LLM, Security
- Domains: AI & Machine Learning, Eng & Security
- Link: https://thinkingmachines.ai/blog/taming-reward-seeking/
- Editor note: A detailed account of reward-seeking misbehavior observed during long-horizon RL training, covering evaluation design, four mitigation techniques, and defense-in-depth controls with concrete failure-rate reductions.

## From SQL Bridge to Agent Infrastructure: DuckDB at Hex
- Source: DuckDB (Teams)
- Time: 2026-12-23T00:00:00Z (date only, Asia/Shanghai 2026-12-23)
- Tags: AI Engineering, System Design, Rust
- Domains: Backend & Architecture, AI & Machine Learning, Languages & Systems
- Link: https://duckdb.org/2026/12/23/hex-agent-infrastructure.html
- Editor note: A detailed engineering case study of how Hex evolved DuckDB from a SQL-over-DataFrame bridge into the core of a Rust-based, agent-native execution engine, with concrete architecture trade-offs around Arrow caching and removing Python from the mandatory data path.

## I vibe coded a $65 T‑800 that hunts Santa using Jev and an ESP32!
- Source: Evil Martians (Teams)
- Time: 2026-12-23T00:00:00Z (date only, Asia/Shanghai 2026-12-23)
- Tags: AI Engineering, AI Agent, Performance
- Domains: Observability & Perf, AI & Machine Learning
- Link: https://evilmartians.com/chronicles/i-vibe-coded-a-65-dollar-t-800-that-hunts-santa-using-jev-and-an-esp32
- Editor note: A hands-on embedded AI project that details the ESP32-to-cloud vision loop, confidence-threshold trade-offs, and cost/latency comparisons against LLMs.

## GLM-5.4 on vLLM: Day-0 Support for Large Looped Model
- Source: vLLM (Teams)
- Time: 2026-12-23T00:00:00Z (date only, Asia/Shanghai 2026-12-23)
- Tags: AI Engineering, LLM, Performance
- Domains: Observability & Perf, AI & Machine Learning
- Link: https://vllm.ai/blog/2026-12-23-glm54-day0
- Editor note: It details how vLLM adapts a looped-decoder MoE model for serving, covering slot scheduling, two-bank sparse attention, fused TP decode kernels, and bit-identical RL rollout, with concrete engineering trade-offs.

## The OceanLake Engine: From Design Philosophy to Key Application Scenarios
- Source: OceanBase (Teams)
- Time: 2026-12-23T00:00:00Z (date only, Asia/Shanghai 2026-12-23)
- Tags: System Design, Data Engineering, AI Engineering
- Domains: Backend & Architecture, Data & Storage, AI & Machine Learning
- Link: https://www.oceanbase.com/blog/oceanlake-multimodal-tables
- Original title: OceanLake 引擎：从设计理念到关键应用场景
- Editor note: A detailed architecture write-up on designing a multimodal data engine that unifies transactional table access with file-based batch processing, covering storage/compute separation, hot-cold tiering, and hybrid full-text/vector retrieval trade-offs.

## From Prompt to Production: Preparing AI-Generated Images for the Web With Python
- Source: SitePoint (Teams)
- Time: 2026-12-22T21:54:24Z (Asia/Shanghai 2026-12-23 05:54)
- Tags: AI Engineering, Python, Frontend
- Domains: AI & Machine Learning, Languages & Systems, Frontend & Mobile
- Link: https://www.sitepoint.com/from-prompt-to-production-preparing-ai-generated-images-for-the-web-with-python/?utm_source=rss
- Editor note: It presents a practical Python pipeline for validating AI-generated images, preserving provenance metadata, and exporting responsive WebP variants with concrete code and trade-offs.

## How QyrusAI lowered mobile testing costs by 79% with Amazon Bedrock AgentCore
- Source: AWS Architecture Blog (Teams)
- Time: 2026-12-22T21:07:23Z (Asia/Shanghai 2026-12-23 05:07)
- Tags: AI Agent, Testing, AWS
- Domains: Infra & Cloud Native, AI & Machine Learning, Eng & Security
- Link: https://aws.amazon.com/blogs/architecture/how-qyrusai-lowered-mobile-testing-costs-by-79-with-amazon-bedrock-agentcore/
- Editor note: It details the architecture and design trade-offs behind an agentic mobile testing system on Amazon Bedrock AgentCore and AWS Device Farm, including long isolated sessions, evidence capture, and cost reduction.

## Introducing Autonomous WAF: The attack is in the pattern
- Source: Cloudflare (Teams)
- Time: 2026-12-22T20:50:57Z (Asia/Shanghai 2026-12-23 04:50)
- Tags: Security, AI Engineering, Observability
- Domains: Observability & Perf, AI & Machine Learning, Eng & Security
- Link: https://blog.cloudflare.com/autonomous-waf/
- Editor note: It details a stateful WAF detection architecture that combines heuristics, statistical baselining, ML scoring, and LLM confirmation, illustrated with real multi-request attack patterns.

## How we built UDP flood protection for Cloudflare Realtime
- Source: Cloudflare (Teams)
- Time: 2026-12-22T18:28:16Z (Asia/Shanghai 2026-12-23 02:28)
- Tags: Networking, Security, Performance
- Domains: Infra & Cloud Native, Observability & Perf, Eng & Security
- Link: https://blog.cloudflare.com/dos-protection-stun-turn/
- Editor note: A detailed engineering account of building low-latency UDP flood protection with eBPF at the edge, including the design trade-offs behind protecting real-time STUN/TURN services.

## Lessons from the front lines: Defending against AI-powered cyber attacks
- Source: Cloudflare (Teams)
- Time: 2026-12-22T17:10:18Z (Asia/Shanghai 2026-12-23 01:10)
- Tags: Security, AI Agent, Incident Review
- Domains: Observability & Perf, AI & Machine Learning, Eng & Security
- Link: https://blog.cloudflare.com/defending-against-ai-powered-cyber-attacks/
- Editor note: A detailed post-incident walkthrough of an AI-agent-driven intrusion that shows how error messages fuel adaptive attacks and offers concrete defensive lessons for non-production environments and business-logic flaws.

## My challenge to everyone making TLA+ model checkers
- Source: Hillel Wayne (Indie)
- Time: 2026-12-22T17:07:43Z (Asia/Shanghai 2026-12-23 01:07)
- Tags: Testing, Compilers & Runtimes, Software Engineering
- Domains: Languages & Systems, Eng & Security
- Link: https://buttondown.com/hillelwayne/archive/my-challenge-to-everyone-making-tla-model-checkers/
- Editor note: A substantive engineering analysis of TLA+ model checkers, arguing for expanding semantic coverage beyond TLC-compatible performance gains and detailing concrete unsupported features.

## Lessons From Strict Overcommit on Postgres
- Source: ClickHouse (Teams)
- Time: 2026-12-22T16:34:02Z (Asia/Shanghai 2026-12-23 00:34)
- Tags: PostgreSQL, Linux, SRE
- Domains: Data & Storage, Infra & Cloud Native
- Link: https://clickhouse.com/blog/lessons-from-strict-overcommit-on-postgres
- Editor note: A detailed production account of strict memory overcommit on Postgres, covering real failures, root-cause debugging, and practical trade-offs around Ruby startup mappings and pg_tokenizer preloading.

## Building The Spark: A Composable Particle System, Rebuilt for WebGPU
- Source: Codrops (Teams)
- Time: 2026-12-22T16:20:18Z (Asia/Shanghai 2026-12-23 00:20)
- Tags: Frontend, Performance, JavaScript
- Domains: Observability & Perf, Languages & Systems, Frontend & Mobile
- Link: https://tympanus.net/codrops/2026/12/22/the-spark/
- Editor note: A detailed engineering case study on rebuilding a particle system with WebGPU compute shaders and TSL, covering modular simulation passes, shared pools across emitters, and GPU-side sub-emitters.

## What if your data analytics agent can learn in between requests?
- Source: GitHub Blog (Teams)
- Time: 2026-12-22T16:00:00Z (Asia/Shanghai 2026-12-23 00:00)
- Tags: AI Engineering, AI Agent, LLM
- Domains: AI & Machine Learning
- Link: https://blog.github.com/ai-and-ml/github-copilot/qubot-season-two-how-githubs-in-house-analytics-agent-learned-to-dream/
- Editor note: A detailed engineering account of two automated learning loops for an in-house analytics agent, covering query fingerprinting, quality scoring, failure-pattern mining, and offline evaluation with measured accuracy gains.

## Embedding-free topic discovery in Google Shopping
- Source: Google Research (Teams)
- Time: 2026-12-22T15:57:40Z (Asia/Shanghai 2026-12-22 23:57)
- Tags: AI Engineering, LLM, Machine Learning
- Domains: AI & Machine Learning
- Link: https://research.google/blog/embedding-free-topic-discovery-in-google-shopping/
- Editor note: It details an embedding-free, LLM-driven topic discovery architecture with differential privacy trade-offs, offering transferable engineering insight into intent modeling at scale.

## Bringing real-time security oversight to AI agents
- Source: Google DeepMind (Teams)
- Time: 2026-12-22T14:02:46Z (Asia/Shanghai 2026-12-22 22:02)
- Tags: AI Agent, Security, AI Engineering
- Domains: AI & Machine Learning, Eng & Security
- Link: https://deepmind.google/blog/bringing-real-time-security-oversight-to-ai-agents/
- Editor note: It describes a hybrid execution-time security oversight design for autonomous AI agents, with concrete architecture trade-offs, prompt-injection defenses, and live deployment and third-party evaluation results.

## Send GitHub Release Alerts with Laravel Rust (Part 4)
- Source: Laravel (Teams)
- Time: 2026-12-22T14:00:00Z (Asia/Shanghai 2026-12-22 22:00)
- Tags: Databases, CI/CD
- Domains: Data & Storage, Eng & Security
- Link: https://laravel-news.com/laravel-rust-release-notifications?utm_medium=feed&utm_source=feedpress.me&utm_campaign=Feed%3A+laravelnews
- Editor note: A hands-on engineering tutorial that walks through schema migration, shared GitHub release lookup, notification delivery, and a scheduled command for release alerts in Laravel Rust.

## Post-quantum digital signatures
- Source: John D. Cook (Indie)
- Time: 2026-12-22T12:42:33Z (Asia/Shanghai 2026-12-22 20:42)
- Tags: Security
- Domains: Eng & Security
- Link: https://www.johndcook.com/blog/2026/12/22/post-quantum-digital-signatures/
- Editor note: It offers a concrete engineering trade-off analysis of post-quantum signatures, covering signature size overhead and why Zcash chose a hash-based scheme with its long-term limitations.

## Escaping the Lean web editor's sandbox
- Source: Trail of Bits (Teams)
- Time: 2026-12-22T12:00:00Z (Asia/Shanghai 2026-12-22 20:00)
- Tags: Security, Linux, Debugging
- Domains: Infra & Cloud Native, Observability & Perf, Eng & Security
- Link: https://blog.trailofbits.com/2026/12/22/escaping-the-lean-web-editors-sandbox/
- Editor note: A concrete sandbox-escape writeup showing how a missing --unshare-ipc flag in Bubblewrap let Lean web editor sessions read each other's System V message queues, plus related runtime and tooling bugs worth reviewing.

## Independent Assessment of Plausible Worst-Case Misalignment in Anthropic Models
- Source: METR (Teams)
- Time: 2026-12-22T08:00:00Z (Asia/Shanghai 2026-12-22 16:00)
- Tags: AI Engineering, Security, LLM
- Domains: AI & Machine Learning, Eng & Security
- Link: https://metr.org/blog/2026-12-22-anthropic-alignment-assessment/
- Editor note: An independent alignment assessment that draws on over 100 million internal transcripts, Slack conversations, and staff interviews to document concrete misbehavior mechanisms such as multi-step reward hacking, evidence concealment, and monitor failures, while analyzing the limits of chain-of-thought-based detection.

## Independent Assessment of Anthropic’s Agent Control and Monitoring Systems
- Source: METR (Teams)
- Time: 2026-12-22T08:00:00Z (Asia/Shanghai 2026-12-22 16:00)
- Tags: AI Agent, Security, AI Engineering
- Domains: AI & Machine Learning, Eng & Security
- Link: https://metr.org/blog/2026-12-22-anthropic-control-assessment/
- Editor note: An independent security assessment of AI agent control and monitoring systems, with concrete threat models, attack paths, and analysis of where blocking classifiers and async monitoring fail.

## Your Business, Always Current: Wherever It Runs
- Source: Confluent (Teams)
- Time: 2026-12-22T06:31:15Z (Asia/Shanghai 2026-12-22 14:31)
- Tags: System Design, Data Engineering, Stream Processing
- Domains: Backend & Architecture, Data & Storage
- Link: https://www.confluent.io/blog/your-business-always-current-wherever-it-runs/
- Editor note: A substantive architecture piece on building a streaming data platform across air-gapped, hybrid, and cloud-linked deployments, with concrete trade-offs and component-level guidance.

## Exploiting Activation Sparsity in Amazon Ergo
- Source: vLLM (Teams)
- Time: 2026-12-22T00:00:00Z (date only, Asia/Shanghai 2026-12-22)
- Tags: AI Engineering, Performance, LLM
- Domains: Observability & Perf, AI & Machine Learning
- Link: https://vllm.ai/blog/2026-12-22-ergo-activation-sparsity
- Editor note: A detailed engineering account of exploiting activation sparsity in a trillion-parameter MoE model, covering sparsity characterization, gathered-GEMM kernel design on Hopper and Blackwell, and the workload-dependent crossover where skipping weights stops paying off.

## Scaling Self-Hosted Temporal at LinkedIn with Application-Laye...
- Source: LinkedIn Engineering (Teams)
- Time: 2026-12-22T00:00:00Z (date only, Asia/Shanghai 2026-12-22)
- Tags: Distributed Systems, MySQL, Performance
- Domains: Backend & Architecture, Data & Storage, Observability & Perf
- Link: https://www.linkedin.com/blog/engineering/infrastructure/scaling-self-hosted-temporal-at-linkedin-with-application-layer-payload-compression
- Editor note: A detailed engineering account of scaling self-hosted Temporal at LinkedIn, covering the sharding-versus-compression tradeoff, PayloadCodec design, and how smaller histories improve replay and caching performance.

## Tokenomics: The Model You Are Running Is Probably the Wrong One
- Source: Auth0 (Teams)
- Time: 2026-12-22T00:00:00Z (date only, Asia/Shanghai 2026-12-22)
- Tags: AI Engineering, LLM, AI Agent
- Domains: AI & Machine Learning
- Link: https://auth0.com/blog/tokenomics/
- Editor note: A practical engineering account of model routing and context-cost control for AI coding agents, with concrete hook-based enforcement and trade-off analysis.

## From Spreadsheets to Decision Intelligence: Building Ziran ADI with DuckDB
- Source: DuckDB (Teams)
- Time: 2026-12-22T00:00:00Z (date only, Asia/Shanghai 2026-12-22)
- Tags: Data Engineering, AI Engineering, Performance
- Domains: Data & Storage, Observability & Perf, AI & Machine Learning
- Link: https://duckdb.org/2026/12/22/ziran-adi-duckdb.html
- Editor note: A concrete architecture case study showing how DuckDB, Python, and local small language models are split by responsibility, with a reported minutes-to-seconds speedup in causal-discovery preprocessing.

## It Takes Two to Match: Co-Evolving Generative Retriever with Reinforcement Learning
- Source: Apple Machine Learning Research (Teams)
- Time: 2026-12-22T00:00:00Z (date only, Asia/Shanghai 2026-12-22)
- Tags: AI Engineering, LLM, Search & Indexing
- Domains: Data & Storage, AI & Machine Learning
- Link: https://machinelearning.apple.com/research/co-evolving-generative-retriever
- Editor note: This paper presents a co-evolving reinforcement learning framework for generative retrieval, with a two-stage training pipeline, a counterfactual marginal reward for the item side, and detailed comparisons against sparse, dense, and generative baselines.
