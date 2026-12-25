# bigfish（老付）技术画像报告

编制日期：2026-10-25
证据基础：博客 46 篇全文（2026-10-25 抓取自 blog.bigfisharc.cn，本地 ~/laofu-blog/）、GitHub API 实测（bigfish1913 与 FAMULEIA）、dev.to/bigfish、crates.io 元数据、掘金存档文章、rustcc.cn。
出处标注约定：【B:<文件名>】= 本地博客 markdown；【GH】= GitHub API 实测；【DEV】= dev.to/bigfish；【CRATES】= crates.io 元数据；【JJ】= 掘金存档。所有日期为文章发布日期。

---

## 一、身份与轨迹

**Java 后端老兵（约 2017–2024，推断为十年量级）**

早期博客构成一条完整的 Java 后端工程师成长线：

- 2017：字符编码（ASCII/UTF-8/GBK）、线上 CPU dump 排查【B:2017-08-22_character-encoding.md；B:2017-09-27_cpu-high-dump.md】
- 2020–2021：手写 JVM 两篇（Class 文件解析 + 模拟运行）、G1 GC 与 OOM 排查、正则回溯致 CPU 飙高、一行代码性能暴跌 10 倍（对象分配/栈上分配/TLAB）【B:2020-06-05_jvm-class-file.md 等】
- 2023–2024：DDD 三部曲、Redis 深潜四篇（epoll 网络模型起步讲 Set 命令执行、bitmap 12306 余票、分布式锁、缓存一致性）、网络演进【B:2023-08-19 至 2024-03-31 各篇】

其中 Redis 篇原文首发于掘金（图片 CDN 路径 img/juejin/、文内含掘金外链），掘金站可检索到同题文章【JJ:juejin.cn/post/7317937213379133476；B 各篇图片路径】。

特征：不是知识搬运，而是"从源码/原理层重造一遍"型选手——epoll 伪代码、JVM Class 解析、DDD 从基础代码演进，全是底层优先的写法。

**2026 年转向 AI Agent（4 月–至今）**

- 2026-04：《让AI 花 5 小时造了一个完整马里奥游戏——零架构漂移如何做到》，用他自己的 OpenMatrix 编排框架完成 NES 马里奥 1:1 还原【B:2026-04-03_20260403-ai-mario-game.md；GH: openmatrix/openmatrix-docs 仓库，"AI 原生任务编排框架"】
- 2026-08-15：创建 pi-rust 仓库【GH: created 2026-08-15】
- 2026-09-25：注册 dev.to，10-01 发首篇英文文【DEV: Joined Sep 25, 2026】
- 2026-09-28/30：博客自身完成自托管迁移（Zola + Linkita 主题 + 对象存储 + 自建 Umami 统计）【B:2026-09-28_zola-linkita-rustfs.md；B:2026-09-30_self-host-umami.md】

**pi-rust 工程事实（GitHub API 实测 2026-10-25）**

- 148 stars / 30 forks / 66 releases（此前按默认分页报的 30 是截断值）/ 636 commits
- 贡献者：bigfish1913 426 commits 一家独大，社区贡献 yansigit 22、gqf2008 6，其余零星【GH: contributors】
- 与上游生态关系：README 明言是 earendil-works/pi（Mario Zechner, MIT）的 Rust 重实现，上游源码以 .reference/pi/ 只读 vendored【B:2026-10-18 架构文】

---

## 二、技术取向（六条，每条附出处）

### 1. 底层优先：任何东西都要拆到能自己重造为止

JVM 手写系列、epoll 伪代码、DDD 从三层架构演进、OpenAI vs Anthropic 协议"从一条请求走到工具调用"、Agent Loop"跟着一条消息走一遍"、FFI/ABI"从一个字段写错的结构体说起"——从 2017 到 2026 没变过的方法论：不满足于会用，要重建出原理【B 各对应篇】。rpi 本身就是这一取向的极致：把 Pi 整个 TS SDK 用 Rust 重写一遍。

### 2. Rust 原教旨主义者，但讲证据不讲信仰

- 2026-10 单月 27 篇、39.5 万字符里，Rust 主题占绝对多数：所有权、生命周期、无栈协程两篇（Future/poll/Waker 走完 HTTP 请求）、Rust 1.99 升级、Go vs Rust HTTP 实测、100 万任务内存对比【B:2026-10-* 各篇】
- 但划界诚实：性能对比全部给出测量方法（"为避免采样命令干扰计时，内存测试另起进程"【B:2026-10-19_rust-agent-runtime-worth.md】）；在 Cordis 对比文中明确写"没有同条件性能测试，本文不把 Rust 和 TypeScript 的语言差异写成吞吐结论"【B:2026-10-25 Cordis 文】。dev.to 首篇标题即 "Rust is really cool!"【DEV】

