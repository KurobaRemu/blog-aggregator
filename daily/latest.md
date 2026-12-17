# 工程博客聚合 · 日报 · 2026-12-18

生成时间：2026-12-17T18:50:43Z（北京时间 2026-12-18 02:50）
篇数：12
snapshot_id：9b2a8a65d5842a0d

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
