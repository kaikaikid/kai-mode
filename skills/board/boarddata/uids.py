# -*- coding: utf-8 -*-
"""flight uid 的唯一生成处。

为什么集中：uid 是跨源合并的主键（``flight.uid`` 是 PRIMARY KEY，写入走
``ON CONFLICT(uid) DO UPDATE``）。四个源都会为同一张票出记录——看板卡片、
任务表、施工分支、票面——它们必须算出**同一个** uid 才会合并成一张卡。

多仓库板的硬约束：两个仓库各有 #12 时，裸 ``issue:12`` 会互相覆盖，后采集的
把前一个悄悄顶掉。所以 uid 必须带仓库前缀：``issue:<owner>/<name>#<号>``。

仓库前缀缺失时（老配置、单仓无 remote）退回 ``issue:<号>``，与历史数据兼容。
"""
from __future__ import annotations


def norm_repo(repo: str | None) -> str:
    """把各种写法的仓库标识收敛成 ``owner/name``。"""
    r = (repo or "").strip().rstrip("/")
    if not r:
        return ""
    if r.startswith("git@"):                       # git@github.com:owner/name.git
        r = r.split(":", 1)[1] if ":" in r else r
    elif "://" in r:                               # https://github.com/owner/name.git
        r = r.split("://", 1)[1]
        r = r.split("/", 1)[1] if "/" in r else r
    if r.endswith(".git"):
        r = r[:-4]
    if r.startswith("github.com/"):
        r = r[len("github.com/"):]
    return r.strip("/")


def issue_uid(repo: str | None, num) -> str:
    """票号 → flight uid。num 可为 ``12`` / ``'12'`` / ``'#12'``。"""
    n = str(num if num is not None else "").strip().lstrip("#").strip()
    if not n:
        return ""
    r = norm_repo(repo)
    return f"issue:{r}#{n}" if r else f"issue:{n}"


def repo_of_url(url: str | None) -> str:
    """``https://github.com/owner/name/issues/12`` → ``owner/name``。"""
    u = (url or "").strip()
    if "github.com/" not in u:
        return ""
    seg = u.split("github.com/", 1)[1].split("/")
    return "/".join(seg[:2]) if len(seg) >= 2 else ""


def short_repo(repo: str | None) -> str:
    """``owner/name`` → ``name``，给人面看。"""
    r = norm_repo(repo)
    return r.split("/")[-1] if r else ""
