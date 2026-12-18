# 工程博客聚合 · 日报 · 2026-12-18

生成时间：2026-12-18T07:47:31Z（北京时间 2026-12-18 15:47）
篇数：22
snapshot_id：11dfc734c03e0d90

## 通过搜索优化加速湖仓中的全文搜索
- 来源：Databricks Blog（公司团队）
- 时间：2026-12-18T05:30:30Z（北京时间 2026-12-18 13:30）
- 标签：搜索与索引, 性能优化, 数据工程
- 领域：数据与存储, 可观测性与性能
- 链接：https://www.databricks.com/blog/accelerating-full-text-search-lakehouse-search-optimization
- 原题：Accelerating Full-Text Search in the Lakehouse with Search Optimization
- 编辑理由：文章深入介绍了湖仓中全文搜索优化的设计取舍：选择性模式匹配、索引自动维护与正确性保证，并给出可迁移的查询加速实践。

## NVIDIA Nemotron 3.5 Transcribe 的阿拉伯语 ASR：提示词语言为何重要
- 来源：Hugging Face（公司团队）
- 时间：2026-12-18T05:00:13Z（北京时间 2026-12-18 13:00）
- 标签：AI工程, 机器学习
- 领域：AI 与机器学习
- 链接：https://huggingface.co/blog/nvidia/nemotron-transcribe-arabic-prompts
- 原题：Arabic ASR with NVIDIA Nemotron 3.5 Transcribe: Why the Prompt Language Matters
- 编辑理由：文章通过控制变量的对照实验量化了指令语言与措辞对阿拉伯语 ASR 词错误率的影响，并给出可复现的评测细节与误差来源分析，属于有深入技术细节的 AI 工程实践。

## 为 coding agent 构建 CLI
- 来源：LangChain（公司团队）
- 时间：2026-12-18T01:36:49Z（北京时间 2026-12-18 09:36）
- 标签：AI Agent, AI工程, API设计
- 领域：后端与架构, AI 与机器学习
- 链接：https://www.langchain.com/blog/building-a-cli-for-coding-agents
- 原题：Building a CLI for coding agents
- 编辑理由：文章详细阐述了为 coding agent 重新设计 CLI 的工程取舍，包括结构化退出码、幂等重试、可预测接口与多步调试命令，并给出 token 消耗对比数据，具有可迁移的实践经验。

## 别让一个 NPU 拖垮你的 MoE 集群：深入 vLLM Ascend 的异步 EPLB
- 来源：vLLM（公司团队）
- 时间：2026-12-18T00:00:00Z（仅日期，北京时间 2026-12-18）
- 标签：AI工程, 性能优化, 分布式系统
- 领域：后端与架构, 可观测性与性能, AI 与机器学习
- 链接：https://vllm.ai/blog/2026-12-18-vllm-ascend-eplb
- 原题：Don't Let One NPU Stall Your MoE Cluster: Inside vLLM Ascend's Async EPLB
- 编辑理由：文章深入剖析了 vLLM Ascend 在 MoE 集群中实现异步 EPLB 的工程方案，涵盖负载均衡策略、NPU 间权重迁移与图重放兼容性等具体取舍，具有可迁移的实践经验。

## 我们如何在每次 Lakebase Postgres 提交背后替换 Paxos 仲裁
- 来源：Databricks Blog（公司团队）
- 时间：2026-12-17T22:04:44Z（北京时间 2026-12-18 06:04）
- 标签：分布式系统, 数据库, PostgreSQL
- 领域：后端与架构, 数据与存储
- 链接：https://www.databricks.com/blog/how-we-swap-paxos-quorum-behind-every-lakebase-postgres-commit
- 原题：How we swap the Paxos quorum behind every Lakebase Postgres commit
- 编辑理由：深入讲解在持续写入下用联合共识替换 Paxos 仲裁成员的工程设计与取舍，涉及 WAL 持久性、成员变更顺序和存储控制器协调，具有可迁移的分布式系统经验。

