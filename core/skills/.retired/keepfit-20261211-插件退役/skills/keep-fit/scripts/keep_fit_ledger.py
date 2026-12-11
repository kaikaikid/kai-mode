#!/usr/bin/env python3
"""keep-fit 的账本、B 箱对账、基线冻结与收口执行（check／baseline／apply／report）。

格式正本见 ../references/ledger-format.md；白名单见 ../references/whitelist.md；
三箱判据见 ../references/rulebook.md。写盘顺序固定：先账本、后正文。
账本读不出即中止（rc=3），绝不朝「假装写成功」的方向失败。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime
from pathlib import Path

SCHEMA_CHECK = "kai-mode-keep-fit-check/1"
SCHEMA_BASELINE = "kai-mode-keep-fit-baseline/1"
SCHEMA_REPORT = "kai-mode-keep-fit-report/1"
LEDGER_ENV = "KAI_AGENT_DATA_ROOT"
LEDGER_REL = "kai-mode/keep-fit.log"
LEDGER_MAX_BYTES = 512 * 1024
LEDGER_MAX_LINES = 2000
NOTE_MAX_CHARS = 96
VALID_SYMBOLS = ("~", "=", ">", "?", "!")
SYMBOL_TAGS = {
    "~": ("box:",),
    "=": ("check:", "rulebook:"),
    ">": ("signoff:", "ptr:"),
    "?": ("why:",),
    "!": ("rule:",),
}
LEDGER_COMMANDS = ("check", "baseline", "apply", "report")
BASELINE_REL = "manifests/keep-fit-baseline.json"
REFERENCES_REL = "keepfit/skills/keep-fit/references"
# keep-fit 插件 2026-12-11 退役，判据正本归档进 .retired；check 仍要按归档件读，
# 否则族名一个也读不到，B 箱会全数被判「未兜住」。与 doctor _keep_fit_module 同口径双路径。
RETIRED_REFERENCES_REL = ("core/skills/.retired/keepfit-20261211-插件退役"
                          "/skills/keep-fit/references")
RULEBOOK_REL = REFERENCES_REL + "/rulebook.md"
WHITELIST_REL = REFERENCES_REL + "/whitelist.md"
DOCTOR_INIT_REL = "scripts/doctorlib/__init__.py"
C_POINTERS = {
    "C1": "docs/method-pointers.md",
    "C2": "VERSION",
    "C3": "docs/engineering-standard.md:112",
}
POINTER_TMPL = "> 规则正本：%s"
NEGATION_WORDS = ("密钥", "令牌", "口令", "权限", "审计", "secret", "token", "credential")
REDLINE_FILES = ("AGENTS.md",)
GOVERNANCE_FILES = ("docs/engineering-standard.md", "docs/skill-layout.md", "docs/jobs.md")
DECISION_DIRS = ("docs/adr/", "docs/decisions/")

RC_OK, RC_FINDINGS, RC_USAGE, RC_LEDGER, RC_SIGNOFF = 0, 1, 2, 3, 4


class KeepFitLedgerError(RuntimeError):
    """账本读不出或不合法：调用方必须中止，不许静默继续。"""


def _today() -> str:
    return datetime.now().strftime("%Y-%m-%d")


def _now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def load_audit(root: Path):
    """按路径加载同目录的 keep_fit_audit.py：判据只有一份实现，这里只 import 不复制。"""
    import importlib.util

    script = Path(__file__).resolve().with_name("keep_fit_audit.py")
    spec = importlib.util.spec_from_file_location("keep_fit_audit_for_ledger", script)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def ledger_path() -> Path:
    base = os.environ.get(LEDGER_ENV)
    if not base:
        raise KeepFitLedgerError(
            "环境变量 %s 未设置：账本要落在跨项目数据根，先设它再跑"
            "（例：set %s=<数据根目录>）" % (LEDGER_ENV, LEDGER_ENV)
        )
    return Path(base).expanduser().resolve() / LEDGER_REL


def _parse_row(line: str):
    parts = [part.strip() for part in line.split("|")]
    if len(parts) != 4:
        return None
    date, sym, target, note = parts
    return {"date": date, "sym": sym, "target": target, "note": note, "raw": line}


def _row_key(row) -> tuple:
    return (row["date"], row["sym"], row["target"], row["note"])


def cap_note(note: str) -> str:
    body = " ".join((note or "").split())
    return body[:NOTE_MAX_CHARS]


def _missing_tags(row) -> list:
    tags = SYMBOL_TAGS.get(row["sym"])
    if not tags:
        return ["sym:%s" % row["sym"]]
    return [tag for tag in tags if tag not in row["note"]]


def validate_row(row):
    """符号封闭、必带标签齐全；`>` 行缺 signoff/ptr 一律拒写（ledger-format.md 一）。"""
    if row["sym"] not in VALID_SYMBOLS:
        return "符号不在封闭表里：%r（只收 %s）" % (row["sym"], " ".join(VALID_SYMBOLS))
    if not row["target"]:
        return "target 为空（应为 <相对路径>:<行号> 或 rule:<指纹>）"
    missing = _missing_tags(row)
    if missing:
        return "note 缺必带标签：%s（目标行：%s）" % ("、".join(missing), row["target"])
    return None


def _read_rows(path: Path) -> list:
    if not path.exists():
        return []
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise KeepFitLedgerError("账本读不出来：%s（%r）" % (path, exc))
    rows = []
    for raw_line in text.splitlines():
        if not raw_line.strip():
            continue
        row = _parse_row(raw_line)
        if row is None:
            raise KeepFitLedgerError("账本有坏行（应为四段）：%r" % raw_line[:120])
        rows.append(row)
    return rows


def _rotated_path(path: Path) -> Path:
    stamp = datetime.now().strftime("%Y%m")
    candidate = path.with_name("keep-fit-%s.log" % stamp)
    index = 2
    while candidate.exists():
        candidate = path.with_name("keep-fit-%s-%02d.log" % (stamp, index))
        index += 1
    return candidate


def _needs_rotation(path: Path, extra_bytes: int, extra_lines: int) -> bool:
    if not path.exists():
        return False
    size = path.stat().st_size
    try:
        lines = len(path.read_text(encoding="utf-8").splitlines())
    except (OSError, UnicodeDecodeError) as exc:
        raise KeepFitLedgerError("账本读不出来：%s（%r）" % (path, exc))
    return (size + extra_bytes > LEDGER_MAX_BYTES) or (lines + extra_lines > LEDGER_MAX_LINES)


def append_rows(path: Path, rows: list) -> list:
    """append-only 追加：同一 (date, sym, target, note) 只留先出现的一条。"""
    for row in rows:
        problem = validate_row(row)
        if problem:
            raise KeepFitLedgerError(problem)
    known = {_row_key(row) for row in _read_rows(path)}
    fresh = []
    for row in rows:
        key = _row_key(row)
        if key in known:
            continue
        known.add(key)
        fresh.append(row)
    if not fresh:
        return []
    body = "".join("%s | %s | %s | %s\n" % (row["date"], row["sym"], row["target"], row["note"])
                   for row in fresh)
    payload = body.encode("utf-8")
    if _needs_rotation(path, len(payload), len(fresh)):
        path.rename(_rotated_path(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
    try:
        os.write(handle, payload)
    finally:
        os.close(handle)
    return fresh


def _scan_position(text: str, line_no: int):
    """返回 (frontmatter 内?, 围栏代码块内?)：W6 的位置判据。"""
    in_front, in_fence = False, False
    for index, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if index == 1 and stripped == "---":
            in_front = True
        elif in_front and stripped == "---":
            in_front = False
        elif not in_front and stripped.startswith("```"):
            in_fence = not in_fence
        if index == line_no:
            return in_front, in_fence
    return in_front, in_fence


def _whitelist_rule_hit(rel: str) -> tuple | None:
    if rel in REDLINE_FILES:
        return ("W1", "红线章节：删一条即失守")
    if rel in GOVERNANCE_FILES:
        return ("W2", "门禁治理章节：删了等于给自己松绑")
    if rel in (RULEBOOK_REL, WHITELIST_REL) or rel.endswith("/references/ledger-format.md"):
        return ("W3", "判据正本及其派生件")
    if rel.startswith(DECISION_DIRS):
        return ("W8", "裁决记录的决策段")
    return None


def _whitelist_line_hit(line_text: str, in_front: bool, in_fence: bool) -> tuple | None:
    if in_front or in_fence:
        return ("W6", "frontmatter／围栏代码块内的行")
    if "`" in line_text and ("/" in line_text or "--" in line_text):
        return ("W6", "行内含可执行命令")
    if "signoff:" in line_text:
        return ("W7", "已有签字标记的历史行")
    for word in NEGATION_WORDS:
        if word in line_text.lower():
            return ("W4", "含凭据类词（%s）" % word)
    return None


def whitelist_hit(root: Path, rel: str, line_no: int, line_text: str, ptr: str):
    """按「位置 → 内容 → 历史」的顺序判；任一条命中即拒绝。"""
    by_rule = _whitelist_rule_hit(rel)
    if by_rule:
        return by_rule
    path = root / rel
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ("W3", "目标读不出来，按命中处理")
    in_front, in_fence = _scan_position(text, line_no)
    by_line = _whitelist_line_hit(line_text, in_front, in_fence)
    if by_line:
        return by_line
    if not ptr:
        return ("W5", "含强制词但给不出指针")
    return None


def doctor_slugs(root: Path) -> list:
    path = root / DOCTOR_INIT_REL
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    slugs = []
    for line in text.splitlines():
        body = line.strip()
        if not body.startswith('("'):
            continue
        slug = body[2:].split('"')[0]
        if slug and slug not in slugs:
            slugs.append(slug)
    return slugs


def _references_path(root: Path, name: str) -> Path:
    """判据正本按双路径找：插件在位走原路径，退役后读 .retired 归档件。

    两处都没有就回原路径 —— 读不到由调用方当缺件处理，不在这里吞成空表。
    """
    for base in (REFERENCES_REL, RETIRED_REFERENCES_REL):
        path = root / base / name
        if path.is_file():
            return path
    return root / REFERENCES_REL / name


def rulebook_families(root: Path) -> list:
    path = _references_path(root, "rulebook.md")
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    families = []
    for line in text.splitlines():
        body = line.strip()
        # 两种写法都认：表格行 `| `family` |`，列表行 `- `family`: ...`／`- family: ...`
        match = (re.match(r"^\|\s*`([a-z0-9-]+)`", body)
                 or re.match(r"^[-*]\s*`?([a-z0-9-]+)`?\s*[:：]", body))
        if match and match.group(1) not in families:
            families.append(match.group(1))
    return families


def _audit_rules(root: Path):
    mod = load_audit(root)
    scope = mod._scope_paths(root, "install")
    files, blobs = mod._collect(root, scope)
    rules = mod._rules_for(root, files, blobs)
    return mod, files, mod._mark_duplicates(rules)


SUB_FAMILIES = {
    "A1": "dup-fingerprint",
    "A2": "procedural-prose",
    "A3": "slop-wordlist",
    "A4": "slop-shortline",
    "B": "must-with-object",
    "C1": "method-name",
    "C2": "version-literal",
    "C3": "threshold-literal",
    # 只含强制词、给不出可测对象的行：出路②「登记 rulebook 人工评审」的落点。
    # 归族不等于放过——check 会把这批单列进 oath 清单，报告第四节之二必须露脸，
    # 由 rulebook 定的季度复评去追，不许静默沉底。
    "undecided": "oath-line",
}

# 只能靠人工评审兜的族：进 covered 计数，但必须在报告里单列待复评
OATH_FAMILIES = {"oath-line"}


def _family_of(rule) -> str:
    """箱内细分档 → 规则族名。族名以 rulebook 为准，判据只有一份。"""
    return SUB_FAMILIES.get(rule.get("sub") or "", "")


def _covered_by(text: str, slugs: list, families: list, family: str = "") -> str:
    # ① 正文自己点名了门禁 slug 或族名：该行自带去向，最硬
    for slug in slugs:
        if slug and slug in text:
            return "check:%s" % slug
    for item in families:
        if item and item in text:
            return "rulebook:%s" % item
    # ② 分类器已给出细分档，且该族在 rulebook 登记过（族级登记＝兜住，不必逐行抄族名）
    if family and family in families:
        return "rulebook:%s" % family
    return ""


def _check(root: Path, args):
    rules_mod, files, rules = _audit_rules(root)
    slugs = doctor_slugs(root)
    families = rulebook_families(root)
    box_b = [rule for rule in rules if rule["candidate"] == "B"]
    covered, uncovered, oath = [], [], []
    for rule in box_b:
        tag = _covered_by(rule["text"], slugs, families, _family_of(rule))
        item = {"target": "%s:%d" % (rule["path"], rule["line"]), "text": rule["text"][:120]}
        if tag:
            covered.append(dict(item, tag=tag))
            if tag.split(":", 1)[-1] in OATH_FAMILIES:
                oath.append(dict(item, tag=tag))
        else:
            uncovered.append(item)
    payload = {
        "schema": SCHEMA_CHECK,
        "generated_at": _now_iso(),
        "files": len(files),
        "b_total": len(box_b),
        "covered": covered,
        "uncovered": uncovered,
        "oath": oath,
        "known_slugs": len(slugs),
        "known_families": len(families),
        "advice": "未兜住的 B 箱二选一：升 doctor 检查（过 §112 三条准入）或写进 rulebook.md 标人工评审",
    }
    code = RC_FINDINGS if (args.strict and uncovered) else RC_OK
    return payload, code


def _file_sha(path: Path) -> str:
    try:
        return "sha:" + hashlib.sha256(path.read_bytes()).hexdigest()[:12]
    except OSError:
        return ""


def baseline_payload(root: Path) -> dict:
    mod, files, rules = _audit_rules(root)
    seen = {}
    for rule in rules:
        item = seen.setdefault(rule["fingerprint"], {"count": 0, "first": rule})
        item["count"] += 1
    allow = {}
    for fingerprint, item in seen.items():
        if item["count"] < 2:
            continue
        first = item["first"]
        allow[fingerprint] = {
            "path": first["path"],
            "line": first["line"],
            "count": item["count"],
        }
    try:
        tool_fp = mod._tool_fingerprint(root)
    except Exception:  # 指纹取不到不影响冻结，只留空让下次提示重新冻结
        tool_fp = ""
    return {
        "schema": SCHEMA_BASELINE,
        "frozen_at": _now_iso(),
        "scope": "install",
        "rulebook_version": _file_sha(_references_path(root, "rulebook.md")),
        "tool_fingerprint": tool_fp,
        "totals": {
            "files": len(files),
            "rules": len(rules),
            "unique_fingerprints": len(seen),
            "dup_fingerprints": len(allow),
            "dup_occurrences": sum(item["count"] for item in seen.values() if item["count"] >= 2),
        },
        "allow": allow,
    }


def _baseline(root: Path, args):
    payload = baseline_payload(root)
    if args.write:
        path = root / BASELINE_REL
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        tmp.replace(path)
    payload["written"] = bool(args.write)
    return payload, RC_OK


def _split_target(target: str):
    rel, _, line = target.rpartition(":")
    return (rel, int(line)) if rel and line.isdigit() else (None, None)


def _find_rule(rules: list, rel: str, line_no: int):
    for rule in rules:
        if rule["path"] == rel and rule["line"] == line_no:
            return rule
    return None


def _apply(root: Path, args):
    if not args.signoff:
        return {"schema": "kai-mode-keep-fit-apply/1", "written": False,
                "error": "缺 --signoff：签字不批量化，一次一个 target，签字人写成 human:<id>"}, RC_SIGNOFF
    rel, line_no = _split_target(args.target)
    if not rel:
        return {"schema": "kai-mode-keep-fit-apply/1", "written": False,
                "error": "target 形态不对：应为 <相对路径>:<行号>"}, RC_USAGE
    _rules_mod, _files, rules = _audit_rules(root)
    rule = _find_rule(rules, rel, line_no)
    if rule is None:
        return {"schema": "kai-mode-keep-fit-apply/1", "written": False,
                "error": "该位置不在三箱候选里：%s（只收 A/C 箱候选，改指针先跑 classify）" % args.target}, RC_USAGE
    if rule["candidate"] not in ("A", "C"):
        why = "规则不是散文：升 doctor 检查或登记 rulebook.md" if rule["candidate"] == "B" else "判据没落到箱里，先补 rulebook"
        return {"schema": "kai-mode-keep-fit-apply/1", "written": False,
                "error": "该位置属 %s 箱（%s），apply 只收 A/C 箱候选" % (rule["candidate"], why)}, RC_USAGE
    ptr = args.ptr or C_POINTERS.get(rule["sub"], "")
    if not ptr:
        return {"schema": "kai-mode-keep-fit-apply/1", "written": False,
                "error": "A 箱收口要显式 --ptr <正本相对路径>:<行号>：正本在哪由人定，工具不替人挑"}, RC_USAGE
    hit = whitelist_hit(root, rel, line_no, rule["text"], ptr)
    payload = {
        "schema": "kai-mode-keep-fit-apply/1",
        "generated_at": _now_iso(),
        "target": args.target,
        "box": rule["sub"],
        "signoff": args.signoff,
        "ptr": ptr,
        "old": rule["text"],
        "new": POINTER_TMPL % ptr if ptr else "",
        "written": False,
    }
    try:
        path = ledger_path()
    except KeepFitLedgerError as exc:
        return dict(payload, error=str(exc)), RC_LEDGER
    if hit:
        rule_id, reason = hit
        row = {"date": _today(), "sym": "!", "target": args.target,
               "note": cap_note("rule:%s %s" % (rule_id, reason))}
        try:
            append_rows(path, [row])
        except KeepFitLedgerError as exc:
            return dict(payload, error=str(exc), blocked_by=rule_id), RC_LEDGER
        return dict(payload, error="白名单命中 %s：%s（没有强制开关）" % (rule_id, reason),
                    blocked_by=rule_id), RC_SIGNOFF
    row = {"date": _today(), "sym": ">", "target": args.target,
           "note": cap_note("signoff:%s ptr:%s" % (args.signoff, ptr))}
    if not args.write:
        payload["ledger_ready"] = row
        payload["advice"] = "dry-run：账本与正文都没动；确认后加 --write"
        return payload, RC_OK
    try:
        append_rows(path, [row])
    except KeepFitLedgerError as exc:
        return dict(payload, error=str(exc)), RC_LEDGER
    try:
        _write_pointer(root, rel, line_no, ptr)
    except OSError as exc:
        return dict(payload, error="账本已记 %s，正文写盘失败：%r（重跑 apply 幂等）"
                    % (args.target, exc)), RC_FINDINGS
    return dict(payload, written=True, ledger=row), RC_OK


def _write_pointer(root: Path, rel: str, line_no: int, ptr: str) -> None:
    path = root / rel
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)
    if not 1 <= line_no <= len(lines):
        raise OSError("行号越界：%s" % line_no)
    ending = "\n" if lines[line_no - 1].endswith("\n") else ""
    lines[line_no - 1] = POINTER_TMPL % ptr + ending
    path.write_text("".join(lines), encoding="utf-8", newline="\n")


def _ledger_summary(path: Path) -> dict:
    try:
        rows = _read_rows(path)
    except KeepFitLedgerError:
        return {"readable": False, "counts": {}, "rows": 0}
    counts = {}
    for row in rows:
        counts[row["sym"]] = counts.get(row["sym"], 0) + 1
    return {"readable": True, "counts": counts, "rows": len(rows)}


def _report(root: Path, args):
    mod, files, rules = _audit_rules(root)
    payload_check, _code = _check(root, argparse.Namespace(strict=False))
    boxes = {"A": 0, "B": 0, "C": 0, "undecided": 0}
    fine = {}
    for rule in rules:
        sub = rule["sub"]
        key = rule["candidate"] if rule["candidate"] in ("A", "B", "C") else "undecided"
        boxes[key] = boxes.get(key, 0) + 1
        fine[sub] = fine.get(sub, 0) + 1
    try:
        summary = _ledger_summary(ledger_path())
    except KeepFitLedgerError as exc:
        summary = {"readable": False, "error": str(exc), "counts": {}, "rows": 0}
    lines = [
        "# keep-fit 体检报告（%s）" % _today(),
        "",
        "## 一、实审与跳过",
        "",
        "- 安装面文件 %d 件；三箱合计 %d 条规则命中" % (len(files), len(rules)),
        "- 台账口径：见 keep-fit-state.json（增量判定不进出报告）",
        "",
        "## 二、底账",
        "",
        "- 文件 %d 件；指纹去重后 %d 个" % (len(files), len({r["fingerprint"] for r in rules})),
        "",
        "## 三、三箱",
        "",
        "- A 箱 %d 条（A1 %d／A2 %d／A3 %d／A4 %d；只出候选，无写入口）" % (
            boxes["A"], fine.get("A1", 0), fine.get("A2", 0), fine.get("A3", 0), fine.get("A4", 0)),
        "- B 箱 %d 条（已细分 %d／待细分 %d：未兜住的见第四节）" % (
            boxes["B"], fine.get("B", 0), fine.get("undecided", 0)),
        "- C 箱 %d 条（C1 %d／C2 %d／C3 %d：指针与数字）" % (
            boxes["C"], fine.get("C1", 0), fine.get("C2", 0), fine.get("C3", 0)),
        "",
        "## 四、未兜住的 B 箱",
        "",
    ]
    if payload_check["uncovered"]:
        lines.append("共 %d 条，逐条二选一（升门禁或登记 rulebook）：" % len(payload_check["uncovered"]))
        lines.append("")
        for item in payload_check["uncovered"][:20]:
            lines.append("- `%s` %s" % (item["target"], item["text"]))
        if len(payload_check["uncovered"]) > 20:
            lines.append("- 其余 %d 条见 check --json" % (len(payload_check["uncovered"]) - 20))
    else:
        lines.append("无：B 箱全部已有门禁或 rulebook 兜着。")
    lines += ["", "## 四之二、oath-line 人工评审待复评", ""]
    if payload_check.get("oath"):
        lines.append("共 %d 条：只含强制词、给不出可测对象，按 rulebook `oath-line` 族登记人工评审，季度复评。" % len(payload_check["oath"]))
        lines.append("")
        for item in payload_check["oath"][:20]:
            lines.append("- `%s` %s" % (item["target"], item["text"]))
        if len(payload_check["oath"]) > 20:
            lines.append("- 其余 %d 条见 check --json 的 oath 字段" % (len(payload_check["oath"]) - 20))
    else:
        lines.append("无。")
    lines += ["", "## 五、收口行数", ""]
    if summary.get("readable"):
        counts = summary.get("counts", {})
        lines.append("- 账本 %d 行：%s" % (summary["rows"], "／".join(
            "%s %d" % (sym, counts.get(sym, 0)) for sym in VALID_SYMBOLS)))
        lines.append("- 已收口（`>`）%d 行；待决（`?`）%d 行；拦截（`!`）%d 行"
                     % (counts.get(">", 0), counts.get("?", 0), counts.get("!", 0)))
    else:
        lines.append("- 账本读不出：%s" % summary.get("error", "未知原因"))
    body = "\n".join(lines) + "\n"
    payload = {
        "schema": SCHEMA_REPORT,
        "generated_at": _now_iso(),
        "boxes": boxes,
        "fine": fine,
        "files": len(files),
        "rules": len(rules),
        "uncovered": len(payload_check["uncovered"]),
        "oath": len(payload_check.get("oath") or []),
        "ledger": summary,
        "path": "",
    }
    if args.write:
        out = root / "state" / "keep-fit" / ("report-%s.md" % _today())
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(body, encoding="utf-8", newline="\n")
        payload["path"] = out.as_posix()
    payload["markdown"] = body
    return payload, RC_OK


def _add_common(parser):
    parser.add_argument("--root", default=None, help="仓根，缺省按脚本位置向上找 registry.json")
    parser.add_argument("--json", action="store_true", help="stdout 单对象 JSON")


def add_subcommands(subs) -> None:
    """把四个子命令挂到 keep_fit_audit.py 的子命令表上：入口只有一个。"""
    chk = subs.add_parser("check", help="B 箱是否已被门禁兜住")
    _add_common(chk)
    chk.add_argument("--strict", action="store_true", help="有未兜住的就退出码 1")
    base = subs.add_parser("baseline", help="冻结或刷新重复指纹基线")
    _add_common(base)
    base.add_argument("--write", action="store_true", help="真写 manifests/keep-fit-baseline.json")
    app = subs.add_parser("apply", help="收口一个候选（先账本后正文）")
    _add_common(app)
    app.add_argument("--target", required=True, help="<相对路径>:<行号>")
    app.add_argument("--signoff", default="", help="human:<id>")
    app.add_argument("--ptr", default="", help="指向正本的 <相对路径>:<行号>")
    app.add_argument("--write", action="store_true", help="真写盘；缺省 dry-run")
    rep = subs.add_parser("report", help="五段人读报告")
    _add_common(rep)
    rep.add_argument("--write", action="store_true", help="落 state/keep-fit/report-<date>.md")


HANDLERS = {"check": _check, "baseline": _baseline, "apply": _apply, "report": _report}


def run(root: Path, command: str, args) -> int:
    payload, code = HANDLERS[command](root, args)
    if getattr(args, "json", False):
        sys.stdout.write(json.dumps(payload, ensure_ascii=False) + "\n")
    else:
        sys.stdout.write(_human(command, payload) + "\n")
    return code


def _human(command: str, payload: dict) -> str:
    if payload.get("error"):
        return "%s：%s" % (command, payload["error"])
    if command == "check":
        return "B 箱 %d 条：已兜住 %d 条（其中 oath-line 人工评审 %d 条），未兜住 %d 条（%s）" % (
            payload["b_total"], len(payload["covered"]), len(payload.get("oath") or []),
            len(payload["uncovered"]), payload["advice"])
    if command == "baseline":
        totals = payload["totals"]
        return "基线：文件 %d／规则 %d／重复指纹 %d 条%s" % (
            totals["files"], totals["rules"], totals["dup_fingerprints"],
            "（已写盘）" if payload["written"] else "（dry-run，加 --write 才落盘）")
    if command == "apply":
        return "apply %s：%s" % (payload["target"], "已写盘" if payload["written"] else "dry-run 未写")
    return "报告：A %d／B %d／C %d；未兜住 %d 条；oath-line 待复评 %d 条%s" % (
        payload["boxes"]["A"], payload["boxes"]["B"], payload["boxes"]["C"], payload["uncovered"],
        payload.get("oath", 0),
        "；已写 %s" % payload["path"] if payload["path"] else "")



