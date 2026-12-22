# 轻装 · 软件清单仓库（qingzhuang-manifest）

这是「轻装」桌面安装器的在线软件仓库。客户端启动时自动从这里拉取软件列表，按清单里的**官方原版直链**在线下载并静默安装——不需要随身带安装包。

- 客户端默认仓库地址：`https://github.com/dy377794249-png/qingzhuang-manifest`
- 客户端项目：`https://github.com/dy377794249-png/qingzhuang`
- 清单规则（必读）：[`schema.md`](./schema.md) · 机器可读：[`schema/app.schema.json`](./schema/app.schema.json)
- 给 AI Agent 的操作手册：[`SKILL.md`](./SKILL.md)

## 仓库结构

```
apps/<id>.json        每个软件一个文件 —— 平时只改这里
manifest.json         自动生成的汇总索引 —— 客户端只读它，不要手改
templates/            新增软件用的空白模板
schema/               JSON Schema（编辑器可自动补全/校验）
scripts/qz.py         维护工具：校验 / 生成 / 联网检查 / 增删改
SKILL.md              交给任意 AI Agent 就能接管本仓库的操作手册
report.md             最近一次链接检查报告
.github/workflows/    每天自动校验 + 检查链接 + 自动重建 manifest.json
```

## 三步新增一款软件

```bash
# 1. 加软件（自动校验并生成 manifest.json）
python scripts/qz.py add "微信" --id wechat --category 沟通社交 --installer nsis \
  --silent-arg /S --url https://dldir1.qq.com/weixin/Windows/WeChatSetup.exe \
  --key-name Weixin --display-name 微信 --version 4.2.1 --size 270 \
  --homepage https://pc.weixin.qq.com/ --note "官方固定包名"

# 2. 联网确认下载地址可用
python scripts/qz.py check --online --report report.md

# 3. 提交推送，客户端下次启动就同步了
git add -A && git commit -m "add: 微信" && git push
```

不想用命令行？直接复制 `templates/app.template.json` 成 `apps/<id>.json` 改内容，然后跑 `python scripts/qz.py build`。
在 GitHub 网页上直接改 `apps/*.json` 也可以：Actions 会自动帮你重建 `manifest.json`。

## qz.py 命令一览

| 命令 | 作用 |
| --- | --- |
| `build` | 校验 `apps/*.json` 并重新生成 `manifest.json` |
| `build --check` | 只校验不写入；`manifest.json` 过期会报错（CI 用） |
| `check --online [--report report.md]` | 联网检查每个已上架软件的下载地址，可写 Markdown 报告 |
| `add "名称" --id xx ...` | 新增软件并重建清单 |
| `update xx --url ... --version ...` | 修改已有软件（只改给了值的字段）并重建清单 |
| `remove xx` | 删除（下架）并重建清单 |
| `new xx` | 按模板生成草稿 `apps/xx.json`（`status=draft`） |
| `list` / `show xx` | 查看清单 / 查看某条 JSON |

只依赖 Python 3.8+ 标准库；Windows 上命令一般是 `python scripts/qz.py ...`。

## 规则要点（完整见 schema.md）

- 文件名 `apps/<id>.json`，`id` 全小写（字母/数字/短横线），与文件名一致。
- 分类固定 8 个：沟通社交、AI 工具、系统工具、办公学习、游戏、网络工具、图像影音、开发工具。
- `installer` 六选一：`nsis` / `inno` / `msi` / `chromium` / `custom` / `portable`。
- 静默参数写 `silentArgs`；指定安装目录默认自动生成（nsis `/D=`、inno `/DIR=`、msi `INSTALLDIR=`、portable 直接放进去），需要时可用 `dirArgs` 自定义（`{dir}` 占位）。
- `detect.keyName` / `detect.displayName` 用于判断是否已安装（匹配注册表卸载项）。
- `status`：`verified` 才在客户端显示；`draft` 草稿、`broken` 失效、`archived` 已下架。
- 客户端每次同步都是**以仓库为唯一来源**：仓库里删掉/下架的会消失，新增的会出现，下载地址和版本完全跟随仓库。

## 自动化（定时检查 / 更新）

- **GitHub Actions**：`.github/workflows/check.yml` 每次改动 `apps/` 或每天北京时间 06:00 自动跑规则校验 + 链接检查，报告写入运行摘要并上传为 artifact；如果网页上改了 `apps/*.json` 忘了 `build`，会自动重建并提交 `manifest.json`。也可在 Actions 页面手动触发。GitHub 的 runner 在海外，个别国内 CDN 偶尔超时，所以 CI 用 `--no-fail` 只记录不标红；本机跑 `check --online` 仍是有失败返回退出码 1。
- **Windows 任务计划**：
  ```powershell
  $repo = "D:\你的路径\qingzhuang-manifest"
  schtasks /Create /F /SC DAILY /ST 09:00 /TN "轻装清单检查" /TR "cmd /c cd /d $repo && python scripts\qz.py check --online --report report.md"
  ```
- **换个 AI Agent 接管**：把 [`SKILL.md`](./SKILL.md) 交给它即可，里面写清了规则、命令和每种任务的步骤。

## 别人想用这个仓库建自己的软件库

Fork 本仓库 → 按规则改 `apps/*.json` → 跑 `build` 提交 → 在轻装「设置 → 清单仓库」填 `https://github.com/<你>/<仓库名>` → 保存并拉取。客户端只认根目录的 `manifest.json`，无需改代码。

## 更新记录

- **v2（2026-12-22）**：拆分为 `apps/<id>.json` 单软件文件 + 自动生成 `manifest.json`；新增 `dirArgs`（自定义安装目录参数）、`schema/app.schema.json`、`scripts/qz.py` 维护工具、`SKILL.md`、Actions 定时检查与自动重建。
- **v1（2026-12-21）**：单个 `manifest.json`（21 款软件）。