#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""render-openbot —— 把 OpenBot agent 的 AGENTS.md 指向 kai-mode 正本。

正本：adapters/openbot/agents/<person_role_id>.md（本仓唯一可编辑源）
落点：C:\\Users\\Administrator\\OpenBot\\Agents\\<agent_id>\\AGENTS.md

落点一律是**工作区内的普通文件**（OpenBot 的「助手设置 → 指令」拒绝打开工作区之外
的路径，软链方案不可用）。投影带指纹，--check 可判定是否落后于正本。

用法：
  python scripts/render-openbot.py              # 同步：正本 → 投影（默认动作）
  python scripts/render-openbot.py --apply      # 同上，显式写法
  python scripts/render-openbot.py --check      # 只报状态：synced / drift / missing
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
from datetime import datetime

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_AGENTS_ROOT = r"C:\Users\Administrator\OpenBot\Agents"

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import openbot_plan as _plan  # noqa: E402 — R6: CLI 与 doctor 消费同一 plan


def load_people() -> list[dict]:
    """兼容旧入口：只返回可投影条目；缺源问题由 build_plan 另行报告。"""
    plan = _plan.build_plan(REPO)
    return [{"person": e["person"], "agent": e["agent"], "source": e["source"]}
            for e in plan["entries"]]


def fingerprint(person: str, source: str, root: str | None = None) -> str:
    return _plan.fingerprint(person, source, root or REPO)


def expected_copy(person: str, source: str, root: str | None = None) -> str:
    return _plan.expected_copy(person, source, root or REPO)


def backup(target: str) -> str | None:
    if not os.path.exists(target):
        return None
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dst = f"{target}.bak-{stamp}"
    shutil.copy2(target, dst)
    return dst


def write_copy(person: str, source: str, target: str, root: str | None = None) -> None:
    data = expected_copy(person, source, root)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = target + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(data)
    os.replace(tmp, target)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="render-openbot.py", description="OpenBot AGENTS.md 投影")
    ap.add_argument("--check", action="store_true", help="只报状态，不写盘")
    ap.add_argument("--apply", action="store_true", help="同步（默认动作）")
    ap.add_argument("--sync", action="store_true", help="同 --apply")
    ap.add_argument("--agents-root", default=DEFAULT_AGENTS_ROOT)
    ap.add_argument("--root", default=REPO, help="框架仓根（默认＝脚本所在仓）")
    args = ap.parse_args(argv)
    root = os.path.abspath(args.root)
    plan = _plan.build_plan(root, agents_root=args.agents_root)
    if not plan["configured"]:
        print(f"没有可投影的 agent（{plan['reason']}）")
        return 2
    # 已配置但缺源：点名，不静默缩小投影集合。
    for problem in plan["problems"]:
        print(f"[缺件] {problem}")
    people = [{"person": e["person"], "agent": e["agent"], "source": e["source"]}
              for e in plan["entries"]]
    if not people:
        print("没有可投影的 agent（全部条目缺源，见上）")
        return 1
    if not (args.check or args.apply or args.sync):
        args.apply = True

    problems = 0
    missing_sources = len(plan["problems"])
    for p in people:
        target = os.path.join(args.agents_root, p["agent"], "AGENTS.md")
        state = "missing"
        if os.path.islink(target):
            state = "symlink"      # OpenBot 不接受工作区外的指令路径，必须换成实体文件
        elif os.path.exists(target):
            try:
                with open(target, encoding="utf-8-sig") as f:
                    have = f.read()
                state = "synced" if have == expected_copy(p["person"], p["source"], root) else "drift"
            except OSError:
                state = "drift"
        else:
            state = "missing"
        print(f"{p['person']:<14} {state:<10} {target}")

        if args.check:
            if state != "synced":
                problems += 1
            continue
        # 同步：链接先摘掉（OpenBot 只认工作区内的实体文件），再写带指纹的投影
        if state != "synced" or os.path.islink(target):
            if os.path.islink(target):
                os.remove(target)
            else:
                backup(target)
            write_copy(p["person"], p["source"], target, root)
            print(f"  synced <- {p['source']}")
    if args.check and problems:
        print(f"\n{problems} 个落点落后于正本（drift／missing／symlink）；跑 --apply 同步。")
        return 1
    if missing_sources:
        print(f"\n{missing_sources} 个已配置条目缺正本源（见上 [缺件]）；补源后重跑。")
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    raise SystemExit(main(sys.argv[1:]))
