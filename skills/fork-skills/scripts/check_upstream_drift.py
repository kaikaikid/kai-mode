#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""只读上游漂移报告：读 source.md 基线 → gh/本机副本取当前 → 出差异与四选一建议。

用法：python skills/fork-skills/scripts/check_upstream_drift.py --repo <仓根> --skill <名> [--report-only]
脚本绝不写文件；--report-only 是默认且唯一行为（保留参数便于调用方明确只读）。"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

CHOICES = [
    "并入上游改动",
    "只记不并（写 source.md 待办行，本脚本不写）",
    "本仓版覆盖上游记录（升 version 后更新基线）",
    "暂缓",
]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _extract(source_text: str) -> dict:
    commit = re.search(r"\bcommit\b[^\n]*?([0-9a-f]{7,40})", source_text, re.I)
    sha = re.search(r"\bhash\b[^\n]*?([0-9a-f]{64,})", source_text, re.I)
    repo = re.search(r"(?:repo|仓库|上游)[^\n]*?([\w.-]+/[\w.-]+)", source_text, re.I)
    return {"commit": commit.group(1) if commit else "", "hash": sha.group(1) if sha else "",
            "repo": repo.group(1) if repo else ""}


def _gh_head(repo: str, path: str) -> tuple[str, str]:
    url = f"repos/{repo}/commits?path={path}&per_page=1"
    try:
        p = subprocess.run(["gh", "api", url], capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError) as exc:
        return "", f"gh 调用失败：{exc}"
    if p.returncode != 0:
        return "", f"gh rc={p.returncode}：{(p.stderr or p.stdout).strip()[:120]}"
    try:
        data = json.loads(p.stdout)
        sha = data[0]["sha"] if isinstance(data, list) and data else ""
        return sha, "" if sha else "gh 返回空 commit 列表"
    except (ValueError, KeyError, IndexError) as exc:
        return "", f"gh 输出解析失败：{exc}"


def _local_upstream(repo_root: Path, skill: str) -> str:
    candidates = [
        repo_root.parent / "skills-upstream" / "skills" / "productivity" / skill / "SKILL.md",
        repo_root.parent / "magpie" / "data" / "library" / "skills" / skill / "SKILL.md",
    ]
    for p in candidates:
        if p.is_file():
            return _sha256(p)
    return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--skill", required=True)
    ap.add_argument("--report-only", action="store_true")
    a = ap.parse_args()
    root = Path(a.repo).resolve()
    source = root / "skills" / a.skill / "references" / "source.md"
    if not source.is_file():
        print(f"[RED] 缺 source.md：{source}；无法对账")
        return 1
    base = _extract(source.read_text(encoding="utf-8"))
    print(f"fork: {a.skill}")
    print(f"基线：repo={base['repo'] or '未取到'} commit={base['commit'][:12] or '未取到'} hash={base['hash'][:16] or '未取到'}")
    if not base["commit"] or not base["hash"]:
        print("[RED] 基线不完整；按判据必须写「基线缺失，无法对账」，不猜差异")
        print("建议：" + " / ".join(CHOICES))
        return 1
    upstream_path = "skills/productivity/" + a.skill
    head, err = _gh_head(base["repo"], upstream_path) if base["repo"] else ("", "repo 未取到")
    local_sha = _local_upstream(root, a.skill)
    if head:
        print(f"上游当前 commit：{head[:12]}（gh 实测）")
    elif local_sha:
        print(f"上游当前 hash：{local_sha[:16]}（gh 不可用，退本机副本：{err}）")
    else:
        print(f"[未取到上游当前状态] {err}；本机副本也没有，差异不可判定")
    changed = bool(head) and head != base["commit"]
    print("差异报告：" + ("上游有新增/改动，需对照本仓 fork 件逐段看；" if changed else "按基线 commit 未见上游新提交；") +
          "本仓差异见表 source.md，自动化不判断语义是否应并入")
    print("建议选项卡：" + " | ".join(CHOICES) + "（恰好一个推荐排首位、留自由输入口；本次只读不改文件）")
    print("rc=0 表示报告生成，不代表无差异；check 绝不自动合并")
    return 0


if __name__ == "__main__":
    sys.exit(main())
