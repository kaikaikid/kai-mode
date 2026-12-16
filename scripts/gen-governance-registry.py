#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G1/G6 最小 Registry 生成器（生成物，禁手改输出）。

读入：仓根 registry.json（43 技能）＋ ui/tokens.css（令牌门禁种子）
    ＋ docs/governance/ 下的人审增量（当前无）。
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
        return hashlib.sha256(f.read()).hexdigest()[:12]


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
    rules = [
        {
            "id": "ui-tokens-001",
            "kind": "rule",
            "title": "令牌唯一源 ui/tokens.css",
            "level": "L1",
            "domain": "design-ui",
            "class": "invariant",
            "status": "active",
            "version": "1.0.0",
            "owner": "kai-mode",
            "scope": "global",
            "verification": "doctor board-tokens-sync + scripts/sync_board_tokens.py --check",
        },
        # G2 阶段 B：design-ui 与 code-quality 两域真规则（正文在
        # docs/governance/domains/<域>/rules/，frontmatter 只在此登记指针级字段）。
        {
            "id": "design-ui-page-spec-002",
            "kind": "rule",
            "title": "页面规格 page-spec v0（信封 + 通用区块 + 四原型白名单）",
            "level": "L1",
            "domain": "design-ui",
            "class": "invariant",
            "status": "active",
            "version": "1.0.0",
            "owner": "kai-mode",
            "scope": "global",
            "verification": "scripts/render_page_spec.py --check",
        },
        {
            "id": "design-ui-no-bare-003",
            "kind": "rule",
            "title": "规格与页面禁裸值（色值与字号只用令牌）",
            "level": "L1",
            "domain": "design-ui",
            "class": "invariant",
            "status": "active",
            "version": "1.0.0",
            "owner": "kai-mode",
            "scope": "global",
            "verification": "scripts/render_page_spec.py 校验 + doctor machine-path/ui-dangling-tokens",
        },
        {
            "id": "design-ui-a11y-004",
            "kind": "rule",
            "title": "可访问性走令牌（对比度以令牌值为准）",
            "level": "L2",
            "domain": "design-ui",
            "class": "default",
            "status": "trial",
            "version": "0.1.0",
            "owner": "kai-mode",
            "scope": "global",
            "verification": "待补：对比度脚本读数（AA 4.5:1 正文）",
        },
        {
            "id": "code-quality-registry-001",
            "kind": "rule",
            "title": "注册表单一源（registry.json 只一份）",
            "level": "L1",
            "domain": "code-quality",
            "class": "invariant",
            "status": "active",
            "version": "1.0.0",
            "owner": "kai-mode",
            "scope": "global",
            "verification": "doctor registry-file/registry-fields/plugin-manifest",
        },
        {
            "id": "code-quality-frontmatter-002",
            "kind": "rule",
            "title": "frontmatter 八字段顺序固定",
            "level": "L1",
            "domain": "code-quality",
            "class": "invariant",
            "status": "active",
            "version": "1.0.0",
            "owner": "kai-mode",
            "scope": "global",
            "verification": "doctor skill-frontmatter/frontmatter-yaml",
        },
        {
            "id": "code-quality-machine-path-003",
            "kind": "rule",
            "title": "正文与脚本禁机器绝对路径",
            "level": "L1",
            "domain": "code-quality",
            "class": "invariant",
            "status": "active",
            "version": "1.0.0",
            "owner": "kai-mode",
            "scope": "global",
            "verification": "doctor machine-path",
        },
        {
            "id": "design-ui-astryx-flow-005",
            "kind": "rule",
            "title": "工作台默认流程为 astryx（建项目→生成→单文件→发布）",
            "level": "L1",
            "domain": "design-ui",
            "class": "decision",
            "status": "active",
            "version": "1.0.0",
            "owner": "kai-mode",
            "scope": "global",
            "verification": "skills/ui-workbench-astryx/SKILL.md 流程 + astryx doctor --built 0 fail",
        },
        {
            "id": "code-quality-generated-004",
            "kind": "rule",
            "title": "生成物禁手改（Registry 与锁文件）",
            "level": "L1",
            "domain": "code-quality",
            "class": "invariant",
            "status": "active",
            "version": "1.0.0",
            "owner": "kai-mode",
            "scope": "global",
            "verification": "doctor governance-registry + plugin-check 锁比对",
        },
        {
            "id": "documentation-adr-gates-001",
            "kind": "rule",
            "title": "ADR 三门槛（难逆转／无上下文会困惑／真权衡，三条同时满足才写）",
            "level": "L2",
            "domain": "documentation",
            "class": "default",
            "status": "active",
            "version": "1.0.0",
            "owner": "kai-mode",
            "scope": "global",
            "verification": "人审三问；ADR 正文须有 ## Status 小节，机检 scripts/gen-adr-index.py --check",
        }
    ]
    for rid, title in [
        ("security-guardrail-001", "护栏：沙箱、工具白名单、凭证隔离"),
        ("security-scope-002", "权限：源系统透传、作用域令牌、逐事实授权"),
        ("security-policy-003", "策略：审批人、可承诺边界"),
        ("security-enforce-004", "执行点：调用前强制校验，放行/拦截/转人工"),
    ]:
        rules.append(
            {
                "id": rid,
                "kind": "rule",
                "title": title,
                "level": "L0",
                "domain": "security",
                "class": "safety",
                "status": "draft",
                "version": "0.1.0",
                "owner": "kai-mode",
                "scope": "global",
                "verification": "待验证：沙箱/钩子/网关强制证据",
            }
        )
    projects = [
        {
            "id": "kai-mode",
            "pointer": "D:/kaikaikid/tools/kai-mode",
            "summary": "G3 试点项目：自身接入",
            "adopted_standards": "pending",
        }
    ]
    relations = [
        {"from": "security-guardrail-001", "to": "skills/cast-route", "type": "enforced-by", "evidence": "待补"},
        {"from": "ui-tokens-001", "to": "skills/board", "type": "verified-by", "evidence": "doctor board-tokens-sync"},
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
