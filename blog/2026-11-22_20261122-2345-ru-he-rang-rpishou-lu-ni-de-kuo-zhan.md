---
title: "如何让 rpi 收录你的扩展"
url: https://blog.bigfisharc.cn/blog/20261122-2345-ru-he-rang-rpishou-lu-ni-de-kuo-zhan/
published: unknown
author: bigfish
source: blog.bigfisharc.cn
---

# 如何让 rpi 收录你的扩展

2026年11月22日10 分钟3,961 字[\#rpi](https://blog.bigfisharc.cn/tags/rpi/) [\#Rust](https://blog.bigfisharc.cn/tags/rust/) [\#扩展](https://blog.bigfisharc.cn/tags/kuo-zhan/) [\#GitHub](https://blog.bigfisharc.cn/tags/github/) [\#实践](https://blog.bigfisharc.cn/tags/shi-jian/)浏览量：— · 访客：—

目录

- [目录现在长什么样](#mu-lu-xian-zai-chang-shen-me-yang)
- [收录是三次请求](#shou-lu-shi-san-ci-qing-qiu)
  - [第一次：按 topic 找仓库](#di-yi-ci-an-topic-zhao-cang-ku)
  - [第二次：读仓库根目录的清单](#di-er-ci-du-cang-ku-gen-mu-lu-de-qing-dan)
  - [第三次：读 Release](#di-san-ci-du-release)
- [两份清单，各管一段](#liang-fen-qing-dan-ge-guan-yi-duan)
- [目录接口和一天一次的节奏](#mu-lu-jie-kou-he-yi-tian-yi-ci-de-jie-zou)
- [用户端：install 到底做了什么](#yong-hu-duan-install-dao-di-zuo-liao-shen-me)
- [最容易卡住的地方](#zui-rong-yi-qia-zhu-de-di-fang)
- [边界](#bian-jie)

`bigfish1913/rpi-hello` 是昨天推上去的一个演示仓库，根目录放了一份清单。今天我在本机跑了一条命令：

``` giallo
$ rpi install rpi-hello --github bigfish1913/rpi-hello --force
downloading prebuilt rpi-hello 0.1.0 for x86_64-pc-windows-msvc
installed C:\Users\bigfish\.rpi\agent\extensions\rpi_hello-v0.1.0-27524abb12b64128bf38da745a48ae00.dll
rpi will validate the plugin entrypoint/SDK API size and load this extension on the next start.
```

装上了。这条命令能成立，跟我有没有在官网上点过什么无关，它成立是因为仓库里有几样东西能被机器读走。反过来，官网要收录一个仓库，也只认这几样。

这篇里“收录”指一件具体的事：目录接口里出现一条带 `install` 命令的条目。目录页面和接口读的是同一份数据，下面把条目当成收录的结果。

接下来按请求顺序走一遍：一个普通 GitHub 仓库，要经过哪几次请求，才会变成目录里的一条 `rpi install ...`。仓库侧那几次都能自己用 curl 复现，断在哪一跳，症状也不一样。

官方说明在提交页 [https://rpi.bigfisharc.cn/submit.html?lang=zh](https://rpi.bigfisharc.cn/submit.html?lang=zh)，给 AI 看的打包技能在 [https://rpi.bigfisharc.cn/skills/rpi-extension-packaging.md](https://rpi.bigfisharc.cn/skills/rpi-extension-packaging.md)，下面很多规则都来自这两处。

## [目录现在长什么样](#mu-lu-xian-zai-chang-shen-me-yang)

先看现状。目录接口 [https://rpi.bigfisharc.cn/api/packages](https://rpi.bigfisharc.cn/api/packages) 返回 24 项。这些条目全部来自同一个仓库 `pi-rust/rpi-extension`，`official` 都是 true，其中 18 项 `verified` 也是 true；构建方式都是 `prebuilt`。

一个仓库里放 24 个扩展，靠 tag 前缀区分归属，这点后面还会用到。

现在开放的是让外部仓库进来。提交页写得很直接：不用填表，不用发邮件，放一份清单、打一个 topic，发现任务会来收。

## [收录是三次请求](#shou-lu-shi-san-ci-qing-qiu)

发现任务一天跑一次。提交页和打包技能能看到的规则，落到三个动作上：按 topic 找仓库、读根目录清单、读 Release。三次都成功，条目才有内容可写；再往后是审核和展示，那部分不在你的仓库里。

![收录请求链：发现任务按 topic 找仓库、读根清单与 Release，审核写入目录；用户侧再从目录拿到 install 命令并下载 Release 资产](https://assets.bigfisharc.cn/images/rpi-extension-submit/request-chain-v2.png)

*静态图由交互版导出；小屏看不清文字时，用可缩放的版本：[https://assets.bigfisharc.cn/images/rpi-extension-submit/request-chain.html](https://assets.bigfisharc.cn/images/rpi-extension-submit/request-chain.html)*

图里四个参与者：你的仓库、目录的发现任务、目录接口、本机 rpi。左边是发现，右边是你把命令交给用户之后发生的事。

### [第一次：按 topic 找仓库](#di-yi-ci-an-topic-zhao-cang-ku)

``` giallo
$ curl -s "https://api.github.com/search/repositories?q=topic:rpi-extension&per_page=50"
```

写作时返回 `total_count: 2`，两个仓库：`pi-rust/rpi-extension` 和 `bigfish1913/rpi-hello`。

响应头里有一行 `X-RateLimit-Limit: 10`。GitHub 的搜索端点单独计一套配额，写作时这次响应给的是 10。一天扫一次的量级碰不到它。

用 topic 而不是提交表，省掉的是一份需要同步的名单。你改仓库名、换 owner、从个人号挪到组织，都不用通知谁；topic 跟着仓库走，下一次扫描自然会看到。

命中 topic 只代表被发现。提交页写的是命中且有清单会进审核队列，人工通过后才出现在目录里。

### [第二次：读仓库根目录的清单](#di-er-ci-du-cang-ku-gen-mu-lu-de-qing-dan)

``` giallo
$ curl -s https://api.github.com/repos/OWNER/REPO/contents/rpi-extension.json?ref=main \
    -H 'Accept: application/vnd.github.raw'
```

对 rpi-hello 这一个请求返回 200。`Accept: application/vnd.github.raw` 让 GitHub 直接给文件内容，不用自己 base64 解码。

清单不长，每个字段都有明确去处：

``` giallo
{
  "schemaVersion": 1,
  "name": "rpi-hello",
  "version": "0.1.0",
  "type": "extension",
  "description": "Minimal rpi extension: a hello tool and a /hello command",
  "license": "MIT",
  "targets": [
    { "target": "x86_64-unknown-linux-gnu" },
    { "target": "aarch64-unknown-linux-gnu" },
    { "target": "x86_64-apple-darwin" },
    { "target": "aarch64-apple-darwin" },
    { "target": "x86_64-pc-windows-msvc" }
  ],
  "install": "rpi install rpi-hello --github bigfish1913/rpi-hello"
}
```

`type` 必须是 `extension`。写成别的会被归到 other，不会自动上架。`name` 要和 crate 名一致，因为它同时用来匹配 Release tag 的前缀。`schemaVersion` 是解析器读字段的依据，当前是 1。

最要紧的是 `install`。目录页面展示给用户的，就是这一行原样；用户复制的也是它。所以要写完整，写成 `rpi install rpi-hello` 就少了从哪装这条信息，复制走也装不上。提交页把这种情况归到“收录后安装命令为空”。

`targets` 那五个是“我打算发哪些平台”，不是“我一定能发出来”。它是声明，不会替你验证；发不出来的平台，安装器会按清单去找一个不存在的文件。

### [第三次：读 Release](#di-san-ci-du-release)

``` giallo
$ curl -s https://api.github.com/repos/bigfish1913/rpi-hello/releases
```

一个 release，tag 是 `rpi-hello-v0.1.0`，六个资产：

``` giallo
rpi-extension.json
rpi-hello-0.1.0-aarch64-apple-darwin.tar.gz
rpi-hello-0.1.0-aarch64-unknown-linux-gnu.tar.gz
rpi-hello-0.1.0-x86_64-apple-darwin.tar.gz
rpi-hello-0.1.0-x86_64-pc-windows-msvc.zip
rpi-hello-0.1.0-x86_64-unknown-linux-gnu.tar.gz
```

tag 的格式是 `<name>-v<version>`。GitHub 上更常见的是 `v0.1.0`，所以这里容易顺手写错。必须带名字前缀，是因为一个仓库可能放多个扩展，官方那个仓库就放了 24 个，解析器要靠前缀判断哪个 tag 属于哪个包。

资产名里带版本和 target，是为了让安装器能按平台挑：

``` giallo
$ curl -sI -L "https://github.com/bigfish1913/rpi-hello/releases/download/rpi-hello-v0.1.0/rpi-hello-0.1.0-x86_64-pc-windows-msvc.zip"
HTTP/1.1 302 Found
Location: https://release-assets.githubusercontent.com/...
HTTP/1.1 200 OK
```

GitHub 先把下载跳到自己的对象存储，再返回文件。这个 302 平时不用管，排错时有用：如果这一步 404，多半是资产没传上去或者名字对不上，跟扩展代码无关。

## [两份清单，各管一段](#liang-fen-qing-dan-ge-guan-yi-duan)

第三次请求里那个 `rpi-extension.json`，不是仓库根目录那份。两份文件同名，内容不同，连字段风格都不同：

仓库根目录

Release 资产

谁读它

目录发现任务

安装器

字段风格

camelCase（`schemaVersion`）

snake_case（`schema_version`）

`targets`

数组，只有 target 名

对象，每个平台带 url / sha256 / format / library

特有字段

`type`、`install`

`repository`、`tag`、`source_commit`、`sdk.version`、`sdk.plugin_abi`

分工也不同。根目录那份回答“我是什么、从哪装”，目录用它生成条目；Release 那份回答“这个版本每个平台的文件在哪、哈希是多少”，安装器用它下载和校验。

rpi-hello 的 Release 清单里，Windows 那一项长这样：

``` giallo
{
  "url": "https://github.com/bigfish1913/rpi-hello/releases/download/rpi-hello-v0.1.0/rpi-hello-0.1.0-x86_64-pc-windows-msvc.zip",
  "sha256": "22b3fbf353eb58c240dc9e63aa5f92c2d3fffefdd175a96897e0bce3529ea4d7",
  "format": "zip",
  "library": { "path": "rpi_hello.dll", "sha256": "908d7003160349f82decf03100bb55af4ccef7e551931c29aafa34b47a7c7905" }
}
```

安装器按 `library.path` 取库文件，清单里的 `sha256` 用来确认下载到的包没被换过。

这也是为什么它要随每个版本单独生成：哈希和 commit 每次都变，仓库里放一份静态文件跟不上。

我没有读到生成这份文件的源码，上面的分工是按字段用途描述的。能确认的是：带哈希的这份随 Release 发布，根目录那份只有声明信息。

## [目录接口和一天一次的节奏](#mu-lu-jie-kou-he-yi-tian-yi-ci-de-jie-zou)

目录页面和接口读的是同一份数据：

``` giallo
$ curl -s https://rpi.bigfisharc.cn/api/packages
```

单项长这样（`rpi-acp`，节选）：

``` giallo
{
  "name": "rpi-acp",
  "version": "0.2.18",
  "type": "extension",
  "category": "integration",
  "install": "rpi install rpi-acp --github pi-rust/rpi-extension",
  "repository": "https://github.com/pi-rust/rpi-extension",
  "buildMode": "prebuilt",
  "official": true,
  "verified": true
}
```

`install` 和清单里那一句是同一句。至少在 `install` 这一项上，目录做的是搬运，不是改写。

时间上要有两个预期。发现任务一天跑一次，推完仓库不会立刻被扫到，要等下一次。命中之后还有审核，审核要多久没有公开数字。

提交页说收录后一般 1 小时内出现在目录。这一点我没法复现：写作时 `bigfish1913/rpi-hello` 带着 topic、清单和 Release，一天多以后仍未出现在那 24 项里。从外部我分不清是审核没过，还是当天没扫到。所以别把 1 小时当成承诺，把它当成顺利情况下的量级。

提交页还有一处口径不一致。开头写“符合规则的扩展直接上架并标记为官方”，第二步又写“免审和「官方」标记只给官方仓库 `pi-rust/rpi-extension`、`pi-rust/rpi-package`”。按窄的那处准备：外部仓库走审核，别指望带官方标记。

## [用户端：install 到底做了什么](#yong-hu-duan-install-dao-di-zuo-liao-shen-me)

回到开头那条命令。`--github` 指定了仓库，安装器去取这个仓库的 Release 清单，读出每个平台的 url、sha256 和 library 路径，选当前平台那一项。然后下载、校验、解压，把库文件放进扩展目录。

本机的落点：

``` giallo
~/.rpi/agent/extensions/rpi_hello-v0.1.0-27524abb12b64128bf38da745a48ae00.dll
```

文件名带包名、版本和一段哈希。同版本重复安装会出现第二个不同哈希的副本，我这次就多了一个。安装器收尾时警告说旧副本没清掉，因为当时有一个 rpi 进程正持有资源租约；宿主启动时会忽略旧件，不影响加载，只是扩展目录里的文件会比预期多。

装完不等于加载完。命令最后一行提示说的是下一次启动才校验入口和 SDK API 大小。装进去之后发生的事属于 ABI 和注册表那一套，这篇不展开，之前的文章拆过：[https://blog.bigfisharc.cn/blog/20261015-0900-rpicha-jian-abijia-zai-ji-zhi/](https://blog.bigfisharc.cn/blog/20261015-0900-rpicha-jian-abijia-zai-ji-zhi/)

## [最容易卡住的地方](#zui-rong-yi-qia-zhu-de-di-fang)

把症状按请求对上，基本能自己定位：

现象

断在哪

怎么确认

收录后安装命令为空

第二次请求：根目录没有清单，或 `install` 是空串

那条 contents 请求是否 200

版本显示成 —

清单里没写 `version`

同上，读一遍字段

一直没出现在目录里

`type` 不是 `extension`，或 topic 拼错

仓库 Topics 与清单 `type`

同名包被占用

目录里已有同名条目，换名后重新收录

目录搜索同名项

本机能加载、CI 失败

宿主版本旧，或清单的 `sdk.plugin_abi` 和宿主对不上

CI 里显式装最新宿主

三条自检命令，都在干净环境里跑：

``` giallo
# 清单可达
curl -s "https://api.github.com/repos/OWNER/REPO/contents/rpi-extension.json?ref=main" \
  -H 'Accept: application/vnd.github.raw' | head

# 真的能装（发布后）
rpi install rpi-your-extension --github OWNER/REPO --force
rpi --no-session -p 'echo ok'

# 资产齐不齐
gh release view rpi-your-extension-v0.1.0 --json assets --jq '.assets[].name'
```

第二条才是重点。收录只读声明，真装要过下载、哈希、解压、加载四关，这两件事不能互相替代。

CI 里还有一个反直觉的地方：不要用 `rpi install <name> --github <owner>/<repo>` 做 PR 冒烟。这条命令装的是默认分支或已发布的 Release，测不到当前 PR 的 commit。正确做法是本地构建 cdylib，再让宿主从产物目录加载：

``` giallo
cargo build --release --locked -p <name>
rpi --extensions-dir target/release --no-session -p 'echo ok'
```

`--extensions-dir` 会按平台找 `.dll` / `.so` / `.dylib`，加载的是刚编出来的那一份。打包技能里的 CI 模板就是这么写的，抄过来改名即可。

## [边界](#bian-jie)

没有 Release 也能走源码构建：`Cargo.toml` 的 `[lib] crate-type` 含 `cdylib`；本地开发时 `rpi install --path .` 就是在机器上编（`--build` 显式要求 Cargo 编译）。代价是用户机器上要有 Rust 工具链，Windows 还得装 MSVC。预编译包省掉这一步，所以打包技能把它标成推荐路径。

rpi-hello 没有发布 musl 包。README 里写了原因：在 glibc 主机上给 musl target 编 cdylib，Rust 会丢掉产物。与其发一个没测过的包，不如让 Alpine 用户从源码装。清单的 `targets` 少一个平台不会让清单解析失败，缺的只是那个平台的安装路径。

第三方要人工审核，官方标记只给官方仓库。发现任务的实现不在公开仓库里，这篇只写能观测到的请求和页面口径，没有猜调度细节。

要动手的话，先把 `rpi install --github` 在干净环境跑通，再去打 topic。收录是结果，不是步骤。

------------------------------------------------------------------------

标签[rpi](https://blog.bigfisharc.cn/tags/rpi/)[Rust](https://blog.bigfisharc.cn/tags/rust/)[扩展](https://blog.bigfisharc.cn/tags/kuo-zhan/)[GitHub](https://blog.bigfisharc.cn/tags/github/)[实践](https://blog.bigfisharc.cn/tags/shi-jian/)

[‹rpi 能做什么？从帮你改一张 Excel 开始](https://blog.bigfisharc.cn/blog/20261122-1600-rang-rpi-agentbang-ni-bian-ji-excel-rpi-officede-ben-di-qiao-shi-zen-me-gong-zuo-de/)[把 rpi 变成 MCP 服务器：让别的 AI 客户端调用你本机的 Agent›](https://blog.bigfisharc.cn/blog/20261122-2130-ba-rpibian-cheng-mcpfu-wu-qi-rang-bie-de-aike-hu-duan-diao-yong-ni-ben-ji-de-agent/)

## 云服务器推荐

如果你需要部署博客、Docker 服务或个人项目，可以参考：

[腾讯云特惠产品合集页](https://cloud.tencent.com/act/pro/cps_3?fromSource=gwzcw.6688284.6688284.6688284&utm_medium=cps&utm_id=gwzcw.6688284.6688284.6688284)[阿里云云小站官方上云特惠](https://www.aliyun.com/minisite/goods?userCode=bo4ispft)

本文包含推广链接。通过链接购买不会增加你的费用，但我可能获得少量佣金。

## 评论

评论功能需要浏览器启用 JavaScript。
