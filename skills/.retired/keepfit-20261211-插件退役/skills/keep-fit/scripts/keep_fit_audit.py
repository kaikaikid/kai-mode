#!/usr/bin/env python3
"""keep-fit 体检：底账清点、三箱候选与增量审查。

只出候选：本工具对仓内任何文件都没有正文写入口，A 箱尤其没有。
判据正本见 ../references/rulebook.md，白名单见 ../references/whitelist.md。
增量口径：git 变更集定候选，内容哈希定是否真变；任何异常一律朝「审」失败。
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

SCHEMA_INVENTORY = "kai-mode-keep-fit-inventory/1"
SCHEMA_CLASSIFY = "kai-mode-keep-fit-classify/1"
SCHEMA_STATE = "kai-mode-keep-fit-state/1"
SKIP_REASONS = ("unchanged", "normalize-only", "out-of-scope", "unreadable")
STATE_ENV = "KAI_AGENT_DATA_ROOT"
STATE_REL = "kai-mode/keep-fit-state.json"
LEDGER_COMMANDS = ("check", "baseline", "apply", "report")

MUST_WORDS = ("必须", "禁止", "不得", "不许", "MUST NOT", "MUST", "SHOULD")
STEP_WORDS = ("→", "->", "然后", "接着")
SLOP_WORDS = (
    "substrate", "wedge", "flywheel", "north star", "bedrock", "scaffolding", "paradigm", "seamless",
    "robust", "leverage", "holistic", "synergy", "best-in-class", "cutting-edge", "game-changer",
    "deep dive", "circle back", "low-hanging", "move the needle", "at scale", "first-class",
    "world-class", "mission-critical", "next-generation", "end-to-end", "single source of truth",
)
SLOP_LINES = ("希望这有帮助", "希望有帮助", "当然", "你说得对", "如有疑问", "随时告诉我",
              "让我们", "以下是", "总之", "综上所述")

VERSION_RE = re.compile(r"\b\d+\.\d+\.\d+\b")
THRESHOLD_RE = re.compile(r"≤\s*\d+\s*(?:KB|MB|秒|行|项|%)")
LIST_MARK_RE = re.compile(r"^\s*(?:\d+\.|[-*])\s")
SLUG_RE = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)+")
PATH_RE = re.compile(r"[\w.-]+/[\w./-]*[A-Za-z0-9]")
COMMAND_RE = re.compile(r"(?:^|\s)(?:python|git|npm|node|pwsh|powershell)\s|--[a-z][\w-]*")
FIELD_RE = re.compile(r"[a-z]+_[a-z_]+|[a-z]+[A-Z][a-zA-Z]+")
HEAD_MARK_RE = re.compile(r"^\s*(?:[-*]\s+|\d+\.\s+|\|\s*)")


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _read_bytes(path: Path):
    try:
        return path.read_bytes()
    except OSError:
        return None


def _normalized_sha(data: bytes) -> str:
    """去 BOM → CRLF 归 LF → sha256（顺序固定，不换）。"""
    body = data[3:] if data.startswith(b"\xef\xbb\xbf") else data
    return _sha256(body.replace(b"\r\n", b"\n"))


def _fingerprint(text: str) -> str:
    """小写 → 去行首标记 → 去标点与空白 → 数字换成占位符 → sha1[:16]。"""
    body = HEAD_MARK_RE.sub("", text.strip().lower())
    body = re.sub(r"[^\w]+", "", body)
    body = re.sub(r"\d+", "#", body)
    return hashlib.sha1(body.encode("utf-8")).hexdigest()[:16]


def _find_root(start: Path) -> Path:
    for cand in [start] + list(start.parents):
        if (cand / "registry.json").is_file():
            return cand
    return start


def _ledger():
    """账本、基线、收口与报告单独一件：这里按路径加载，判据与实现都不复制第二份。"""
    script = Path(__file__).resolve().with_name("keep_fit_ledger.py")
    spec = importlib.util.spec_from_file_location("keep_fit_ledger", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _decode(data: bytes) -> str:
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("utf-8", "replace")


def _count_lines(text: str) -> int:
    return text.count("\n") + (0 if not text or text.endswith("\n") else 1)


def _scope_paths(root: Path, scope: str):
    """install 面 = 每个技能的 md；all 面再加仓根说明与文档。

    两种布局都收：个人仓扁平 skills/<name>/ 与插件层 <plugin>/skills/<name>/。
    基线 allow 里的路径（skills/gold/…、skills/set-kai-mode/…）是扁平布局，
    只认 */skills/*/ 会把个人仓扫成空集、让棘轮空跑。set 去重避免同一文件重复计。
    """
    found = set()
    for pattern in (
        "skills/*/SKILL.md", "*/skills/*/SKILL.md",
        "skills/*/references/**/*.md", "*/skills/*/references/**/*.md",
    ):
        for path in root.glob(pattern):
            if path.is_file():
                found.add(path.relative_to(root).as_posix())
    if scope == "all":
        for pattern in ("AGENTS.md", "docs/*.md", "docs/adr/*.md"):
            for path in root.glob(pattern):
                if path.is_file():
                    found.add(path.relative_to(root).as_posix())
    return sorted(found)


