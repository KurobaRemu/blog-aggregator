# 工程博客聚合 · 日报 · 2026-12-08

生成时间：2026-12-08T11:50:24Z（北京时间 2026-12-08 19:50）
篇数：22
snapshot_id：4a5475322b631d15

## 我们留下的链接
- 来源：Stefano Marinelli（individual）
- 时间：2026-12-08T08:51:00Z（北京时间 2026-12-08 16:51）
- 标签：网络与协议, 软件工程
- 领域：infra, eng
- 链接：https://it-notes.dragas.net/2026/12/08/the-links-we-leave-behind/
- 原题：The Links We Leave Behind
- 编辑理由：文章详细记录了为静态博客恢复旧 WordPress 链接的工程实践，包括 URL 映射、nginx 重定向配置和 curl 验证，属于可迁移的实践经验。

## 小型 DBA 团队如何将专业能力扩展到数百个生产数据库集群
- 来源：Wix Engineering（company）
- 时间：2026-12-08T08:07:07Z（北京时间 2026-12-08 16:07）
- 标签：AI Agent, SRE, 数据库
- 领域：data, infra, ai
- 链接：https://www.wix.engineering/post/how-a-small-dba-team-scaled-its-expertise-across-hundreds-of-production-database-clusters
- 原题：How a Small DBA Team Scaled Its Expertise Across Hundreds of Production Database Clusters
- 编辑理由：文章深入介绍了 Wix 如何用 AI Agent 构建数据库运维助手，包含主动巡检、告警自动诊断、工具约束与时间预算等具体工程取舍，属于可迁移的 AI 工程与 SRE 实践。

## 一个通过 Cohere Transcribe 2 运行实时转写的 Web 应用
- 来源：Simon Willison（individual）
- 时间：2026-12-07T21:46:56Z（北京时间 2026-12-08 05:46）
- 标签：AI工程, LLM, 前端工程
- 领域：ai, frontend
- 链接：https://simonwillison.net/2026/Dec/7/transcribe-2/
- 原题：A web app for running live transcription through Cohere Transcribe 2
- 编辑理由：文章介绍了用 Claude Code 构建语音转写 Web 应用，并详细说明了通过检测停顿、分段重处理来实现实时转写的工程技巧，具有可迁移的 AI 工程实践价值。

## 为什么 git blame 不足以追踪生产环境 bug
- 来源：Stack Overflow（company）
- 时间：2026-12-07T21:39:08Z（北京时间 2026-12-08 05:39）
- 标签：调试, Git, 软件工程
- 领域：perf, eng
- 链接：https://stackoverflow.blog/2026/12/07/why-git-blame-is-not-enough-to-trace-a-production-bug/
- 原题：Why git blame is not enough to trace a production bug
- 编辑理由：文章深入分析了 git blame 在追踪生产 bug 时的局限，引用了实证研究和 AI Agent 方法的对比数据，属于有技术细节的调试与工程实践讨论。

## Goldilocks 素数 与 Solinas 素数
- 来源：John D. Cook（individual）
- 时间：2026-12-07T21:05:48Z（北京时间 2026-12-08 05:05）
- 标签：安全, 编译器与运行时
- 领域：lang, eng
- 链接：https://www.johndcook.com/blog/2026/12/07/goldilocks-solinas/
- 原题：Goldilocks and Solinas Primes
- 编辑理由：文章深入解释了 Goldilocks 与 Solinas 素数的数学结构及其在椭圆曲线密码学中加速模运算的工程动机，属于有技术细节的密码学工程内容。

## Raspberry Pi 5 终于可以休眠了
- 来源：Jeff Geerling（individual）
- 时间：2026-12-07T20:50:00Z（北京时间 2026-12-08 04:50）
- 标签：Linux, 性能优化, 平台工程
- 领域：infra, perf
- 链接：https://www.jeffgeerling.com/blog/2026/pi-5-suspend-to-ram/
- 原题：The Raspberry Pi 5 can FINALLY go to sleep
- 编辑理由：作者实测 Raspberry Pi 5 的 Suspend to RAM 功能，给出功耗数据、唤醒方式与限制等一手工程细节，具备可迁移的实践价值。

