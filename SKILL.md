---
name: qingzhuang-manifest
description: 维护「轻装」软件仓库（qingzhuang-manifest）。当需要给轻装增加软件、修改下载地址/版本/静默参数/安装目录参数、下架软件、检查链接、或定时更新清单时使用本技能。只要拿到本文件，任何 AI Agent 都能按规则接管这个仓库。
---

# 轻装软件仓库 · AI Agent 操作手册

你正在维护一个「轻装（QingZhuang）」Windows 软件安装器的在线软件仓库。
仓库里 `apps/<id>.json` 每个软件一个文件；`scripts/qz.py build` 会把它们汇总成根目录的 `manifest.json`；轻装客户端只读 `manifest.json`。

**核心原则：只改 `apps/*.json`（或 `templates/`、文档），永远不要手改 `manifest.json`——它必须由 `scripts/qz.py build` 生成。**

规则全文见 `schema.md`，机器可读 Schema 见 `schema/app.schema.json`。

## 环境

- 需要 Python 3.8+（Windows 一般是 `python`，macOS/Linux 可能是 `python3`；下文统一写 `python`）。
- 在仓库根目录执行命令；也可以在任何目录用 `python scripts/qz.py --root <仓库路径> ...`。
- 不需要安装任何第三方包（只用标准库）。

## 常用命令速查

```bash
python scripts/qz.py list                         # 看当前清单
python scripts/qz.py show <id>                    # 看某款软件的 json
python scripts/qz.py build                        # 校验 + 生成 manifest.json（必须跑）
python scripts/qz.py build --check                # 只校验；清单过期返回非零
python scripts/qz.py check --online --report report.md   # 联网检查所有下载链接
python scripts/qz.py new <id> --name "软件名"      # 按模板建草稿（status=draft）
python scripts/qz.py add "软件名" --id <id> --category <分类> --installer <类型> \
    [--silent-arg /S] [--url https://...] [--version 1.0] [--vendor 厂商] \
    [--key-name 键名] [--display-name 显示名] [--size 50] [--homepage https://...] \
    [--mirror https://...] [--note 备注] [--status verified]
python scripts/qz.py update <id> [同样的可选字段，只改给了值的]   # 改链接/版本/参数/状态…
python scripts/qz.py remove <id>                  # 删除（下架）并重建清单
```

`add` / `update` 成功后会自动跑 `build`。`check --online` 有失败时返回退出码 1（适合定时任务告警）。

## 任务 1：新增一款软件

先向用户/资料确认这几项（缺的可以合理推断，但 url 和 installer 必须核实）：

| 要确定的事 | 怎么确定 |
| --- | --- |
| `id` | 小写英文/数字/短横线，如 `wechat`、`dsh-next`；别和已有 id 重复（`qz.py list` 查） |
| `category` | 只能 8 选 1：`沟通社交`、`AI 工具`、`系统工具`、`办公学习`、`游戏`、`网络工具`、`图像影音`、`开发工具` |
| `url` | 官方原版安装包直链（`https://` 开头）。去官网下载页 / GitHub Releases 找。**不要**用网盘页、第三方下载站。GitHub 项目优先 `https://github.com/<owner>/<repo>/releases/latest/download/<文件名>`（文件名固定时）；文件名带版本号就用具体版本直链 |
| `installer` | 见下表判断 |
| `silentArgs` | 见下表；不确定就查官方文档 / 安装包 `/？` / 网上常见参数，并注明来源 |
| `detect` | 装过该软件的话查注册表（下方 PowerShell）；查不到就先填 `displayName` 关键字 |
| `version` / `size` / `homepage` / `vendor` / `note` | 尽量填，展示用 |

**installer 判断表**

| 类型 | 怎么认 | silentArgs 常用值 |
| --- | --- | --- |
| `nsis` | 安装包属性/字符串里有 Nullsoft、`/S` 静默 | `["/S"]` |
| `inno` | 有 `unins000.exe`、Inno Setup 字样 | `["/VERYSILENT","/SUPPRESSMSGBOXES","/NORESTART","/SP-"]` |
| `msi` | 后缀 `.msi` | `["/qn","/norestart"]` |
| `chromium` | Chromium 内核浏览器（猫眼、ego lite） | `["--system-level","--do-not-launch-chrome"]` |
| `custom` | 厂商自己写的安装器（豆包 `--command=quiet_install`、WPS `-S`、酷呆 `-silent -auto_install`） | 按实际填 |
| `portable` | 单文件绿色 exe，不需要安装 | 不用填 |

**指定安装目录**：客户端对 `nsis` 自动加 `/D=<目录>`（放最后）、`inno` 自动加 `/DIR="<目录>"`、`msi` 自动加 `INSTALLDIR="<目录>"`、`portable` 直接放进目录；`chromium` 和 `custom` 默认不传目录参数——只有确认它支持时才写 `"dirArgs": ["参数1", "/D={dir}"]`（`{dir}` 是安装目录占位符）。

