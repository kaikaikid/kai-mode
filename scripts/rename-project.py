#!/usr/bin/env python3
"""项目专名改名批次执行器（ADR-0049 W0 / D9）。

为什么要脚本：改名不是「全仓替换」。仓里旧名分五类，处置方式各不相同——
  1. 派生件（roles/registry/*.json）：不手改，由 export-role-registry.py 重生成；
  2. 历史票号（旧名#2011 之类）：不改，票号是既成事实，重编会让 seed 与旧票对不上账，
     且由 `旧名#数字` 结构自证豁免、不占任何台账；
  3. 历史记录（CHANGELOG、handoff 交接、state 快照、logs 流水、上一版写法对照表、ADR 出处注记）：
     不改——那是当时的读数，改了就篡改历史；作为一类豁免登记在 EXEMPT_RULES 里，不再逐行处理；
  4. 外部库标识（bank-binding）、测试夹具（fixture）、外部项目指向（external-project）：
     本批次**不碰**——库名字面量必须等于真实存在的库名（库没迁先改文本就是断链），
     夹具必须留旧名做样例，外部项目没改名先改仓内文本就是指出不存在的仓；
  5. 其余项目侧绑定值（文案示例，导出件由第 1 类重生成覆盖）：改写。

第 3、4 类不是靠人记的：`EXEMPT_RULES` 是唯一口径，每条都带**明确的路径口径**
（外加可选内容正则），由 `classify()` 机械判定，扫描面外不认。**表外一律算可改类**——
所以豁免不会外溢成「整仓放行」，要新增一类必须在表里加一条带路径的规则。

用法：
    python scripts/rename-project.py [--root R]            # 默认 dry-run，报打算改什么 + 剩余命中分类
    python scripts/rename-project.py --apply               # 真写盘 + 重生成派生件 + 收尾别名表
    python scripts/rename-project.py --apply --force       # 别名表 banks 标 done 后仍要重跑时用
输出：JSON，含每个文件改了几处、票号保留几处、派生件重生成结果，以及 `remaining`
     （整仓剩余旧名按 class 的分布：豁免类各占多少、可改类还剩多少）。
"""
from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ALIASES_REL = "manifests/project-aliases.json"
ALIASES_SCHEMA = "kai-project-aliases/1"
# 派生件：由生成器从源文件算出，手改会被下次重生成覆盖
DERIVED_RE = re.compile(r"^roles/registry/")
# 本次批次不改的 class：字面量必须等于真实存在的库名，库没迁先改文本就是断链。
# 派生件里也有这一类——registry 的 `memory.shared_read` / `pending` / `banks` 是逐字投影
# 自正本 memory-bindings.json，正本不改，派生件重生成也不会变（改了反倒与正本不一致）。
# 2026-12-05 拍板（票 20261205-01）：doc-example 放开可改，只剩 bank-binding 继续 hold；
# 其余 class 的放行范围不变，别在这里顺手扩大。
HOLD_CLASSES = ("bank-binding",)


def is_hold(cls: str) -> bool:
    return any(h in cls for h in HOLD_CLASSES)


# 票号：旧名#数字，历史既成事实
TICKET_RE = re.compile(r"\{legacy\}#(\d+)")

# ── 豁免分类的唯一口径（ADR-0049 D9 / 票 20261205-01）────────────────────────────
# 旧名不是「全仓替换」能清零的：历史记录、测试夹具、外部项目指向、票号本来就是旧名的合法居所。
# 这些类别一条一条写死在这里，成为可机械判定的口径——不再靠人记、也不再逐行改历史文本。
# 每条 = (class, 路径口径（仓内相对路径 glob，None 表示不限路径）, 内容正则, 本批可改, 理由)
# 判定自上而下、首条命中即止；路径与内容都给了就是「与」关系。
# 红线：豁免必须带路径口径，禁止留一条空路径的口子——那等于整仓放行。
#      表外一律归 doc-example（可改类），要新增豁免必须在表里加一条带路径的规则。
EXEMPT_RULES = (
    ("bank-binding",
     ("manifests/project-aliases.json", "engine/memory/hindsight/**",
      "scripts/rename-project.py", "roles/memory-bindings.json"),
     None, False,
     "外部库标识：字面量必须等于真实存在的库名，库没迁先改文本就是断链"),
    ("history-doc",
     ("CHANGELOG*", "handoff/**", "state/**", "logs/**", "docs/adr/**", "docs/design/**",
      "docs/adr-reconcile-*.md", ".coding/**", "kai-mode-structure-flow.html"),
     None, False,
     "历史记录与实测注记（变更日志、交接、状态快照、流水、上版对照表、ADR 出处注记）："
     "改了就篡改历史读数，允许留存原字面量"),
    ("fixture",
     ("scripts/tests/test_decoupling_gate.py", "scripts/tests/test_rename_project.py",
      "**/fixtures/**"),
     None, False,
     "测试夹具：解耦门与改名器自身的用例必须留旧名做样例（其余测试文件不豁免——"
     "它们的旧名多是实测注记，属可改类）"),
    ("external-project",
     ("adapters/openbot/**", "studio/**", "scripts/map-write.py", "docs/projects-index.md"),
     None, False,
     "引用外部现存活名：这 17 行整份写的是对侧在用的项目仓与其技术栈事实（openbot 人物正本与路由、"
     "astryx 进场判据、map-write 用法示例里的真实登记、projects-index 的 workspaces 表条目）。"
     "2026-12-05 只读实证：map.json 的 region `kai-vass-control` 指向 D:\\kaikaikid\\workspaces 下同名目录，"
     "该目录实存且为 git 仓、HEAD=refs/heads/dev、remote 指向 GitHub 同名仓，对侧 "
     "`.ai/kai-mode.project.json` 亦称同名；对侧未改名，仓内文本先改即指错仓、推错分支"),
)
ALTERABLE_CLASS = "doc-example"
TICKET_CLASS = "ticket-prefix"
EXEMPT_CLASSES = tuple(r[0] for r in EXEMPT_RULES) + (TICKET_CLASS,)

