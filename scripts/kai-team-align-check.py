#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kai-team-align-check: flag stale names and unknown agent ids in live team docs.

Sources of truth:
  registry: kai-mode/adapters/role-person-ids.json (identity + status)
  docs:     Shared/kai-team/**/*.md, live files only

A line is exempt when it carries `canon:allow-retired`, or when it looks like
intentional history (mentions 退役/下线/历史/已清退/前任), or when the file is
historical (dated name, v2-/rendered/backup prefix, or archive/backups folder).
Whole files may also sit on the explicit ALLOWLIST below (each with a reason);
allowlisted files are reported, never silently skipped.

Also checks: teams/roster.md carries every registry agent id and points back
at the registry; TEAM.md carries no stale hand-copied seat count.
Exit 1 on any violation.

Usage:
  python scripts/kai-team-align-check.py [--root DIR] [--registry PATH] [--json]
  --root defaults to $KAI_TEAM_ROOT or ~/OpenBot/Shared/kai-team;
  --registry defaults to <repo>/adapters/role-person-ids.json.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

DATE_RE = re.compile(r"\d{4}-\d{2}(-\d{2})?|\d{8}")
HIST_NAME_RE = re.compile(
    r"legacy|snapshot|clearance|closure|trial-report|mapping-draft|audit"
    r"|^v2-|^rendered|^backup"
)
HIST_HEADER_RE = re.compile(
    r"superseded|历史件|本文件.{0,8}历史|historical|legacy snapshot"
)
AGENT_RE = re.compile(
    r"agent-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
)
PLACEHOLDER_RE = re.compile(r"\{\{[A-Z0-9_]+\}\}")
SPLIT_RE = re.compile(r"[（）()·\s]")
HISTORY_HINT = re.compile(r"退役|下线|历史|已清退|前任")
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "archive", "backups"}

# Explicit whole-file exemptions: historical snapshots / logs / archives that
# legitimately record who held a seat at that point in time. Prefix match on
# the forward-slash relative path; every entry states its reason.
ALLOWLIST = (
    ("egm-lens/", "历史提案与评审报告快照"),
    ("implementation-tickets/", "历史迁移票据记录"),
    ("memory-strength/", "历史问题日志"),
    ("ops-log/", "历史运维日志（按月归档）"),
    ("teams/member-prompts/", "已清退成员提示词存档件"),
    ("kai-mode-project-map.md", "时点项目图快照（变更流水含当时使用者）"),
    ("output-contract-lock.md", "时点锁定快照（含当时终审记录）"),
    ("stop-ledger.md", "停机台账（历史条目原文）"),
    ("roles/shaman-canon-note.md", "已退役席位 canon 存档注"),
    ("roles/参谋长", "已退役席位档案（文件名与旧 agent id 存档）"),
)
STALE_COUNT_PATTERNS = ("五常驻", "五名常驻", "转接五席")


def allow_reason(relpath):
    rel = relpath.replace("\\", "/")
    for prefix, reason in ALLOWLIST:
        if rel.startswith(prefix):
            return reason
    return None


def load_registry(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    retired, known_ids = set(), set()
    for entry in data.get("entries", []):
        agent_id = entry.get("openbot_agent_id")
        if agent_id:
            known_ids.add(agent_id)
        if entry.get("status") != "retired":
            continue
        name = entry.get("display_name") or ""
        for part in SPLIT_RE.split(name):
            part = part.strip()
            if part and not part.startswith("{{"):
                retired.add(part)
        retired.update(PLACEHOLDER_RE.findall(name))
    return retired, known_ids


def registry_entries(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f).get("entries", [])


def is_historical(relpath, header=""):
    parts = relpath.replace("\\", "/").split("/")
    if any(DATE_RE.search(p) for p in parts):
        return True
    if any(p.startswith(("rendered", "backup")) for p in parts):
        return True
    if any(p in ("archive", "backups") for p in parts):
        return True
    if HIST_NAME_RE.search(parts[-1]):
        return True
    return bool(HIST_HEADER_RE.search(header))


def scan(root, retired, known_ids):
    violations, allowlisted, scanned = [], [], 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if not name.endswith(".md"):
                continue
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, root)
            reason = allow_reason(rel)
            if reason:
                allowlisted.append({"file": rel.replace("\\", "/"), "reason": reason})
                continue
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read()
            if is_historical(rel, "\n".join(text.splitlines()[:12])):
                continue
            scanned += 1
            for lineno, line in enumerate(text.splitlines(), 1):
                if "canon:allow-retired" in line or HISTORY_HINT.search(line):
                    continue
                for term in retired:
                    if term in line:
                        violations.append((rel, lineno, "retired-name", term))
                for agent_id in AGENT_RE.findall(line):
                    if agent_id not in known_ids:
                        violations.append((rel, lineno, "unknown-agent-id", agent_id))
    return violations, allowlisted, scanned


def check_roster(root, entries):
    violations = []
    path = os.path.join(root, "teams", "roster.md")
    if not os.path.isfile(path):
        return [("teams/roster.md", 0, "roster-missing", "teams/roster.md 不存在")]
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    if "role-person-ids.json" not in text:
        violations.append(("teams/roster.md", 0, "roster-missing-pointer",
                           "roster 未指向 registry 正本 adapters/role-person-ids.json"))
    for entry in entries:
        agent_id = entry.get("openbot_agent_id")
        if agent_id and agent_id not in text:
            violations.append(("teams/roster.md", 0, "roster-missing-agent",
                               f"{entry.get('person_role_id')} 的 {agent_id} 不在 roster"))
    return violations


def check_team_counts(root):
    violations = []
    path = os.path.join(root, "TEAM.md")
    if not os.path.isfile(path):
        return violations
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    for lineno, line in enumerate(lines, 1):
        for pat in STALE_COUNT_PATTERNS:
            if pat in line and "canon:allow-retired" not in line:
                violations.append(("TEAM.md", lineno, "stale-count", pat))
    return violations


def audit(root, registry):
    retired, known_ids = load_registry(registry)
    violations, allowlisted, scanned = scan(root, retired, known_ids)
    violations = violations + check_roster(root, registry_entries(registry))
    violations = violations + check_team_counts(root)
    return {
        "ok": not violations,
        "root": root,
        "registry": registry,
        "scanned": scanned,
        "allowlisted": allowlisted,
        "violations": [
            {"file": v[0].replace("\\", "/"), "line": v[1], "kind": v[2], "match": v[3]}
            for v in violations
        ],
    }


def main():
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--root",
        default=os.environ.get(
            "KAI_TEAM_ROOT",
            os.path.join(os.path.expanduser("~"), "OpenBot", "Shared", "kai-team"),
        ),
    )
    parser.add_argument(
        "--registry",
        default=os.path.join(repo_root, "adapters", "role-person-ids.json"),
    )
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    report = audit(args.root, args.registry)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        for v in report["violations"]:
            print(f"{v['file']}:{v['line']}: {v['kind']}: {v['match']}")
        status = "PASS" if report["ok"] else "FAIL"
        print(f"kai-team-align-check: {status}（{len(report['violations'])} 处；"
              f"扫描 {report['scanned']} 件；allowlist {len(report['allowlisted'])} 件）")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
