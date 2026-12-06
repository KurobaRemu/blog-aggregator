# LLM 判定评测

- 模型：`workbuddy/hy4flash`
- Prompt：`v1`
- 样本：100
- 完成：100（覆盖率 100.0%）
- 总体准确率：88.0%

## 分标签指标

| 标签 | 支持数 | 已评测 | 预测数 | 正确 | 准确率 | 精确率 | 召回率 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| keep | 56 | 56 | 62 | 53 | 94.6% | 85.5% | 94.6% |
| drop | 44 | 44 | 38 | 35 | 79.5% | 92.1% | 79.5% |

## 不一致条目

| 预期 | 预测 | 来源 | 标题 | 理由 | URL |
| --- | --- | --- | --- | --- | --- |
| keep | drop | Databricks Blog | Beyond the semantic model: composable metrics for AI agents | 材料仅显示为 Databricks 平台博客的概念/能力介绍，未体现深入工程细节、设计取舍或可迁移实践。 | https://www.databricks.com/blog/beyond-semantic-model-composable-metrics-ai-agents |
| drop | keep | Databricks Blog | Reaching for the right tool: A practitioner's guide to ad-tech data collaboration | 文章聚焦广告技术数据协作与数据洁净室的工具选择，属于数据平台实践中的技术取舍与可迁移经验。 | https://www.databricks.com/blog/reaching-right-tool-practitioners-guide-ad-tech-data-collaboration |
| drop | keep | AWS Database Blog | Build an AI-powered DBA assistant for Amazon Aurora and Amazon RDS with Kiro | 文章围绕 Aurora PostgreSQL 性能事件排查，结合 MCP、CloudWatch 与诊断查询构建 AI DBA 助手，属于有工程可迁移性的数据库与 AI 实践。 | https://aws.amazon.com/blogs/database/build-an-ai-powered-dba-assistant-for-amazon-aurora-and-amazon-rds-with-kiro/ |
| drop | keep | AWS Database Blog | Monitor Valkey clusters with OpenTelemetry metrics in Amazon ElastiCache | 文章围绕 Valkey 集群监控与故障排查，给出热分片定位、PromQL 查询、延迟尖峰捕获和告警设计等可迁移工程实践。 | https://aws.amazon.com/blogs/database/monitor-valkey-clusters-with-opentelemetry-metrics-in-amazon-elasticache/ |
| drop | keep | AWS Database Blog | How to use Amazon Aurora DSQL audit logs | 文章属于数据库审计日志的进阶技术实践，包含字段语义、合规配置与 Athena 查询方法，具备可迁移的运维审计经验。 | https://aws.amazon.com/blogs/database/how-to-use-amazon-aurora-dsql-audit-logs/ |
| drop | keep | AWS Database Blog | Add your organization’s runbooks and policies using Retrieval Augmented Generation (RAG) on Amazon Aurora PostgreSQL | 文章给出用 S3、Bedrock Knowledge Bases 与 Aurora PostgreSQL/pgvector 落地 RAG 检索的具体架构与集成流程，属于数据库与 AI 工程实践。 | https://aws.amazon.com/blogs/database/add-your-organizations-runbooks-and-policies-using-retrieval-augmented-generation-rag-on-amazon-aurora-postgresql/ |
| keep | drop | All Things Distributed | DuckDB and the changing physics of analytics | 核心是 DuckLabs 加入 AWS 的战略公告，虽提及 DuckDB 与 S3，但缺少深入工程细节。 | https://www.allthingsdistributed.com/2026/08/duckdb-and-the-changing-physics-of-analytics.html?utm_campaign=inbound&utm_source=rss |
| drop | keep | Stripe | Compliance versus conversion: Tax ID validation at checkout | 摘要聚焦结账流程中同步与异步税号验证的合规与转化权衡，属于支付系统流程设计与工程取舍。 | https://stripe.dev/blog/tax-id-validation-at-checkout |
| drop | keep | Stripe | Reading the signals: Helping your AI-built payment integration understand business intent | 围绕 AI 生成支付集成如何识别和遵守业务意图，体现支付系统与 API 语义约束的工程判断，不是产品公告。 | https://stripe.dev/blog/helping-ai-built-payment-integration-understand-business-intent |
| keep | drop | Shopify Engineering | Inside Shopify Hack Days: Building a prototype for music-playing pages | 文章更像 Hack Days 原型展示与活动回顾，摘要未体现深入技术取舍、设计细节或可迁移工程经验。 | https://shopify.engineering/hack-days |
| drop | keep | 字节跳动技术团队 | OpenViking 实战教程：搭建多仓库代码语义检索系统，赋能 AI 助手 & OpenClaw 记忆插件 2.0 升级 | 标题显示其围绕多仓库代码语义检索系统搭建与 AI 助手记忆能力展开，属于有实践属性的 AI 工程内容。 | https://developer.volcengine.com/articles/7622857325355171849 |
| drop | keep | 京东技术 | DeepSeek-R1原理解析及项目实践（含小白向概念解读） | 标题显示对 DeepSeek-R1 原理和项目实践进行解析，属于 AI 工程技术分析而非营销公告。 | https://developer.jdcloud.com/article/4228 |
