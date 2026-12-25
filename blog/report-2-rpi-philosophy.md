# pi-rust（rpi）项目哲学与构建思路报告

编制日期：2026-10-25
证据基础：博客 27 篇 rpi 相关全文（本地 ~/laofu-blog/2026-*）、pi-rust README（GitHub 实抓）、crates.io/docs.rs 元数据、dev.to/bigfish。
出处标注：【B:<文件名>】= 本地博客 markdown（均抓自 blog.bigfisharc.cn）；【README】= pi-rust README；【DEV】= dev.to/bigfish。版本基线：各文章分别钉在其声明的 commit（0.3.x–0.5.0），数据时间 2026-10-25。

---

## 一、项目定位：一个运行时，三种用法

核心命题：**"Most coding agents are CLIs. rpi is a runtime with a CLI attached"**（多数编码 agent 是 CLI，rpi 是附带 CLI 的运行时）【README】。

三种用法共用同一实现【README；B:2026-10-01_20261006-2311-pide-rustshi-xian-lai-liao-rpi-bu-zhi-yi-ge-zhong-duan-agent.md】：
1. 终端用户：cargo install rpi-cli 或安装脚本，单二进制
2. 嵌入者：rpi-agent + rpi-ai + rpi-tools 作为库进自己的进程
3. 扩展者：rpi-plugin-sdk 写 cdylib 插件，全局 rpi 加载

目标用户画像来自他自己的列举：想给 Rust 服务嵌入 Agent 的人、想要低启动延迟低内存本地工具的人、想让 CLI/后台服务/SDK 用同一套 Agent 的人【B:2026-10-12_20261012-rpi-runtime.md】。哲学底色：反平台锁定——"rpi 是给想拥有自己 loop 的人"【README 对比表后段落】。

## 二、九 crate 分层：单向依赖，审查强制

```
rpi-telemetry → rpi-ai → rpi-agent → rpi-tools → rpi-harness → rpi-cli
```
"Dependency direction is one-way and enforced in review"【README】。

各层职责【B:2026-10-01；B:2026-10-18 架构文】：
- rpi-ai：模型接入。统一消息与流式，保留通用协议（Anthropic Messages、OpenAI Chat Completions、OpenAI Responses、测试用 Faux），**厂商特定逻辑外移**到独立包（packages/provider-runtime 只做异步 provider 到插件 ABI 的桥接，"不内置供应商名单，也不解析宿主凭据"）
- rpi-agent：循环。模型请求、工具调用、结果反馈、事件、队列、取消
- rpi-tools：执行。read/write/edit/bash + ExecutionEnv
- rpi-harness：会话树 + JSONL 持久化 + 压缩 + 运行循环
- rpi-plugin-sdk：独立 leaf crate，零依赖其他 rpi-* crate

设计理由的关键句："同一份供应商适配代码，既要能在你自己的进程里以库的形式跑，也要能作为一个动态库被别人的 rpi 加载。如果 provider 是 Agent 核心里的 match provider {...}，第二种用法就不成立"【B:2026-10-17 Provider 分层文】——定位决定边界，边界来自"三种用法必须同时成立"这个硬约束。

## 三、构建思路的五个支柱

### 1. 耐久性（durable）是第一公民

会话是树 + JSONL 逐帧持久化 + 每帧进度。"A crash mid-tool-call resumes instead of losing the turn or double-executing the tool"（工具调用中途崩溃可恢复，不丢回合也不重复执行工具）【README】。这是它与多数"聊天式" agent 框架最大的差异点，也解释了 harness 层为何独立成 crate。

### 2. 插件 ABI：宁可手写 C ABI，不要版本地狱

插件是 Rust cdylib，但"双方虽然都用 Rust，却不能把 Vec<Message> 直接当成稳定的跨库接口：编译器和依赖版本可能不同，Rust 原生类型也没有替双方保证这样的 ABI"【B:2026-10-18 架构文】。所以用 #[repr(C)] 数据结构 + 版本协商 + 边界错误处理 + JSON，"ABI survives compiler and crate version skew"【README】。从 helloworld 动态库到插件加载的全过程有专文【B:2026-10-15 ABI 插件加载文】。

### 3. 离线可测试是一等设计目标

"deterministic faux provider and in-memory execution environment are first-class, not mocks bolted on"【README】。StreamFn 隔离模型调用、AgentTool 隔离工具实现，"直接断言消息顺序和文件状态，不必让真实模型决定测试是否走到目标分支"【B:2026-10-25 Cordis 文】。rpi-ai 把真实 HTTP providers 放在 providers feature flag 后面，测试套件结构上不可能隐式依赖网络【README】。

