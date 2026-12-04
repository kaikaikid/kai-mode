#!/usr/bin/env python3
"""项目专名改名批次执行器（ADR-0049 W0 / D9）。

为什么要脚本：改名不是「全仓替换」。仓里旧名分四类，处置方式各不相同——
  1. 源文件里的库名/绑定值（roles/memory-bindings.json）：必须改，改完库要跟着改名；
  2. 说明文字里的举例（roles/memory-bank-policy.md）：必须改，否则正本与真库脱节；
  3. 派生件（roles/registry/*.json）：不手改，由 export-role-registry.py 重生成；
  4. 历史票号（旧名#2011 之类）：不改，票号是既成事实，重编会让 seed 与旧票对不上账。
手改一遍容易漏第 4 类的边界或忘了第 3 类重生成，所以收成一条命令 + 对账输出。

用法：
    python scripts/rename-project.py [--root R]            # 默认 dry-run，只报打算改什么
    python scripts/rename-project.py --apply               # 真写盘 + 重生成派生件 + 收尾别名表
    python scripts/rename-project.py --apply --force       # 别名表 banks 标 done 后仍要重跑时用
输出：JSON，含每个文件改了几处、票号保留几处、派生件重生成结果。
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ALIASES_REL = "manifests/project-aliases.json"
ALIASES_SCHEMA = "kai-project-aliases/1"
# 派生件：由生成器从源文件算出，手改会被下次重生成覆盖
DERIVED_RE = re.compile(r"^roles/registry/")
# 票号：旧名#数字，历史既成事实
TICKET_RE = re.compile(r"\{legacy\}#(\d+)")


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
    out_lines = []
    for line in text.splitlines(keepends=True):
        if any(old in line for old in legacy):
            lines += 1
        out_lines.append(line)
    out = "".join(out_lines)
    changed = 0
    for old in legacy:
        # 先把票号占位保护起来，避免被当作普通旧名改写
        guarded = re.escape(old) + r"#(\d+)"
        held: list[str] = []

        def _grab(m: re.Match) -> str:
            held.append(m.group(0))
            return f"\x00TK{len(held)}\x00"

        out = re.sub(guarded, _grab, out)
        tickets += len(held)
        changed += out.count(old)
        out = out.replace(old, canonical)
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
        if t["derived"]:
            item["action"] = "skip:派生件，交给 export-role-registry.py 重生成"
        elif changed == 0:
            item["action"] = "noop:已无旧名"
        else:
            item["action"] = "rewrite"
            plan.append((path, new_text))
        report["files"].append(item)

    # 派生件里的旧名只是源文件的投影：源改完后重生成即可，这里只报数不改（已在 data_face 内，不重复扫）

    if a.apply:
        for path, new_text in plan:
            path.write_text(new_text, encoding="utf-8")
        rc = subprocess.run([sys.executable, str(root / "scripts" / "export-role-registry.py"),
                             "--root", str(root)], capture_output=True, text=True, encoding="utf-8")
        report["regen"] = {"rc": rc.returncode,
                           "out": (rc.stdout or rc.stderr or "").strip().splitlines()[-3:]}
        if rc.returncode != 0:
            report["problems"].append("export-role-registry.py 重生成失败，派生件可能仍是旧名")
        # 收尾别名表：data_face 清零、banks 标 done
        entry["data_face"] = []
        for key, val in banks.items():
            if isinstance(val, dict):
                val["state"] = "done"
                val.pop("blocked_by", None)
                val["done_on"] = "2026-12-04"
                val["done_note"] = ("批内已改源文件并重生成派生件；票号前缀按既成事实保留，"
                                    "不再计入 data_face。库本体改名须与 Hindsight 迁移同批确认。")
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