**查已安装信息（注册表）**

```powershell
Get-ItemProperty HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*,
  HKLM:\Software\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*,
  HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\* |
  Where-Object { $_.DisplayName -like "*关键字*" } |
  Select-Object PSChildName, DisplayName, DisplayVersion, UninstallString
```

`PSChildName` → `--key-name`，`DisplayName` 挑稳定关键字 → `--display-name`。

**步骤**

1. `python scripts/qz.py add "名称" --id xxx --category 分类 --installer 类型 --silent-arg /S --url https://... --version ... --key-name ... --display-name ... --homepage ...`
   （或者先 `new` 再手改 `apps/xxx.json`。）
2. `python scripts/qz.py build` —— 确认校验通过。
3. `python scripts/qz.py check --online` —— 确认新地址正常（其他地址的偶发失败如与本次无关可说明）。
4. 如果用户要求提交/推送：`git add -A && git commit -m "add: xxx" && git push`。

## 任务 2：更新已有软件（换链接、升级版本、改参数）

```bash
python scripts/qz.py update <id> --url https://新地址 --version 新版本号
python scripts/qz.py build
python scripts/qz.py check --online
git add -A && git commit -m "update: <id>" && git push
```

只改给了值的字段，其余保持不动。改完务必 `build`（自动校验规则）并提交 `manifest.json`。

## 任务 3：下架 / 删除

- 临时下架：`python scripts/qz.py update <id> --status archived`（或 `broken`），`build` 后提交。客户端同步后不再显示。
- 彻底删除：`python scripts/qz.py remove <id>`，`build` 后提交。客户端同步后消失。

## 任务 4：定时检查 / 定期更新

**方式 A：GitHub Actions（推荐，零维护）**
`.github/workflows/check.yml` 已配置：
- 每次 push 改到 `apps/`、`scripts/` 时：跑 `build --check` 和 `build`，若 `manifest.json` 落后会自动提交。
- 每次 push（改到 `apps/` 等）和每天定时（UTC 22:00 = 北京时间 06:00）：跑 `build`（校验 + 重建并自动提交 manifest.json）和 `check --online --timeout 15 --report report.md --no-fail`，报告写入运行摘要并作为 artifact 上传。
- GitHub 托管 runner 在海外，个别国内 CDN（如 `dldir1.qq.com`）偶尔会超时，所以 CI 里加了 `--no-fail` 不让运行标红；看到报告里的失败项，以本机 `check --online` 复核为准（本机默认有失败会返回退出码 1，适合定时任务告警）。

**方式 B：Windows 任务计划**
用户想在自己电脑上定时检查时（PowerShell，管理员可选）：

```powershell
$repo = "D:\你的路径\qingzhuang-manifest"
schtasks /Create /F /SC DAILY /ST 09:00 /TN "轻装清单检查" /TR "cmd /c cd /d $repo && python scripts\qz.py check --online --report report.md"
```

**方式 C：任意 AI Agent + 定时任务**——把本文件（SKILL.md）交给它，按上面的命令执行即可。

## 任务 5：别人拿这个仓库建自己的软件库

1. Fork 或复制本仓库到自己的 GitHub 账号。
2. 按规则增删改 `apps/*.json`，跑 `build` 提交。
3. 在轻装「设置 → 清单仓库」里填自己的仓库地址 `https://github.com/<自己>/<仓库名>`，点「保存并拉取」。客户端会自动找 `manifest.json`。
4. 轻装客户端默认地址是 `https://github.com/dy377794249-png/qingzhuang-manifest`，想改成自己的默认地址需要改源码 `src/model.rs` 里的 `DEFAULT_MANIFEST_URL`。

## 常见错误

| 报错 | 原因 / 解决 |
| --- | --- |
| `id 必须和文件名一致` | 改文件名或改 `id`，保持一致 |
| `category 必须是以下之一` | 只能用 8 个固定分类，检查拼写（`AI 工具` 中间有空格） |
| `有规则外的字段` | 字段名拼错了或写了不允许的字段，对照 `schema.md` |
| `dirArgs ... 至少有一项包含 {dir}` | 自定义目录模板里要写 `{dir}`；不需要就整个删掉 |
| `manifest.json 和 apps/*.json 不一致` | 忘了 `build`，运行 `python scripts/qz.py build` |
| `check --online` 某个 FAIL | 地址失效：换官方新直链，或改用 GitHub `latest/download` 永久直链，再 `update` |

## 硬性约束

- 不手改 `manifest.json`。
- 不改已有 `id`（客户端靠 id 识别已安装软件和便携版路径）。
- 不把 `status` 非 `verified` 的条目当成正式上架；草稿用 `draft`。
- 下载地址只用官方原版直链；发现第三方打包/捆绑站要换成官方源。
- 改动提交前至少跑过：`python scripts/qz.py build`；动过 `url`/`mirrors` 再跑 `python scripts/qz.py check --online`。