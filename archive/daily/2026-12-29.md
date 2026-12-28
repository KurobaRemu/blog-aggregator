# 工程博客聚合 · 日报 · 2026-12-29

生成时间：2026-12-28T23:40:24Z（北京时间 2026-12-29 07:40）
篇数：8
snapshot_id：2e351748e7a53628

## MAGI-2 登陆 vLLM-Omni：开源最大 MoE 扩散模型的首日支持
- 来源：vLLM（公司团队）
- 时间：2026-12-28T23:40:24Z（北京时间 2026-12-29 07:40）
- 标签：AI工程, LLM, 性能优化
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://vllm.ai/blog/2026-12-29-magi2-day0
- 原题：MAGI-2 on vLLM-Omni: Day-0 Support for OpenSource Largest MoE Diffusion Model
- 编辑理由：文章深入介绍了 482B MoE 扩散模型在 vLLM-Omni 上的并行切分、all-to-all 通信与专家量化精度取舍，并给出实测显存与延迟数据，属于有工程细节的推理系统实践。

## 用 webhook 和 AI 调试邮件
- 来源：Postmark（公司团队）
- 时间：2026-12-28T19:12:00Z（北京时间 2026-12-29 03:12）
- 标签：可观测性, 调试, 事件驱动
- 领域：后端与架构, 可观测性与性能
- 链接：https://postmarkapp.com/blog/debug-email-with-webhooks-and-ai
- 原题：Debug email with webhooks and AI
- 编辑理由：文章系统讲解了如何用 webhook 事件构建邮件可观测性，并给出七类邮件丢失原因的排查路径，具备可迁移的工程实践价值。

## 深入 WalListener：开源与技术深度解析
- 来源：ClickHouse（公司团队）
- 时间：2026-12-28T18:42:51Z（北京时间 2026-12-29 02:42）
- 标签：PostgreSQL, 数据库, Kubernetes
- 领域：数据与存储, 基础设施与云原生
- 链接：https://clickhouse.com/blog/inside-wallistener-open-source-technical-deep-dive
- 原题：Inside WalListener: Open sourcing and technical deep-dive
- 编辑理由：文章深入介绍了 WalListener 的 WAL 持久化设计、批处理与 sole-acker 模式切换的延迟/IOPS 取舍，以及在 Kubernetes 上的运行方式，属于有细节的工程架构说明。

## 为什么 overflow-x: hidden 会让 position: sticky 失效
- 来源：SitePoint（公司团队）
- 时间：2026-12-28T17:34:30Z（北京时间 2026-12-29 01:34）
- 标签：CSS, 前端工程, 调试
- 领域：可观测性与性能, 前端与客户端
- 链接：https://www.sitepoint.com/css-position-sticky-overflow-x-hidden/?utm_source=rss
- 原题：Why position: sticky Stops Working With overflow-x: hidden
- 编辑理由：文章通过可复现的最小示例、浏览器测量数据和规范解释，深入剖析了 overflow-x: hidden 导致 position: sticky 失效的机制，并给出 clip 等修复方案及取舍，属于有迁移价值的 CSS 调试实践。

## 判断何时将 Amazon Aurora MySQL-Compatible Edition 切换到 Aurora I/O-Optimized
- 来源：AWS Database Blog（公司团队）
- 时间：2026-12-28T17:00:33Z（北京时间 2026-12-29 01:00）
- 标签：数据库, 性能优化, 可观测性
- 领域：数据与存储, 可观测性与性能
- 链接：https://aws.amazon.com/blogs/database/know-when-to-switch-amazon-aurora-mysql-compatible-edition-to-aurora-i-o-optimized/
- 原题：Know when to switch Amazon Aurora MySQL-Compatible Edition to Aurora I/O-Optimized
- 编辑理由：文章给出了判断是否切换到 Aurora I/O-Optimized 的具体工程方法，包括账单占比、CPU 饱和、二进制日志等排除条件，以及 redo log flush 等待事件和提交延迟等可观测信号，属于有取舍分析的数据库性能与成本实践。

## 从九小时到一小时：重新思考 Netflix 如何在内容目录上运行机器学习
- 来源：Netflix TechBlog（公司团队）
- 时间：2026-12-28T16:47:45Z（北京时间 2026-12-29 00:47）
- 标签：AI工程, 性能优化, 系统设计
- 领域：后端与架构, 可观测性与性能, AI 与机器学习
- 链接：https://netflixtechblog.com/from-nine-hours-to-one-rethinking-how-netflix-runs-machine-learning-on-its-catalog-3c697eeed4e4?source=rss----2615bd06b42e---4
- 原题：From Nine Hours to One: Rethinking How Netflix Runs Machine Learning on its Catalog
- 编辑理由：文章详细复盘了 Netflix 媒体 ML 流水线从 9 小时缩短到 1 小时的平台重构，包含耗时分解、架构设计与可迁移的工程取舍，属于高质量工程实践。

## 在 RDS for PostgreSQL 升级中保留逻辑复制槽
- 来源：AWS Database Blog（公司团队）
- 时间：2026-12-28T16:36:23Z（北京时间 2026-12-29 00:36）
- 标签：PostgreSQL, 数据库, AWS
- 领域：数据与存储, 基础设施与云原生
- 链接：https://aws.amazon.com/blogs/database/keep-logical-replication-slots-across-rds-for-postgresql-upgrades/
- 原题：Keep logical replication slots across RDS for PostgreSQL upgrades
- 编辑理由：文章详细说明了 PostgreSQL 17 起 pg_upgrade 保留逻辑复制槽的机制，并给出原生逻辑复制与 AWS DMS 两种升级场景的实操步骤和前置条件，属于有工程细节的数据库升级实践。

## 重构 GitHub 的 DNS：构建更简单、更具韧性的技术栈
- 来源：GitHub Blog（公司团队）
- 时间：2026-12-28T16:00:00Z（北京时间 2026-12-29 00:00）
- 标签：系统设计, 网络与协议, SRE
- 领域：后端与架构, 基础设施与云原生
- 链接：https://blog.github.com/engineering/architecture-optimization/re-architecting-githubs-dns-building-a-simpler-more-resilient-stack/
- 原题：Re-architecting GitHub’s DNS: Building a simpler, more resilient stack
- 编辑理由：文章详细讲述了 GitHub 内部 DNS 架构的重构过程，包括组件整合、放弃 zone transfer 的取舍、用 Lightning Stream 复制状态以及用 dnstap 影子流量验证，属于有深入技术细节的架构设计说明。