### 3. 库优先 / 边界洁癖 / 拒绝万能框架

- "rpi 的定位是'一个运行时，三种用法'……决定了它必须把供应商适配做成契约加可替换实现，而不是核心里的分支"【B:2026-10-17 Provider 分层文】
- "Provider 不属于 Agent 核心"——插件要能替换宿主行为，所以供应商适配必须外置为 C ABI + JSON 契约【同上】
- 对 Cordis 的评价精准克制："rpi 的 loop 把执行控制集中在一条路径上，Cordis 把应用组织拆到服务和作用域里"，比较对象定位到插件级而非框架级【B:2026-10-25 Cordis 文】
- Jev 文里同样克制：把决策模型与传统分类器、LLM 结构化输出的边界讲清楚，不做万能吹【B:2026-10-14 Jev 文】

### 4. 性能敏感且以数字立论

启动 17.5ms vs 169.5ms（9.7×）、冷启动 10.7×、RSS 12MiB vs 91.5MiB（7.6×）、安装体积 21.8MiB vs ~385MiB【DEV；B:2026-10-03_20261003-rpi-performance.md】；会话启动降 91%、就绪内存少 78%【B:2026-10-19_rust-agent-runtime-worth.md】；100 万等待任务 Rust 0.36GiB vs Go 2.56GiB【B:2026-10-19_go-rust-stackless-task-memory.md】。延续 Java 时代的习惯：早期也是"一行代码性能暴跌 10 倍"这类精确归因文。

### 5. 写作 = 工程纪律的延伸

- 结论前置（"结论先放在这里"），方法论明确（"代码用来理解原理，扩展用来减少接入成本"【B:2026-10-08 飞书文】）
- 源码事实钉死到 commit："源码事实以 rpi 提交 27bc919df41cc08846682774b48bd2aa0a33e158、rpi 0.5.0……为基线"【B: 飞书文与 Cordis 文均如此】——罕见的可复现写作纪律
- 目标读者是"卡在中间的开发者"：Agent Loop 文开篇即"网上讲 Agent 的文章不少，真要自己动手时，往往还是卡在这里"【B:2026-10-04 Agent Loop 文】

### 6. AI 协作生产 + 多平台矩阵分发

- 两个月 66 releases + 单月 27 篇长文的产能，与"用 rpi 开发 rpi、用 rpi 写博客"的自述一致（博客文多次以 rpi 提交为基线写作）；马里奥文展示了 OpenMatrix 全自动 AI 编排能力【B:2026-04-03】
- 分发面：博客（自托管 Zola）为主库 → 掘金（2023–24 历史文首发）→ dev.to（英文）→ rustcc.cn（1 篇）→ Reddit r/learnrust → 小红书（图片合集，用户你所述）→ 微信群/TG 群【各平台检索实测】
- 变现：MIT 开源 + 微信/支付宝/Binance 赞赏码 + 云厂商 aff 推广链接【B 各篇文末】

### 7. 安全与权限意识（补充）

飞书文里专门强调"插件接口不是沙箱。如果 Agent 能读写文件或执行命令，它就拥有对应运行环境的能力。飞书群里的任何成员都不应该默认拥有生产环境操作权限"【B:2026-10-08 飞书文】；rpi-permissions 插件同样"给出权限判定，但仍需要宿主在工具执行前接入检查"【B:2026-10-11 工具地图文】——权限边界必须显式，不靠隐式信任。

---

## 三、一句话画像

一位从十年 Java 后端（JVM/GC/Redis/DDD 底层重造型）整体迁移到 Rust + AI Agent 的独立开发者：底层优先、边界洁癖、以基准数字立论、以 commit 级事实写作，用 AI 极限提效（两个月 66 releases、单月 27 篇长文），产品哲学是"更小更快更方便 + 库优先"，同时是多平台矩阵化运营自己技术品牌的高手。他不是学者型布道者，而是"重造并测量"的工匠型工程师。

## 四、局限与未验证项

- 年龄、雇主、地域无公开信息；"老付工作室"是个人 org【GH】
- 小红书账号未登录验证（无登录态），仅有用户转述 + 博客无 xiaohongshu 外链
- X/Twitter、知乎、B站、微博未找到账号；掘金账号主页未直接定位到（仅从图片 CDN 路径与同题文章证实掘金发布史）
- "十年 Java"是从文章主题年限推断，非自述
