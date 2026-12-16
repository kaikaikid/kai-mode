#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G6 三张视图：Registry → archify architecture JSON → WSL 渲染 → Magpie artifact。

三张视图（都是视图，不是正本）：
  rules     规范体系   docs/governance/registry/rules.json + relations.json
  skills    技能能力   docs/governance/registry/skills.json + relations.json
  projects  项目映射   docs/governance/registry/projects.json + relations.json

用法：
  python scripts/g6_views.py build [--repo .] [--out-dir temp/g6] [--quality showcase]
  python scripts/g6_views.py render --out-dir temp/g6 [--views rules,skills,projects]
  python scripts/g6_views.py publish --out-dir temp/g6 [--titles ...]

只读仓内生成物；build 写候选 JSON，render 在 WSL ext4 跑 validate+finalize 并回取 HTML，
publish 走 Magpie 官方 artifact 通道（magpie-artifacts__publish_artifact）。
退出码：0 成功 / 2 环境 / 3 取数 / 4 门禁 / 5 交付校验 / 6 发布。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import urllib.request
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_DEFAULT = os.path.dirname(HERE)
REG_REL = os.path.join("docs", "governance", "registry")
ARCHIFY_WSL = os.environ.get("ARCHIFY_WSL_DIR", "/root/archify")
WSL_WORK_ROOT = os.environ.get("ARCHIFY_WSL_WORK_ROOT", "/root/work")
MCP_URL = os.environ.get("MAGPIE_MCP_URL", "http://127.0.0.1:3425/mcp/magpie/hub")
GATE_KEYS = ("validate", "deliver", "check", "browser-check")
NODE_W, NODE_H = 320, 66
GAP_X, GAP_Y = 22, 26
COLS = 4
LEFT, TOP = 80, 120

# 每张视图的列数：节点少时收窄画布，避免 viewBox 被压到 1440 视口后字号低于 6px
# （archify 的 composition/desktop-readability 会判红）。
VIEW_COLS = {"rules": 4, "skills": 4, "projects": 2}


def log(msg: str) -> None:
    print("[g6] %s" % msg, flush=True)


def win_to_wsl(path: str) -> str:
    p = os.path.abspath(path)
    drive, rest = os.path.splitdrive(p)
    if not drive:
        return p.replace("\\", "/")
    return "/mnt/" + drive.rstrip(":").lower() + rest.replace("\\", "/")


def load_registry(repo: str) -> dict:
    out = {}
    for name in ("rules", "skills", "projects", "relations"):
        path = os.path.join(repo, REG_REL, name + ".json")
        with open(path, encoding="utf-8") as f:
            out[name] = json.load(f)
    return out


def git_out(repo: str, *args: str) -> str:
    try:
        return subprocess.run(["git", "-C", repo] + list(args),
                              capture_output=True, text=True, timeout=40).stdout.strip()
    except Exception:
        return ""


def repository_meta(repo: str):
    rev = git_out(repo, "rev-parse", "HEAD")
    url = git_out(repo, "remote", "get-url", "origin")
    if len(rev) != 40 or not url:
        return None
    meta = {"url": url, "revision": rev, "link_mode": "local-only"}
    if "github.com" in url.lower():
        meta["provider"] = "github"
    return meta


def tracked_files(repo: str):
    out = git_out(repo, "ls-tree", "-r", "--name-only", "HEAD")
    files = {ln.strip() for ln in out.splitlines() if ln.strip()}
    return files or None


def rule_paths(repo: str) -> dict:
    """规则 ID → 正本相对路径（从 domains/*/rules/*.md 的 frontmatter 取）。"""
    mapping = {}
    domains = os.path.join(repo, "docs", "governance", "domains")
    if not os.path.isdir(domains):
        return mapping
    for domain in sorted(os.listdir(domains)):
        rdir = os.path.join(domains, domain, "rules")
        if not os.path.isdir(rdir):
            continue
        for name in sorted(os.listdir(rdir)):
            if not name.endswith(".md"):
                continue
            path = os.path.join(rdir, name)
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
            if not lines or lines[0].strip() != "---":
                continue
            for line in lines[1:]:
                if line.strip() == "---":
                    break
                if line.startswith("id:"):
                    rid = line.split(":", 1)[1].strip()
                    mapping[rid] = os.path.relpath(path, repo).replace("\\", "/")
                    break
    agents_dir = os.path.join(repo, "docs", "governance", "agents")
    if os.path.isdir(agents_dir):
        for name in sorted(os.listdir(agents_dir)):
            if not name.endswith(".json"):
                continue
            path = os.path.join(agents_dir, name)
            try:
                with open(path, encoding="utf-8") as f:
                    doc = json.load(f)
            except (OSError, ValueError):
                continue
            if isinstance(doc, dict) and doc.get("id"):
                mapping[doc["id"]] = os.path.relpath(path, repo).replace("\\", "/")
    return mapping


