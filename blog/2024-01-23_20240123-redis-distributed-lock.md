---
title: "高并发环境下，如何正确使用分布式锁"
url: https://blog.bigfisharc.cn/blog/20240123-redis-distributed-lock/
published: 2024-01-23T09:41:27+08:00
author: bigfish
source: blog.bigfisharc.cn
---

# 高并发环境下，如何正确使用分布式锁

2024年1月23日2 分钟652 字浏览量：— · 访客：—

本期视频地址，([高并发环境下，如何正确使用分布式锁？\_哔哩哔哩_bilibili](https://link.juejin.cn?target=https%3A%2F%2Fwww.bilibili.com%2Fvideo%2FBV1y94y1K71F%2F%3Fspm_id_from%3D333.999.0.0)) ，欢迎点赞关注，一键三连。

首先看一段代码。具体如下：

``` giallo
public  void doSomething(User user){
    User existUser=getUser(user.getUserId());
    if(existUser==null){
        insert(user);
        return;
    }
updateByUserId(user);
}
```

上面的代码很简单，查询db中有没有对应的user数据，如果有的话，执行更新操作，如果没有则插入。

我们知道，上面的代码是线程不安全的，在多线程的环境中，就会出现问题。为了能够保证数据的正确性，在单机环境下，我们可以使用`synchronized`的方法，来保证线程安全，具体修改：

``` giallo
public synchronized void doSomething(User user){
    User existUser=getUser(user.getUserId());
    if(existUser==null){
        insert(user);
        return;
    }
updateByUserId(user);
}
```

在单机器的环境下，能够解决线程安全的问题，那在分布式环境下呢？ 这个时候需要用到`分布式锁`.

分布式锁需要借助其他组件来实现，常用的有`redis`和`zookeeper`(他们的区别是 redis是基于AP架构，性能更好，zk基于cp架构，一致性更好)。

下面我们就用redis的实现，来说明下问题，分布式锁具体的实现方法如(使用redis中的`setnx`方法)。

``` giallo
public  void doSomething(User user){
    try {
        String userId=user.getUserId();
        boolean lock=RedisUtils.setnx("xxxx"+userId,userId,1000);//锁定1s
        if(!lock){//说明当前userId已经被锁定
            return;
        }
    User existUser=getUser(userId);
    if(existUser==null){
        insert(user);
        return;
    }
updateByUserId(user);
}
catch(Exception ex){

}
finally{
    RedisUtils.delete("xxxx"+userId);
}
}
```

上面的代码好像没有什么问题了，但也存在很大的隐患。 我们分析下，假设第一个请求过来，执行锁定成功，程序开始运行。第二个请求过来，这个时候线程2 会加锁失败，会进入finally,然后是否放锁。第一个请求的锁就被第二个线程释放了，第三次的请求就会造成线程不安全问题。具体如下图：

![](/img/juejin/redis-distributed-lock/01.webp)

怎么再去优化呢？问题主要是出现在第一次请求误删锁的问题，所以我们在移除锁的时候要判断能否移除。

思路：我们在锁定的时候，value使用当前的时间戳，删除时判断是否过期如果不过期就不要删除，具体代码如下：

``` giallo
public  void doSomething(User user){
    String  lockTime =LocalDateTime.now().plusSeconds(1).toString();
    try {
        String userId=user.getUserId();
        boolean lock=RedisUtils.setnx("xxxx"+userId, lockTime,1000);//锁定1s
        if(!lock){//说明当前userId已经被锁定
            return;
        }
    User user=getUser(userId);
    if(existUser==null){
        insert(user);
        return;
    }
updateByUserId(user);
}
catch(Exception ex){

}
finally{
    String exsitLocaltime=    RedisUtils.get("xxxx"+userId);
    if(StringUtils.isEmpty(esxitLocaltime)){
        return ;
    }
if(lockTime.equals(exsitLocaltime)||exsitLocaltime.compare(LocalDateTime.now())<0){
    //同一个线程锁 或者锁 已经过期，可以删除key
    RedisUtils.delete("xxxx"+userId);
}
}
}
```

------------------------------------------------------------------------

[‹当你在浏览器中输入一个网址回车后，发生了什么？](https://blog.bigfisharc.cn/blog/20240307-what-happens-after-entering-url/)[用 Redis bitmap 实现 12306 余票模型›](https://blog.bigfisharc.cn/blog/20240107-redis-bitmap-12306/)

## 云服务器推荐

如果你需要部署博客、Docker 服务或个人项目，可以参考：

[腾讯云特惠产品合集页](https://cloud.tencent.com/act/pro/cps_3?fromSource=gwzcw.6688284.6688284.6688284&utm_medium=cps&utm_id=gwzcw.6688284.6688284.6688284)[阿里云云小站官方上云特惠](https://www.aliyun.com/minisite/goods?userCode=bo4ispft)

本文包含推广链接。通过链接购买不会增加你的费用，但我可能获得少量佣金。

## 评论

评论功能需要浏览器启用 JavaScript。
