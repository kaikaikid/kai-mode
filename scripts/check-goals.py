# -*- coding: utf-8 -*-
"""长期目标本门：docs/governance/goals.md 七项判据（只读，不写盘）。

判据：
- goals-exists：目标本在。
- goals-status：状态词只用封闭四值 now / next / later / dropped。
- goals-id：ID 形如 G-两位数字，且全表不重复。
- goals-now-cap：now 同时最多 2 条。
- goals-fields：非 dropped 行的「验收」必填，now/next 行「下一步」必填。
- goals-adr-ref：ADR 列非空时，docs/adr/NNNN-*.md 必须真实存在（防悬空引用）。
- goals-size：正文不超过 60 行（防膨胀，对齐文本债务口径）。

用法：
    python scripts/check-goals.py [--repo <仓根>]
退出码 0 全绿，1 有红。
"""
from __future__ import annotations

import argparse
import os
import re
import sys

REL = os.path.join("docs", "governance", "goals.md")
ADR_DIR = os.path.join("docs", "adr")
STATUSES = ("now", "next", "later", "dropped")
NOW_CAP = 2
LINE_CAP = 60
ID_RE = re.compile(r"^G-\d{2}$")
ADR_RE = re.compile(r"^\d{4}$")


def _rows(text):
    """从目标表里取出数据行：首个单元格形如 G-xx 的表格行。"""
    rows = []
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip().strip("`").strip() for c in line.strip("|").split("|")]
        if cells and ID_RE.match(cells[0]):
            rows.append(cells)
    return rows


def _adr_exists(root, num):
    d = os.path.join(root, ADR_DIR)
    if not os.path.isdir(d):
        return False
    return any(n.startswith(num + "-") and n.endswith(".md") for n in os.listdir(d))


def check(root):
    results = []
    path = os.path.join(root, REL)
    if not os.path.isfile(path):
        return [("goals-exists", "fail", "缺 docs/governance/goals.md")]
    results.append(("goals-exists", "ok", "目标本在位"))

    with open(path, encoding="utf-8") as f:
        text = f.read()
    rows = _rows(text)
    if not rows:
        results.append(("goals-id", "fail", "目标表解析不出数据行（首列须为 G-两位数字）"))
        return results

    # status
    bad = [f"{r[0]}={r[2] if len(r) > 2 else '<空>'}" for r in rows
           if len(r) < 3 or r[2] not in STATUSES]
    results.append(("goals-status", "fail" if bad else "ok",
                    "；".join(bad) if bad else f"{len(rows)} 条状态词合法"))

    # id unique
    seen, dup = set(), []
    for r in rows:
        if r[0] in seen:
            dup.append(r[0])
        seen.add(r[0])
    results.append(("goals-id", "fail" if dup else "ok",
                    f"重复 ID：{'、'.join(dup)}" if dup else f"ID 唯一，{len(seen)} 条"))

    # now cap
    nows = [r[0] for r in rows if len(r) > 2 and r[2] == "now"]
    results.append(("goals-now-cap", "fail" if len(nows) > NOW_CAP else "ok",
                    f"now 有 {len(nows)} 条（上限 {NOW_CAP}）：{'、'.join(nows)}"
                    if len(nows) > NOW_CAP else f"now {len(nows)} 条，未超上限"))

    # required fields
    miss = []
    for r in rows:
        gid = r[0]
        status = r[2] if len(r) > 2 else ""
        accept = r[3] if len(r) > 3 else ""
        nxt = r[4] if len(r) > 4 else ""
        if status == "dropped":
            continue
        if not accept:
            miss.append(f"{gid} 缺验收")
        if status in ("now", "next") and not nxt:
            miss.append(f"{gid} 缺下一步")
    results.append(("goals-fields", "fail" if miss else "ok",
                    "；".join(miss) if miss else "非 dropped 行字段齐"))

    # adr refs
    dangling = []
    for r in rows:
        adr = r[5] if len(r) > 5 else ""
        if not adr or adr in ("—", "-", "无"):
            continue
        if not ADR_RE.match(adr):
            dangling.append(f"{r[0]} ADR 格式非 NNNN：{adr}")
        elif not _adr_exists(root, adr):
            dangling.append(f"{r[0]} 指向不存在的 ADR-{adr}")
    results.append(("goals-adr-ref", "fail" if dangling else "ok",
                    "；".join(dangling) if dangling else "ADR 引用全部落地"))

    # size
    n = len(text.splitlines())
    results.append(("goals-size", "fail" if n > LINE_CAP else "ok",
                    f"{n} 行" + (f"，超 {LINE_CAP} 行上限，拆或删" if n > LINE_CAP else "")))
    return results


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=None, help="仓根，默认向上找含 .git 的目录")
    args = ap.parse_args(argv)
    root = args.repo
    if not root:
        root = os.getcwd()
        while root and not os.path.isdir(os.path.join(root, ".git")):
            parent = os.path.dirname(root)
            if parent == root:
                break
            root = parent
    results = check(root)
    red = [r for r in results if r[1] != "ok"]
    for name, state, msg in results:
        print(f"[{'OK  ' if state == 'ok' else 'FAIL'}] {name}: {msg}")
    print(f"--- {len(results) - len(red)}/{len(results)} 项通过")
    return 1 if red else 0


if __name__ == "__main__":
    sys.exit(main())
