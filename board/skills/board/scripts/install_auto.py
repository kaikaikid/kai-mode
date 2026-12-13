#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""一键接上「活的任务看板」自动更新（Windows；零 token、无黑窗）。

把三件事按依赖顺序收齐：
  ① git 钩子（post-commit / post-merge / post-checkout）：写进仓的 *有效* hooksPath——
     默认 .git/hooks；本仓设了 core.hooksPath＝.githooks，就写 .githooks。
     钩子只往 .git/board-dirty 写时间戳，不同步刷、不阻塞 git
     （退出码恒 0，fail-open）。
  ② 定时任务（schtasks，仅登录时运行、隐藏窗口）：每 `interval` 分钟（默认 30）调
     refresh_tick.vbs → refresh_if_dirty.py --max-age interval。用**当前用户上下文**、
     不存密码、不讨凭证 = 无 token；代价＝登出/关机时不刷。
     --max-age 是 GitHub 新鲜度的兜底：Issue 评论/标签更新不产生本地提交，钩子看不见。
  ③ 人工入口 refresh.vbs：复制到板目录，页面「刷新」按钮指向它（无黑窗重建）。
  黑窗：本工具生成的所有入口都走 wscript（GUI 子系统）；不再用 start /min python。

为什么是这套（不是别的）：
  - 不用 (cmd … &) 丢后台：钩子一退出子进程就被回收，板根本没刷。
  - 不硬刷在钩子里：联网板刷一次几十秒，会卡死 commit。
  - 不用「无论是否登录都运行」：那要存密码 = token，用户明确不要。

    python scripts/install_auto.py --repo-root <仓根> --config <board.config.json>  # 干跑
    python scripts/install_auto.py --repo-root <仓根> --config <board.config.json> --apply
    python scripts/install_auto.py --repo-root <仓根> --config <board.config.json> --remove --apply

退出码：0 成功；2 参数/环境错；3 写不出或钩子非本工具生成。
"""
from __future__ import annotations

import argparse
import os
import shutil
import stat
import subprocess
import sys

SKILL_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SKILL_ROOT not in sys.path:
    sys.path.insert(0, SKILL_ROOT)

from boarddata import config  # noqa: E402

MARKER = "board-dirty"
SIGN = "# managed by kai-mode skill: board"
SCHTASK_PREFIX = "board-"
HOOKS = ("post-commit", "post-merge", "post-checkout")

# 现有 .githooks/post-commit / post-merge 是退役残 stub（指向已删的旧技能目录与旧设计目录）。
# 本工具会识别并覆盖它们；非本工具生成则拒绝。
STUB_SIGN = ("kai-mode 板工坊", "skills/看板", ".design/看板",  # 历史残 stub 的探测特征：旧目录字面，认老项目要用，保留  # canon:allow-retired
             "实现委托给 post-commit（同一套 fail-open 规矩）")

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
  ( "$pyc" "$root/board/skills/board/scripts/refresh_if_dirty.py" \
      --repo-root "$root" --config "$cfg" --max-age 30 --quiet \
      >> "$root/logs/board-hook.log" 2>&1 & )
done
exit 0
""".format(sign=SIGN, marker=MARKER)


def active_hooks_dir(repo_root: str) -> str:
    """→ 仓当前生效的 hooks 目录（读 core.hooksPath，缺省 .git/hooks）。"""
    try:
        out = subprocess.run(["git", "-C", repo_root, "config", "--get", "core.hooksPath"],
                             capture_output=True, text=True, timeout=20, check=False)
    except (OSError, subprocess.SubprocessError):
        out = subprocess.CompletedProcess([], 0, "", "")
    hp = (out.stdout or "").strip()
    if hp:
        return hp if os.path.isabs(hp) else os.path.join(repo_root, hp)
    return os.path.join(repo_root, ".git", "hooks")


def _is_stub(text: str) -> bool:
    return any(s in text for s in STUB_SIGN)


