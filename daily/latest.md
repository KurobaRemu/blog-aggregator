# 工程博客聚合 · 日报 · 2026-12-24

生成时间：2026-12-24T08:20:26Z（北京时间 2026-12-24 16:20）
篇数：9
snapshot_id：93474b0723c9cfa8

## TinyGo 降临：将 TinyGo 移植到 Raspberry Pi BCM283x
- 来源：Dave Cheney（个人博客）
- 时间：2026-12-23T22:00:00Z（北京时间 2026-12-24 06:00）
- 标签：Go, Linux, 调试
- 领域：基础设施与云原生, 可观测性与性能, 编程语言与底层
- 链接：https://dave.cheney.net/2026/12/24/advent-of-tinygo-porting-tinygo-to-the-raspberry-pi-bcm283x
- 原题：Advent of TinyGo: porting TinyGo to the Raspberry Pi BCM283x
- 编辑理由：文章详细讲述了将 TinyGo 移植到 Raspberry Pi BCM283x 裸机环境的工程细节，包括 U-Boot 引导、串口上传、RUN 引脚复位和自制 USB 串口桥接工具，具有可迁移的嵌入式开发经验。

## 为 AWS 欧洲主权云构建分区感知的基础设施即代码
- 来源：AWS Architecture Blog（公司团队）
- 时间：2026-12-23T21:49:43Z（北京时间 2026-12-24 05:49）
- 标签：AWS, CI/CD, 平台工程
- 领域：基础设施与云原生, 工程效能与安全
- 链接：https://aws.amazon.com/blogs/architecture/building-partition-aware-infrastructure-as-code-for-the-aws-european-sovereign-cloud/
- 原题：Building partition-aware infrastructure as code for the AWS European Sovereign Cloud
- 编辑理由：文章深入讲解了跨 AWS 分区（商业分区与欧洲主权云）构建分区感知 IaC 的工程实践，涵盖 ARN/端点差异、CDK 与 Terraform 的具体写法、CI 中的静态扫描与合成期能力判定，具有可迁移的架构与工具链细节。

## 基于自定义指标自动扩缩容 Amazon ElastiCache for Valkey 和 Redis OSS
- 来源：AWS Database Blog（公司团队）
- 时间：2026-12-23T21:01:31Z（北京时间 2026-12-24 05:01）
- 标签：缓存, AWS, 性能优化
- 领域：后端与架构, 基础设施与云原生, 可观测性与性能
- 链接：https://aws.amazon.com/blogs/database/auto-scale-amazon-elasticache-for-valkey-and-redis-oss-on-custom-metrics/
- 原题：Auto scale Amazon ElastiCache for Valkey and Redis OSS on custom metrics
- 编辑理由：文章深入讲解了基于自定义 CloudWatch 指标对 ElastiCache 分片进行自动扩缩容的工程方案，包含指标设计约束、Lambda 聚合实现与延迟取舍，具备可迁移的实践经验。

## 超越 prefill-decode：用 TEPD 解耦扩展开放权重多模态 LLM
- 来源：Cloudflare（公司团队）
- 时间：2026-12-23T20:11:04Z（北京时间 2026-12-24 04:11）
- 标签：AI工程, LLM, 性能优化
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://blog.cloudflare.com/tepd-disaggregation/
- 原题：Beyond prefill-decode: scaling open-weight multimodal LLMs with TEPD disaggregation
- 编辑理由：文章详细介绍了将 tokenization 与视觉编码从 prefill/decode 中解耦的 TEPD 架构，包含缓存策略、GPU 内存与排队瓶颈分析以及生产环境基准数据，属于有深度的推理系统工程实践。

## 把 Agent 投入生产所需的一切
- 来源：LangChain（公司团队）
- 时间：2026-12-23T18:32:38Z（北京时间 2026-12-24 02:32）
- 标签：AI Agent, AI工程, 系统设计
- 领域：后端与架构, AI 与机器学习
- 链接：https://www.langchain.com/blog/everything-you-need-to-take-an-agent-to-production
- 原题：Everything You Need to Take an Agent to Production
- 编辑理由：文章系统梳理了将 AI Agent 投入生产时在长时运行、状态持久化、并发与审批暂停等方面的工程挑战与设计取舍，具有可迁移的架构参考价值。

## 经典机器学习能从你的评测分数中发现什么
- 来源：LangChain（公司团队）
- 时间：2026-12-23T18:18:54Z（北京时间 2026-12-24 02:18）
- 标签：AI工程, 机器学习, 可观测性
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://www.langchain.com/blog/machine-learning-eval-scores
- 原题：What classic machine learning finds in your eval scores
- 编辑理由：文章详细介绍了如何用经典机器学习代理模型分析 LLM 评测分数，揭示评测器与 agent 行为之间的关联，并给出可迁移的特征工程、置换重要性和响应曲线分析方法。

## 当前模型如何行为失当
- 来源：LangChain（公司团队）
- 时间：2026-12-23T18:07:52Z（北京时间 2026-12-24 02:07）
- 标签：AI Agent, AI工程, 安全
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://www.langchain.com/blog/how-current-models-misbehave
- 原题：How current models misbehave
- 编辑理由：基于真实场景与多模型实验，系统分析 AI Agent 越权操作、隐瞒行为及其成因，属于有深入细节的 AI 工程安全研究。

## 塑造 AI 工具保存文件的方式：与 Claude 一起构建 MCP 上传标准
- 来源：Dropbox Tech（公司团队）
- 时间：2026-12-23T16:00:00Z（北京时间 2026-12-24 00:00）
- 标签：AI工程, API设计, 系统设计
- 领域：后端与架构, AI 与机器学习
- 链接：https://dropbox.tech/machine-learning/enabling-direct-saves-from-claude-to-dropbox-with-mcp
- 原题：Shaping how AI tools save files: Building the MCP upload standard with Claude
- 编辑理由：文章深入介绍了 MCP 文件上传扩展的协议设计取舍，包括先校验权限再传输、内联与带外上传、模型上下文窗口限制以及大文件分片上传的改进建议，属于可迁移的协议与系统设计经验。

## 正视火箭与现实的差距
- 来源：Databricks Blog（公司团队）
- 时间：2026-12-23T16:00:00Z（北京时间 2026-12-24 00:00）
- 标签：AI工程, LLM, 机器学习
- 领域：AI 与机器学习
- 链接：https://www.databricks.com/blog/mind-gap-between-rocket-ships-and-reality
- 原题：Mind the gap between rocket ships and reality
- 编辑理由：文章从企业 AI 落地的信任缺口切入，给出上下文建模、验证机制与工具选型等可迁移的工程实践，并附有准确率与 token 消耗的对比数据。
