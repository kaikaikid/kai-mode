#!/usr/bin/env python3
"""给 manual/ 下的手写手册页补统一的「上一篇 / 下一篇」翻页条。

用法：
    python scripts/apply_manual_pager.py           # 写入
    python scripts/apply_manual_pager.py --check   # 只报告哪些页缺翻页条，不改文件

做的事：
1. 从 manual/assets/manual.js 的 NAV 解析出手册页的阅读顺序（单一真源，不另维护一份清单）；
2. 在每个页面的 <footer class="page-foot"> 之前插入 <nav class="pager">，
   用 <!-- kai-pager:start --> / <!-- kai-pager:end --> 包裹；
3. 已经存在的同名包裹块整块替换，重复运行结果一致（幂等）。

边界：只动翻页条，不改正文、不改其它标记；不联网、不装依赖。
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
MANUAL = REPO / "manual"
JS = MANUAL / "assets" / "manual.js"

START = "<!-- kai-pager:start -->"
END = "<!-- kai-pager:end -->"

# manual.js 里 NAV 的条目形如 ["index.html", "这是什么"]，取本地页、按出现顺序
NAV_ITEM = re.compile(r'\[\s*"([A-Za-z0-9_.-]+\.html)"\s*,\s*"([^"]+)"\s*\]')


def read_order() -> list[tuple[str, str]]:
    """返回 [(文件名, 标题), ...]，顺序即手册阅读顺序。"""
    if not JS.exists():
        raise SystemExit(f"[红] 找不到 {JS}，无法确定阅读顺序")
    text = JS.read_text(encoding="utf-8")
    seen: list[tuple[str, str]] = []
    for name, label in NAV_ITEM.findall(text):
        if (MANUAL / name).exists() and all(n != name for n, _ in seen):
            seen.append((name, label))
    if len(seen) < 2:
        raise SystemExit("[红] 从 manual.js 的 NAV 只解析到不足两页，检查 NAV 格式是否被改动")
    return seen


def pager_html(order: list[tuple[str, str]], current: str) -> str:
    idx = next((i for i, (n, _) in enumerate(order) if n == current), -1)
    if idx < 0:
        return ""
    prev_item = order[idx - 1] if idx > 0 else None
    next_item = order[idx + 1] if idx + 1 < len(order) else None
    parts = ['<nav class="pager" aria-label="上一篇与下一篇">']
    if prev_item:
        parts.append(
            f'<a class="prev" href="{prev_item[0]}"><span class="dir">上一篇</span>'
            f"{prev_item[1]}</a>"
        )
    else:
        parts.append('<span class="prev"></span>')
    if next_item:
        parts.append(
            f'<a class="next" href="{next_item[0]}"><span class="dir">下一篇</span>'
            f"{next_item[1]}</a>"
        )
    else:
        parts.append('<a class="next" href="index.html"><span class="dir">读完了</span>回第一页</a>')
    parts.append("</nav>")
    return START + "\n    " + "\n    ".join(parts) + "\n    " + END


def update(page: Path, block: str) -> bool:
    """返回是否改动了文件。"""
    text = page.read_text(encoding="utf-8")
    wrapped = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if wrapped.search(text):
        new = wrapped.sub(lambda _m: block, text, count=1)
    else:
        footer = '<footer class="page-foot">'
        if footer not in text:
            print(f"[跳过] {page.name}：没有 page-foot 页脚，不动")
            return False
        new = text.replace(footer, block + "\n\n    " + footer, 1)
    if new == text:
        return False
    page.write_text(new, encoding="utf-8")
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="只检查，不改文件")
    args = ap.parse_args()

    order = read_order()
    print("阅读顺序：" + " → ".join(n for n, _ in order))

    missing, changed = [], []
    for name, _label in order:
        page = MANUAL / name
        block = pager_html(order, name)
        if not block:
            continue
        has = START in page.read_text(encoding="utf-8")
        if args.check:
            if not has:
                missing.append(name)
            continue
        if update(page, block):
            changed.append(name)

    if args.check:
        if missing:
            print("[红] 缺翻页条：" + "、".join(missing))
            return 1
        print("[绿] 全部页面都有翻页条")
        return 0

    print(f"[绿] 更新 {len(changed)} 页" + ("：" + "、".join(changed) if changed else "（无变化）"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
