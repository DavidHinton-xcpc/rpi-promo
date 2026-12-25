---
title: "服务器 CPU 居高不下：一次 Dump 排查历程"
url: https://blog.bigfisharc.cn/blog/cpu-high-dump/
published: 2017-09-27T10:00:00+08:00
author: bigfish
source: blog.bigfisharc.cn
---

# 服务器 CPU 居高不下：一次 Dump 排查历程

2017年9月27日4 分钟1,607 字[\#排查](https://blog.bigfisharc.cn/tags/pai-cha/) [\#.NET](https://blog.bigfisharc.cn/tags/net/)浏览量：— · 访客：—

目录

- [基本的概述](#ji-ben-de-gai-shu)
- [基础知识](#ji-chu-zhi-shi)
  - [垃圾回收触发条件](#la-ji-hui-shou-hong-fa-tiao-jian)
  - [大对象垃圾回收](#da-dui-xiang-la-ji-hui-shou)
- [工具准备](#gong-ju-zhun-bei)
- [抓取Dump](#zhua-qu-dump)
- [分析Dump](#fen-xi-dump)

### [基本的概述](#ji-ben-de-gai-shu)

在一个服务器的集群上面，服务器的CPU长时间居高不下，响应的时间也一直很慢，即使扩容了服务器CPU的下降效果也不是很明显。

对于CPU过高的原因，可以总结到以下原因：

- 太多的循环或者死循环

- 加载了过多的数据，导致产生了很多的大对象

- 产生了过多的对象，GC回收过于频繁（如：字符串拼接）

对于上面的情况，难点不是优化代码，难点在于定位到问题的所在，下面我们就用Dump抓包的方式来定位到问题的所在。介绍这个内容之前，我们要先回顾下.Net中垃圾回收的基础知识和一个工具的准备。

------------------------------------------------------------------------

### [基础知识](#ji-chu-zhi-shi)

------------------------------------------------------------------------

#### [垃圾回收触发条件](#la-ji-hui-shou-hong-fa-tiao-jian)

- 代码显示调用System.GC的静态方法

- windows报告低内存情况

- CLR正在卸载AppDoamin

- CLR正在关闭

#### [大对象垃圾回收](#da-dui-xiang-la-ji-hui-shou)

CLR将对象分为大对象和小对象，认为大于85000字节或者更大的字节是大对象，CLR用不同的方式来对待大对象和小对象：

- 大对象不是在小对象的地址空间分配，而是在进程地址空间和其他地方分配

- GC不会压缩大对象，在内存中移动他们的代价过高，但这样会造成地址空间的碎片化，以至于会抛出**OutOfMemeryException** 异常。

- 大对象总是在第二代回收。

### [工具准备](#gong-ju-zhun-bei)

1.  下载[windbg文件](https://learn.microsoft.com/windows-hardware/drivers/debugger/)

2.  相关DLL准备clr.dll和sos.dll，(都在对应.Net版本安装目录下面，我的安装目录在C:\Windows\Microsoft.NET\Framework64\v4.0.30319)

3.  一个cpu运行的较高的时期的DUMP文件（下面会说如何获取）

4.  准备测试代码，此处为了演示方便，简单了写了一个有潜在问题的代码：

``` giallo
public  class Common
{
    public static List<string> GetList()
    {
        var list=new List<string>();
        for (int i = 0; i < 10000; i++)
        {
            list.Add(i.ToString());
        }
        return list;
    }


    public static string GetString(List<string> list)
    {
        var str = "";
        foreach (var l in list)
        {
            str += string.Format("'{0}',", l);
        }
        if (str.Length > 0)
        {
            str.Remove(str.Length - 1);
        }
        return str;
    }
}
```

我们知道在字符串的拼接的时候，每一个字符串都是一个对象，拼接后又产生了一个新对象，所以在GetString这个方法中会有大量的GC操作，下面我们就调用下这个代码，看下CPU的情况，为了模拟并发情况，我们开多个标签，每个标签每1s秒中刷新一次。

![CPU](/img/cpu-high-dump/01.png)

### [抓取Dump](#zhua-qu-dump)

在任务管理器中选择应用程序池对应的w3wp.exe，右击--\>创建转储文件。创建完成后，会提示出指定的路径

![taskManger](/img/cpu-high-dump/02.png)

![taskManger](/img/cpu-high-dump/03.png)

根据上面的步骤，我们准备我们分析的文件如下：

![dumpfile](/img/cpu-high-dump/04.png)

### [分析Dump](#fen-xi-dump)

- 打开windbg，加载对应的dump文件

  ![dumpOpen](/img/cpu-high-dump/05.png) ![dumpOpen](/img/cpu-high-dump/06.png)

- 配置Sysmbol，添加"cache*c:\mysymbol;srv*http://msdl.microsoft.com/download/symbols"  
  ![dumpOpen](/img/cpu-high-dump/07.png) ![dumpOpen](/img/cpu-high-dump/08.png)

- load sos.dll和clr.dll，命令如下：

  ``` giallo
  .load D:\windbg\sos.dll 
  .load D:\windbg\clr.dll
  ```

- 运行命令!threadpool 显示有关托管线程池的信息，其它一些[SOS 调试扩展命令](https://docs.microsoft.com/zh-cn/dotnet/framework/tools/sos-dll-sos-debugging-extension).

  ![dumpOpen](/img/cpu-high-dump/09.png)

- 运行!runaway 查询cpu占用时长比较长的几个线程Id

  ![dumpOpen](/img/cpu-high-dump/10.png)

- 运行~22s (进入线程查看),kb(查看对应的调用)

  ![dumpOpen](/img/cpu-high-dump/11.png)

- 运行~\* kb 查看所有线程的堆栈调用

  ![dumpOpen](/img/cpu-high-dump/12.png)

- 在上面搜索GC和大对象出现的线程 （ctrl+f搜索：GarbageCollectGeneration和allocate_large_object ）

  ![dumpOpen](/img/cpu-high-dump/13.png)

- 可以看到定位触发GC的线程是31号线程

- 运行命令~31s 进入31线程，再运行!clrstack查看堆栈调用，最终可以定位到出问题的代码，是由于字符串的拼接导致大量的对象产生，从而触发了GC。

  ![dumpOpen](/img/cpu-high-dump/14.png)

------------------------------------------------------------------------

标签[排查](https://blog.bigfisharc.cn/tags/pai-cha/)[.NET](https://blog.bigfisharc.cn/tags/net/)

[‹手写一个简单的 JVM（一）：解析 Class 文件](https://blog.bigfisharc.cn/blog/jvm-class-file/)[字符编码探密：ASCII、UTF-8、GBK 与 Unicode›](https://blog.bigfisharc.cn/blog/character-encoding/)

## 云服务器推荐

如果你需要部署博客、Docker 服务或个人项目，可以参考：

[腾讯云特惠产品合集页](https://cloud.tencent.com/act/pro/cps_3?fromSource=gwzcw.6688284.6688284.6688284&utm_medium=cps&utm_id=gwzcw.6688284.6688284.6688284)[阿里云云小站官方上云特惠](https://www.aliyun.com/minisite/goods?userCode=bo4ispft)

本文包含推广链接。通过链接购买不会增加你的费用，但我可能获得少量佣金。

## 评论

评论功能需要浏览器启用 JavaScript。
