#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""DEPRECATED（2026-12-13 退役）——SPA 手册已下线，本脚本仅留档。

1. 手册九页已各自接入统一外壳（scripts/build_manual.py 生成），是唯一入口；
2. 本脚本靠 re.search(r"<main[^>]*>(.*?)</main>") 取正文，新骨架（data-kai-shell + kai-main-body）不含 <main>，跑即 SystemExit，重建链已断；
3. ui/dist/app/index.html 与 ui/dist/app/assets/full-map.html 已删除（内容 100% 派生自 manual/*.html）；
4. ui/app/（React 源 + src/pages/*.html 片段 + src/page.css）、vite.config.mjs、package.json、package-lock.json 已一并删除，下方 UI_APP/OUT_PAGES/OUT_CSS 常量仅作历史留档，指向的目录已不存在。

改手册请走：改 manual/_legacy/*.html → python scripts/build_manual.py。
恢复 SPA：git revert 对应提交，并修好正文提取正则适配新骨架。

——以下为原始说明（历史留档）——
"""
from __future__ import annotations

# 弃用守护：禁止无意识重建（要重建先去掉本段）
if __name__ == "__main__":
    raise SystemExit("[弃用] SPA 手册已下线：改正文请跑 python scripts/build_manual.py")

import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MANUAL = os.path.join(ROOT, "manual")
UI_APP = os.path.join(ROOT, "ui", "app")
OUT_PAGES = os.path.join(UI_APP, "src", "pages")
OUT_CSS = os.path.join(UI_APP, "src", "page.css")
PAGES_JSON = os.path.join(ROOT, "ui", "pages.json")

# 外壳选择器：命中即丢（这些由 React 外壳 + kai-ui.js 负责，搬过来只会打架）
SHELL_MARKERS = (
    ".side", ".shell", ".pager", ".brand", ".nav-group", ".nav-ttl", ".nav-list",
    ".theme-btn", ".menu-btn", ".role-badge", ".crumbs", ".entry-links", ".to-top",
    ".page-toc", ".page-foot",
)
# 基础选择器：命中即丢（基础排版与配色由 manual/assets/manual.css + ui/tokens.css 统一负责）
BASE_SELECTORS = {":root", "*", "html", "body"}


def read(path: str) -> str:
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)


def nav_map() -> dict[str, str]:
    """file 基底名 → nav id，路由改写用。"""
    data = json.loads(read(PAGES_JSON))
    out: dict[str, str] = {}
    for group in data.get("nav", []):
        for item in group.get("items", []):
            f = str(item.get("file", ""))
            if f.endswith(".html") and "/" not in f:
                out[f] = str(item.get("id"))
    return out


def rewrite_links(html: str, base_to_id: dict[str, str]) -> str:
    def sub(m: re.Match) -> str:
        target = m.group(1)
        pid = base_to_id.get(target)
        if pid is None:
            return m.group(0)
        return 'href="#/' + ("" if pid == "what" else pid) + '"'

    return re.sub(r'href="([A-Za-z0-9_-]+\.html)"', sub, html)


def extract_body(html: str, base_to_id: dict[str, str]) -> tuple[str, int]:
    m = re.search(r"<main[^>]*>(.*?)</main>", html, re.S)
    if not m:
        raise SystemExit("[红] 找不到 <main class=\"page\">，页面骨架被改动过")
    body = m.group(1)
    # 翻页块由 kai-pager 注释标记包住，连注释一起剔除
    pager, n = re.subn(
        r"<!--\s*kai-pager:start\s*-->.*?<!--\s*kai-pager:end\s*-->\s*",
        "",
        body,
        flags=re.S,
    )
    if n == 0:  # 老页可能没有注释标记，退回到按 nav 剔除
        pager, n = re.subn(r'<nav class="pager".*?</nav>\s*', "", body, flags=re.S)
    if 'class="pager"' in pager:
        raise SystemExit("[红] pager 剔除后仍残留翻页块，检查嵌套")
    body = rewrite_links(pager, base_to_id)
    return body.strip() + "\n", n


def split_css_rules(css: str) -> list[tuple[str, str]]:
    """粗解析：返回 [(选择器, 声明块)]，丢掉注释。"""
    no_comment = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [(s.strip(), d.strip()) for s, d in re.findall(r"([^{}]+)\{([^{}]*)\}", no_comment)]


def build_page_css() -> tuple[str, int, int]:
    css = read(os.path.join(MANUAL, "assets", "manual.css"))
    rules = split_css_rules(css)
    alias = None
    kept: list[tuple[str, str]] = []
    dropped_shell = dropped_base = 0
    for selector, decl in rules:
        sel = " ".join(selector.split())
        if sel == ":root":
            alias = decl
            continue
        if sel in BASE_SELECTORS:
            dropped_base += 1
            continue
        if any(marker in sel for marker in SHELL_MARKERS):
            dropped_shell += 1
            continue
        kept.append((sel, decl))
    if alias is None:
        raise SystemExit("[红] manual.css 里找不到 :root 别名层")

    out = [
        "/* kai-mode SPA 正文样式（由 scripts/build_manual_spa.py 从 manual/assets/manual.css 抽取）",
        " * 只含 [别名层 + 正文类]，外壳类与 html/body 基础规则已剔除；本文件零字面色值。",
        " * 改样式请改 manual/assets/manual.css 后重跑本脚本，不要手改这里。",
        " */",
        "",
        ":root {",
        *["  " + ln.strip() + ";" for ln in alias.split(";") if ln.strip()],
        "}",
        "",
    ]
    for sel, decl in kept:
        lines = [ln.strip() for ln in decl.split(";") if ln.strip()]
        out.append(sel + " {")
        out.extend("  " + ln + ";" for ln in lines)
        out.append("}")
        out.append("")
    write(OUT_CSS, "\n".join(out))
    return OUT_CSS, len(kept), dropped_shell + dropped_base


def main() -> int:
    base_to_id = nav_map()
    if not base_to_id:
        raise SystemExit("[红] ui/pages.json 的 nav 没有可用的本地页")
    total = 0
    for name in sorted(os.listdir(MANUAL)):
        if not name.endswith(".html"):
            continue
        src = os.path.join(MANUAL, name)
        stem = name[:-5]
        body, n = extract_body(read(src), base_to_id)
        write(os.path.join(OUT_PAGES, name), body)
        total += 1
        print("  片段 %-16s pager剔除 %d 处" % (name, n))
    css_path, kept, dropped = build_page_css()
    print("片段合计 %d 份 → %s" % (total, os.path.relpath(OUT_PAGES, ROOT)))
    print("正文样式 %d 条（丢弃外壳/基础 %d 条）→ %s" % (kept, dropped, os.path.relpath(css_path, ROOT)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
