---
title: "自建 Umami 给博客做访问统计"
url: https://blog.bigfisharc.cn/blog/self-host-umami/
published: 2026-09-30T22:10:00+08:00
author: bigfish
source: blog.bigfisharc.cn
---

# 自建 Umami 给博客做访问统计

2026年9月30日5 分钟1,764 字[\#umami](https://blog.bigfisharc.cn/tags/umami/) [\#自建](https://blog.bigfisharc.cn/tags/zi-jian/) [\#postgres](https://blog.bigfisharc.cn/tags/postgres/) [\#nginx](https://blog.bigfisharc.cn/tags/nginx/)浏览量：— · 访客：—

目录

- [环境](#huan-jing)
- [镜像拉取的坑](#jing-xiang-la-qu-de-keng)
- [迁移是自动跑的](#qian-yi-shi-zi-dong-pao-de)
- [compose 配置](#compose-pei-zhi)
- [初始化走 API](#chu-shi-hua-zou-api)
- [前端埋点](#qian-duan-mai-dian)
- [怎么确认真的在上报](#zen-me-que-ren-zhen-de-zai-shang-bao)
- [小结](#xiao-jie)

博客的统计我不想用 Google Analytics：脚本重、有 Cookie 提示的麻烦，数据也不在自己手里。Umami 是个合适的替代——单容器、无 Cookie、面板够用，而且是 MIT 协议。

这篇记录一下自建的过程，重点在国内网络下会卡住的几个地方。

## [环境](#huan-jing)

服务器上已经跑着一个 Postgres（`pgvector/pgvector:pg16`），所以不再单独起一个，直接复用，给 Umami 建独立的库和用户：

``` giallo
CREATE USER umami WITH PASSWORD '...';
CREATE DATABASE umami OWNER umami;
```

这里有个取舍：官方的 compose 示例会给 Umami 配一个专属的 Postgres 容器。复用的话省了资源和运维，代价是升级 Postgres 时会连带影响 Umami。对个人服务来说这个代价可以接受。

## [镜像拉取的坑](#jing-xiang-la-qu-de-keng)

这一步花的时间比预想的多。

Umami 的官方镜像在 `ghcr.io/umami-software/umami`。服务器上配了 Docker Hub 的镜像加速，但\*\*`registry-mirrors` 只对 `docker.io` 生效，对 `ghcr.io` 完全不适用\*\*——所有 ghcr 镜像还是会走直连。实测直连很慢，而且卡在一个尴尬的状态：

``` giallo
7 层 Download complete，剩下 12 层一直 Waiting
```

更糟的是我一开始起了两个 pull 进程（一个超时后没清干净），**Docker 对同一个镜像的并发拉取会互相锁住**，两边都卡在 7 层不动。杀掉重来、只跑一个，才有进展。

最后用的是南京大学的 ghcr 镜像，速度正常：

``` giallo
docker pull ghcr.nju.edu.cn/umami-software/umami:postgresql-latest
# 拉完本地 retag 回官方名字, compose 文件保持规范写法
docker tag ghcr.nju.edu.cn/umami-software/umami:postgresql-latest \
           ghcr.io/umami-software/umami:postgresql-latest
```

顺手检查了各镜像源的连通性，方便下次直接用：

源

结果

`docker.1ms.run`

通（Docker Hub）

`docker.fnnas.com`

通（Docker Hub）

`registry-1.docker.io`

不通

`ghcr.io`

通但慢

`ghcr.nju.edu.cn`

通且快 ✅

> 验证方法很简单：`curl -o /dev/null -w '%{http_code}' https://<registry>/v2/`。返回 `401` 或 `200` 都说明通（401 是需要 token 的正常行为），连不上才是真的不通。

## [迁移是自动跑的](#qian-yi-shi-zi-dong-pao-de)

拉下来之后先确认了一件事：这个镜像**会不会自动做数据库迁移**。答案是会，但不在 CMD 里那么明显。

``` giallo
ENTRYPOINT ["docker-entrypoint.sh"]
CMD ["sh", "scripts/start-docker.sh"]
```

`start-docker.sh` 干了三件事：

``` giallo
node scripts/check-db.js        # ← 这里面跑 prisma migrate deploy
node scripts/update-tracker.js
exec node server.js            # exec 掉自己, 容器里只剩一个 node 进程当 PID 1
```

`check-db.js` 会依次做四件事：检查 `DATABASE_URL`、连库、校验 Postgres 版本（要求 ≥ 9.4）、`prisma migrate deploy`。所以**不需要手动跑迁移**，起容器就行。

顺带确认了 `update-tracker.js` 的行为——它会去替换 `public/script.js` 里的上报地址，但只在设了 `COLLECT_API_ENDPOINT` 时才动手：

``` giallo
const endPoint = process.env.COLLECT_API_ENDPOINT;
if (endPoint) { /* 改文件 */ }
```

也就是说默认完全离线，不会因为下载 CDN 资源失败而卡住启动。这点在国内挺关键，因为 `start-docker.sh` 带着 `set -e`——任何一步失败容器都起不来。

## [compose 配置](#compose-pei-zhi)

``` giallo
services:
  umami:
    image: ghcr.io/umami-software/umami:postgresql-latest
    container_name: umami
    restart: unless-stopped
    env_file:
      - .env
    environment:
      DATABASE_TYPE: postgresql
      # 用容器名, 不用 IP
      DATABASE_URL: postgresql://${UMAMI_DB_USER}:${UMAMI_DB_PASSWORD}@postgres:5432/${UMAMI_DB_NAME}
      APP_SECRET: ${UMAMI_APP_SECRET}
      # 在反向代理后面, 让 Umami 生成正确的绝对链接
      BASE_URL: https://stat.bigfisharc.cn
      TZ: Asia/Shanghai
    networks:
      - app-net        # external

networks:
  app-net:
    external: true
```

几个点：

- **`APP_SECRET` 必须设**，用于签名。
- `BASE_URL` 让面板生成分享链接和脚本地址时用对域名。
- 不映射宿主机端口，跟其他后端服务一样只挂 `app-net`，由 Nginx 按域名分发。
- 健康检查用 `wget` 而不是 `curl`——虽然这个镜像两个都有，但 alpine 系镜像默认一般只有 busybox 的 `wget`，养成习惯。

``` giallo
healthcheck:
  test: ["CMD-SHELL", "wget -q --spider http://127.0.0.1:3000/api/heartbeat || exit 1"]
  interval: 30s
  start_period: 90s
```

`start_period` 给长一点，`prisma migrate deploy` 首次要跑 26 个迁移，不是瞬间的事。

## [初始化走 API](#chu-shi-hua-zou-api)

Umami 的默认账号是 `admin` / `umami`，起完必须马上改。面板本身要挂到公网，用弱口令就是在开门。

我直接用 API 做完了初始化，比点界面可靠，也方便写进脚本：

``` giallo
API=http://umami:3000

# 1. 默认账号登录拿 token
TOKEN=$(curl -s -X POST $API/api/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"username":"admin","password":"umami"}' \
  | sed -n 's/.*"token":"\([^"]*\)".*/\1/p')

# 2. 改密码
curl -s -X POST $API/api/me/password \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"currentPassword":"umami","newPassword":"<新密码>"}'

# 3. 建站点, 返回的 id 就是埋点要用的 website_id
curl -s -X POST $API/api/websites \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d '{"name":"bigfish的网络博客","domain":"blog.bigfisharc.cn"}'
```

接口定义直接在容器里就有，不用翻文档：

``` giallo
docker exec umami cat public/openapi.json
```

## [前端埋点](#qian-duan-mai-dian)

Linkita 提供了 `templates/injects/head_end.html` 注入点，把脚本放进去即可：

``` giallo
<script defer
        src="https://xxxx.bigfisharc.cn/script.js"
        data-website-id="<website_id>"
        data-domains="blog.bigfisharc.cn"></script>
```

`data-domains` 是我比较喜欢的一个选项：它把统计限定在指定域名上。本地 `zola serve` 跑在 `127.0.0.1:1111`，自然不会污染生产数据，不需要额外写判断。

## [怎么确认真的在上报](#zen-me-que-ren-zhen-de-zai-shang-bao)

埋点这种东西「看起来加上了」和「真的在跑」是两回事。不想等到有访客才发现问题，所以做了一次端到端的验证。

先看 tracker 实际发什么。把 `script.js` 拉下来读一下 payload 的构造：

``` giallo
{ website: S, screen: _, language: n, title: c.title,
  hostname: h, url: Y, referrer: ..., tag: M, id: at }
```

然后照着这个结构往 `/api/send` 打一条：

``` giallo
curl -s -X POST https://xxxx.bigfisharc.cn/api/send \
  -H 'Content-Type: application/json' \
  -H 'Origin: https://blog.bigfisharc.cn' \
  -d '{"type":"event","payload":{
        "website":"<website_id>","screen":"1920x1080",
        "language":"zh-CN","title":"bigfish的网络博客",
        "hostname":"blog.bigfisharc.cn","url":"/"}}'
```

返回里会带着服务端生成的 `sessionId` 和 `visitId`，说明事件被受理了：

``` giallo
{"cache":"...","sessionId":"418bf4a9-...","visitId":"dedcc0f0-..."}
```

再用查询接口确认落库：

``` giallo
curl -s "$API/api/websites/<id>/pageviews?startAt=0&endAt=$(date +%s000)" \
  -H "Authorization: Bearer $TOKEN"
# {"pageviews":[{"x":"2026-01-01T00:00:00Z","y":1}],"sessions":[{"x":...,"y":1}]}
```

确认通了之后记得把测试数据清掉，别让面板从一条假数据开始：

``` giallo
curl -s -X POST "$API/api/websites/<id>/reset" -H "Authorization: Bearer $TOKEN"
```

## [小结](#xiao-jie)

- ghcr 镜像不吃 Docker Hub 的加速配置，国内用 `ghcr.nju.edu.cn` 之类的镜像更省事
- **别并发拉同一个镜像**，Docker 会锁住，两个都卡死
- Umami 的迁移在 `check-db.js` 里自动跑，不需要手动 `migrate deploy`
- `update-tracker.js` 默认是空操作，网络差也不影响启动
- 初始化用 API 比点界面可靠，接口定义就在 `public/openapi.json`
- 上线前先打一条假事件验证链路，再 reset 掉

------------------------------------------------------------------------

标签[umami](https://blog.bigfisharc.cn/tags/umami/)[自建](https://blog.bigfisharc.cn/tags/zi-jian/)[postgres](https://blog.bigfisharc.cn/tags/postgres/)[nginx](https://blog.bigfisharc.cn/tags/nginx/)

[‹Pi 的 Rust 实现来了：rpi，不止一个终端 Agent](https://blog.bigfisharc.cn/blog/20261006-2311-pide-rustshi-xian-lai-liao-rpi-bu-zhi-yi-ge-zhong-duan-agent/)[用 Zola + Linkita 把博客搬到自己的对象存储上›](https://blog.bigfisharc.cn/blog/zola-linkita-rustfs/)

## 云服务器推荐

如果你需要部署博客、Docker 服务或个人项目，可以参考：

[腾讯云特惠产品合集页](https://cloud.tencent.com/act/pro/cps_3?fromSource=gwzcw.6688284.6688284.6688284&utm_medium=cps&utm_id=gwzcw.6688284.6688284.6688284)[阿里云云小站官方上云特惠](https://www.aliyun.com/minisite/goods?userCode=bo4ispft)

本文包含推广链接。通过链接购买不会增加你的费用，但我可能获得少量佣金。

## 评论

评论功能需要浏览器启用 JavaScript。