def _safe_rel(rel: str) -> bool:
    if not rel or rel.startswith("/") or re.match(r"^[A-Za-z]:", rel):
        return False
    return ".." not in rel.split("/")


def _git(root: Path, *args):
    """只读 git 查询。--no-optional-locks 关掉索引刷新写盘，Windows 上约省一半时间。"""
    try:
        proc = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(root), *args],
            capture_output=True, text=True, timeout=60, errors="replace",
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout if proc.returncode == 0 else None


def _unquote(text: str) -> str:
    body = text.strip()
    if len(body) >= 2 and body[0] == '"' and body[-1] == '"':
        try:
            return json.loads(body)
        except ValueError:
            return body[1:-1]
    return body


def _parse_status_v2(text: str):
    """porcelain=v2：顺带取出 HEAD，省掉一次 rev-parse。"""
    head, changed, renames = "", set(), {}
    for line in text.splitlines():
        if line.startswith("# branch.oid "):
            head = line[len("# branch.oid "):].strip()
            continue
        if not line or line.startswith("#"):
            continue
        if line[:2] in ("? ", "! "):
            changed.add(_unquote(line[2:]))
            continue
        if line.startswith("2 "):
            parts = line.split(" ", 9)
            if len(parts) < 10:
                continue
            fresh, _, old = parts[9].partition("\t")
            fresh, old = _unquote(fresh), _unquote(old)
            changed.add(fresh)
            if old:
                renames[fresh] = old
            continue
        if line.startswith("1 "):
            parts = line.split(" ", 8)
            if len(parts) >= 9:
                changed.add(_unquote(parts[8]))
            continue
        if line.startswith("u "):
            parts = line.split(" ", 10)
            if len(parts) >= 11:
                changed.add(_unquote(parts[10]))
    return head, changed, renames


def _parse_name_status(text: str):
    changed, renames = set(), {}
    for line in text.splitlines():
        parts = line.split("\t")
        if len(parts) < 2:
            continue
        status = parts[0].strip()
        if status[:1] in ("R", "C") and len(parts) >= 3:
            changed.add(parts[2])
            if status[:1] == "R":
                renames[parts[2]] = parts[1]
            continue
        changed.add(parts[1])
    return changed, renames


