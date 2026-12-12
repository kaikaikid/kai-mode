#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""盘点仓同级 ``.kai-mode-tmp`` 下的测试槽位，产出可交给宿主删除入口的清单（ADR-0045）。

槽位由两处造出来，都按 ``<prefix>-<pid>[-<token>]`` 命名：

- 仓根 ``conftest.py`` → ``pytest-*``（pytest 的 TEMP/TMP 与 --basetemp 都钉在这里）
- ``board/skills/board/tests/_tmpdir.py`` → ``board-tests-*``

正常路径下进程退出就自清（conftest 与 _tmpdir 都带 24 小时陈旧槽位清扫）；进程被杀、
句柄占用、磁盘写满时 ``rmtree`` 会静默失败，残留槽位会越堆越多（2026-12-12 实测堆到
105 个 / 104 MB）。

本脚本只盘点、不删文件：不可恢复的物理删除不在脚本里做，删入回收站交给宿主删除入口。

用法::

    python scripts/clean-tmp.py              # 列槽位清单与体量
    python scripts/clean-tmp.py --json       # 机器可读（便于批量喂给删除入口）
    python scripts/clean-tmp.py --older-than 24   # 只看 24 小时前的
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TMP_ROOT = os.path.join(os.path.dirname(REPO_ROOT), ".kai-mode-tmp")

# 只认这两类槽位；TMP_ROOT 下可能还有别的东西（历史手工探测残留），一律不列。
SLOT_PREFIXES = ("pytest-", "board-tests-")


def _size(path: str) -> int:
    total = 0
    for dp, _dn, fn in os.walk(path, onerror=lambda exc: None):
        for f in fn:
            try:
                total += os.path.getsize(os.path.join(dp, f))
            except OSError:
                pass
    return total


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="盘点 .kai-mode-tmp 下的测试槽位")
    ap.add_argument("--root", default=None,
                    help="仓根（默认＝本脚本上溯一级）；槽位目录取 <仓根上级>/.kai-mode-tmp")
    ap.add_argument("--older-than", type=float, default=0.0, metavar="HOURS",
                    help="只看 mtime 早于 N 小时的槽位（默认 0＝全部）")
    ap.add_argument("--json", action="store_true", help="机器可读输出")
    a = ap.parse_args(argv)

    root = os.path.abspath(a.root) if a.root else REPO_ROOT
    tmp_root = TMP_ROOT if a.root is None else os.path.join(os.path.dirname(root), ".kai-mode-tmp")
    if not os.path.isdir(tmp_root):
        print(f"没有槽位目录：{tmp_root}", file=sys.stderr if a.json else sys.stdout)
        return 0

    now, cutoff = time.time(), a.older_than * 3600.0
    slots = []
    for name in sorted(os.listdir(tmp_root)):
        if not name.startswith(SLOT_PREFIXES):
            continue
        path = os.path.join(tmp_root, name)
        if not os.path.isdir(path):
            continue
        try:
            age = now - os.path.getmtime(path)
        except OSError:
            continue
        if age < cutoff:
            continue
        slots.append({"name": name, "path": path,
                      "age_hours": round(age / 3600.0, 1), "bytes": _size(path)})

    total = sum(s["bytes"] for s in slots)
    if a.json:
        print(json.dumps({"tmp_root": tmp_root, "count": len(slots),
                          "bytes": total, "slots": slots},
                         ensure_ascii=False, indent=2))
        return 0

    print(f"槽位目录：{tmp_root}")
    if not slots:
        print(f"无残留槽位（闸门 {a.older_than} 小时）")
        return 0
    print(f"命中 {len(slots)} 个槽位，合计 {total / 1048576:.1f} MB（闸门 {a.older_than} 小时）")
    for s in slots:
        print(f"  {s['age_hours']:8.1f}h  {s['bytes'] / 1024:9.0f} KB  {s['name']}")
    print("只盘点不删：把上面的 path 交宿主删除入口（回收站，可恢复）处理。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
