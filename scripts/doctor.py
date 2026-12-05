#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
kai-mode 框架仓 doctor（单一校验入口）
=====================================
用法：
    python scripts/doctor.py                # 逐项检查
    python scripts/doctor.py --with-tests   # 追加跑全部自带测试（三段串跑，约 11 分钟，慎在单次超时内跑）
    python scripts/doctor.py --tests skills # 只跑各技能自带测试（约 1-2 分钟）
    python scripts/doctor.py --tests repo   # 只跑仓级测试（scripts/tests + engine/tests）
    python scripts/doctor.py --json         # 机器可读：{"ok":bool,"checks":[{id,status,detail}]}

仓根默认＝脚本上溯一级（`<仓根>/scripts/doctor.py` → `<仓根>`），`--root` 可指到别的根（假仓自测用）。
只读：除 pytest 自己的缓存外不写盘；只用标准库，不装任何东西。
注册表口径只有一份：本仓 `core/skills/set-kai-mode/scripts/magpie-sync.py` 里的注册表读写与装机集派生，
这里 import 那个模块来比，不复制第二份逻辑。
第 `install-sync` 项依赖宿主状态（中央库在不在、装没装）：库定位不到 ⇒ 跳过，不是红。

本文件只做编排与汇总：判据按域住在 `scripts/doctorlib/checks_*.py`（7 个域），
公共件在 `scripts/doctorlib/common.py`，注册表是 `scripts/doctorlib/__init__.py` 的 `CHECKS`。
加一项检查＝在对应域文件写函数 + 在 CHECKS 里登记一行，不用碰本文件。
"""

from __future__ import annotations

import argparse
import json
import os
import sys

try:  # Windows 控制台下中文输出
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from doctorlib import CHECKS, canon_scan, run_checks
from doctorlib import _cfg_leaves, _cfg_values  # check-instance.py 需借 doctor 模块取配置叶子键
from doctorlib.common import OWN_ROOT


def main() -> int:
    ap = argparse.ArgumentParser(description="kai-mode 框架仓 doctor")
    ap.add_argument("--root", default=None, help="仓根（默认＝脚本上溯一级）")
    ap.add_argument("--with-tests", action="store_true", help="追加跑全部自带测试（= --tests all）")
    ap.add_argument("--tests", choices=("none", "all", "skills", "repo"), default=None,
                    help="分段跑自带测试：skills=技能自带、repo=仓级、all=两者；none=不跑（长跑拆段用）")
    ap.add_argument("--json", action="store_true", help="机器可读输出")
    ap.add_argument("--list-retired", action="store_true",
                    help="只跑口径尺并逐条打印全部命中（file:line 类别 词）；不跑其它门")
    a = ap.parse_args()
    root = os.path.abspath(a.root) if a.root else OWN_ROOT
    if a.list_retired:
        hits, scanned, err = canon_scan(root)
        if err:
            print(err)
            return 1
        print(f"口径尺 —— 根 {root}｜扫了 {scanned} 个文件｜命中 {len(hits)} 处")
        for relf, i, kind, term in hits:
            print(f"{relf}:{i}\t{kind}\t{term}")
        return 1 if hits else 0
    if a.tests is not None:
        with_tests, tests_scope = a.tests != "none", (a.tests if a.tests != "none" else "all")
    else:
        with_tests, tests_scope = a.with_tests, "all"
    results = run_checks(root, with_tests, tests_scope)
    reds = [r for r in results if r["status"] == "fail"]
    ok = not reds
    if a.json:
        print(json.dumps({"ok": ok, "checks": results}, ensure_ascii=False, indent=2))
    else:
        titles = {cid: title for cid, title, _ in CHECKS}
        print(f"kai-mode doctor —— 根 {root}")
        for r in results:
            label = {"ok": "绿", "fail": "红", "skip": "跳过"}[r["status"]]
            print(f"[{label}] {r['id']:<19} {titles.get(r['id'], '')}：{r['detail']}")
        n_ok = sum(1 for r in results if r["status"] == "ok")
        n_skip = sum(1 for r in results if r["status"] == "skip")
        print(f"总结：{len(results)} 项 ｜ 绿 {n_ok} ｜ 红 {len(reds)} ｜ 跳过 {n_skip} ｜ "
              f"结论：{'绿' if ok else '红'}（rc={0 if ok else 1}）")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
