# Engineering Blogs · Daily · 2026-12-16

Generated: 2026-12-15T21:15:26Z (Asia/Shanghai 2026-12-16 05:15)
Count: 12
snapshot_id: 7d0586b659e31d1b
Editor notes are in English.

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
