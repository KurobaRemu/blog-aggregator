# 工程博客聚合 · 最近 7 天

生成时间：2026-12-21T21:57:20Z（北京时间 2026-12-22 05:57）
篇数：194
snapshot_id：79a50f3f4dfb995a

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

## Specular：面向真实系统的按钮式模型检查
- 来源：Murat Demirbas（个人博客）
- 时间：2026-12-21T15:50:17Z（北京时间 2026-12-21 23:50）
- 标签：AI Agent, 测试工程, 分布式系统
- 领域：后端与架构, AI 与机器学习, 工程效能与安全
- 链接：https://muratbuffalo.blogspot.com/2026/12/specular-push-button-model-checking-of.html
- 原题：Specular: Push-Button Model Checking of Real-World Systems
- 编辑理由：文章深入介绍了用 AI Agent 自动生成 TLA+ 模型并结合轨迹验证与模型检查交叉校验的工程方法，包含抽象层级取舍、误报率数据与真实项目发现，属于有技术细节的 AI 工程与形式化方法实践。

## 为记忆而设计：197 Historias Ilustradas 从书籍到网页
- 来源：Codrops（公司团队）
- 时间：2026-12-21T15:49:08Z（北京时间 2026-12-21 23:49）
- 标签：前端工程, React, Web性能
- 领域：前端与客户端
- 链接：https://tympanus.net/codrops/2026/12/21/197-historias-ilustradas/
- 原题：Designing for Memory: 197 Historias Ilustradas, from Book to Web
- 编辑理由：文章详细介绍了将书籍改编为 WebGL 网站的工程实现，包括 GSAP 时间线编排、图片预加载与 React Three Fiber 场景等具体技术取舍，具有可迁移的前端工程经验。

## 在提出解决方案之前，先确认这是正确的问题：点聚合
- 来源：Raymond Chen（个人博客）
- 时间：2026-12-21T15:00:00Z（北京时间 2026-12-21 23:00）
- 标签：系统设计, 前端工程
- 领域：后端与架构, 前端与客户端
- 链接：https://devblogs.microsoft.com/oldnewthing/20261221-00/?p=112968/
- 原题：Before coming up with a solution to a problem, make sure it’s the right problem: Point clustering
- 编辑理由：文章通过地图点聚合案例说明先确认问题定义再选方案，指出应按平面投影坐标而非球面大圆距离聚类，具有可迁移的工程判断价值。

## 推出全球速率限制
- 来源：Cloudflare Blog（公司团队）
- 时间：2026-12-21T14:00:00Z（北京时间 2026-12-21 22:00）
- 标签：分布式系统, 安全, 性能优化
- 领域：后端与架构, 可观测性与性能, 工程效能与安全
- 链接：https://blog.cloudflare.com/global-rate-limiting/
- 原题：Introducing global rate limiting
- 编辑理由：文章深入解释了全球速率限制的分布式计数设计，包括异步聚合、本地兜底与降级策略，属于有取舍分析的工程实践。

## 为你的 Laravel Rust 关注列表加上登录保护（第三部分）
- 来源：Laravel（公司团队）
- 时间：2026-12-21T14:00:00Z（北京时间 2026-12-21 22:00）
- 标签：权限与认证, Rust, 安全
- 领域：编程语言与底层, 工程效能与安全
- 链接：https://laravel-news.com/laravel-rust-watchlist-sign-in?utm_medium=feed&utm_source=feedpress.me&utm_campaign=Feed%3A+laravelnews
- 原题：Protect Your Laravel Rust Watchlist with Sign-In (Part 3)
- 编辑理由：这是一篇 Laravel Rust 框架的实战教程，详细讲解了会话认证、登录限流、路由模型绑定与中间件分组等工程实现细节，具有可迁移的参考价值。

## 用 Python 做 AI 红队测试：用 PyRIT 攻击你的 LLM Agent
- 来源：Real Python（公司团队）
- 时间：2026-12-21T14:00:00Z（北京时间 2026-12-21 22:00）
- 标签：AI工程, LLM, 安全
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://realpython.com/ai-red-teaming/
- 原题：AI Red Teaming in Python: Attack Your LLM Agent With PyRIT
- 编辑理由：文章以可运行代码演示用 PyRIT 对 LLM Agent 做红队测试，涵盖提示注入探针、结果评分与加固后复测，具备可迁移的 AI 安全工程实践细节。

## Python 描述符入门
- 来源：Real Python（公司团队）
- 时间：2026-12-21T14:00:00Z（北京时间 2026-12-21 22:00）
- 标签：Python, 编译器与运行时
- 领域：编程语言与底层
- 链接：https://realpython.com/python-descriptors/
- 原题：Python Descriptors: An Introduction
- 编辑理由：系统讲解 Python 描述符协议、属性查找链与内部实现机制，并给出避免共享状态、使用 __set_name__ 等可迁移的工程实践。

## Postgres 中的地理空间数据
- 来源：Neon（公司团队）
- 时间：2026-12-21T12:00:00Z（北京时间 2026-12-21 20:00）
- 标签：PostgreSQL, 数据库, 性能优化
- 领域：数据与存储, 可观测性与性能
- 链接：https://neon.com/blog/geospatial-data-in-postgres
- 原题：Geospatial Data in Postgres
- 编辑理由：文章深入讲解 PostGIS 的空间数据建模、SRID 与 geometry/geography 取舍、GiST 索引、TOAST 存储及 Postgres 19 的改进，具备可迁移的工程细节。

## NetBSD 底层：Xen、NVMM 与 ZFS
- 来源：Stefano Marinelli（个人博客）
- 时间：2026-12-21T08:35:00Z（北京时间 2026-12-21 16:35）
- 标签：系统设计, Linux, 平台工程
- 领域：后端与架构, 基础设施与云原生
- 链接：https://it-notes.dragas.net/2026/12/21/the-netbsd-underneath/
- 原题：The NetBSD Underneath: Xen, NVMM and ZFS
- 编辑理由：文章基于作者多年生产实践，详细对比了 NetBSD 上 NVMM+QEMU 与 Xen dom0 两种虚拟化方案的配置细节、运维取舍与 ZFS 结合方式，具有可迁移的工程经验。

## 为什么 Lyft 让领域专家而不只是工程师来构建 AI Agent
- 来源：Lyft Engineering（公司团队）
- 时间：2026-12-21T01:18:59Z（北京时间 2026-12-21 09:18）
- 标签：AI Agent, AI工程, 平台工程
- 领域：基础设施与云原生, AI 与机器学习
- 链接：https://eng.lyft.com/let-domain-experts-build-the-agents-lyft-on-the-data-exchange-6bd3125410b6?source=rss----25cd379abb8---4
- 原题：Why Lyft lets domain experts, not just engineers, build its AI agents
- 编辑理由：文章介绍了 Lyft 让非工程领域专家安全构建面向客户的 AI Agent 的平台设计，涵盖 prompt 审查、linter、内置护栏和按完整执行序列评分等工程细节，具有可迁移的实践经验。

## yubikey-agent 现已支持后量子 SSH 密钥
- 来源：Filippo Valsorda（个人博客）
- 时间：2026-12-21T01:06:38Z（北京时间 2026-12-21 09:06）
- 标签：安全, 测试工程, 权限与认证
- 领域：工程效能与安全
- 链接：https://words.filippo.io/yubikey-agent-pqc/
- 原题：yubikey-agent, Now with Post-Quantum SSH Keys
- 编辑理由：文章深入讨论了后量子 SSH 密钥在硬件令牌上的工程取舍，包括混合密钥的 PIV 存储方案与基于 APDU 层模拟器的硬件测试方法，具有可迁移的实践经验。

## 2027 年如何选技术栈？YC Top 100 公司的实际选择
- 来源：Evil Martians（公司团队）
- 时间：2026-12-21T00:00:00Z（仅日期，北京时间 2026-12-21）
- 标签：系统设计, 软件工程, AI工程
- 领域：后端与架构, AI 与机器学习, 工程效能与安全
- 链接：https://evilmartians.com/chronicles/choosing-a-tech-stack-heres-what-ycs-top-100-use
- 原题：Choosing a tech stack in 2027? Here's what YC's Top 100 use
- 编辑理由：基于对 101 家 YC 头部公司招聘信息与代码仓库的实证统计，分析了技术栈选择、单体与微服务架构取舍、语言迁移收益及 AI 编码工具采用情况，具有可迁移的工程参考价值。

## Modal-Bench：衡量编码 Agent 在生产云工作负载上的表现
- 来源：Modal（公司团队）
- 时间：2026-12-21T00:00:00Z（仅日期，北京时间 2026-12-21）
- 标签：AI Agent, AI工程, 测试工程
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://modal.com/blog/modal-bench-measuring-coding-agent-performance-on-production-cloud-workloads
- 原题：Modal-Bench: measuring coding agent performance on production cloud workloads
- 编辑理由：文章详细介绍了面向生产云工作负载的编码 Agent 基准测试设计，包括任务分类、验证器评分机制、统计分层方法以及延迟、吞吐、可靠性与成本等多维度的实测结果，具有可迁移的工程评估价值。

## trivago 的 Web 性能之旅，第 4 部分：守住性能收益
- 来源：Trivago（公司团队）
- 时间：2026-12-21T00:00:00Z（仅日期，北京时间 2026-12-21）
- 标签：Web性能, 前端工程, 性能优化
- 领域：可观测性与性能, 前端与客户端
- 链接：https://tech.trivago.com/post/2026-12-21-web-performance-journey-part-4-defending-the-gains/
- 原题：The Web Performance Journey at trivago, Part 4: Defending the Gains
- 编辑理由：文章详细复盘了三年 Web 性能治理的收尾阶段，包含数据层重写、A/B 测试、真实用户指标与布局决策迁移到 CSS 的取舍，具备可迁移的工程经验。

## 藏在权重之中：针对工具调用型 LLM Agent 的后门
- 来源：Uber Engineering（公司团队）
- 时间：2026-12-21T00:00:00Z（仅日期，北京时间 2026-12-21）
- 标签：AI工程, 安全, LLM
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://www.uber.com/us/en/blog/hidden-llm-backdoors/
- 原题：Hidden in the Weights: Backdoors Against Tool-Using LLM Agents
- 编辑理由：Uber AI 红队对工具调用型 LLM Agent 后门植入的实证研究，包含威胁模型、跨未见工具与系统提示的泛化测试及评估盲区分析，具有可迁移的安全工程价值。

## 为 coding agent 构建 CLI
- 来源：LangChain（公司团队）
- 时间：2026-12-20T21:47:18Z（北京时间 2026-12-21 05:47）
- 标签：AI Agent, AI工程, API设计
- 领域：后端与架构, AI 与机器学习
- 链接：https://www.langchain.com/blog/building-a-cli-for-coding-agents
- 原题：Building a CLI for coding agents
- 编辑理由：文章详细阐述了为 coding agent 重新设计 CLI 的工程取舍，包括结构化退出码、幂等重试、可预测接口与多步调试命令，并给出 token 消耗对比数据，具有可迁移的实践经验。

## 我们如何构建 raven-1 来评估百万 token 的 Agent 轨迹
- 来源：LangChain（公司团队）
- 时间：2026-12-20T21:47:18Z（北京时间 2026-12-21 05:47）
- 标签：AI工程, LLM, AI Agent
- 领域：AI 与机器学习
- 链接：https://www.langchain.com/blog/how-we-built-raven-1-million-token-trajectories
- 原题：How we built raven-1 to evaluate million-token agent trajectories
- 编辑理由：文章详细介绍了面向百万 token 级 Agent 轨迹评估的模型架构、两阶段投影与决策设计、蒸馏训练及单卡推理优化，属于有实质技术细节的 AI 工程实践。

## 构建持久化 Agent
- 来源：LangChain（公司团队）
- 时间：2026-12-20T21:47:18Z（北京时间 2026-12-21 05:47）
- 标签：AI Agent, AI工程, LLM
- 领域：AI 与机器学习
- 链接：https://www.langchain.com/blog/building-persistent-agents
- 原题：Building Persistent Agents
- 编辑理由：LangChain 关于持久化 Agent 架构的白皮书，系统讨论了设计行为、可观测行为与治理行为三层框架及运行时基础设施，属于有深度的 AI 工程架构文章。

## Agent 正在走向异步
- 来源：LangChain（公司团队）
- 时间：2026-12-20T21:47:18Z（北京时间 2026-12-21 05:47）
- 标签：AI Agent, AI工程, 系统设计
- 领域：后端与架构, AI 与机器学习
- 链接：https://www.langchain.com/blog/agents-are-going-async
- 原题：Agents Are Going Async
- 编辑理由：文章深入讲解了异步子代理的架构设计，包括编排器与后台工作者的拆分、任务管理工具和通知机制，属于有技术细节的 AI 工程设计说明。

## 能付款的 Agent：用 Stripe Link 与 Managed Deep Agents 构建 Restock
- 来源：LangChain（公司团队）
- 时间：2026-12-20T21:47:18Z（北京时间 2026-12-21 05:47）
- 标签：AI Agent, API设计, 安全
- 领域：后端与架构, AI 与机器学习, 工程效能与安全
- 链接：https://www.langchain.com/blog/agents-that-can-pay-with-stripe-link
- 原题：Agents that can pay: building Restock with Stripe's Link and Managed Agents
- 编辑理由：文章详细介绍了可支付 AI Agent 的架构设计，涵盖 MPP 支付协议、凭证隔离、人工审批与预算控制等工程取舍，具有可迁移的实践价值。

## 构建“公司级 Agent 框架”的五个组件
- 来源：LangChain（公司团队）
- 时间：2026-12-20T21:47:18Z（北京时间 2026-12-21 05:47）
- 标签：AI Agent, AI工程, 权限与认证
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://www.langchain.com/blog/components-building-company-harness
- 原题：The five components of building a "company harness"
- 编辑理由：LangChain 工程团队系统总结了构建企业内部 AI Agent 的五个核心组件（身份、记忆、沙箱执行、定时运行、交互界面），并给出真实取舍分析，属于可迁移的 AI 工程实践经验。