## 为 Postgres 托管磁盘推出 Jolt
- 来源：ClickHouse（公司团队）
- 时间：2026-12-17T21:24:13Z（北京时间 2026-12-18 05:24）
- 标签：数据库, 性能优化, Linux
- 领域：数据与存储, 基础设施与云原生, 可观测性与性能
- 链接：https://clickhouse.com/blog/introducing-jolt-for-postgres-managed-disks
- 原题：Introducing Jolt for Postgres Managed Disks
- 编辑理由：文章深入介绍了自研的 Jolt 设备映射模块如何用 NVMe 作为托管磁盘的写回缓存，并给出与裸 NVMe、RDS 的 pgbench 对比数据及一致性设计取舍，属于有实质技术细节的存储与数据库工程实践。

## 你的第一个 AI 产品应该包含什么
- 来源：8th Light（公司团队）
- 时间：2026-12-17T20:00:00Z（北京时间 2026-12-18 04:00）
- 标签：AI工程, 可观测性, 软件工程
- 领域：可观测性与性能, AI 与机器学习, 工程效能与安全
- 链接：https://8thlight.com/insights/first-ai-product
- 原题：What your first AI product should include
- 编辑理由：文章结合真实项目经验，系统讨论了首个 AI 产品在指标定义、数据新鲜度、可追溯性与成本核算上的工程取舍，具有可迁移的实践经验。

## 超越检索：用 Databricks 与 NVIDIA 提升文档推理能力
- 来源：Databricks Blog（公司团队）
- 时间：2026-12-17T20:00:00Z（北京时间 2026-12-18 04:00）
- 标签：AI工程, AI Agent, LLM
- 领域：AI 与机器学习
- 链接：https://www.databricks.com/blog/beyond-retrieval-improving-document-reasoning-databricks-and-nvidia
- 原题：Beyond retrieval: Improving document reasoning with Databricks and NVIDIA
- 编辑理由：文章详细介绍了提升文档推理能力的三种工程方法（上下文索引、领域指令、持久化 Python 执行），并给出消融实验数据与量化收益，属于有技术深度的 AI 工程实践。

## 为 Molmo 3 在 vLLM 中增加分割与无文本指向能力
- 来源：Hugging Face（公司团队）
- 时间：2026-12-17T19:24:18Z（北京时间 2026-12-18 03:24）
- 标签：AI工程, LLM, 系统设计
- 领域：后端与架构, AI 与机器学习
- 链接：https://huggingface.co/blog/allenai/molmo3-vllm
- 原题：Adding segmentation and text-free pointing to vLLM for Molmo 3
- 编辑理由：文章详细记录了将 Molmo 3 的指向与分割头移植进 vLLM 推理管线的工程改造，涉及多模态模型管线扩展、元数据传递与注意力头集成等具体技术取舍，具有可迁移的实践经验。

## 我们如何在 Merck & Co., Inc. 构建可组合的临床数据层
- 来源：AWS Architecture Blog（公司团队）
- 时间：2026-12-17T18:37:53Z（北京时间 2026-12-18 02:37）
- 标签：系统设计, Serverless, 数据工程
- 领域：后端与架构, 数据与存储, 基础设施与云原生
- 链接：https://aws.amazon.com/blogs/architecture/how-we-built-a-composable-clinical-data-layer-at-merck-co-inc/
- 原题：How we built a composable clinical data layer at Merck & Co., Inc.
- 编辑理由：文章详细介绍了默克临床数据层的架构设计，包括能力解耦、元数据发现、规格驱动编排与可追溯性等工程取舍，具有可迁移的实践经验。

## 我们如何在 Databricks 将数千个数据库升级到 MySQL 8.4
- 来源：Databricks Blog（公司团队）
- 时间：2026-12-17T18:30:00Z（北京时间 2026-12-18 02:30）
- 标签：数据库, MySQL, SRE
- 领域：数据与存储, 基础设施与云原生
- 链接：https://www.databricks.com/blog/how-we-upgraded-thousands-databases-mysql-84-databricks
- 原题：How we upgraded thousands of databases to MySQL 8.4 at Databricks
- 编辑理由：文章详细复盘了在 70+ 区域、多云环境下将数千个 MySQL 实例升级到 8.4 的工程实践，涵盖基于 Temporal 的持久化升级控制面、写密集库切换优化、反向复制应急恢复验证，以及用编码代理压缩兼容性修复成本，具备可迁移的取舍与经验。

