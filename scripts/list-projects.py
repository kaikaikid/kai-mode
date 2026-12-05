#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
项目清单一键读取
================
用法：
    python scripts/list-projects.py                 # 列出全部项目（表格）
    python scripts/list-projects.py --area tools    # 只看 tools/
    python scripts/list-projects.py --status 在用    # 只看某状态
    python scripts/list-projects.py --md            # Markdown 表格
    python scripts/list-projects.py --tsv           # 制表符分隔，便于管道

口径：**唯一数据源是 `docs/projects-index.md`**，本脚本只解析该页 `tools/` 与 `workspaces/`
两张主表，不内置任何项目数据、也不落第二份清单。新增或改名一个项目只改那一页，这里不用动。

退出码：正常 0；索引件缺失或两张主表都解析不出来 1（宁可报错，不静默给空表）。
"""

from __future__ import annotations

import argparse
import os
import sys
import unicodedata

try:  # Windows 控制台下中文输出
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

INDEX_REL = os.path.join("docs", "projects-index.md")
AREAS = ("tools/", "workspaces/")
COLS = ("名称", "相对路径", "是否 git 仓", "状态", "用途")


def _width(text: str) -> int:
    """终端显示宽度：全角按 2 计。"""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in text)


def parse_index(path: str) -> list:
    rows = []
    area = None
    header_seen = False
    with open(path, encoding="utf-8") as f:
        for raw in f:
            line = raw.rstrip()
            if line.startswith("## "):
                head = line[3:].strip()
                area = head if head in AREAS else None
                header_seen = False
                continue
            if area is None or not line.startswith("|"):
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if all(set(c) <= set("-: ") for c in cells):  # 分隔行
                continue
            if not header_seen:  # 表头行
                header_seen = True
                continue
            if len(cells) < 6:
                continue
            rows.append({
                "area": area.rstrip("/"),
                "name": cells[0],
                "path": cells[1],
                "git": cells[2],
                "purpose": cells[3],
                "issue": cells[4],
                "status": cells[5],
            })
    return rows


def render_table(rows: list) -> str:
    data = [(r["name"], r["path"], r["git"], r["status"], r["purpose"]) for r in rows]
    widths = [max(_width(c) for c in col) for col in zip(COLS, *data)]
    out = []
    for cells in (COLS, *data):
        parts = [c + " " * (w - _width(c)) for c, w in zip(cells, widths)]
        out.append("  ".join(parts).rstrip())
    out.append("")
    out.append(f"共 {len(rows)} 项 ｜ 数据源 {INDEX_REL}")
    return "\n".join(out)


def render_md(rows: list) -> str:
    out = ["| " + " | ".join(COLS) + " |", "| " + " | ".join("---" for _ in COLS) + " |"]
    for r in rows:
        out.append(f"| {r['name']} | {r['path']} | {r['git']} | {r['status']} | {r['purpose']} |")
    out.append("")
    out.append(f"共 {len(rows)} 项 ｜ 数据源 {INDEX_REL}")
    return "\n".join(out)


def render_tsv(rows: list) -> str:
    out = ["\t".join(COLS)]
    for r in rows:
        out.append("\t".join((r["name"], r["path"], r["git"], r["status"], r["purpose"])))
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="按 docs/projects-index.md 列出全部项目及用途")
    ap.add_argument("--root", default=None, help="仓根（默认＝脚本上溯一级）")
    ap.add_argument("--area", default=None, help="只看某一区：tools / workspaces")
    ap.add_argument("--status", default=None, help="只看某状态，如 在用 / 工具目录 / 空壳")
    ap.add_argument("--md", action="store_true", help="输出 Markdown 表格")
    ap.add_argument("--tsv", action="store_true", help="输出制表符分隔")
    a = ap.parse_args()

    root = os.path.abspath(a.root) if a.root else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    index_path = os.path.join(root, INDEX_REL)
    if not os.path.isfile(index_path):
        print(f"缺少项目索引：{index_path}")
        return 1

    rows = parse_index(index_path)
    if not rows:
        print(f"索引里没有解析出主表：{index_path}（检查表头是否为「{' | '.join(COLS)}」）")
        return 1

    if a.area:
        want = a.area.strip().rstrip("/")
        rows = [r for r in rows if r["area"] == want]
    if a.status:
        want = a.status.strip()
        rows = [r for r in rows if r["status"] == want]
    if not rows:
        print("没有匹配的项目（过滤条件过窄）")
        return 0

    if a.tsv:
        print(render_tsv(rows))
    elif a.md:
        print(render_md(rows))
    else:
        print(render_table(rows))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