## Pinterest如何在上千个A/B实验中扩展安全指标测量
- 来源：Pinterest（company）
- 时间：2026-12-07T20:01:01Z（北京时间 2026-12-08 04:01）
- 标签：机器学习, 数据工程, 系统设计
- 领域：backend, data, ai
- 链接：https://medium.com/pinterest-engineering/how-pinterest-scales-safety-measurement-across-thousands-of-a-b-experiments-1d588b772f1e?source=rss-ef81ef829bcb------2
- 原题：How Pinterest Scales Safety Measurement Across Thousands of A/B Experiments
- 编辑理由：文章详细介绍了Pinterest如何通过共享校准和ML代理分数，在数千个A/B实验中低成本扩展内容安全指标的测量，包含采样、校准和SQL实现的工程取舍细节。

## Pinterest 如何在数千个 A/B 实验中扩展安全指标测量
- 来源：Pinterest Engineering（company）
- 时间：2026-12-07T20:01:01Z（北京时间 2026-12-08 04:01）
- 标签：机器学习, 数据工程, 系统设计
- 领域：backend, data, ai
- 链接：https://medium.com/pinterest-engineering/how-pinterest-scales-safety-measurement-across-thousands-of-a-b-experiments-1d588b772f1e?source=rss----4c5a5f6279b6---4
- 原题：How Pinterest Scales Safety Measurement Across Thousands of A/B Experiments
- 编辑理由：文章详细介绍了 Pinterest 如何通过共享校准和 ML 代理模型，在数千个 A/B 实验中低成本地扩展内容安全指标的测量，包含采样、校准、分桶估计等深入工程细节，具有可迁移的实践经验。

## 利用向量优化加速湖仓中的向量搜索
- 来源：Databricks Blog（company）
- 时间：2026-12-07T19:00:00Z（北京时间 2026-12-08 03:00）
- 标签：AI工程, 数据库, 性能优化
- 领域：data, perf, ai
- 链接：https://www.databricks.com/blog/accelerating-vector-search-lakehouse-vector-optimization
- 原题：Accelerating Vector Search in the Lakehouse with Vector Optimization
- 编辑理由：Databricks 工程博客介绍湖仓内向量索引加速 ANN 搜索的设计与实现，包含批量向量检索的取舍分析和 SQL 示例，属于 AI 工程与数据库交叉的深入技术内容。

## 用 .NET AI 技术栈为 Jellyfin 添加语义搜索
- 来源：.NET（company）
- 时间：2026-12-07T18:05:00Z（北京时间 2026-12-08 02:05）
- 标签：AI工程, 搜索与索引, 系统设计
- 领域：backend, data, ai
- 链接：https://devblogs.microsoft.com/dotnet/jellyfin-semantic-search-dotnet-ai-stack/
- 原题：Add semantic search to Jellyfin with the .NET AI stack
- 编辑理由：文章详细介绍了用 .NET AI 技术栈为 Jellyfin 构建语义搜索插件的架构与实现，涵盖文档抽取、分块、向量存储和模型调用等工程细节，具有可迁移的设计参考价值。

## AI不会取代项目经理，但正在重塑工作方式
- 来源：Stack Overflow（company）
- 时间：2026-12-07T17:57:41Z（北京时间 2026-12-08 01:57）
- 标签：AI Agent, LLM, AI工程
- 领域：ai
- 链接：https://stackoverflow.blog/2026/12/07/ai-won-t-replace-project-managers-but-it-is-reshaping-how-work-gets-done/
- 原题：AI won't replace project managers, but it is reshaping how work gets done
- 编辑理由：文章深入讨论了AI Agent与LLM在技术项目管理中的工程化落地，包含数据质量、算法过度依赖等真实取舍与失败案例，具备可迁移的实践经验。

