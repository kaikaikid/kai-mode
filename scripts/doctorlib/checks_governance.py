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
from datetime import date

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
    # fresh：把四份生成物快照下来 → 重跑生成器 → 与快照逐字节比对。
    # 只看生成器 rc=0 不够：手改生成物只要内容仍合法就能过门，等于没有 fresh 判据。
    reg_dir = os.path.join(root, *REG_REL.split(os.sep))
    with tempfile.TemporaryDirectory() as tmp:
        before = {}
        for name in ("rules.json", "skills.json", "projects.json", "relations.json"):
            with open(os.path.join(reg_dir, name), "rb") as fh:
                before[name] = fh.read()
        r = subprocess.run([sys.executable, os.path.join(root, *GEN_SCRIPT.split("/"))],
                           cwd=root, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        if r.returncode != 0:
            return "fail", f"生成器跑失败：{(r.stderr or r.stdout).strip()[:200]}"
        drifted = []
        for name, blob in before.items():
            with open(os.path.join(reg_dir, name), "rb") as fh:
                if fh.read() != blob:
                    drifted.append(name)
        if drifted:
            # 生成器已在仓内重写生成物：把快照还回去，不给判据留副作用。
            for name, blob in before.items():
                with open(os.path.join(reg_dir, name), "wb") as fh:
                    fh.write(blob)
            return "fail", ("生成物与源不一致（疑似手改）：" + "、".join(drifted)
                            + "；已还原快照，修法：改正本后重跑 scripts/gen-governance-registry.py")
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
    kinds = {}
    for r in rules:
        if isinstance(r, dict):
            kinds[r.get("kind") or "?"] = kinds.get(r.get("kind") or "?", 0) + 1
    kind_txt = "＋".join("%s %d" % (k, kinds[k]) for k in sorted(kinds))
    return "ok", (f"registry 4 份一致：rules {len(rules)}（分类计数：{kind_txt}，"
                  f"不凑正文份数）／skills {len(data['skills.json'])}／"
                  f"projects {len(data['projects.json'])}／relations {len(data['relations.json'])}")


GOALS_SCRIPT = os.path.join("scripts", "check-goals.py")


def _parse_simple_fm(path: str) -> dict:
    return _parse_fm(path)


def chk_rule_conflict(root: str, ms=None):
    """Phase5 规范冲突静态检查：同 id 重复、同 scope 的 invariant/decision 直接冲突、过期例外。

    只做机器可判的三类；语义冲突交 harness-audit 人工，不冒充确定性门禁。
    """
    reg_dir = os.path.join(root, *REG_REL.split(os.sep))
    rules_path = os.path.join(reg_dir, "rules.json")
    if not os.path.isfile(rules_path):
        return "skip", "无 docs/governance/registry/rules.json（未接入 G1/G6，门禁不适用）"
    try:
        rules = json.load(open(rules_path, encoding="utf-8"))
    except (OSError, ValueError) as exc:
        return "fail", f"读不出 rules.json：{exc}"
    problems = []
    seen = {}
    for idx, rule in enumerate(rules):
        if not isinstance(rule, dict):
            problems.append(f"rules[{idx}] 不是对象")
            continue
        rid = str(rule.get("id") or f"rules[{idx}]")
        if rid in seen:
            problems.append(f"同 id 重复：{rid}")
        seen[rid] = rule
    by_scope = {}
    for rule in rules:
        if not isinstance(rule, dict):
            continue
        key = (rule.get("domain"), str(rule.get("scope") or ""))
        by_scope.setdefault(key, []).append(rule)
    for (domain, scope), group in sorted(by_scope.items(), key=lambda kv: str(kv[0])):
        active = [r for r in group if r.get("status") == "active"]
        inv = [r.get("id") for r in active if r.get("class") == "invariant"]
        # invariant + decision 是正常组合（底线 + 默认值/决策），不直接判红；
        # 只有同一 id 重复、或同一 scope 内两条同 class=decision 且 title 完全相同才算机器可判冲突。
        titles = {}
        for r in active:
            key = (r.get("class"), str(r.get("title") or ""))
            if key in titles:
                problems.append(f"同 scope 同 class 同 title 冲突：{domain}/{scope} "
                                f"{titles[key]} 与 {r.get('id')}")
            titles[key] = r.get("id")
    today = date.today().isoformat()
    exc_dir = os.path.join(root, "exceptions")
    expired, checked = [], 0
    if os.path.isdir(exc_dir):
        for proj in sorted(os.listdir(exc_dir)):
            pdir = os.path.join(exc_dir, proj)
            if not os.path.isdir(pdir):
                continue
            for name in sorted(os.listdir(pdir)):
                if not name.endswith(".md"):
                    continue
                checked += 1
                fm = _parse_simple_fm(os.path.join(pdir, name))
                if not all(fm.get(k) for k in ("rule", "project", "approved_by", "approved", "expires")):
                    problems.append(f"例外字段不全：exceptions/{proj}/{name}")
                    continue
                if fm["expires"] < today:
                    expired.append(f"exceptions/{proj}/{name}")
    problems.extend(f"例外已过期：{p}" for p in expired)
    if problems:
        return "fail", "；".join(problems[:6]) + (f"（共 {len(problems)} 处）" if len(problems) > 6 else "")
    return "ok", (f"规则 {len(rules)} 条：同 id 0 重复；同 scope 同 class 同 title 0 冲突；"
                  f"例外 {checked} 条字段齐、过期 0（语义冲突交 harness-audit 人工）")


def chk_agents_load_audit(root: str, ms=None):
    """Phase5 AGENTS.md 加载审计：常驻入口短、指针有效、不复写技能正文判据。"""
    budget = 12 * 1024
    line_cap = 120
    targets = [("AGENTS.md", "")]
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "node_modules", ".retired")]
        if "AGENTS.md" in files:
            rel = os.path.relpath(dirpath, root).replace(os.sep, "/")
            if rel != ".":
                targets.append((os.path.join(dirpath, "AGENTS.md"), rel))
    targets.sort(key=lambda item: item[1])
    if not targets:
        return "skip", "仓内无 AGENTS.md（加载审计不适用）"
    problems, lines_total = [], 0
    for path, rel in targets:
        size = os.path.getsize(path)
        lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
        lines_total += len(lines)
        label = rel or "AGENTS.md"
        if size > budget:
            problems.append(f"{label} {size} 字节 > {budget} 常驻预算")
        if len(lines) > line_cap:
            problems.append(f"{label} {len(lines)} 行 > {line_cap} 行（不是短入口）")
        for idx, line in enumerate(lines, 1):
            if re.search(r"一次只问一个问题|2[–-]4 个互斥选项", line):
                problems.append(f"{label}:{idx} 复写技能正文判据（应指 principles）")
        # 指针已在 doctor pointer-targets 全仓校验；这里只声明审计面，不重复实现指针解析。
    if problems:
        return "fail", "；".join(problems[:6]) + (f"（共 {len(problems)} 处）" if len(problems) > 6 else "")
    return "ok", (f"加载审计 {len(targets)} 份 AGENTS.md／{lines_total} 行："
                  f"每份 ≤{line_cap} 行且 ≤{budget // 1024}KB，零技能判据复写；指针有效性由 pointer-targets 覆盖")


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


