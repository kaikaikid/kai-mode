#!/usr/bin/env python3
"""指令文件机械预扫（harness-audit「指令面审计」节的确定性腿）。

只报告候选，不下判词：旧模型强调措辞、失效路径、双家复述、文件过长。
语义判断（哪条该删、哪条是正本）由模型读正文做，本脚本不替代。

用法::
    python scan_instructions.py [--root <仓根>] [--json] [--strict]

默认仓根 = 当前目录。扫描面：根目录及子目录（排除依赖/缓存/工作树）的
CLAUDE.md、AGENTS.md，以及 skills/*/SKILL.md。
"""
import argparse
import json
import os
import re
import sys

SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".coding", ".venv", "dist", "build"}
LEGACY_PATTERNS = [
    (re.compile(r"\bIMPORTANT\b"), "旧模型强调词 IMPORTANT"),
    (re.compile(r"\bMUST\b"), "旧模型强调词 MUST"),
    (re.compile(r"\bNEVER\b"), "旧模型强调词 NEVER"),
    (re.compile(r"\bALWAYS\b"), "旧模型强调词 ALWAYS"),
    (re.compile(r"仔细想|认真完成|先写出你的推理|step by step", re.I), "仪式性措辞（模型默认就会做）"),
]
PATH_TOKEN = re.compile(r"`([^`\n]+)`")
MD_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
PATH_SUFFIXES = (".md", ".py", ".json", ".toml", ".sh", ".ps1", ".yml", ".yaml")
MAX_LINES = 200


def iter_targets(root):
    out = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        rel = os.path.relpath(dirpath, root)
        depth = 0 if rel == "." else rel.count(os.sep) + 1
        for name in filenames:
            if name in ("CLAUDE.md", "AGENTS.md") and depth <= 2:
                out.append(os.path.join(dirpath, name))
            elif name == "SKILL.md" and os.path.basename(dirpath) and depth <= 3:
                parent = os.path.basename(os.path.dirname(dirpath))
                if parent == "skills":
                    out.append(os.path.join(dirpath, name))
    return sorted(out)


def path_exists(root, base_dir, token):
    token = token.strip().strip("<>")
    # 命令串、占位符、家目录与变量路径不判定（避免假阳性淹没真断链）
    if not token or "*" in token or "<" in token or ">" in token or "$" in token:
        return None
    if any(ch.isspace() for ch in token) or token.startswith(("http", "#", "mailto", "~")):
        return None
    if not token.lower().endswith(PATH_SUFFIXES):
        return None
    if "/" not in token and "\\" not in token:
        return None
    for cand in (os.path.join(root, token), os.path.join(base_dir, token)):
        if os.path.exists(cand):
            return True
    return False


def scan_file(root, path):
    findings = []
    with open(path, encoding="utf-8", errors="replace") as fh:
        lines = fh.read().splitlines()
    rel = os.path.relpath(path, root)
    if len(lines) > MAX_LINES:
        findings.append({"file": rel, "line": 0, "kind": "过长",
                         "detail": f"共 {len(lines)} 行，超过 {MAX_LINES} 行软上限"})
    base_dir = os.path.dirname(path)
    for i, line in enumerate(lines, 1):
        for pat, label in LEGACY_PATTERNS:
            if pat.search(line):
                findings.append({"file": rel, "line": i, "kind": "旧措辞候选",
                                 "detail": label})
                break
        for token in PATH_TOKEN.findall(line):
            if path_exists(root, base_dir, token) is False:
                findings.append({"file": rel, "line": i, "kind": "失效路径候选",
                                 "detail": f"`{token.strip()}` 不存在"})
        for token in MD_LINK.findall(line):
            if path_exists(root, base_dir, token) is False:
                findings.append({"file": rel, "line": i, "kind": "失效链接候选",
                                 "detail": f"({token.strip()}) 不存在"})
    return findings, lines


def duplicate_lines(root, targets):
    """CLAUDE.md 与 AGENTS.md 之间逐字重复的长行（双家复述候选）。"""
    by_name = {}
    for path in targets:
        name = os.path.basename(path)
        if name in ("CLAUDE.md", "AGENTS.md"):
            with open(path, encoding="utf-8", errors="replace") as fh:
                by_name.setdefault(name, set()).update(
                    ln.strip() for ln in fh if len(ln.strip()) > 24)
    shared = by_name.get("CLAUDE.md", set()) & by_name.get("AGENTS.md", set())
    return sorted(shared)


def main(argv=None):
    ap = argparse.ArgumentParser(description="指令文件机械预扫（只报告候选）")
    ap.add_argument("--root", default=os.getcwd(), help="仓根（默认当前目录）")
    ap.add_argument("--json", action="store_true", help="机器可读输出")
    ap.add_argument("--strict", action="store_true", help="有候选即 exit 1")
    a = ap.parse_args(argv)
    root = os.path.abspath(a.root)
    targets = iter_targets(root)
    findings = []
    for path in targets:
        f, _ = scan_file(root, path)
        findings.extend(f)
    dups = duplicate_lines(root, targets)
    for d in dups:
        findings.append({"file": "CLAUDE.md+AGENTS.md", "line": 0, "kind": "双家复述候选",
                         "detail": d[:80]})
    if a.json:
        print(json.dumps({"root": root, "targets": [os.path.relpath(t, root) for t in targets],
                          "findings": findings, "count": len(findings)}, ensure_ascii=False, indent=1))
    else:
        print(f"扫描面 {len(targets)} 个文件，候选 {len(findings)} 条（候选≠判词，须读正文裁决）")
        for f in findings:
            loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            print(f"- [{f['kind']}] {loc} {f['detail']}")
        if not findings:
            print("- 无机械候选；语义层仍须按 SKILL.md 读正文审")
    return 1 if (a.strict and findings) else 0


if __name__ == "__main__":
    sys.exit(main())
