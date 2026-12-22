#!/usr/bin/env python3
"""检查清单里所有下载链接是否可用。

用法：
    python scripts/check_links.py

输出：
    report.md   给人看的检查报告
    控制台摘要
退出码：
    0 全部正常
    1 有失效链接（Actions 会据此开 issue）
"""

import json
import ssl
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

MANIFEST = "manifest.json"
REPORT = "report.md"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/160.0.0.0 Safari/537.36"
)
TIMEOUT = 30
RETRIES = 3  # 网络抖动（GitHub TLS 握手超时 / 连接被重置）时整条重试的次数


def head_once(url: str, referer: str, ctx) -> tuple:
    hdrs = {"User-Agent": UA, "Accept": "*/*"}
    if referer:
        hdrs["Referer"] = referer
    for method in ("HEAD", "GET"):
        req = urllib.request.Request(url, method=method, headers=hdrs)
        if method == "GET":
            req.add_header("Range", "bytes=0-1023")
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT, context=ctx) as resp:
                size = resp.headers.get("Content-Length")
                size_mb = round(int(size) / 1048576, 1) if size and size.isdigit() else None
                return resp.status, size_mb, "", False
        except urllib.error.HTTPError as e:
            if method == "GET":
                return e.code, None, "HEAD 和 GET 都被拒", False
        except Exception as e:  # 超时、DNS、TLS
            if method == "GET":
                return None, None, f"{type(e).__name__}: {e}", True
    return None, None, "未知错误", True


def head(url: str, referer: str = ""):
    """返回 (状态码, 大小MB, 说明)。先试探 HEAD，不支持再退化成 Range GET。

    带上首页做 Referer：部分 CDN（如 OPPO 互联的 allawnfs.com）校验来源，裸访问会 403。
    网络层失败（不是 4xx/5xx）会整条重试，避免 GitHub 偶发抖动被判成失效。
    """
    ctx = ssl.create_default_context()
    code, size, err, net_err = head_once(url, referer, ctx)
    tries = 1
    while net_err and tries < RETRIES:
        time.sleep(2)
        code, size, err, net_err = head_once(url, referer, ctx)
        tries += 1
    return code, size, err


def check(item):
    url = item.get("url") or ""
    if not url:
        return item, None, None, "清单未填地址"
    code, size, err = head(url, item.get("homepage") or "")
    return item, code, size, err


def main():
    with open(MANIFEST, encoding="utf-8") as f:
        data = json.load(f)

    items = data.get("items", [])
    with ThreadPoolExecutor(max_workers=4) as pool:
        results = list(pool.map(check, items))

    ok, bad, pending = [], [], []
    for item, code, size, err in results:
        name = item.get("name", item.get("id"))
        if not item.get("url"):
            pending.append((name, item.get("note", "")))
        elif code and 200 <= code < 400:
            ok.append((name, code, size))
        else:
            bad.append((name, code, err, item.get("url")))

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [f"# 链接检查 {now}", ""]
    lines += [f"- 正常 {len(ok)} 个", f"- 失效 {len(bad)} 个", f"- 待补地址 {len(pending)} 个", ""]

    if bad:
        lines += ["## 失效链接", ""]
        for name, code, err, url in bad:
            lines.append(f"- **{name}** 状态 `{code}` {err}")
            lines.append(f"  `{url}`")
        lines.append("")

    if pending:
        lines += ["## 还没填地址", ""]
        for name, note in pending:
            lines.append(f"- **{name}** {note}")
        lines.append("")

    if ok:
        lines += ["## 正常", ""]
        for name, code, size in ok:
            lines.append(f"- {name} OK {code} {str(size) + ' MB' if size else ''}")

    report = "\n".join(lines) + "\n"
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write(report)

    print(report)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
