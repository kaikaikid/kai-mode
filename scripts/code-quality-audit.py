#!/usr/bin/env python3
"""工程规范体检：只读扫描，输出 docs/engineering-standard.md 中可机械判定项的实际值。

用法：
    python scripts/code-quality-audit.py [--json]

退出码：0 全部达阈值 / 1 有超阈值项 / 2 用法错误
说明：不修改任何文件；不联网；阈值以 docs/engineering-standard.md 为唯一家。
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SELF = Path(__file__).resolve()

SKIP_DIRS = {
    ".git", ".worktrees", ".venv", "venv", "__pycache__", ".mypy_cache",
    ".ruff_cache", ".pytest_cache", "node_modules", "state", "logs", ".retired",
}

FILE_LINES_MAX = 800
FUNC_LINES_MAX = 100
NEST_MAX = 4
PROD_TEST_RATIO_MAX = 3.0

DRIVE_PATH_RE = re.compile(r"['\"][A-Za-z]:[\\/]")
TODO_RE = re.compile(r"\b(TODO|FIXME|HACK|XXX)\b")
PRINT_RE = re.compile(r"(?<![\w.])print\(")
LOGGING_RE = re.compile(r"^\s*(import logging|from logging import)", re.M)
SYSPATH_RE = re.compile(r"sys\.path\.(insert|append)")
NEST_NODES = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try)


@dataclass
class Finding:
    item: str
    value: object
    threshold: object
    ok: bool
    detail: list[str] = field(default_factory=list)


@dataclass
class FileStat:
    lines: int = 0
    is_test: bool = False
    prints: int = 0
    has_logging: bool = False
    bom: bool = False
    syspath: bool = False
    drive: bool = False
    todo: bool = False
    syntax_error: bool = False
    long_funcs: list[str] = field(default_factory=list)
    deep: list[str] = field(default_factory=list)
    pass_only: list[str] = field(default_factory=list)
    bare_except: list[str] = field(default_factory=list)


def iter_py():
    for p in ROOT.rglob("*.py"):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        yield p


def rel(p: Path) -> str:
    try:
        return p.relative_to(ROOT).as_posix()
    except ValueError:
        return p.as_posix()


def depth_of(node: ast.AST, cur: int = 0) -> int:
    best = cur
    for child in ast.iter_child_nodes(node):
        nxt = cur + 1 if isinstance(child, NEST_NODES) else cur
        best = max(best, depth_of(child, nxt))
    return best


def func_span(node: ast.AST) -> int:
    end = getattr(node, "end_lineno", None) or node.lineno
    return end - node.lineno + 1


def inspect_tree(tree: ast.AST, name: str, st: FileStat) -> None:
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            span = func_span(node)
            if span > FUNC_LINES_MAX:
                st.long_funcs.append(f"{name}:{node.lineno} {node.name} ({span})")
            depth = depth_of(node)
            if depth > NEST_MAX:
                st.deep.append(f"{name}:{node.lineno} {node.name} ({depth})")
        elif isinstance(node, ast.ExceptHandler):
            if node.type is None:
                st.bare_except.append(f"{name}:{node.lineno}")
            single_pass = len(node.body) == 1 and isinstance(node.body[0], ast.Pass)
            wide = getattr(node.type, "id", "") == "Exception"
            if single_pass and wide:
                st.pass_only.append(f"{name}:{node.lineno}")


def inspect_file(p: Path) -> FileStat:
    name = rel(p)
    st = FileStat(is_test=("tests" in p.parts or p.name.startswith("test_")))
    try:
        raw = p.read_bytes()
    except OSError:
        return st
    st.bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig", "replace")
    st.lines = text.count("\n") + 1
    st.prints = len(PRINT_RE.findall(text))
    st.has_logging = bool(LOGGING_RE.search(text))
    st.syspath = bool(SYSPATH_RE.search(text))
    st.drive = bool(DRIVE_PATH_RE.search(text))
    st.todo = p.resolve() != SELF and bool(TODO_RE.search(text))
    try:
        tree = ast.parse(text, filename=str(p))
    except SyntaxError:
        st.syntax_error = True
        return st
    inspect_tree(tree, name, st)
    return st


def scan() -> tuple[list[Finding], dict]:
    files = list(iter_py())
    agg = FileStat()
    long_files: list[str] = []
    bom: list[str] = []
    syspath: list[str] = []
    drive: list[str] = []
    todos: list[str] = []
    syntax: list[str] = []
    prod_lines = test_lines = prints = with_logging = 0

    for p in files:
        st = inspect_file(p)
        name = rel(p)
        if st.is_test:
            test_lines += st.lines
        else:
            prod_lines += st.lines
        prints += st.prints
        with_logging += int(st.has_logging)
        if st.lines > FILE_LINES_MAX:
            long_files.append(f"{name} ({st.lines})")
        bom += [name] if st.bom else []
        syspath += [name] if st.syspath else []
        drive += [name] if st.drive else []
        todos += [name] if st.todo else []
        syntax += [name] if st.syntax_error else []
        agg.long_funcs += st.long_funcs
        agg.deep += st.deep
        agg.pass_only += st.pass_only
        agg.bare_except += st.bare_except

    ratio = (prod_lines / test_lines) if test_lines else 0.0
    findings = [
        Finding("文件行数超限", len(long_files), 0, not long_files, long_files),
        Finding("函数行数超限", len(agg.long_funcs), 0, not agg.long_funcs, agg.long_funcs),
        Finding("嵌套深度超限", len(agg.deep), 0, not agg.deep, agg.deep),
        Finding("裸 except", len(agg.bare_except), 0, not agg.bare_except, agg.bare_except),
        Finding("except Exception: pass", len(agg.pass_only), 0, not agg.pass_only, agg.pass_only),
        Finding("sys.path 注入", len(syspath), 0, not syspath, syspath),
        Finding("BOM 文件", len(bom), 0, not bom, bom),
        Finding("盘符路径", len(drive), 0, not drive, drive),
        Finding("TODO 类标记", len(todos), 0, not todos, todos),
        Finding("语法错误文件", len(syntax), 0, not syntax, syntax),
        Finding("产品:测试行数比", round(ratio, 2), PROD_TEST_RATIO_MAX,
                ratio <= PROD_TEST_RATIO_MAX),
    ]
    stats = {
        "python_files": len(files),
        "prod_lines": prod_lines,
        "test_lines": test_lines,
        "print_calls": prints,
        "files_with_logging": with_logging,
        "syspath_files": len(syspath),
    }
    return findings, stats


def render(findings: list[Finding], stats: dict) -> None:
    print("工程规范体检（只读）")
    print(f"仓库：{ROOT.as_posix()}")
    print(
        f"文件：{stats['python_files']} 个 Python｜产品 {stats['prod_lines']} 行｜"
        f"测试 {stats['test_lines']} 行｜print {stats['print_calls']} 处｜"
        f"含 logging 的文件 {stats['files_with_logging']} 个"
    )
    print("")
    print(f"{'项目':<24}{'实测':>10}{'阈值':>8}  判定")
    print("-" * 56)
    for f in findings:
        mark = "PASS" if f.ok else "FAIL"
        print(f"{f.item:<24}{str(f.value):>10}{str(f.threshold):>8}  {mark}")
        for line in f.detail[:8]:
            print(f"    - {line}")
        if len(f.detail) > 8:
            print(f"    ... 另有 {len(f.detail) - 8} 条")
    print("")
    failed = [f.item for f in findings if not f.ok]
    if failed:
        print("结论：存在超阈值项 -> " + "、".join(failed))
        print("处置：按 docs/engineering-standard.md §10 登记债务，新代码不得新增同类。")
    else:
        print("结论：全部达阈值。")


def main() -> int:
    ap = argparse.ArgumentParser(description="工程规范体检（只读）")
    ap.add_argument("--json", action="store_true", help="以 JSON 输出，便于其他检查复用")
    args = ap.parse_args()
    findings, stats = scan()
    if args.json:
        payload = {
            "root": ROOT.as_posix(),
            "stats": stats,
            "findings": [
                {"item": f.item, "value": f.value, "threshold": f.threshold, "ok": f.ok,
                 "detail": f.detail}
                for f in findings
            ],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        render(findings, stats)
    return 0 if all(f.ok for f in findings) else 1


if __name__ == "__main__":
    sys.exit(main())
