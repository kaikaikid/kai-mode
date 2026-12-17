#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fork 登记校验：source.md 四件＋四处登记，逐项输出 PASS/FAIL，任一 FAIL rc=1。

用法：python skills/fork-skills/scripts/fork_registry_check.py --repo <仓根> --skill <技能名>
只读：不写任何文件。"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def check(repo: Path, skill: str) -> list[tuple[str, bool, str]]:
    rows: list[tuple[str, bool, str]] = []
    skill_dir = repo / "skills" / skill
    source = skill_dir / "references" / "source.md"
    rows.append(("fork 目录存在", skill_dir.is_dir(), str(skill_dir)))
    rows.append(("source.md 存在", source.is_file(), str(source)))
    text = source.read_text(encoding="utf-8") if source.is_file() else ""
    for label, pattern in (
        ("上游 repo+路径", r"mattpocock|kaikaikid|cathrynlavery|github|cursor/plugins"),
        ("基线 commit", r"\bcommit\b|[0-9a-f]{40}"),
        ("基线 hash", r"\bhash\b|[0-9a-f]{64}"),
        ("差异表", r"差异|deltas"),
        ("对账命令", r"check_upstream_drift|对账命令"),
    ):
        rows.append((label, bool(re.search(pattern, text, re.I)), "source.md"))
    reg = repo / "registry.json"
    try:
        data = json.loads(reg.read_text(encoding="utf-8"))
        names = {s.get("name") for s in data.get("skills", []) if isinstance(s, dict)}
    except (OSError, ValueError):
        names = set()
    rows.append(("registry.json 登记", skill in names, str(reg)))
    cap = repo / "manifests" / "capability-registry.json"
    try:
        caps = json.loads(cap.read_text(encoding="utf-8"))
        entries = [c for c in caps.get("capabilities", [])
                   if isinstance(c, dict) and c.get("id") == f"skill.{skill}"]
    except (OSError, ValueError):
        entries = []
    rows.append(("capability-registry 登记", bool(entries) and entries[0].get("path") == f"skills/{skill}/SKILL.md", str(cap)))
    pointers = (repo / "docs" / "method-pointers.md").read_text(encoding="utf-8") if (repo / "docs" / "method-pointers.md").is_file() else ""
    section = pointers.split("## 五、本仓自有件", 1)[-1] if "## 五、本仓自有件" in pointers else ""
    rows.append(("method-pointers 第五节", f"`{skill}`" in section, "docs/method-pointers.md"))
    gov = repo / "docs" / "governance" / "registry" / "skills.json"
    try:
        gov_rows = json.loads(gov.read_text(encoding="utf-8"))
        gov_ids = {g.get("id") for g in gov_rows if isinstance(g, dict)}
    except (OSError, ValueError):
        gov_ids = set()
    rows.append(("治理 skills.json 登记", skill in gov_ids, str(gov)))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--skill", required=True)
    a = ap.parse_args()
    rows = check(Path(a.repo).resolve(), a.skill)
    for name, ok, note in rows:
        print(f"  [{'OK' if ok else 'RED'}] {name} {note}")
    bad = [r for r in rows if not r[1]]
    print(f"fork-registry {a.skill}: {len(rows) - len(bad)}/{len(rows)} PASS rc={1 if bad else 0}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