## 数据资产中最被低估的数据集
- 来源：Databricks Blog（公司团队）
- 时间：2026-12-17T18:00:00Z（北京时间 2026-12-18 02:00）
- 标签：AI工程, AI Agent, 可观测性
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://www.databricks.com/blog/most-underestimated-dataset-your-data-estate
- 原题：The Most Underestimated Dataset In Your Data Estate
- 编辑理由：文章深入讨论了 AI Agent trace 数据作为一等数据资产的工程价值，涵盖保留策略、治理、评估闭环与容量增长分析，具有可迁移的实践经验。

## Granite Switch 4.1.2：用 Granite Switch 增强前沿模型
- 来源：Hugging Face（公司团队）
- 时间：2026-12-17T17:52:43Z（北京时间 2026-12-18 01:52）
- 标签：AI工程, LLM, AI Agent
- 领域：AI 与机器学习
- 链接：https://huggingface.co/blog/ibm-granite/granite-switch-4-1-2
- 原题：Granite Switch 4.1.2: Augmenting Frontier Models with Granite Switch
- 编辑理由：文章详细介绍了 Granite Switch 4.1.2 的决策适配器训练目标改进、在 AskIBM 生产路由场景中的延迟与准确率对比，以及通过 MCP 为前沿模型提供澄清、幻觉检测等工具调用的工程实践，包含可迁移的架构与性能细节。

## CCCL 中灵活的浮点精度与分析
- 来源：NVIDIA Developer（公司团队）
- 时间：2026-12-17T17:39:15Z（北京时间 2026-12-18 01:39）
- 标签：C/C++, 性能优化, 编译器与运行时
- 领域：可观测性与性能, 编程语言与底层
- 链接：https://developer.nvidia.com/blog/flexible-floating-point-precision-and-analysis-in-cccl/
- 原题：Flexible Floating Point Precision and Analysis in CCCL
- 编辑理由：文章深入介绍了 CCCL 中 float-float、double-double 与整数模拟 FP64 的精度与性能取舍，并给出代码示例和精度分析工具，属于有技术细节的工程实践。

## 把混沌实验排上日程：用 Cloud Workflows 自动化故障实验
- 来源：Google Cloud Blog（公司团队）
- 时间：2026-12-17T17:00:00Z（北京时间 2026-12-18 01:00）
- 标签：SRE, 可观测性, Serverless
- 领域：基础设施与云原生, 可观测性与性能
- 链接：https://cloud.google.com/blog/products/devops-sre/automate-fault-experiments-with-cloud-workflows/
- 原题：Put chaos on a schedule: Automating fault experiments with Cloud Workflows
- 编辑理由：文章详细说明了如何用 Cloud Workflows 编排定时混沌实验，包含五阶段生命周期、PromQL 熔断与自动回滚等可迁移的工程细节。

## 28 秒内启动 100 万个沙箱：为强化学习扩展 GKE 上的 Agent Substrate
- 来源：Google Cloud Blog（公司团队）
- 时间：2026-12-17T17:00:00Z（北京时间 2026-12-18 01:00）
- 标签：Kubernetes, AI工程, 性能优化
- 领域：基础设施与云原生, 可观测性与性能, AI 与机器学习
- 链接：https://cloud.google.com/blog/topics/ai-infrastructure/scaling-agent-substrate-on-gke-1m-rl-sandboxes-in-28s/
- 原题：1M sandboxes in under 28 seconds: Scaling Agent Substrate on GKE for RL
- 编辑理由：文章深入介绍了在 GKE 上为强化学习扩展百万级沙箱的架构取舍，涵盖控制面设计、镜像流式加载、尾延迟与隔离可靠性等工程细节，具有可迁移的实践经验。

## 从 24 小时到 6 秒：基于 ADK 与 Cloud SQL 的支持智能体
- 来源：Google Cloud Blog（公司团队）
- 时间：2026-12-17T17:00:00Z（北京时间 2026-12-18 01:00）
- 标签：AI工程, 数据库, 事件驱动
- 领域：后端与架构, 数据与存储, AI 与机器学习
- 链接：https://cloud.google.com/blog/topics/developers-practitioners/from-24-hours-to-6-seconds-support-agents-with-adk-and-cloud-sql/
- 原题：From 24 hours to 6 seconds: Support agents with ADK and Cloud SQL
- 编辑理由：文章给出了从批量爬取到事件驱动 RAG 的完整架构演进，包含五个子任务的延迟预算、AST 分块与数据库内向量化等具体工程取舍，具备可迁移的实践价值。

