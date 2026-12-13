#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给项目仓装 / 卸 git 钩子（post-commit ＋ post-merge ＋ post-checkout）。

默认形态：钩子只做一件事——把一个时间戳写进 `.git/board-dirty`。
**不同步刷新**（联网的板一次几十秒，绝不能让 commit 等），也不调任何外部命令。
真正的刷新由 `refresh_if_dirty.py` 在闹钟或人工触发时做。

加 `--bg-refresh` 则升级为「打标记 ＋ 后台异步刷一次」：钩子仍立即返回
（后台子壳 `( … & )` 隔离，退出码恒 0），由后台进程消费脏标记并刷新，
提交后几秒板就新。后台刷失败不影响 git，日志落 `logs/board-hook.log`。

    python scripts/install_hook.py --repo-root <仓根>            # 干跑，只打印
    python scripts/install_hook.py --repo-root <仓根> --apply
    python scripts/install_hook.py --repo-root <仓根> --remove --apply

退出码：0 成功；2 参数/环境错；3 写不出或钩子已存在且不是本工具生成的。
"""
from __future__ import annotations

import argparse
import os
import stat
import sys

MARKER = "board-dirty"
SIGN = "# managed by kai-mode skill: board"
# 仓库正本钩子（scripts/hooks/ → scripts/install-hooks.py）的签名。
# 带这行的钩子由仓级安装器统一管理，本工具一律让路，绝不再抢同一文件。
KAI_MARK = "Source of truth: scripts/hooks/ in this repo"

HOOK = """#!/bin/sh
{sign}
# 只打脏标记，不同步刷新，退出码恒 0 —— 绝不阻塞 commit / merge
root="$(git rev-parse --show-toplevel 2>/dev/null)" || exit 0
printf '%s\\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$root/.git/{marker}" 2>/dev/null
exit 0
""".format(sign=SIGN, marker=MARKER)

HOOK_BG = """#!/bin/sh
{sign}
# 打脏标记 → 后台异步刷一次 → 立即退出（退出码恒 0，绝不阻塞 commit / merge）
root="$(git rev-parse --show-toplevel 2>/dev/null)" || exit 0
printf '%s\\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" > "$root/.git/{marker}" 2>/dev/null
[ -f "$root/board/skills/board/scripts/refresh_if_dirty.py" ] || exit 0
pyc="$(command -v python3 2>/dev/null || command -v python 2>/dev/null || true)"
[ -n "$pyc" ] || exit 0
for cfg in "$root"/boards/*/board.config.json; do
  [ -f "$cfg" ] || continue
  ( "$pyc" "$root/board/skills/board/scripts/refresh_if_dirty.py" \\
      --repo-root "$root" --config "$cfg" --max-age 30 --quiet \\
      >> "$root/logs/board-hook.log" 2>&1 & )
done
exit 0
""".format(sign=SIGN, marker=MARKER)

HOOKS = ("post-commit", "post-merge", "post-checkout")


def _hook_path(repo_root: str, name: str) -> str:
    """写进仓**当前生效**的 hooks 目录：先读 core.hooksPath，缺省 .git/hooks。

    旧版硬编码 .git/hooks：项目仓设了 core.hooksPath=.githooks 时装到错地方，
    钩子永远不触发（2026-10-27 实测）。两个安装器必须用同一把尺。
    """
    import subprocess
    try:
        out = subprocess.run(["git", "-C", repo_root, "config", "--get", "core.hooksPath"],
                             capture_output=True, text=True, timeout=20, check=False)
        hp = (out.stdout or "").strip()
    except (OSError, subprocess.SubprocessError):
        hp = ""
    if hp:
        return os.path.join(hp if os.path.isabs(hp) else os.path.join(repo_root, hp), name)
    return os.path.join(repo_root, ".git", "hooks", name)


def _kai_owned(path: str) -> bool:
    """该钩子是否由仓库正本（scripts/hooks/ → scripts/install-hooks.py）安装。"""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return KAI_MARK in f.read()
    except OSError:
        return False


def main() -> int:
    ap = argparse.ArgumentParser(description="安装/卸载 board 的 git 钩子")
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--apply", action="store_true", help="真正落盘（默认干跑）")
    ap.add_argument("--remove", action="store_true", help="卸载本工具装的钩子")
    ap.add_argument("--bg-refresh", action="store_true",
                    help="钩子升级为「打标记 ＋ 后台异步刷一次」（仍不阻塞 git，日志落 logs/board-hook.log）")
    a = ap.parse_args()

    repo_root = os.path.abspath(a.repo_root)
    if not os.path.isdir(os.path.join(repo_root, ".git")):
        print(f"不是 git 仓：{repo_root}", file=sys.stderr)
        return 2
    hooks_dir = os.path.dirname(_hook_path(repo_root, "post-commit"))
    print(f"生效 hooks 目录：{hooks_dir}")
    if a.apply:
        os.makedirs(hooks_dir, exist_ok=True)

    hook_body = HOOK_BG if a.bg_refresh else HOOK
    rc = 0
    for name in HOOKS:
        p = _hook_path(repo_root, name)
        exists = os.path.isfile(p)
        mine = False
        if exists:
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    mine = SIGN in f.read()
            except OSError:
                mine = False

        if a.remove:
            if not exists:
                print(f"  {name}: 不存在，跳过")
            elif not mine:
                if _kai_owned(p):
                    print(f"  {name}: 由仓级 install-hooks.py 管理，本工具让路（要改去改 scripts/hooks/）")
                    continue
                print(f"  {name}: 不是本工具装的，不动", file=sys.stderr)
                rc = 3
            elif a.apply:
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write("#!/bin/sh\n# board hook removed\n")
                print(f"  {name}: 已停用（保留文件，内容清空）")
            else:
                print(f"  {name}: [干跑] 会停用")
            continue

        if exists and not mine:
            if _kai_owned(p):
                print(f"  {name}: 由仓级 install-hooks.py 管理，本工具让路"
                      f"（看板刷新已并入 scripts/hooks/ 正本）")
                continue
            print(f"  {name}: 已存在且不是本工具生成的，拒绝覆盖（请人工处理）", file=sys.stderr)
            rc = 3
            continue
        if a.apply:
            with open(p, "w", encoding="utf-8", newline="\n") as f:
                f.write(hook_body)
            os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            print(f"  {name}: 已装")
        else:
            print(f"  {name}: [干跑] 会写入 {len(hook_body)} 字节"
                  f"{'（含后台直刷）' if a.bg_refresh else ''}")

    if a.apply and not a.remove:
        mp = os.path.join(repo_root, ".git", MARKER)
        if not os.path.exists(mp):
            with open(mp, "w", encoding="utf-8", newline="\n") as f:
                f.write("")
        print(f"  脏标记：.git/{MARKER}（内容空＝无脏）")
    if not a.apply:
        print("\n干跑结束；要落盘加 --apply")
    return rc


if __name__ == "__main__":
    sys.exit(main())
