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

Anti-drift guards (2026-12-20, task-20261220-align-02):
  coverage:    every registry active entry must appear (display name /
               person_role_id / agent id) in TEAM.md, kai-mode-tool-map.md,
               permission-matrix.md and teams/roster.md;
  seat-count:  any "N席/N常驻" number must equal the registry active count
               (canon-marked lines exempt);
  ambiguous:   a line naming an active person together with 退役/下线 and
               no canon marker is flagged (misattributed-retirement guard);
  old-title:   retired titles (参谋长) used as current titles are flagged
               (canon-marked lines and historical files exempt).
Also checks: teams/roster.md carries every registry agent id and points back
at the registry.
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
AMBIGUOUS_RE = re.compile(r"退役|下线")
OLD_TITLES = ("参谋长",)
# 2026-12-20 v5 改名：参谋是现行职务词，不得进入 OLD_TITLES（只退役参谋长）。
CURRENT_TITLES = ("参谋",)
COUNT_RE = re.compile(
    r"(?<![0-9A-Za-z])([0-9]+|[一二两三四五六七八九十]{1,3})\s*(?:名|个)?\s*(?:席|常驻)"
)
CN_NUM = {"一": 1, "二": 2, "两": 2, "三": 3, "四": 4, "五": 5,
          "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
COVERAGE_FILES = ("TEAM.md", "kai-mode-tool-map.md",
                  "permission-matrix.md", "teams/roster.md")
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "archive", "backups"}

# Explicit whole-file exemptions: historical snapshots / logs / archives that
# legitimately record who held a seat at that point in time. Prefix match on
# the forward-slash relative path; every entry states its reason.
ALLOWLIST = (
    ("dna-audit/", "历史交付核验记录（含当时处置与人员指派）"),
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

def parse_count(raw):
    if raw.isdigit():
        return int(raw)
    if "十" not in raw:
        return CN_NUM.get(raw)
    head, _, tail = raw.partition("十")
    tens = CN_NUM.get(head, 1) if head else 1
    ones = CN_NUM.get(tail, 0) if tail else 0
    return tens * 10 + ones


def entry_tokens(entry):
    """Identity tokens that prove an entry is mentioned: display-name parts,
    person_role_id, agent id (any one counts)."""
    toks = []
    disp = entry.get("display_name") or ""
    toks.append(disp)
    toks.extend(part.strip() for part in SPLIT_RE.split(disp))
    toks.append(entry.get("person_role_id") or "")
    toks.append(entry.get("openbot_agent_id") or "")
    return [t for t in dict.fromkeys(toks) if t and len(t) >= 2]


def active_name_tokens(entries):
    toks = set()
    for entry in entries:
        if entry.get("status") != "active":
            continue
        toks.update(entry_tokens(entry))
    return toks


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


def scan(root, retired, known_ids, active_tokens=(), active_count=None):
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
                if "canon:allow-retired" in line:
                    continue
                if AMBIGUOUS_RE.search(line):
                    for tok in sorted(active_tokens):
                        if tok in line:
                            violations.append(
                                (rel, lineno, "ambiguous-retired", tok))
                            break
                for title in OLD_TITLES:
                    if title in line:
                        violations.append((rel, lineno, "old-title", title))
                if active_count is not None:
                    for m in COUNT_RE.finditer(line):
                        if parse_count(m.group(1)) != active_count:
                            violations.append(
                                (rel, lineno, "stale-count", m.group(0).strip()))
                if HISTORY_HINT.search(line):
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


def check_coverage(root, entries):
    violations = []
    actives = [e for e in entries if e.get("status") == "active"]
    for rel in COVERAGE_FILES:
        path = os.path.join(root, rel)
        if not os.path.isfile(path):
            violations.append((rel, 0, "coverage-missing-file", f"{rel} 不存在"))
            continue
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
        for entry in actives:
            if not any(tok in text for tok in entry_tokens(entry)):
                violations.append(
                    (rel, 0, "coverage-missing",
                     entry.get("person_role_id") or entry.get("display_name") or "?"))
    return violations


def audit(root, registry):
    assert not (set(CURRENT_TITLES) & set(OLD_TITLES)), "现行职务词与退役头衔不可交叠"
    entries = registry_entries(registry)
    retired, known_ids = load_registry(registry)
    actives = [e for e in entries if e.get("status") == "active"]
    violations, allowlisted, scanned = scan(
        root, retired, known_ids, active_name_tokens(entries), len(actives))
    violations = violations + check_roster(root, entries)
    violations = violations + check_coverage(root, entries)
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