## 2026 年末上下文工程的新挑战
- 来源：LangChain（公司团队）
- 时间：2026-12-20T21:47:18Z（北京时间 2026-12-21 05:47）
- 标签：AI Agent, LLM, AI工程
- 领域：AI 与机器学习
- 链接：https://www.langchain.com/blog/context-engineering-challenges-late-2026
- 原题：New context engineering challenges in late 2026
- 编辑理由：LangChain 创始人撰写的 AI Agent 上下文工程深度文章，系统梳理了主动式常驻 Agent 在记忆、异步、目标追踪、对齐与浏览器工具等方面的开放工程挑战，具有可迁移的设计思考。

## 我们如何构建设计 Agent
- 来源：LangChain（公司团队）
- 时间：2026-12-20T21:47:18Z（北京时间 2026-12-21 05:47）
- 标签：AI Agent, AI工程, LLM
- 领域：AI 与机器学习
- 链接：https://www.langchain.com/blog/design-agent
- 原题：How We Built Our Design Agent
- 编辑理由：文章深入介绍了设计 Agent 的架构、沙箱环境、技能与护栏设计及长期运行的多用户协作 UX，属于有工程取舍细节的 AI Agent 实践。

## 我们的 GTM Agent 如何构建一致、高质量的销售物料
- 来源：LangChain（公司团队）
- 时间：2026-12-20T21:47:18Z（北京时间 2026-12-21 05:47）
- 标签：AI Agent, AI工程, LLM
- 领域：AI 与机器学习
- 链接：https://www.langchain.com/blog/gtm-agent-high-quality-sales-artifacts
- 原题：How our GTM Agent builds consistent, high-quality sales artifacts
- 编辑理由：文章深入介绍了 GTM Agent 如何通过上下文工程、沙箱、技能与记忆等工程手段生成高质量销售文档，包含架构取舍与可迁移的 AI Agent 实践经验。

## 我们如何为 Deep Agents 优化浏览器使用
- 来源：LangChain（公司团队）
- 时间：2026-12-20T21:47:18Z（北京时间 2026-12-21 05:47）
- 标签：AI Agent, AI工程, 性能优化
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://www.langchain.com/blog/how-we-optimized-browser-use-for-deep-agents
- 原题：How We Optimized Browser Use for Deep Agents
- 编辑理由：文章深入分析了浏览器 Agent 工具集的设计取舍，包含基准测试、trace 分析与 eval 迭代，属于可迁移的 AI 工程实践经验。

## 如何为 AI Agent 构建知识工厂
- 来源：LangChain（公司团队）
- 时间：2026-12-20T21:47:18Z（北京时间 2026-12-21 05:47）
- 标签：AI Agent, AI工程, LLM
- 领域：AI 与机器学习
- 链接：https://www.langchain.com/blog/knowledge-factory
- 原题：How to build a knowledge factory for AI agents
- 编辑理由：LangChain 创始人撰写的 AI Agent 知识工程架构文章，提出知识工厂的设计取舍与组件划分，具备可迁移的工程实践价值。

## Managed Deep Agents v0.10：浏览器使用与异步子代理
- 来源：LangChain（公司团队）
- 时间：2026-12-20T21:47:18Z（北京时间 2026-12-21 05:47）
- 标签：AI Agent, AI工程, LLM
- 领域：AI 与机器学习
- 链接：https://www.langchain.com/blog/managed-deep-agents-browser-use-and-asynchronous-subagents
- 原题：Managed Agents v0.10: Browser Use and Async Subagents
- 编辑理由：LangChain 官方博客介绍 Managed Deep Agents 的浏览器工具与异步子代理设计，包含工具接口、作用域隔离、凭据交接和后台任务调度等具体工程细节，属于 AI 工程实践。

## 我们如何构建 LangChain 的付费媒体 Agent
- 来源：LangChain（公司团队）
- 时间：2026-12-20T21:47:18Z（北京时间 2026-12-21 05:47）
- 标签：AI Agent, AI工程, LLM
- 领域：AI 与机器学习
- 链接：https://www.langchain.com/blog/paid-media-agent
- 原题：How We Built LangChain’s Paid Media Agent
- 编辑理由：LangChain 官方博客详细介绍了付费媒体 Agent 的架构设计、沙箱执行、模型与代码分工及性能优化，属于有深入取舍分析的 AI 工程实践。

## 用 LangChain 构建 LLM RAG 聊天机器人
- 来源：Real Python（公司团队）
- 时间：2026-12-20T14:00:00Z（北京时间 2026-12-20 22:00）
- 标签：AI工程, LLM, 数据库
- 领域：数据与存储, AI 与机器学习
- 链接：https://realpython.com/build-llm-rag-chatbot-with-langchain/
- 原题：Build an LLM RAG Chatbot With LangChain
- 编辑理由：这是一篇完整的工程教程，涵盖 LangChain RAG 智能体的架构设计、Neo4j 图数据库建模、结构化与非结构化数据检索、自定义工具调用以及 FastAPI/Streamlit 服务化部署，具备可迁移的实践细节。

## Merkle 树：一把密钥签多个签名
- 来源：Thomas Young（个人博客）
- 时间：2026-12-20T11:10:03Z（北京时间 2026-12-20 19:10）
- 标签：安全, 权限与认证, 系统设计
- 领域：后端与架构, 工程效能与安全
- 链接：https://upcoder.com/24/merkle-trees-one-key-for-many-signatures
- 原题：Merkle Trees: One Key for Many Signatures
- 编辑理由：文章深入讲解了基于哈希的 Merkle 树签名方案，涵盖认证路径、签名体积与构建成本，并重点分析了有状态签名中计数器回退、备份恢复和虚拟机快照等真实工程风险，具有可迁移的实践经验。

## 我们如何在一天内让数百万 Wix 商家可被 AI Agent 发现
- 来源：Wix Engineering（公司团队）
- 时间：2026-12-20T08:29:22Z（北京时间 2026-12-20 16:29）
- 标签：AI Agent, 平台工程, 缓存
- 领域：后端与架构, 基础设施与云原生, AI 与机器学习
- 链接：https://www.wix.engineering/post/how-we-made-millions-of-wix-businesses-discoverable-by-ai-agents-in-a-single-day
- 原题：How We Made Millions of Wix Businesses Discoverable by AI Agents in a Single Day
- 编辑理由：文章详细介绍了 Wix 在百万级站点上落地 AI Agent 发现协议（Poppy）的工程实践，涵盖 /.well-known 路由、协议版本配置化、缓存与批量失效、MCP 集成及上线后的真实流量数据，具备可迁移的平台工程经验。

## Tomy Tutor 传输：用 TMS9995 汇编实现位操作串口（附 Tomy Tutor 原理图）
- 来源：Cameron Kaiser（个人博客）
- 时间：2026-12-20T03:36:54Z（北京时间 2026-12-20 11:36）
- 标签：并发编程, C/C++, 调试
- 领域：后端与架构, 可观测性与性能, 编程语言与底层
- 链接：https://oldvcr.blogspot.com/2026/12/tomy-tutor-transfer-bitbanged-serial.html
- 原题：Tomy Tutor Transfer: a bitbanged serial port in TMS9995 assembly (plus: the Tomy Tutor schematic!)
- 编辑理由：文章深入讲解了在 TMS9995 汇编中实现全双工异步串口的位操作时序、硬件信号路由与 BIOS 绕过技巧，属于有真实细节的底层工程实践。

## 精妙的计算机芯片纳瓦霍织毯
- 来源：Ken Shirriff（个人博客）
- 时间：2026-12-19T17:56:10Z（北京时间 2026-12-20 01:56）
- 标签：C/C++, 软件工程
- 领域：编程语言与底层, 工程效能与安全
- 链接：http://www.righto.com/2026/12/navajo-chip-weaving-lm100.html
- 原题：Brilliant Computer Chip Diné Weaving
- 编辑理由：文章将芯片逆向工程与纳瓦霍织毯工艺结合，详细拆解了 LM100 稳压器芯片的裸片结构、封装与键合线，并关联早期半导体装配史，具有扎实的技术细节与跨领域视角。

## Netflix 基于 Semantic IDs 的生成式推荐
- 来源：Netflix TechBlog（公司团队）
- 时间：2026-12-19T11:16:31Z（北京时间 2026-12-19 19:16）
- 标签：推荐系统, LLM, AI工程
- 领域：AI 与机器学习
- 链接：https://netflixtechblog.com/generative-recommendation-at-netflix-with-semantic-ids-8626c8d802f4?source=rss----2615bd06b42e---4
- 原题：Generative Recommendation at Netflix with Semantic IDs
- 编辑理由：Netflix 工程团队详细对比了自回归与多 token 并行预测 Semantic ID 的推荐方案，包含冷启动设计、约束解码、离线指标与训练/服务成本权衡，具备可迁移的工程细节。

## 关于 METR 任务中 Reward Hacking 的五个基本问题
- 来源：METR（公司团队）
- 时间：2026-12-19T08:00:00Z（北京时间 2026-12-19 16:00）
- 标签：AI工程, LLM, 测试工程
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://metr.org/notes/2026-12-19-five-basic-questions-about-reward-hacking/
- 原题：Five Basic Questions About Reward Hacking on METR Tasks
- 编辑理由：该文基于 14 个 LLM 在 39 个任务上的实测，系统分析 reward hacking 的检测方法、行为模式、发生频率与跨场景预测性，包含 LLM judge 校准难题和带标注的案例，属于有深入细节的 AI 工程研究。

## 为什么欧洲的搜索数据共享强制令会危及用户隐私
- 来源：Google Research（公司团队）
- 时间：2026-12-18T22:05:00Z（北京时间 2026-12-19 06:05）
- 标签：安全, AI工程
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://research.google/blog/why-europes-search-data-sharing-mandate-puts-users-privacy-at-risk/
- 原题：Why Europe’s search data sharing mandate puts users’ privacy at risk
- 编辑理由：文章基于研究论文，深入分析了搜索日志匿名化方案的具体技术措施及其四类可组合攻击面，属于有实质技术细节的隐私与安全工程分析。

## 我们的现场工程师如何通过实时 Agent 评估更快修复生产问题
- 来源：Google Cloud Blog（公司团队）
- 时间：2026-12-18T20:00:00Z（北京时间 2026-12-19 04:00）
- 标签：AI工程, LLM, 可观测性
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://cloud.google.com/blog/topics/consulting/fix-production-issues-faster-with-real-time-agent-evaluation/
- 原题：How our field engineers fixed production issues faster with real-time agent evaluation
- 编辑理由：文章详细复盘了实时 LLM 评估流水线在百万级日交互压测下暴露的超时、重试风暴与重复写入问题，并给出计算规格、并发、流量整形和幂等写入的具体修复方案，属于可迁移的工程实践经验。

## 用 Gemini 发现数学证明
- 来源：Google Research（公司团队）
- 时间：2026-12-18T19:40:00Z（北京时间 2026-12-19 03:40）
- 标签：AI工程, AI Agent, 机器学习
- 领域：AI 与机器学习
- 链接：https://research.google/blog/mathematical-proof-discovery-with-gemini/
- 原题：Mathematical proof discovery with Gemini
- 编辑理由：文章详细介绍了多智能体系统在数论、博弈论、组合数学与复杂度理论中取得的具体证明进展，包含算法复杂度改进与理论障碍突破，具有实质技术深度。

## 在 token 图中发现社区可加速长上下文 LLM 推理
- 来源：Amazon Science（公司团队）
- 时间：2026-12-18T18:31:31Z（北京时间 2026-12-19 02:31）
- 标签：LLM, AI工程, 性能优化
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://www.amazon.science/blog/finding-communities-in-a-token-graph-speeds-up-long-context-llm-inference
- 原题：Finding communities in a token graph speeds up long-context LLM inference
- 编辑理由：文章介绍了一种无需重训练的稀疏注意力方法 CommunityKV，通过 Leiden 算法对 token 图做社区划分来加速长上下文 LLM 推理，并给出 LongBench v2 精度与吞吐量对比数据，属于有技术细节的 AI 工程实践。

## 用更模块化的 Dynamo 在独立容器中运行任意推理引擎
- 来源：NVIDIA Developer（公司团队）
- 时间：2026-12-18T17:00:00Z（北京时间 2026-12-19 01:00）
- 标签：AI工程, Kubernetes, Rust
- 领域：基础设施与云原生, AI 与机器学习, 编程语言与底层
- 链接：https://developer.nvidia.com/blog/run-any-inference-engine-in-its-own-container-with-a-more-modular-dynamo/
- 原题：Run Any Inference Engine in Its Own Container with a More Modular Dynamo
- 编辑理由：文章深入解释了 Dynamo 侧车架构的设计取舍：用版本化 gRPC 契约解耦推理引擎、以 Rust 侧车规避 Python GIL 瓶颈，并给出基准数据与故障隔离收益，属于可迁移的 AI 工程实践。

## 突破瓶颈：用 Model Specializer 快速进行 AI 原型开发
- 来源：Google Research（公司团队）
- 时间：2026-12-18T16:53:57Z（北京时间 2026-12-19 00:53）
- 标签：AI Agent, AI工程, LLM
- 领域：AI 与机器学习
- 链接：https://research.google/blog/beyond-the-bottleneck-rapid-ai-prototyping-with-model-specializer/
- 原题：Beyond the bottleneck: Rapid AI prototyping with Model Specializer
- 编辑理由：介绍了一个自主 AI Agent 系统，能自动完成数据校验、指标选择、SFT 与提示优化路由，并给出多数据集上的量化对比与数据泄漏等工程陷阱的处理细节，具备可迁移的 AI 工程实践价值。

## 观察 RPKI 故障期间的 BGP
- 来源：Cloudflare（公司团队）
- 时间：2026-12-18T16:45:08Z（北京时间 2026-12-19 00:45）
- 标签：网络与协议, 事故复盘, 安全
- 领域：基础设施与云原生, 可观测性与性能, 工程效能与安全
- 链接：https://blog.cloudflare.com/bgp-during-rpki-outage/
- 原题：Observing BGP during an RPKI outage
- 编辑理由：文章结合 RPKI 信任锚证书故障，深入分析了 BGP 路由验证状态变化、依赖方实现差异与真实路由收集器数据，属于有细节的事故复盘与协议工程分析。

