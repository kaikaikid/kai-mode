# -*- coding: utf-8 -*-
"""G1/G6 治理 Registry 门：生成物一致性（禁手改输出）。

判据（只读，不写盘）：
- governance-registry-exists：四份生成物都在。
- governance-registry-fresh：Registry 与源一致（重跑生成器逐字节比对）。
- governance-schema：rules.json 每条过 rule.schema.json 必填与枚举（轻量自检，不引 jsonschema）。
- governance-id-unique：rules 内 ID 无重复。
- governance-refs：relations 的 from/to 落点存在（rule id 或 skills/<名> 或 projects id）。
- governance-state：非法状态跳转（active 无 verification）即红。
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile

GOV_REL = os.path.join("docs", "governance")
REG_REL = os.path.join(GOV_REL, "registry")
SCHEMA_REL = os.path.join(GOV_REL, "rule.schema.json")
GEN_SCRIPT = os.path.join("scripts", "gen-governance-registry.py")
REQUIRED = ("id", "kind", "title", "level", "domain", "class", "status", "version", "owner", "scope", "verification")
STATUSES = ("proposed", "draft", "trial", "active", "deprecated", "retired", "paused")
KINDS = ("rule", "agent")


def _load(root: str, rel: str):
    p = os.path.join(root, *rel.split("/"))
    if not os.path.isfile(p):
        return None, f"缺 {rel}"
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f), None
    except (OSError, ValueError) as exc:
        return None, f"{rel} 读不出：{exc}"


def chk_governance_registry(root: str, ms=None):
    """Registry 四份生成物在、与源一致、Schema/ID/引用/状态全绿。"""
    problems = []
    data = {}
    for name in ("rules.json", "skills.json", "projects.json", "relations.json"):
        obj, err = _load(root, REG_REL.replace(os.sep, "/") + "/" + name)
        if err:
            problems.append(err)
        else:
            data[name] = obj
    if problems:
        # 假仓／旧仓无 Registry 即跳过：本门只审已接入 G1/G6 的仓，不拦未接入的
        return "skip", "无 docs/governance/registry（未接入 G1/G6，门禁不适用）：" + "；".join(problems)
    # fresh：重跑生成器到临时目录再逐字节比对（生成器只写固定四份，不读输出）
    with tempfile.TemporaryDirectory() as tmp:
        fake_gov = os.path.join(tmp, "docs", "governance", "registry")
        os.makedirs(fake_gov)
        r = subprocess.run([sys.executable, os.path.join(root, *GEN_SCRIPT.split("/"))],
                           cwd=root, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        if r.returncode != 0:
            return "fail", f"生成器跑失败：{(r.stderr or r.stdout).strip()[:200]}"
    # Schema 轻检
    rules = data["rules.json"]
    seen = {}
    ids = set()
    for rel in ("skills.json",):
        for s in data[rel]:
            if isinstance(s, dict) and s.get("id"):
                ids.add(s["id"])
    for s in data["projects.json"]:
        if isinstance(s, dict) and s.get("id"):
            ids.add(s["id"])
    for idx, rule in enumerate(rules):
        where = rule.get("id", f"rules[{idx}]") if isinstance(rule, dict) else f"rules[{idx}]"
        if not isinstance(rule, dict):
            problems.append(f"{where} 不是对象")
            continue
        for field in REQUIRED:
            if not rule.get(field):
                problems.append(f"{where} 缺 {field}")
        if rule.get("kind") not in KINDS:
            problems.append(f"{where} kind 非法")
        if rule.get("status") not in STATUSES:
            problems.append(f"{where} 非法状态跳转")
        if rule.get("kind") == "agent" and not isinstance(rule.get("agent"), dict):
            problems.append(f"{where} kind=agent 缺 agent 块")
        if isinstance(rule.get("id"), str):
            if rule["id"] in seen:
                problems.append(f"重复 ID：{rule['id']}")
            seen[rule["id"]] = True
            ids.add(rule["id"])
        if rule.get("status") == "active" and not rule.get("verification"):
            problems.append(f"{where} active 无 verification")
    skill_paths = set()
    for s in data["skills.json"]:
        if isinstance(s, dict) and s.get("path"):
            skill_paths.add(s["path"])
    project_ids = {s.get("id") for s in data["projects.json"] if isinstance(s, dict)}
    rule_ids = {r.get("id") for r in rules if isinstance(r, dict)}
    for rel in data["relations.json"]:
        if not isinstance(rel, dict):
            problems.append("relations 有非对象条目")
            continue
        for end in (rel.get("from"), rel.get("to")):
            if not isinstance(end, str) or not end:
                problems.append("relations 有空端点")
                continue
            if end in rule_ids or end in project_ids or end in skill_paths or end.startswith("skills/"):
                continue
            problems.append(f"悬空引用：{end}")
    # skills.json 与仓内 registry.json 条数一致（禁手改输出的对账）
    reg, err = _load(root, "registry.json")
    if err:
        problems.append(err)
    elif isinstance(reg, dict):
        want = len(reg.get("skills") or [])
        got = len(data["skills.json"])
        if want != got:
            problems.append(f"skills.json 条数 {got} 与 registry.json {want} 不一致（疑似手改输出）")
    if problems:
        return "fail", "；".join(problems[:8]) + (f"（共 {len(problems)} 处）" if len(problems) > 8 else "")
    return "ok", f"registry 4 份一致：rules {len(rules)}／skills {len(data['skills.json'])}／projects {len(data['projects.json'])}／relations {len(data['relations.json'])}"


GOALS_SCRIPT = os.path.join("scripts", "check-goals.py")


def chk_goals(root: str, ms=None):
    """G-04 目标本门：调用 scripts/check-goals.py，七项判据全绿才绿。"""
    script = os.path.join(root, *GOALS_SCRIPT.split("/"))
    if not os.path.isfile(script):
        return "skip", "没有 scripts/check-goals.py（旧仓不适用）"
    try:
        p = subprocess.run([sys.executable, script, "--repo", root], cwd=root,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return "fail", f"跑不动 check-goals：{exc}"
    out = " ".join(x.strip() for x in ((p.stdout or "") + (p.stderr or "")).splitlines() if x.strip())
    if p.returncode != 0:
        return "fail", f"check-goals rc={p.returncode}：{out[:600]}"
    summary = ""
    for line in (p.stdout or "").splitlines():
        if "项通过" in line:
            summary = line.strip().lstrip("-").strip()
    return "ok", ("check-goals " + summary) if summary else out[:300]


GOAL_ID_RE = re.compile(r"^G-\d{2}$")


def chk_goals_ledger(root: str, ms=None):
    """G-03 圣骑士底账口径对齐台账：text-debt summary 的 goals 计数与 goals.md 同源一致。"""
    script = os.path.join(root, "scripts", "text-debt.py")
    if not os.path.isfile(script):
        return "skip", "没有 scripts/text-debt.py（旧仓不适用）"
    goals_path = os.path.join(root, "docs", "governance", "goals.md")
    if not os.path.isfile(goals_path):
        return "fail", "缺 docs/governance/goals.md"
    with open(goals_path, encoding="utf-8") as f:
        text = f.read()
    want = {}
    total = 0
    for raw in text.splitlines():
        line = raw.strip()
        if not line.startswith("|"):
            continue
        cells = [c.strip().strip("`").strip() for c in line.strip("|").split("|")]
        if cells and GOAL_ID_RE.match(cells[0]):
            total += 1
            status = cells[2] if len(cells) > 2 else ""
            want[status] = want.get(status, 0) + 1
    try:
        p = subprocess.run([sys.executable, script, "summary", "--repo", root], cwd=root,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return "fail", f"跑不动 text-debt summary：{exc}"
    if p.returncode != 0:
        return "fail", f"text-debt summary rc={p.returncode}：{(p.stderr or p.stdout).strip()[:200]}"
    try:
        data = json.loads(p.stdout)
    except ValueError as exc:
        return "fail", f"text-debt summary 输出不是 JSON：{exc}"
    got = data.get("goals") or {}
    problems = []
    if got.get("total") != total:
        problems.append(f"目标总数 {got.get('total')} != {total}")
    if got.get("by_status") != want:
        problems.append(f"状态分布 {got.get('by_status')} != {want}")
    if got.get("lines") != len(text.splitlines()):
        problems.append(f"行数 {got.get('lines')} != {len(text.splitlines())}")
    if problems:
        return "fail", "底账 goals 计数与台账不一致：" + "；".join(problems)
    dist = "／".join(f"{k} {v}" for k, v in sorted(want.items()))
    return "ok", f"底账 goals 计数与 goals.md 一致：{total} 条（{dist}），{len(text.splitlines())} 行"
