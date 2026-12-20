#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G1/G6 Registry 生成器（生成物，禁手改输出）。

读入：仓根 registry.json（技能）＋ docs/governance/domains/<域>/rules/*.md 的 frontmatter
    ＋ docs/governance/agents/*.json（kind=agent 资产）＋ projects/<项目>/ 档案
    ＋ ADR-0062 保留的 security 四条 draft（登记册观察档）。
产出：docs/governance/registry/{rules,skills,projects,relations}.json。
校验：scripts/doctor.py 的 governance-registry 门（Schema、重复 ID、
悬空引用、孤儿规则、过期例外、非法状态跳转）只读这四份生成物。
"""

from __future__ import annotations

import hashlib
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GOV = os.path.join(ROOT, "docs", "governance")
OUT = os.path.join(GOV, "registry")


def sha(path: str) -> str | None:
    if not os.path.isfile(path):
        return None
    with open(path, "rb") as f:
        data = f.read()
    # 行尾归一（同 align-03 投影指纹口径）：CRLF/CR 与 LF 是同一内容，
    # 不归一则生成物摘要随 checkout 行尾变，主树与干净树之间永远震荡一轮。
    data = data.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(data).hexdigest()[:12]


def _scalar(raw: str):
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in ("'", '"'):
        return raw[1:-1]
    if raw.startswith("[") and raw.endswith("]"):
        inner = raw[1:-1].strip()
        if not inner:
            return []
        return [x.strip().strip("'\"") for x in inner.split(",") if x.strip()]
    return raw


def parse_frontmatter(path: str) -> dict:
    # 带 BOM 的规则文件（常见于 Windows 编辑器另存）首行是 \ufeff---，按 utf-8 读会解析不出 frontmatter，
    # 整条规则被静默漏登记；用 utf-8-sig 吞掉 BOM，正文其余不变。
    with open(path, encoding="utf-8-sig") as f:
        lines = f.read().splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    out = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" not in line:
            continue
        key, _, value = line.partition(":")
        out[key.strip()] = _scalar(value)
    return out


RULE_FIELDS = ("id", "kind", "title", "level", "domain", "class", "status",
               "version", "owner", "scope", "verification")
OPTIONAL_FIELDS = ("type", "supersedes", "references", "review_after", "agent", "delegation_chain")

# ADR-0062：security 四条 draft 留在登记册观察，不补正本、不撤登记、不升 active。
REGISTRY_ONLY_RULES = [
    {"id": rid, "kind": "rule", "title": title, "level": "L0", "domain": "security",
     "class": "safety", "status": "draft", "version": "0.1.0", "owner": "kai-mode",
     "scope": "global", "verification": "待验证：沙箱/钩子/网关强制证据"}
    for rid, title in [
        ("security-guardrail-001", "护栏：沙箱、工具白名单、凭证隔离"),
        ("security-scope-002", "权限：源系统透传、作用域令牌、逐事实授权"),
        ("security-policy-003", "策略：审批人、可承诺边界"),
        ("security-enforce-004", "执行点：调用前强制校验，放行/拦截/转人工"),
    ]
]


def load_rules() -> list:
    """规则正本 frontmatter 聚合；另收 ADR-0062 观察档与 kind=agent 资产。"""
    rules = []
    domains_dir = os.path.join(GOV, "domains")
    for domain in sorted(os.listdir(domains_dir)):
        rdir = os.path.join(domains_dir, domain, "rules")
        if not os.path.isdir(rdir):
            continue
        for name in sorted(os.listdir(rdir)):
            if not name.endswith(".md"):
                continue
            fm = parse_frontmatter(os.path.join(rdir, name))
            if not fm.get("id"):
                continue
            rec = {key: fm.get(key, domain if key == "domain" else "") for key in RULE_FIELDS}
            for key in OPTIONAL_FIELDS:
                if key in fm and fm[key] not in ("", None):
                    rec[key] = fm[key]
            rules.append(rec)
    rules.extend(REGISTRY_ONLY_RULES)
    agents_dir = os.path.join(GOV, "agents")
    if os.path.isdir(agents_dir):
        for name in sorted(os.listdir(agents_dir)):
            if not name.endswith(".json"):
                continue
            with open(os.path.join(agents_dir, name), encoding="utf-8") as f:
                rec = json.load(f)
            if isinstance(rec, dict) and rec.get("id"):
                rules.append(rec)
    return rules


STATUSES = ("adopted", "tailored", "exception", "not-applicable", "pending")


def load_projects() -> list:
    """项目档案聚合：只存指针与摘要，不复制正文。"""
    projects = []
    projects_dir = os.path.join(ROOT, "projects")
    if not os.path.isdir(projects_dir):
        return projects
    for pid in sorted(os.listdir(projects_dir)):
        pdir = os.path.join(projects_dir, pid)
        prof_path = os.path.join(pdir, "project-profile.json")
        if not os.path.isfile(prof_path):
            continue
        with open(prof_path, encoding="utf-8") as f:
            prof = json.load(f)
        counts = {}
        standards = os.path.join(pdir, "adopted-standards.md")
        if os.path.isfile(standards):
            with open(standards, encoding="utf-8") as f:
                for raw in f:
                    line = raw.strip()
                    if not line.startswith("|"):
                        continue
                    cells = [c.strip().strip("`").strip() for c in line.strip("|").split("|")]
                    if len(cells) > 1 and cells[1] in STATUSES:
                        counts[cells[1]] = counts.get(cells[1], 0) + 1
        entry = {
            "id": prof.get("id", pid),
            "pointer": prof.get("repo", ""),
            "summary": prof.get("summary", "G3 试点项目：自身接入"),
            "owner": prof.get("owner", ""),
            "agents": prof.get("agents", []),
            "write_owners": prof.get("write_owners", []),
            "single_thread_write": prof.get("single_thread_write", False),
            "adopted_standards": counts,
            "profile": f"projects/{pid}/project-profile.json",
        }
        nine = prof.get("nine_step_mapping")
        if nine:
            entry["nine_step_mapping"] = nine
        projects.append(entry)
    return projects


def main() -> int:
    reg = json.load(open(os.path.join(ROOT, "registry.json"), encoding="utf-8"))
    skills = []
    for s in reg["skills"]:
        p = os.path.join(ROOT, s["path"].replace("/", os.sep), "SKILL.md")
        skills.append(
            {
                "id": s["name"],
                "path": s["path"],
                "version": s.get("version", ""),
                "plugin": s.get("plugin", ""),
                "sha": sha(p),
            }
        )
    rules = load_rules()
    projects = load_projects()
    relations = [
        {"from": "security-guardrail-001", "to": "apps/skills/cast-route", "type": "enforced-by",
         "evidence": "observed（2026-12-18 核）：apps/skills/cast-route 硬规则只派已装成员、work 场景在干净副本跑、不落凭据、不钉模型（SKILL.md 硬规则）；route.py 仅校验成员在 installed 名单并原样转发中央库 cast.py，无沙箱/白名单/凭证隔离的机器强制，属人工约定"},
        {"from": "ui-tokens-001", "to": "apps/skills/board", "type": "verified-by", "evidence": "doctor board-tokens-sync"},
    ]
    os.makedirs(OUT, exist_ok=True)
    for name, obj in [("rules.json", rules), ("skills.json", skills),
                      ("projects.json", projects), ("relations.json", relations)]:
        p = os.path.join(OUT, name)
        with open(p, "w", encoding="utf-8", newline="") as f:
            json.dump(obj, f, ensure_ascii=False, indent=2)
            f.write("\n")
        print(f"{name} {len(obj)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