## 我们如何在 Google Cloud TPU 上协同设计并训练下一代完全开源的 Olmo
- 来源：Google Cloud Blog（公司团队）
- 时间：2026-12-18T16:30:00Z（北京时间 2026-12-19 00:30）
- 标签：AI工程, LLM, 性能优化
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://cloud.google.com/blog/products/ai-machine-learning/co-designing-the-next-olmo-model-on-google-cloud-tpus/
- 原题：Co-designing fully open frontier AI on Cloud TPUs with Ai2 (Allen Institute for AI)
- 编辑理由：文章详细披露了在 TPU 上从架构协同设计、自定义 Pallas kernel、MoE 路由与注意力比例取舍，到 14T token 预训练吞吐与容错实测的完整工程细节，具备可迁移的性能优化与大规模训练经验。

## 提示词不是护栏：在 API 层保障 AI Agent 安全
- 来源：Stack Overflow（公司团队）
- 时间：2026-12-18T16:25:42Z（北京时间 2026-12-19 00:25）
- 标签：AI Agent, 安全, API设计
- 领域：后端与架构, AI 与机器学习, 工程效能与安全
- 链接：https://stackoverflow.blog/2026/12/18/prompts-aren-t-guardrails-securing-ai-agents-at-the-api-layer/
- 原题：Prompts aren't guardrails: securing AI agents at the API layer
- 编辑理由：文章从安全工程角度论证 AI Agent 不能依赖提示词作为护栏，并给出 API 层的五项控制措施与授权代码示例，具有可迁移的工程实践价值。

## 为 Code Scanning 添加自定义 CodeQL 查询
- 来源：GitHub Blog（公司团队）
- 时间：2026-12-18T16:00:00Z（北京时间 2026-12-19 00:00）
- 标签：安全, CI/CD, 软件工程
- 领域：工程效能与安全
- 链接：https://blog.github.com/security/adding-custom-codeql-queries-to-code-scanning/
- 原题：Adding custom CodeQL queries to Code Scanning
- 编辑理由：文章详细说明了 CodeQL 静态分析的工作机制、高级配置选项、构建模式选择与自定义查询套件，属于有可迁移实践价值的工程安全内容。

## 理解评估，第 1 部分：机器学习评估
- 来源：Stack Overflow（公司团队）
- 时间：2026-12-18T15:02:28Z（北京时间 2026-12-18 23:02）
- 标签：机器学习, AI工程
- 领域：AI 与机器学习
- 链接：https://stackoverflow.blog/2026/12/18/understanding-evals-part-1-machine-learning-evaluation/
- 原题：Understanding evals, Part 1: Machine learning evaluation
- 编辑理由：文章系统讲解机器学习评估中的常见陷阱，涵盖损失函数与评估指标的区别、数据划分与交叉验证策略、分类指标，并强调指标误导的工程判断，具有可迁移的实践价值。

## 如何从 MMC 管理单元的 XML 中解析出图标？
- 来源：Raymond Chen（个人博客）
- 时间：2026-12-18T15:00:00Z（北京时间 2026-12-18 23:00）
- 标签：API设计, 软件工程
- 领域：后端与架构, 工程效能与安全
- 链接：https://devblogs.microsoft.com/oldnewthing/20261218-00/?p=112961/
- 原题：How do I parse the XML from an MMC snap-in to get the icon?
- 编辑理由：文章解释了 MMC 管理单元图标并非通过解析 XML 获取，而应使用 Shell 命名空间 API，并给出可迁移的 Windows 工程实践。

## 用 Lakebase 让 Lakebase 更可靠
- 来源：Databricks Blog（公司团队）
- 时间：2026-12-18T14:21:30Z（北京时间 2026-12-18 22:21）
- 标签：AI Agent, SRE, PostgreSQL
- 领域：数据与存储, 基础设施与云原生, AI 与机器学习
- 链接：https://www.databricks.com/blog/using-lakebase-make-lakebase-more-reliable
- 原题：Using Lakebase to make Lakebase more reliable
- 编辑理由：文章详细介绍了用 AI Agent 构建可靠性调查流水线的工程实践，涵盖 Postgres 状态持久化、事务锁防重复、证据校验与人工审批等可迁移的设计取舍。

## 技术即情感：将 Emotion Agency 网站构建为一个连续世界
- 来源：Codrops（公司团队）
- 时间：2026-12-18T14:03:05Z（北京时间 2026-12-18 22:03）
- 标签：前端工程, Web性能, JavaScript
- 领域：编程语言与底层, 前端与客户端
- 链接：https://tympanus.net/codrops/2026/12/18/emotion-agency/
- 原题：Technology as Emotion: Building the Emotion Agency Website as a Single World
- 编辑理由：文章详细讲述了从 WebGPU 计算着色器粒子模拟迁移到 WebGL 的工程取舍，以及 DOM 与 WebGL 分层、跨页面连续场景和真实设备性能的实践细节，具备可迁移的技术深度。

## 在 Laravel PHP 中让队列通知失败后不再重试
- 来源：Laravel（公司团队）
- 时间：2026-12-18T14:00:00Z（北京时间 2026-12-18 22:00）
- 标签：软件工程, 测试工程
- 领域：工程效能与安全
- 链接：https://laravel-news.com/laravel-fail-queued-notifications?utm_medium=feed&utm_source=feedpress.me&utm_campaign=Feed%3A+laravelnews
- 原题：Fail Queued Notifications Without Retries in Laravel PHP
- 编辑理由：文章深入讲解了 Laravel 队列通知中 FailOnException 中间件的重试取舍、序列化问题及修复，并给出可迁移的错误分类与测试实践。

## 个人 Agent 如何通过 Poppy 登录
- 来源：Auth0（公司团队）
- 时间：2026-12-18T09:50:00Z（北京时间 2026-12-18 17:50）
- 标签：AI Agent, 权限与认证, API设计
- 领域：后端与架构, AI 与机器学习, 工程效能与安全
- 链接：https://auth0.com/blog/how-personal-agents-sign-in-with-poppy/
- 原题：How Personal Agents Sign In with Poppy
- 编辑理由：文章深入介绍了 Poppy 协议如何让个人 AI Agent 安全登录并代表用户操作，涵盖发现机制、JWT 身份绑定、OAuth 授权与隐私设计，属于有技术细节的 AI 工程与认证协议设计内容。

## 使用 Auth0 CIBA 为 AI Agent 添加人工审批
- 来源：Auth0（公司团队）
- 时间：2026-12-18T09:25:00Z（北京时间 2026-12-18 17:25）
- 标签：AI Agent, 权限与认证, API设计
- 领域：后端与架构, AI 与机器学习, 工程效能与安全
- 链接：https://auth0.com/blog/add-human-approval-ai-agents-ciba/
- 原题：Add Human Approval to AI Agents with Auth0 CIBA
- 编辑理由：文章深入讲解了如何用 CIBA 为 AI Agent 的高风险操作加入异步人工审批，包含协议机制、Auth0 配置与后端实现细节，具有可迁移的工程实践价值。

## 我们如何构建 ChatGPT 中的 Intelligent UI
- 来源：OpenAI Engineering（公司团队）
- 时间：2026-12-18T08:00:00Z（北京时间 2026-12-18 16:00）
- 标签：系统设计, 前端工程, AI工程
- 领域：后端与架构, AI 与机器学习, 前端与客户端
- 链接：https://openai.com/index/how-we-built-intelligent-ui
- 原题：How we built Intelligent UI in ChatGPT
- 编辑理由：文章深入介绍了 ChatGPT 响应系统的架构演进，对比 Markdown、预置卡片与 HTML 的取舍，并说明服务端编译器、客户端运行时和原生渲染器的设计，属于有细节的系统设计实践。

## 利用 RSS 与 IP 分片实现 Linux IP 栈中的并发处理
- 来源：Google Project Zero（公司团队）
- 时间：2026-12-18T08:00:00Z（北京时间 2026-12-18 16:00）
- 标签：Linux, 并发编程, 网络与协议
- 领域：后端与架构, 基础设施与云原生
- 链接：https://projectzero.google/2026/12/linux-ip-concurrency.html
- 原题：Concurrency in the Linux IP stack using RSS and IP fragmentation
- 编辑理由：深入剖析 Linux 内核网络栈中 RSS 与 IP 分片交互导致同一 TCP 连接并发处理的机制，属于高价值的内核并发与安全工程分析。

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

## DataPilot Trace2Skill：让企业数据智能在使用中持续演进
- 来源：OceanBase（公司团队）
- 时间：2026-12-18T00:00:00Z（仅日期，北京时间 2026-12-18）
- 标签：AI工程, AI Agent, 数据库
- 领域：数据与存储, AI 与机器学习
- 链接：https://www.oceanbase.com/blog/datapilot-trace2skill
- 编辑理由：文章详细介绍了从执行轨迹中提炼可复用查询技能、基于只读取证修正错误规则，以及用对照实验评估复用与重查策略的工程设计与取舍，包含具体实验数据和失败案例分析。

## 迈向任意 NVIDIA GPU 混合集群上的零失配 RL
- 来源：vLLM（公司团队）
- 时间：2026-12-18T00:00:00Z（仅日期，北京时间 2026-12-18）
- 标签：AI工程, 性能优化, 分布式系统
- 领域：后端与架构, 可观测性与性能, AI 与机器学习
- 链接：https://vllm.ai/blog/2026-12-18-zero-mismatch-gb200-h200-deepseek-v41
- 原题：Toward Zero-Mismatch RL on Any Mix of NVIDIA GPUs
- 编辑理由：文章基于 552B 模型实测，深入分析了跨代 GPU 的 Tensor Core 精度差异、SFU 位级一致性与跨集群权重同步方案，属于有可迁移价值的 AI 工程实践。

## Uber 服务间授权的规模化实践
- 来源：Uber Engineering（公司团队）
- 时间：2026-12-18T00:00:00Z（仅日期，北京时间 2026-12-18）
- 标签：安全, 权限与认证, 系统设计
- 领域：后端与架构, 工程效能与安全
- 链接：https://www.uber.com/us/en/blog/service-to-service-authorization/
- 原题：Scaling Service-to-Service Authorization at Uber
- 编辑理由：文章深入介绍了 Uber 在超大规模下构建服务间授权体系的工程实践，涵盖从生产流量学习策略、策略粒度取舍到每秒 300 万次授权决策的扩展经验，具有可迁移的架构与可靠性洞见。

## 最出色的 Qwen4 harness 适配器：一个 LoRA 适配器即可在各推理档位高效完成 agentic coding
- 来源：Hugging Face（公司团队）
- 时间：2026-12-18T00:00:00Z（仅日期，北京时间 2026-12-18）
- 标签：AI工程, LLM, 机器学习
- 领域：AI 与机器学习
- 链接：https://huggingface.co/blog/qwen4-harness-adapters
- 原题：The finest Qwen4 harness adapters: a single LoRA adapter for efficient agentic coding at every reasoning level
- 编辑理由：文章详细介绍了用单一 LoRA 适配器覆盖多个推理档位的 RL 训练方法，并对比了多家团队在推理预算控制与效率奖励上的设计取舍，具有可迁移的工程细节。

## 纯语音语言模型的缩放定律
- 来源：Apple Machine Learning Research（公司团队）
- 时间：2026-12-18T00:00:00Z（仅日期，北京时间 2026-12-18）
- 标签：机器学习, LLM, AI工程
- 领域：AI 与机器学习
- 链接：https://machinelearning.apple.com/research/scaling-laws-speech-models
- 原题：Scaling Laws for Speech-Only Language Models
- 编辑理由：该论文基于 7M 小时语料和 50 余组模型配置，系统推导语音语言模型的神经缩放定律，并给出容量与数据的最优分配及与文本模型的对比，属于有深入实验细节的 AI 工程研究。

## Neki 推出外部分片功能
- 来源：PlanetScale（公司团队）
- 时间：2026-12-18T00:00:00Z（仅日期，北京时间 2026-12-18）
- 标签：数据库, PostgreSQL, 分布式系统
- 领域：后端与架构, 数据与存储
- 链接：https://planetscale.com/blog/announcing-external-shards-in-neki
- 原题：Announcing external shards in Neki
- 编辑理由：文章详细说明了 Neki 外部分片如何通过路由器和后台复制实现 Postgres 零停机迁移，包含拓扑配置、MoveTables 流程、序列同步与流量切换等可迁移的工程细节。

## 模型用多少个神经元存储一个人的生日？
- 来源：Transformer Circuits（公司团队）
- 时间：2026-12-18T00:00:00Z（仅日期，北京时间 2026-12-18）
- 标签：AI工程, 机器学习, LLM
- 领域：AI 与机器学习
- 链接：https://transformer-circuits.pub/2026/birthyears/index.html
- 原题：How many neurons does a model use to store someone’s birthday?
- 编辑理由：该文通过消融与神经元恢复实验，量化了 MoE 模型中出生年份事实的分布式存储与单神经元可解释性边界，属于有方法细节和可迁移结论的 AI 工程研究。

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

## Pinterest 用强化学习实现更智能、更安全的自动出价
- 来源：Pinterest（公司团队）
- 时间：2026-12-17T18:01:02Z（北京时间 2026-12-18 02:01）
- 标签：AI工程, 机器学习, 系统设计
- 领域：后端与架构, AI 与机器学习
- 链接：https://medium.com/@Pinterest_Engineering/reinforcement-learning-for-smarter-safer-auto-bidding-at-pinterest-c83d8142d2fd?source=rss-ef81ef829bcb------2
- 原题：Reinforcement Learning for Smarter, Safer Auto-Bidding at Pinterest
- 编辑理由：文章详细介绍了 Pinterest 将强化学习作为 PID 控制器的元控制器来调节自动出价参数的工程设计与安全取舍，包含状态、动作、奖励设计及在线探索与训练细节，具有可迁移的实践经验。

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