# 审计扫描面：整仓过一遍，排除库、临时目录与构建产物
SCAN_SKIP_DIRS = {".git", ".worktrees", ".claude", "__pycache__", ".pytest_cache", ".tmp",
                  "node_modules", ".venv", "venv", "dist", "build", ".mypy_cache"}
SCAN_EXT = (".md", ".py", ".json", ".html", ".bat", ".tsv", ".txt",
            ".yaml", ".yml", ".toml", ".cfg", ".ini")


def _ci(needle: str, hay: str) -> bool:
    """大小写不敏感的包含判断：与 chk_decoupling 同一口径（旧名不分大小写都算命中）。"""
    return needle.lower() in hay.lower()


def _strip_tickets(line: str, legacy: list[str]) -> str:
    """抠掉 `旧名#数字` 形式的票号，剩下的才算正文命中。"""
    out = line
    for old in legacy:
        out = re.sub(re.escape(old) + r"#\d+", "", out, flags=re.IGNORECASE)
    return out


def classify(rel: str, line: str, legacy: list[str]) -> str:
    """给一处旧名命中定类：返回 EXEMPT_RULES 里的 class、TICKET_CLASS 或 ALTERABLE_CLASS。"""
    if not any(_ci(old, _strip_tickets(line, legacy)) for old in legacy):
        return TICKET_CLASS  # 只剩票号：结构自证，不占豁免台账
    low = rel.lower()
    for cls, globs, rx, _alterable, _why in EXEMPT_RULES:
        if globs and not any(fnmatch.fnmatch(low, g.lower()) for g in globs):
            continue
        if rx is not None and not rx.search(line):
            continue
        return cls
    return ALTERABLE_CLASS


def audit_tree(root: Path, legacy: list[str]) -> dict:
    """整仓过一遍旧名，按 class 报账（只读，不改任何文件）。"""
    slots: dict[str, dict] = {}
    total_lines, all_files = 0, set()
    for base, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SCAN_SKIP_DIRS]
        for fn in sorted(files):
            if not fn.lower().endswith(SCAN_EXT):
                continue
            p = Path(base) / fn
            try:
                rel = p.relative_to(root).as_posix()
            except ValueError:
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            for i, line in enumerate(text.splitlines(), 1):
                if not any(_ci(old, line) for old in legacy):
                    continue
                cls = classify(rel, line, legacy)
                total_lines += 1
                all_files.add(rel)
                slot = slots.setdefault(cls, {"lines": 0, "files": {}})
                slot["lines"] += 1
                slot["files"][rel] = slot["files"].get(rel, 0) + 1
    by_class = {}
    for cls, slot in sorted(slots.items(), key=lambda kv: (-kv[1]["lines"], kv[0])):
        files = slot["files"]
        by_class[cls] = {
            "lines": slot["lines"], "files": len(files),
            "alterable": cls not in EXEMPT_CLASSES,
            "samples": [f"{r}（{n} 行）" for r, n in sorted(files.items(), key=lambda kv: -kv[1])[:8]],
        }
    return {"total_lines": total_lines, "total_files": len(all_files),
            "exempt_classes": list(EXEMPT_CLASSES), "by_class": by_class,
            "actionable_lines": sum(v["lines"] for k, v in by_class.items()
                                    if k not in EXEMPT_CLASSES)}


