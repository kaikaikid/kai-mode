# -*- coding: utf-8 -*-
"""git 钩子一致性：已安装钩子与 scripts/hooks 源一致，不一致即红。

背景（2026-12-15 阶段5）：.git/hooks 是本机安装物，不进版本管理；
源头是 scripts/hooks/。install-hooks.py 是安装器，这里只做判据——
逐字节比对（CRLF 归一），形态见 install-hooks.py 的 states：
installed=一致，stale=内容旧，absent=没装，foreign=别人的钩子，symlink=软链。
foreign 不判红（别人的钩子不动），stale/absent 判红并给重装命令。
"""

from __future__ import annotations

import os
import subprocess

HOOKS = ("post-commit", "post-merge", "post-checkout")
MARK = "Source of truth: scripts/hooks/ in this repo"


def _hooks_dir(root: str) -> str:
    try:
        p = subprocess.run(["git", "-C", root, "config", "--get", "core.hooksPath"],
                           capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=15)
        out = (p.stdout or "").strip()
        if p.returncode == 0 and out:
            return out if os.path.isabs(out) else os.path.normpath(os.path.join(root, out))
    except (OSError, ValueError):
        pass
    try:
        p = subprocess.run(["git", "-C", root, "rev-parse", "--git-dir"],
                           capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=15)
        gitdir = (p.stdout or "").strip() or ".git"
    except (OSError, ValueError):
        gitdir = ".git"
    gitdir = gitdir if os.path.isabs(gitdir) else os.path.normpath(os.path.join(root, gitdir))
    return os.path.join(gitdir, "hooks")


def chk_git_hooks(root: str, ms=None):
    """已安装钩子与 scripts/hooks 源一致，不一致即红。"""
    src_dir = os.path.join(root, "scripts", "hooks")
    if not os.path.isdir(src_dir):
        return "skip", "没有 scripts/hooks（旧仓不适用）"
    target = _hooks_dir(root)
    if not os.path.isdir(target):
        return "skip", f"钩子目录不在（{target}），本机没装钩子"
    states = {}
    for name in HOOKS:
        src = os.path.join(src_dir, name)
        dst = os.path.join(target, name)
        if not os.path.isfile(src):
            states[name] = "missing-source"
            continue
        try:
            with open(src, "rb") as f:
                want = f.read().replace(b"\r\n", b"\n")
        except OSError:
            states[name] = "unreadable-source"
            continue
        if os.path.islink(dst):
            states[name] = "symlink"
        elif not os.path.isfile(dst):
            states[name] = "absent"
        else:
            try:
                with open(dst, "rb") as f:
                    have = f.read().replace(b"\r\n", b"\n")
            except OSError:
                states[name] = "unreadable-installed"
                continue
            try:
                with open(dst, encoding="utf-8", errors="strict") as f:
                    text = f.read()
            except (OSError, UnicodeDecodeError):
                text = ""
            if MARK not in text:
                states[name] = "foreign"
            elif have == want:
                states[name] = "installed"
            else:
                states[name] = "stale"
    bad = {k: v for k, v in states.items() if v in ("stale", "absent")}
    if bad:
        detail = "；".join(f"{k}={v}" for k, v in sorted(bad.items()))
        return "fail", (f"已安装钩子与源不一致：{detail}。修法：python scripts/install-hooks.py（{target}）")
    foreign = sorted(k for k, v in states.items() if v == "foreign")
    ok = sorted(k for k, v in states.items() if v == "installed")
    detail = f"钩子一致 {len(ok)}/{len(HOOKS)}（{target}）"
    if foreign:
        detail += f"；别人的钩子不动：{','.join(foreign)}"
    return "ok", detail