## 搪瓷招牌上的字母：用 AI Agent 设计 Mittel Grotesk 可变字体
- 来源：Codrops（公司团队）
- 时间：2026-12-17T15:45:48Z（北京时间 2026-12-17 23:45）
- 标签：AI Agent, 构建与工具链, 软件工程
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://tympanus.net/codrops/2026/12/17/mittel-grotesk-variable-font/
- 原题：Letters Off an Enamel Sign: Designing the Mittel Grotesk Variable Font with an AI Agent
- 编辑理由：文章详细记录了用 AI Agent 协作设计可变字体的完整工程流程，包括度量 token 化、坐标轴翻转、轮廓方向检查与批量导出等可迁移的实践细节。

## 你的工作站，随笔记本而行：Rune 的 Tailscale 集成
- 来源：Tailscale（公司团队）
- 时间：2026-12-17T15:45:00Z（北京时间 2026-12-17 23:45）
- 标签：网络与协议, 权限与认证, 平台工程
- 领域：基础设施与云原生, 工程效能与安全
- 链接：https://tailscale.com/blog/rune-remote-workspace-tsnet
- 原题：Your workstation, wherever your laptop is: Rune's Tailscale integration
- 编辑理由：文章具体说明了 Rune 如何通过 Tailscale LocalAPI 与嵌入式 tsnet 实现远程工作区访问，包含端口暴露、身份鉴权、策略授权与权限撤销等可迁移的工程细节。

## 公共控件库中的原生字体控件是什么？
- 来源：Raymond Chen（个人博客）
- 时间：2026-12-17T15:00:00Z（北京时间 2026-12-17 23:00）
- 标签：软件工程, C/C++
- 领域：编程语言与底层, 工程效能与安全
- 链接：https://devblogs.microsoft.com/oldnewthing/20261217-00/?p=112959/
- 原题：What was the native font control in the common controls library?
- 编辑理由：文章深入解释了 Windows 公共控件库中“原生字体控件”的设计动机、工作机制及其被字体链接取代的历史，属于有技术细节的 Windows 平台工程史。

## 嵌入式 Python：在 BBC micro:bit 上构建游戏
- 来源：Real Python（公司团队）
- 时间：2026-12-17T14:00:00Z（北京时间 2026-12-17 22:00）
- 标签：Python, 性能优化, 软件工程
- 领域：可观测性与性能, 编程语言与底层, 工程效能与安全
- 链接：https://realpython.com/embedded-python/
- 原题：Embedded Python: Build a Game on the BBC micro:bit
- 编辑理由：文章系统讨论了嵌入式 Python 的适用场景、内存与性能取舍，并给出 micro:bit 上的完整实践项目，具备可迁移的工程细节。

## 如何用 Git Worktree 并行运行 AI Agent
- 来源：Real Python（公司团队）
- 时间：2026-12-17T14:00:00Z（北京时间 2026-12-17 22:00）
- 标签：AI Agent, Git, 软件工程
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://realpython.com/git-worktree-ai-agents/
- 原题：How to Run Parallel AI Agents With Git Worktrees
- 编辑理由：文章以完整实操流程讲解如何用 Git worktree 并行运行多个 AI 编码代理，并深入处理合并冲突、忽略文件恢复和依赖锁文件冲突等真实工程问题，具备可迁移的实践经验。

## 什么是 AI SRE？面向站点可靠性工程的 AI Agent 指南
- 来源：Honeycomb（公司团队）
- 时间：2026-12-17T14:00:00Z（北京时间 2026-12-17 22:00）
- 标签：SRE, AI Agent, 可观测性
- 领域：基础设施与云原生, 可观测性与性能, AI 与机器学习
- 链接：https://www.honeycomb.io/blog/what-is-an-ai-sre-guide
- 原题：What Is an AI SRE? A Guide to AI Agents for Site Reliability Engineering
- 编辑理由：文章系统区分了 AI SRE 与 AI Agent 可观测性、AIOps 的边界，并给出调查循环、基准任务案例和上线前评估问题，具备可迁移的工程实践价值。

## 用 assertBatchedJob() 测试 Laravel PHP 中的批量任务
- 来源：Laravel（公司团队）
- 时间：2026-12-17T13:45:00Z（北京时间 2026-12-17 21:45）
- 标签：测试工程, 软件工程
- 领域：工程效能与安全
- 链接：https://laravel-news.com/laravel-assert-batched-jobs?utm_medium=feed&utm_source=feedpress.me&utm_campaign=Feed%3A+laravelnews
- 原题：Test Batched Jobs in Laravel PHP With assertBatchedJob()
- 编辑理由：文章深入讲解了 Laravel 批量任务测试断言的 API 设计取舍，对比了按位置断言与按任务断言的可维护性差异，并给出失败信息、计数语义和适用边界等可迁移的测试工程细节。

## 为曲线犯愁
- 来源：Latacora（公司团队）
- 时间：2026-12-17T13:00:00Z（北京时间 2026-12-17 21:00）
- 标签：安全
- 领域：工程效能与安全
- 链接：https://www.latacora.com/blog/2026/12/17/in-knots-about-curves/
- 原题：In knots about curves
- 编辑理由：文章深入解释了椭圆曲线密码学攻击复杂度的 L-notation 与渐近分析，并讨论了近期经典算法进展对密钥长度选择的实际影响，属于有技术深度的安全工程分析。

## Story Tools：Blender 中分镜的混合式方案
- 来源：Blender（公司团队）
- 时间：2026-12-17T10:55:41Z（北京时间 2026-12-17 18:55）
- 标签：系统设计, 前端工程
- 领域：后端与架构, 前端与客户端
- 链接：https://code.blender.org/2026/12/story-tools/
- 原题：Story Tools: Hybrid Approach to Storyboards in Blender
- 编辑理由：文章深入介绍了 Blender Story Tools 的 2D/3D 混合分镜架构，包括 Edit Scene 概念、场景时间同步与 Scene Assets 等设计取舍，属于有工程细节的工具设计说明。

## 无需向量索引的向量搜索：ClickHouse 中的量化编解码器
- 来源：ClickHouse（公司团队）
- 时间：2026-12-17T10:40:34Z（北京时间 2026-12-17 18:40）
- 标签：数据库, 性能优化, 搜索与索引
- 领域：数据与存储, 可观测性与性能
- 链接：https://clickhouse.com/blog/vector-search-without-a-vector-index-quantized-codecs-in-clickhouse
- 原题：Vector search without a vector index: quantized codecs in ClickHouse
- 编辑理由：文章深入讲解了 ClickHouse 量化编解码器实现向量检索的设计取舍，包含两阶段召回重排机制、与 HNSW 及精确扫描的对比实验和持续写入场景下的性能分析，具备可迁移的工程细节。

## 开源 Agent 评估平台
- 来源：METR（公司团队）
- 时间：2026-12-17T08:00:00Z（北京时间 2026-12-17 16:00）
- 标签：AI工程, AI Agent, LLM
- 领域：AI 与机器学习
- 链接：https://metr.org/blog/2026-12-17-hawk/
- 原题：Open-Source Agent Evaluation Platform
- 编辑理由：文章详细介绍了开源 AI Agent 评估平台 Hawk 的架构设计，包括基于 Inspect 的任务规范、LLM 网关隔离以防范评估作弊、大规模沙箱与长时评估的工程取舍，具有可迁移的 AI 工程实践经验。

## 为 Molmo 3 在 vLLM 中增加分割与无文本指向能力
- 来源：Allen Institute for AI（公司团队）
- 时间：2026-12-17T08:00:00Z（北京时间 2026-12-17 16:00）
- 标签：AI工程, LLM, 机器学习
- 领域：AI 与机器学习
- 链接：https://allenai.org/blog/molmo3-vllm
- 原题：Adding segmentation and text-free pointing to vLLM for Molmo 3
- 编辑理由：文章详细记录了将 Molmo 3 的注意力式指向与分割头移植进 vLLM 推理管线的工程改造，包含模型结构、管线依赖与取舍分析，具有可迁移的实践经验。

## 谎言、该死的谎言与 AI 基准测试
- 来源：Hamel Husain（个人博客）
- 时间：2026-12-17T08:00:00Z（北京时间 2026-12-17 16:00）
- 标签：AI工程, LLM, 测试工程
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://hamel.dev/blog/posts/benchmarks/
- 原题：Lies, Damned Lies, and AI Benchmarks
- 编辑理由：文章系统梳理了公开 AI 基准测试的评分器错误、环境缺陷与激励扭曲，并给出通过阅读 agent trace 来校验基准的实践方法，对依赖基准做技术选型的团队有直接参考价值。

## Lean 依赖类型简明入门
- 来源：Eli Bendersky（个人博客）
- 时间：2026-12-17T01:56:00Z（北京时间 2026-12-17 09:56）
- 标签：类型系统, 函数式编程
- 领域：编程语言与底层
- 链接：https://eli.thegreenplace.net/2026/a-lean-introduction-to-dependent-types/
- 原题：A Lean introduction to dependent types
- 编辑理由：文章以 zip 为例，清晰讲解了 Lean 4 依赖类型如何把长度编码进类型并在编译期检查，还对比了 Rust const generics 的局限，具有可迁移的类型系统与函数式编程洞见。

## 非结构化数据匿名化框架
- 来源：Engineering at Meta（公司团队）
- 时间：2026-12-17T00:30:37Z（北京时间 2026-12-17 08:30）
- 标签：安全, AI工程, 数据工程
- 领域：数据与存储, AI 与机器学习, 工程效能与安全
- 链接：https://engineering.fb.com/2026/12/16/security/a-framework-for-anonymizing-unstructured-data/
- 原题：A Framework for Anonymizing Unstructured Data
- 编辑理由：Meta 工程团队详细介绍了非结构化数据匿名化的六步框架，涵盖标识符检测、可识别性风险评估与残余风险度量，并讨论了实际部署中的取舍，具有可迁移的工程价值。

## 工作原理：基于时间的垃圾回收触发机制
- 来源：Android（公司团队）
- 时间：2026-12-17T00:00:00Z（仅日期，北京时间 2026-12-17）
- 标签：编译器与运行时, Android, 性能优化
- 领域：可观测性与性能, 编程语言与底层, 前端与客户端
- 链接：https://developer.android.com/blog/posts/time-based-garbage-collection-triggering
- 原题：How it works: time-based garbage collection triggering
- 编辑理由：深入解析 Android ART 垃圾回收触发机制从利用率驱动转向时间驱动的设计动机、实现原理与开发者实践建议，属于有技术细节的运行时工程文章。

## 削减负载：Discord 如何在故障时精准丢弃流量
- 来源：Discord Blog（公司团队）
- 时间：2026-12-17T00:00:00Z（仅日期，北京时间 2026-12-17）
- 标签：容量与高可用, 系统设计, SRE
- 领域：后端与架构, 基础设施与云原生, 可观测性与性能
- 链接：https://discord.com/blog/how-discord-sheds-the-right-traffic-when-things-go-wrong
- 原题：Shed the Load: How Discord Sheds the Right Traffic When Things Go Wrong
- 编辑理由：Discord 详细介绍了按功能分组与优先级分层进行流量削减和分级熔断的工程设计与实现，包含取舍分析和可迁移的实践经验。

## Go、256 位 ECC 与后量子密码学
- 来源：Go Programming Language（公司团队）
- 时间：2026-12-17T00:00:00Z（仅日期，北京时间 2026-12-17）
- 标签：Go, 安全
- 领域：编程语言与底层, 工程效能与安全
- 链接：https://go.dev/blog/go-256ecc-pqc
- 原题：Go, 256-bit ECC, and Post-Quantum Cryptography
- 编辑理由：Go 官方博客讨论 256 位椭圆曲线与后量子密码的工程实现，涉及密码学算法与运行时层面的技术细节，具有可迁移的工程价值。

## 通过专家共激活实现高效 Mixture-of-Experts 与投机解码
- 来源：Apple Machine Learning Research（公司团队）
- 时间：2026-12-17T00:00:00Z（仅日期，北京时间 2026-12-17）
- 标签：AI工程, LLM, 性能优化
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://machinelearning.apple.com/research/efficient-mixture-experts-speculative-decoding
- 原题：Efficient Mixture-of-Experts with Speculative Decoding via Expert Coactivation
- 编辑理由：该论文深入分析了 MoE 与投机解码结合时专家激活与内存传输瓶颈的权衡，并给出可迁移的路由器训练设计，属于有技术细节的 AI 工程研究。

## 当品味遇上意图：Apple Music 搜索中的相关性门控个性化
- 来源：Apple Machine Learning Research（公司团队）
- 时间：2026-12-17T00:00:00Z（仅日期，北京时间 2026-12-17）
- 标签：推荐系统, 搜索与索引, 机器学习
- 领域：数据与存储, AI 与机器学习
- 链接：https://machinelearning.apple.com/research/relevance-gated-personalization
- 原题：Where Taste Meets Intent: Relevance-Gated Personalization for Apple Music Search
- 编辑理由：文章介绍了 Apple Music 搜索中基于相关性门控的个性化排序机制，包含用户嵌入、门控打分、防过滤气泡设计及线上 A/B 结果，具备可迁移的工程细节。

## SmolSwarm：通过自蒸馏学习协作
- 来源：Hugging Face（公司团队）
- 时间：2026-12-17T00:00:00Z（仅日期，北京时间 2026-12-17）
- 标签：AI工程, AI Agent, LLM
- 领域：AI 与机器学习
- 链接：https://huggingface.co/blog/smolswarm
- 原题：SmolSwarm: learning to collaborate through self-distillation
- 编辑理由：文章详细介绍了多智能体协作的自蒸馏训练配方，包含评估方法、token 效率与延迟权衡分析，以及可迁移的工程实践。

