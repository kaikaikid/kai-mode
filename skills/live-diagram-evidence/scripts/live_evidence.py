#!/usr/bin/env python3
"""live_evidence.py — 从真实代码仓库采集"活"的图数据证据。

设计对齐两条既有契约：
  1. archify raw-facts / evidence：冻结 revision + 精确相对路径 + 行区间 + 行区间 sha256；
  2. diagram-design data-trace：每个断言挂 sources，缺失写 unknown，不编。

子命令：
  capture  <repo> --out evidence.json     采集事实层
  check    <repo> --evidence evidence.json  对工作树做漂移检测，输出四态
  trace    --evidence evidence.json         导出 diagram-design 的 traceability 表

零第三方依赖，只读代码，不执行被分析项目的任何代码。
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

SCHEMA_VERSION = "live-evidence-1"
PY_SUFFIX = {".py"}
TS_SUFFIX = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
GO_SUFFIX = {".go"}
RUST_SUFFIX = {".rs"}
JAVA_SUFFIX = {".java"}
SKIP_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build",
    ".mypy_cache", ".pytest_cache", ".ruff_cache", ".idea", ".vscode",
}
# 生成物/测试夹具默认降级为 excluded，但仍计数（对齐 archify 的 excluded 计数口径）
EXCLUDE_PATTERNS = (
    re.compile(r"(^|/)test_?[^/]*\.py$"),
    re.compile(r"(^|/)tests?/"),
    re.compile(r"(^|/)fixtures?/"),
    re.compile(r"(^|/)vendor/"),
)

MOVE_SEARCH_MAX = 4000

# 标准库与第三方不是"缺口"，必须分开计：unknowns 只留仓库内真实断链。
STDLIB = frozenset("""
abc argparse ast asyncio base64 bisect calendar collections concurrent contextlib copy
csv dataclasses datetime decimal difflib email enum errno fractions functools gettext glob
gzip hashlib heapq hmac html http importlib inspect io ipaddress itertools json locale
logging math multiprocessing numbers operator os pathlib pickle pprint queue random re
select shutil signal socket sqlite3 ssl stat statistics string struct subprocess sys
tempfile textwrap threading time traceback types typing unicodedata unittest urllib uuid
warnings weakref xml zipfile zlib __future__ colorsys platform runpy shlex fnmatch codecs filecmp tokenize keyword
""".split())

# Go 标准库按首段判定：`net/http`、`encoding/json` 都是 stdlib。
GO_STDLIB = frozenset("""
archive bufio builtin bytes cmp compress container context crypto database debug embed encoding
errors expvar flag fmt go hash html image index io iter log maps math mime net os path plugin
reflect regexp runtime slices sort strconv strings struct sync syscall testing text time unicode unsafe
""".split())

# Rust 只有三个 crate 属于标准库；crate::/super::/self:: 由本地模块规则处理，不在此表。
RUST_STDLIB = frozenset({"std", "core", "alloc", "proc_macro", "test"})

# Java 平台命名空间；其余一律 third-party。
JAVA_STDLIB_PREFIX = ("java.", "javax.", "jdk.", "sun.", "com.sun.")

ADAPTER_BY_LANGUAGE = {
    "python": "py-ast-v1",
    "ts-js": "ts-source-only-v1",
    "go": "go-cst-lite-v1",
    "rust": "rust-cst-lite-v1",
    "java": "java-cst-lite-v1",
}


# ---------------------------------------------------------------- 基础工具

def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", errors="surrogatepass")).hexdigest()


def read_text_utf8(path: str) -> str:
    with open(path, "rb") as fh:
        raw = fh.read()
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    return raw.decode("utf-8", errors="replace")


def split_lines(text: str):
    return text.splitlines()


def range_digest(lines, start: int, end: int) -> str:
    """1-based、闭区间。与 archify rangeDigest 同口径：只覆盖引用到的那些行。"""
    chunk = "\n".join(lines[start - 1:end])
    return sha256_text(chunk)


def is_excluded(rel: str) -> bool:
    return any(p.search(rel) for p in EXCLUDE_PATTERNS)


def run_git(repo: str, *args: str) -> str | None:
    try:
        out = subprocess.run(
            ["git", "-C", repo, *args],
            capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
        )
        if out.returncode != 0:
            return None
        return out.stdout.strip()
    except Exception:
        return None


def credential_free_url(url: str | None) -> str | None:
    """剥离 HTTP(S) userinfo，保留传输/主机/端口/路径/.git。"""
    if not url:
        return url
    return re.sub(r"(https?://)[^/@\s]+@", r"\1", url)


def repository_identity(repo: str) -> dict:
    rev = run_git(repo, "rev-parse", "HEAD")
    origin = credential_free_url(run_git(repo, "remote", "get-url", "origin"))
    status = run_git(repo, "status", "--short")
    dirty = len([l for l in (status or "").splitlines() if l.strip()])
    return {
        "url": origin,
        "rev": rev if rev and len(rev) == 40 else None,
        "link_mode": "local-only" if (origin or "").startswith("git@") else "public",
        "working_tree_dirty_lines": dirty,
        "git_head_is_context_only": True,
        "captured_at": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
    }


# ---------------------------------------------------------------- 语言抽取

def language_of(rel: str) -> str | None:
    suffix = os.path.splitext(rel)[1].lower()
    if suffix in PY_SUFFIX:
        return "python"
    if suffix in TS_SUFFIX:
        return "ts-js"
    if suffix in GO_SUFFIX:
        return "go"
    if suffix in RUST_SUFFIX:
        return "rust"
    if suffix in JAVA_SUFFIX:
        return "java"
    return None


def walk_sources(root: str):
    files, excluded, unsupported = [], [], []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            suffix = os.path.splitext(name)[1].lower()
            if language_of(rel):
                if is_excluded(rel):
                    excluded.append(rel)
                else:
                    files.append(rel)
            elif suffix:
                unsupported.append(rel)
    return files, excluded, unsupported


def module_id_of(rel: str) -> str:
    """文件 → 模块 id：目录用 . 连接，文件去掉后缀。"""
    base, _ = os.path.splitext(rel)
    parts = base.split("/")
    if parts and parts[-1] in ("__init__", "index"):
        parts = parts[:-1]
    return ".".join(p for p in parts if p) or base


def dir_cluster_of(rel: str) -> str:
    head = os.path.dirname(rel)
    return head.replace("/", ".") if head else "."


def _symbol_range(node) -> tuple[int, int]:
    start = node.lineno
    end = getattr(node, "end_lineno", None) or start
    return start, end


def extract_python(root: str, rel: str, text: str) -> dict:
    lines = split_lines(text)
    facts = {
        "path": rel,
        "language": "python",
        "adapter": "py-ast-v1",
        "loc": len(lines),
        "parse_error": None,
        "imports": [],
        "defines": [],
        "calls_lexical": 0,
    }
    try:
        tree = ast.parse(text, filename=rel)
    except SyntaxError as exc:
        facts["parse_error"] = f"{exc.__class__.__name__}: {exc.msg} (line {exc.lineno})"
        return facts

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                s, e = _symbol_range(node)
                facts["imports"].append({
                    "module": alias.name,
                    "kind": "import",
                    "level": 0,
                    "line": s,
                    "digest": range_digest(lines, s, e),
                })
        elif isinstance(node, ast.ImportFrom):
            s, e = _symbol_range(node)
            target = "." * (node.level or 0) + (node.module or "")
            facts["imports"].append({
                "module": target,
                "kind": "from",
                "names": [a.name for a in node.names][:20],
                "level": node.level or 0,
                "line": s,
                "digest": range_digest(lines, s, e),
            })
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            s, e = _symbol_range(node)
            facts["defines"].append({
                "name": node.name, "kind": "function",
                "start_line": s, "end_line": e,
                "sha256": range_digest(lines, s, e),
                "decorated": bool(node.decorator_list),
            })
        elif isinstance(node, ast.ClassDef):
            s, e = _symbol_range(node)
            facts["defines"].append({
                "name": node.name, "kind": "class",
                "start_line": s, "end_line": e,
                "sha256": range_digest(lines, s, e),
                "bases": [getattr(b, "id", getattr(b, "attr", "")) for b in node.bases][:10],
            })
        elif isinstance(node, ast.Call):
            facts["calls_lexical"] += 1
    facts["defines"].sort(key=lambda d: (d["start_line"], d["name"]))
    return facts


TS_IMPORT_RE = re.compile(
    r"^\s*(?:import\s[^;]*?from\s+['\"]([^'\"]+)['\"]|import\s*\(['\"]([^'\"]+)['\"]\)|require\(\s*['\"]([^'\"]+)['\"]\s*\))",
    re.MULTILINE,
)


def extract_ts(root: str, rel: str, text: str) -> dict:
    lines = split_lines(text)
    facts = {
        "path": rel, "language": "ts-js", "adapter": "ts-source-only-v1",
        "loc": len(lines), "parse_error": None, "imports": [], "defines": [], "calls_lexical": 0,
    }
    for m in TS_IMPORT_RE.finditer(text):
        spec = m.group(1) or m.group(2) or m.group(3)
        line = text.count("\n", 0, m.start()) + 1
        facts["imports"].append({
            "module": spec, "kind": "esm-or-cjs", "level": 0,
            "line": line, "digest": range_digest(lines, line, line),
        })
    for m in re.finditer(r"^\s*(?:export\s+)?(?:async\s+)?function\s+([A-Za-z0-9_$]+)", text, re.MULTILINE):
        line = text.count("\n", 0, m.start()) + 1
        facts["defines"].append({
            "name": m.group(1), "kind": "function", "start_line": line,
            "end_line": line, "sha256": range_digest(lines, line, line), "decorated": False,
        })
    return facts


# ---------------------------------------------------------------- cst-lite 公共设施
# 文本级、零依赖的块扫描：先剥掉字符串与注释，再按花括号配对求符号结束行。
# 定位是"行区间证据"，不是语义分析；置信度由 adapter 名 *_cst_lite 明示。

def _clean_line(line: str, state: dict) -> str:
    out, i, n = [], 0, len(line)
    while i < n:
        if state["block"]:
            j = line.find("*/", i)
            if j < 0:
                return "".join(out)
            state["block"] = False
            i = j + 2
            continue
        ch = line[i]
        if ch == "`":  # Go raw string
            j = line.find("`", i + 1)
            i = n if j < 0 else j + 1
            out.append('""')
            continue
        if ch == '"':
            i += 1
            while i < n:
                if line[i] == "\\":
                    i += 2
                    continue
                if line[i] == '"':
                    i += 1
                    break
                i += 1
            out.append('""')
            continue
        if ch == "'":
            i += 1
            while i < n:
                if line[i] == "\\":
                    i += 2
                    continue
                if line[i] == "'":
                    i += 1
                    break
                i += 1
            out.append("''")
            continue
        if ch == "/" and i + 1 < n and line[i + 1] == "/":
            break
        if ch == "/" and i + 1 < n and line[i + 1] == "*":
            state["block"] = True
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def clean_lines(text: str) -> list[str]:
    state = {"block": False}
    return [_clean_line(line, state) for line in split_lines(text)]


def block_end(clean: list[str], start_line: int) -> int:
    """从 start_line 起按 { } 配对，返回块结束行（1-based）；无块则返回起始行。"""
    depth, opened = 0, False
    for idx in range(start_line - 1, len(clean)):
        for ch in clean[idx]:
            if ch == "{":
                depth += 1
                opened = True
            elif ch == "}":
                depth -= 1
                if opened and depth <= 0:
                    return idx + 1
    return start_line


def braces_balanced(clean: list[str]) -> bool:
    depth = 0
    for line in clean:
        for ch in line:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth < 0:
                    return False
    return depth == 0


def _first_line(text: str, pattern: re.Pattern, group: int = 1) -> tuple[str | None, int | None]:
    for idx, line in enumerate(split_lines(text), start=1):
        m = pattern.search(line)
        if m:
            return m.group(group), idx
    return None, None


GO_PACKAGE_RE = re.compile(r"^\s*package\s+([A-Za-z_]\w*)")
GO_IMPORT_IMPORT_START = re.compile(r"^\s*import\s*\(")
GO_IMPORT_SINGLE = re.compile(r'^\s*import\s+(?:[A-Za-z_]\w*|\.|_)?\s*"([^"]+)"')
GO_IMPORT_BLOCK_LINE = re.compile(r'^\s*(?:[A-Za-z_]\w*|\.|_)?\s*"([^"]+)"')
GO_FUNC_RE = re.compile(r"^func\s+(?:\([^)]*\)\s*)?([A-Za-z_]\w*)\s*[\(\[]")
GO_TYPE_RE = re.compile(r"^type\s+([A-Za-z_]\w*)\s+(struct|interface|func|map|\[|int|string|float|bool|chan)")


def extract_go(root: str, rel: str, text: str) -> dict:
    lines = split_lines(text)
    clean = clean_lines(text)
    facts = {
        "path": rel, "language": "go", "adapter": ADAPTER_BY_LANGUAGE["go"],
        "loc": len(lines), "parse_error": None, "imports": [], "defines": [],
        "calls_lexical": 0, "package": None,
    }
    pkg, _pline = _first_line(text, GO_PACKAGE_RE)
    facts["package"] = pkg
    in_block = False
    for idx, raw in enumerate(lines, start=1):
        cleaned = clean[idx - 1]
        if not in_block and GO_IMPORT_IMPORT_START.search(cleaned):
            in_block = True
            continue
        if in_block:
            if cleaned.strip().startswith(")"):
                in_block = False
                continue
            m = GO_IMPORT_BLOCK_LINE.search(raw)
            if m:
                facts["imports"].append({
                    "module": m.group(1), "kind": "import", "level": 0,
                    "line": idx, "digest": range_digest(lines, idx, idx),
                })
            continue
        m = GO_IMPORT_SINGLE.search(raw)
        if m:
            facts["imports"].append({
                "module": m.group(1), "kind": "import", "level": 0,
                "line": idx, "digest": range_digest(lines, idx, idx),
            })
        calls = len(re.findall(r"\w+\s*\(", cleaned))
        facts["calls_lexical"] += calls
    for idx, cleaned in enumerate(clean, start=1):
        stripped = cleaned.strip()
        m = GO_FUNC_RE.match(stripped)
        if m:
            end = block_end(clean, idx)
            receiver = "(" in stripped.split("func", 1)[1].split(")")[0]
            kind = "method" if stripped.startswith("func (") else "function"
            facts["defines"].append({
                "name": m.group(1), "kind": kind,
                "start_line": idx, "end_line": end,
                "sha256": range_digest(lines, idx, end),
                "has_receiver": kind == "method",
            })
            continue
        m = GO_TYPE_RE.match(stripped)
        if m:
            end = block_end(clean, idx) if m.group(2) in ("struct", "interface") else idx
            facts["defines"].append({
                "name": m.group(1), "kind": "class" if m.group(2) == "struct" else "interface",
                "start_line": idx, "end_line": end,
                "sha256": range_digest(lines, idx, end),
            })
    if pkg is None:
        facts["parse_error"] = "missing package clause"
    elif not braces_balanced(clean):
        facts["parse_error"] = "unbalanced braces"
    facts["defines"].sort(key=lambda d: (d["start_line"], d["name"]))
    return facts


RUST_USE_RE = re.compile(r"^\s*(?:pub\s+)?use\s+([^;]+);")
RUST_MOD_RE = re.compile(r"^\s*(?:pub\s+)?mod\s+([A-Za-z_]\w*)\s*;")
RUST_ITEM_RE = re.compile(r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:async\s+|unsafe\s+|const\s+|extern\s+\"[^\"]*\"\s+)*"
                          r"(fn|struct|enum|trait|union)\s+([A-Za-z_]\w*)")
RUST_IMPL_RE = re.compile(r"^\s*(?:unsafe\s+)?impl(?:<[^>]*>)?\s+(?:[A-Za-z_][\w:<>, ']*\s+for\s+)?([A-Za-z_]\w*)")


def extract_rust(root: str, rel: str, text: str) -> dict:
    lines = split_lines(text)
    clean = clean_lines(text)
    facts = {
        "path": rel, "language": "rust", "adapter": ADAPTER_BY_LANGUAGE["rust"],
        "loc": len(lines), "parse_error": None, "imports": [], "defines": [],
        "calls_lexical": 0, "package": None,
    }
    for idx, raw in enumerate(lines, start=1):
        cleaned = clean[idx - 1]
        m = RUST_USE_RE.match(raw)
        if m:
            spec = m.group(1).strip()
            head = re.split(r"::\{", spec)[0].rstrip(":").strip()
            facts["imports"].append({
                "module": head, "kind": "use", "level": 0,
                "line": idx, "digest": range_digest(lines, idx, idx),
                "names": re.findall(r"[A-Za-z_]\w*", spec)[:20],
            })
            continue
        m = RUST_MOD_RE.match(cleaned)
        if m:
            facts["imports"].append({
                "module": m.group(1), "kind": "mod", "level": 0,
                "line": idx, "digest": range_digest(lines, idx, idx),
            })
        facts["calls_lexical"] += len(re.findall(r"\w+\s*\(", cleaned))
    for idx, cleaned in enumerate(clean, start=1):
        stripped = cleaned.strip()
        m = RUST_ITEM_RE.match(stripped)
        if m:
            kw, name = m.group(1), m.group(2)
            end = block_end(clean, idx)
            kind = {"fn": "function", "struct": "class", "enum": "class",
                    "trait": "interface", "union": "class"}[kw]
            facts["defines"].append({
                "name": name, "kind": kind, "item": f"rust-{kw}",
                "start_line": idx, "end_line": end,
                "sha256": range_digest(lines, idx, end),
            })
            continue
        m = RUST_IMPL_RE.match(stripped)
        if m:
            end = block_end(clean, idx)
            facts["defines"].append({
                "name": m.group(1), "kind": "impl", "item": "rust-impl",
                "start_line": idx, "end_line": end,
                "sha256": range_digest(lines, idx, end),
            })
    if not braces_balanced(clean):
        facts["parse_error"] = "unbalanced braces"
    facts["defines"].sort(key=lambda d: (d["start_line"], d["name"]))
    return facts


JAVA_PACKAGE_RE = re.compile(r"^\s*package\s+([\w.]+)\s*;")
JAVA_IMPORT_RE = re.compile(r"^\s*import\s+(?:static\s+)?([\w.*]+)\s*;")
JAVA_TYPE_RE = re.compile(r"\b(class|interface|enum|record|@interface)\s+([A-Za-z_]\w*)")
JAVA_METHOD_RE = re.compile(
    r"^\s*(?:@\w+\s+)*(?:(?:public|protected|private|static|final|abstract|synchronized|native|default|strictfp)\s+)*"
    r"(?:<[^>]+>\s+)?([\w.$<>\[\],?\s]+?)\s+([A-Za-z_]\w*)\s*\([^;{]*\)\s*(?:throws\s+[\w,.\s]+)?\{"
)
JAVA_KEYWORDS = {
    "if", "for", "while", "switch", "catch", "synchronized", "try", "do", "else", "return",
    "new", "throw", "assert", "case", "super", "this", "record",
}


def extract_java(root: str, rel: str, text: str) -> dict:
    lines = split_lines(text)
    clean = clean_lines(text)
    facts = {
        "path": rel, "language": "java", "adapter": ADAPTER_BY_LANGUAGE["java"],
        "loc": len(lines), "parse_error": None, "imports": [], "defines": [],
        "calls_lexical": 0, "package": None,
    }
    pkg, _pline = _first_line(text, JAVA_PACKAGE_RE)
    facts["package"] = pkg
    for idx, raw in enumerate(lines, start=1):
        m = JAVA_IMPORT_RE.match(raw)
        if m:
            facts["imports"].append({
                "module": m.group(1), "kind": "import", "level": 0,
                "line": idx, "digest": range_digest(lines, idx, idx),
            })
        facts["calls_lexical"] += len(re.findall(r"\w+\s*\(", clean[idx - 1]))
    declared_types = []
    for idx, cleaned in enumerate(clean, start=1):
        for m in JAVA_TYPE_RE.finditer(cleaned):
            kw, name = m.group(1), m.group(2)
            end = block_end(clean, idx)
            declared_types.append(name)
            facts["defines"].append({
                "name": name,
                "kind": "interface" if kw in ("interface", "@interface") else "class",
                "item": f"java-{kw.lstrip('@')}",
                "start_line": idx, "end_line": end,
                "sha256": range_digest(lines, idx, end),
            })
        m = JAVA_METHOD_RE.match(cleaned)
        if m:
            ret, name = (m.group(1) or "").strip(), m.group(2)
            if name not in JAVA_KEYWORDS and not ret.endswith("class") and ret:
                end = block_end(clean, idx)
                facts["defines"].append({
                    "name": name, "kind": "method", "item": "java-method",
                    "start_line": idx, "end_line": end,
                    "sha256": range_digest(lines, idx, end),
                })
    if pkg is None and "package " not in text[:2000]:
        facts["parse_error"] = "missing package declaration"
    elif not braces_balanced(clean):
        facts["parse_error"] = "unbalanced braces"
    facts["defines"].sort(key=lambda d: (d["start_line"], d["name"]))
    return facts


EXTRACTORS = {
    "python": extract_python,
    "ts-js": extract_ts,
    "go": extract_go,
    "rust": extract_rust,
    "java": extract_java,
}


def extract_file(root: str, rel: str, text: str) -> dict:
    lang = language_of(rel)
    if lang is None:
        return {"path": rel, "language": "unknown", "adapter": "none", "loc": len(split_lines(text)),
                "parse_error": "unsupported suffix", "imports": [], "defines": [], "calls_lexical": 0}
    return EXTRACTORS[lang](root, rel, text)


# ---------------------------------------------------------------- 依赖解析

def resolve_python_import(importer: str, entry: dict, by_module: dict, by_basename: dict | None = None) -> list[dict]:
    """把 import 语句解析为仓库内模块边。解析不到的一律进 external/unresolved，不猜。"""
    by_basename = by_basename or {}

    def sibling(name: str):
        """扁平脚本目录里 `import helper` 指向同仓 scripts/helper.py 的情形。"""
        hits = by_basename.get(name.split(".")[-1], [])
        return hits[0] if len(hits) == 1 else None

    resolved = []
    if entry["kind"] == "import":
        target = entry["module"]
        if target in by_module:
            resolved.append({"to": target, "confidence": "exact", "line": entry["line"]})
        else:
            root_pkg = target.split(".")[0]
            if root_pkg in by_module:
                resolved.append({"to": root_pkg, "confidence": "package-prefix", "line": entry["line"]})
            elif sibling(target):
                resolved.append({"to": sibling(target), "confidence": "sibling-module", "line": entry["line"]})
            else:
                resolved.append({"to": None, "confidence": "external",
                                 "category": "stdlib" if root_pkg in STDLIB else "third-party",
                                 "line": entry["line"], "raw": target})
    else:
        base = entry["module"]
        if entry["level"]:
            # 相对导入：按导入者所在包上溯
            pkg_parts = os.path.dirname(importer).split("/")
            up = entry["level"] - 1
            base_parts = pkg_parts[: len(pkg_parts) - up] if up else pkg_parts
            candidate = ".".join([p for p in base_parts if p] + ([base] if base else []))
        else:
            candidate = base
        if candidate in by_module:
            resolved.append({"to": candidate, "confidence": "exact", "line": entry["line"]})
        elif not entry.get("level") and base.split(".")[0] in STDLIB:
            resolved.append({"to": None, "confidence": "external", "category": "stdlib",
                             "line": entry["line"], "raw": base})
        elif not entry.get("level") and sibling(base):
            resolved.append({"to": sibling(base), "confidence": "sibling-module", "line": entry["line"]})
        elif not entry.get("level") and base:
            resolved.append({"to": None, "confidence": "external", "category": "third-party",
                             "line": entry["line"], "raw": base})
        else:
            resolved.append({"to": None, "confidence": "unresolved", "line": entry["line"], "raw": candidate})
    return resolved


# ---------------------------------------------------------------- 多语言导入解析

def _external(raw: str, category: str, line: int, confidence: str = "external") -> dict:
    return {"to": None, "confidence": confidence, "category": category, "line": line, "raw": raw}


def _match_suffix(spec: str, by_module: dict, confidence: str, line: int) -> dict:
    """把 a.b.c 这样的模块路径按"最长后缀"匹配到仓库内模块。"""
    parts = [p for p in spec.split(".") if p]
    while parts:
        candidate = ".".join(parts)
        if candidate in by_module:
            return {"to": candidate, "confidence": confidence, "line": line}
        parts = parts[1:]
    return {"to": None, "confidence": "unresolved", "line": line, "raw": spec}


def resolve_ts_import(importer: str, entry: dict, by_module: dict) -> list[dict]:
    spec = entry["module"]
    line = entry["line"]
    if spec.startswith("."):
        base_dir = os.path.dirname(importer)
        joined = os.path.normpath(os.path.join(base_dir, spec)).replace(os.sep, "/")
        base = os.path.splitext(joined)[0].lstrip("./")
        for cand in (base.replace("/", "."),
                     (base + "/index").replace("/", "."),
                     base.replace("/", ".") + ".index"):
            if cand in by_module:
                return [{"to": cand, "confidence": "relative-path", "line": line}]
        return [{"to": None, "confidence": "unresolved", "raw": spec, "line": line}]
    if spec.startswith("node:") or spec.split("/")[0] in TS_BUILTIN:
        return [_external(spec, "stdlib", line)]
    return [_external(spec, "third-party", line)]


TS_BUILTIN = frozenset("""
assert async_hooks buffer child_process cluster console constants crypto dgram dns domain events
fs http http2 https module net os path perf_hooks process punycode querystring readline repl stream
string_decoder timers tls trace_events tty url util v8 vm wasi worker_threads zlib
""".split())


def resolve_go_import(importer: str, entry: dict, by_module: dict, by_dir: dict) -> list[dict]:
    spec = entry["module"]
    line = entry["line"]
    head = spec.split("/")[0]
    if "." not in head:
        return [_external(spec, "stdlib", line)]
    last = spec.split("/")[-1]
    hits = by_dir.get(last) or []
    if len(hits) == 1:
        return [{"to": hits[0], "confidence": "go-package-dir", "line": line}]
    if len(hits) > 1:
        same_pkg = [m for m in hits if m.split(".")[-1] == last]
        pick = (same_pkg or hits)[0]
        return [{"to": pick, "confidence": "go-package-dir-ambiguous", "line": line}]
    return [_external(spec, "third-party" if "." in head else "stdlib", line)]


def _match_module_tail(name: str, by_module: dict) -> str | None:
    """在模块 id 中按末段名唯一匹配（Rust 的 main_support.rs → src.main_support）。"""
    hits = [mid for mid in by_module if mid == name or mid.endswith("." + name)]
    return hits[0] if len(hits) == 1 else None


RUST_LOCAL_HEADS = ("crate", "self", "super")


def resolve_rust_import(importer: str, entry: dict, by_module: dict, by_dir: dict) -> list[dict]:
    line = entry["line"]
    if entry["kind"] == "mod":
        name = entry["module"]
        base_dir = os.path.dirname(importer)
        prefix = base_dir.replace("/", ".")
        for cand in (f"{prefix}.{name}".strip("."), f"{prefix}.{name}.mod".strip("."),
                     f"{base_dir}/{name}/mod".replace("/", ".")):
            if cand in by_module:
                return [{"to": cand, "confidence": "rust-mod-decl", "line": line}]
        return [{"to": None, "confidence": "unresolved", "raw": name, "line": line}]
    spec = entry["module"]
    parts = [p for p in spec.split("::") if p]
    if not parts:
        return [{"to": None, "confidence": "unresolved", "raw": spec, "line": line}]
    head = parts[0]
    if head not in RUST_LOCAL_HEADS:
        if head in RUST_STDLIB:
            return [_external(spec, "stdlib", line)]
        return [_external(spec, "third-party", line)]
    if head == "super":
        base_dir = os.path.dirname(os.path.dirname(importer))
        rest = parts[1:]
    elif head == "self":
        base_dir = os.path.dirname(importer)
        rest = parts[1:]
    else:
        base_dir = ""
        rest = parts[1:]
    if not rest:
        return [{"to": None, "confidence": "unresolved", "raw": spec, "line": line}]
    # crate 路径首段优先映射到同名目录（Rust 模块常一格一目录），其次按末段名唯一匹配。
    for seg in rest:
        dir_hits = by_dir.get(seg) or []
        if len(dir_hits) == 1:
            return [{"to": dir_hits[0], "confidence": "rust-crate-dir", "line": line}]
        tail = _match_module_tail(seg, by_module)
        if tail:
            return [{"to": tail, "confidence": "rust-crate-module", "line": line}]
    joined = ".".join([p for p in [base_dir.replace("/", ".")] if p] + rest)
    return [_match_suffix(joined, by_module, "rust-module-path", line)]


def resolve_java_import(importer: str, entry: dict, by_module: dict, by_package: dict) -> list[dict]:
    spec = entry["module"]
    line = entry["line"]
    if spec.startswith(JAVA_STDLIB_PREFIX):
        return [_external(spec, "stdlib", line)]
    if spec.endswith(".*"):
        prefix = spec[:-2]
        hits = [mid for fq, mid in by_package.items() if fq.startswith(prefix + ".")]
        if hits:
            return [{"to": sorted(set(hits))[0], "confidence": "java-package-wildcard", "line": line}]
        return [_external(spec, "third-party", line)]
    if spec in by_package:
        return [{"to": by_package[spec], "confidence": "java-fqcn", "line": line}]
    return [_external(spec, "third-party", line)]


def resolve_import(facts: dict, entry: dict, by_module: dict, by_basename: dict,
                   by_dir: dict, by_package: dict) -> list[dict]:
    lang = facts.get("language")
    if lang == "ts-js":
        return resolve_ts_import(facts["path"], entry, by_module)
    if lang == "go":
        return resolve_go_import(facts["path"], entry, by_module, by_dir)
    if lang == "rust":
        return resolve_rust_import(facts["path"], entry, by_module, by_dir)
    if lang == "java":
        return resolve_java_import(facts["path"], entry, by_module, by_package)
    return resolve_python_import(facts["path"], entry, by_module, by_basename)


# ---------------------------------------------------------------- capture

def capture(repo: str, out_path: str) -> dict:
    repo = os.path.abspath(repo)
    files, excluded, unsupported = walk_sources(repo)
    facts = []
    for rel in files:
        full = os.path.join(repo, rel)
        try:
            text = read_text_utf8(full)
        except OSError as exc:
            facts.append({"path": rel, "parse_error": f"read failed: {exc}", "imports": [], "defines": [], "loc": 0,
                          "language": "unknown", "adapter": "none", "calls_lexical": 0})
            continue
        facts.append(extract_file(repo, rel, text))

    by_module = {module_id_of(f["path"]): f for f in facts}
    by_basename: dict[str, list[str]] = {}
    for _mid in by_module:
        by_basename.setdefault(_mid.split(".")[-1], []).append(_mid)

    # Go 按包目录、Java 按全限定类名建索引；两者都是语言内唯一的解析口径。
    by_dir: dict[str, list[str]] = {}
    by_package: dict[str, str] = {}
    for f in facts:
        mid = module_id_of(f["path"])
        head = dir_cluster_of(f["path"])
        if head and head != ".":
            by_dir.setdefault(head.split(".")[-1], []).append(mid)
        pkg = f.get("package")
        if pkg:
            by_package.setdefault(f"{pkg}.{os.path.splitext(os.path.basename(f['path']))[0]}", mid)

    nodes, edges, unknowns = [], [], []
    external_refs = {"stdlib": 0, "third-party": 0}
    third_party = set()
    for f in facts:
        mid = module_id_of(f["path"])
        text_lines = split_lines(read_text_utf8(os.path.join(repo, f["path"]))) if not f["parse_error"] else []
        total = len(text_lines)
        # 文件级证据用整文件摘要：任何改动（含末尾追加）都会变。
        # 行区间证据留给符号级断言，只有它才有"移动但内容不变"的语义。
        source = {
            "path": f["path"],
            "kind": "file",
            "sha256": sha256_text("\n".join(text_lines)) if total else None,
        }
        nodes.append({
            "id": mid,
            "kind": "module",
            "label": mid.split(".")[-1],
            "cluster": dir_cluster_of(f["path"]),
            "language": f["language"],
            "adapter": f["adapter"],
            "loc": f["loc"],
            "symbol_count": len(f["defines"]),
            "symbols": f["defines"][:40],
            "sources": [source],
            "parse_error": f["parse_error"],
        })
        if f["parse_error"]:
            unknowns.append({"about": mid, "reason": "file failed to parse", "detail": f["parse_error"]})

        for entry in f["imports"]:
            for res in resolve_import(f, entry, by_module, by_basename, by_dir, by_package):
                if res["to"] is None:
                    if res.get("confidence") == "external":
                        ext = res.get("category") or "third-party"
                        external_refs[ext] = external_refs.get(ext, 0) + 1
                        if ext == "third-party" and res.get("raw"):
                            third_party.add(res["raw"].split(".")[0])
                    else:
                        # 相对导入解析不到 = 仓库内真实断链，必须显式暴露
                        unknowns.append({
                            "about": mid, "reason": "import target not inside repository",
                            "detail": res.get("raw"), "line": res["line"], "path": f["path"],
                        })
                elif res["to"] != mid:
                    edges.append({
                        "from": mid, "to": res["to"], "kind": "imports",
                        "confidence": res["confidence"],
                        "sources": [{
                            "path": f["path"], "start_line": res["line"], "end_line": res["line"],
                            "sha256": range_digest(text_lines, res["line"], res["line"]),
                        }],
                    })

    # 去重边，保留首条证据，记录条数
    merged = {}
    for e in edges:
        key = (e["from"], e["to"], e["kind"])
        if key in merged:
            merged[key]["occurrences"] += 1
            merged[key]["sources"].extend(e["sources"])
        else:
            merged[key] = {**e, "occurrences": 1}
    edges = sorted(merged.values(), key=lambda e: (e["from"], e["to"]))

    clusters = {}
    for n in nodes:
        c = clusters.setdefault(n["cluster"], {"id": n["cluster"], "modules": 0, "loc": 0, "out": 0, "in": 0})
        c["modules"] += 1
        c["loc"] += n["loc"]
    for e in edges:
        src = nodes_by_id(nodes, e["from"])
        dst = nodes_by_id(nodes, e["to"])
        if src and dst and src["cluster"] != dst["cluster"]:
            clusters[src["cluster"]]["out"] += 1
            clusters[dst["cluster"]]["in"] += 1

    # 环检测（文件级 import 环），作为图上"问题"类断言的证据
    cycles = find_cycles(edges)

    doc = {
        "schema_version": SCHEMA_VERSION,
        "repository": repository_identity(repo),
        "scope": {
            "analyzed_files": len(files),
            "excluded_files": len(excluded),
            "excluded_paths_sample": excluded[:20],
            "unsupported_files": len(unsupported),
            "languages": sorted({f["language"] for f in facts}),
        },
        "nodes": nodes,
        "relationships": edges,
        "clusters": sorted(clusters.values(), key=lambda c: -c["loc"]),
        "external_dependencies": {
            "stdlib_imports": external_refs["stdlib"],
            "third_party_imports": external_refs["third-party"],
            "third_party_packages": sorted(third_party),
        },
        "cycles": cycles,
        "unknowns": unknowns,
        "totals": {
            "nodes": len(nodes),
            "relationships": len(edges),
            "unknowns": len(unknowns),
            "parse_errors": sum(1 for f in facts if f["parse_error"]),
        },
    }
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=2, sort_keys=False)
    return doc


def nodes_by_id(nodes, wanted):
    for n in nodes:
        if n["id"] == wanted:
            return n
    return None


def find_cycles(edges, limit=20):
    graph = {}
    for e in edges:
        graph.setdefault(e["from"], []).append(e["to"])
    cycles, seen = [], set()

    def dfs(node, stack, path):
        if len(cycles) >= limit:
            return
        for nxt in graph.get(node, []):
            if nxt in stack:
                idx = stack.index(nxt)
                cyc = stack[idx:] + [nxt]
                key = tuple(sorted(set(cyc)))
                if key not in seen:
                    seen.add(key)
                    cycles.append(cyc)
            elif len(stack) < 12:
                dfs(nxt, stack + [nxt], path + [nxt])

    for start in list(graph)[:400]:
        dfs(start, [start], [start])
        if len(cycles) >= limit:
            break
    return cycles


# ---------------------------------------------------------------- check（漂移）

RANK = {"valid": 0, "unverifiable": 1, "changed": 2, "missing": 3}


def find_range_multiplicity(lines, length, digest):
    hits = []
    for i in range(1, max(len(lines) - length + 2, 1)):
        if i > MOVE_SEARCH_MAX:
            break
        if range_digest(lines, i, i + length - 1) == digest:
            hits.append(i)
    return hits


def check_location(repo: str, loc: dict, captured_occurrences: int = 1) -> dict:
    rel = loc.get("path")
    if not rel or os.path.isabs(rel) or ".." in rel.split("/"):
        return {"status": "unverifiable", "reason": "path is not a plain repository-relative path"}
    full = os.path.join(repo, rel)
    if not os.path.exists(full):
        return {"status": "missing", "reason": "file no longer exists"}
    try:
        text = read_text_utf8(full)
    except OSError as exc:
        return {"status": "unverifiable", "reason": f"file cannot be read ({exc})"}
    lines = split_lines(text)
    start, end, digest = loc.get("start_line"), loc.get("end_line"), loc.get("sha256")
    if not digest:
        return {"status": "unverifiable", "reason": "no captured text"}
    if loc.get("kind") == "file":
        # 文件级：整文件摘要不等即为 changed，不存在"移动"语义
        if sha256_text("\n".join(lines)) == digest:
            return {"status": "valid"}
        return {"status": "changed", "reason": "file content differs from the capture"}
    if not isinstance(start, int) or not isinstance(end, int):
        return {"status": "unverifiable", "reason": "no captured range"}
    length = end - start + 1
    if end <= len(lines) and range_digest(lines, start, end) == digest:
        return {"status": "valid"}
    hits = find_range_multiplicity(lines, length, digest)
    if len(hits) == 1 and captured_occurrences == 1:
        return {"status": "valid", "moved": True, "current_start_line": hits[0],
                "reason": f"unchanged, moved from line {start} to {hits[0]}"}
    if len(hits) > 1:
        return {"status": "changed",
                "reason": "cited block is now ambiguous: identical text occurs more than once"}
    return {"status": "changed", "reason": "cited lines differ from the capture"}


def worst(statuses):
    return max(statuses, key=lambda s: RANK.get(s, 0)) if statuses else "valid"


def tally_symbols(locs):
    out = {"valid": 0, "moved": 0, "changed": 0, "missing": 0, "unverifiable": 0}
    for loc in locs:
        status = loc.get("status", "unverifiable")
        out[status] = out.get(status, 0) + 1
        if status == "valid" and loc.get("moved"):
            out["moved"] += 1
    return out


def check(repo: str, evidence_path: str, out_path: str) -> dict:
    with open(evidence_path, encoding="utf-8") as fh:
        doc = json.load(fh)
    repo = os.path.abspath(repo)
    identity = repository_identity(repo)
    drift = {
        "schema_version": SCHEMA_VERSION,
        "checked_at": identity["captured_at"],
        "captured_revision": doc.get("repository", {}).get("rev"),
        "current_revision": identity["rev"],
        "revision_changed": doc.get("repository", {}).get("rev") != identity["rev"],
        "working_tree_dirty_lines": identity["working_tree_dirty_lines"],
        "nodes": {},
        "relationships": {},
        "summary": {},
    }
    node_status = []
    for n in doc.get("nodes", []):
        locs = [check_location(repo, s) for s in n.get("sources", [])]
        path = n["sources"][0]["path"] if n.get("sources") else None
        symbol_locs = []
        if path:
            for sym in n.get("symbols", []):
                if not sym.get("sha256") or not sym.get("start_line"):
                    continue
                symbol_locs.append({
                    "symbol": sym["name"],
                    **check_location(repo, {
                        "path": path,
                        "start_line": sym["start_line"],
                        "end_line": sym.get("end_line", sym["start_line"]),
                        "sha256": sym["sha256"],
                    }),
                })
        status = worst([l["status"] for l in locs])
        node_status.append(status)
        drift["nodes"][n["id"]] = {
            "status": status,
            "file_level": locs,
            "symbol_level": {
                "checked": len(symbol_locs),
                "summary": tally_symbols(symbol_locs),
                "changed_symbols": [s for s in symbol_locs if s["status"] != "valid"][:10],
            },
        }
    edge_status = []
    for e in doc.get("relationships", []):
        locs = [check_location(repo, s, e.get("occurrences", 1)) for s in e.get("sources", [])]
        status = worst([l["status"] for l in locs])
        edge_status.append(status)
        drift["relationships"][f'{e["from"]}->{e["to"]}'] = {"status": status, "locations": locs}

    def tally(statuses):
        out = {"valid": 0, "changed": 0, "missing": 0, "unverifiable": 0}
        for s in statuses:
            out[s] = out.get(s, 0) + 1
        return out

    drift["summary"] = {
        "nodes": tally(node_status),
        "relationships": tally(edge_status),
        "worst": worst(node_status + edge_status),
        "verdict": "fresh" if worst(node_status + edge_status) == "valid" else "stale",
    }
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(drift, fh, ensure_ascii=False, indent=2)
    return drift


# ---------------------------------------------------------------- trace 导出

def to_trace(evidence_path: str, out_path: str, top: int = 12) -> str:
    with open(evidence_path, encoding="utf-8") as fh:
        doc = json.load(fh)
    repo = doc["repository"]
    rows = []
    nodes = sorted(doc["nodes"], key=lambda n: -n["loc"])[:top]
    indeg = {}
    outdeg = {}
    for e in doc["relationships"]:
        outdeg[e["from"]] = outdeg.get(e["from"], 0) + 1
        indeg[e["to"]] = indeg.get(e["to"], 0) + 1
    for n in nodes:
        src = n["sources"][0]
        if src.get("kind") == "file":
            span = src["path"]
        else:
            span = f'{src["path"]}:{src["start_line"]}-{src["end_line"]}'
        if n.get("symbols"):
            first = n["symbols"][0]
            span = f'{src["path"]}:{first["start_line"]}-{first["end_line"]}'
        rows.append({
            "source": span,
            "claim": f'{n["label"]}（{n["loc"]} 行，{n["symbol_count"]} 个符号）',
            "satisfied_by": f'{outdeg.get(n["id"], 0)} 条出边 / {indeg.get(n["id"], 0)} 条入边',
            "verified_by": "live_evidence.py check（行区间 sha256 比对）",
            "digest": (src.get("sha256") or "")[:12],
        })
    lines = [
        f"# 需求可追溯表 · {repo.get('url') or 'local'}",
        "",
        f"- revision: `{repo.get('rev')}`",
        f"- 工作树脏行数: {repo.get('working_tree_dirty_lines')}",
        f"- 采集时间: {repo.get('captured_at')}",
        f"- 节点/关系/未知项: {doc['totals']['nodes']} / {doc['totals']['relationships']} / {doc['totals']['unknowns']}",
        "",
        "| Source | Requirement | Satisfied by | Verified by | Digest |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        lines.append(f'| <code>{r["source"]}</code> | {r["claim"]} | {r["satisfied_by"]} | {r["verified_by"]} | <code>{r["digest"]}</code> |')
    if doc["unknowns"]:
        lines += ["", "## 未知项（显式声明，不编）", ""]
        for u in doc["unknowns"][:15]:
            lines.append(f'- `{u["about"]}` — {u["reason"]}: {u.get("detail")}')
    text = "\n".join(lines) + "\n"
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return text


# ---------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(description="live evidence collector")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p1 = sub.add_parser("capture")
    p1.add_argument("repo")
    p1.add_argument("--out", required=True)

    p2 = sub.add_parser("check")
    p2.add_argument("repo")
    p2.add_argument("--evidence", required=True)
    p2.add_argument("--out", required=True)
    p2.add_argument("--fail-on", choices=("none", "stale", "missing"), default="none",
                    help="CI 门禁：stale=任何非 valid 即退出 3；missing=出现 missing 即退出 4")

    p3 = sub.add_parser("trace")
    p3.add_argument("--evidence", required=True)
    p3.add_argument("--out", required=True)
    p3.add_argument("--top", type=int, default=12)

    args = ap.parse_args(argv)
    if args.cmd == "capture":
        doc = capture(args.repo, args.out)
        print(json.dumps({"ok": True, "out": args.out, **doc["totals"],
                          "scope": doc["scope"], "repository": doc["repository"]},
                         ensure_ascii=False, indent=2))
    elif args.cmd == "check":
        drift = check(args.repo, args.evidence, args.out)
        print(json.dumps({"ok": True, "out": args.out, **drift["summary"],
                          "revision_changed": drift["revision_changed"]},
                         ensure_ascii=False, indent=2))
        if args.fail_on == "stale" and drift["summary"]["verdict"] != "fresh":
            return 3
        if args.fail_on == "missing" and (
                drift["summary"]["nodes"].get("missing") or drift["summary"]["relationships"].get("missing")):
            return 4
    else:
        to_trace(args.evidence, args.out, args.top)
        print(json.dumps({"ok": True, "out": args.out}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
