# 实抓夹具

这里保存 2026-12-05 抓取的 25 个源原始响应 body，供默认离线准确性测试读取。除小米 MiMo 的页面和路由包分别存为 `mimo-page.body`、`mimo-bundle.body` 外，文件名是 `catalog.py` 里的 source id 加 `.body`。

抓取使用聚合器 `net.py` 相同的请求头和 `httpx`。Stripe 因本机 TLS 链路不稳定，改用 `r.jina.ai` 的 `x-respond-with: html` 原始响应模式取得 422080B RSS 原文，大小与 GitHub Actions run 47392849117 的 `stripe 200 422080B` 一致。所有 `.body` 都是真实响应字节，不是手写样本。