### 4. 性能是卖点也是纪律

基准数字（17.5ms 启动、12MiB RSS、21.8MiB 单二进制、安装体积 ~18× 小于 Pi）【DEV；B:2026-10-03 性能对比文】，且测量方法公开（内存另起进程读 RSS 避免采样干扰）【B:2026-10-19_rust-agent-runtime-worth.md】。他自己承认的短板："把原版代码逐行翻译过来，很多地方并不好用，接口也得跟着重新整理"——不是逐行移植而是重新设计接口【B:2026-10-03】。

### 5. 权限与执行面收窄

rpi-permissions 只做判定不做执行（"仍需要宿主在工具执行前接入检查"）；工具插件的命令执行"每条命令最多 120 秒超时，输出有上限。牺牲任意命令的灵活性，换来更小的执行面和更可控的上下文大小"【B:2026-10-11 工具地图文】。

## 四、项目历史与演化方向

- 起点：earendil-works/pi（Mario Zechner MIT TS SDK）的 Rust 重实现，上游 vendored 在 .reference/pi/ 只读【README；B:2026-10-18】
- 命名现实：crates.io 上 pi-* 名字已被平行移植占用，故发布名 rpi-*，目录名保留 pi-*（"so extern crate / use paths are rpi_ai, rpi_agent"）【README】
- 演化：从"移植"走向"自己的执行模型"（"最初是……的 Rust 重新实现，后来发展出自己的执行……"）【B:2026-10-18】
- 扩展生态：rpi-package 伴生仓库 + 16 个官方插件（todo/goal/permissions/subagents/lens/CodeGraph/Langfuse v4 OTLP/rpi-web……），每个插件职责单一——"扩展不是一个统一的'大插件'"【B:2026-10-11 工具地图文】
- 互操作：ACP（Zed 等编辑器客户端）与 MCP（rpi-mcp-adapter 管理工具调用生命周期）双协议支持，各有源码解读专文【B:2026-10-14 两篇】
- 节奏：66 releases / 10 周，release-plz 自动化（upstream PR #103 即 release-plz 生成）【GH releases 实测；本仓库 git log】
- 自我规划："下一步值得测的是长会话内存增长、工具循环吞吐、上下文压缩和 TUI 渲染"【B:2026-10-03】——作者清楚启动数据只是第一仗

## 五、哲学总结：四句话

1. **库先于 CLI**：先有可嵌入的运行时，CLI 只是它的一种外壳。一切设计让"作为库跑"与"作为宿主加载插件"同时成立。
2. **边界靠契约不靠同语言**：同为 Rust 也不信任编译器 ABI，跨边界一律 C ABI + JSON + 版本协商。
3. **崩溃是常态**：会话树 + JSONL + 每帧进度，把"崩溃恢复"做成结构属性而不是异常处理。
4. **小即是快**：单二进制、低 RSS、低启动延迟不只是营销数字，而是"本地工具该有的资源礼貌"（Agent 常驻时把资源留给编译器和模型客户端）【B:2026-10-12】。

## 六、与同类项目的关系（README 对比表 + 博客佐证）

| 维度 | rpi 立场 |
|---|---|
| vs Claude Code | 闭源、不可嵌入；rpi 开源可嵌入【README】 |
| vs Codex CLI | 无插件 ABI；rpi 手写 C ABI【README】 |
| vs opencode/aider | 库形态受限；rpi library-first【README】 |
| vs 上游 Pi | TS → Rust，10× 启动/7.6× 内存；且发展出自己的执行模型【DEV；B:2026-10-18】 |
| vs Cordis | 不是竞争：loop 集中执行 vs DI/作用域组织应用，可比对象是 Cordis 的 agent-loop 插件【B:2026-10-25 Cordis 文】 |
| vs Hermes | 他借鉴 Hermes 的"渠道层 + Agent 层"分工做过飞书接入（100 行核心代码 + rpi-im 扩展）【B:2026-10-08 飞书文】 |

## 七、风险与未决（基于源码基线声明的诚实记录）

- 插件流式 provider 在其对照提交 162d0dd 仍属 CHANGELOG [Unreleased]【B:2026-10-17】
- 长任务基准（长会话内存、循环吞吐、压缩、TUI 渲染）作者自认还没测【B:2026-10-03】
- rpi-subagents "当前版本并不自动启动完整的子 Agent"【B:2026-10-11】
- 基准对比对象是上游 Pi（TS），不是 Claude Code/Codex 等生产级对手——数字优秀但对比面窄
