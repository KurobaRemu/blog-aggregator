# 工程博客聚合 · 日报 · 2026-12-22

生成时间：2026-12-22T08:30:29Z（北京时间 2026-12-22 16:30）
篇数：11
snapshot_id：5b138d03e831d1f3

## 业务始终最新：无论运行在哪里
- 来源：Confluent（公司团队）
- 时间：2026-12-22T06:31:15Z（北京时间 2026-12-22 14:31）
- 标签：系统设计, 数据工程, 流处理
- 领域：后端与架构, 数据与存储
- 链接：https://www.confluent.io/blog/your-business-always-current-wherever-it-runs/
- 原题：Your Business, Always Current: Wherever It Runs
- 编辑理由：文章围绕自建/混合部署场景下的流式数据架构，给出三种部署模式的取舍分析及各组件落地方式，具备可迁移的架构设计细节。

## 碎片笔记：12月21日
- 来源：Martin Fowler（个人博客）
- 时间：2026-12-21T20:38:00Z（北京时间 2026-12-22 04:38）
- 标签：AI工程, AI Agent, 软件工程
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://martinfowler.com/fragments/2026-12-21.html
- 原题：Fragments: December 21
- 编辑理由：文章记录了 Thoughtworks 软件开发生命周期研讨会的多场讨论，涉及 AI Agent 进入生产环境、分布式系统测试、初级工程师培养与代码审查瓶颈等具体工程取舍，具有可迁移的实践经验。

## 逆向工程我们自己的算法，以提供更好的推荐解释
- 来源：Medium（公司团队）
- 时间：2026-12-21T19:31:02Z（北京时间 2026-12-22 03:31）
- 标签：推荐系统, 机器学习, 系统设计
- 领域：后端与架构, AI 与机器学习
- 链接：https://medium.engineering/reverse-engineering-our-own-algorithm-for-better-recommendation-explanations-bd7ed791be14?source=rss----2817475205d3---4
- 原题：Reverse Engineering our own algorithm for Better Recommendation Explanations
- 编辑理由：文章详细说明了推荐系统解释功能的工程实现：如何从关注实体、阅读历史等信号生成候选解释并按显式优先规则排序，同时坦诚讨论黑盒模型解释的局限与取舍，具有可迁移的实践经验。

## LLM 后训练中的极端稀疏监督
- 来源：Amazon Science（公司团队）
- 时间：2026-12-21T19:08:37Z（北京时间 2026-12-22 03:08）
- 标签：LLM, AI工程, 机器学习
- 领域：AI 与机器学习
- 链接：https://www.amazon.science/blog/extremely-sparse-supervision-in-llm-post-training
- 原题：Extremely sparse supervision in LLM post-training
- 编辑理由：文章深入介绍了 LLM 后训练中极端稀疏监督的工程方法，包含实验对比、token 选择策略与显存收益，具有可迁移的技术细节。

## 构建实时广告实体图
- 来源：Netflix TechBlog（公司团队）
- 时间：2026-12-21T18:20:37Z（北京时间 2026-12-22 02:20）
- 标签：分布式系统, 数据工程, 系统设计
- 领域：后端与架构, 数据与存储
- 链接：https://netflixtechblog.com/building-a-real-time-ads-entity-graph-68e747e53371?source=rss----2615bd06b42e---4
- 原题：Building a Real-Time Ads Entity Graph
- 编辑理由：文章深入介绍了 Netflix 广告实体图的实时构建方案，涵盖事件驱动 CDC 管道、Neptune 图存储选型、最终一致性取舍与容量建模，具有可迁移的工程细节。