def _changed_set(root: Path, last_commit: str):
    """G1 先跑；干净且提交未变则 G2/G3 必空，直接收工。任一失败即降级。"""
    started = time.perf_counter()
    info = {"changed": set(), "renames": {}, "degraded": False, "head": "", "queries": 0}
    out = _git(root, "status", "--porcelain=v2", "-uall", "--branch")
    if out is None:
        info["degraded"] = True
        info["git_ms"] = int((time.perf_counter() - started) * 1000)
        return info
    info["queries"] = 1
    head, changed, renames = _parse_status_v2(out)
    info["head"], info["changed"], info["renames"] = head, changed, renames
    settled = bool(head) and head == last_commit and not changed
    if not settled:
        queries = [["diff", "--name-status", "-M", "HEAD", "--", "."]]
        if last_commit:
            queries.append(["diff", "--name-status", "-M", last_commit, "--", "."])
        for args in queries:
            out = _git(root, *args)
            if out is None:
                continue
            info["queries"] += 1
            got, ren = _parse_name_status(out)
            info["changed"] |= got
            info["renames"].update(ren)
    info["git_ms"] = int((time.perf_counter() - started) * 1000)
    return info


def _state_path(explicit):
    if explicit:
        return Path(explicit), None
    data_root = os.environ.get(STATE_ENV)
    if not data_root:
        return None, (
            "未设置 %s，无法定位指纹台账。修法：设置该环境变量，"
            "或用 --state <路径> 显式指定。" % STATE_ENV
        )
    return Path(data_root) / STATE_REL, None


def _read_state(path: Path):
    """读台账：缺失、不可解析、schema 不符一律返回 (None, ['F4'])。"""
    if path is None or not path.is_file():
        return None, ["F4"]
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, ["F4"]
    if not isinstance(payload, dict) or payload.get("schema") != SCHEMA_STATE:
        return None, ["F4"]
    if not isinstance(payload.get("entries"), list):
        return None, ["F4"]
    return payload, []


