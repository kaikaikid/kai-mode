#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""共享规范升级影响分析（只读报告，不改任何文件）。

用法：python scripts/upgrade-impact.py --rule <规则ID> [--repo <仓根>] [--json]
输入规则 ID 后，输出：该规则在 Registry 中的登记、relations 中以它为端点的关系、
以及全仓文本里命中该 ID 的文件清单（排除生成物噪声目录）。
"""
from __future__ import annotations

import argparse
import json
import os
import sys

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "node_modules", ".retired"}
SKIP_FILES = {
    os.path.join("docs", "governance", "registry", "rules.json"),
    os.path.join("docs", "governance", "registry", "relations.json"),
}
TEXT_EXTS = (".md", ".py", ".json", ".yml", ".yaml", ".txt")


def load_json(path):
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def collect(repo, rule_id):
    rules = load_json(os.path.join(repo, "docs", "governance", "registry", "rules.json")) or []
    relations = load_json(os.path.join(repo, "docs", "governance", "registry", "relations.json")) or []
    rule = next((r for r in rules if isinstance(r, dict) and r.get("id") == rule_id), None)
    rel = [
        r for r in relations
        if isinstance(r, dict) and rule_id in (r.get("from"), r.get("to"))
    ]
    hits = []
    for dirpath, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            if not name.endswith(TEXT_EXTS):
                continue
            path = os.path.join(dirpath, name)
            rel_path = os.path.relpath(path, repo)
            if rel_path in SKIP_FILES:
                continue
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    text = f.read()
            except OSError:
                continue
            if rule_id in text:
                hits.append(rel_path.replace(os.sep, "/"))
    return {"rule": rule_id, "registered": rule, "relations": rel, "text_hits": sorted(hits)}


def main(argv=None):
    ap = argparse.ArgumentParser(description="共享规范升级影响分析（只读）")
    ap.add_argument("--rule", required=True, help="规则 ID，如 ui-tokens-001")
    ap.add_argument("--repo", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    report = collect(args.repo, args.rule)
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        reg = report["registered"]
        print(f"规则：{args.rule}｜已登记：{'是' if reg else '否'}")
        if reg:
            print(f"  标题：{reg.get('title')}｜域：{reg.get('domain')}｜状态：{reg.get('status')}｜验证：{reg.get('verification')}")
        print(f"Registry relations 命中：{len(report['relations'])} 条")
        for r in report["relations"]:
            print(f"  {r.get('from')} -[{r.get('type')}]-> {r.get('to')}（证据：{r.get('evidence')}）")
        print(f"全仓文本命中（{len(report['text_hits'])} 文件）：")
        for h in report["text_hits"]:
            print(f"  {h}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
