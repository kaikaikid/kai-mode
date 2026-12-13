#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把独立页面接入统一外壳
=========================
用途：把尚未接壳的独立 HTML 页（引擎内部工具页、看板页等）机械地接进
build_ui 的统一外壳（顶栏 + 侧栏 + 翻页 + 主题），原有样式与脚本保持不动。

用法：
    python scripts/adopt_shell.py --list                 # 列出待接壳页面
    python scripts/adopt_shell.py <相对路径> [<相对路径>...]
    python scripts/adopt_shell.py --all                  # 接壳 build_ui.SCAN 中全部未接壳页
    python scripts/adopt_shell.py --restore <相对路径>    # 从备份还原

规则：
  1. 首次改造前把原文件备份为 <name>.preshell.html，已有备份不覆盖。
  2. <head> 里原有的 <style> 全部保留（排在令牌层之后）；本地 <link rel=stylesheet>
     内联为 <style>；外部 CDN 链接原样保留。
  3. <body> 内容整体搬进外壳；原有 <script> 全部挪到 tail，顺序不变。
  4. 页面加 <meta name="kai-base">，kai-ui.js 据此把注册表路径换算成本页相对路径。
  5. 幂等：已含 data-kai-shell 的页面直接跳过。
"""

from __future__ import annotations

import argparse
import io
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_ui  # noqa: E402

ROOT = os.path.dirname(HERE)

# 页面 → 外壳高亮 id（不在注册表里的页面留空，侧栏不高亮但仍渲染）
ACTIVE = {
    "manual/index.html": "what",
    "kai-mode-manual.html": "manual",
    "boards/kai-mode/index.html": "board",
    "engine/memory/hindsight/ui/index.html": "console",
    "engine/memory/hindsight/console_artifact.html": "console",
    "manual/assets/full-map.html": "skills",
}

TITLES = {
    "boards/kai-mode/index.html": "kai-mode · 任务看板",
    "engine/memory/hindsight/ui/index.html": "kai-mode · 记忆审查台",
    "engine/memory/hindsight/console_artifact.html": "kai-mode · 记忆控制台",
    "manual/assets/full-map.html": "kai-mode · 框架结构全图",
}


def _read(path: str) -> str:
    return io.open(path, encoding="utf-8", errors="replace").read()


def base_prefix(rel: str) -> str:
    depth = rel.count("/")
    return "../" * depth if depth else ""


def is_local(href: str) -> bool:
    return bool(href) and not re.match(r"^(https?:|//|data:|#|mailto:|javascript:)", href.strip(), re.I)


def split_doc(text: str):
    head = re.search(r"<head[^>]*>(.*?)</head>", text, re.S | re.I)
    body = re.search(r"<body[^>]*>(.*?)</body>", text, re.S | re.I)
    if body is None:
        body = re.search(r"<body[^>]*>(.*)$", text, re.S | re.I)
    return (head.group(1) if head else ""), (body.group(1) if body else text)


def inline_local_css(head_html: str, page_rel: str) -> str:
    page_dir = os.path.join(ROOT, os.path.dirname(page_rel))

    def repl(m):
        tag, href = m.group(0), m.group(1)
        if not is_local(href):
            return tag
        target = os.path.normpath(os.path.join(page_dir, href.split("?")[0]))
        if not os.path.exists(target):
            return tag
        return "<style>/* inlined: %s */\n%s\n</style>" % (href, _read(target))

    return re.sub(r'<link[^>]*rel=["\']?stylesheet["\']?[^>]*href=["\']([^"\']+)["\'][^>]*>',
                  repl, head_html, flags=re.I)


def collect_head_extras(head_html: str, page_rel: str) -> str:
    """保留原有 <style>，内联本地样式表，丢弃原有的 meta/title/link 图标。"""
    styles = re.findall(r"<style[^>]*>.*?</style>", head_html, re.S | re.I)
    css_links = re.findall(r'<link[^>]*rel=["\']?stylesheet["\']?[^>]*>', head_html, re.I)
    external = [tag for tag in css_links
                if not is_local((re.search(r'href=["\']([^"\']+)["\']', tag) or [None, ""])[1])]
    inlined = inline_local_css("".join(css_links), page_rel)
    inlined = re.sub(r"<link[^>]*>", "", inlined, flags=re.I)
    parts = [inlined] + styles + external
    body = "\n".join(p for p in parts if p and p.strip())
    return body


def split_scripts(body_html: str):
    scripts = re.findall(r"<script\b[^>]*>.*?</script>", body_html, re.S | re.I)
    rest = re.sub(r"<script\b[^>]*>.*?</script>", "", body_html, flags=re.S | re.I)
    return rest.strip(), "\n".join(scripts).strip()


def strip_old_chrome(inner: str) -> str:
    """去掉旧壳的页面级页眉/页脚/自建顶栏，避免与新外壳重复。"""
    inner = re.sub(r'<header[^>]*class=["\'][^"\']*(topbar|kentry|kai-top)[^"\']*["\'][^>]*>.*?</header>',
                   "", inner, flags=re.S | re.I)
    inner = re.sub(r'<a[^>]*class=["\'][^"\']*(to-top|back-top)[^"\']*["\'][^>]*>.*?</a>',
                   "", inner, flags=re.S | re.I)
    return inner.strip()


def adopt(rel: str, dry: bool = False) -> str:
    path = os.path.join(ROOT, rel)
    text = _read(path)
    if "data-kai-shell" in text:
        return "skip（已接壳）"
    head_html, body_html = split_doc(text)
    inner, scripts = split_scripts(body_html)
    inner = strip_old_chrome(inner)
    if not inner.strip():
        return "skip（正文为空）"

    extras = collect_head_extras(head_html, rel)
    head_extra = '<meta name="kai-base" content="%s">\n%s' % (base_prefix(rel), extras)
    title = TITLES.get(rel) or "kai-mode"
    if rel not in TITLES:
        m = re.search(r"<title>(.*?)</title>", head_html, re.S | re.I)
        if m:
            title = m.group(1).strip()
    active = ACTIVE.get(rel, "")
    tail = ""
    if re.search(r'<script[^>]*src=["\'][^"\']*kai-ui\.js', scripts, re.I):
        scripts = re.sub(r'<script[^>]*src=["\'][^"\']*kai-ui\.js[^"\']*["\'][^>]*>\s*</script>', "", scripts, flags=re.I)
    if scripts.strip():
        tail = scripts

    doc = build_ui.document(title, active, inner, head_extra=head_extra, tail=tail)
    if dry:
        return "dry：新页 %d 字符（原 %d）" % (len(doc), len(text))

    # 备份写到仓库外：仓库内留 *.preshell.html 会被 doctor 的退役词/命名项扫到
    backup_dir = os.path.join(tempfile.gettempdir(), "kai-preshell")
    os.makedirs(backup_dir, exist_ok=True)
    backup = os.path.join(backup_dir, rel.replace("/", "_") + ".preshell.html")
    if not os.path.exists(backup):
        io.open(backup, "w", encoding="utf-8", newline="\n").write(text)
    io.open(path, "w", encoding="utf-8", newline="\n").write(doc)
    return "done：%d → %d 字符，备份 %s" % (len(text), len(doc), backup)


def pending() -> list[str]:
    out = []
    for rel in build_ui.SCAN:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        if "data-kai-shell" in _read(path):
            continue
        out.append(rel)
    return out


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="把独立页面接入统一外壳")
    ap.add_argument("pages", nargs="*", help="相对仓库根的页面路径")
    ap.add_argument("--all", action="store_true", help="接壳 SCAN 中全部未接壳页面")
    ap.add_argument("--list", action="store_true", help="列出未接壳页面")
    ap.add_argument("--dry", action="store_true", help="只试算不写盘")
    ap.add_argument("--restore", action="store_true", help="从 .preshell.html 备份还原")
    args = ap.parse_args(argv)

    if args.list:
        for rel in pending():
            print("  " + rel)
        print("共 %d 页未接壳" % len(pending()))
        return 0

    targets = args.pages or (pending() if args.all else [])
    if not targets:
        print("没有指定页面；用 --list 查看未接壳页面")
        return 2

    if args.restore:
        for rel in targets:
            path = os.path.join(ROOT, rel)
            backup = os.path.join(tempfile.gettempdir(), "kai-preshell",
                                  rel.replace("/", "_") + ".preshell.html")
            if os.path.exists(backup):
                io.open(path, "w", encoding="utf-8", newline="\n").write(_read(backup))
                print("  还原 %s" % rel)
        return 0

    for rel in targets:
        print("  %-52s %s" % (rel, adopt(rel, dry=args.dry)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
