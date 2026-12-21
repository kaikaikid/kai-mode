#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Install this repo's git hooks (pre-commit, post-commit, post-merge, post-checkout) into the effective hooks dir.

Hooks do not travel with a clone. After cloning or pulling this repo, run:

    python scripts/install-hooks.py           # install (idempotent)
    python scripts/install-hooks.py --check   # report only; exit 1 if not installed

Install target = the directory git actually reads: ``core.hooksPath`` when set
(absolute, or relative to the repo root), otherwise ``.git/hooks``. Existing hook
files that are not ours are backed up as ``<name>.pre-kai-mode``, never overwritten.
Hooks are copied from ``scripts/hooks/`` so a later edit to the source needs a
re-run (the post-commit sync does not install hooks by itself — see README).
"""
from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "scripts", "hooks")
MARK = "Source of truth: scripts/hooks/ in this repo"
HOOKS = ("pre-commit", "post-commit", "post-merge", "post-checkout")


def _git(*args: str) -> tuple[int, str]:
    p = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return p.returncode, (p.stdout or "").strip()


def hooks_dir() -> str:
    rc, out = _git("config", "--get", "core.hooksPath")
    if rc == 0 and out:
        return out if os.path.isabs(out) else os.path.normpath(os.path.join(ROOT, out))
    rc, gitdir = _git("rev-parse", "--git-dir")
    gitdir = gitdir if os.path.isabs(gitdir) else os.path.normpath(os.path.join(ROOT, gitdir))
    return os.path.join(gitdir, "hooks")


def is_ours(path: str) -> bool:
    try:
        with open(path, encoding="utf-8") as f:
            return MARK in f.read()
    except OSError:
        return False


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="kai-mode git 钩子安装器")
    ap.add_argument("--check", action="store_true", help="只报状态，不写盘；未装齐退出 1")
    a = ap.parse_args(argv)
    target = hooks_dir()
    states: dict[str, str] = {}
    for name in HOOKS:
        src = os.path.join(SRC, name)
        dst = os.path.join(target, name)
        if not os.path.isfile(src):
            states[name] = "missing-source"
            continue
        with open(src, "rb") as f:
            want = f.read()
        if os.path.islink(dst):
            states[name] = "symlink"
        elif os.path.isfile(dst):
            with open(dst, "rb") as f:
                have = f.read()
            if not is_ours(dst):
                states[name] = "foreign"
            elif have.replace(b"\r\n", b"\n") == want.replace(b"\r\n", b"\n"):
                states[name] = "installed"
            else:
                states[name] = "stale"
        else:
            states[name] = "absent"
    ok = all(s == "installed" for s in states.values()) and len(states) == len(HOOKS)
    for name, state in states.items():
        print(f"{name:<12} {state:<15} {os.path.join(target, name)}")
    if a.check:
        return 0 if ok else 1
    if ok:
        print(f"已装齐，无需改动：{target}")
        return 0
    os.makedirs(target, exist_ok=True)
    for name, state in states.items():
        if state == "missing-source":
            continue
        src, dst = os.path.join(SRC, name), os.path.join(target, name)
        if state in ("foreign", "stale") and os.path.isfile(dst):
            backup = dst + ".pre-kai-mode"
            if state == "foreign" and not os.path.exists(backup):
                shutil.copy2(dst, backup)
        if state in ("foreign", "stale", "absent", "symlink"):
            if os.path.islink(dst):
                os.remove(dst)
            # 一律写 LF：钩子首行是 #!/bin/sh，带 CR 会让 sh 认不出 shebang（钩子静默不跑）。
            with open(src, "rb") as f:
                data = f.read().replace(b"\r\n", b"\n")
            with open(dst, "wb") as f:
                f.write(data)
            os.chmod(dst, 0o755)
    print(f"已安装：{', '.join(n for n, s in states.items() if s != 'missing-source')} → {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
