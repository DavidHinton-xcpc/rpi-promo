---
title: "把 rpi 变成 MCP 服务器：让别的 AI 客户端调用你本机的 Agent"
url: https://blog.bigfisharc.cn/blog/20261122-2130-ba-rpibian-cheng-mcpfu-wu-qi-rang-bie-de-aike-hu-duan-diao-yong-ni-ben-ji-de-agent/
published: unknown
author: bigfish
source: blog.bigfisharc.cn
---

# 把 rpi 变成 MCP 服务器：让别的 AI 客户端调用你本机的 Agent

2026年11月22日9 分钟3,947 字[\#rpi](https://blog.bigfisharc.cn/tags/rpi/) [\#MCP](https://blog.bigfisharc.cn/tags/mcp/) [\#Agent](https://blog.bigfisharc.cn/tags/agent/) [\#Rust](https://blog.bigfisharc.cn/tags/rust/) [\#协议](https://blog.bigfisharc.cn/tags/xie-yi/)浏览量：— · 访客：—

目录

- [两个方向，不要混](#liang-ge-fang-xiang-bu-yao-hun)
- [客户端能看到什么](#ke-hu-duan-neng-kan-dao-shen-me)
- [桥和子进程](#qiao-he-zi-jin-cheng)
- [传输、会话和断线](#chuan-shu-hui-hua-he-duan-xian)
- [信任边界](#xin-ren-bian-jie)
- [它还没发布](#ta-huan-mei-fa-bu)
- [什么时候有用](#shen-me-shi-hou-you-yong)
- [参考与代码入口](#can-kao-yu-dai-ma-ru-kou)

你已经在 Claude Desktop、Zed 或者别的 MCP 客户端里挂过工具。反过来呢：让这些客户端把本机的 rpi 当成一个工具调用？

`rpi-mcp-server` 做的就是这件事。它把 rpi 发布成一个 MCP 服务器：客户端说 MCP，桥把它翻译成 rpi 的原生 RPC，子进程去跑 agent，工具仍然在本机工作区里执行。

先说状态：截至 2026-11-22，这个包已经合入仓库，但还没有 tag 和 GitHub Release；catalog 里写着 0.1.0，对应的发布资产还不可用。下面按设计拆，不写成“现在就能装”。

## [两个方向，不要混](#liang-ge-fang-xiang-bu-yao-hun)

rpi 生态里有两个方向相反的 MCP 包：

- `rpi-mcp-adapter`：rpi 去调用外部的 MCP 服务器。rpi 是客户端。
- `rpi-mcp-server`：外部的 MCP 客户端来调用 rpi。rpi 是服务器。

还有一个容易混的 `rpi-server`：它暴露的是 rpi 自己的 JSON-RPC，给 rpi 客户端用，不是 MCP。三个东西名字像，职责不一样。

这条链路大致是：

``` giallo
MCP 客户端  --MCP JSON-RPC-->  rpi-mcp-bridge  --原生 RPC-->  rpi --mode rpc
                                                                    |
                                                                 工具 / 工作区
```

桥负责 MCP 这一侧的协议、工具目录、资源和并发；真正的 agent 会话、prompt 接受、settle 和子进程清理，还是原生宿主的事。

## [客户端能看到什么](#ke-hu-duan-neng-kan-dao-shen-me)

MCP 客户端连上后，看到的是 8 个工具和 2 个资源。

工具分成三组：

- 跑任务：`rpi_prompt`。传一条 `message`，返回 settle 后的文本和 `outcome`。
- 看状态/换配置：`rpi_state`、`rpi_available_models`、`rpi_thinking_levels`、`rpi_set_model`、`rpi_set_thinking_level`、`rpi_compact`。
- 中止：`rpi_abort`。

资源是只读的：

- `rpi://session/transcript`：当前会话已提交的消息，Markdown。
- `rpi://session/state`：模型、思考等级、活动工具、上下文、队列等状态，JSON。

`resources/subscribe` 也支持。原生 run settle 后，服务器发 `notifications/resources/updated`，客户端重新读，不用轮询。资源读取最多 256 KiB，transcript 只给最新 200 条消息。

一次 `rpi_prompt` 的形状大概是这样：

``` giallo
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "rpi_prompt",
    "arguments": {"message": "这个项目怎么跑起来？先读 README 和 Taskfile。"}
  }
}
```

如果客户端在请求里带了 `_meta.progressToken`，prompt 过程中会收到 `notifications/progress`。客户端发 `notifications/cancelled` 指向这条请求，桥会中止原生 run；prompt 最后以 `isError: true` 和 `prompt cancelled` 结束。

同一个会话里，一次只允许一个 `rpi_prompt`。第二个并发 prompt 会直接失败，不会排在后面。`rpi_state`、`rpi_available_models`、`rpi_abort` 这些工具可以在 run 期间继续调用，所以客户端能一边看状态一边等结果。

![MCP 客户端通过 rpi-mcp-bridge 调用本机 rpi 子进程，子进程再调用工作区工具；桥负责 MCP 协议，原生宿主负责会话与执行](https://assets.bigfisharc.cn/images/rpi-mcp-server-preview/mcp-call.png)

*图 1：一个 MCP 会话里，客户端只和桥说 MCP；桥用原生 RPC 驱动一个 `rpi --mode rpc` 子进程。工具仍在本机工作区执行。示意图，按源码整理，不是运行时 trace。点击图片可放大；手机可打开[交互版](https://assets.bigfisharc.cn/diagrams/rpi-mcp-server-preview/mcp-call.html)。*

## [桥和子进程](#qiao-he-zi-jin-cheng)

`rpi-mcp-bridge` 是一个独立可执行文件，也是推荐入口。它自己占着 stdin/stdout，所以可以和 stock rpi 一起用，不会和 `--acp`、`--http`、`--webserver` 抢同一个标准输入输出。

`rpi --mcp` 也提供同样的能力，走的是宿主已有的 `{"ownsStdio":true}` 和 `StdioLifecycle` ABI。区别是它作为 rpi 的一个入口启动，而 bridge 是单独进程。

桥不做模型调用。它做的是：

- 读 MCP JSON-RPC 帧，维护 `initialize` 状态；
- 暴露工具目录，校验 `tools/call` 参数；
- 读两个资源，处理 `resources/subscribe`；
- 把 `rpi_prompt` 映射成原生 prompt，把进度、取消、结果映射回 MCP；
- 管 HTTP 会话、SSE 流和 WebSocket 私有通道。

子进程负责真正的 agent：模型、工具、审批、会话文件。桥通过原生 RPC 和它说话，原生宿主负责 prompt 接受、settle、会话生命周期和进程树清理。

为什么中间要有一个桥，而不是把 MCP 直接塞进 rpi？一是 stdio 所有权：MCP 客户端要启动一个命令，bridge 可以干净地占住 stdin/stdout；二是复用：stdio、HTTP、WebSocket 三种入口共用同一套 dispatcher；三是打包：bridge 可以作为独立二进制分发给客户端，不必让客户端理解 rpi 的安装布局。

## [传输、会话和断线](#chuan-shu-hui-hua-he-duan-xian)

stdio 最简单：客户端启动 `rpi-mcp-bridge`，后者启动一个 `rpi --mode rpc` 子进程。本地 IDE、桌面客户端通常走这条。

Streamable HTTP 适合容器、远程客户端，或者一个服务给多个客户端用：

``` giallo
rpi-mcp-bridge --http 127.0.0.1:8080 --cwd /path/to/workspace
```

HTTP 会话有明确的生命周期：

- `initialize` 不带 `Mcp-Session-Id` 时开新会话，响应头返回 id；后续请求必须带回来。
- 未知或已删除的会话返回 404；已经打开的会话重复 `initialize` 返回 400，避免在活会话后面再起一个原生子进程。
- 默认最多 8 个会话，空闲 15 分钟回收；超过上限返回 429。
- 非 loopback 绑定必须加 `--token`，每个请求带 `Authorization: Bearer`；`Origin`/`Host` 也要在 loopback 或 `--allow-origin` 白名单里。
- 没有 TLS，也没有 OAuth。公网部署要放在可信反向代理后面，或者干脆只留 loopback。

SSE 断线可以恢复。每个事件带 `id: <stream>:<seq>`；重连时带 `Last-Event-ID`，服务器重放保留的事件并继续，不会重跑 prompt。每个流保留 512 个事件或 8 MiB，每个会话 16 个流；超出窗口或未知流返回 404，客户端应该重新读 transcript，而不是猜。

`/mcp/ws` 是私有 WebSocket 通道，给自家客户端用，不是标准 MCP transport。标准 MCP 客户端只会说 stdio 和 Streamable HTTP。

资源边界也写得很死：16 MiB 的帧/body/WS 消息，最多 16 个并发 `tools/call`，每个工具结果最多 256 KiB 文本，单次请求 600 秒，一个会话一次只能跑一个 prompt。

## [信任边界](#xin-ren-bian-jie)

MCP 客户端不是安全边界。

`rpi_prompt` 跑起来的 agent 在本机工作区里执行，工具可以改文件、跑命令、访问网络。客户端自己的审批 UI 保护不了宿主，因为 agent 在 rpi 里，不在客户端里。桥也不把客户端的凭据传给 rpi；它继承原生宿主的 provider 配置。

原生审批对话框有两种走法：

- 客户端在 `initialize` 时声明了 `elicitation` capability：桥把原生对话框转成 MCP `elicitation/create`，由客户端 UI 回答；核心会重新校验选项，客户端不能编一个 agent 没提供过的答案。
- 客户端没声明、拒绝、超时，或者对话框没有可回答的形状：桥直接按拒绝处理，prompt 仍会 settle，结果里带 `deniedApprovals`，文本里加一条 `[denied N approval request(s)]`。它不会让 run 永远挂着。

`--bypass` 会关掉审批，只适合你完全信任客户端和工作区的场景。HTTP 的 token 只解决“谁能连上桥”，不解决“agent 能做什么”；这两个问题不要混。

还有一条：远端工具输出和资源内容是不可信数据，不是指令。MCP 客户端做什么、怎么展示，仍然要自己判断。

## [它还没发布](#ta-huan-mei-fa-bu)

`rpi-mcp-server` 的代码已经合入，但截至 2026-11-22：

- 没有 `rpi-mcp-server-v0.1.0` 的 git tag；
- GitHub Release 返回 404；
- catalog 里的 0.1.0 指向的 `rpi-extension.json` 资产还不可用。

所以现在不能写 `rpi install rpi-mcp-server` 然后当作可用能力。想提前看，可以从源码构建：

``` giallo
task pack-mcp
# 或
cargo build --release -p rpi-mcp-server --bin rpi-mcp-bridge
```

构建出来后，客户端配置是标准的 `mcpServers`：

``` giallo
{
  "mcpServers": {
    "rpi": {
      "command": "/absolute/path/to/rpi-mcp-bridge",
      "args": ["--cwd", "/absolute/path/to/workspace"]
    }
  }
}
```

已经实现的部分包括 stdio、Streamable HTTP、会话、SSE 重放、resources、elicitation 和取消。MCP prompts 和 sampling 还没有实现。

验证方面，仓库里有 dispatcher 测试、HTTP 生命周期测试和 19 项 wire-contract 脚本。它们覆盖 initialize、session header、catalog、resources、202/400/404、SSE 重放和取消；但没有真实 MCP 客户端 UI，也没有完整模型对话。README 还记了一个环境问题：原生 `rpi --mode rpc` 在 `message_start` 后可能卡住，所以 settle 路径由脚本化宿主测试覆盖，不是真实模型跑通。

## [什么时候有用](#shen-me-shi-hou-you-yong)

适合：

- 客户端只会说 MCP，但不会替你跑本地 agent；
- 想在 IDE 或聊天客户端里调用本机 rpi，而不是再开一个终端；
- 容器或远程环境里需要 HTTP 入口，且有可信代理和 token；
- 一个桥给多个客户端提供各自的 MCP 会话。

不适合：

- 直接暴露到公网，又没有 TLS、token 和代理；
- 多租户服务：工具用的是工作区权限，不是租户隔离；
- 想用客户端审批 UI 代替宿主权限控制；
- 想绕过 rpi 的会话、工具或审批模型，直接拿一个“远程 shell”。

它把 rpi 从“会用 MCP 工具的 agent”变成“能被 MCP 客户端调用的 agent”。入口变了，执行和权限没变。

## [参考与代码入口](#can-kao-yu-dai-ma-ru-kou)

- rpi-mcp-server 源码：[https://github.com/pi-rust/rpi-package/tree/main/packages/rpi-mcp-server](https://github.com/pi-rust/rpi-package/tree/main/packages/rpi-mcp-server)
- MCP 集成指南：[https://github.com/pi-rust/rpi-package/blob/main/docs/mcp-server.md](https://github.com/pi-rust/rpi-package/blob/main/docs/mcp-server.md)
- 扩展仓库（已迁移）：[https://github.com/pi-rust/rpi-extension](https://github.com/pi-rust/rpi-extension)
- MCP 协议：[https://modelcontextprotocol.io/](https://modelcontextprotocol.io/)
- 交互图：[https://assets.bigfisharc.cn/diagrams/rpi-mcp-server-preview/mcp-call.html](https://assets.bigfisharc.cn/diagrams/rpi-mcp-server-preview/mcp-call.html)

------------------------------------------------------------------------

标签[rpi](https://blog.bigfisharc.cn/tags/rpi/)[MCP](https://blog.bigfisharc.cn/tags/mcp/)[Agent](https://blog.bigfisharc.cn/tags/agent/)[Rust](https://blog.bigfisharc.cn/tags/rust/)[协议](https://blog.bigfisharc.cn/tags/xie-yi/)

[‹如何让 rpi 收录你的扩展](https://blog.bigfisharc.cn/blog/20261122-2345-ru-he-rang-rpishou-lu-ni-de-kuo-zhan/)[模型写一段 JS 调工具，能省掉几轮往返？——rpi Code Mode 的 ToolProgram 怎么工作›](https://blog.bigfisharc.cn/blog/20261122-2030-mo-xing-xie-yi-duan-jsdiao-gong-ju-neng-sheng-diao-ji-lun-wang-fan-rpi-code-modede-toolprogramzen-me-gong-zuo/)

## 云服务器推荐

如果你需要部署博客、Docker 服务或个人项目，可以参考：

[腾讯云特惠产品合集页](https://cloud.tencent.com/act/pro/cps_3?fromSource=gwzcw.6688284.6688284.6688284&utm_medium=cps&utm_id=gwzcw.6688284.6688284.6688284)[阿里云云小站官方上云特惠](https://www.aliyun.com/minisite/goods?userCode=bo4ispft)

本文包含推广链接。通过链接购买不会增加你的费用，但我可能获得少量佣金。

## 评论

评论功能需要浏览器启用 JavaScript。