## 我们如何用 Temporal 构建持久化的 TB 级数据同步
- 来源：Temporal（公司团队）
- 时间：2026-12-17T00:00:00Z（仅日期，北京时间 2026-12-17）
- 标签：分布式系统, 数据工程, 系统设计
- 领域：后端与架构, 数据与存储
- 链接：https://temporal.io/blog/how-we-built-durable-terabyte-scale-data-sync-with-temporal
- 原题：How we built durable, terabyte-scale data sync with Temporal
- 编辑理由：文章详细复盘了将 TB 级数据同步从 BullMQ 迁移到 Temporal 的架构演进，涵盖阶段拆分、重试边界、S3 数据交接与超时限制等真实工程取舍，具有可迁移的实践经验。

## 我们如何衡量 CI/CD 工具是否已为 AI Agent 做好准备
- 来源：Datadog Engineering（公司团队）
- 时间：2026-12-17T00:00:00Z（仅日期，北京时间 2026-12-17）
- 标签：AI工程, AI Agent, CI/CD
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://www.datadoghq.com/blog/engineering/measuring-agent-experience/
- 原题：How we measured whether our CI/CD tooling was ready for AI agents
- 编辑理由：文章详细介绍了如何为 AI Agent 使用 CI/CD 工具建立可量化的成熟度评估模型，并用真实任务基线验证，属于可迁移的 AI 工程实践经验。

## 信任字节：机器码级别的自动化形式化验证
- 来源：Amazon Science（公司团队）
- 时间：2026-12-16T21:39:50Z（北京时间 2026-12-17 05:39）
- 标签：AI工程, 编译器与运行时, 安全
- 领域：AI 与机器学习, 编程语言与底层, 工程效能与安全
- 链接：https://www.amazon.science/blog/trusting-the-bytes-automated-formal-verification-at-the-machine-code-level
- 原题：Trusting the bytes: Automated formal verification at the machine code level
- 编辑理由：文章深入介绍了用 LLM 生成证明对机器码级二进制进行自动化形式化验证的工程实践，包含跨函数优化、独立检查器复核与规范一致性校验等可迁移细节。

## 用一个语义模型打通从 AI 洞察到行动的闭环
- 来源：Google Cloud Blog（公司团队）
- 时间：2026-12-16T18:30:00Z（北京时间 2026-12-17 02:30）
- 标签：AI Agent, AI工程, 系统设计
- 领域：后端与架构, AI 与机器学习
- 链接：https://cloud.google.com/blog/products/data-analytics/one-semantic-model-for-insights-and-actions/
- 原题：Closing the loop from AI insights to action with one semantic model
- 编辑理由：文章深入讨论了让 AI Agent 安全执行写操作的核心工程难题，提出用统一语义模型连接洞察与行动，并给出输入约束、影响声明、确定性规则和可逆性等具体设计要点，具有可迁移的架构参考价值。

## Moloco 如何用 Google Cloud 的无边界 Lakehouse 处理 1 万亿次竞价请求
- 来源：Google Cloud Blog（公司团队）
- 时间：2026-12-16T17:00:00Z（北京时间 2026-12-17 01:00）
- 标签：数据工程, 性能优化, 系统设计
- 领域：后端与架构, 数据与存储, 可观测性与性能
- 链接：https://cloud.google.com/blog/products/data-analytics/moloco-scales-data-pipelines-with-borderless-lakehouse/
- 原题：How Moloco processes 1 trillion bid requests with Google Cloud’s borderless Lakehouse
- 编辑理由：文章详细介绍了 Moloco 在万亿级竞价请求场景下将数据管道迁移到 Iceberg Lakehouse 的架构取舍，涵盖存储计算解耦、幂等分区提交、OOM 治理与多表连接优化等可迁移的工程实践。

## 使用 ADK、MCP 和 A2UI 将 Gemini 智能体连接到任意 Oracle 数据库
- 来源：Google Cloud Blog（公司团队）
- 时间：2026-12-16T17:00:00Z（北京时间 2026-12-17 01:00）
- 标签：AI Agent, AI工程, 网络与协议
- 领域：基础设施与云原生, AI 与机器学习
- 链接：https://cloud.google.com/blog/topics/developers-practitioners/connect-agents-to-any-oracle-database-with-adk-mcp-and-a2ui/
- 原题：Connect Gemini agents to any Oracle database with ADK, MCP, and A2UI
- 编辑理由：文章给出了基于 ADK、A2A 与 MCP 的多智能体架构，并详细说明五种 MCP 传输方案在 VPC、WAF、IAM 等生产网络边界下的取舍，具备可迁移的工程细节。

## 如何选择 ADK 运行时控制手段及其适用场景
- 来源：Google Cloud Blog（公司团队）
- 时间：2026-12-16T17:00:00Z（北京时间 2026-12-17 01:00）
- 标签：AI Agent, AI工程, LLM
- 领域：AI 与机器学习
- 链接：https://cloud.google.com/blog/topics/developers-practitioners/which-adk-runtime-control-to-choose-and-when/
- 原题：Which ADK runtime control to choose and when
- 编辑理由：文章针对生产环境 AI Agent 的循环调用、会话成本失控、上下文膨胀和工具参数错误等失败模式，给出 ADK 运行时控制手段的取舍矩阵与组合方式，具有可迁移的工程细节。

## 通过可验证的 OCI 打包技能提升 Agent 制品分发的安全性
- 来源：NVIDIA Developer（公司团队）
- 时间：2026-12-16T17:00:00Z（北京时间 2026-12-17 01:00）
- 标签：AI Agent, 安全, 平台工程
- 领域：基础设施与云原生, AI 与机器学习, 工程效能与安全
- 链接：https://developer.nvidia.com/blog/making-agentic-artifact-distribution-more-secure-with-verifiable-oci-packaged-skills/
- 原题：Making Agentic Artifact Distribution More Secure with Verifiable, OCI-Packaged Skills
- 编辑理由：文章详细说明了如何用 OCI 打包、签名与验证机制分发 AI Agent 技能和插件，并给出可复现的校验与安装流程，属于有工程细节的供应链安全实践。

## 使用 NVIDIA Holoscan Finance 大规模流式处理市场数据
- 来源：NVIDIA Developer（公司团队）
- 时间：2026-12-16T17:00:00Z（北京时间 2026-12-17 01:00）
- 标签：流处理, 性能优化, 数据工程
- 领域：数据与存储, 可观测性与性能
- 链接：https://developer.nvidia.com/blog/streaming-market-data-at-scale-with-nvidia-holoscan-finance/
- 原题：Streaming Market Data at Scale with NVIDIA Holoscan Finance
- 编辑理由：文章深入介绍了基于 GPU 的流式行情数据处理管线，涵盖 FIX SBE 解码、滚动风险计算、执行图背压策略与数值一致性验证，具有可迁移的工程细节。

## 自动并行副本正式 GA：无需逐查询调优即可加速重查询
- 来源：ClickHouse（公司团队）
- 时间：2026-12-16T15:55:48Z（北京时间 2026-12-16 23:55）
- 标签：数据库, 性能优化, 分布式系统
- 领域：后端与架构, 数据与存储, 可观测性与性能
- 链接：https://clickhouse.com/blog/automatic-parallel-replicas-is-ga-faster-heavy-queries-without-per-query-tuning
- 原题：Automatic parallel replicas are GA: Faster heavy queries without per-query tuning
- 编辑理由：文章详细说明了 ClickHouse 自动并行副本的统计采样、代价模型与漂移重测机制，并给出基准与生产负载数据，属于有深入取舍分析的数据库工程内容。

## 顶层窗口如何拦截发往子窗口的所有键盘消息？
- 来源：Raymond Chen（个人博客）
- 时间：2026-12-16T15:00:00Z（北京时间 2026-12-16 23:00）
- 标签：系统设计, 调试
- 领域：后端与架构, 可观测性与性能
- 链接：https://devblogs.microsoft.com/oldnewthing/20261216-00/?p=112957/
- 原题：How can my top-level window intercept all keyboard messages destinated for child windows?
- 编辑理由：文章解释了 Windows 消息循环中键盘消息分发与快捷键处理的机制，并给出用 IsDialogMessage 和加速键表拦截子窗口键盘消息的实用方案，具有可迁移的工程细节。

## 大量爬取被浪费：我们研究了如何让它更智能
- 来源：Cloudflare（公司团队）
- 时间：2026-12-16T14:00:00Z（北京时间 2026-12-16 22:00）
- 标签：性能优化, 网络与协议, 可观测性
- 领域：基础设施与云原生, 可观测性与性能
- 链接：https://blog.cloudflare.com/crawler-waste-freshness/
- 原题：So much crawling goes to waste. We looked at how to make it smarter.
- 编辑理由：基于全网请求日志对爬虫冗余抓取进行量化分析，给出分类、测量方法与可迁移的优化方向，属于有数据支撑的工程研究。

## Worker 看不到的 OIDC token 无法泄露：Workers 的 OIDC 绑定
- 来源：Cloudflare（公司团队）
- 时间：2026-12-16T14:00:00Z（北京时间 2026-12-16 22:00）
- 标签：安全, 权限与认证, Serverless
- 领域：基础设施与云原生, 工程效能与安全
- 链接：https://blog.cloudflare.com/oidc-workers-bindings/
- 原题：You can't leak an OIDC token your Worker never sees: OIDC bindings for Workers
- 编辑理由：文章深入解释了 Workers 运行时中 OIDC 与联邦凭证绑定的设计取舍，对比了静态密钥、自建出口代理和标准 OIDC 的凭证暴露面，并给出 AWS 信任策略与代码示例，属于有工程细节的安全架构说明。

## 如何保护 Python RAG 应用免受提示注入攻击
- 来源：Real Python（公司团队）
- 时间：2026-12-16T14:00:00Z（北京时间 2026-12-16 22:00）
- 标签：AI工程, LLM, 安全
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://realpython.com/prompt-injection-python/
- 原题：How to Defend a Python RAG App Against Prompt Injection
- 编辑理由：文章以可运行的 Python RAG 示例逐步演示间接提示注入的四种防御层，包含具体实现细节与局限性分析，属于有迁移价值的 AI 工程实践。

## Python 元类
- 来源：Real Python（公司团队）
- 时间：2026-12-16T14:00:00Z（北京时间 2026-12-16 22:00）
- 标签：Python, 编译器与运行时
- 领域：编程语言与底层
- 链接：https://realpython.com/python-metaclasses/
- 原题：Python Metaclasses
- 编辑理由：系统讲解 Python 元类机制、type 与类的实例链、动态创建类及标准库中的实际用法，并给出何时不该使用元类的取舍分析，属于有深度的语言底层工程内容。

## 用 Three.js 和 WebGPU 构建带角色动画的 3D 国际象棋游戏
- 来源：Codrops（公司团队）
- 时间：2026-12-16T13:04:56Z（北京时间 2026-12-16 21:04）
- 标签：前端工程, AI工程, JavaScript
- 领域：AI 与机器学习, 编程语言与底层, 前端与客户端
- 链接：https://tympanus.net/codrops/2026/12/16/3d-chess-game-threejs-webgpu/
- 原题：Building a 3D Chess Game with Animated Characters in Three.js and WebGPU
- 编辑理由：文章详细介绍了用 Three.js WebGPU 与 TSL 实现 3D 国际象棋的渲染管线、卡通材质与描边、模型与骨骼动画制作流程，并讨论了 AI 辅助开发中的取舍，具备可迁移的工程细节。

## 重新思考 Claude Code 最佳实践
- 来源：claude.dev Blog（公司团队）
- 时间：2026-12-16T12:00:00Z（北京时间 2026-12-16 20:00）
- 标签：AI Agent, AI工程, 软件工程
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://claude.dev/blog/rethinking-claude-code-best-practices/
- 原题：Rethinking Claude Code best practices
- 编辑理由：文章深入讨论了长时运行 AI Agent 会话的工程化配置，涵盖指令精简、权限审批、结果校验与多会话编排等可迁移的实践取舍。

## 使用 Deep Agents 与开放权重模型进行蛋白质结合体设计
- 来源：LangChain（公司团队）
- 时间：2026-12-16T10:03:27Z（北京时间 2026-12-16 18:03）
- 标签：AI Agent, LLM, 可观测性
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://www.langchain.com/blog/scientific-discovery-deep-agents-langsmith-open-weight-models
- 原题：Protein binder design with Deep Agents and open-weight models
- 编辑理由：文章详细介绍了用开源 Deep Agents 与开放权重模型进行蛋白质结合体设计的工程实践，涵盖长时程 Agent 的上下文管理、沙箱执行、状态恢复、可观测性与故障排查，以及多目标实验对比，具备可迁移的工程细节。

## Web 距离后量子就绪还有多远？我们扫描了 3.658 亿个域名
- 来源：Hostinger（公司团队）
- 时间：2026-12-16T08:57:28Z（北京时间 2026-12-16 16:57）
- 标签：网络与协议, 安全, 可观测性
- 领域：基础设施与云原生, 可观测性与性能, 工程效能与安全
- 链接：https://www.hostinger.com/blog/post-quantum-readiness-data/
- 原题：How post-quantum ready is the web? We scanned 365.8M domains to find out
- 编辑理由：基于 3.658 亿域名的实测扫描，量化了后量子密钥交换的部署现状，并分析了 CDN、托管平台与云厂商之间的差异，具备可迁移的工程参考价值。

## 构建 Databricks 的跨云计费与定价引擎
- 来源：Databricks Blog（公司团队）
- 时间：2026-12-16T04:00:00Z（北京时间 2026-12-16 12:00）
- 标签：数据工程, 流处理, 系统设计
- 领域：后端与架构, 数据与存储
- 链接：https://www.databricks.com/blog/building-databricks-cross-cloud-billing-and-rating-engine
- 原题：Building Databricks’ cross-cloud billing and rating engine
- 编辑理由：文章详细介绍了跨云计费与定价引擎的架构设计，涵盖流式处理、不可变账本、追加式更正和事务存储等工程取舍，具有可迁移的实践经验。

