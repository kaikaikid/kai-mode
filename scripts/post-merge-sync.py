#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Post-merge projection sync (ADR-0054 D6). Idempotent; never blocks a merge.

Installed as .git/hooks/post-merge from scripts/hooks/post-merge. Hooks do not
travel with a clone; the install step copies this template into .git/hooks.
"""
from __future__ import annotations

import datetime as dt
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG = os.path.join(ROOT, "logs", "post-merge-sync.log")
MAGPIE_ROOT = os.environ.get("KAI_MAGPIE_ROOT") or r"D:\kaikaikid\tools\magpie"


def log(line: str) -> None:
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line.rstrip() + "\n")


def run(name: str, cmd: list[str]) -> None:
    try:
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=900)
        tail = (p.stdout or p.stderr or "").strip().replace("\n", " ")[-400:]
        log(f"{dt.datetime.now().isoformat(timespec='seconds')} {name} rc={p.returncode} {tail}")
    except Exception as exc:  # never block the merge
        log(f"{dt.datetime.now().isoformat(timespec='seconds')} {name} EXC {exc!r}")


def main() -> int:
    run("gen-host-manifests", [sys.executable, "scripts/gen-host-manifests.py", "--apply"])
    run("magpie-sync", [sys.executable, "core/skills/set-kai-mode/scripts/magpie-sync.py", "apply"])
    zh = os.path.join(MAGPIE_ROOT, "scripts", "build-skills-zh.py")
    if os.path.isfile(zh):
        run("build-skills-zh", [sys.executable, zh, "--apply", "--no-manual"])
    else:
        log(f"{dt.datetime.now().isoformat(timespec='seconds')} build-skills-zh SKIP missing {zh}")
    run("render-openbot", [sys.executable, "scripts/render-openbot.py", "--apply"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