def install_hooks(repo_root: str, hooks_dir: str, apply: bool, bg_refresh: bool = False) -> int:
    rc = 0
    hook_body = HOOK_BG if bg_refresh else HOOK
    for name in HOOKS:
        p = os.path.join(hooks_dir, name)
        exists = os.path.isfile(p)
        mine = stub = False
        if exists:
            try:
                text = open(p, encoding="utf-8", errors="replace").read()
                mine = SIGN in text
                stub = _is_stub(text)
            except OSError:
                pass
        if mine or stub or not exists:
            if apply:
                os.makedirs(hooks_dir, exist_ok=True)
                with open(p, "w", encoding="utf-8", newline="\n") as f:
                    f.write(hook_body)
                os.chmod(p, os.stat(p).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
                print(f"  {name}: 已装到 {hooks_dir}")
            else:
                print(f"  {name}: [干跑] 会写入 {hooks_dir}")
        else:
            print(f"  {name}: 已存在且非本工具生成，拒绝覆盖（请人工处理）", file=sys.stderr)
            rc = 3
    if apply:
        mp = os.path.join(repo_root, ".git", MARKER)
        if not os.path.exists(mp):
            open(mp, "w", encoding="utf-8", newline="\n").close()
        print(f"  脏标记：.git/{MARKER}（内容空＝无脏）")
    return rc


def _write_task_bat(board_dir: str, repo_root: str, cfg_path: str, apply: bool,
                    interval: int = 30) -> str | None:
    """写定时任务入口：bat → wscript //B refresh_tick.vbs → refresh_if_dirty --max-age。

    三条硬约束：
    - 零黑窗：全部走 wscript（GUI 子系统），`Run cmd, 0, True` 把 python 也藏起来；
      不再用 `start /min python`（仍会闪一下控制台）。
    - 零 token：纯脚本，不起 AI 会话、不存密码（schtasks 用当前用户上下文）。
    - GitHub 也新鲜：钩子只看得到本地提交，所以每次 tick 用 `--max-age` 兜底——
      有脏立刻刷，没脏但板龄超过 interval 也刷一次。
    """
    bat = os.path.join(board_dir, "refresh_task.bat")
    tick = os.path.join(board_dir, "refresh_tick.vbs")
    py = os.path.join(SKILL_ROOT, "scripts", "refresh_if_dirty.py")
    tick_body = (
        "' refresh_tick.vbs — 定时任务的静默入口（由 install_auto.py 生成，勿手改）\n"
        "Set sh = CreateObject(\"WScript.Shell\")\n"
        f'cmd = "python ""{py}"" --repo-root ""{repo_root}"" '
        f'--config ""{cfg_path}"" --max-age {int(interval)} --quiet"\n'
        "sh.Run cmd, 0, True\n"
    )
    bat_body = "@echo off\r\n" f'wscript //B "{tick}"\r\n'
    if apply:
        os.makedirs(board_dir, exist_ok=True)
        with open(tick, "w", encoding="utf-8", newline="\r\n") as f:
            f.write(tick_body)
        with open(bat, "w", encoding="utf-8", newline="\r\n") as f:
            f.write(bat_body)
        print(f"  定时任务入口：{bat} → wscript //B refresh_tick.vbs（零黑窗，--max-age {interval}）")
    else:
        print(f"  定时任务入口：[干跑] 会写 {bat} ＋ refresh_tick.vbs（零黑窗）")
    return bat


def install_task(repo_root: str, cfg_path: str, board_name: str, interval: int,
                 apply: bool, bat_path: str | None = None) -> int:
    task = SCHTASK_PREFIX + board_name
    # 动作指向上面那个 .bat（start /min 隐藏窗口），bat 里调 python 跑刷新——
    # schtasks 的 /TR 不用嵌引号，窗口必然隐藏，零黑窗。
    # 无 token：/ru 用当前用户、/rp 不写（schtasks 默认 interactive，不存密码）；
    # 代价＝登出/关机时不刷。
    action = bat_path or ""
    # #25：schtasks 只存在于 Windows。CI（ubuntu-latest）跑 --apply 的回归测例时
    # 直接 subprocess.run 会抛 FileNotFoundError，把整次安装打断在定时任务这一步，
    # 后面的 vbs/入口也跟着不落——这是 skill-tests 门里唯一那条红的根因。
    # 非 Windows 上定时任务本就无意义：钩子＋手工刷新照常可用，按「缺件降级」
    # 走同一条告警口径，不阻断安装（Windows 行为一字不改）。
    if apply and shutil.which("schtasks") is None:
        print(f"  ⚠ 定时任务 {task} 跳过：本机没有 schtasks（非 Windows）。"
              f"钩子与手动刷新仍可用；周期刷新请在 Windows 上重跑本命令。",
              file=sys.stderr)
        return 0
    create = [
        "schtasks", "/Create", "/TN", task, "/TR", f'"{action}"',
        "/SC", "MINUTE", "/MO", str(interval),
        "/RU", os.environ.get("USERNAME", ""),       # 当前用户，不写 /RP ⇒ 无密码/无 token
        "/RL", "LIMITED",
    ]
    if apply:
        subprocess.run(["schtasks", "/Delete", "/TN", task, "/F"],
                       capture_output=True, text=True, check=False)
        cr = subprocess.run(create, capture_output=True, text=True, check=False)
        if cr.returncode != 0:
            # 本机安全策略可能禁止创建任务（实测 Windows「Access is denied」）。
            # 这不是致命错：钩子＋手动刷新（refresh.vbs / 页面按钮）仍能更新板，
            # 只是少了「无人操作时的周期刷新」。降级为告警，不阻断整次安装。
            print(f"  ⚠ 定时任务 {task} 创建被拒（rc={cr.returncode}）："
                  f"{(cr.stderr or cr.stdout).strip()[:160]}。"
                  f"钩子与手动刷新仍可用；要周期刷新请在能建任务的环境重跑本命令。",
                  file=sys.stderr)
            return 0
        print(f"  定时任务 {task}：每 {interval} 分钟（仅登录时、隐藏窗口、无 token）")
    else:
        print(f"  定时任务 {task}：[干跑] 会创建（每 {interval} 分钟，仅登录时，无 token）")
    return 0


def install_vbs(board_dir: str, apply: bool) -> int:
    src = os.path.join(SKILL_ROOT, "scripts", "refresh.vbs")
    dst = os.path.join(board_dir, "refresh.vbs")
    if not os.path.isfile(src):
        print(f"  缺 refresh.vbs 源：{src}", file=sys.stderr)
        return 3
    if apply:
        try:
            shutil.copyfile(src, dst)
            print(f"  人工入口：{dst}（双击或页面按钮触发无黑窗重建）")
        except OSError as e:
            print(f"  复制 refresh.vbs 失败：{e}", file=sys.stderr)
            return 3
    else:
        print(f"  人工入口：[干跑] 会复制 {dst}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="接上任务看板自动更新（钩子＋定时任务＋人工入口）")
    ap.add_argument("--repo-root", required=True)
    ap.add_argument("--config", required=True, help="板配置 board.config.json")
    ap.add_argument("--interval", type=int, default=30, help="定时任务间隔（分钟，默认 30）")
    ap.add_argument("--bg-refresh", action="store_true",
                    help="钩子升级为「打标记 ＋ 后台异步刷一次」（仍不阻塞 git，日志落 logs/board-hook.log）")
    ap.add_argument("--apply", action="store_true", help="真正落盘（默认干跑）")
    ap.add_argument("--remove", action="store_true", help="卸载（钩子停用、定时任务删除；vbs 保留）")
    a = ap.parse_args()

    repo_root = os.path.abspath(a.repo_root)
    if not os.path.isdir(repo_root) or not os.path.isdir(os.path.join(repo_root, ".git")):
        print(f"不是 git 仓：{repo_root}", file=sys.stderr)
        return 2
    if not os.path.isfile(a.config):
        print(f"板配置不存在：{a.config}", file=sys.stderr)
        return 2
    cfg = config.load(a.config)
    problems = config.validate(cfg)
    if problems:
        print("板配置不合规：", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 2
    board_dir = config.board_dir(repo_root, cfg)
    task_name = cfg.get("name") or "board"
    hooks_dir = active_hooks_dir(repo_root)

    print(f"生效 hooks 目录：{hooks_dir}")
    print(f"板目录：{board_dir}")
    rc = 0
    rc |= install_hooks(repo_root, hooks_dir, a.apply, a.bg_refresh)
    if not a.remove:
        bat = _write_task_bat(board_dir, repo_root, os.path.abspath(a.config), a.apply,
                              a.interval)
        rc |= install_task(repo_root, os.path.abspath(a.config), task_name, a.interval, a.apply, bat)
        rc |= install_vbs(board_dir, a.apply)
    else:
        t = SCHTASK_PREFIX + task_name
        if a.apply:
            if shutil.which("schtasks") is None:
                # #25：同安装腿，缺件降级；非 Windows 没有任务可删，钩子停用照常完成。
                print(f"  ⚠ 定时任务 {t} 跳过删除：本机没有 schtasks（非 Windows）")
            else:
                r = subprocess.run(["schtasks", "/Delete", "/TN", t, "/F"],
                                   capture_output=True, text=True, check=False)
                print(f"  定时任务 {t}：{'已删除' if r.returncode == 0 else '删除失败'}")
        else:
            print(f"  定时任务 {t}：[干跑] 会删除")
    if not a.apply:
        print("\n干跑结束；要落盘加 --apply")
    return rc


if __name__ == "__main__":
    sys.exit(main())
