# Engineering Blogs · Daily · 2026-12-16

Generated: 2026-12-16T13:12:27Z (Asia/Shanghai 2026-12-16 21:12)
Count: 20
snapshot_id: d01bf57ac527d908
Editor notes are in English.

## Building a 3D Chess Game with Animated Characters in Three.js and WebGPU
- Source: Codrops (Teams)
- Time: 2026-12-16T13:04:56Z (Asia/Shanghai 2026-12-16 21:04)
- Tags: Frontend, AI Engineering, JavaScript
- Domains: AI & Machine Learning, Languages & Systems, Frontend & Mobile
- Link: https://tympanus.net/codrops/2026/12/16/3d-chess-game-threejs-webgpu/
- Editor note: A detailed walkthrough of building a 3D chess game with Three.js WebGPU and TSL, covering toon shading, outlines, asset and rigging pipelines, and practical trade-offs in AI-assisted development.

## How post-quantum ready is the web? We scanned 365.8M domains to find out
- Source: Hostinger (Teams)
- Time: 2026-12-16T08:57:28Z (Asia/Shanghai 2026-12-16 16:57)
- Tags: Networking, Security, Observability
- Domains: Infra & Cloud Native, Observability & Perf, Eng & Security
- Link: https://www.hostinger.com/blog/post-quantum-readiness-data/
- Editor note: A large-scale measurement study of post-quantum key exchange adoption across 365.8M domains, with useful breakdowns by CDN, hosting platform, and cloud provider.

## Building Databricks’ cross-cloud billing and rating engine
- Source: Databricks Blog (Teams)
- Time: 2026-12-16T04:00:00Z (Asia/Shanghai 2026-12-16 12:00)
- Tags: Data Engineering, Stream Processing, System Design
- Domains: Backend & Architecture, Data & Storage
- Link: https://www.databricks.com/blog/building-databricks-cross-cloud-billing-and-rating-engine
- Editor note: A detailed engineering account of a cross-cloud billing and rating engine, covering streaming pipelines, immutable ledgers, append-only corrections, and transactional state with concrete design trade-offs.

## macOS 27 runs on Raspberry Pi 5 (bare metal XNU)
- Source: Jeff Geerling (Indie)
- Time: 2026-12-16T03:50:00Z (Asia/Shanghai 2026-12-16 11:50)
- Tags: C/C++, AI Engineering, Linux
- Domains: Infra & Cloud Native, AI & Machine Learning, Languages & Systems
- Link: https://www.jeffgeerling.com/blog/2026/macos-27-on-raspberry-pi-5/
- Editor note: A hands-on account of booting macOS natively on Raspberry Pi 5 via bare-metal XNU, covering GPU rendering, NVMe/Ethernet bring-up, and using AI tooling to speed up kernel panic debugging.

## How agent harnesses reduce political censorship in open-weight models
- Source: Modal (Teams)
- Time: 2026-12-16T02:00:00Z (Asia/Shanghai 2026-12-16 10:00)
- Tags: AI Engineering, LLM, Machine Learning
- Domains: AI & Machine Learning
- Link: https://modal.com/blog/what-happens-to-political-censorship-inside-an-agent-harness
- Editor note: It provides a detailed engineering account of how agent harnesses affect political censorship in open-weight models, including an on-policy fine-tuning approach, dataset construction, and evaluation design.

## Scaling Kimi K3.1 Pro on AMD Instinct MI355X with Multi-Node Disaggregated Inference in vLLM
- Source: vLLM (Teams)
- Time: 2026-12-16T00:00:00Z (date only, Asia/Shanghai 2026-12-16)
- Tags: LLM, Performance, System Design
- Domains: Backend & Architecture, Observability & Perf, AI & Machine Learning
- Link: https://vllm.ai/blog/2026-12-16-kimi-k31-pro-di-mi355x
- Editor note: A detailed engineering account of multi-node disaggregated inference on AMD MI355X, covering parallelism trade-offs, KV offloading, kernel specialization, and throughput-per-dollar results.

## How we make Vercel Flags fast
- Source: Vercel (Teams)
- Time: 2026-12-15T22:05:00Z (Asia/Shanghai 2026-12-16 06:05)
- Tags: System Design, Performance, Caching
- Domains: Backend & Architecture, Observability & Perf
- Link: https://vercel.com/blog/how-we-make-vercel-flags-fast
- Editor note: A detailed engineering account of how Vercel Flags avoids network round trips by embedding datafiles at build time, piggybacking config versions on proxy request headers, and tracking updates via a global DynamoDB timestamp, with concrete latency data.