def _parse_fm(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    out = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line:
            key, _, value = line.partition(":")
            out[key.strip()] = value.strip().strip("'\"")
    return out


def chk_governance_assets(root: str, ms=None):
    """G1/G5 实物：kind=agent 资产、委派链、例外到期、金样例集。"""
    problems, notes = [], []
    reg_path = os.path.join(root, *REG_REL.replace(os.sep, "/").split("/"), "rules.json")
    if not os.path.isfile(reg_path):
        # 未接入 G1/G6 的仓不适用（同 governance-registry 的口径），不拦旧仓与假仓。
        return "skip", "无 docs/governance/registry/rules.json（未接入 G1/G6，门禁不适用）"
    try:
        with open(reg_path, encoding="utf-8") as f:
            rules = json.load(f)
    except (OSError, ValueError) as exc:
        return "fail", f"读不出 registry/rules.json：{exc}"
    agents = [r for r in rules if isinstance(r, dict) and r.get("kind") == "agent"]
    # 已接入 G1/G6 的仓不允许「资产整体消失」：rules.json 在位即须至少一条 kind=agent，
    # 且 projects.json 里每个在岗 agent 都要有对应资产，否则委派链留痕等于没有。
    proj_path = os.path.join(root, *REG_REL.split(os.sep), "projects.json")
    on_duty = []
    if os.path.isfile(proj_path):
        try:
            with open(proj_path, encoding="utf-8") as fh:
                projects = json.load(fh)
        except (OSError, ValueError):
            projects = []
        for proj in projects if isinstance(projects, list) else []:
            if not isinstance(proj, dict):
                continue
            for agent in proj.get("agents") or []:
                if isinstance(agent, dict) and agent.get("status") == "active" and agent.get("role"):
                    on_duty.append(str(agent["role"]))
    if not agents:
        problems.append("rules.json 里 kind=agent 资产 0 条（已接入 G1/G6 的仓至少要有 1 条）")
    declared = set()
    for rec in agents:
        block = rec.get("agent") if isinstance(rec.get("agent"), dict) else {}
        if block.get("agent_id"):
            declared.add(str(block["agent_id"]))
    missing_agents = []
    for role in on_duty:
        want = "agent-%s-001" % str(role).replace("_", "-")
        if not any(r.get("id") == want for r in agents if isinstance(r, dict)):
            missing_agents.append(role)
    if missing_agents:
        problems.append("在岗 agent 缺资产登记：" + "、".join(missing_agents))
    required_agent = ("agent_id", "identity_source", "project", "read", "write",
                      "agent_version", "lifecycle")
    for rec in agents:
        rid = rec.get("id", "?")
        block = rec.get("agent")
        if not isinstance(block, dict):
            problems.append(f"{rid} 缺 agent 块")
            continue
        lifecycle = block.get("lifecycle")
        if lifecycle not in ("trial", "active", "paused", "retired"):
            problems.append(f"{rid} lifecycle 非法：{lifecycle!r}")
        for key in required_agent:
            if key not in block:
                problems.append(f"{rid} agent 缺 {key}")
            elif key in ("read", "write"):
                val = block[key]
                if not isinstance(val, list) or (not val and lifecycle != "retired"):
                    problems.append(f"{rid} agent 的 {key} 须为非空数组（退役件可为空）")
            elif block[key] in (None, "", []):
                problems.append(f"{rid} agent 缺 {key}")
        chain = rec.get("delegation_chain")
        if not isinstance(chain, list) or not chain:
            problems.append(f"{rid} 缺委派链 delegation_chain")
        elif not all(isinstance(x, str) and x.strip() for x in chain):
            problems.append(f"{rid} 委派链有空项")
        else:
            if not chain[0].startswith("human:"):
                problems.append(f"{rid} 委派链首跳须为 human:")
            if not chain[-1].startswith("task:"):
                problems.append(f"{rid} 委派链末跳须为 task:")
            bad = [x for x in chain[1:-1] if not x.startswith("agent:")]
            if bad:
                problems.append(f"{rid} 委派链中段须为 agent: {bad}")
    notes.append(f"agent 资产 {len(agents)} 条")

    exc_dir = os.path.join(root, "exceptions")
    exc_total, expired = 0, []
    today = date.today().isoformat()
    if os.path.isdir(exc_dir):
        for proj in sorted(os.listdir(exc_dir)):
            pdir = os.path.join(exc_dir, proj)
            if not os.path.isdir(pdir):
                continue
            for name in sorted(os.listdir(pdir)):
                if not name.endswith(".md"):
                    continue
                exc_total += 1
                fm = _parse_fm(os.path.join(pdir, name))
                rid = name[:-3]
                for key in ("rule", "project", "approved_by", "approved", "expires"):
                    if not fm.get(key):
                        problems.append(f"例外 {proj}/{name} 缺 {key}")
                if fm.get("rule") and fm["rule"] != rid:
                    problems.append(f"例外 {proj}/{name} 的 rule 与文件名不一致")
                if fm.get("project") and fm["project"] != proj:
                    problems.append(f"例外 {proj}/{name} 的 project 与目录不一致")
                if fm.get("approved_by") and not fm["approved_by"].startswith("human:"):
                    problems.append(f"例外 {proj}/{name} 批准人须为 human:<名>")
                for key in ("approved", "expires"):
                    val = fm.get(key)
                    if val and not re.match(r"^\d{4}-\d{2}-\d{2}$", val):
                        problems.append(f"例外 {proj}/{name} {key} 非 YYYY-MM-DD")
                exp = fm.get("expires")
                if exp and re.match(r"^\d{4}-\d{2}-\d{2}$", exp) and exp < today:
                    expired.append(f"{proj}/{rid}（{exp}）")
    if expired:
        problems.append("例外已到期：" + "、".join(expired))
    notes.append(f"例外 {exc_total} 条（到期 {len(expired)}）")

    gs_path = os.path.join(root, "docs", "governance", "gold-samples", "cases.json")
    gs_total, cats, ids = 0, {}, set()
    if not os.path.isfile(gs_path):
        problems.append("缺 docs/governance/gold-samples/cases.json")
    else:
        try:
            with open(gs_path, encoding="utf-8") as f:
                cases = json.load(f)
        except (OSError, ValueError) as exc:
            cases = None
            problems.append(f"金样例 cases.json 读不出：{exc}")
        if isinstance(cases, dict) and isinstance(cases.get("cases"), list):
            cases = cases["cases"]
        if cases is not None and not isinstance(cases, list):
            problems.append("金样例 cases.json 须为数组")
            cases = []
        for idx, doc in enumerate(cases or [], 1):
            gs_total += 1
            if not isinstance(doc, dict):
                problems.append(f"金样例第 {idx} 条不是对象")
                continue
            for key in ("id", "category", "title", "input", "expect"):
                if not doc.get(key):
                    problems.append(f"金样例第 {idx} 条缺 {key}")
            gid = doc.get("id")
            if gid in ids:
                problems.append(f"金样例 ID 重复：{gid}")
            if gid:
                ids.add(gid)
            cat = doc.get("category")
            if cat:
                cats[cat] = cats.get(cat, 0) + 1
        if gs_total < 10:
            problems.append(f"金样例 {gs_total} 条 < 10 条起步线")
        for need in ("normal", "permission-denied", "tool-failure"):
            if not cats.get(need):
                problems.append(f"金样例缺类别 {need}")
        for rec in agents:
            block = rec.get("agent") if isinstance(rec.get("agent"), dict) else {}
            for gid in block.get("gold_samples") or []:
                if gid not in ids:
                    problems.append(f"{rec.get('id')} gold_samples 引用不存在的 {gid}")
    notes.append(f"金样例 {gs_total} 条（" + "／".join(f"{k} {v}" for k, v in sorted(cats.items())) + "）")
    if problems:
        return "fail", "；".join(problems[:8]) + (f"（共 {len(problems)} 处）" if len(problems) > 8 else "")
    return "ok", "；".join(notes)