def load_aliases(root: Path) -> tuple[dict, dict, list[str], str]:
    path = root / ALIASES_REL
    if not path.is_file():
        raise SystemExit(f"别名表缺失：{ALIASES_REL}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("schema") != ALIASES_SCHEMA:
        raise SystemExit(f"别名表 schema 不是 {ALIASES_SCHEMA}：{data.get('schema')!r}")
    canonical = data.get("canonical") or ""
    if not canonical:
        raise SystemExit("别名表缺 canonical")
    projects = data.get("projects") or []
    entry = next((p for p in projects if p.get("canonical") == canonical), None)
    if entry is None:
        raise SystemExit(f"projects 里没有 canonical={canonical} 的条目")
    legacy = [x for x in (entry.get("legacy") or []) if x and x != canonical]
    if not legacy:
        raise SystemExit("legacy 为空，没什么可改")
    legacy.sort(key=len, reverse=True)
    return data, entry, legacy, canonical


def targets(entry: dict) -> list[dict]:
    """要动的文件：data_face 里非派生件。派生件靠重生成，不手改。"""
    out = []
    for face in entry.get("data_face") or []:
        rel = face.get("file") or ""
        if not rel:
            continue
        out.append({"file": rel, "class": face.get("class", ""),
                    "derived": bool(DERIVED_RE.match(rel)),
                    "registered_count": face.get("count")})
    return out


def scan_text(text: str, legacy: list[str], canonical: str) -> tuple[str, int, int, int]:
    """替换旧名为新名，票号原样保留。

    返回 (新文本, 改动的出现次数, 保留的票号数, 命中行数)。
    口径提醒：data_face 的 count 按「命中行数」登记（与 chk_decoupling 一致），
    本函数另报出现次数——一行里出现两次（如 `"旧名": "…旧名…"`）时两者不等，属正常。
    """
    tickets = 0
    lines = 0
    for line in text.splitlines(keepends=True):
        # 行数只算「去掉票号后仍有旧名」的行，与 data_face 的不含票号口径对齐；
        # 大小写一视同仁（Kai-vass / kai-vass 都算命中），与 chk_decoupling 同口径
        if any(_ci(old, _strip_tickets(line, legacy)) for old in legacy):
            lines += 1
    out = text
    changed = 0
    for old in legacy:
        # 先把票号占位保护起来，避免被当作普通旧名改写（票号不分大小写都保护）
        guarded = re.escape(old) + r"#(\d+)"
        held: list[str] = []

        def _grab(m: re.Match) -> str:
            held.append(m.group(0))
            return f"\x00TK{len(held)}\x00"

        out = re.sub(guarded, _grab, out, flags=re.IGNORECASE)
        tickets += len(held)
        changed += len(re.findall(re.escape(old), out, flags=re.IGNORECASE))
        out = re.sub(re.escape(old), lambda _m: canonical, out, flags=re.IGNORECASE)
        for i, tok in enumerate(held, 1):
            out = out.replace(f"\x00TK{i}\x00", tok)
    return out, changed, tickets, lines


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=str(Path(__file__).resolve().parents[1]))
    ap.add_argument("--apply", action="store_true", help="真写盘（默认只 dry-run 报账）")
    ap.add_argument("--force", action="store_true", help="banks 已标 done 仍要重跑")
    a = ap.parse_args(argv)

    root = Path(a.root).resolve()
    data, entry, legacy, canonical = load_aliases(root)

    banks = entry.get("banks") or {}
    pending = [k for k, v in banks.items() if isinstance(v, dict) and v.get("state") != "done"]
    if a.apply and not pending and not a.force:
        print(json.dumps({"ok": False,
                          "problems": ["别名表 banks 已全部 done，改名批次看起来执行过了；确需重跑加 --force"]},
                         ensure_ascii=False))
        return 1

    report = {"mode": "apply" if a.apply else "dry-run", "canonical": canonical,
              "legacy": legacy, "files": [], "problems": []}
    plan: list[tuple[Path, str]] = []

    for t in targets(entry):
        rel = t["file"]
        path = root / rel
        if not path.is_file():
            report["problems"].append(f"{rel}：登记在 data_face 但文件不存在")
            continue
        text = path.read_text(encoding="utf-8")
        new_text, changed, tickets, lines = scan_text(text, legacy, canonical)
        item = {"file": rel, "class": t["class"], "derived": t["derived"],
                "hits_occurrences": changed, "hits_lines": lines,
                "tickets_kept": tickets,
                "registered_count": t["registered_count"]}
        if t["registered_count"] is not None and lines != t["registered_count"]:
            item["note"] = (f"登记行数 {t['registered_count']} 与实际命中行数 {lines} 不符——"
                            f"要么登记过期，要么文件被手工改过")
        if is_hold(t["class"]):
            # 只剩外部库标识：字面量必须等于真实存在的库名，改文本会断链。
            # 这类条目的 data_face 登记也不清空，等库侧处置同批一起收。
            item["action"] = "hold:库侧标识，须与 Hindsight 库侧处置同批，本次不改"
        elif t["derived"]:
            item["action"] = "skip:派生件，交给 export-role-registry.py 重生成"
        elif changed == 0:
            item["action"] = "noop:已无旧名"
        else:
            item["action"] = "rewrite"
            plan.append((path, new_text))
        report["files"].append(item)

    # 派生件里的旧名只是源文件的投影：源改完后重生成即可，这里只报数不改（已在 data_face 内，不重复扫）

    # 整仓审计：剩余旧名逐处定类。豁免类（历史记录／夹具／外部指向／库标识／票号）是这类
    # 字面量的合法居所，不算欠账；只有可改类（doc-example）才计入 actionable_lines。
    rem = audit_tree(root, legacy)
    report["remaining"] = rem
    tally = "、".join(f"{k}:{v['lines']} 行/{v['files']} 份" for k, v in rem["by_class"].items())
    exempt_lines = rem["total_lines"] - rem["actionable_lines"]

    if not plan:
        # 全部落在 hold / 派生件上：本仓当前批次没有可改项，结论要说清楚卡在哪
        report["conclusion"] = (
            "本批无可改项：data_face 里的旧名全落在 HOLD 类（库侧标识）与它们的派生投影上，"
            "这批不是改仓内文本能推进的，得等 Hindsight 库侧处置同批做；库侧处理完直接 --apply 跑一遍即可。"
            f"整仓剩余 {rem['total_lines']} 行 / {rem['total_files']} 份文件已按 class 归位（{tally or '无'}）："
            f"其中豁免类 {exempt_lines} 行属合法居所——历史记录、测试夹具、外部项目指向、库标识、票号"
            "各按 EXEMPT_RULES 的路径口径认定，不逐行改；"
            f"可改类（{ALTERABLE_CLASS}）{rem['actionable_lines']} 行才是欠账。"
            "豁免要新增只能往 EXEMPT_RULES 加带路径的规则，不许开口子。")

    if a.apply:
        for path, new_text in plan:
            path.write_text(new_text, encoding="utf-8")
        rc = subprocess.run([sys.executable, str(root / "scripts" / "export-role-registry.py"),
                             "--root", str(root)], capture_output=True, text=True, encoding="utf-8")
        report["regen"] = {"rc": rc.returncode,
                           "out": (rc.stdout or rc.stderr or "").strip().splitlines()[-3:]}
        if rc.returncode != 0:
            report["problems"].append("export-role-registry.py 重生成失败，派生件可能仍是旧名")
        # 收尾别名表：只清掉本批真改过的登记，HOLD 类留着等库迁移同批；
        # banks 表示「库本体」状态，库没迁就不许标 done，只记源侧已改。
        held = [e for e in (entry.get("data_face") or [])
                if is_hold(e.get("class") or "")]
        entry["data_face"] = held
        report["held"] = [{"file": e.get("file"), "class": e.get("class")} for e in held]
        for key, val in banks.items():
            if not isinstance(val, dict):
                continue
            val["state"] = "pending"
            val["source_state"] = "done"
            val["source_done_on"] = "2026-12-04"
            val["blocked_by"] = ("Hindsight 服务未启动：库本体 kai-vass 已有存量事实，"
                                 "库侧改名与存量归位须同一批次；仓内文本与派生件已改完")
            val.pop("done_on", None)
            val.pop("done_note", None)
        (root / ALIASES_REL).write_text(
            json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        report["aliases_updated"] = True

    # 收尾复核交给门禁本身：不在这里另造一套「还剩多少旧名」的判据，
    # 否则脚本口径与 chk_decoupling 口径两套，改天必然对不上。
    if a.apply:
        rc2 = subprocess.run([sys.executable, str(root / "scripts" / "doctor.py"), "--json"],
                             capture_output=True, text=True, encoding="utf-8")
        try:
            doc = json.loads(rc2.stdout)
        except (ValueError, AttributeError):
            doc = None
        if doc:
            gates = {k: v.get("status") for k, v in (doc.get("checks") or {}).items()
                     if k in {"decoupling-gate", "project-aliases", "role-registry", "memory-quality"}}
            report["gates"] = gates
            report["doctor_ok"] = doc.get("ok")
        else:
            report["problems"].append("doctor.py --json 跑不出结果，改名后未复核门禁")

    report["ok"] = not report["problems"]
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
