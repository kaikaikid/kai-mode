#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Naming audit (ADR-0054 T9): old words, AI-role-called-团长, host-private assets.

Reads GLOSSARY.md's 正名对照 table plus docs/canon.json retired_terms, scans the
live surface, and prints JSON (machine) or <=10 lines (human). Exit 1 on any hit.

Usage:
  python scripts/naming-audit.py [--root .] [--json]
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys

ROOT_DEFAULT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CANON_REL = "docs/canon.json"
GLOSSARY_REL = "GLOSSARY.md"
REGISTRY_REL = "registry.json"
HOST_PATHS_REL = "adapters/host-paths.json"
GEN_MANIFESTS = "scripts/gen-host-manifests.py"

# AI 项目负责人被叫「团长」的旧写法；清理后应为零。
AI_TITLE_PATTERNS = (
    "项目团长",
    "团长是字段",
    "创作域团长",
    "我这个团长",
    "这里的「团长」",
    "团长（康娜",
    "团长（莱恩",
    "团长（露伴",
    "团长＝康娜",
)


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _load_json(path, default=None):
    try:
        return json.loads(_read(path))
    except (OSError, ValueError):
        return default


def glossary_old_names(root):
    """旧名表里状态为退役/改名的名字；副本等翻面词不算退役。"""
    path = os.path.join(root, GLOSSARY_REL)
    try:
        lines = _read(path).splitlines()
    except OSError:
        return set()
    names, in_table = set(), False
    for line in lines:
        if line.startswith("## "):
            in_table = line.strip().startswith("## 正名对照")
            continue
        if not in_table or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or cells[0] == "概念" or set(cells[0]) <= set("-: "):
            continue
        status = cells[4]
        if not any(k in status for k in ("退役", "改名")):
            continue
        for part in re.split(r"[、；;，,]", cells[2]):
            part = re.sub(r"（.*?）|\(.*?\)", "", part).strip()
            if part and part not in ("-", "—") and part != "项目团":  # 项目团 会误伤现役「项目团队」
                names.add(part)
    return names


def _scan_files(root, cfg):
    exts = tuple(cfg.get("canon_text_ext") or (".md", ".json", ".py", ".txt"))
    exempt = tuple(cfg.get("exempt") or ())
    files = []
    for rel in cfg.get("scan_roots") or []:
        p = os.path.join(root, rel)
        if os.path.isfile(p):
            files.append(p)
        elif os.path.isdir(p):
            for dirpath, dirs, names in os.walk(p):
                dirs[:] = [d for d in dirs if d not in ("__pycache__", ".pytest_cache")]
                files.extend(os.path.join(dirpath, fn) for fn in names if fn.endswith(exts))
    out = []
    for fp in files:
        relf = os.path.relpath(fp, root).replace("\\", "/")
        if any(relf.startswith(e) for e in exempt):
            continue
        out.append((fp, relf))
    return out


def audit(root):
    cfg = _load_json(os.path.join(root, CANON_REL), {}) or {}
    retired = set(cfg.get("retired_terms") or ()) | glossary_old_names(root)
    violations = []
    scanned = 0
    for fp, relf in _scan_files(root, cfg):
        if relf == "scripts/naming-audit.py":
            continue  # 判据本身含旧词模式，不扫自己
        try:
            text = _read(fp)
        except (OSError, UnicodeDecodeError):
            continue
        scanned += 1
        for i, line in enumerate(text.splitlines(), 1):
            if "canon:allow-retired" in line:
                continue
            for term in retired:
                if term and term in line:
                    violations.append({"class": "old-term", "file": relf, "line": i, "term": term})
            for pat in AI_TITLE_PATTERNS:
                if pat in line:
                    violations.append({"class": "ai-called-leader", "file": relf, "line": i, "term": pat})

    # Public assets must not live in host-private namespaces.
    root_claude = os.path.join(root, ".claude-plugin")
    if os.path.isdir(root_claude):
        allowed = {"marketplace.json"}
        for fn in sorted(os.listdir(root_claude)):
            if fn not in allowed:
                violations.append({"class": "host-private-asset",
                                   "file": f".claude-plugin/{fn}", "line": 0, "term": "根宿主目录只许生成的 marketplace.json"})
    if os.path.isdir(os.path.join(root, ".claude", "worktrees")):
        violations.append({"class": "host-private-asset", "file": ".claude/worktrees", "line": 0,
                           "term": "通用 worktree 必须住 .worktrees/"})
    host = _load_json(os.path.join(root, *HOST_PATHS_REL.split("/")), {}) or {}
    manifest_rels = set((host.get("plugin_manifests") or {}).values())
    reg = _load_json(os.path.join(root, REGISTRY_REL), {}) or {}
    for p in reg.get("plugins") or []:
        if not isinstance(p, dict):
            continue
        src = str(p.get("source") or "").lstrip("./")
        plugin_dir = os.path.join(root, *src.split("/"))
        for host_dir, allowed_name in ((".claude-plugin", ".claude-plugin/plugin.json"),
                                       (".qoder-plugin", ".qoder-plugin/plugin.json")):
            d = os.path.join(plugin_dir, host_dir)
            if not os.path.isdir(d):
                continue
            for fn in sorted(os.listdir(d)):
                if fn != "plugin.json":
                    violations.append({"class": "host-private-asset",
                                       "file": f"{src}/{host_dir}/{fn}", "line": 0,
                                       "term": "插件宿主目录只许生成的 plugin.json"})
    gen = os.path.join(root, *GEN_MANIFESTS.split("/"))
    if os.path.isfile(gen):
        p = subprocess.run([sys.executable, gen, "--root", root, "--check"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode != 0:
            violations.append({"class": "generated-drift", "file": GEN_MANIFESTS, "line": 0,
                               "term": (p.stdout or p.stderr or "").strip()[:200]})
    return {"ok": not violations, "scanned": scanned, "retired_terms": len(retired),
            "violations": violations}


def main() -> int:
    ap = argparse.ArgumentParser(description="命名审计（旧词／AI 称团长／宿主私有化）")
    ap.add_argument("--root", default=ROOT_DEFAULT)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    report = audit(os.path.abspath(args.root))
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        if report["ok"]:
            print(f"naming-audit: PASS（{report['scanned']} 文件，退役词 {report['retired_terms']} 个零命中）")
        else:
            print(f"naming-audit: FAIL（{len(report['violations'])} 处）")
            for v in report["violations"][:8]:
                where = f"{v['file']}:{v['line']}" if v["line"] else v["file"]
                print(f"  [{v['class']}] {where} {v['term']}")
            if len(report["violations"]) > 8:
                print(f"  …还有 {len(report['violations']) - 8} 处，跑 --json 看全量")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