## Protein binder design with Deep Agents and open-weight models
- Source: LangChain (Teams)
- Time: 2026-12-15T21:09:23Z (Asia/Shanghai 2026-12-16 05:09)
- Tags: AI Agent, LLM, Observability
- Domains: Observability & Perf, AI & Machine Learning
- Link: https://www.langchain.com/blog/scientific-discovery-deep-agents-langsmith-open-weight-models
- Editor note: A detailed engineering account of running long-horizon autonomous agents with open-weight models for protein binder design, covering context management, sandboxed execution, state recovery, observability, and failure debugging across multiple targets.

## A deep-dive into exactly-once ingestion in Kafka ClickPipes
- Source: ClickHouse (Teams)
- Time: 2026-12-15T20:16:52Z (Asia/Shanghai 2026-12-16 04:16)
- Tags: Distributed Systems, Data Engineering, Stream Processing
- Domains: Backend & Architecture, Data & Storage
- Link: https://clickhouse.com/blog/a-deep-dive-into-exactly-once-ingestion-in-kafka-clickpipes
- Editor note: A detailed engineering deep dive into exactly-once ingestion from Kafka to ClickHouse, covering idempotent producers, offset tracking, and deduplication trade-offs in distributed systems.

## How EOS built an AI agent for field service
- Source: Databricks Blog (Teams)
- Time: 2026-12-15T20:00:00Z (Asia/Shanghai 2026-12-16 04:00)
- Tags: AI Agent, AI Engineering, Search & Indexing
- Domains: Data & Storage, AI & Machine Learning
- Link: https://www.databricks.com/blog/how-eos-built-ai-agent-field-service
- Editor note: A detailed engineering account of building a field-service AI agent, covering multi-source data governance, hybrid retrieval with reranking, part-number verification, and citation grounding, with transferable lessons for other teams.

## Horizontal autoscaling in ClickHouse Cloud: follow demand in fewer steps
- Source: ClickHouse (Teams)
- Time: 2026-12-15T18:59:43Z (Asia/Shanghai 2026-12-16 02:59)
- Tags: Capacity & HA, Distributed Systems, Performance
- Domains: Backend & Architecture, Observability & Perf
- Link: https://clickhouse.com/blog/horizontal-autoscaling-in-clickhouse-cloud
- Editor note: A detailed engineering account of ClickHouse Cloud's horizontal autoscaling design, including scale-out versus scale-up latency trade-offs, the multi-signal two-window replica-count algorithm, and the connection-reuse pitfall that leaves new replicas idle.

## Isolating, observing and controlling AI agents
- Source: Netflix TechBlog (Teams)
- Time: 2026-12-15T18:05:53Z (Asia/Shanghai 2026-12-16 02:05)
- Tags: AI Agent, Security, Platform Engineering
- Domains: Infra & Cloud Native, AI & Machine Learning, Eng & Security
- Link: https://netflixtechblog.com/isolating-observing-and-controlling-ai-agents-c8f6e4c505e7?source=rss----2615bd06b42e---4
- Editor note: Netflix details a layered sandboxing design for AI agents using bubblewrap and seatbelt, with a MITM proxy for identity and policy enforcement, and candidly discusses the security-versus-productivity tradeoffs and rollout strategy.

## How Netflix Sees Inside GenAI Requests
- Source: Netflix TechBlog (Teams)
- Time: 2026-12-15T18:05:43Z (Asia/Shanghai 2026-12-16 02:05)
- Tags: Observability, AI Engineering, System Design
- Domains: Backend & Architecture, Observability & Perf, AI & Machine Learning
- Link: https://netflixtechblog.com/how-netflix-sees-inside-genai-requests-09a835d6335a?source=rss----2615bd06b42e---4
- Editor note: Netflix details the architecture trade-offs behind capturing GenAI request and response payloads at the Envoy proxy layer, covering multimodal payload sizes, streaming response assembly, and the move from on-host capture to a dedicated logging cluster.