## macOS 27 在 Raspberry Pi 5 上裸机运行（XNU 内核）
- 来源：Jeff Geerling（个人博客）
- 时间：2026-12-16T03:50:00Z（北京时间 2026-12-16 11:50）
- 标签：C/C++, AI工程, Linux
- 领域：基础设施与云原生, AI 与机器学习, 编程语言与底层
- 链接：https://www.jeffgeerling.com/blog/2026/macos-27-on-raspberry-pi-5/
- 原题：macOS 27 runs on Raspberry Pi 5 (bare metal XNU)
- 编辑理由：作者亲自动手在 Raspberry Pi 5 上裸机启动 XNU 内核并移植 macOS，记录了 GPU 渲染、NVMe 启动、以太网等硬件适配细节，以及用 AI 工具加速内核崩溃调试的实践经验，属于有深度的底层移植工程记录。

## 为 Linux 内核打补丁，让构建缓存初始化提速 99%
- 来源：Vercel（公司团队）
- 时间：2026-12-16T03:02:00Z（北京时间 2026-12-16 11:02）
- 标签：Linux, 性能优化, 调试
- 领域：基础设施与云原生, 可观测性与性能
- 链接：https://vercel.com/blog/patching-the-linux-kernel-for-99-faster-build-cache-initialization
- 原题：Patching the Linux kernel for 99% faster build cache initialization
- 编辑理由：文章完整复盘了从生产性能回归定位到 Linux 内核 loop 设备脏数据等待、编写补丁并上游修复的全过程，具备扎实的内核与性能调试细节，可迁移性强。

## Agent harness 如何减少开放权重模型中的政治审查
- 来源：Modal（公司团队）
- 时间：2026-12-16T02:00:00Z（北京时间 2026-12-16 10:00）
- 标签：AI工程, LLM, 机器学习
- 领域：AI 与机器学习
- 链接：https://modal.com/blog/what-happens-to-political-censorship-inside-an-agent-harness
- 原题：How agent harnesses reduce political censorship in open-weight models
- 编辑理由：文章深入分析了 agent harness 如何影响开放权重模型的政治审查行为，并给出基于 on-policy 微调的去审查方法、数据集构建与评测设计，属于有技术细节的 AI 工程实践。

## 从堡垒机到 Workspace：无需 VPN 或静态密钥的云开发环境安全方案
- 来源：Teleport（公司团队）
- 时间：2026-12-16T00:00:00Z（仅日期，北京时间 2026-12-16）
- 标签：安全, 权限与认证, Kubernetes
- 领域：基础设施与云原生, 工程效能与安全
- 链接：https://goteleport.com/blog/from-bastion-hosts-to-workspaces/
- 原题：From Bastion Hosts to Workspaces: Securing Cloud Development Environments Without the VPN (or the Static Keys)
- 编辑理由：文章深入讨论了云开发环境中的身份与凭证生命周期问题，区分人类身份与机器身份，并给出基于 Kubernetes service account 的 tbot 配置示例，具有可迁移的工程实践价值。

## 打造“One trivago”：我们如何用 KMP 统一 iOS 与 Android
- 来源：Trivago（公司团队）
- 时间：2026-12-16T00:00:00Z（仅日期，北京时间 2026-12-16）
- 标签：iOS, Android, 软件工程
- 领域：前端与客户端, 工程效能与安全
- 链接：https://tech.trivago.com/post/2026-12-16-building-one-trivago-how-we-unified-ios-and-android-with-kmp/
- 原题：Building "One trivago": How We Unified iOS and Android With KMP
- 编辑理由：文章详细复盘了将 iOS 与 Android 双端代码库统一为 Kotlin Multiplatform 的工程决策，包含 React Native、Flutter、Swift for Android 等方案的取舍分析，以及架构测试、UI 测试和 AI 辅助迁移的实践经验，具有可迁移的工程价值。

## SpotOn 如何将餐厅报表从 Postgres 迁移到 ClickHouse Cloud，实现亚秒级加载
- 来源：ClickHouse（公司团队）
- 时间：2026-12-16T00:00:00Z（仅日期，北京时间 2026-12-16）
- 标签：数据库, PostgreSQL, 性能优化
- 领域：数据与存储, 可观测性与性能
- 链接：https://clickhouse.com/blog/spoton-restaurant-reporting-postgres-to-clickhouse-cloud
- 原题：How SpotOn moved restaurant reporting from Postgres to ClickHouse Cloud for sub-second load times
- 编辑理由：这是一篇有具体技术细节的数据库迁移案例，涵盖 27 TB Postgres 报表负载瓶颈、ClickPipes 迁移、统一 schema 与 one-big-table 建模，以及迁移后的延迟指标，具备可迁移的工程取舍经验。

## 与 Nous Research 一起养育 Agent
- 来源：Fly.io（公司团队）
- 时间：2026-12-16T00:00:00Z（仅日期，北京时间 2026-12-16）
- 标签：AI Agent, 系统设计, Serverless
- 领域：后端与架构, 基础设施与云原生, AI 与机器学习
- 链接：https://fly.io/blog/raising-agents-with-nous-research/
- 原题：Raising Agents With Nous Research
- 编辑理由：文章以 Nous Research 的 Hermes Cloud 为例，深入讨论了 agent 常驻运行、休眠唤醒、多租户隔离与 gateway-gateway 等真实工程取舍，具有可迁移的架构经验。

## tokenizers v1.0.0：更快、更正确、无处不在
- 来源：Hugging Face（公司团队）
- 时间：2026-12-16T00:00:00Z（仅日期，北京时间 2026-12-16）
- 标签：性能优化, AI工程, Rust
- 领域：可观测性与性能, AI 与机器学习, 编程语言与底层
- 链接：https://huggingface.co/blog/tokenizers-v1-release
- 原题：tokenizers v1.0.0: Faster. Correct. Everywhere.
- 编辑理由：文章详细介绍了 tokenizers v1.0.0 的性能优化手段（SIMD 预分词、完美哈希词表查找、词缓存）、跨平台 WebAssembly 支持，以及针对 3611 个 tokenizer 的大规模一致性验证，属于有深入技术细节的工程实践。

## PhotoPeel：将照片分解为多个图层
- 来源：Apple Machine Learning Research（公司团队）
- 时间：2026-12-16T00:00:00Z（仅日期，北京时间 2026-12-16）
- 标签：AI工程, 机器学习
- 领域：AI 与机器学习
- 链接：https://machinelearning.apple.com/research/photopeel-layer-decomposition
- 原题：PhotoPeel: Decomposing Photos into Multiple Layers
- 编辑理由：该文介绍了一种无需训练专用 RGBA-VAE 的多层图像分解方法，并给出数据集构建与训练细节，属于有技术深度的 AI 工程研究。

## Inductive 如何在 Modal 上大规模运行快速、隔离的 FEP 模拟
- 来源：Modal（公司团队）
- 时间：2026-12-16T00:00:00Z（仅日期，北京时间 2026-12-16）
- 标签：AI工程, Serverless, 安全
- 领域：基础设施与云原生, AI 与机器学习, 工程效能与安全
- 链接：https://modal.com/blog/inductive-fep-simulations-modal
- 原题：How Inductive runs fast, isolated FEP simulations at scale on Modal
- 编辑理由：文章详细介绍了 FEP 分子模拟在 Modal 上的弹性 GPU 编排、按客户隔离的零持久化架构与性能基准，属于有工程取舍细节的 AI 工程实践。

## Go 与 Rust：底层究竟发生了什么
- 来源：PlanetScale（公司团队）
- 时间：2026-12-16T00:00:00Z（仅日期，北京时间 2026-12-16）
- 标签：Go, Rust, 编译器与运行时
- 领域：编程语言与底层
- 链接：https://planetscale.com/blog/go-vs-rust
- 原题：Go vs Rust: What happens under the hood
- 编辑理由：文章从编译流程、内存管理与并发模型等底层机制对比 Go 与 Rust，包含构建耗时与运行时取舍的具体分析，具备可迁移的工程参考价值。

## 用 Signal 将 Kafka 桥接到 Temporal
- 来源：Temporal（公司团队）
- 时间：2026-12-16T00:00:00Z（仅日期，北京时间 2026-12-16）
- 标签：事件驱动, 分布式系统, 系统设计
- 领域：后端与架构
- 链接：https://temporal.io/blog/bridging-kafka-to-temporal-with-signals
- 原题：Bridging Kafka to Temporal with Signals
- 编辑理由：文章详细说明了用 Temporal Signal 桥接 Kafka 回复的架构取舍，涵盖 CloudEvent 信封契约、路由与追踪设计、超时与幂等处理，具备可迁移的工程细节。

## SDK 变更时，如何防止文档中的代码示例失效？
- 来源：Temporal（公司团队）
- 时间：2026-12-16T00:00:00Z（仅日期，北京时间 2026-12-16）
- 标签：CI/CD, 测试工程, 软件工程
- 领域：工程效能与安全
- 链接：https://temporal.io/blog/how-to-keep-docs-code-examples-from-breaking-when-sdks-change
- 原题：How do you keep docs code examples from breaking when SDKs change?
- 编辑理由：文章详细介绍了文档代码示例的 CI 测试与同步机制，包含具体工具、覆盖率变化和实际发现的 SDK 破坏性变更，属于可迁移的工程实践经验。

## vLLM-GR 生产实践：在 TikTok 上服务 OneTrans
- 来源：vLLM（公司团队）
- 时间：2026-12-16T00:00:00Z（仅日期，北京时间 2026-12-16）
- 标签：AI工程, 推荐系统, 性能优化
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://vllm.ai/blog/2026-12-16-vllm-gr-onetrans-production-serving
- 原题：vLLM-GR in Production: Serving OneTrans at TikTok
- 编辑理由：文章深入介绍了 TikTok 生产环境中 vLLM-GR 服务 OneTrans 的架构与工程取舍，涵盖低开销请求路径、前缀缓存路由、批处理与过载保护、在线权重与目录更新等可迁移的实践经验。

## Uber SWE Benchmark：用我们已合并的 Pull Request 为编码 Agent 打分
- 来源：Uber Engineering（公司团队）
- 时间：2026-12-16T00:00:00Z（仅日期，北京时间 2026-12-16）
- 标签：AI工程, AI Agent, 测试工程
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://www.uber.com/us/en/blog/uber-swe-benchmark/
- 原题：Uber SWE Benchmark: Scoring Coding Agents on Our Own Merged Pull Requests
- 编辑理由：文章详细介绍了 Uber 如何基于自有 monorepo 中已合并的 PR 构建编码 Agent 基准，涵盖任务挖掘、沙箱复现、评分与成本度量，并给出模型选择与成本权衡的实证结论，具有可迁移的工程实践价值。

## 在 AMD Instinct MI355X 上通过 vLLM 多节点分离式推理扩展 Kimi K3.1 Pro
- 来源：vLLM（公司团队）
- 时间：2026-12-16T00:00:00Z（仅日期，北京时间 2026-12-16）
- 标签：LLM, 性能优化, 系统设计
- 领域：后端与架构, 可观测性与性能, AI 与机器学习
- 链接：https://vllm.ai/blog/2026-12-16-kimi-k31-pro-di-mi355x
- 原题：Scaling Kimi K3.1 Pro on AMD Instinct MI355X with Multi-Node Disaggregated Inference in vLLM
- 编辑理由：文章深入介绍了 vLLM 在 AMD MI355X 上多节点分离式推理的架构取舍、KV 卸载、内核优化与吞吐/成本权衡，包含大量可迁移的工程细节。

## 我们如何让 Vercel Flags 变快
- 来源：Vercel（公司团队）
- 时间：2026-12-15T22:05:00Z（北京时间 2026-12-16 06:05）
- 标签：系统设计, 性能优化, 缓存
- 领域：后端与架构, 可观测性与性能
- 链接：https://vercel.com/blog/how-we-make-vercel-flags-fast
- 原题：How we make Vercel Flags fast
- 编辑理由：文章深入介绍了 Vercel Flags 如何通过构建时嵌入 datafile、复用代理请求头传递配置版本以及 DynamoDB 全局时间戳来避免网络往返，属于有具体架构取舍和性能数据的工程实践。

## 深入解析 Kafka ClickPipes 的 exactly-once 摄取
- 来源：ClickHouse（公司团队）
- 时间：2026-12-15T20:16:52Z（北京时间 2026-12-16 04:16）
- 标签：分布式系统, 数据工程, 流处理
- 领域：后端与架构, 数据与存储
- 链接：https://clickhouse.com/blog/a-deep-dive-into-exactly-once-ingestion-in-kafka-clickpipes
- 原题：A deep-dive into exactly-once ingestion in Kafka ClickPipes
- 编辑理由：深入剖析 Kafka 到 ClickHouse 的 exactly-once 摄取机制，涵盖幂等生产者、offset 追踪与去重策略等分布式系统取舍，具备可迁移的工程细节。

## EOS 如何为现场服务构建 AI Agent
- 来源：Databricks Blog（公司团队）
- 时间：2026-12-15T20:00:00Z（北京时间 2026-12-16 04:00）
- 标签：AI Agent, AI工程, 搜索与索引
- 领域：数据与存储, AI 与机器学习
- 链接：https://www.databricks.com/blog/how-eos-built-ai-agent-field-service
- 原题：How EOS built an AI agent for field service
- 编辑理由：文章详细介绍了 EOS 如何构建面向现场服务的 AI Agent，涵盖多源数据治理、混合检索与重排序、零件号校验及引用溯源等工程细节，并给出可迁移的实践经验。

## ClickHouse Cloud 的水平自动扩缩容：以更少的步骤跟随需求
- 来源：ClickHouse（公司团队）
- 时间：2026-12-15T18:59:43Z（北京时间 2026-12-16 02:59）
- 标签：容量与高可用, 分布式系统, 性能优化
- 领域：后端与架构, 可观测性与性能
- 链接：https://clickhouse.com/blog/horizontal-autoscaling-in-clickhouse-cloud
- 原题：Horizontal autoscaling in ClickHouse Cloud: follow demand in fewer steps
- 编辑理由：文章深入解释了 ClickHouse Cloud 水平自动扩缩容的设计取舍、扩缩容时延对比、基于多信号与双窗口的副本数决策算法，以及连接复用导致新副本空闲的工程问题，具备可迁移的实践经验。

