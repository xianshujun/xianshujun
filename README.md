# 👋 xianshujun

[中文](#中文) · [English](#english)

## 中文

我主要用 Go 写后端，也做中间件和 AI Agent 开发。现在，我在科大讯飞消费者事业群做软件工程开发，喜欢把想法做成能亲手试用的工具。

**[个人主页 · xianshujun.github.io](https://xianshujun.github.io/)**　·　[给我写邮件](mailto:2776085452@qq.com)

### 关于我

- **工作经历** · 曾在腾讯技术工程事业群（TEG）做后端开发，参与过 AI Agent 相关工作。
- **开发方向** · 以 Go 为主，做过中间件、面向企业的应用和面向消费者的产品。
- **教育背景** · 就读于国内一所 211 大学的软件工程专业。

### 开源贡献

- **kagent** · 补上 Amazon Bedrock 的区域服务地址，让使用 Bedrock 的 Agent 配置可以通过出站访问校验。[#3438](https://github.com/kagent-dev/kagent/pull/3438)
- **ToolHive** · 修复虚拟 MCP 服务器（vMCP）读取 OIDC 客户端密钥的问题。[#6904](https://github.com/stacklok/toolhive/pull/6904)
- **MCP Go SDK** · 让接收端中间件可以读取 JSON-RPC 请求 ID，方便在日志里追踪单次请求。[#1464](https://github.com/modelcontextprotocol/go-sdk/pull/1464)
- **tRPC-Agent-Go** · 关闭执行追踪时，跳过执行快照的创建，减少不必要的开销。[#2705](https://github.com/trpc-group/trpc-agent-go/pull/2705)
- **A2A Samples** · 添加 Go 自定义传输层示例，展示如何为 A2A 接入自己的传输实现。[#736](https://github.com/a2aproject/a2a-samples/pull/736)

其他很多，但这里位置太小写不下了。未完待续

---

## English

I’m a software engineer at iFLYTEK’s Consumer Business Group. I build backend services in Go and work on middleware and AI agents. I like turning ideas into tools people can try for themselves.

**[Personal website · xianshujun.github.io](https://xianshujun.github.io/)** · [Email me](mailto:2776085452@qq.com)

### About me

- **Experience** · At Tencent’s Technology Engineering Group (TEG), I worked on backend services and AI agents.
- **What I build** · I work primarily in Go and have built middleware, enterprise applications, and consumer products.
- **Education** · I study software engineering at a Project 211 university in China.

### Open-source contributions

- **kagent** · Added the regional Amazon Bedrock endpoint to the outbound allowlist so agent configurations using Bedrock pass validation. [#3438](https://github.com/kagent-dev/kagent/pull/3438)
- **ToolHive** · Fixed how virtual MCP servers (vMCP) resolve OIDC client secrets. [#6904](https://github.com/stacklok/toolhive/pull/6904)
- **MCP Go SDK** · Exposed the JSON-RPC request ID to receiving middleware so developers can trace individual requests in their logs. [#1464](https://github.com/modelcontextprotocol/go-sdk/pull/1464)
- **tRPC-Agent-Go** · Skipped execution snapshots when tracing is turned off to avoid unnecessary work. [#2705](https://github.com/trpc-group/trpc-agent-go/pull/2705)
- **A2A Samples** · Added a Go example showing how to plug a custom transport into A2A. [#736](https://github.com/a2aproject/a2a-samples/pull/736)

There’s more than I can fit here. To be continued!
