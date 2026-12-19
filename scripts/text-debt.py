#!/usr/bin/env python3
"""text-debt —— 文本债务治理四步正本的第 1 步（Inventory 底账）。

口径正本：skills/gold/playbooks/text-debt.md
本脚本只做「底账」：把范围内每个文件的 path / bytes / lines 如实登记，一条一行 JSONL。
`opens`（第 2.5 步证据回填）与 `tier`（第 2 步分档回填）在底账阶段一律为 null —— 不猜、
不用零值兜底。

范围（口径正本原话）：
  skills/**/SKILL.md、docs/**/*.md、*.md 根文档、jobs/*.json
退役件另加 skills/.retired/**/SKILL.md（glob 的 * 不进 .retired 点目录，须显式列）；
本仓技能分顶层 skills/ 与插件存放（skills/、board/skills…），故 "*/skills/**/SKILL.md" 一并纳入；
两种形态是同一范围的等价写法，不是扩大范围。

用法：
  python scripts/text-debt.py inventory --repo <仓根>
  python scripts/text-debt.py inventory --repo . --out temp/text-debt.jsonl
  python scripts/text-debt.py inventory --repo . --paths a.md b.json   # 显式路径，缺件登记 missing

纪律：不删、不改任何正文；只出底账。
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

GLOBS = (
    "skills/**/SKILL.md",
    "skills/.retired/**/SKILL.md",
    "*/skills/**/SKILL.md",
    "docs/**/*.md",
    "*.md",
    "jobs/*.json",
)

SKIP_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", "temp"}
GOALS_REL = os.path.join("docs", "governance", "goals.md")
GOAL_ID_RE = re.compile(r"^G-\d{2}$")


def _rel(path: str, repo: str) -> str:
    return os.path.relpath(path, repo).replace(os.sep, "/")


def _count_lines(data: bytes) -> int:
    """行数按 splitlines 语义：末尾无换行也算一行；空文件 0 行。"""
    if not data:
        return 0
    return data.count(b"\n") + (0 if data.endswith(b"\n") else 1)


def _entry(path: str, repo: str) -> dict:
    """登记一条底账。缺件如实写 missing，不猜 bytes / lines。"""
    rel = _rel(path, repo)
    try:
        with open(path, "rb") as f:
            data = f.read()
    except OSError:
        return {"path": rel, "bytes": None, "lines": None,
                "opens": None, "tier": None, "status": "missing"}
    return {"path": rel, "bytes": len(data), "lines": _count_lines(data),
            "opens": None, "tier": None, "status": "present"}


def _walk_matches(repo: str, pattern: str) -> list[str]:
    """在 repo 下按 glob 语义收集匹配文件；跳过 SKIP_DIRS 与已落在跳过的目录内的路径。"""
    import glob

    hits: list[str] = []
    for p in glob.glob(os.path.join(repo, pattern), recursive=True):
        if not os.path.isfile(p):
            continue
        parts = _rel(p, repo).split("/")
        if any(part in SKIP_DIRS for part in parts[:-1]):
            continue
        hits.append(p)
    return hits


def collect(repo: str, extra_paths: list[str] | None = None) -> list[dict]:
    """收集底账条目，按 path 排序（稳定输出，便于 diff）。"""
    seen: dict[str, str] = {}
    for pattern in GLOBS:
        for p in _walk_matches(repo, pattern):
            seen.setdefault(_rel(p, repo), p)
    for raw in extra_paths or []:
        p = raw if os.path.isabs(raw) else os.path.join(repo, raw)
        seen[_rel(os.path.normpath(p), repo)] = os.path.normpath(p)
    return [_entry(seen[k], repo) for k in sorted(seen)]


def goals_summary(repo: str) -> dict:
    """与 docs/governance/goals.md 同源计数：目标条数、状态分布、行数。"""
    path = os.path.join(repo, GOALS_REL)
    out = {"source": "docs/governance/goals.md", "exists": os.path.isfile(path),
           "total": 0, "by_status": {}, "lines": 0}
    if not out["exists"]:
        return out
    with open(path, encoding="utf-8") as f:
        text = f.read()
    out["lines"] = len(text.splitlines())
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip().strip("`").strip() for c in line.strip("|").split("|")]
        if cells and GOAL_ID_RE.match(cells[0]):
            status = cells[2] if len(cells) > 2 else ""
            out["total"] += 1
            out["by_status"][status] = out["by_status"].get(status, 0) + 1
    return out


def cmd_inventory(args: argparse.Namespace) -> int:
    repo = os.path.abspath(args.repo)
    if not os.path.isdir(repo):
        print(f"仓根不存在：{repo}", file=sys.stderr)
        return 2
    entries = collect(repo, args.paths)
    payload = "".join(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n" for e in entries)

    if args.out:
        out = args.out if os.path.isabs(args.out) else os.path.join(repo, args.out)
        os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
        with open(out, "w", encoding="utf-8", newline="\n") as f:
            f.write(payload)
    else:
        sys.stdout.write(payload)

    present = sum(1 for e in entries if e["status"] == "present")
    missing = len(entries) - present
    total_bytes = sum(e["bytes"] or 0 for e in entries)
    print(f"底账：{len(entries)} 条 ｜ present {present} ｜ missing {missing} ｜ 共 {total_bytes} 字节"
          f"{' → ' + args.out if args.out else ''}", file=sys.stderr)
    # 缺件不是脚本失败：底账的职责就是如实登记，由人审决定下一步。
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    """底账摘要（JSON）：inventory 计数＋goals.md 同源计数。"""
    repo = os.path.abspath(args.repo)
    if not os.path.isdir(repo):
        print(f"仓根不存在：{repo}", file=sys.stderr)
        return 2
    entries = collect(repo)
    present = sum(1 for e in entries if e["status"] == "present")
    payload = {
        "inventory": {
            "entries": len(entries),
            "present": present,
            "missing": len(entries) - present,
            "bytes": sum(e["bytes"] or 0 for e in entries),
        },
        "goals": goals_summary(repo),
    }
    print(json.dumps(payload, ensure_ascii=False, sort_keys=True))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="文本债务治理 · 第 1 步底账（Inventory）")
    sub = ap.add_subparsers(dest="cmd", required=True)

    inv = sub.add_parser("inventory", help="登记底账（JSONL）")
    inv.add_argument("--repo", default=".", help="仓根，默认当前目录")
    inv.add_argument("--out", default="", help="写入文件；不给则打到 stdout")
    inv.add_argument("--paths", nargs="*", default=[], help="额外显式路径，缺件登记 missing")
    inv.set_defaults(func=cmd_inventory)

    summ = sub.add_parser("summary", help="底账摘要（inventory 计数＋goals.md 同源计数）")
    summ.add_argument("--repo", default=".", help="仓根，默认当前目录")
    summ.set_defaults(func=cmd_summary)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
