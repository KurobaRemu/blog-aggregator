# Engineering Blogs · Daily · 2026-12-18

Generated: 2026-12-17T18:50:43Z (Asia/Shanghai 2026-12-18 02:50)
Count: 12
snapshot_id: 9b2a8a65d5842a0d
Editor notes are in English.

## How we built a composable clinical data layer at Merck & Co., Inc.
- Source: AWS Architecture Blog (Teams)
- Time: 2026-12-17T18:37:53Z (Asia/Shanghai 2026-12-18 02:37)
- Tags: System Design, Serverless, Data Engineering
- Domains: Backend & Architecture, Data & Storage, Infra & Cloud Native
- Link: https://aws.amazon.com/blogs/architecture/how-we-built-a-composable-clinical-data-layer-at-merck-co-inc/
- Editor note: A detailed architecture case study on building a composable, specification-driven clinical data layer with serverless orchestration, capability discovery, and traceability trade-offs.

## How we upgraded thousands of databases to MySQL 8.4 at Databricks
- Source: Databricks Blog (Teams)
- Time: 2026-12-17T18:30:00Z (Asia/Shanghai 2026-12-18 02:30)
- Tags: Databases, MySQL, SRE
- Domains: Data & Storage, Infra & Cloud Native
- Link: https://www.databricks.com/blog/how-we-upgraded-thousands-databases-mysql-84-databricks
- Editor note: A detailed engineering account of upgrading thousands of MySQL instances across 70+ regions and three clouds, covering a Temporal-based durable upgrade control plane, switchover optimization for write-heavy databases, reverse replication for emergency recovery, and using coding agents to compress compatibility remediation.

## The Most Underestimated Dataset In Your Data Estate
- Source: Databricks Blog (Teams)
- Time: 2026-12-17T18:00:00Z (Asia/Shanghai 2026-12-18 02:00)
- Tags: AI Engineering, AI Agent, Observability
- Domains: Observability & Perf, AI & Machine Learning
- Link: https://www.databricks.com/blog/most-underestimated-dataset-your-data-estate
- Editor note: It makes a substantive engineering case for treating AI agent traces as governed first-class data, covering retention trade-offs, evaluation loops, and compounding storage and governance costs.

## Granite Switch 4.1.2: Augmenting Frontier Models with Granite Switch
- Source: Hugging Face (Teams)
- Time: 2026-12-17T17:52:43Z (Asia/Shanghai 2026-12-18 01:52)
- Tags: AI Engineering, LLM, AI Agent
- Domains: AI & Machine Learning
- Link: https://huggingface.co/blog/ibm-granite/granite-switch-4-1-2
- Editor note: It details the retrained Decision adapter, a production routing deployment at AskIBM with measured latency and accuracy trade-offs, and an MCP-based pattern for augmenting frontier models with focused agent functions.

## Flexible Floating Point Precision and Analysis in CCCL
- Source: NVIDIA Developer (Teams)
- Time: 2026-12-17T17:39:15Z (Asia/Shanghai 2026-12-18 01:39)
- Tags: C/C++, Performance, Compilers & Runtimes
- Domains: Observability & Perf, Languages & Systems
- Link: https://developer.nvidia.com/blog/flexible-floating-point-precision-and-analysis-in-cccl/
- Editor note: It explains the precision-performance trade-offs of float-float, double-double, and integer-based FP64 emulation in CCCL, with code examples and analysis tooling for matching application error tolerances.

## Put chaos on a schedule: Automating fault experiments with Cloud Workflows
- Source: Google Cloud Blog (Teams)
- Time: 2026-12-17T17:00:00Z (Asia/Shanghai 2026-12-18 01:00)
- Tags: SRE, Observability, Serverless
- Domains: Infra & Cloud Native, Observability & Perf
- Link: https://cloud.google.com/blog/products/devops-sre/automate-fault-experiments-with-cloud-workflows/
- Editor note: It details a five-stage Cloud Workflows orchestration for scheduled chaos experiments, including PromQL-based circuit breaking and automated rollback, offering transferable reliability engineering practice.