## Introducing IDecisionClient (experimental): Ask AI models for decisions in .NET
- Source: .NET (Teams)
- Time: 2026-12-15T18:05:00Z (Asia/Shanghai 2026-12-16 02:05)
- Tags: AI Engineering, LLM, API Design
- Domains: Backend & Architecture, AI & Machine Learning
- Link: https://devblogs.microsoft.com/dotnet/decisions-dotnet-preview/
- Editor note: Introduces the experimental IDecisionClient abstraction for probability-based decision models in .NET, with practical guidance on local models, abstention handling, and tool integration.

## NVIDIA Kumo-Labs Tabular Language Prediction Model Brings Tabular In-Context Learning to LLMs
- Source: Hugging Face (Teams)
- Time: 2026-12-15T18:00:53Z (Asia/Shanghai 2026-12-16 02:00)
- Tags: AI Engineering, LLM, Machine Learning
- Domains: AI & Machine Learning
- Link: https://huggingface.co/blog/nvidia/nvidia-kumo-labs-tabular-language-prediction-model
- Editor note: It details a multimodal architecture that couples a tabular foundation model encoder with an LLM, covering projector design, LoRA training, synthetic alignment data, and context-window compression trade-offs.

## LLM Evals in Production for AI Agents: Scores to SLOs
- Source: Honeycomb (Teams)
- Time: 2026-12-15T17:18:43Z (Asia/Shanghai 2026-12-16 01:18)
- Tags: AI Engineering, AI Agent, Observability
- Domains: Observability & Perf, AI & Machine Learning
- Link: https://www.honeycomb.io/blog/turn-llm-evals-in-production-into-slos
- Editor note: A substantive engineering piece on multi-level production LLM evals for AI agents and how to turn eval scores into SLOs, grounded in real failure modes and the limits of offline testing.

## Query Google Maps Platform Geospatial Analytics in BigQuery with AI agents and skills
- Source: Google Cloud Blog (Teams)
- Time: 2026-12-15T17:00:00Z (Asia/Shanghai 2026-12-16 01:00)
- Tags: AI Agent, AI Engineering, Data Engineering
- Domains: Data & Storage, AI & Machine Learning
- Link: https://cloud.google.com/blog/products/data-analytics/build-geospatial-ai-agents-with-adk-skills-on-google-cloud/
- Editor note: A detailed engineering walkthrough of building geospatial AI agents with ADK, covering skill packaging, domain-isolated RAG, SQL-to-multimodal chaining, and spatial visualization tooling.

## Optimizing token usage with semantic caching
- Source: Google Cloud Blog (Teams)
- Time: 2026-12-15T17:00:00Z (Asia/Shanghai 2026-12-16 01:00)
- Tags: AI Engineering, Caching, LLM
- Domains: Backend & Architecture, AI & Machine Learning
- Link: https://cloud.google.com/blog/products/databases/semantic-caching-with-memorystore-for-valkey-on-google-cloud/
- Editor note: It explains how semantic caching works, outlines a reference architecture, and reports benchmark results on latency, hit rate, and token savings, offering transferable engineering detail beyond a basic product tutorial.

## How Snap cut reinforcement learning time 2.7x on GKE — with the same GPUs
- Source: Google Cloud Blog (Teams)
- Time: 2026-12-15T17:00:00Z (Asia/Shanghai 2026-12-16 01:00)
- Tags: Performance, Kubernetes, AI Engineering
- Domains: Infra & Cloud Native, Observability & Perf, AI & Machine Learning
- Link: https://cloud.google.com/blog/products/media-entertainment/same-gpus-27x-faster-how-snap-accelerated-recommendation-rl-with-gke/
- Editor note: A concrete performance-engineering case study that profiles two real bottlenecks in recommendation RL training—redundant shared-input computation and Ray head-pod CPU throttling—and quantifies the gains with same-day paired A/B benchmarks on identical GPUs.

## How GitHub Copilot Fusion can save energy on coding agent tasks
- Source: GitHub Blog (Teams)
- Time: 2026-12-15T16:00:00Z (Asia/Shanghai 2026-12-16 00:00)
- Tags: AI Engineering, AI Agent, LLM
- Domains: AI & Machine Learning
- Link: https://blog.github.com/ai-and-ml/github-copilot/how-github-copilot-fusion-can-save-energy-on-coding-agent-tasks/
- Editor note: A detailed analysis of how multi-model orchestration in Copilot Fusion cuts token usage and estimated energy per coding-agent attempt, with explicit methodology, token breakdowns, and uncertainty ranges.
