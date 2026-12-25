---
title: "模型写一段 JS 调工具，能省掉几轮往返？——rpi Code Mode 的 ToolProgram 怎么工作"
url: https://blog.bigfisharc.cn/blog/20261122-2030-mo-xing-xie-yi-duan-jsdiao-gong-ju-neng-sheng-diao-ji-lun-wang-fan-rpi-code-modede-toolprogramzen-me-gong-zuo/
published: unknown
author: bigfish
source: blog.bigfisharc.cn
---

# 模型写一段 JS 调工具，能省掉几轮往返？——rpi Code Mode 的 ToolProgram 怎么工作

2026年11月22日9 分钟3,823 字[\#Rust](https://blog.bigfisharc.cn/tags/rust/) [\#rpi](https://blog.bigfisharc.cn/tags/rpi/) [\#Agent](https://blog.bigfisharc.cn/tags/agent/) [\#Code Mode](https://blog.bigfisharc.cn/tags/code-mode/) [\#JavaScript](https://blog.bigfisharc.cn/tags/javascript/) [\#架构](https://blog.bigfisharc.cn/tags/jia-gou/)浏览量：— · 访客：—

目录

- [普通路径：数据依赖把决定推回模型](#pu-tong-lu-jing-shu-ju-yi-lai-ba-jue-ding-tui-hui-mo-xing)
- [Code Mode：把这段决定写进程序](#code-mode-ba-zhe-duan-jue-ding-xie-jin-cheng-xu)
- [程序在哪里跑](#cheng-xu-zai-na-li-pao)
- [它省了什么，没省什么](#ta-sheng-liao-shen-me-mei-sheng-shen-me)
- [边界和失败](#bian-jie-he-shi-bai)
- [什么时候值得用](#shen-me-shi-hou-zhi-de-yong)
- [参考与代码入口](#can-kao-yu-dai-ma-ru-kou)

假设你要在仓库里找 `start_call` 的调用方，读那个文件，再把结论带回来。

普通 tool call 里，模型先发一条 `bash`，等 `rg` 的结果回来，才知道该读哪个文件；读完，再回到模型总结。在这个例子里，有两个数据依赖的步骤，每一步都要一次模型往返。

Code Mode 换了个做法：模型写一段小程序，把这两步写在一起，交给 `codemode` 工具执行。程序里直接调 `tools.bash` 和 `tools.read`，最后 `return` 一段结论。模型上下文里只出现程序返回的摘要，不再逐条塞入每个子结果。

先看普通路径为什么会有中间往返，再看程序内部，最后看它会卡在哪里。依据是 rpi-codemode 0.1.16 的源码、pi-rust 的 ToolProgram 文档和仓库测试。我在这台机器上没有安装 rpi-codemode，也没有跑真实模型；下面只拆机制，不写 token/时间收益。

## [普通路径：数据依赖把决定推回模型](#pu-tong-lu-jing-shu-ju-yi-lai-ba-jue-ding-tui-hui-mo-xing)

普通 tool call 的循环是：模型回复里带一个工具调用，宿主执行，结果作为工具消息回到会话，模型再决定下一步。

如果几个调用互不依赖，模型可以在一条回复里一起发出来，宿主并行执行。问题出在数据依赖：第二个调用要等第一个结果才能决定参数。这时模型必须回到下一轮，才能发出第二个调用。

上面那个任务就是这种形状：

1.  模型发 `bash`：`rg -l 'start_call' crates/rpi-agent/src | head -1`
2.  宿主执行，把路径文本回到会话
3.  模型看到路径，再发 `read`：读这个文件
4.  宿主执行，把文件内容回到会话
5.  模型总结

按调用结构，这里有两次“工具结果回到模型”的中间往返，加一次最终回答。不是每次工具调用都必然一轮，但数据依赖的步骤绕不开。

普通路径的好处是每一步都看得见：模型可以在中间停下来问你，也可以在读到结果后改主意。代价是中间结果会进入对话，模型要为下一步再做一次决定。

## [Code Mode：把这段决定写进程序](#code-mode-ba-zhe-duan-jue-ding-xie-jin-cheng-xu)

Code Mode 让模型把“先找文件、再读文件、再返回什么”写进一段 JavaScript。模型还是通过一个普通工具调用进入，只是这个工具叫 `codemode`：

``` giallo
{
  "code": "const hit = await tools.bash({command: \"rg -l 'start_call' crates/rpi-agent/src | head -1\"});\nconst path = hit.content[0].text.trim();\nconst file = await tools.read({path});\nreturn {path, excerpt: file.content[0].text.slice(0, 4000)};",
  "timeoutMs": 30000
}
```

这段代码是一个 async 函数体，可以使用 `await`，最后 `return` 一个 JSON 兼容的值。`tools.bash` 和 `tools.read` 是子工具调用；它们在程序内部执行，不再经过模型。

示例按内置 `bash` / `read` 的返回形状写；换成别的工具时，先用 `tools.list()` 看它的参数和结果形状。

程序里还能做这些事：

- `tools.list()`：分页看当前调用可用的工具目录；
- `tools.call(name, args)`：工具名和帮助函数重名时，用它显式调用；
- `tools.result(value)`：把某个子工具的原始结果作为最终结果，而不是再包一层摘要；
- `tools.emit(value, indices)`：按顺序选择文本或图片内容；
- `print` / `console.log`：写有界日志，方便调试。

对多数任务，`tools.<name>(args)` 加 `return` 就够了。

![一次 codemode 调用：模型写出程序，宿主启动 ToolProgram，程序在 QuickJS 里调用宿主工具，结果回到模型](https://assets.bigfisharc.cn/images/rpi-codemode-toolprogram/codemode-call.png)

*图 1：一次 `codemode` 调用里，模型只发一次工具调用；程序和子工具都在宿主这一侧完成。`tools.bash` / `tools.read` 仍是真正的宿主工具调用。示意图，按源码整理，不是运行时 trace。点击图片可放大；手机可打开[交互版](https://assets.bigfisharc.cn/diagrams/rpi-codemode-toolprogram/codemode-call.html)。*

## [程序在哪里跑](#cheng-xu-zai-na-li-pao)

`codemode` 不是一个新协议，也不是另起一个 Agent。它是 rpi-codemode 扩展注册的一个工具；普通工具仍然照常可见可用，`codemode` 只是多了一个编排入口。MCP 解决“工具从哪来”，Code Mode 解决“一次调用里怎么编排”。工具 schema 里标了 `x-rpi-execution-mode: sequential`，宿主在执行这次工具调用时，会捕获一个属于本次调用的 `ToolProgram` 能力。

扩展拿到宿主注入的 `__rpi.runtimeHandle` 和 `__rpi.runtimeKey`，用它们调用 runtime action 30。这个 action 只对当前活着的调用有效；扩展不把 handle 或 key 暴露给程序，程序里也看不到它们。

程序跑在扩展进程内的 QuickJS 里。每次执行都是新的 JS 状态，不跨调用复用；工具目录在一次执行里冻结，程序中途新增工具名不会获得新授权。宿主这一侧，`ToolProgram` 负责子调用：

- 只允许当前 effective active subset 里的工具；
- 排除自己和祖先前驱，避免递归；
- 要求 sequential 执行，不能和同批的模型工具调用抢同一个写入口；
- 把子调用交给同一个 `run_one_tool_call`，沿用同一个 context、cwd、工具 schema、before/after hook 和审批；
- 对子结果做 host accounting，最后合并一次。

所以 Code Mode 不是“在程序里随便调函数”。`tools.bash` 仍然是一次真正的 bash 工具调用，`tools.read` 仍然是一次真正的 read 工具调用；权限、审批和副作用都还在宿主手里。变化的只是控制流：决定下一步的，从模型换成了程序。

## [它省了什么，没省什么](#ta-sheng-liao-shen-me-mei-sheng-shen-me)

同一个任务，两种形状：

项目

普通 tool call

Code Mode

中间模型往返

数据依赖的步骤各一次

程序内部执行，不回到模型

中间输出

每次工具结果都进对话

程序返回的摘要/选择输出，加 calls/logs 元数据

工具权限

宿主工具，走审批

同一套宿主工具，仍走审批

工具执行时间

照常

单个调用不加速；并行由程序组织

失败回滚

没有

没有；副作用不回滚

适用场景

单步、独立并行

多步数据依赖、批量过滤

对开头那个任务，普通路径是“bash → 模型 → read → 模型 → 回答”；Code Mode 是“codemode → 程序里 bash/read → 模型 → 回答”。按调用结构，中间少一次模型往返。

这里没有 token 或时间数字。中间结果留在程序里，不等于没有成本：子结果仍要经过宿主、仍要占用内存/存储；程序返回的内联 envelope 仍有 1 MiB 上限，大内容要走原生 reference。Code Mode 省的是“模型再决定一次”的回合，不是工具执行本身。

代价也在模型这一侧。它要写对一段程序；语法错误、超时、资源超限都会让这次调用失败，可能还要再来一轮。单步任务用它，等于多包一层程序，通常不划算。

## [边界和失败](#bian-jie-he-shi-bai)

先看几条会直接挡住你的边界：

- **宿主必须支持 action 30。** 旧宿主或能力不匹配的宿主会在执行前失败，没有 direct-call 或 legacy parser 回退。扩展要求六个精确的 v1 能力：`resultEnvelope`、`hostAccounting`、`parentProgress`、`losslessValues`、`resultReferences`、`contentAttachments`。
- **不是任意 JavaScript。** 它是 async 函数体，不是 TypeScript、模块或完整的 Node。不能 `require`，没有文件系统、网络、进程、定时器；只能用宿主暴露的工具。原生 RegExp 也被关掉，因为固定版本的回溯引擎不能响应中断。
- **资源有硬上限。** 代码 64 KiB；默认超时 30 秒，最大 120 秒；guest heap 32 MiB，栈 256 KiB；同时最多 8 个 active 子调用，整棵树 128 个；每个程序最多保留 16 个 receipt；最终内联结果 1 MiB，内容选择最多 128 块 / 32 MiB。
- **失败不会回滚副作用。** 程序抛错、取消、超时、OOM，都不会撤销已经执行的工具调用。`isError` 可以被程序 catch，但会计入调用记录；生命周期失败会直接中止。取消和释放不是 rollback。
- **完整 parity 还没完成。** 官方 README 明确说第三阶段增量已实现、整体 parity 未完成；HTTP/ACP 映射、Web 子卡片、reload/HMR 等仍未完成。这不是一个可以默认所有宿主都稳定的通用能力。

它是“有界语言环境”，不是 OS 安全沙箱。允许的 bash/文件/网络工具保留它们原本的权限和副作用；QuickJS 或插件本身的漏洞不在隔离保证内。

## [什么时候值得用](#shen-me-shi-hou-zhi-de-yong)

适合：

- 多步、数据依赖的工具流程，比如“搜索 → 读文件 → 再搜索 → 汇总”；
- 中间结果很大，但只想把筛选后的结论带回模型；
- 需要在一个程序里组合多个子结果，而不是让模型逐步复述；
- 批量调用有明确上限，且能接受失败不回滚。

不适合：

- 只调一个工具；
- 需要频繁中途确认的流程（程序不是交互界面，确认更适合放在程序外）；
- 需要任意 Node/npm、正则、文件系统或网络的脚本；
- 宿主没有 action 30，或者你不能接受“失败后可能有部分副作用”。

想试的话：

``` giallo
rpi install rpi-codemode
rpi --tools read,bash,codemode
```

然后让模型做一件明确的多步任务，比如“用 codemode 找 `start_call` 的调用方，读第一个文件，返回路径和 20 行摘要”。如果只想看工具目录，可以让它执行 `{"action":"list"}`，不跑代码。

rpi-codemode 需要匹配的宿主；rpi 0.19 起有 ToolProgram，当前 0.27.0 在版本上满足，但我没有在本机安装这个扩展做端到端验证。先看 `action:"list"` 能不能返回目录，再跑真正的程序。

## [参考与代码入口](#can-kao-yu-dai-ma-ru-kou)

- rpi-codemode 0.1.16：[https://github.com/pi-rust/rpi-package/tree/rpi-codemode-v0.1.16/packages/rpi-codemode](https://github.com/pi-rust/rpi-package/tree/rpi-codemode-v0.1.16/packages/rpi-codemode)
- ToolProgram 文档：[https://github.com/bigfish1913/pi-rust/blob/v0.27.0/docs/extensions/tool-program.md](https://github.com/bigfish1913/pi-rust/blob/v0.27.0/docs/extensions/tool-program.md)
- `ToolProgram` 实现：[https://github.com/bigfish1913/pi-rust/blob/v0.27.0/crates/rpi-agent/src/tool_program.rs](https://github.com/bigfish1913/pi-rust/blob/v0.27.0/crates/rpi-agent/src/tool_program.rs)
- 扩展仓库（已迁移）：[https://github.com/pi-rust/rpi-extension](https://github.com/pi-rust/rpi-extension)

Code Mode 改的是控制流。工具、权限、副作用都还在原地；省下的是中间回合，代价是边界和失败模式。

------------------------------------------------------------------------

标签[Rust](https://blog.bigfisharc.cn/tags/rust/)[rpi](https://blog.bigfisharc.cn/tags/rpi/)[Agent](https://blog.bigfisharc.cn/tags/agent/)[Code Mode](https://blog.bigfisharc.cn/tags/code-mode/)[JavaScript](https://blog.bigfisharc.cn/tags/javascript/)[架构](https://blog.bigfisharc.cn/tags/jia-gou/)

[‹把 rpi 变成 MCP 服务器：让别的 AI 客户端调用你本机的 Agent](https://blog.bigfisharc.cn/blog/20261122-2130-ba-rpibian-cheng-mcpfu-wu-qi-rang-bie-de-aike-hu-duan-diao-yong-ni-ben-ji-de-agent/)[11 毫秒启动、14 MiB 安装包：rpi 凭什么比同类编码 Agent 小一号›](https://blog.bigfisharc.cn/blog/rpi-small-agent-20261108/)

## 云服务器推荐

如果你需要部署博客、Docker 服务或个人项目，可以参考：

[腾讯云特惠产品合集页](https://cloud.tencent.com/act/pro/cps_3?fromSource=gwzcw.6688284.6688284.6688284&utm_medium=cps&utm_id=gwzcw.6688284.6688284.6688284)[阿里云云小站官方上云特惠](https://www.aliyun.com/minisite/goods?userCode=bo4ispft)

本文包含推广链接。通过链接购买不会增加你的费用，但我可能获得少量佣金。

## 评论

评论功能需要浏览器启用 JavaScript。
