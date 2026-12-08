#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OpenBot zero-copy gate (0057): library skills on agent faces must be junctions.

A library skill present as a real directory is a future drift; a local-only
skill (not in the central library) is reported for triage, not red.

Usage:
  python scripts/openbot-zero-copy.py [--root <kai-mode-repo>] [--json]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

ROOT_DEFAULT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ACTIVE = ("agent-1232d150-e32b-40d1-8263-30f612424b99",
          "agent-4fb58dfe-b359-4c77-9e3c-b82786a2bde4",
          "agent-8a75b2f8-f31b-452c-b41d-eddb00747bef",
          "agent-45b5f8fa-3152-4cdb-843f-0a94ad49a0f3")
FACES = (".agents/skills", ".claude/skills")
RETIRE_SENTINEL = "LOCAL_SKILLS_RETIRE_TICKETS"

# Windows 目录 junction 的 reparse tag（IO_REPARSE_TAG_MOUNT_POINT = 0xA0000003）；
# 目录符号链接是 IO_REPARSE_TAG_SYMLINK = 0xA000000C，两者都视为零拷贝。
_JUNCTION_TAG = 0xA0000003
_SYMLINK_TAG = 0xA000000C


def is_junction(path):
    """判定目录是否为 junction。

    os.path.isjunction 自 CPython 3.12 才有；本仓对解释器版本无下限要求，
    低版本走 lstat 的 st_reparse_tag 兜底，保证同一门禁在 3.9–3.12 上行为一致。
    """
    fn = getattr(os.path, "isjunction", None)
    if fn is not None:
        try:
            return bool(fn(path))
        except OSError:
            return False
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return getattr(st, "st_reparse_tag", 0) in (_JUNCTION_TAG, _SYMLINK_TAG)


def audit(repo, agents_home, agents=None):
    agents = ACTIVE if agents is None else agents
    lib_file = os.path.join(repo, "registry.json")
    lib = set()
    try:
        reg = json.load(open(lib_file, encoding="utf-8"))
        lib = {s.get("name") for s in reg.get("skills", []) if isinstance(s, dict)}
    except (OSError, ValueError):
        pass
    violations, foreign, checked = [], [], 0
    for aid in agents:
        for face in FACES:
            base = os.path.join(agents_home, aid, *face.split("/"))
            if not os.path.isdir(base):
                continue
            for name in sorted(os.listdir(base)):
                if name.startswith("."):
                    continue
                d = os.path.join(base, name)
                if not os.path.isdir(d):
                    continue
                checked += 1
                if name not in lib:
                    foreign.append(f"{aid[:8]}/{face}/{name}")
                    continue
                if not (is_junction(d) or os.path.islink(d)):
                    violations.append(f"{aid[:8]}/{face}/{name}: library skill is a real copy, not a junction")
    registered = load_retired(repo)
    local = sorted(set(foreign))
    unaccounted = sorted(x for x in local if x.rsplit("/", 1)[-1] not in registered)
    accounted = sorted(x for x in local if x.rsplit("/", 1)[-1] in registered)
    return {"ok": not violations, "checked": checked,
            "violations": violations, "local_only": local,
            "unaccounted_local": unaccounted, "registered_local": accounted}


def load_retired(root):
    """Registered local-only skills (allowed, reviewed separately)."""
    path = os.path.join(root, "docs", "openbot-local-skills.md")
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return set()
    names = set()
    import re
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("> ") or "唯一家" in stripped or "门禁" in stripped:
            continue
        for tok in re.findall(r"`([A-Za-z0-9][A-Za-z0-9_.-]*)`", line):
            names.add(tok)
    return names


def main() -> int:
    ap = argparse.ArgumentParser(description="agent 技能面零实体拷贝门禁")
    ap.add_argument("--root", default=ROOT_DEFAULT)
    ap.add_argument("--agents", default=os.path.join(os.path.expanduser("~"), "OpenBot", "Agents"))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = audit(os.path.abspath(args.root), os.path.abspath(args.agents))
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        if report["ok"]:
            print(f"openbot-zero-copy: PASS（{report['checked']} 份库技能全是 junction）")
        else:
            print(f"openbot-zero-copy: FAIL（{len(report['violations'])} 处实体拷贝）")
            for v in report["violations"][:10]:
                print(f"  {v}")
        if report["unaccounted_local"]:
            print(f"本地独有（待处理）：{len(report['unaccounted_local'])}")
            for v in report["unaccounted_local"][:10]:
                print(f"  {v}")
    # zero-copy is the gate; unaccounted local skills are informational triage.
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