## 1M sandboxes in under 28 seconds: Scaling Agent Substrate on GKE for RL
- Source: Google Cloud Blog (Teams)
- Time: 2026-12-17T17:00:00Z (Asia/Shanghai 2026-12-18 01:00)
- Tags: Kubernetes, AI Engineering, Performance
- Domains: Infra & Cloud Native, Observability & Perf, AI & Machine Learning
- Link: https://cloud.google.com/blog/topics/ai-infrastructure/scaling-agent-substrate-on-gke-1m-rl-sandboxes-in-28s/
- Editor note: It details the architecture and trade-offs behind scaling a million concurrent RL sandboxes on GKE, covering control-plane design, on-demand image streaming, tail latency, and durable isolation.

## From 24 hours to 6 seconds: Support agents with ADK and Cloud SQL
- Source: Google Cloud Blog (Teams)
- Time: 2026-12-17T17:00:00Z (Asia/Shanghai 2026-12-18 01:00)
- Tags: AI Engineering, Databases, Event-Driven
- Domains: Backend & Architecture, Data & Storage, AI & Machine Learning
- Link: https://cloud.google.com/blog/topics/developers-practitioners/from-24-hours-to-6-seconds-support-agents-with-adk-and-cloud-sql/
- Editor note: A detailed architecture walkthrough of replacing batch-crawled RAG with an event-driven pipeline, including per-stage latency budgets, AST-based chunking, and in-database vector indexing.

## Ground Agents in Business Context with NVIDIA Auto-Ontology
- Source: NVIDIA Developer (Teams)
- Time: 2026-12-17T17:00:00Z (Asia/Shanghai 2026-12-18 01:00)
- Tags: AI Agent, AI Engineering, SQL
- Domains: Data & Storage, AI & Machine Learning
- Link: https://developer.nvidia.com/blog/ground-agents-in-business-context-with-nvidia-auto-ontology/
- Editor note: It presents a concrete engineering approach to grounding analytics agents in reusable business semantics, covering ontology generation from schema metadata, MCP/REST integration, accuracy evaluation, and cross-platform exchange with benchmark results.

## How AI Protected helps creators share their work with an invisible watermark
- Source: Dropbox Tech (Teams)
- Time: 2026-12-17T17:00:00Z (Asia/Shanghai 2026-12-18 01:00)
- Tags: AI Engineering, Machine Learning
- Domains: AI & Machine Learning
- Link: https://dropbox.tech/machine-learning/how-ai-protected-helps-creators-share-work-invisible-watermark
- Editor note: A detailed engineering account of designing bounded adversarial perturbations for invisible watermarks and evaluating them against LoRA fine-tuning, with concrete tradeoffs between imperceptibility and protection strength.

## Controlling and Tracing Durable Simulation Agents with OpenShell and NVIDIA NeMo Relay
- Source: NVIDIA Developer (Teams)
- Time: 2026-12-17T16:00:00Z (Asia/Shanghai 2026-12-18 00:00)
- Tags: AI Agent, AI Engineering, Observability
- Domains: Observability & Perf, AI & Machine Learning
- Link: https://developer.nvidia.com/blog/controlling-and-tracing-durable-simulation-agents-with-nvidia-openshell-and-nvidia-nemo-relay/
- Editor note: It details a reference architecture for long-running simulation agents, covering sandboxed code execution, durable Temporal workflows, call tracing, and physics-based validation with concrete engineering trade-offs.

## Cut Diffusion Model Latency on RTX GPUs with Torch-TensorRT-RTX
- Source: NVIDIA Developer (Teams)
- Time: 2026-12-17T16:00:00Z (Asia/Shanghai 2026-12-18 00:00)
- Tags: Performance, AI Engineering, Python
- Domains: Observability & Perf, AI & Machine Learning, Languages & Systems
- Link: https://developer.nvidia.com/blog/cut-diffusion-model-latency-on-rtx-gpus-with-torch-tensorrt-rtx/
- Editor note: A concrete inference-optimization walkthrough that exports and compiles a diffusion denoising transformer into a TensorRT RTX engine, covering FP8 quantization, activation calibration, and measured latency and memory gains.
