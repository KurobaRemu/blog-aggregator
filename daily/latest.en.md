# Engineering Blogs · Daily · 2026-12-17

Generated: 2026-12-17T08:05:08Z (Asia/Shanghai 2026-12-17 16:05)
Count: 10
snapshot_id: ba91812c7c7d3b3c
Editor notes are in English.

## A Lean introduction to dependent types
- Source: Eli Bendersky (Indie)
- Time: 2026-12-17T01:56:00Z (Asia/Shanghai 2026-12-17 09:56)
- Tags: Type Systems, Functional Programming
- Domains: Languages & Systems
- Link: https://eli.thegreenplace.net/2026/a-lean-introduction-to-dependent-types/
- Editor note: A clear, example-driven explanation of dependent types in Lean 4, showing how length-indexed vectors enable compile-time checks and contrasting this with Rust const generics.

## A Framework for Anonymizing Unstructured Data
- Source: Engineering at Meta (Teams)
- Time: 2026-12-17T00:30:37Z (Asia/Shanghai 2026-12-17 08:30)
- Tags: Security, AI Engineering, Data Engineering
- Domains: Data & Storage, AI & Machine Learning, Eng & Security
- Link: https://engineering.fb.com/2026/12/16/security/a-framework-for-anonymizing-unstructured-data/
- Editor note: Meta's engineering team details a six-step framework for anonymizing unstructured data, covering identifier detection, re-identification risk assessment, and residual identifiability measurement, with practical deployment trade-offs.

## Trusting the bytes: Automated formal verification at the machine code level
- Source: Amazon Science (Teams)
- Time: 2026-12-16T21:39:50Z (Asia/Shanghai 2026-12-17 05:39)
- Tags: AI Engineering, Compilers & Runtimes, Security
- Domains: AI & Machine Learning, Languages & Systems, Eng & Security
- Link: https://www.amazon.science/blog/trusting-the-bytes-automated-formal-verification-at-the-machine-code-level
- Editor note: A detailed engineering account of using LLM-generated proofs to formally verify machine-code binaries, including cross-function optimization and independent checker validation.

## How we built raven-1 to evaluate million-token agent trajectories
- Source: LangChain (Teams)
- Time: 2026-12-16T20:03:54Z (Asia/Shanghai 2026-12-17 04:03)
- Tags: AI Engineering, LLM, AI Agent
- Domains: AI & Machine Learning
- Link: https://www.langchain.com/blog/how-we-built-raven-1-million-token-trajectories
- Editor note: It details the architecture, two-stage projection-and-decision design, distillation training, and single-GPU inference optimizations behind a model built to evaluate million-token agent trajectories.

## Closing the loop from AI insights to action with one semantic model
- Source: Google Cloud Blog (Teams)
- Time: 2026-12-16T18:30:00Z (Asia/Shanghai 2026-12-17 02:30)
- Tags: AI Agent, AI Engineering, System Design
- Domains: Backend & Architecture, AI & Machine Learning
- Link: https://cloud.google.com/blog/products/data-analytics/one-semantic-model-for-insights-and-actions/
- Editor note: It offers a substantive engineering design for safely closing the loop from AI insights to actions, detailing how a shared semantic model can constrain inputs, declare impact, enforce deterministic rules, and support reversibility.

## How Moloco processes 1 trillion bid requests with Google Cloud’s borderless Lakehouse
- Source: Google Cloud Blog (Teams)
- Time: 2026-12-16T17:00:00Z (Asia/Shanghai 2026-12-17 01:00)
- Tags: Data Engineering, Performance, System Design
- Domains: Backend & Architecture, Data & Storage, Observability & Perf
- Link: https://cloud.google.com/blog/products/data-analytics/moloco-scales-data-pipelines-with-borderless-lakehouse/
- Editor note: A detailed engineering account of re-architecting petabyte-scale ad bid pipelines onto an Iceberg lakehouse, covering storage-compute decoupling, idempotent partition commits, OOM mitigation, and join optimization trade-offs.

## Connect Gemini agents to any Oracle database with ADK, MCP, and A2UI
- Source: Google Cloud Blog (Teams)
- Time: 2026-12-16T17:00:00Z (Asia/Shanghai 2026-12-17 01:00)
- Tags: AI Agent, AI Engineering, Networking
- Domains: Infra & Cloud Native, AI & Machine Learning
- Link: https://cloud.google.com/blog/topics/developers-practitioners/connect-agents-to-any-oracle-database-with-adk-mcp-and-a2ui/
- Editor note: It presents a concrete multi-agent architecture with ADK, A2A, and MCP, and explains the trade-offs among five MCP transport options under real production network boundaries such as VPCs, WAFs, and IAM.

## Which ADK runtime control to choose and when
- Source: Google Cloud Blog (Teams)
- Time: 2026-12-16T17:00:00Z (Asia/Shanghai 2026-12-17 01:00)
- Tags: AI Agent, AI Engineering, LLM
- Domains: AI & Machine Learning
- Link: https://cloud.google.com/blog/topics/developers-practitioners/which-adk-runtime-control-to-choose-and-when/
- Editor note: It maps common production agent failure modes to deterministic ADK runtime controls, with concrete trade-offs and guidance on when each control should be skipped.

## Making Agentic Artifact Distribution More Secure with Verifiable, OCI-Packaged Skills
- Source: NVIDIA Developer (Teams)
- Time: 2026-12-16T17:00:00Z (Asia/Shanghai 2026-12-17 01:00)
- Tags: AI Agent, Security, Platform Engineering
- Domains: Infra & Cloud Native, AI & Machine Learning, Eng & Security
- Link: https://developer.nvidia.com/blog/making-agentic-artifact-distribution-more-secure-with-verifiable-oci-packaged-skills/
- Editor note: It explains a concrete, verifiable OCI-based distribution and signing workflow for agent skills and plugins, with enough implementation detail to be useful for supply-chain security work.

## Streaming Market Data at Scale with NVIDIA Holoscan Finance
- Source: NVIDIA Developer (Teams)
- Time: 2026-12-16T17:00:00Z (Asia/Shanghai 2026-12-17 01:00)
- Tags: Stream Processing, Performance, Data Engineering
- Domains: Data & Storage, Observability & Perf
- Link: https://developer.nvidia.com/blog/streaming-market-data-at-scale-with-nvidia-holoscan-finance/
- Editor note: It details a GPU streaming market-data pipeline with FIX SBE decoding, rolling risk analytics, backpressure-aware execution graph design, and numerical validation against CPU references.
