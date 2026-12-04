#!/usr/bin/env python3
"""项目专名改名批次执行器（ADR-0049 W0 / D9）。

为什么要脚本：改名不是「全仓替换」。仓里旧名分四类，处置方式各不相同——
  1. 派生件（roles/registry/*.json）：不手改，由 export-role-registry.py 重生成；
  2. 历史票号（旧名#2011 之类）：不改，票号是既成事实，重编会让 seed 与旧票对不上账，
     且由 chk_decoupling 按 `旧名#数字` 结构自证豁免、不占 data_face；
  3. 外部库标识（roles/memory-bindings.json 的 banks）与文案示例（roles/memory-bank-policy.md）：
     本批次**不碰**——字面量必须等于真实存在的库名，库没迁就先改文本等于把登记改成断链，
     留在 data_face 里等 Hindsight 迁移同批收；
  4. 其余项目侧绑定值（导出件由第 1 类重生成覆盖）：改写。
手改一遍容易把第 2 类票号编了、或把第 3 类提前改了断链，所以收成一条命令 + 分类报账。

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
# 本次批次不改的 class：字面量必须等于真实存在的库名，库没迁先改文本就是断链。
# 派生件里也有这一类——registry 的 `memory.shared_read` / `pending` / `banks` 是逐字投影
# 自正本 memory-bindings.json，正本不改，派生件重生成也不会变（改了反倒与正本不一致）。
HOLD_CLASSES = ("bank-binding", "doc-example")


def is_hold(cls: str) -> bool:
    return any(h in cls for h in HOLD_CLASSES)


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
        # 行数只算「去掉票号后仍有旧名」的行，与 data_face 的不含票号口径对齐
        probe = line
        for old in legacy:
            probe = re.sub(re.escape(old) + r"#\d+", "", probe)
        if any(old in probe for old in legacy):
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
        if is_hold(t["class"]):
            # 外部库标识与文案示例：字面量必须等于真实存在的库名，库没迁就先改文本 = 断链。
            # 这类条目的 data_face 登记也不清空，等库迁移同批一起收。
            item["action"] = "hold:库侧标识/文案示例，须与 Hindsight 库迁移同批，本次不改"
        elif t["derived"]:
            item["action"] = "skip:派生件，交给 export-role-registry.py 重生成"
        elif changed == 0:
            item["action"] = "noop:已无旧名"
        else:
            item["action"] = "rewrite"
            plan.append((path, new_text))
        report["files"].append(item)

    # 派生件里的旧名只是源文件的投影：源改完后重生成即可，这里只报数不改（已在 data_face 内，不重复扫）

    if not plan:
        # 全部落在 hold / 派生件上：本仓当前批次没有可改项，结论要说清楚卡在哪
        report["conclusion"] = (
            "本批无可改项：全部旧名都在 HOLD 类（外部库标识 / 文案示例）与它们的派生投影上。"
            "这批不是靠改仓内文本能推进的，得等 Hindsight 库迁移同批做；"
            "工具留着，库迁完直接 --apply 跑一遍即可。")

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
