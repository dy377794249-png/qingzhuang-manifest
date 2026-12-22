# 清单字段说明

```json
{
  "schema": 1,
  "updated": "2026-12-21",
  "note": "说明文字，客户端忽略",
  "items": [ { ... } ]
}
```

顶层只有三个字段。`schema` 变更时才加，客户端按它判断兼容性。

## 单条软件记录

| 字段 | 类型 | 必填 | 说明 |
|---|---|---|---|
| `id` | string | 是 | 唯一标识，小写英文加连字符，**改名等于换软件**，客户端靠它做合并 |
| `name` | string | 是 | 显示名称 |
| `vendor` | string | 否 | 厂商，用于卡片副标题和分组 |
| `category` | string | 是 | 分类，取值见下表 |
| `version` | string | 是 | 已验证的版本号，用于和本机比对 |
| `size` | number | 否 | 安装包大小，单位 MB，只用于显示 |
| `installer` | string | 是 | 安装器类型，决定用哪套静默参数，取值见下表 |
| `silentArgs` | string[] | 是 | 静默参数数组，**原样传给进程，不拼接** |
| `detect` | object | 是 | 怎么判断已安装，见下 |
| `url` | string | 是 | 主下载地址，`status=pending` 时留空 |
| `mirrors` | string[] | 否 | 备用地址，主地址失败时按顺序试 |
| `homepage` | string | 否 | 官网，前端做「详情」用 |
| `status` | string | 是 | `verified` 或 `pending` |
| `note` | string | 否 | 给你自己看的备注 |

## installer 取值

| 值 | 含义 | 静默参数 |
|---|---|---|
| `nsis` | NSIS 打包 | `/S` |
| `inno` | Inno Setup 打包 | `/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /SP-` |
| `msi` | 微软安装包 | `/qn /norestart`，由 msiexec 执行 |
| `chromium` | Chromium 系安装器 | `--system-level --do-not-launch-chrome` |
| `portable` | 绿色单文件，没有安装器 | 空数组，客户端下载后放到固定目录并建快捷方式 |
| `custom` | 自绘/自带开关的安装器 | 用 `silentArgs` 里写的开关，照原样传 |
| `unknown` | 未确认 | 空数组，客户端走交互式安装 |

`unknown` 的项客户端不静默，直接跑安装向导，让用户自己点。宁可多一步，也不要因为参数不对把安装卡在后台。

`portable` 的项不做「安装」，客户端把它落在统一的便携目录（例如 `%LOCALAPPDATA%\<产品名>\apps\<id>\`），再建桌面快捷方式。卸载即删目录，`detect` 也不靠注册表，改判该目录下的 exe 是否存在。

## detect 怎么用

```json
"detect": { "keyName": "Weixin", "displayName": "微信" }
```

判断顺序：

1. 扫三处卸载键
   - `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall`
   - `HKLM\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall`
   - `HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall`
2. 先按子键名精确匹配 `keyName`
3. 匹配不到再按 `DisplayName` 模糊匹配
4. 命中后读 `DisplayVersion` 和 `UninstallString`

`UninstallString` 直接拿来执行卸载，不用另存字段。

## category 取值

`沟通社交`、`办公学习`、`系统工具`、`网络工具`、`图像影音`、`游戏`、`开发工具`、`AI 工具`、`其他`

新增分类时同步改客户端的分组图标，否则会落到「其他」。

## 版本比对

只做数字段比较，忽略 `v` 前缀和构建后缀。`12.1.0.29670` 与 `12.1.0` 视为相同。安装器自己会做增量更新的话，客户端只提示「有新版」，不强制升级。

## 下载请求头

个别 CDN 会校验来源，裸请求直接 403：OPPO 互联的 `allawnfs.com` 必须带浏览器 UA 和 `Referer: https://connect.oppo.com/`。

客户端和体检脚本统一发 Chrome 样式的 `User-Agent`，并把 `homepage` 当 `Referer` 带上（不另加字段）。下载被 403 时先查这一条。