## 借助 DFlash2 草稿模型，笔记本和手机上的 LFM3 最高提速 4.5 倍
- 来源：Hugging Face（公司团队）
- 时间：2026-12-21T18:12:39Z（北京时间 2026-12-22 02:12）
- 标签：LLM, 性能优化, AI工程
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://huggingface.co/blog/LiquidAI/lfm3-dflash2
- 原题：Up to 4.5x faster LFM3 on laptops and phones with DFlash2 drafters
- 编辑理由：文章详细介绍了面向边缘设备的投机解码草稿树设计、训练与验证方法，并给出笔记本和手机上的实测吞吐与取舍分析，具备可迁移的工程细节。

## CameraView v9 中的二维码扫描、照片效果与实时滤镜
- 来源：.NET（公司团队）
- 时间：2026-12-21T18:05:00Z（北京时间 2026-12-22 02:05）
- 标签：Android, iOS, 性能优化
- 领域：可观测性与性能, 前端与客户端
- 链接：https://devblogs.microsoft.com/dotnet/whats-new-in-cameraview-v9/
- 原题：QR scanning, photo effects, and live filters in CameraView v9
- 编辑理由：文章深入介绍了 CameraView v9 的相机场景扩展机制，包括帧分析回调、线程与帧生命周期约束、跨平台原生管线接入，以及二维码扫描与图像效果的工程实现细节，具有可迁移的实践经验。

## 当你的 AI Agent 在验证自己的假设
- 来源：Stack Overflow（公司团队）
- 时间：2026-12-21T17:17:53Z（北京时间 2026-12-22 01:17）
- 标签：AI工程, 测试工程, AI Agent
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://stackoverflow.blog/2026/12/21/so-your-agent-is-testing-its-own-assumptions/
- 原题：So Your Agent Is Testing Its Own Assumptions
- 编辑理由：文章深入剖析了 AI 生成测试与实现同源导致的盲区问题，并给出独立评审代理与需求上下文工程等可迁移的工程实践。

## 从提示到行动：在 Isaac Sim 与 Jetson Orin Nano 上对 Microduck 进行 Agent 控制
- 来源：Hugging Face（公司团队）
- 时间：2026-12-21T17:08:49Z（北京时间 2026-12-22 01:08）
- 标签：AI Agent, AI工程, LLM
- 领域：AI 与机器学习
- 链接：https://huggingface.co/blog/nvidia/from-prompt-to-action-agentic-control-of-microduck
- 原题：From Prompt to Action: Agentic Control of Microduck in Isaac Sim and Jetson Orin Nano
- 编辑理由：文章详细介绍了在 Isaac Sim 与 Jetson Orin Nano 上构建硬件在环的机器人 Agent 控制系统，涵盖仿真、控制器接口、本地 VLM/LLM 推理与闭环反馈，具备可迁移的工程细节。

## 加速 Meta 向后量子密码学的迁移
- 来源：Engineering at Meta（公司团队）
- 时间：2026-12-21T17:00:08Z（北京时间 2026-12-22 01:00）
- 标签：安全, 权限与认证, 平台工程
- 领域：基础设施与云原生, 工程效能与安全
- 链接：https://engineering.fb.com/2026/12/21/security/accelerating-metas-migration-to-post-quantum-cryptography/
- 原题：Accelerating Meta’s Migration to Post-Quantum Cryptography
- 编辑理由：Meta 详细阐述了后量子密码迁移的工程策略，涵盖混合加密与签名、密码敏捷性、硬件信任锚等长期依赖，以及代码库扫描与迁移任务化工具，具备可迁移的实践经验。

## chmig：迁移那些无法迁移的数据库
- 来源：ClickHouse（公司团队）
- 时间：2026-12-21T16:10:56Z（北京时间 2026-12-22 00:10）
- 标签：数据库, PostgreSQL, 数据工程
- 领域：数据与存储
- 链接：https://clickhouse.com/blog/chmig-migrating-the-unmigrateable
- 原题：chmig: Migrating the unmigrateable
- 编辑理由：文章深入讲解了在缺乏逻辑复制权限的托管 Postgres 环境下，如何用触发器式 CDC 工具完成数据库迁移，包含前置检查、权限与 DDL 约束等可迁移的工程细节。
