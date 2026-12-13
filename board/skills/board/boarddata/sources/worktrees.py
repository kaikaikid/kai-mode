# -*- coding: utf-8 -*-
"""源：git worktree / 分支（施工中证据）。

有 `run-<run_id>` 分支 = 这条 run 有人正在施工；`travel/`、`exec/`、`land/` 是历史兼容前缀。
这是**最硬的施工中证据**：不依赖任何平台 API，只看本地 git。

注意：票号从分支名的数字段里取（`<前缀><票号>-*`），而执行内核现行分支是
`run-<run_id>`（`engine/coding/worktree.py` 的 `branch_name`），run_id 不带票号——
这类分支因此只作「有活」信号，票据身份由 `coding-runs` 源（读 `.coding/runs/*/state.json`）给。
"""
from __future__ import annotations

import os
import re
import subprocess

from ..uids import issue_uid

EXEC = re.compile(r"^(?P<prefix>.+?)/(?P<num>\d+)(?:[-_].*)?$")

# 执行内核现行分支前缀的**正本**在 engine/coding/worktree.py 的 BRANCH_PREFIX。
# 看板是独立发布件，装到用户仓库里时没有 engine/，所以这里只能留一份**镜像**，
# 由 scripts/tests/test_branch_naming.py 断言两边一致——谁改一处漏一处，测试直接红。
KERNEL_BRANCH_PREFIX = "run-"

# 老仓库历史兼容前缀（内核不再新建）。travel/ 引擎至今仍认，用于老 run 收口。
LEGACY_BRANCH_PREFIXES = ("travel/", "exec/", "land/")

# 默认前缀：内核现行在前，历史兼容在后。
DEFAULT_BRANCH_PREFIXES = (KERNEL_BRANCH_PREFIX, *LEGACY_BRANCH_PREFIXES)


def _worktrees(repo_root: str) -> list[str]:
    """→ 分支名列表（detached 的跳过）。"""
    try:
        out = subprocess.run(
            ["git", "-C", repo_root, "worktree", "list", "--porcelain"],
            capture_output=True, text=True, timeout=20, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if out.returncode != 0:
        return []
    branches = []
    for line in out.stdout.splitlines():
        if line.startswith("branch refs/heads/"):
            branches.append(line[len("branch refs/heads/"):].strip())
    return branches


def _local_branches(repo_root: str) -> list[str]:
    try:
        out = subprocess.run(
            ["git", "-C", repo_root, "for-each-ref", "--format=%(refname:short)",
             "refs/heads"],
            capture_output=True, text=True, timeout=20, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    return [l.strip() for l in out.stdout.splitlines() if l.strip()] if out.returncode == 0 else []


def _branch_dates(repo_root: str) -> dict[str, str]:
    """分支名 → 最后一次提交时间（ISO）。

    没有这一发，残留分支的票会被写成「本轮刚刚更新」，停滞判定就永远看不见它——
    2026-10-26 口径刀就是为这个补的。一次 for-each-ref 全取，不按分支逐发。
    """
    try:
        out = subprocess.run(
            ["git", "-C", repo_root, "for-each-ref",
             "--format=%(refname:short)%09%(committerdate:iso8601-strict)",
             "refs/heads"],
            capture_output=True, text=True, timeout=20, check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0,
        )
    except (OSError, subprocess.SubprocessError):
        return {}
    if out.returncode != 0:
        return {}
    dates: dict[str, str] = {}
    for line in out.stdout.splitlines():
        name, _, when = line.partition("\t")
        if name.strip():
            dates[name.strip()] = when.strip()
    return dates


def collect(cfg: dict, ctx: dict) -> dict:
    repo_root = ctx["repo_root"]
    raw = cfg.get("branch_prefixes")
    if raw is None:
        raw = cfg.get("branch_prefix") or DEFAULT_BRANCH_PREFIXES
    prefixes = [raw] if isinstance(raw, str) else [str(x) for x in raw]
    names = set(_worktrees(repo_root)) | set(_local_branches(repo_root))
    if not names:
        return {"flights": [], "schedules": [], "status": "fail",
                "detail": "git 不可用或读不到分支（该源只在本地生效）"}
    dates = _branch_dates(repo_root)

    hit = [b for b in sorted(names) if any(b.startswith(x) for x in prefixes)]
    flights = []
    for b in hit:
        m = EXEC.match(b)
        if m:
            num = m.group("num")
            flights.append({
                "uid": issue_uid(ctx.get("repo"), num),
                "ticket": f"#{num}",
                "title": "",          # 由其他源补；这里只贡献证据
                "labels": [],
                "closed": False,
                "last_comment": "",
                "table_note": "",
                "branches": [b],
                "assignee": "",
                "milestone": "",
                "url": "",
                "owner": "",
                "persona": "",
                "planned": False,
                "updated_at": dates.get(b, ""),   # 分支最后提交＝这张票真正动过的时刻
                "source": "git-worktrees",
                "kind": "task",
            })
            continue
        # 执行内核现行分支 run-<run_id> 不带票号，票号正则永远匹配不上。
        # 2026-12-02 之前这里直接 continue：detail 照样说「N 个施工中分支」，
        # 卡片却一条都没有——施工中证据整段被静默吞掉。
        # 现在补一条无票号证据：uid 与 coding-runs 源同形（run:<run_id>），
        # 该 run 有 state.json 时两边自动合并成一条，没有时也能单独显示"有人在施工"。
        if b.startswith(KERNEL_BRANCH_PREFIX):
            run_id = b[len(KERNEL_BRANCH_PREFIX):]
            if not run_id:
                continue
            flights.append({
                "uid": f"run:{run_id}",
                "ticket": "",     # 票号身份由 coding-runs 给；这里只贡献"有活"证据
                "title": "",
                "labels": [],
                "closed": False,
                "last_comment": "",
                "table_note": "",
                "branches": [b],
                "assignee": "",
                "milestone": "",
                "url": "",
                "owner": "",
                "persona": "",
                "planned": False,
                "updated_at": dates.get(b, ""),
                "source": "git-worktrees",
                "kind": "task",
            })
    return {"flights": flights, "schedules": [], "status": "ok",
            "detail": (f"{len(flights)} 条施工中证据（{len(hit)} 个分支）"
                       if flights else ("无施工中分支" if not hit else
                                        f"{len(hit)} 个分支均无法识别为证据"))}
