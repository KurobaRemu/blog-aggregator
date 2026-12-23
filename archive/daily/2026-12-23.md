# 工程博客聚合 · 日报 · 2026-12-23

生成时间：2026-12-23T08:23:02Z（北京时间 2026-12-23 16:23）
篇数：10
snapshot_id：0cb4d41e539c4341

## 构建持久化 Agent
- 来源：LangChain（公司团队）
- 时间：2026-12-23T00:58:55Z（北京时间 2026-12-23 08:58）
- 标签：AI Agent, AI工程, LLM
- 领域：AI 与机器学习
- 链接：https://www.langchain.com/blog/building-persistent-agents
- 原题：Building Persistent Agents
- 编辑理由：LangChain 关于持久化 Agent 架构的白皮书，系统讨论了设计行为、可观测行为与治理行为三层框架及运行时基础设施，属于有深度的 AI 工程架构文章。

## OceanLake 引擎：从设计理念到关键应用场景
- 来源：OceanBase（公司团队）
- 时间：2026-12-23T00:00:00Z（仅日期，北京时间 2026-12-23）
- 标签：系统设计, 数据工程, AI工程
- 领域：后端与架构, 数据与存储, AI 与机器学习
- 链接：https://www.oceanbase.com/blog/oceanlake-multimodal-tables
- 编辑理由：文章深入阐述了多模态数据引擎在对象存储冷热分层、表与文件双访问路径、事务与批量计算协同上的设计取舍，并给出 Agent 数据底座、多模态湖库和实时湖仓三类落地场景，具备可迁移的架构经验。

## QyrusAI 如何借助 Amazon Bedrock AgentCore 将移动测试成本降低 79%
- 来源：AWS Architecture Blog（公司团队）
- 时间：2026-12-22T21:07:23Z（北京时间 2026-12-23 05:07）
- 标签：AI Agent, 测试工程, AWS
- 领域：基础设施与云原生, AI 与机器学习, 工程效能与安全
- 链接：https://aws.amazon.com/blogs/architecture/how-qyrusai-lowered-mobile-testing-costs-by-79-with-amazon-bedrock-agentcore/
- 原题：How QyrusAI lowered mobile testing costs by 79% with Amazon Bedrock AgentCore
- 编辑理由：文章详细介绍了基于 Amazon Bedrock AgentCore 与 AWS Device Farm 构建移动端 AI 测试代理的架构设计、长会话隔离、证据留存与成本优化取舍，具备可迁移的工程细节。

## 推出 Autonomous WAF：攻击藏在模式之中
- 来源：Cloudflare（公司团队）
- 时间：2026-12-22T20:50:57Z（北京时间 2026-12-23 04:50）
- 标签：安全, AI工程, 可观测性
- 领域：可观测性与性能, AI 与机器学习, 工程效能与安全
- 链接：https://blog.cloudflare.com/autonomous-waf/
- 原题：Introducing Autonomous WAF: The attack is in the pattern
- 编辑理由：文章深入介绍了基于跨请求时序与基线对比的有状态 WAF 检测架构，包含启发式、统计、ML 与 LLM 多阶段判定流程及真实攻击模式分析，具备可迁移的工程细节。

## 我们如何为 Cloudflare Realtime 构建 UDP 洪水防护
- 来源：Cloudflare（公司团队）
- 时间：2026-12-22T18:28:16Z（北京时间 2026-12-23 02:28）
- 标签：网络与协议, 安全, 性能优化
- 领域：基础设施与云原生, 可观测性与性能, 工程效能与安全
- 链接：https://blog.cloudflare.com/dos-protection-stun-turn/
- 原题：How we built UDP flood protection for Cloudflare Realtime
- 编辑理由：文章深入介绍了在边缘节点用 eBPF 构建低延迟 UDP 洪水防护的工程实现与取舍，属于有技术细节的系统设计实践。

## 一线经验：防御 AI 驱动的网络攻击
- 来源：Cloudflare（公司团队）
- 时间：2026-12-22T17:10:18Z（北京时间 2026-12-23 01:10）
- 标签：安全, AI Agent, 事故复盘
- 领域：可观测性与性能, AI 与机器学习, 工程效能与安全
- 链接：https://blog.cloudflare.com/defending-against-ai-powered-cyber-attacks/
- 原题：Lessons from the front lines: Defending against AI-powered cyber attacks
- 编辑理由：基于真实入侵事件的攻击链复盘，详细展示了 AI Agent 如何利用错误信息迭代绕过防护，并给出非生产环境与业务逻辑漏洞的防御要点，具备可迁移的工程价值。

## 我对所有 TLA+ 模型检查器开发者的挑战
- 来源：Hillel Wayne（个人博客）
- 时间：2026-12-22T17:07:43Z（北京时间 2026-12-23 01:07）
- 标签：测试工程, 编译器与运行时, 软件工程
- 领域：编程语言与底层, 工程效能与安全
- 链接：https://buttondown.com/hillelwayne/archive/my-challenge-to-everyone-making-tla-model-checkers/
- 原题：My challenge to everyone making TLA+ model checkers
- 编辑理由：文章深入讨论了 TLA+ 模型检查器在正确性验证之外可扩展的语义特性，如细化映射、时序算子、实数与实时约束，属于有技术深度的形式化验证工程分析。

## Postgres 严格 overcommit 的经验教训
- 来源：ClickHouse（公司团队）
- 时间：2026-12-22T16:34:02Z（北京时间 2026-12-23 00:34）
- 标签：PostgreSQL, Linux, SRE
- 领域：数据与存储, 基础设施与云原生
- 链接：https://clickhouse.com/blog/lessons-from-strict-overcommit-on-postgres
- 原题：Lessons From Strict Overcommit on Postgres
- 编辑理由：文章详细记录了在 Postgres 上启用严格内存 overcommit 后遇到的真实故障、排查过程与取舍，包含 Ruby 启动内存映射、pg_tokenizer 预加载导致 fork 失败等可迁移的工程经验。

## 构建 The Spark：为 WebGPU 重建的可组合粒子系统
- 来源：Codrops（公司团队）
- 时间：2026-12-22T16:20:18Z（北京时间 2026-12-23 00:20）
- 标签：前端工程, 性能优化, JavaScript
- 领域：可观测性与性能, 编程语言与底层, 前端与客户端
- 链接：https://tympanus.net/codrops/2026/12/22/the-spark/
- 原题：Building The Spark: A Composable Particle System, Rebuilt for WebGPU
- 编辑理由：文章深入介绍了基于 WebGPU 与 TSL 重建粒子系统的工程实践，涵盖计算着色器模块化、共享粒子池与多发射器设计等可迁移的架构取舍。

## 如果你的数据分析 Agent 能在请求之间学习会怎样？
- 来源：GitHub Blog（公司团队）
- 时间：2026-12-22T16:00:00Z（北京时间 2026-12-23 00:00）
- 标签：AI工程, AI Agent, LLM
- 领域：AI 与机器学习
- 链接：https://blog.github.com/ai-and-ml/github-copilot/qubot-season-two-how-githubs-in-house-analytics-agent-learned-to-dream/
- 原题：What if your data analytics agent can learn in between requests?
- 编辑理由：文章详细介绍了 GitHub 内部数据分析 Agent 的两条自动学习闭环：从查询历史构建可检索查询库、从会话日志中提炼失败模式并自动提 PR，包含过滤、指纹归一化、质量评分与离线评测等工程细节，属于有取舍分析的 AI 工程实践。