## 为什么大多数桌面演练会失败，以及AI版本必须做对什么
- 来源：Stack Overflow（company）
- 时间：2026-12-07T17:47:39Z（北京时间 2026-12-08 01:47）
- 标签：AI工程, 安全, 软件工程
- 领域：ai, eng
- 链接：https://stackoverflow.blog/2026/12/07/why-most-tabletop-exercises-fail-and-what-an-ai-version-has-to-get-right/
- 原题：Why Most Tabletop Exercises Fail, and What an AI Version Has to Get Right
- 编辑理由：文章深入分析了桌面演练失败的设计原因，并给出情境化、注入、度量三个工程方案及实践案例，涉及AI系统构建中的失败模式，属于可迁移的工程实践经验。

## 捕捉增量：衡量广告对 Netflix 的影响
- 来源：Netflix TechBlog（company）
- 时间：2026-12-07T17:01:02Z（北京时间 2026-12-08 01:01）
- 标签：系统设计, 数据工程, 软件工程
- 领域：backend, data, eng
- 链接：https://netflixtechblog.com/to-catch-an-uplift-measuring-the-impact-of-ads-on-netflix-b5f3e838b56d?source=rss----2615bd06b42e---4
- 原题：To Catch an Uplift: Measuring the Impact of Ads on Netflix
- 编辑理由：Netflix 工程博客详解 ghost ads 因果测量框架在实时竞价中的实现与取舍，具备可迁移的实验设计与工程细节。

## 从领域专长到 AI Agent：Meta 如何规模化优化广告推理集群
- 来源：Engineering at Meta（company）
- 时间：2026-12-07T17:00:57Z（北京时间 2026-12-08 01:00）
- 标签：AI Agent, AI工程, 容量与高可用
- 领域：perf, ai
- 链接：https://engineering.fb.com/2026/12/07/ml-applications/from-domain-expertise-to-ai-agents-scaling-ads-inference-fleet-optimization-at-meta/
- 原题：From Domain Expertise to AI Agents: Scaling Ads Inference Fleet Optimization at Meta
- 编辑理由：Meta 工程博客详述 ASEA 多智能体系统在广告推理集群容量优化中的架构、领域技能编码与验证瓶颈取舍，具备可迁移的 AI 工程与 SRE 实践细节。

## 为 BigQuery 数据 agent 自动化 CI/CD 与 AgentOps
- 来源：Google Cloud Blog（company）
- 时间：2026-12-07T17:00:00Z（北京时间 2026-12-08 01:00）
- 标签：CI/CD, AI Agent, 数据工程
- 领域：data, ai, eng
- 链接：https://cloud.google.com/blog/products/data-analytics/how-to-build-cicd-pipelines-for-bigquery-data-agents/
- 原题：Automating CI/CD and AgentOps for BigQuery data agents
- 编辑理由：文章给出了将无代码 BigQuery 数据 agent 纳入 Git 版本控制、用 Cloud Build 做跨环境提升的完整 CI/CD 工程方案，包含配置导出、引用重映射等可迁移细节。

## IBM 如何在企业规模上实现 IAM 访问密钥治理自动化
- 来源：AWS Architecture Blog（company）
- 时间：2026-12-07T16:59:46Z（北京时间 2026-12-08 00:59）
- 标签：AWS, 安全, 平台工程
- 领域：infra, eng
- 链接：https://aws.amazon.com/blogs/architecture/how-ibm-automated-iam-access-key-governance-at-enterprise-scale/
- 原题：How IBM automated IAM access key governance at enterprise scale
- 编辑理由：文章详细介绍了 IBM 在多账号 AWS 环境下自动化 IAM 访问密钥治理的架构设计、分阶段通知与强制执行策略及异常管理，属于有深入工程细节的实践说明。

## Copilot Fusion：成本仅为三分之一，登顶编码智能体榜首
- 来源：GitHub Blog（company）
- 时间：2026-12-07T16:54:29Z（北京时间 2026-12-08 00:54）
- 标签：AI工程, LLM, 系统设计
- 领域：backend, ai
- 链接：https://blog.github.com/ai-and-ml/copilot-fusion-1-among-coding-agents-at-one-third-the-cost/
- 原题：Copilot Fusion: #1 among coding agents, at one-third the cost
- 编辑理由：文章深入介绍了多模型路由系统的工程设计，包括按轮次选择工作流、提示缓存成本约束、策略数据化与健康感知降级，属于有取舍分析的 AI 工程实践。

