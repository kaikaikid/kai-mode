#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""render-openbot —— 把 OpenBot agent 的 AGENTS.md 指向 kai-mode 正本。

正本：adapters/openbot/agents/<person_role_id>.md（本仓唯一可编辑源）
落点：C:\\Users\\Administrator\\OpenBot\\Agents\\<agent_id>\\AGENTS.md

优先软链（改正本立即生效，零重渲染）；Windows 跨盘软链需管理员/开发者模式，
本进程无权限时退回「带指纹的拷贝」，并提供 --repair 在链接失效时重建。

用法：
  python scripts/render-openbot.py --check     # 只报状态，不写盘
  python scripts/render-openbot.py --link      # 建/换软链（需管理员）
  python scripts/render-openbot.py --repair    # 软链优先，失败退回拷贝
  python scripts/render-openbot.py --apply     # 直接写拷贝（不建链）
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE_DIR = os.path.join(REPO, "adapters", "openbot", "agents")
PERSON_IDS = os.path.join(REPO, "adapters", "role-person-ids.json")
DEFAULT_AGENTS_ROOT = r"C:\Users\Administrator\OpenBot\Agents"
FP_PREFIX = "<!-- kai-openbot"


def load_people() -> list[dict]:
    with open(PERSON_IDS, encoding="utf-8") as f:
        data = json.load(f)
    out = []
    for e in data.get("entries", []):
        person = e.get("person_role_id")
        agent = e.get("openbot_agent_id")
        src = os.path.join(SOURCE_DIR, f"{person}.md")
        if person and agent and os.path.isfile(src):
            out.append({"person": person, "agent": agent, "source": src})
    return out


def sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def fingerprint(person: str, source: str) -> str:
    rel = os.path.relpath(source, REPO).replace("\\", "/")
    return f"{FP_PREFIX} person={person} source={rel} sha256={sha256(source)} -->"


def expected_copy(person: str, source: str) -> str:
    with open(source, encoding="utf-8") as f:
        body = f.read()
    return fingerprint(person, source) + "\n\n" + body


def is_link_to(target: str, source: str) -> bool:
    if not os.path.islink(target):
        return False
    return os.path.normcase(os.path.realpath(target)) == os.path.normcase(os.path.realpath(source))


def backup(target: str) -> str | None:
    if not os.path.exists(target):
        return None
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    dst = f"{target}.bak-{stamp}"
    shutil.copy2(target, dst)
    return dst


def write_copy(person: str, source: str, target: str) -> None:
    data = expected_copy(person, source)
    os.makedirs(os.path.dirname(target), exist_ok=True)
    tmp = target + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(data)
    os.replace(tmp, target)


def make_link(source: str, target: str) -> None:
    if os.path.lexists(target):
        os.remove(target)
    os.symlink(source, target)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="render-openbot.py", description="OpenBot AGENTS.md 投影")
    ap.add_argument("--check", action="store_true", help="只报状态")
    ap.add_argument("--link", action="store_true", help="建/换软链（需管理员）")
    ap.add_argument("--repair", action="store_true", help="软链优先，失败退回拷贝")
    ap.add_argument("--apply", action="store_true", help="直接写拷贝")
    ap.add_argument("--agents-root", default=DEFAULT_AGENTS_ROOT)
    args = ap.parse_args(argv)
    people = load_people()
    if not people:
        print("没有可投影的 agent（检查 adapters/role-person-ids.json 与正本目录）")
        return 2
    if not (args.check or args.link or args.repair or args.apply):
        args.check = True

    problems = 0
    for p in people:
        target = os.path.join(args.agents_root, p["agent"], "AGENTS.md")
        state = "missing"
        if os.path.lexists(target):
            if is_link_to(target, p["source"]):
                state = "linked"
            elif os.path.islink(target):
                state = "wrong-link"
            else:
                try:
                    with open(target, encoding="utf-8-sig") as f:
                        have = f.read()
                    state = "copy" if have == expected_copy(p["person"], p["source"]) else "drift"
                except OSError:
                    state = "drift"
        print(f"{p['person']:<14} {state:<10} {target}")

        if args.check:
            if state not in ("linked", "copy"):
                problems += 1
            continue
        if args.apply:
            if state != "copy":
                backup(target)
                write_copy(p["person"], p["source"], target)
            continue
        if args.link or args.repair:
            if state == "linked":
                continue
            try:
                backup(target)
                make_link(p["source"], target)
                print(f"  linked -> {p['source']}")
            except OSError as exc:
                if args.link:
                    print(f"  LINK FAILED: {exc}（用管理员 PowerShell 重跑 --link）")
                    problems += 1
                else:
                    backup(target)
                    write_copy(p["person"], p["source"], target)
                    print(f"  link failed ({exc}); wrote copy with fingerprint")
    if args.check and problems:
        print(f"\n{problems} 个落点不是链接也不是最新拷贝；用 --link（管理员）或 --repair。")
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    raise SystemExit(main(sys.argv[1:]))
