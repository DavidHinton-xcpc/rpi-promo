# rpi-promo

rpi（pi-rust）项目宣传材料的**集中云仓库**。职责：把 rpi 相关的对外宣传内容——博客全文、写作素材、调研报告、演示物料——统一收纳、版本化管理，作为单一事实来源（single source of truth）。

## 目录结构

```
blog/                        bigfish（老付）博客全集，本地留存镜像
  *.md                       46 篇文章全文（2017–2026，含全部 rpi 宣传文）
  raw/                       57 个原始 HTML 快照（抓取自 blog.bigfisharc.cn）
  index.json / groups.json   文章索引与分组元数据
  key_claims.json            关键论断提取（写作引用底稿）
  atom.xml                   博客订阅源
  *.py                       抓取与重建脚本（fetch_all / fetch_blog / fix_round3 / rebuild_final）
  README.md                  博客全集目录（按日期倒序）
  report-1-maintainer-profile.md   bigfish（老付）技术画像报告（写文素材）
  report-2-rpi-philosophy.md       pi-rust（rpi）项目哲学与构建思路报告（写文素材）
```

## 仓库定位

- **RPM = rpi Promotional Materials**：凡 rpi 的对外宣传，一律以本仓库为集散地。
- 博客原文以 [blog.laofu.online](https://blog.laofu.online/)（规范域名 blog.bigfisharc.cn）为准，本仓库是抓取快照 + 写作材料的归档。
- 相关站点：rpi 项目官网 https://rpi.laofu.online/ ；英文版 3 篇在 dev.to/bigfish。

## 维护约定

- 新写/改宣传文：先在 `blog/` 增改 markdown，同步更新 `index.json`，再推送。
- 抓取脚本可重复运行：`python3 blog/fetch_all.py`（sitemap 全量抓取）。
- 报告类材料（report-*）是对外宣传前的调研底稿，与文章放在一起便于溯源。

抓取时间：2026-10-25（sitemap 全量 46 篇，正文合计 547,932 字符）；补抓 2026-12-02。