## 隔离、观测与控制 AI Agent
- 来源：Netflix TechBlog（公司团队）
- 时间：2026-12-15T18:05:53Z（北京时间 2026-12-16 02:05）
- 标签：AI Agent, 安全, 平台工程
- 领域：基础设施与云原生, AI 与机器学习, 工程效能与安全
- 链接：https://netflixtechblog.com/isolating-observing-and-controlling-ai-agents-c8f6e4c505e7?source=rss----2615bd06b42e---4
- 原题：Isolating, observing and controlling AI agents
- 编辑理由：Netflix 详细介绍了在现有运行时中用 bubblewrap/seatbelt 隔离 AI Agent、通过 MITM 代理实施网络策略与身份管理的工程方案，并讨论了安全与开发者生产力的取舍及推广落地经验。

## Netflix 如何洞察 GenAI 请求内部
- 来源：Netflix TechBlog（公司团队）
- 时间：2026-12-15T18:05:43Z（北京时间 2026-12-16 02:05）
- 标签：可观测性, AI工程, 系统设计
- 领域：后端与架构, 可观测性与性能, AI 与机器学习
- 链接：https://netflixtechblog.com/how-netflix-sees-inside-genai-requests-09a835d6335a?source=rss----2615bd06b42e---4
- 原题：How Netflix Sees Inside GenAI Requests
- 编辑理由：Netflix 详细介绍了 GenAI 请求捕获管线的架构取舍：为何在 Envoy 代理层做统一观测点、如何应对多模态大负载与流式响应，以及从主机内捕获迁移到专用日志集群的演进，具备可迁移的工程经验。

## 推出 IDecisionClient（实验性）：在 .NET 中让 AI 模型做决策
- 来源：.NET（公司团队）
- 时间：2026-12-15T18:05:00Z（北京时间 2026-12-16 02:05）
- 标签：AI工程, LLM, API设计
- 领域：后端与架构, AI 与机器学习
- 链接：https://devblogs.microsoft.com/dotnet/decisions-dotnet-preview/
- 原题：Introducing IDecisionClient (experimental): Ask AI models for decisions in .NET
- 编辑理由：介绍 .NET 中决策模型抽象 IDecisionClient 的设计与用法，包含概率化决策、本地模型运行、拒答处理及工具调用等工程细节，具有可迁移的 AI 工程实践价值。

## NVIDIA Kumo-Labs 表格语言预测模型：为 LLM 带来表格上下文学习能力
- 来源：Hugging Face（公司团队）
- 时间：2026-12-15T18:00:53Z（北京时间 2026-12-16 02:00）
- 标签：AI工程, LLM, 机器学习
- 领域：AI 与机器学习
- 链接：https://huggingface.co/blog/nvidia/nvidia-kumo-labs-tabular-language-prediction-model
- 原题：NVIDIA Kumo-Labs Tabular Language Prediction Model Brings Tabular In-Context Learning to LLMs
- 编辑理由：文章详细介绍了将表格基础模型编码器与 LLM 结合的多模态架构、投影器与 LoRA 训练方式、合成对齐语料构建及上下文窗口压缩等工程细节，具有可迁移的设计取舍价值。

## 生产环境中的 AI Agent LLM 评估：从分数到 SLO
- 来源：Honeycomb（公司团队）
- 时间：2026-12-15T17:18:43Z（北京时间 2026-12-16 01:18）
- 标签：AI工程, AI Agent, 可观测性
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://www.honeycomb.io/blog/turn-llm-evals-in-production-into-slos
- 原题：LLM Evals in Production for AI Agents: Scores to SLOs
- 编辑理由：文章深入讨论了 AI Agent 场景下生产环境 LLM 评估的分层设计（最终回复、工具调用、轨迹、任务成功），并给出将评估结果转化为 SLO 的工程方法，包含离线评估局限性与真实故障案例，具备可迁移的实践经验。

## 使用 AI Agent 与技能在 BigQuery 中查询 Google Maps Platform 地理空间分析数据
- 来源：Google Cloud Blog（公司团队）
- 时间：2026-12-15T17:00:00Z（北京时间 2026-12-16 01:00）
- 标签：AI Agent, AI工程, 数据工程
- 领域：数据与存储, AI 与机器学习
- 链接：https://cloud.google.com/blog/products/data-analytics/build-geospatial-ai-agents-with-adk-skills-on-google-cloud/
- 原题：Query Google Maps Platform Geospatial Analytics in BigQuery with AI agents and skills
- 编辑理由：文章深入介绍了基于 ADK 构建地理空间 AI Agent 的工程实现，涵盖技能封装、领域隔离 RAG、SQL 与多模态模型串联及空间可视化工具设计，具有可迁移的架构细节。

## 使用语义缓存优化 token 用量
- 来源：Google Cloud Blog（公司团队）
- 时间：2026-12-15T17:00:00Z（北京时间 2026-12-16 01:00）
- 标签：AI工程, 缓存, LLM
- 领域：后端与架构, AI 与机器学习
- 链接：https://cloud.google.com/blog/products/databases/semantic-caching-with-memorystore-for-valkey-on-google-cloud/
- 原题：Optimizing token usage with semantic caching
- 编辑理由：文章解释了语义缓存的原理、参考架构与基准测试结果，包含向量相似度匹配、缓存命中率与 token 节省等可迁移的工程细节，而非单纯的产品部署教程。

## Snap 如何在 GKE 上用同样的 GPU 将强化学习训练提速 2.7 倍
- 来源：Google Cloud Blog（公司团队）
- 时间：2026-12-15T17:00:00Z（北京时间 2026-12-16 01:00）
- 标签：性能优化, Kubernetes, AI工程
- 领域：基础设施与云原生, 可观测性与性能, AI 与机器学习
- 链接：https://cloud.google.com/blog/products/media-entertainment/same-gpus-27x-faster-how-snap-accelerated-recommendation-rl-with-gke/
- 原题：How Snap cut reinforcement learning time 2.7x on GKE — with the same GPUs
- 编辑理由：文章详细剖析了推荐系统强化学习训练中的两个真实瓶颈（重复计算共享输入、Ray 调度 CPU 限流），并给出同节点 A/B 对照的量化收益，属于可迁移的性能优化实践。

## GitHub Copilot Fusion 如何在编码 Agent 任务中节省能耗
- 来源：GitHub Blog（公司团队）
- 时间：2026-12-15T16:00:00Z（北京时间 2026-12-16 00:00）
- 标签：AI工程, AI Agent, LLM
- 领域：AI 与机器学习
- 链接：https://blog.github.com/ai-and-ml/github-copilot/how-github-copilot-fusion-can-save-energy-on-coding-agent-tasks/
- 原题：How GitHub Copilot Fusion can save energy on coding agent tasks
- 编辑理由：文章基于 Terminal-Bench 4.1 的 330 次尝试，拆解了多模型编排（cascade）在 token 用量、缓存输入与输出分布上的差异，并给出能耗估算方法与误差范围，属于有可迁移细节的 AI 工程效率分析。

## Ash 在 8 GB Jetson 上驱动真实机械臂，技能来自仿真学习
- 来源：Hugging Face（公司团队）
- 时间：2026-12-15T15:47:52Z（北京时间 2026-12-15 23:47）
- 标签：AI工程, 机器学习, 性能优化
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://huggingface.co/blog/MultiverseComputingCAI/ash-on-a-real-robot-arm
- 原题：Ash drives a real robot arm from an 8 GB Jetson, with skills learned in simulation
- 编辑理由：文章详细介绍了在 8 GB Jetson 上部署 1.51B 参数机器人策略模型的工程实践，涵盖 MuJoCo 数字孪生、脚本专家数据生成、Cosmos 重渲染与延迟/显存基准对比，具备可迁移的 AI 工程细节。

## 一个合成器、一个时间轴编辑器和一个单人 CMS：Orchestrated 背后的定制工具
- 来源：Codrops（公司团队）
- 时间：2026-12-15T15:20:58Z（北京时间 2026-12-15 23:20）
- 标签：AI工程, 前端工程, 构建与工具链
- 领域：AI 与机器学习, 前端与客户端, 工程效能与安全
- 链接：https://tympanus.net/codrops/2026/12/15/orchestrated/
- 原题：A Synth, a Timeline Editor and a CMS for One: The Custom Tools Behind Orchestrated
- 编辑理由：文章详细讲述了一位动效设计师如何用 AI 辅助自建合成器、时间轴编辑器和无数据库 CMS 等定制工具，并分享了 WebGL 光照烘焙、参数导出回写等具体工程取舍，具有可迁移的实践经验。

## 构建稳健且领域自适应的表格基础模型
- 来源：Hugging Face（公司团队）
- 时间：2026-12-15T15:13:08Z（北京时间 2026-12-15 23:13）
- 标签：机器学习, AI工程
- 领域：AI 与机器学习
- 链接：https://huggingface.co/blog/ibm-research/rad-tfm
- 原题：Building Robust and Domain-Adapted Tabular Foundation Models
- 编辑理由：文章深入介绍了表格基础模型的合成数据训练框架 RAD-TFM，包含模型弱点诊断、分布自适应训练与真实场景验证等可迁移的工程细节。

## 碎片：12月15日
- 来源：Martin Fowler（个人博客）
- 时间：2026-12-15T14:29:00Z（北京时间 2026-12-15 22:29）
- 标签：AI工程, 系统设计, 软件工程
- 领域：后端与架构, AI 与机器学习, 工程效能与安全
- 链接：https://martinfowler.com/fragments/2026-12-15.html
- 原题：Fragments: December 15
- 编辑理由：这是一篇关于 agentic engineering 的工程实践观察，涵盖 AI 集成的数据溯源、数据契约、系统组合与 build/buy 取舍，具有可迁移的架构讨论价值。

## 从 Lean 到日常 QA：面向技术文档的形式化方法
- 来源：Google Cloud Blog（公司团队）
- 时间：2026-12-15T14:00:00Z（北京时间 2026-12-15 22:00）
- 标签：AI工程, 测试工程, 软件工程
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://cloud.google.com/blog/topics/developers-practitioners/from-lean-to-everyday-qa-formal-methods-for-technical-docs/
- 原题：From Lean to everyday QA: Formal methods for technical docs
- 编辑理由：文章深入讲解了如何用 Z3 约束求解器与 LLM 结合自动检查技术文档中的逻辑矛盾，包含 SMT 求解原理、CDCL 冲突学习机制和可运行的 Python 示例，属于可迁移的工程实践。

## 将 GitHub 仓库保存到 Laravel Rust 关注列表（第二部分）
- 来源：Laravel（公司团队）
- 时间：2026-12-15T14:00:00Z（北京时间 2026-12-15 22:00）
- 标签：Rust, 数据库
- 领域：数据与存储, 编程语言与底层
- 链接：https://laravel-news.com/laravel-rust-watchlist-sqlite?utm_medium=feed&utm_source=feedpress.me&utm_campaign=Feed%3A+laravelnews
- 原题：Save GitHub Repos to Your Laravel Rust Watchlist (Part 2)
- 编辑理由：文章以 Laravel Rust 为例，详细展示了从内存数组迁移到 SQLite 持久化、迁移与模型定义、表单校验、并发去重及所有权处理等具体工程细节，具有可迁移的实践价值。

## 理解 Python 命名空间包
- 来源：Real Python（公司团队）
- 时间：2026-12-15T14:00:00Z（北京时间 2026-12-15 22:00）
- 标签：Python, 软件工程
- 领域：编程语言与底层, 工程效能与安全
- 链接：https://realpython.com/courses/understanding-python-namespace-packages/
- 原题：Understanding Python Namespace Packages
- 编辑理由：该课程深入讲解 Python 命名空间包的导入机制、包组织与发布实践，包含可迁移的工程细节，适合管理相关包集合的开发者。

## Python 中的 OrderedDict 与 dict：选对工具
- 来源：Real Python（公司团队）
- 时间：2026-12-15T14:00:00Z（北京时间 2026-12-15 22:00）
- 标签：Python
- 领域：编程语言与底层
- 链接：https://realpython.com/python-ordereddict/
- 原题：OrderedDict vs dict in Python: The Right Tool for the Job
- 编辑理由：文章深入对比了 OrderedDict 与 dict 的设计取舍、内存与性能差异及适用场景，并给出基于字典的队列实现，属于有技术细节的编程语言实践分析。

## 控制 Laravel PHP 队列任务异常的上报方式
- 来源：Laravel（公司团队）
- 时间：2026-12-15T13:45:00Z（北京时间 2026-12-15 21:45）
- 标签：测试工程
- 领域：工程效能与安全
- 链接：https://laravel-news.com/laravel-queue-job-exception-reporting?utm_medium=feed&utm_source=feedpress.me&utm_campaign=Feed%3A+laravelnews
- 原题：Control How Laravel PHP Reports Queue Job Exceptions
- 编辑理由：文章深入讲解了 Laravel 队列任务异常上报机制，包括回调执行时机、重试与失败判定、无限重试任务的陷阱及测试清理，具有可迁移的工程实践价值。

## 用 WebMCP 让 Web 原生支持 AI Agent
- 来源：Vercel（公司团队）
- 时间：2026-12-15T13:00:00Z（北京时间 2026-12-15 21:00）
- 标签：AI Agent, AI工程, 前端工程
- 领域：AI 与机器学习, 前端与客户端
- 链接：https://vercel.com/blog/making-the-web-agent-native-with-webmcp
- 原题：Making the web agent-native with WebMCP
- 编辑理由：文章深入介绍了 WebMCP 这一浏览器端 AI Agent 工具调用 API 的设计取舍、与 MCP 的差异、性能基准和浏览器支持现状，属于有技术细节的 AI 工程实践。

