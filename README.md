# 软件清单仓库

这个仓库只做一件事：存一份软件清单，供客户端在线拉取。**不放安装包本体**，只存官网或 GitHub 的下载地址。

## 为什么拆成清单 + 内置

客户端里自带一份同样的清单。启动时先读内置的，再尝试拉远端的，**按 id 合并，远端优先**。这样 GitHub 连不上、仓库被墙、链接失效时，用户看到的应用商店不会空掉。

## 客户端读取顺序

1. `https://raw.githubusercontent.com/dy377794249-png/qingzhuang-manifest/main/manifest.json`
2. `https://cdn.jsdelivr.net/gh/dy377794249-png/qingzhuang-manifest@main/manifest.json`
3. 内置清单

三个都失败就用内置的，用户无感。

## 日常维护

只有三件事会发生：

**加一个新软件**：在 `items` 里复制一条，填 `id`、`name`、`url`、`installer`、`silentArgs`、`detect`，`status` 写 `verified`。

**某个软件出新版**：改 `version`、`size`、`url` 三处，跑一次本地检查确认能下。

**某个链接失效**：把 `status` 改成 `pending`，客户端会立刻隐藏这一项，不会让用户点了报错。

每周一 GitHub Actions 会自动跑一遍链接检查，有失效的直接开 issue 提醒你，不用自己盯。

## 字段说明

见 [schema.md](schema.md)。

## 目录

```
manifest.json              主清单
schema.md                  字段说明
scripts/check_links.py     链接检查脚本
.github/workflows/check.yml 每周一自动检查
```

## 注意

- 不要把这个仓库变成安装包镜像。二次分发第三方安装包涉及版权，仓库也会迅速膨胀。
- 如果某个官网直链带防盗链、下载 403，先试客户端补 Referer 和 UA；仍不行就在 `mirrors` 里挂自己的对象存储地址，只缓存那几个下不动的包。
