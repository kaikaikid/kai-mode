#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Downstream sync for the kai-mode repo. Idempotent; never blocks git.

One script, two triggers, both installed from ``scripts/hooks/``:

* ``post-commit``  — after every commit on this repo (团长指令 2026-12-08: 每次提交都同步全部下游)
* ``post-merge``   — after ``git pull`` / a merge moves HEAD

Downstream list (the only home; README and AGENTS point here):

  1. host manifests      scripts/gen-host-manifests.py --apply
  2. central skill bank  skills/set-kai-mode/scripts/magpie-sync.py apply
                         (Magpie library → each host's skills folder)
  3. zh skill copies     <magpie>/scripts/build-skills-zh.py --apply --no-manual
  4. OpenBot AGENTS      scripts/render-openbot.py --apply

Design rules, each pinned by ``scripts/tests/test_downstream_sync.py``:

* Never blocks git: any failure is logged, exit code stays 0.
* No recursion: a commit whose environment carries ``KAI_SYNC_NO_SYNC=1``
  (a commit made by a sync step) triggers no second sync.
* Fires only when tracked files changed; an empty commit is not a reason to sync.
* A step that fails never stops the steps after it.

Release rule (团长 2026-12-08): the central bank is written on every commit,
tagged or not. ``scripts/pre-apply-check.ps1`` keeps guarding
``release.ps1 -Apply`` only; it does not apply to this sync.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "logs", "downstream-sync.log")
MAGPIE_ROOT = os.environ.get("KAI_MAGPIE_ROOT") or r"D:\kaikaikid\tools\magpie"

# KAI_SYNC_SKIP: comma-separated step names to leave out (e.g. "magpie-sync").
SKIP_ENV = "KAI_SYNC_SKIP"
# Set in the environment of a commit made *by* a sync step: that commit must not
# trigger another sync (recursion guard).
NO_SYNC_ENV = "KAI_SYNC_NO_SYNC"
TRIGGER_ENV = "KAI_SYNC_TRIGGER"


def log(line: str) -> None:
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line.rstrip() + "\n")


def run(name: str, cmd: list[str], cwd: str | None = None) -> tuple[int, str]:
    """Run one step; return (rc, one-line tail). Never raises."""
    try:
        p = subprocess.run(cmd, cwd=cwd or ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=900)
        tail = (p.stdout or p.stderr or "").strip().replace("\r", "").replace("\n", " ")[-400:]
        return p.returncode, tail
    except Exception as exc:  # never block git
        return -1, f"EXC {exc!r}"


def forked_landed() -> list[str]:
    """ADR-0068 已收编落盘的件名：装机同步不得把它们写进中央库（fork-drift 禁并存）。"""
    path = os.path.join(ROOT, "manifests", "method-upstream.json")
    try:
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        return []
    return [x["name"] for x in cfg.get("forked") or []
            if isinstance(x, dict) and x.get("landed") and x.get("name")]


def steps() -> list[tuple[str, str]]:
    """The downstream list: (name, script path). Order matters — the zh copies
    read the central bank, and the OpenBot projection reads manifests from step 1."""
    return [
        ("gen-host-manifests", "scripts/gen-host-manifests.py"),
        ("magpie-sync", "skills/set-kai-mode/scripts/magpie-sync.py"),
        ("build-skills-zh", os.path.join(MAGPIE_ROOT, "scripts", "build-skills-zh.py")),
        ("render-openbot", "scripts/render-openbot.py"),
    ]

ARGS = {
    "gen-host-manifests": ["--apply"],
    "magpie-sync": ["apply"],
    # 显式点名消费端，不铺 claude：宿主根（~/.claude/skills）按
    # docs/method-pointers.md 第七节只放指向中央库的软链，铺中文实体件会
    # 立刻让 host-root-links 判据报红（下次 commit 同步即复发）。
    "build-skills-zh": ["--apply", "--no-manual",
                        "--target", "workbuddy", "--target", "cursor"],
    "render-openbot": ["--apply"],
}


def _git(*args: str) -> tuple[int, str]:
    return run("git", ["git", *args])


def tracked_changed() -> bool:
    """Did this commit (or merge) change any tracked file? Empty commits → False."""
    rc, out = _git("diff-tree", "--no-commit-id", "--name-only", "-r", "HEAD")
    if rc != 0:
        return True  # cannot tell → err on the side of syncing
    return bool(out.strip())


def main() -> int:
    stamp = dt.datetime.now().isoformat(timespec="seconds")
    trigger = os.environ.get(TRIGGER_ENV, "manual")
    # ① 递归守卫放在最前：带标记的提交连 git 查询都不做，直接退出。
    if os.environ.get(NO_SYNC_ENV) == "1":
        log(f"{stamp} SKIP trigger={trigger} reason={NO_SYNC_ENV}=1 (sync-generated commit)")
        return 0
    head = _git("rev-parse", "--short", "HEAD")[1].strip() or "no-head"
    # ② 空提交没有改动任何被跟踪文件，没有东西需要同步。
    if not tracked_changed():
        log(f"{stamp} SKIP head={head} trigger={trigger} reason=no tracked files changed (empty commit)")
        return 0
    skipped = {x.strip() for x in os.environ.get(SKIP_ENV, "").split(",") if x.strip()}
    red = 0
    log(f"{stamp} RUN  head={head} trigger={trigger}")
    for name, path in steps():
        if name in skipped:
            log(f"{stamp} {name} SKIP ({SKIP_ENV})")
            continue
        if not os.path.isfile(path):
            log(f"{stamp} {name} SKIP missing {path}")
            red += 1
            continue
        args = list(ARGS[name])
        if name == "magpie-sync":
            landed = forked_landed()
            if landed:
                args += ["--skip", ",".join(landed), "--retire", ",".join(landed)]
        rc, tail = run(name, [sys.executable, path, *args])
        if rc != 0:
            red += 1
        log(f"{stamp} {name} rc={rc} {tail}")
    log(f"{stamp} END  head={head} red={red}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
