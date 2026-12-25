---
title: "高并发环境缓存不一致的问题解决思路"
url: https://blog.bigfisharc.cn/blog/20240101-cache-inconsistency/
published: 2024-01-01T17:48:18+08:00
author: bigfish
source: blog.bigfisharc.cn
---

# 高并发环境缓存不一致的问题解决思路

2024年1月1日2 分钟824 字浏览量：— · 访客：—

目录

- [先修改DB 再删除缓存](#xian-xiu-gai-db-zai-shan-chu-huan-cun)
- [先删除缓存再更新DB](#xian-shan-chu-huan-cun-zai-geng-xin-db)
- [热更新缓存策略](#re-geng-xin-huan-cun-ce-lue)
- [延迟双删技术](#yan-chi-shuang-shan-ji-shu)
- [延迟双删的改进](#yan-chi-shuang-shan-de-gai-jin)

在缓存使用过程中，通常包含以下三个步骤：

1.  查询缓存中是否存在数据。
2.  查询数据库数据。
3.  将数据写入缓存。

在仅考虑这个过程时，似乎没有问题。然而，当数据发生修改时，我们需要看看可能出现的问题。

修改策略通常有三种：

1.  先修改数据库，然后删除缓存。
2.  先删除缓存，然后更新数据库。
3.  热更新缓存 + 更新数据库。

让我们分别看看这几种场景：

### [先修改DB 再删除缓存](#xian-xiu-gai-db-zai-shan-chu-huan-cun)

当两个线程同时进行查询和更新时，存在一个数据更新过程中完成了数据库的修改和缓存的删除的可能性。这样就导致了数据的不一致问题，具体流程如下：

![](/img/juejin/cache-inconsistency/01.webp)

### [先删除缓存再更新DB](#xian-shan-chu-huan-cun-zai-geng-xin-db)

因为没有解决用旧的数据更新缓存的问题，这种方式也存在数据的不一致性的问题。

![](/img/juejin/cache-inconsistency/02.webp)

### [热更新缓存策略](#re-geng-xin-huan-cun-ce-lue)

这种策略思想是优先更新缓存，让缓存达到可用的状态，查询时候直接查询缓存。但是对于多字段修改来说会存在缓存覆盖的问题：

![](/img/juejin/cache-inconsistency/03.webp)

经过我们上面的讨论，我们发现这三种策略都不能解决高并发环境下的缓存一致性的问题，那到底如何解决呢？

### [延迟双删技术](#yan-chi-shuang-shan-ji-shu)

延迟双删简称是 Cache Aside Pattern，是在删除的基础上再进行一个异步的删除，具体实现方式可以根据具体场景实现，通常采用的策略是MQ消息的方式。具体流程如下：

![](/img/juejin/cache-inconsistency/04.webp)

延迟双删采用了最终一致性解决了缓存一致性的问题。

但是同样带来的缓存丢失的问题，虽然说后续的查询会重新从DB中查询写入缓存，但是如果是查询非常高的场景，会是DB带来大量的查询压力。

### [延迟双删的改进](#yan-chi-shuang-shan-de-gai-jin)

为了解决延迟双删带来查询DB的问题，我们可以对其进行修改。如果我们查询对于数据的要求没有那么高，那我们可以把两次删除的策略改成缓存的预热，这样即保证了有缓存，也保证的缓存的最终一致性。

![](/img/juejin/cache-inconsistency/05.webp)

这个场景保证了有数据保护DB服务器，同样也保证了数据最终一致性，但是也同样的带来实现的复杂度。

------------------------------------------------------------------------

[‹用 Redis bitmap 实现 12306 余票模型](https://blog.bigfisharc.cn/blog/20240107-redis-bitmap-12306/)[从Redis原理的角度认知Set命令的执行过程›](https://blog.bigfisharc.cn/blog/20231231-redis-set-command/)

## 云服务器推荐

如果你需要部署博客、Docker 服务或个人项目，可以参考：

[腾讯云特惠产品合集页](https://cloud.tencent.com/act/pro/cps_3?fromSource=gwzcw.6688284.6688284.6688284&utm_medium=cps&utm_id=gwzcw.6688284.6688284.6688284)[阿里云云小站官方上云特惠](https://www.aliyun.com/minisite/goods?userCode=bo4ispft)

本文包含推广链接。通过链接购买不会增加你的费用，但我可能获得少量佣金。

## 评论

评论功能需要浏览器启用 JavaScript。
