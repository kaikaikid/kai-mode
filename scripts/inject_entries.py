#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给 kai-mode 的四张页面补齐统一入口，修「有去无回」。

四张页面各在各的地址上，之前只有结构快照带四入口：从结构页点「排障」过去，
排障页里没有回程，只能改地址或按浏览器后退。本脚本统一注入入口块。

用法（页面的 html 从哪来决定用哪个模式）：
    # 侧栏型页面（手册 index.html、排障页）——在 aside 的 .side-foot 前插入入口块
    python scripts/inject_entries.py --in manual/index.html --current manual --write-inline
    python scripts/inject_entries.py --in temp/troubleshoot_raw.html --current troubleshoot --out temp/troubleshoot_entries.html

    # 顶条型页面（记忆控制台，没有 aside）——在 <body> 后插入横条
    python scripts/inject_entries.py --in temp/console_raw.html --current console --topbar --out temp/console_entries.html

选项：
    --current   本页身份，manual | structure | troubleshoot | console
    --write-inline  直接改写 --in 指向的文件（先在同目录留 .bak-entries）
"""
from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(_HERE)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import build_ui  # noqa: E402  令牌变量层（scripts/build_ui.py）

MANUAL_URL = "file:///D:/kaikaikid/tools/kai-mode/manual/index.html"
STRUCTURE_URL = "http://127.0.0.1:3425/a/i5fidc6ilfpvj4ril6q6ogd4wm/#page-structure"
TROUBLESHOOT_URL = "http://127.0.0.1:3425/a/fzy2gg4mvdy3nft5fik7waudzm/"
CONSOLE_URL = "http://127.0.0.1:3425/a/rd5u47nokqchzmnfj2xgxbw7v4/"

_URL = {
    "manual": MANUAL_URL,
    "structure": STRUCTURE_URL,
    "troubleshoot": TROUBLESHOOT_URL,
    "console": CONSOLE_URL,
}


def _load_entries():
    """四入口的唯一来源是 ui/pages.json，本脚本不再手写顺序与名字。"""
    path = os.path.join(ROOT, "ui", "pages.json")
    if not os.path.exists(path):
        raise SystemExit("inject_entries: 缺少 ui/pages.json（四入口唯一来源）")
    data = json.load(io.open(path, encoding="utf-8"))
    rows = []
    for ent in data.get("entries") or []:
        eid = ent.get("id", "")
        href = ent.get("href", "")
        url = _URL.get(eid) or ("file:///" + os.path.join(ROOT, href.replace("/", os.sep)).replace("\\", "/"))
        rows.append((eid, ent.get("label", eid), url))
    return rows


ENTRIES = _load_entries()

_TOKENS_CACHE = []


def tokens_css() -> str:
    """目标页没有全站样式表，注入时自带一份令牌变量，保证 var() 有值。"""
    if not _TOKENS_CACHE:
        _TOKENS_CACHE.append(build_ui.inline_tokens())
    return _TOKENS_CACHE[0]

MARK = "kai-entries"  # 幂等标记：已经在的不重复插

SIDE_CSS = (
    "<style>/* 四入口导航：由 scripts/inject_entries.py 注入，勿手改 */\n"
    ".kai-entries{border:1px solid var(--line);border-radius:10px;"
    "padding:8px 8px 6px;margin:0 0 12px;background:var(--soft)}\n"
    ".kai-entries .kt{font-size:11px;letter-spacing:.06em;text-transform:uppercase;"
    "opacity:.55;padding:2px 6px 6px;color:var(--ink-55)}\n"
    ".kai-entries a{display:block;font-size:13px;line-height:1.9;padding:1px 8px;"
    "border-radius:7px;text-decoration:none;color:inherit;opacity:.8}\n"
    ".kai-entries a:hover{background:var(--card);opacity:1}\n"
    ".kai-entries a.on{opacity:1;font-weight:650;"
    "background:color-mix(in srgb, var(--ochre) 14%, transparent);"
    "box-shadow:inset 2px 0 0 var(--ochre)}\n"
    "</style>\n"
)

TOP_CSS = (
    "<style>/* 四入口横条：由 scripts/inject_entries.py 注入，勿手改 */\n"
    ".kai-entries-top{position:sticky;top:0;z-index:60;display:flex;flex-wrap:wrap;"
    "align-items:center;gap:6px;padding:7px 14px;margin:0 0 14px;"
    "background:color-mix(in srgb, var(--paper) 94%, transparent);backdrop-filter:blur(8px);"
    "border-bottom:1px solid var(--line);"
    "font:13px/1.5 -apple-system,'Segoe UI','Microsoft YaHei',sans-serif}\n"
    ".kai-entries-top .kb{font-weight:650;margin-right:6px;color:var(--ochre);text-decoration:none}\n"
    ".kai-entries-top a{color:inherit;text-decoration:none;padding:3px 10px;border-radius:999px;"
    "border:1px solid var(--line);opacity:.85}\n"
    ".kai-entries-top a:hover{opacity:1;border-color:var(--ochre);color:var(--ochre)}\n"
    ".kai-entries-top a.on{background:var(--ochre);border-color:var(--ochre);"
    "color:var(--paper);opacity:1}\n"
    "</style>\n"
)


def side_block(current: str) -> str:
    rows = []
    for key, label, url in ENTRIES:
        cls = ' class="on" aria-current="page"' if key == current else ""
        rows.append(f'<a href="{url}"{cls}>{label}</a>')
    return (
        tokens_css()
        + SIDE_CSS
        + f'<div class="{MARK}" role="navigation" aria-label="kai-mode 四个入口">'
        + '<div class="kt">kai-mode 入口</div>'
        + "".join(rows)
        + "</div>\n"
    )


def top_block(current: str) -> str:
    rows = []
    for key, label, url in ENTRIES:
        cls = ' class="on" aria-current="page"' if key == current else ""
        rows.append(f'<a href="{url}"{cls}>{label}</a>')
    return (
        tokens_css()
        + TOP_CSS
        + f'<div class="{MARK}-top" role="navigation" aria-label="kai-mode 四个入口">'
        + f'<a class="kb" href="{MANUAL_URL}">kai-mode</a>'
        + "".join(rows)
        + "</div>\n"
    )


def inject(html: str, current: str, topbar: bool) -> tuple[str, str]:
    if MARK in html:
        return html, "skip: 已含入口块"
    if topbar:
        i = html.lower().find("<body")
        if i < 0:
            return html, "fail: 找不到 <body>"
        j = html.find(">", i) + 1
        return html[:j] + "\n" + top_block(current) + html[j:], "ok: body 后插入横条"
    anchor = '<div class="side-foot">'
    k = html.find(anchor)
    if k < 0:
        return html, "fail: 找不到 side-foot 锚点"
    return html[:k] + side_block(current) + html[k:], "ok: 侧栏插入入口块"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="kai-mode 四入口注入")
    ap.add_argument("--in", dest="src", required=True)
    ap.add_argument("--out", default="", help="输出文件；与 --write-inline 二选一")
    ap.add_argument("--current", required=True, choices=[k for k, _, _ in ENTRIES])
    ap.add_argument("--topbar", action="store_true", help="用顶条样式（页面没有 aside 时）")
    ap.add_argument("--write-inline", action="store_true", help="直接改写源文件（留 .bak-entries）")
    a = ap.parse_args(argv)

    src = os.path.abspath(a.src)
    html = io.open(src, encoding="utf-8").read()
    out, msg = inject(html, a.current, a.topbar)
    print("[inject] %s -> %s" % (os.path.basename(src), msg))
    if msg.startswith("fail"):
        return 2
    if msg.startswith("skip"):
        return 0
    if a.write_inline:
        shutil.copy2(src, src + ".bak-entries")
        io.open(src, "w", encoding="utf-8", newline="\n").write(out)
        print("[inject] 已写回 %s（备份 %s.bak-entries）" % (src, os.path.basename(src)))
    else:
        dst = os.path.abspath(a.out or (src + ".entries.html"))
        io.open(dst, "w", encoding="utf-8", newline="\n").write(out)
        print("[inject] 已写出 %s" % dst)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