def _write_state(path: Path, payload) -> None:
    """整表原子重写：同目录 tmp + os.replace，不做原地追加。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    text = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def _tool_fingerprint(root: Path) -> str:
    here = Path(__file__).resolve()
    refs = here.parent.parent / "references"
    digest = hashlib.sha256()
    for path in (here, refs / "rulebook.md", refs / "whitelist.md"):
        digest.update(_normalized_sha(_read_bytes(path) or b"").encode("ascii"))
    return digest.hexdigest()[:32]


def _rulebook_version(root: Path) -> str:
    here = Path(__file__).resolve()
    data = _read_bytes(here.parent.parent / "references" / "rulebook.md")
    if data is None:
        return ""
    text = _decode(data)
    for line in text.splitlines():
        match = re.match(r"^version:\s*(\S+)", line.strip())
        if match:
            return match.group(1)
    return "sha:" + _normalized_sha(data)[:12]


def _root_id(root: Path) -> str:
    return hashlib.sha1(str(root).replace("\\", "/").casefold().encode("utf-8")).hexdigest()[:16]


def _invalidate(state, fingerprint, rulebook_version, scope, root_id, malformed):
    """F1–F4：任一成立即整体失效，等价 --full。"""
    codes = list(malformed)
    if state is None:
        return sorted(set(codes))
    if state.get("tool_fingerprint") != fingerprint:
        codes.append("F1")
    if state.get("rulebook_version") != rulebook_version:
        codes.append("F2")
    if state.get("scope") != scope or state.get("root_id") != root_id:
        codes.append("F3")
    return sorted(set(codes))


def _entry_index(state):
    index = {}
    if not state:
        return index, []
    dropped = []
    for entry in state.get("entries") or []:
        rel = str(entry.get("path") or "")
        if not _safe_rel(rel):
            dropped.append(rel)
            continue
        index[rel.casefold()] = dict(entry)
    return index, dropped


def _parse_since(text: str):
    """`7d` 或 `YYYY-MM-DD`；解析不了当用法错。"""
    body = (text or "").strip()
    match = re.match(r"^(\d+)d$", body, re.IGNORECASE)
    if match:
        return datetime.now() - timedelta(days=int(match.group(1)))
    try:
        return datetime.strptime(body, "%Y-%m-%d")
    except ValueError:
        return None


def _stale(entry, since_dt) -> bool:
    """--since 兜底：台账 checked_at 早于 since 的一律重审。"""
    if since_dt is None or not entry:
        return False
    try:
        stamp = datetime.strptime(str(entry.get("checked_at") or ""), "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return True
    return stamp < since_dt


def _judge(rel, data, entry, since_dt):
    """返回 (是否实审, 跳过理由)。"""
    if data is None:
        return True, "unreadable"
    if entry is None or _stale(entry, since_dt):
        return True, None
    if not entry.get("normalized_sha"):
        return True, None
    if _normalized_sha(data) != entry["normalized_sha"]:
        return True, None
    if _sha256(data) == entry.get("sha256"):
        return False, "unchanged"
    return False, "normalize-only"


def _collect(root: Path, paths):
    details, blobs = [], {}
    for rel in paths:
        data = _read_bytes(root / rel)
        if data is None:
            details.append({"path": rel, "bytes": 0, "lines": 0, "sha256": ""})
            blobs[rel] = None
            continue
        text = _decode(data)
        details.append({
            "path": rel,
            "bytes": len(data),
            "lines": _count_lines(text),
            "sha256": _sha256(data),
        })
        blobs[rel] = data
    return details, blobs


def _measurable(line: str):
    """可测对象：路径 / 阈值数字 / 命令 / slug / 字段名。"""
    if PATH_RE.search(line):
        return "path"
    if re.search(r"\d+\s*(?:KB|MB|秒|行|项|%|个|条)", line) or re.search(r"≤\s*\d+", line):
        return "threshold"
    if COMMAND_RE.search(line):
        return "command"
    if SLUG_RE.search(line):
        return "slug"
    if FIELD_RE.search(line):
        return "field"
    return None


def _classify_line(line: str, rel: str, upstream_names):
    """单行分类：返回 (box, sub, detail) 或 None。"""
    if THRESHOLD_RE.search(line):
        return ("C", "C3", {"pointer": "预算文件或质量脚本常量"})
    match = VERSION_RE.search(line)
    if match:
        return ("C", "C2", {"pointer": "版本文件或变更日志首节"})
    for name in upstream_names:
        if name and name in line:
            return ("C", "C1", {"upstream": name})
    forced = [word for word in MUST_WORDS if word in line]
    if forced:
        target = _measurable(line)
        if target:
            return ("B", "B", {"rule": forced[0], "measurable": target})
        return ("B", "undecided", {"rule": forced[0]})
    lowered = line.lower()
    for phrase in SLOP_LINES:
        if phrase and phrase in line:
            return ("A", "A4", {"why": "命中空话短句表"})
    for word in SLOP_WORDS:
        if word in lowered:
            return ("A", "A3", {"why": "命中空话词表"})
    if LIST_MARK_RE.match(line) and any(word in line for word in STEP_WORDS):
        return ("A", "A2", {"why": "列表标记 + 承接词，过程性叙述"})
    return None


def _upstream_names(root: Path):
    data = _read_bytes(root / "manifests" / "method-upstream.json")
    if data is None:
        return []
    try:
        payload = json.loads(_decode(data))
    except ValueError:
        return []
    names = []
    for group in (payload.get("categories") or {}).values():
        if isinstance(group, list):
            names.extend(str(item) for item in group if item)
    return sorted(set(names), key=len, reverse=True)


def _rules_for(root: Path, files, blobs):
    upstream = _upstream_names(root)
    rules = []
    for item in files:
        rel = item["path"]
        data = blobs.get(rel)
        if data is None:
            continue
        for number, line in enumerate(_decode(data).splitlines(), start=1):
            verdict = _classify_line(line, rel, upstream)
            if not verdict:
                continue
            box, sub, detail = verdict
            rules.append({
                "id": "r%04d" % (len(rules) + 1),
                "path": rel,
                "line": number,
                "fingerprint": _fingerprint(line),
                "text": line.strip()[:240],
                "candidate": box,
                "sub": sub,
                "detail": detail,
            })
    return rules


def _mark_duplicates(rules):
    """A1：同一指纹在 ≥2 个文件出现。"""
    seen = {}
    for rule in rules:
        seen.setdefault(rule["fingerprint"], set()).add(rule["path"])
    for rule in rules:
        if len(seen[rule["fingerprint"]]) >= 2 and rule["candidate"] != "B":
            rule["candidate"] = "A"
            rule["sub"] = "A1"
            rule["detail"] = {"why": "同指纹在 %d 个文件出现" % len(seen[rule["fingerprint"]])}
    return rules


def _build(args, root: Path):
    scope = args.scope
    since_dt = _parse_since(args.since) if args.since else None
    state_file, state_err = _state_path(args.state)
    state, malformed = (None, ["F4"]) if state_err else _read_state(state_file)
    fingerprint = _tool_fingerprint(root)
    rulebook = _rulebook_version(root)
    root_id = _root_id(root)
    codes = _invalidate(state, fingerprint, rulebook, scope, root_id, malformed)
    index, dropped = _entry_index(state)
    git_info = _changed_set(root, (state or {}).get("last_checked_commit"))
    in_scope = set(_scope_paths(root, scope))
    forced = bool(args.full) or bool(codes)
    return {
        "root": root,
        "scope": scope,
        "state_file": state_file,
        "state": state,
        "codes": codes,
        "index": index,
        "dropped": dropped,
        "git": git_info,
        "in_scope": in_scope,
        "since_dt": since_dt,
        "forced": forced,
    }


def _pick_audit(ctx):
    """决定本次实审集合，同时产出 skipped 明细。"""
    in_scope = ctx["in_scope"]
    scope_files, skipped = [], []
    if ctx["forced"]:
        scope_files = sorted(in_scope)
    else:
        changed = ctx["git"]["changed"]
        for rel in sorted(changed - in_scope):
            skipped.append({"path": rel, "reason": "out-of-scope"})
        scope_files = sorted(changed & in_scope)
        for rel in sorted(in_scope - set(scope_files)):
            entry = ctx["index"].get(rel.casefold())
            if entry is None or _stale(entry, ctx["since_dt"]):
                scope_files.append(rel)
    return sorted(set(scope_files)), skipped


def _apply_skip(ctx, scope_files, skipped_all):
    if ctx["forced"]:
        return list(scope_files)
    audit = []
    for rel in scope_files:
        data = _read_bytes(ctx["root"] / rel)
        verdict, reason = _judge(rel, data, ctx["index"].get(rel.casefold()), ctx["since_dt"])
        if verdict:
            audit.append(rel)
            if reason == "unreadable":
                skipped_all.append({"path": rel, "reason": "unreadable"})
            continue
        entry = ctx["index"][rel.casefold()]
        skipped_all.append({
            "path": rel,
            "reason": reason,
            "last_checked_at": entry.get("checked_at"),
            "last_verdict": entry.get("last_verdict"),
        })
    return audit


def _refresh_entries(ctx, audit, blobs):
    """实审的重写条目；没进本次审查面的旧条目原样保留，越界的剔除。"""
    entries = []
    audited = {rel.casefold() for rel in audit}
    for rel in audit:
        old = ctx["index"].get(rel.casefold()) or {}
        data = blobs.get(rel)
        entries.append({
            "path": rel,
            "sha256": _sha256(data) if data is not None else "",
            "normalized_sha": _normalized_sha(data) if data is not None else "",
            "bytes": len(data) if data is not None else 0,
            "checked_at": _now_iso(),
            "last_verdict": old.get("last_verdict") or "ok",
            "rulebook_version": _rulebook_version(ctx["root"]),
            "hit_count": 0,
        })
    removed = []
    for key, entry in ctx["index"].items():
        if key in audited:
            continue
        if entry.get("path") not in ctx["in_scope"]:
            removed.append(entry.get("path"))
            continue
        bumped = dict(entry)
        bumped["hit_count"] = int(entry.get("hit_count") or 0) + 1
        entries.append(bumped)
    removed.extend(ctx["dropped"])
    return entries, removed


def _commit_id(root: Path, known: str = ""):
    if known:
        return known
    out = _git(root, "rev-parse", "HEAD")
    return out.strip() if out else ""


def _persist(ctx, entries):
    if ctx["state_file"] is None:
        return
    payload = {
        "schema": SCHEMA_STATE,
        "tool_fingerprint": _tool_fingerprint(ctx["root"]),
        "rulebook_version": _rulebook_version(ctx["root"]),
        "scope": ctx["scope"],
        "root_id": _root_id(ctx["root"]),
        "last_checked_commit": _commit_id(ctx["root"], ctx["git"]["head"]),
        "entries": sorted(entries, key=lambda item: item["path"].casefold()),
    }
    _write_state(ctx["state_file"], payload)
    ctx["state"] = payload


def _inventory(root: Path, args):
    started = time.perf_counter()
    ctx = _build(args, root)
    scope_files, skipped = _pick_audit(ctx)
    audit = _apply_skip(ctx, scope_files, skipped)
    hash_started = time.perf_counter()
    files, blobs = _collect(root, audit)
    hash_ms = int((time.perf_counter() - hash_started) * 1000)
    parse_started = time.perf_counter()
    rules = _mark_duplicates(_rules_for(root, files, blobs))
    parse_ms = int((time.perf_counter() - parse_started) * 1000)
    entries, removed = _refresh_entries(ctx, audit, blobs)
    _persist(ctx, entries)
    all_files, _ = _collect(root, sorted(ctx["in_scope"]))
    total_bytes = sum(item["bytes"] for item in all_files)
    scanned = sum(item["bytes"] for item in files)
    skipped_bytes = sum(
        item["bytes"] for item in all_files if item["path"] not in set(audit)
    )
    payload = {
        "schema": SCHEMA_INVENTORY,
        "generated_at": _now_iso(),
        "root": str(root).replace("\\", "/"),
        "scope": ctx["scope"],
        "files": files,
        "totals": {
            "files": len(all_files),
            "bytes": total_bytes,
            "kb": round(total_bytes / 1024),
        },
        "rules": rules,
        "scope_files": audit,
        "skipped": sorted(skipped, key=lambda item: item["path"]),
        "removed": removed,
        "dropped": ctx["dropped"],
        "degraded": bool(ctx["git"]["degraded"]),
        "state_rebuilt": "F4" in ctx["codes"],
        "invalidated": ctx["codes"],
        "scanned_bytes": scanned,
        "skipped_bytes": skipped_bytes,
        "timing": {
            "git_ms": ctx["git"]["git_ms"],
            "hash_ms": hash_ms,
            "parse_ms": parse_ms,
            "total_ms": int((time.perf_counter() - started) * 1000),
        },
    }
    return payload, 0


def _classify(root: Path, args):
    incremental = False
    invalidated = []
    source_path = None
    if args.source:
        try:
            source_path = str(Path(args.source).expanduser().resolve())
            source = json.loads(Path(source_path).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            sys.stderr.write("跑不出清单：--from 指向的清单读不出来\n")
            return None, 2
        if not isinstance(source, dict) or source.get("schema") != SCHEMA_INVENTORY:
            sys.stderr.write(
                "跑不出清单：--from 只接 inventory 产物（schema=%s），"
                "喂 classify 自己的输出只会得到假空集\n" % SCHEMA_INVENTORY)
            return None, 2
        files = source.get("files") or []
        blobs = {item["path"]: _read_bytes(root / item["path"]) for item in files}
        rules = _mark_duplicates(source.get("rules") or _rules_for(root, files, blobs))
        if "scope_files" in source:
            scope_files = source["scope_files"] or []
        else:
            scope_files = [item["path"] for item in files]
        skipped = source.get("skipped") or []
    else:
        inventory, code = _inventory(root, args)
        if code:
            return None, code
        rules = inventory["rules"]
        scope_files = inventory["scope_files"]
        skipped = inventory["skipped"]
        invalidated = inventory.get("invalidated") or []
        incremental = not args.full and not invalidated
    boxes = {"A": [], "B": [], "C": []}
    undecided = []
    for rule in rules:
        if rule.get("sub") == "undecided":
            undecided.append({"id": rule["id"], "path": rule["path"],
                              "line": rule["line"], "reason": "强制词无可测对象"})
            continue
        box = rule.get("candidate")
        if box in boxes:
            item = {"id": rule["id"], "path": rule["path"], "line": rule["line"],
                    "sub": rule.get("sub"), "text": rule.get("text")}
            item.update(rule.get("detail") or {})
            boxes[box].append(item)
    wanted = args.box
    shaped = {}
    for key, items in boxes.items():
        keep = items if wanted in ("all", key) else []
        shaped[key] = {"count": len(keep), "items": keep}
    # 空集判定一律走未过滤口径：--box 只决定显示哪一箱，不决定仓里有没有条目
    totals = {key: len(items) for key, items in boxes.items()}
    unfiltered = {"A": totals["A"], "B": totals["B"], "C": totals["C"],
                  "undecided": len(undecided)}
    empty = not any(totals.values()) and not undecided
    empty_reason = None
    if empty:
        if source_path:
            empty_reason = "给定清单里没有可分类条目（清单内 scope_files %d 个）" % len(scope_files)
        elif incremental:
            cause = sorted({item.get("reason") or "未标注" for item in skipped})
            empty_reason = "增量子集内无可分类条目（本次跳过 %d 个%s），不代表判据失效" % (
                len(skipped), "：%s" % "、".join(cause) if cause else "")
        else:
            empty_reason = "全量重审后没有可分类条目"
    payload = {
        "schema": SCHEMA_CLASSIFY,
        "generated_at": _now_iso(),
        "incremental": incremental,
        "since": args.since or None,
        "invalidated": invalidated,
        "empty_reason": empty_reason,
        "box_filter": wanted,
        "unfiltered": unfiltered,
        "source": source_path,
        "boxes": shaped,
        "undecided": undecided if wanted in ("all", "B") else [],
        "scope_files": scope_files,
        "skipped": skipped,
    }
    code = 1 if (args.strict and totals["A"]) else 0
    return payload, code


def _summary_line(payload) -> str:
    skipped = payload.get("skipped") or []
    equivalent = sum(1 for item in skipped if item.get("reason") == "normalize-only")
    unreadable = sum(1 for item in skipped if item.get("reason") == "unreadable")
    readable = len(payload.get("scope_files") or []) - unreadable
    return "本次实审 %d 个 / 跳过 %d 个（其中归一后等价 %d 个）%s" % (
        readable, len(skipped) - unreadable - equivalent, equivalent,
        "；读不出 %d 个按重审处理" % unreadable if unreadable else "")


def _render(payload, args):
    lines = [_summary_line(payload)]
    if payload.get("invalidated"):
        lines.append("台账失效：%s（本次按全量）" % "、".join(payload["invalidated"]))
    if payload.get("degraded"):
        lines.append("git 不可用：退回按内容比对，degraded 时不计命中率")
    if "files" in payload:
        totals = payload["totals"]
        lines.append("底账 %d 个文件 / %d KB；本次扫过 %d 字节，跳过 %d 字节" % (
            totals["files"], totals["kb"], payload["scanned_bytes"], payload["skipped_bytes"]))
    if "boxes" in payload:
        for key in ("A", "B", "C"):
            lines.append("%s 箱 %d 条" % (key, payload["boxes"][key]["count"]))
        lines.append("未定 %d 条" % len(payload.get("undecided") or []))
        if payload.get("box_filter") not in (None, "all"):
            scope = payload.get("unfiltered") or {}
            lines.append("显示范围 --box %s（全量 A %d / B %d / C %d / 未定 %d）" % (
                payload["box_filter"], scope.get("A", 0), scope.get("B", 0),
                scope.get("C", 0), scope.get("undecided", 0)))
        if payload.get("empty_reason"):
            lines.append("空集：%s" % payload["empty_reason"])
    timing = payload.get("timing") or {}
    if timing and args.timing:
        lines.append("耗时：git %dms / 哈希 %dms / 解析 %dms / 合计 %dms" % (
            timing["git_ms"], timing["hash_ms"], timing["parse_ms"], timing["total_ms"]))
    return "\n".join(lines)


def _add_common(parser, suppress=False):
    """公共选项两侧都挂：写子命令前后都能用，子命令侧用 SUPPRESS 不覆盖前值。"""
    quiet = argparse.SUPPRESS
    parser.add_argument("--root", default=quiet if suppress else None, help="仓根，缺省从脚本位置向上找 registry.json")
    parser.add_argument("--scope", choices=("install", "all"), default=quiet if suppress else "install")
    parser.add_argument("--state", default=quiet if suppress else None, help="指纹台账路径；缺省取环境变量目录")
    parser.add_argument("--since", default=quiet if suppress else None, help="兜底刷新：7d 或 YYYY-MM-DD")
    parser.add_argument("--json", action="store_true", default=quiet if suppress else False, help="stdout 单对象 JSON，人读摘要走 stderr")
    parser.add_argument("--full", action="store_true", default=quiet if suppress else False, help="忽略台账全量重审")
    parser.add_argument("--timing", action="store_true", default=quiet if suppress else False, help="打印各段耗时")
    parser.add_argument("--changed-only", action="store_true", default=True, help="只审变动的文件（默认即开，显式写出便于审计）")


def _parser():
    parser = argparse.ArgumentParser(description="keep-fit 体检：清点、分类与增量审查")
    _add_common(parser)
    subs = parser.add_subparsers(dest="command", required=True)
    inv = subs.add_parser("inventory", help="出底账")
    _add_common(inv, suppress=True)
    inv.add_argument("--out", default=None, help="清单落盘路径")
    cls = subs.add_parser("classify", help="三箱分类")
    _add_common(cls, suppress=True)
    cls.add_argument("--box", choices=("A", "B", "C", "all"), default="all")
    cls.add_argument("--from", dest="source", default=None, help="复用已有清单")
    cls.add_argument("--strict", action="store_true", help="A 箱非空时退出码 1")
    _ledger().add_subcommands(subs)
    return parser


def main(argv=None):
    parser = _parser()
    args = parser.parse_args(argv)
    if args.full and args.since:
        sys.stderr.write("用法错：--full 与 --since 不能同时给（优先级写死，不猜意图）\n")
        return 2
    if getattr(args, "source", None) and (args.full or args.since):
        sys.stderr.write("用法错：--from 复用清单时不能再给 --full 或 --since（清单已定分类面）\n")
        return 2
    if args.since and _parse_since(args.since) is None:
        sys.stderr.write("用法错：--since 只接 7d 或 YYYY-MM-DD\n")
        return 2
    root = Path(args.root).expanduser().resolve() if args.root else _find_root(
        Path(__file__).resolve().parent
    )
    if args.command in LEDGER_COMMANDS:
        return _ledger().run(root, args.command, args)
    state_file, state_err = _state_path(args.state)
    if state_err:
        sys.stderr.write(state_err + "\n")
        return 2
    args.state = str(state_file)
    handler = _inventory if args.command == "inventory" else _classify
    payload, code = handler(root, args)
    if payload is None:
        return code
    if args.command == "inventory" and args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if args.json:
        sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
        sys.stderr.write(_render(payload, args) + "\n")
    else:
        sys.stdout.write(_render(payload, args) + "\n")
    return code


if __name__ == "__main__":
    sys.exit(main())