## 解决排序规则冲突：在 Amazon RDS 上整合 SQL Server，第 1 部分
- 来源：AWS Database Blog（company）
- 时间：2026-12-07T16:51:17Z（北京时间 2026-12-08 00:51）
- 标签：数据库, AWS
- 领域：data, infra
- 链接：https://aws.amazon.com/blogs/database/resolve-collation-conflicts-consolidate-sql-server-on-amazon-rds-part-1/
- 原题：Resolve collation conflicts: Consolidate SQL Server on Amazon RDS, Part 1
- 编辑理由：深入剖析 SQL Server 排序规则冲突的成因、优先级机制与典型故障点，属于有技术细节的数据库工程实践。

## 解决排序规则冲突：在 Amazon RDS 上整合 SQL Server，第 2 部分
- 来源：AWS Database Blog（company）
- 时间：2026-12-07T16:51:16Z（北京时间 2026-12-08 00:51）
- 标签：数据库, SQL, AWS
- 领域：data, infra
- 链接：https://aws.amazon.com/blogs/database/resolve-collation-conflicts-consolidate-sql-server-on-amazon-rds-part-2/
- 原题：Resolve collation conflicts: Consolidate SQL Server on Amazon RDS, Part 2
- 编辑理由：文章深入剖析 SQL Server 排序规则冲突的五种解决策略，包含代码示例、性能影响与规模限制分析，属于可迁移的数据库工程实践。

## 使用 PostgreSQL Trusted Language Extensions 实现访问控制
- 来源：AWS Database Blog（company）
- 时间：2026-12-07T16:22:25Z（北京时间 2026-12-08 00:22）
- 标签：PostgreSQL, 数据库, 安全
- 领域：data, eng
- 链接：https://aws.amazon.com/blogs/database/access-control-with-trusted-language-extensions-for-postgresql/
- 原题：Access control with Trusted Language Extensions for PostgreSQL
- 编辑理由：文章深入讲解如何利用 pg_tle 的 clientauth hook 在托管 PostgreSQL 上实现细粒度访问控制，包含参数配置、钩子机制与具体实现细节，属于可迁移的数据库工程实践。

## Amazon Aurora PostgreSQL 与 Amazon RDS for PostgreSQL 中的并行查询，第 2 部分：挑战、监控与最佳实践
- 来源：AWS Database Blog（company）
- 时间：2026-12-07T16:15:50Z（北京时间 2026-12-08 00:15）
- 标签：PostgreSQL, 数据库, 性能优化
- 领域：data, perf
- 链接：https://aws.amazon.com/blogs/database/parallel-query-in-amazon-aurora-postgresql-and-amazon-rds-for-postgresql-part-2-challenges-monitoring-and-best-practices/
- 原题：Parallel query in Amazon Aurora PostgreSQL and Amazon RDS for PostgreSQL, Part 2: Challenges, monitoring, and best practices
- 编辑理由：深入分析 Aurora/RDS PostgreSQL 并行查询在生产中的计划翻转、资源放大与监控调优取舍，具备可迁移的工程实践细节。

## 理解 Amazon Aurora PostgreSQL 与 Amazon RDS for PostgreSQL 中的并行查询：第 1 部分
- 来源：AWS Database Blog（company）
- 时间：2026-12-07T16:15:33Z（北京时间 2026-12-08 00:15）
- 标签：PostgreSQL, 数据库, 性能优化
- 领域：data, perf
- 链接：https://aws.amazon.com/blogs/database/understanding-parallel-query-in-amazon-aurora-postgresql-and-amazon-rds-for-postgresql-part-1/
- 原题：Understanding parallel query in Amazon Aurora PostgreSQL and Amazon RDS for PostgreSQL: Part 1
- 编辑理由：深入讲解 PostgreSQL 并行查询的执行机制、计划节点与资源取舍，属于数据库内核与性能调优的工程内容。
