# 工程博客聚合 · 日报 · 2026-12-25

生成时间：2026-12-25T08:37:40Z（北京时间 2026-12-25 16:37）
篇数：4
snapshot_id：077ab93df86c337d

## 我用 vibe coding 写出的 Go WiFi supplicant 让我成功联网！
- 来源：Michael Stapelberg（个人博客）
- 时间：2026-12-25T08:36:00Z（北京时间 2026-12-25 16:36）
- 标签：网络与协议, Go, AI工程
- 领域：基础设施与云原生, AI 与机器学习, 编程语言与底层
- 链接：https://michael.stapelberg.ch/posts/2026-12-25-gokrazy-wifi-vibe-supplicant/
- 原题：My vibe-coded Go WiFi supplicant gets me online!
- 编辑理由：文章详细记录了在纯 Go 环境中从零实现 WiFi supplicant 的工程过程，涵盖 nl80211 接口、固件 supplicant 失效的根因、基于 mac80211_hwsim 与真实硬件的测试实验室搭建，以及用编码代理迭代验证的实践，具有可迁移的底层网络与 AI 工程经验。

## Anacron 被植入后门，接下来怎么办
- 来源：Matthew Garrett（个人博客）
- 时间：2026-12-24T23:33:45Z（北京时间 2026-12-25 07:33）
- 标签：安全, 软件工程, AI工程
- 领域：AI 与机器学习, 工程效能与安全
- 链接：https://codon.org.uk/~mjg59/blog/p/anacron-was-backdoored-what-now/
- 原题：Anacron was backdoored, what now
- 编辑理由：文章深入分析了 Anacron 后门事件暴露的开源供应链审查盲区，并讨论了 LLM 辅助代码与二进制审计的工程取舍，具有可迁移的安全实践价值。

## REFLEX：通过精化在 Rust 中验证真实世界分布式系统
- 来源：Murat Demirbas（个人博客）
- 时间：2026-12-24T21:34:13Z（北京时间 2026-12-25 05:34）
- 标签：分布式系统, Rust, 测试工程
- 领域：后端与架构, 编程语言与底层, 工程效能与安全
- 链接：https://muratbuffalo.blogspot.com/2026/12/reflex-verifying-real-world-distributed.html
- 原题：REFLEX: Verifying Real-World Distributed Systems in Rust through Refinement
- 编辑理由：文章深入介绍了 REFLEX 如何用 Verus 与 ghost log 在 Rust 中证明性能优化后的分布式系统实现精化抽象规范，并给出六个真实系统的应用，属于有实质技术细节的形式化验证工程实践。

## 又一个南半球经典计算机圣诞节
- 来源：Cameron Kaiser（个人博客）
- 时间：2026-12-24T21:17:05Z（北京时间 2026-12-25 05:17）
- 标签：调试, C/C++
- 领域：可观测性与性能, 编程语言与底层
- 链接：https://oldvcr.blogspot.com/2026/12/another-southern-hemisphere-classic.html
- 原题：Another Southern Hemisphere classic computer Christmas
- 编辑理由：文章深入记录了复古计算机的硬件调试与串口自举程序移植，包含时钟周期计算、时序调整和故障排查等可迁移的工程细节。