def _sources(path: str, tracked):
    if not path or tracked is None or path not in tracked:
        return None
    return [{"path": path, "label": os.path.basename(path)}]


def _node(cid, ctype, label, sublabel, pos, sources=None, icon=None):
    node = {"id": cid, "type": ctype, "label": label, "sublabel": sublabel,
            "pos": [pos[0], pos[1]], "size": [NODE_W, NODE_H]}
    if icon:
        node["icon"] = icon
    if sources:
        node["sources"] = sources
    return node


def _group_layout(groups, tracked, cols=COLS):
    """groups: [(label, [(cid, type, label, sublabel, source_path, icon)])] → 节点与边界。"""
    components, boundaries, y = [], [], TOP
    for glabel, items in groups:
        ids = []
        rows = max(1, (len(items) + cols - 1) // cols)
        for idx, (cid, ctype, label, sublabel, src, icon) in enumerate(items):
            col, row = idx % cols, idx // cols
            pos = (LEFT + col * (NODE_W + GAP_X), y + row * (NODE_H + GAP_Y))
            components.append(_node(cid, ctype, label, sublabel, pos,
                                    _sources(src, tracked), icon))
            ids.append(cid)
        boundaries.append({"kind": "region", "label": glabel, "wraps": ids, "pad": 16})
        y += rows * (NODE_H + GAP_Y) + 46
    return components, boundaries, y


def _short(text: str, limit: int = 22) -> str:
    text = (text or "").strip()
    return text if len(text) <= limit else text[:limit - 1] + "…"


def build_rules(repo: str, reg: dict, tracked, quality: str) -> dict:
    paths = rule_paths(repo)
    by_domain = {}
    for rule in reg["rules"]:
        by_domain.setdefault(rule.get("domain") or "common", []).append(rule)
    groups = []
    for domain in sorted(by_domain):
        items = []
        for rule in by_domain[domain]:
            kind = rule.get("kind")
            ctype = "security" if kind == "agent" else "backend"
            sub = "%s · %s" % (rule.get("status", "?"), rule.get("class", "?"))
            items.append((rule["id"].replace("-", "_"), ctype,
                          _short(rule.get("title", rule["id"]), 16), sub,
                          paths.get(rule["id"]), "person" if kind == "agent" else None))
        groups.append(("域 · %s（%d 条）" % (domain, len(items)), items))
    components, boundaries, bottom = _group_layout(groups, tracked, VIEW_COLS["rules"])
    ids = {c["id"] for c in components}
    connections = []
    for rel in reg["relations"]:
        src = str(rel.get("from", "")).replace("-", "_")
        dst = str(rel.get("to", "")).replace("-", "_")
        if src in ids and dst in ids:
            connections.append({"id": "rel_%s_%s" % (src, dst), "from": src, "to": dst,
                                "label": rel.get("type", ""), "variant": "dashed"})
    total = len(reg["rules"])
    active = sum(1 for r in reg["rules"] if r.get("status") == "active")
    cards = [
        {"dot": "cyan", "title": "规范体系", "items": [
            "rules.json %d 条（含 kind=agent 资产）" % total,
            "active %d 条，另有 draft／trial／retired" % active]},
        {"dot": "emerald", "title": "数据来源", "items": [
            "docs/governance/registry/rules.json",
            "relations.json 画连边；正本 frontmatter 决定节点"]},
        {"dot": "violet", "title": "口径", "items": [
            "图是视图不是正本，改规则改正本再重生成",
            "security 四条 draft 按 ADR-0062 留册观察"]},
    ]
    views = [{"id": "v_all", "label": "全部域", "focus": [components[0]["id"]]}] if components else []
    return _doc("G6 · 规范体系", "rules.json：九域规则与 agent 资产，relations 画连边",
                "g6-rules.html", quality, components, boundaries, connections, cards,
                views, bottom, repo, VIEW_COLS["rules"])


def build_skills(repo: str, reg: dict, tracked, quality: str) -> dict:
    by_plugin = {}
    for s in reg["skills"]:
        by_plugin.setdefault(s.get("plugin") or "（未归插件）", []).append(s)
    groups = []
    for plugin in sorted(by_plugin):
        items = []
        for s in by_plugin[plugin]:
            items.append((("skill_" + str(s["id"]).replace("-", "_")), "cloud",
                          _short(s["id"], 20), "v%s · %s" % (s.get("version", "?"), s.get("sha", "")[:8]),
                          str(s.get("path", "")) + "/SKILL.md", None))
        groups.append(("插件 · %s（%d 件）" % (plugin, len(items)), items))
    components, boundaries, bottom = _group_layout(groups, tracked, VIEW_COLS["skills"])
    cards = [
        {"dot": "cyan", "title": "技能能力", "items": [
            "skills.json %d 件，按插件分组" % len(reg["skills"]),
            "节点挂 SKILL.md 源，可点开看正本"]},
        {"dot": "amber", "title": "限制", "items": [
            "Registry 只带 id/path/version/plugin/sha",
            "触发词与依赖在 SKILL.md，不在本图"]},
    ]
    views = [{"id": "v_all", "label": "全部插件", "focus": [components[0]["id"]]}] if components else []
    return _doc("G6 · 技能能力",
                "skills.json：%d 件技能按插件分组，节点挂 SKILL.md 源" % len(reg["skills"]),
                "g6-skills.html", quality, components, boundaries, [], cards, views, bottom,
                repo, VIEW_COLS["skills"])


def build_projects(repo: str, reg: dict, tracked, quality: str) -> dict:
    groups, connections = [], []
    # agent 资产源路径从登记册实际文件名取，不拼死「agent-<role>-001.json」——
    # 资产文件改名或换编号时节点会挂到不存在的路径上。
    asset_paths = {}
    agents_dir = os.path.join(repo, "docs", "governance", "agents")
    if os.path.isdir(agents_dir):
        for name in sorted(os.listdir(agents_dir)):
            if not name.endswith(".json"):
                continue
            try:
                with open(os.path.join(agents_dir, name), encoding="utf-8") as fh:
                    doc = json.load(fh)
            except (OSError, ValueError):
                continue
            block = doc.get("agent") if isinstance(doc, dict) else None
            if isinstance(block, dict) and block.get("agent_id"):
                asset_paths[str(block["agent_id"])] = "docs/governance/agents/" + name
    for proj in reg["projects"]:
        pid = str(proj.get("id", "project")).replace("-", "_")
        items = [(pid, "database", _short(proj.get("id", "")), "写权限人 %s" % (
            "、".join(proj.get("write_owners") or []) or "—"),
            str(proj.get("profile", "")), None)]
        agent_items = []
        for agent in proj.get("agents") or []:
            aid = str(agent.get("person_role_id", "agent")).replace("-", "_")
            agent_items.append(("agent_" + aid, "backend", _short(agent.get("role", aid)),
                                "%s · %s" % (agent.get("status", "?"),
                                             agent.get("project_lead") or "无项目线"),
                                asset_paths.get(str(agent.get("openbot_agent_id", "")), ""),
                                "person"))
            connections.append({"id": "proj_%s" % aid, "from": pid, "to": "agent_" + aid,
                                "label": "在岗 agent", "variant": "emphasis"})
        counts = proj.get("adopted_standards") or {}
        std_items = [("std_%s" % key.replace("-", "_"), "security", key,
                      "%d 条" % value, "projects/%s/adopted-standards.md" % proj.get("id"), None)
                     for key, value in sorted(counts.items())]
        for key in sorted(counts):
            connections.append({"id": "adopt_%s" % key.replace("-", "_"), "from": pid,
                                "to": "std_%s" % key.replace("-", "_"),
                                "label": "采用口径", "variant": "dashed"})
        groups.append(("项目 · %s" % proj.get("id"), items))
        if agent_items:
            groups.append(("在岗 agent（%d）" % len(agent_items), agent_items))
        if std_items:
            groups.append(("采用口径（%d 类）" % len(std_items), std_items))
    components, boundaries, bottom = _group_layout(groups, tracked, VIEW_COLS["projects"])
    cards = [
        {"dot": "cyan", "title": "项目映射", "items": [
            "projects.json %d 个项目" % len(reg["projects"]),
            "agent 清单与写权限人来自 project-profile.json"]},
        {"dot": "rose", "title": "口径", "items": [
            "adopted/tailored/pending 计数由 adopted-standards.md 汇总",
            "中央只存指针与摘要，不复制正文"]},
    ]
    views = [{"id": "v_all", "label": "全部项目", "focus": [components[0]["id"]]}] if components else []
    return _doc("G6 · 项目映射", "projects.json：项目、agent 清单与采用口径",
                "g6-projects.html", quality, components, boundaries, connections, cards,
                views, bottom, repo, VIEW_COLS["projects"])


def _doc(title, subtitle, output, quality, components, boundaries, connections, cards,
         views, bottom, repo, cols=COLS):
    width = LEFT * 2 + cols * NODE_W + (cols - 1) * GAP_X
    meta = {
        "title": title,
        "subtitle": subtitle,
        "output": output,
        "quality_profile": quality,
        "visual_preset": "signal-flow",
        "animation": "trace",
        "legend": {"mode": "auto", "entries": {
            "backend": {"label": "规则 · agent 资产"},
            "cloud": {"label": "技能"},
            "database": {"label": "项目"},
            "security": {"label": "采用口径 · 门禁"},
            "external": {"label": "外部件"},
        }},
        "views": views,
        "viewBox": [int(width + 120), int(bottom + 140)],
    }
    repo_meta = repository_meta(repo)
    if repo_meta:
        meta["repository"] = repo_meta
    return {"schema_version": 1, "diagram_type": "architecture", "meta": meta,
            "components": components, "boundaries": boundaries,
            "connections": connections, "cards": cards}


BUILDERS = {"rules": build_rules, "skills": build_skills, "projects": build_projects}


def cmd_build(args) -> int:
    repo = os.path.abspath(args.repo)
    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    reg = load_registry(repo)
    tracked = tracked_files(repo)
    for name in args.views:
        doc = BUILDERS[name](repo, reg, tracked, args.quality)
        path = os.path.join(out_dir, "%s.architecture.json" % name)
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
            f.write("\n")
        log("%s：components=%d boundaries=%d connections=%d → %s"
            % (name, len(doc["components"]), len(doc["boundaries"]),
               len(doc["connections"]), path))
    return 0


def _run_wsl(args, log_path, timeout=900):
    os.makedirs(os.path.dirname(log_path) or ".", exist_ok=True)
    with open(log_path, "w", encoding="utf-8", errors="replace") as fh:
        p = subprocess.run(["wsl", "-u", "root", "-e"] + args, stdin=subprocess.DEVNULL,
                           stdout=fh, stderr=subprocess.STDOUT, timeout=timeout)
    with open(log_path, encoding="utf-8", errors="replace") as fh:
        return p.returncode, fh.read()


RENDER_SH = """#!/bin/bash
set -u
export ARCHIFY_CHROME_NO_SANDBOX=1
ARCH={arch}
SRC={src}
W={work}
REPO={repo}
NAME={name}
QUALITY={quality}
mkdir -p "$W" || exit 2
cd "$ARCH" || exit 2
cp -f "$SRC" "$W/$NAME.architecture.json" || exit 3
node bin/archify.mjs validate architecture "$W/$NAME.architecture.json" \\
  --repo-root "$REPO" --json > "$W/$NAME.validate.json" 2>&1
if [ $? -ne 0 ]; then echo VALIDATE_FAIL; head -c 2400 "$W/$NAME.validate.json"; exit 4; fi
node bin/archify.mjs finalize architecture "$W/$NAME.architecture.json" \\
  "$W/$NAME.html" --repo-root "$REPO" --quality "$QUALITY" --json \\
  > "$W/$NAME.finalize.json" 2>"$W/$NAME.err.log"
F=$?
cat "$W/$NAME.err.log" 2>/dev/null >&2
if [ $F -ne 0 ]; then echo "FINALIZE_FAIL rc=$F"; head -c 2400 "$W/$NAME.finalize.json"; exit 4; fi
cp -f "$W/$NAME.finalize.json" "$W/$NAME.html" "{outdir_wsl}/" 2>/dev/null || true
echo RENDER_DONE
"""


def sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for blk in iter(lambda: fh.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def cmd_render(args) -> int:
    repo = os.path.abspath(args.repo)
    out_dir = os.path.abspath(args.out_dir)
    os.makedirs(out_dir, exist_ok=True)
    for name in args.views:
        src = os.path.join(out_dir, "%s.architecture.json" % name)
        if not os.path.isfile(src):
            log("%s 缺候选 JSON，先跑 build" % name)
            return 3
        # 收据是 sidecar，同目录重复跑会报 finalize-receipt-changed-during-inspection：
        # 每次渲染用独立 run-id，并先清掉该 run 的旧工作目录。
        run_id = "g6-%s-%s" % (name, datetime.now().strftime("%Y%m%d%H%M%S"))
        work_wsl = "%s/%s" % (WSL_WORK_ROOT, run_id)
        sh_path = os.path.join(out_dir, "render-%s.sh" % name)
        body = RENDER_SH.format(arch=ARCHIFY_WSL, src=win_to_wsl(src), work=work_wsl,
                                repo=win_to_wsl(repo), name=name, quality=args.quality,
                                outdir_wsl=win_to_wsl(out_dir))
        with open(sh_path, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(body)
        _run_wsl(["bash", "-lc", "rm -rf %s" % work_wsl],
                 os.path.join(out_dir, "clean-%s.log" % name), timeout=120)
        code, out = _run_wsl(["bash", win_to_wsl(sh_path)],
                             os.path.join(out_dir, "gate-%s.log" % name))
        tail = "\n".join(ln for ln in (out or "").splitlines()
                         if "CLIXML" not in ln and not ln.startswith("<Objs"))
        if code != 0 or "RENDER_DONE" not in tail:
            log("%s 渲染失败 rc=%s\n%s" % (name, code, tail[-2000:]))
            return 4
        fin = os.path.join(out_dir, "%s.finalize.json" % name)
        html = os.path.join(out_dir, "%s.html" % name)
        if not os.path.isfile(fin) or not os.path.isfile(html):
            log("%s 收据或 HTML 没回取到" % name)
            return 5
        with open(fin, encoding="utf-8") as fh:
            receipt = json.load(fh)
        if receipt.get("status") != "pass" or not receipt.get("ok"):
            log("%s finalize 判负 status=%s" % (name, receipt.get("status")))
            return 4
        gates = receipt.get("gates") or {k: (v or {}).get("status")
                                          for k, v in (receipt.get("stages") or {}).items()}
        bad = [k for k in GATE_KEYS if gates.get(k) != "pass"]
        if bad:
            log("%s 门禁未全绿：%s" % (name, gates))
            return 4
        want = ((receipt.get("artifact") or {}).get("sha256") or "").lower()
        got = sha256_file(html)
        if want and got != want:
            log("%s 指纹不符：收据 %s 实得 %s" % (name, want[:12], got[:12]))
            return 5
        log("%s 通过：四闸全绿，sha256 %s…（%d 字节）"
            % (name, got[:12], os.path.getsize(html)))
    return 0


def _mcp_call(name, arguments):
    def post(body, headers=None):
        hdrs = {"Content-Type": "application/json",
                "Accept": "application/json, text/event-stream"}
        hdrs.update(headers or {})
        req = urllib.request.Request(MCP_URL, data=json.dumps(body).encode("utf-8"),
                                     headers=hdrs)
        return urllib.request.urlopen(req, timeout=120)

    init = post({"jsonrpc": "2.0", "id": 0, "method": "initialize",
                 "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                            "clientInfo": {"name": "g6-views", "version": "0.1.0"}}})
    sid = init.headers.get("mcp-session-id")
    init.read()
    headers = {"Mcp-Session-Id": sid} if sid else {}
    try:
        post({"jsonrpc": "2.0", "method": "notifications/initialized"}, headers).read()
    except Exception:
        pass
    res = post({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                "params": {"name": name, "arguments": arguments}}, headers)
    return res.read().decode("utf-8")


def _publish_ok(text: str):
    """解析 JSON-RPC 响应：只有 result 里 isError=false 且带回执文本才算发布成功。

    只搜 '"error"' 字符串会把 isError=true、ErrorContent、非 JSON 响应都误判成成功。
    """
    payloads = []
    for line in (text or "").splitlines():
        line = line.strip()
        if line.startswith("data:"):
            line = line[5:].strip()
        elif not line.startswith("{"):
            continue
        if not line:
            continue
        try:
            payloads.append(json.loads(line))
        except ValueError:
            return False, "响应不是 JSON：%s" % text[:200]
    for doc in payloads:
        if doc.get("error"):
            return False, "JSON-RPC error：%s" % json.dumps(doc["error"], ensure_ascii=False)[:200]
        result = doc.get("result")
        if not isinstance(result, dict):
            continue
        if result.get("isError"):
            return False, "tools/call isError=true"
        content = result.get("content")
        if not isinstance(content, list) or not content:
            continue
        body = " ".join(str(c.get("text", "")) for c in content if isinstance(c, dict))
        if "Published" in body or "address:" in body:
            return True, body[:300]
    return False, "响应里没有发布回执：%s" % (text or "")[:200]


TITLES = {
    "rules": ("G6 · 规范体系", "kai-mode Registry 视图：rules.json 九域规则与 agent 资产；图是视图不是正本"),
    "skills": ("G6 · 技能能力", "kai-mode Registry 视图：skills.json 技能按插件分组；图是视图不是正本"),
    "projects": ("G6 · 项目映射", "kai-mode Registry 视图：projects.json 项目、agent 清单与采用口径；图是视图不是正本"),
}


def cmd_publish(args) -> int:
    out_dir = os.path.abspath(args.out_dir)
    for name in args.views:
        html = os.path.join(out_dir, "%s.html" % name)
        if not os.path.isfile(html):
            log("%s 缺 HTML，先跑 render" % name)
            return 5
        title, description = TITLES[name]
        arguments = {"file_path": html, "title": title, "description": description,
                     "label": "g6-%s %s" % (name, git_out(os.path.abspath(args.repo), "rev-parse", "--short", "HEAD"))}
        if args.ids and name in args.ids:
            arguments["id"] = args.ids[name]
        try:
            text = _mcp_call("magpie-artifacts__publish_artifact", arguments)
        except Exception as exc:
            log("%s 发布异常：%r" % (name, exc))
            return 6
        ok, detail = _publish_ok(text)
        log("%s 发布%s：%s" % (name, "成功" if ok else "失败", detail.replace("\n", " ")[:300]))
        if not ok:
            return 6
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="G6 三张视图：Registry → archify → Magpie artifact")
    sub = ap.add_subparsers(dest="cmd", required=True)

    b = sub.add_parser("build", help="生成三张视图的 archify 候选 JSON")
    b.add_argument("--repo", default=REPO_DEFAULT)
    b.add_argument("--out-dir", default=os.path.join(REPO_DEFAULT, "temp", "g6"))
    b.add_argument("--quality", default="showcase", choices=["standard", "showcase"])
    b.add_argument("--views", default="rules,skills,projects")
    b.set_defaults(func=cmd_build)

    r = sub.add_parser("render", help="WSL ext4 内 validate + finalize 并回取 HTML")
    r.add_argument("--repo", default=REPO_DEFAULT)
    r.add_argument("--out-dir", default=os.path.join(REPO_DEFAULT, "temp", "g6"))
    r.add_argument("--quality", default="showcase", choices=["standard", "showcase"])
    r.add_argument("--views", default="rules,skills,projects")
    r.set_defaults(func=cmd_render)

    p = sub.add_parser("publish", help="走 Magpie 官方 artifact 通道发布")
    p.add_argument("--repo", default=REPO_DEFAULT)
    p.add_argument("--out-dir", default=os.path.join(REPO_DEFAULT, "temp", "g6"))
    p.add_argument("--views", default="rules,skills,projects")
    p.add_argument("--ids", default="", help="name=artifact_id 逗号分隔，更新已有 artifact")
    p.set_defaults(func=cmd_publish)

    args = ap.parse_args(argv)
    if hasattr(args, "views") and isinstance(args.views, str):
        args.views = [x.strip() for x in args.views.split(",") if x.strip()]
    if getattr(args, "ids", ""):
        args.ids = {kv.split("=", 1)[0]: kv.split("=", 1)[1]
                    for kv in args.ids.split(",") if "=" in kv}
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
