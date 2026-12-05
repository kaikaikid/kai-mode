#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ADR 索引生成器
==============
用法：
    python scripts/gen-adr-index.py            # 生成 / 刷新 docs/adr/README.md
    python scripts/gen-adr-index.py --check    # 只校验索引与目录一致（不一致 rc=1，不写盘）

背景：`docs/adr/` 累积 50+ 份 ADR 却没有索引，只能靠文件名找（ADR-0049 未完成事项）。
本脚本以文件名与正文为准生成索引，单一真相仍是各 ADR 正文，索引只是派生视图，禁止手改成第二个真相。

口径：
- 编号＝文件名前 4 位数字；标题＝正文首个一级标题；状态＝`## Status` 段内首个命中的状态词。
- 状态归一：accepted / proposed / superseded / deprecated / unknown（都不命中即 unknown，不猜）。
- 排序＝编号升序。表内链接用相对路径，人读可直接点开。
"""

from __future__ import annotations

import argparse
import os
import re
import sys

try:  # Windows 控制台下中文输出
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ADR_NAME_RE = re.compile(r"^(\d{4})-(.+)\.md$")
STATUS_WORDS = (
    ("accepted", "accepted"),
    ("已定稿", "accepted"),
    ("定稿", "accepted"),
    ("proposed", "proposed"),
    ("草案", "proposed"),
    ("superseded", "superseded"),
    ("已被取代", "superseded"),
    ("deprecated", "deprecated"),
    ("已废弃", "deprecated"),
    ("retired", "retired"),
    ("已退役", "retired"),
    ("退役", "retired"),
)
INDEX_NAME = "README.md"


def _status_of(text: str) -> str:
    """取 Status 段内首个状态词；没有该段则全文退一步找，仍找不到记 unknown。"""
    seg = text
    m = re.search(r"^##\s+Status\s*$(.*?)(?=^##\s)", text, re.M | re.S)
    if m:
        seg = m.group(1)
    low = seg.lower()
    best = None
    for word, norm in STATUS_WORDS:
        idx = low.find(word.lower())
        if idx >= 0 and (best is None or idx < best[0]):
            best = (idx, norm)
    return best[1] if best else "unknown"


def _title_of(text: str, fallback: str) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def collect(adr_dir: str) -> list:
    rows = []
    for name in sorted(os.listdir(adr_dir)):
        if name == INDEX_NAME:
            continue
        m = ADR_NAME_RE.match(name)
        if not m:
            continue
        path = os.path.join(adr_dir, name)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        rows.append({
            "num": m.group(1),
            "file": name,
            "slug": m.group(2),
            "title": _title_of(text, m.group(2)),
            "status": _status_of(text),
        })
    rows.sort(key=lambda r: r["num"])
    return rows


def render(rows: list) -> str:
    counts = {}
    for r in rows:
        counts[r["status"]] = counts.get(r["status"], 0) + 1
    order = ["accepted", "proposed", "superseded", "deprecated", "retired", "unknown"]
    tally = " ｜ ".join(f"{k} {counts[k]}" for k in order if counts.get(k))
    out = [
        "# ADR 索引",
        "",
        "> 本文件由 `python scripts/gen-adr-index.py` 生成，**不要手改**——单一真相是各 ADR 正文，",
        "> 索引只是派生视图。改完 ADR 的 Status 或新增 ADR 后跑一次生成器，`--check` 不一致即 rc=1。",
        "",
        f"共 {len(rows)} 份 ｜ {tally}",
        "",
        "| 编号 | 标题 | 状态 | 文件 |",
        "| --- | --- | --- | --- |",
    ]
    for r in rows:
        out.append(f"| {r['num']} | {r['title']} | {r['status']} | [{r['file']}]({r['file']}) |")
    out.append("")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="生成 docs/adr/README.md 索引")
    ap.add_argument("--root", default=None, help="仓根（默认＝脚本上溯一级）")
    ap.add_argument("--check", action="store_true", help="只校验，不写盘")
    a = ap.parse_args()
    root = os.path.abspath(a.root) if a.root else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    adr_dir = os.path.join(root, "docs", "adr")
    if not os.path.isdir(adr_dir):
        print(f"没有 ADR 目录：{adr_dir}")
        return 1
    rows = collect(adr_dir)
    body = render(rows)
    index_path = os.path.join(adr_dir, INDEX_NAME)
    exists = os.path.isfile(index_path)
    current = open(index_path, encoding="utf-8").read() if exists else ""
    if a.check:
        if current != body:
            print(f"索引过期：{index_path}（跑一次生成器刷新）")
            return 1
        print(f"索引与目录一致：{len(rows)} 份 ADR")
        return 0
    if current == body:
        print(f"索引已是最新：{len(rows)} 份 ADR")
        return 0
    with open(index_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(body)
    print(f"已写入 {index_path}：{len(rows)} 份 ADR")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
