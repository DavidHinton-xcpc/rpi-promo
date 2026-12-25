# bigfish（老付）博客全集

来源：https://blog.laofu.online/ （规范域名 blog.bigfisharc.cn，Zola 静态站，作者署名 bigfish）
抓取：2026-10-25，sitemap 全量 46 篇，正文合计 547,932 字符；原始 HTML 在 raw/，索引在 index.json

相关站点：rpi 项目官网 https://rpi.laofu.online/ ；英文版 3 篇在 dev.to/bigfish

## 目录（按日期倒序）

- 从 Loop 到 Runtime：rpi Agent Loop 与 Cordis 的边界、取舍与组合 | 2026-10-25 | 2026-10-25_20261025-1430-cong-loopdao-runtime-rpi-agent-loopyu-cordisde-bian-jie-qu-she-yu-zu-he.md
- 把 Vibecoding 随身携带：升级新的 rpi 的 web 扩展作区 | 2026-10-24 | 2026-10-24_20261024-1055-xiang-ba-rpifang-jin-liu-lan-qi-cong-an-zhuang-dao-di-yi-ci-hui-hua-de-rpi-webjiao-cheng.md
- 100 万个任务同时等待，Rust 比 Go 少用 86% 内存 | 2026-10-19 | 2026-10-19_go-rust-stackless-task-memory.md
- Rust 重写 Pi：会话启动耗时降 91%，就绪内存少 78% | 2026-10-19 | 2026-10-19_rust-agent-runtime-worth.md
- 把 coding agent 做成库：rpi 的架构、历史与集成取舍 | 2026-10-18 | 2026-10-18_20261018-1101-ba-coding-agentzuo-cheng-ku-rpijia-gou-li-shi-yu-dui-zhao.md
- Rust FFI 和 ABI 是什么关系？从一个字段写错的结构体说起 | 2026-10-17 | 2026-10-17_20261017-2305-rust-ffihe-abishi-shen-me-guan-xi.md
- DeepSeek 又更新了一个小版本：改了什么，该怎么看？ | 2026-10-17 | 2026-10-17_pareto-performance-cost.md
- Provider 不属于 Agent 核心：rpi 的分层理由与收益 | 2026-10-17 | 2026-10-17_20261017-1810-ba-providerchai-chu-agenthe-xin.md
- 从一个 helloworld 动态库到 rpi package：ABI 插件是怎样被加载的 | 2026-10-15 | 2026-10-15_20261015-0900-rpicha-jian-abijia-zai-ji-zhi.md
- Jev 到底是什么？一个不聊天、只做判断的模型 | 2026-10-14 | 2026-10-14_20261014-2312-jevdao-di-shi-shen-me-yu-llmfen-lei-mo-xing-he-agentjue-ce-de-qu-bie.md
- rpi-mcp-adapter 源码解读：一个 Rust MCP 适配器如何管理工具调用 | 2026-10-14 | 2026-10-14_20261014-0004-mcpshi-shen-me.md
- rpi-acp 源码解读：以 Zed 为例，一个 ACP Client 如何启动并驱动 rpi Agent | 2026-10-14 | 2026-10-14_20261014-0004-acpshi-shen-me.md
- 如果你想拥有自己的 Agent，为什么值得从 rpi 开始 | 2026-10-12 | 2026-10-12_20261012-rpi-runtime.md
- Go 和 Rust 性能谁更快？一次 HTTP 实测告诉你差距在哪里 | 2026-10-11 | 2026-10-11_go-rust-http-performance-benchmark.md
- OpenAI 协议和 Anthropic 协议到底差在哪里？从一条请求走到工具调用 | 2026-10-11 | 2026-10-11_20261011-1826-openaixie-yi-he-anthropicxie-yi-dao-di-chai-zai-na-li-cong-yi-tiao-qing-qiu-zou-dao-gong-ju-diao-yong.md
- rpi 这些扩展到底怎么选？一张工具地图看懂 16 个 Rust 插件 | 2026-10-11 | 2026-10-11_20261011-0903-rpigong-ju-di-tu.md
- 我用 100 行核心代码，做了一个能接入飞书的 Hermes 式智能体 | 2026-10-08 | 2026-10-08_20261008-100xing-dai-ma-yong-rpifu-ke-hermeshe-xin-zhi-neng-ti.md
- Rust 无栈协程如何暂停和恢复？从 Future 与 poll 走完一次 HTTP 请求 | 2026-10-07 | 2026-10-07_rust-stackless-future-poll-waker.md
- 为什么 Rust 的无栈协程是异步 I/O 的技术最优解？ | 2026-10-07 | 2026-10-07_thread-goroutine-rust-stackless-design.md
- 【RPI源码拆解】Agent 源码看不懂？先跟着一条消息走一遍 | 2026-10-06 | 2026-10-06_20261006-2147-agentyuan-ma-kan-bu-dong-xian-gen-zhao-yi-tiao-xiao-xi-zou-yi-bian.md
- 如果要给 Agent 搭一套可观测平台，应该从哪里开始？ | 2026-10-05 | 2026-10-05_20261005-1328-langfusebao-wen-jie-xi.md
- Rust 1.99 更新了什么？一个新手视角的升级前后对比 | 2026-10-04 | 2026-10-04_20261004-2217-rust1-99geng-xin-liao-shen-me.md
- Rust 生命周期：为什么要有它，实际代码里到底怎么用？ | 2026-10-04 | 2026-10-04_20261004-1217-rustsheng-ming-zhou-qi.md
- 从 0 到 1 构建 Agent：为什么需要 Agent Loop，核心代码怎么写 | 2026-10-04 | 2026-10-04_20261004-rpi-rust-agent-loop-draft.md
- Rust 版 Pi 工作基本完成了，记录下性能对比 | 2026-10-03 | 2026-10-03_20261003-rpi-performance.md
- Rust 所有权：为什么值是我的，我却不能改？ | 2026-10-03 | 2026-10-03_20261003-rust-ownership.md
- Pi 的 Rust 实现来了：rpi，不止一个终端 Agent | 2026-10-01 | 2026-10-01_20261006-2311-pide-rustshi-xian-lai-liao-rpi-bu-zhi-yi-ge-zhong-duan-agent.md
- 自建 Umami 给博客做访问统计 | 2026-09-30 | 2026-09-30_self-host-umami.md
- 用 Zola + Linkita 把博客搬到自己的对象存储上 | 2026-09-28 | 2026-09-28_zola-linkita-rustfs.md
- 让AI 花 5 小时造了一个完整马里奥游戏 — 零架构漂移如何做到 | 2026-04-03 | 2026-04-03_20260403-ai-mario-game.md
- 从 0-1 聊聊网络的演进 | 2024-03-31 | 2024-03-31_20240331-network-evolution.md
- 当你在浏览器中输入一个网址回车后，发生了什么？ | 2024-03-07 | 2024-03-07_20240307-what-happens-after-entering-url.md
- 高并发环境下，如何正确使用分布式锁 | 2024-01-23 | 2024-01-23_20240123-redis-distributed-lock.md
- 用 Redis bitmap 实现 12306 余票模型 | 2024-01-07 | 2024-01-07_20240107-redis-bitmap-12306.md
- 高并发环境缓存不一致的问题解决思路 | 2024-01-01 | 2024-01-01_20240101-cache-inconsistency.md
- 从Redis原理的角度认知Set命令的执行过程 | 2023-12-31 | 2023-12-31_20231231-redis-set-command.md
- 领域驱动设计(DDD):DDD落地问题和一些解决方法 | 2023-09-11 | 2023-09-11_20230911-ddd-practice-problems.md
- 领域驱动设计（DDD）：从三层架构到 DDD 架构的演化 | 2023-08-23 | 2023-08-23_ddd-architecture.md
- 领域驱动设计（DDD）：从基础代码探讨高内聚低耦合的演进 | 2023-08-19 | 2023-08-19_ddd-from-code.md
- 一行代码引发的性能暴跌 10 倍 | 2021-03-11 | 2021-03-11_java-object-performance.md
- 一个正则表达式导致 CPU 高的问题排查过程 | 2020-10-05 | 2020-10-05_regex-cpu.md
- 简述 G1 垃圾回收器和 OOM 问题的排查 | 2020-09-12 | 2020-09-12_g1-oom.md
- 手写一个简单的 JVM（二）：模拟运行 JVM | 2020-06-10 | 2020-06-10_jvm-run.md
- 手写一个简单的 JVM（一）：解析 Class 文件 | 2020-06-05 | 2020-06-05_jvm-class-file.md
- 服务器 CPU 居高不下：一次 Dump 排查历程 | 2017-09-27 | 2017-09-27_cpu-high-dump.md
- 字符编码探密：ASCII、UTF-8、GBK 与 Unicode | 2017-08-22 | 2017-08-22_character-encoding.md

（标题行格式：标题 | 发布日期 | 文件名；正文含推广链接/评论区尾巴，已在文末标注）