## 用 NVIDIA Auto-Ontology 将 Agent 锚定在业务语境中
- 来源：NVIDIA Developer（公司团队）
- 时间：2026-12-17T17:00:00Z（北京时间 2026-12-18 01:00）
- 标签：AI Agent, AI工程, SQL
- 领域：数据与存储, AI 与机器学习
- 链接：https://developer.nvidia.com/blog/ground-agents-in-business-context-with-nvidia-auto-ontology/
- 原题：Ground Agents in Business Context with NVIDIA Auto-Ontology
- 编辑理由：文章详细介绍了用本体为分析型 AI Agent 提供可复用业务语义的工程方案，涵盖从数据库元数据生成草稿、通过 MCP/REST 接入、评估准确率及跨平台交换定义，并给出基准测试与取舍分析。

## AI Protected 如何通过不可见水印帮助创作者分享作品
- 来源：Dropbox Tech（公司团队）
- 时间：2026-12-17T17:00:00Z（北京时间 2026-12-18 01:00）
- 标签：AI工程, 机器学习
- 领域：AI 与机器学习
- 链接：https://dropbox.tech/machine-learning/how-ai-protected-helps-creators-share-work-invisible-watermark
- 原题：How AI Protected helps creators share their work with an invisible watermark
- 编辑理由：文章深入讲解了不可见水印的对抗性扰动设计、像素改动上限与 LoRA 微调评估之间的取舍，属于有技术细节的 AI 工程实践。

## Databricks 如何在 Omnigent 上运行 700+ 软件工厂
- 来源：Databricks Blog（公司团队）
- 时间：2026-12-17T17:00:00Z（北京时间 2026-12-18 01:00）
- 标签：AI工程, AI Agent, 平台工程
- 领域：基础设施与云原生, AI 与机器学习
- 链接：https://www.databricks.com/blog/how-databricks-runs-700-software-factories-omnigent
- 原题：How Databricks runs 700+ software factories on Omnigent
- 编辑理由：文章详细介绍了 Databricks 在 Omnigent 上运行 700+ 软件工厂的工程实践，涵盖多智能体编排模式、沙箱隔离、工作流约束与跨 harness 记忆等具体设计取舍，具有可迁移的 AI 工程经验。

## 使用 OpenShell 与 NVIDIA NeMo Relay 控制并追踪持久化仿真 Agent
- 来源：NVIDIA Developer（公司团队）
- 时间：2026-12-17T16:00:00Z（北京时间 2026-12-18 00:00）
- 标签：AI Agent, AI工程, 可观测性
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://developer.nvidia.com/blog/controlling-and-tracing-durable-simulation-agents-with-nvidia-openshell-and-nvidia-nemo-relay/
- 原题：Controlling and Tracing Durable Simulation Agents with OpenShell and NVIDIA NeMo Relay
- 编辑理由：文章详细介绍了长时运行仿真 Agent 的沙箱隔离、Temporal 持久化工作流、调用链追踪与物理仿真校验的架构取舍，具备可迁移的工程细节。

## 使用 Torch-TensorRT-RTX 降低 RTX GPU 上的扩散模型延迟
- 来源：NVIDIA Developer（公司团队）
- 时间：2026-12-17T16:00:00Z（北京时间 2026-12-18 00:00）
- 标签：性能优化, AI工程, Python
- 领域：可观测性与性能, AI 与机器学习, 编程语言与底层
- 链接：https://developer.nvidia.com/blog/cut-diffusion-model-latency-on-rtx-gpus-with-torch-tensorrt-rtx/
- 原题：Cut Diffusion Model Latency on RTX GPUs with Torch-TensorRT-RTX
- 编辑理由：文章给出了将扩散模型去噪 transformer 通过 torch.export 与 Torch-TensorRT-RTX 编译为 TensorRT RTX 引擎并接回 Diffusers 管线的完整工程流程，包含 FP8 量化、激活校准与实测加速/显存数据，属于有细节的推理性能优化实践。