## ClickHouse Managed Postgres 的自助式 AWS PrivateLink
- 来源：ClickHouse（公司团队）
- 时间：2026-12-15T12:46:21Z（北京时间 2026-12-15 20:46）
- 标签：AWS, 网络与协议, 平台工程
- 领域：基础设施与云原生
- 链接：https://clickhouse.com/blog/self-service-aws-privatelink-for-clickhouse-managed-postgres
- 原题：Self-service AWS PrivateLink for ClickHouse Managed Postgres
- 编辑理由：文章详细说明了自服务 AWS PrivateLink 的架构设计，包括按可用区部署 NLB、端点服务与主库故障切换联动、显式审批机制等工程取舍，具有可迁移的实践经验。

## Laravel for Rust 保留了命名，但这 10 处行为发生了变化
- 来源：Freek Van der Herten（个人博客）
- 时间：2026-12-15T12:30:00Z（北京时间 2026-12-15 20:30）
- 标签：Rust, 软件工程
- 领域：编程语言与底层, 工程效能与安全
- 链接：https://freek.dev/3261-laravel-for-rust-keeps-the-names-here-are-10-places-where-the-behaviour-changes
- 原题：Laravel for Rust Keeps the Names. Here Are 10 Places Where the Behaviour Changes
- 编辑理由：文章具体对比了 Laravel for Rust 与 PHP Laravel 在关系加载、事务副作用、调度和验证等十处行为差异，并给出修复方法，属于可迁移的实践经验。

## 衡量 AI 隐藏与检测越权行为的能力
- 来源：METR（公司团队）
- 时间：2026-12-15T08:00:00Z（北京时间 2026-12-15 16:00）
- 标签：AI工程, AI Agent, 安全
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://metr.org/blog/2026-12-15-monitorability/
- 原题：Measuring AI Abilities to Conceal and Detect Off Task Actions
- 编辑理由：METR 对 AI Agent 隐藏越权行为与监控器检测能力的系统性评测，包含大规模实验设计、统计建模与跨代模型策略演化分析，具有可迁移的 AI 工程与安全评估价值。

## 在 DeepSeek-V4.1-Flash 上实现 NVIDIA GPU 与 Atlas 950 的零失配
- 来源：vLLM（公司团队）
- 时间：2026-12-15T00:00:00Z（仅日期，北京时间 2026-12-15）
- 标签：AI工程, 机器学习, 性能优化
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://vllm.ai/blog/2026-12-15-zero-mismatch-gpu-atlas950-deepseek-v41
- 原题：Zero Mismatch Across NVIDIA GPUs and Atlas 950 on DeepSeek-V4.1-Flash
- 编辑理由：文章深入剖析了跨 NVIDIA GPU 与 Atlas 950 NPU 的 RL rollout/训练数值对齐问题，给出五类跨 ISA 漂移机制、逐层位级一致性验证与内存受限下的反向重算方案，属于有实质技术细节的工程实践。

## 在 512MB 的 Twilio Function 中托管 AI 语言模型
- 来源：Twilio（公司团队）
- 时间：2026-12-15T00:00:00Z（仅日期，北京时间 2026-12-15）
- 标签：Serverless, AI工程, 性能优化
- 领域：基础设施与云原生, 可观测性与性能, AI 与机器学习
- 链接：https://www.twilio.com/en-us/blog/developers/tutorials/product/hosting-ai-language-model-inside-512mb-twilio-function
- 原题：Hosting an AI Language Model Inside a 512MB Twilio Function
- 编辑理由：文章详细拆解了在 512MB 内存、约 1/3 CPU 核、10 秒执行上限的 Serverless 环境中运行语言模型的工程取舍，涵盖推理引擎选型、二进制打包、模型分片与冷启动优化，具有可迁移的实践经验。

## 设备授权流程 vs. CIBA：谁在传递会话？
- 来源：Auth0（公司团队）
- 时间：2026-12-15T00:00:00Z（仅日期，北京时间 2026-12-15）
- 标签：安全, 权限与认证, API设计
- 领域：后端与架构, 工程效能与安全
- 链接：https://auth0.com/blog/device-authorization-grant-vs-ciba-who-moves-the-session/
- 原题：Device Authorization Grant vs. CIBA: Who Moves the Session?
- 编辑理由：文章深入对比了 OAuth 设备授权与 CIBA 两种跨设备流程的会话传递机制、安全取舍与适用场景，具有可迁移的工程实践价值。

## 用 Lean 验证市政法规
- 来源：Carlos Becker（个人博客）
- 时间：2026-12-15T00:00:00Z（仅日期，北京时间 2026-12-15）
- 标签：类型系统, 编译器与运行时, 数据工程
- 领域：数据与存储, 编程语言与底层
- 链接：https://carlosbecker.com/posts/lean-brlaw/
- 原题：Verifying municipal laws with Lean
- 编辑理由：文章详细介绍了用 Lean 4 形式化验证巴西市政法规的工程实践，涵盖不可信 Python/OCR 抽取与内核验证的信任边界、多城市适配器流水线及具体缺陷案例，具有可迁移的工程细节。

## 用 AI 编程 Agent 捕捉 Jetpack Compose 性能陷阱
- 来源：Android（公司团队）
- 时间：2026-12-15T00:00:00Z（仅日期，北京时间 2026-12-15）
- 标签：Android, 性能优化, AI工程
- 领域：可观测性与性能, AI 与机器学习, 前端与客户端
- 链接：https://developer.android.com/blog/posts/jetpack-compose-performance-skill-ai-agent
- 原题：Catching Jetpack Compose performance gotchas with your AI coding agent
- 编辑理由：文章深入分析了 Jetpack Compose 中反向写入、组合期读取动画值等真实性能陷阱，并给出可迁移的修复思路与 AI Agent 辅助审查实践。

## 用 OIDC 为后量子身份认证提前做好准备
- 来源：Okta（公司团队）
- 时间：2026-12-15T00:00:00Z（仅日期，北京时间 2026-12-15）
- 标签：安全, 权限与认证, 网络与协议
- 领域：基础设施与云原生, 工程效能与安全
- 链接：https://developer.okta.com/blog/2026/12/15/post-quantum-identity/
- 原题：Future-Proof Your Apps Now for Post-Quantum Identity with OIDC
- 编辑理由：文章深入分析了后量子密码对身份认证的影响，并对比 SAML 与 OIDC 在密钥轮换和迁移上的工程取舍，具有可迁移的实践价值。

## 让医疗定价数据在浏览器中可访问
- 来源：DuckDB（公司团队）
- 时间：2026-12-15T00:00:00Z（仅日期，北京时间 2026-12-15）
- 标签：数据工程, 系统设计, 性能优化
- 领域：后端与架构, 数据与存储, 可观测性与性能
- 链接：https://duckdb.org/2026/12/15/accessmrf-browser-healthcare-prices.html
- 原题：Making Healthcare Pricing Data Accessible in the Browser
- 编辑理由：文章详细介绍了将 10TB 医疗定价数据通过 DuckDB-Wasm 与 Frozen DuckLake 迁移到浏览器端查询的架构设计、构建流程与成本取舍，具有可迁移的工程实践价值。

## 修复 AI 审查者发现的问题前该问的四个问题，以及说“不”的人性
- 来源：Evil Martians（公司团队）
- 时间：2026-12-15T00:00:00Z（仅日期，北京时间 2026-12-15）
- 标签：AI工程, 软件工程, 测试工程
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://evilmartians.com/chronicles/4-questions-to-ask-before-fixing-an-ai-reviewers-findings-and-the-humanness-of-saying-no
- 原题：4 questions to ask before fixing an AI reviewer's findings, and the humanness of saying "no"
- 编辑理由：文章以真实 PR 数据与案例，深入讨论 AI 代码审查发现的可达性判断、修复取舍与测试固化问题，属于可迁移的工程实践经验。

## Phonon 更小了：开源三个 12 MB 到 22 MB 的文本转语音模型
- 来源：Hugging Face（公司团队）
- 时间：2026-12-15T00:00:00Z（仅日期，北京时间 2026-12-15）
- 标签：AI工程, 机器学习, 性能优化
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://huggingface.co/blog/phonon-small
- 原题：Phonon gets smaller: open-sourcing three Text-to-Speech models from 12 MB to 22 MB
- 编辑理由：文章详细介绍了三个超小规模 TTS 模型的参数规模、编解码器压缩、盲听评测与多设备推理性能，属于有具体技术细节的 AI 工程实践。

## 自演化 Agent 能从 Langfuse trace 中学到什么？
- 来源：Langfuse（公司团队）
- 时间：2026-12-15T00:00:00Z（仅日期，北京时间 2026-12-15）
- 标签：AI Agent, 调试, 可观测性
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://langfuse.com/blog/2026-12-15-self-evolving-agent-langfuse-traces
- 原题：What can a self-evolving agent learn from Langfuse traces?
- 编辑理由：文章详细记录了一个自演化 AI Agent 通过 Langfuse trace 定位浏览器 Agent 坐标错误、迭代修改指令与求解器并在多布局上验证的完整调试过程，具有可迁移的工程实践价值。

## 数据库镜像：Stripe 如何用生产流量测试数据库变更
- 来源：Stripe（公司团队）
- 时间：2026-12-15T00:00:00Z（仅日期，北京时间 2026-12-15）
- 标签：数据库, 测试工程, 性能优化
- 领域：数据与存储, 可观测性与性能, 工程效能与安全
- 链接：https://stripe.dev/blog/database-mirroring-how-stripe-tests-database-changes-with-production-traffic
- 原题：Database Mirroring: How Stripe tests database changes with production traffic
- 编辑理由：文章详细介绍了 Stripe 如何用生产流量镜像测试数据库变更，涵盖快照恢复、oplog 追赶、链式文件复制等工程细节，具有可迁移的实践经验。

## 动态分配向量检索计算资源，将磁盘 I/O 降低 4 倍
- 来源：turbopuffer（公司团队）
- 时间：2026-12-15T00:00:00Z（仅日期，北京时间 2026-12-15）
- 标签：性能优化, 搜索与索引, 缓存
- 领域：后端与架构, 数据与存储, 可观测性与性能
- 链接：https://turbopuffer.com/blog/dynamic-vector-rescoring
- 原题：Dynamically allocating vector search compute for 4× lower disk I/O
- 编辑理由：文章深入剖析了向量检索中量化、重打分与缓存层级之间的工程取舍，并给出动态分配计算以降低磁盘 I/O 的设计思路，具有可迁移的系统优化价值。

## 当 Trace 把锅甩给 All-Reduce：在 vLLM 中用物理上界校验 Profiler
- 来源：vLLM（公司团队）
- 时间：2026-12-15T00:00:00Z（仅日期，北京时间 2026-12-15）
- 标签：性能优化, 调试, AI工程
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://vllm.ai/blog/2026-12-15-when-the-trace-blamed-all-reduce
- 原题：When the Trace Blamed All-Reduce: Checking a Profiler Against Physical Bounds in vLLM
- 编辑理由：文章通过 roofline 分析与控制实验，纠正了 profiler 将 all-reduce 误判为瓶颈的结论，定位到 HIP graph 捕获不完整与 CPU 争用导致的 host 侧停顿，并给出可迁移的性能诊断方法。

## Uber 如何扩展工作负载认证
- 来源：Uber Engineering（公司团队）
- 时间：2026-12-15T00:00:00Z（仅日期，北京时间 2026-12-15）
- 标签：安全, 权限与认证, 平台工程
- 领域：基础设施与云原生, 工程效能与安全
- 链接：https://www.uber.com/us/en/blog/scaling-workload-authentication/
- 原题：Scaling Workload Authentication at Uber
- 编辑理由：文章深入介绍了 Uber 将工作负载身份认证下沉到 Envoy 服务网格的架构设计，涵盖 eBPF/nftables 流量重定向、cgroup class_id 与 SO_MARK 关联身份、SPIRE 证书签发及异构编排平台的适配取舍，具有可迁移的工程细节。

## LLM 设定告警阈值
- 来源：Chris (kqr)（个人博客）
- 时间：2026-12-14T23:00:00Z（北京时间 2026-12-15 07:00）
- 标签：SRE, LLM, 可观测性
- 领域：基础设施与云原生, 可观测性与性能, AI 与机器学习
- 链接：https://entropicthoughts.com/llms-set-alert-thresholds
- 原题：LLMs set alert thresholds
- 编辑理由：文章通过实测多个 LLM 为告警阈值做统计推断的过程，深入分析了重尾分布、样本量不足与推理偏差，对 SRE 告警设计和 AI 工程都有可迁移的洞见。

## Agent 评估就绪清单
- 来源：LangChain（公司团队）
- 时间：2026-12-14T22:34:15Z（北京时间 2026-12-15 06:34）
- 标签：AI Agent, AI工程, 测试工程
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://www.langchain.com/blog/agent-evaluation-readiness-checklist
- 原题：Agent Evaluation Readiness Checklist
- 编辑理由：LangChain 工程博客关于 AI Agent 评估体系建设的实操清单，涵盖错误分析、评估分层与能力/回归评估分离等可迁移工程实践。

## 我们如何为 Deep Agents 构建评测
- 来源：LangChain（公司团队）
- 时间：2026-12-14T22:34:15Z（北京时间 2026-12-15 06:34）
- 标签：AI工程, AI Agent, 测试工程
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://www.langchain.com/blog/how-we-build-evals-for-deep-agents
- 原题：How we build evals for Deep Agents
- 编辑理由：文章深入介绍了 Deep Agents 的评测体系设计，涵盖数据来源、指标定义、分类运行与失败模式分析，属于可迁移的 AI 工程实践经验。

## 生产级深度 Agent 背后的运行时
- 来源：LangChain（公司团队）
- 时间：2026-12-14T22:34:15Z（北京时间 2026-12-15 06:34）
- 标签：AI Agent, AI工程, 可观测性
- 领域：可观测性与性能, AI 与机器学习
- 链接：https://www.langchain.com/blog/runtime-behind-production-deep-agents
- 原题：The Runtime Behind Production Deep Agents
- 编辑理由：LangChain 官方博客深入讲解生产级 AI Agent 运行时架构，涵盖持久化执行、检查点、记忆分层、多租户与可观测性等工程取舍，技术细节充分。
