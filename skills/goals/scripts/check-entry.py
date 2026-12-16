#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""委托行格式校验（提交面）。

只管「委托方交上来的那一行写干净没有」，不管仓级语义：
语义与漂移由 scripts/check-goals.py 判，两者不重复。

判据（8 项）：
- entry-cols   每行必须是 6 列 pipe 行
- entry-pure   不得夹带表格以外的正文（背景、证据、小作文）
- entry-id     ID 形如 G-两位数字
- entry-goal   目标列 ≤60 字，且不写换行与做法尾巴
- entry-status 状态四值 now / next / later / dropped
- entry-fields 非 dropped 必填验收；now / next 必填下一步
- entry-adr    ADR 列写 `—` 或四位编号
- entry-hygiene 不写绝对路径、占位词、表情

用法：
  python skills/goals/scripts/check-entry.py --text "| G-07 | ... |"
  python skills/goals/scripts/check-entry.py --file tmp/entry.md [--json]
  python skills/goals/scripts/check-entry.py --canonical --file docs/governance/goals.md
  python skills/goals/scripts/check-entry.py --selftest
退出码：0 全绿，1 有红。
"""

from __future__ import annotations

import argparse
import json
import re
import sys

STATUSES = ("now", "next", "later", "dropped")
COLS = ("ID", "目标", "状态", "验收", "下一步", "ADR")
GOAL_CAP = 60
ABS_PATH_RE = re.compile(r"(?:[A-Za-z]:[\\/]|\\\\|/home/|/Users/|~[\\/])")  # doctor:allow-machine-path
PLACEHOLDER_RE = re.compile(r"\bTODO\b|\bTBD\b|待定|待补|占位")
EMOJI_RE = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
ID_RE = re.compile(r"^G-\d{2}$")
ADR_RE = re.compile(r"^(—|-|\d{4})$")


def parse_rows(text):
    """返回 (rows, junk)：rows 为六列单元格列表，junk 为混进来的非表格正文行。"""
    rows, junk = [], []
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if not line.startswith("|"):
            junk.append(line)
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(set(c) <= set("-: ") for c in cells):  # 分隔行
            continue
        if cells and cells[0] in ("ID", "id"):  # 表头
            continue
        rows.append(cells)
    return rows, junk


def check(text, canonical=False):
    """canonical=True 用于校验正本文件：只挑六列行，容许多余正文与说明表。"""
    bad = []
    rows, junk = parse_rows(text)
    if canonical:
        rows = [c for c in rows if len(c) == 6]
    if junk and not canonical:
        bad.append("entry-pure：夹带 %d 行正文（「%s」），委托只交表格行" % (len(junk), junk[0][:24]))
    if not rows:
        bad.append("entry-cols：没有解析到任何委托行")
        return bad
    seen = set()
    for cells in rows:
        where = cells[0] if cells else "?"
        if len(cells) != 6:
            bad.append("entry-cols：%s 有 %d 列，应为 6 列" % (where, len(cells)))
            continue
        gid, goal, status, ac, nextstep, adr = cells
        if not ID_RE.match(gid):
            bad.append("entry-id：%s 不合 G-两位数字" % gid)
        if gid in seen:
            bad.append("entry-id：%s 在本批里重号" % gid)
        seen.add(gid)
        goal_plain = re.sub(r"[`*_]", "", goal)
        if len(goal_plain) > GOAL_CAP:
            bad.append("entry-goal：%s 目标 %d 字 > %d" % (gid, len(goal_plain), GOAL_CAP))
        if not goal_plain:
            bad.append("entry-goal：%s 目标为空" % gid)
        status_plain = re.sub(r"[`*_]", "", status).strip()
        if status_plain not in STATUSES:
            bad.append("entry-status：%s 状态「%s」不在四值内" % (gid, status))
        status = status_plain
        ac_plain = re.sub(r"[`*_—\-]", "", ac).strip()
        if status != "dropped" and not ac_plain:
            bad.append("entry-fields：%s 缺验收（非 dropped 必填）" % gid)
        nx_plain = re.sub(r"[`*_—\-]", "", nextstep).strip()
        if status in ("now", "next") and not nx_plain:
            bad.append("entry-fields：%s 缺下一步（now/next 必填）" % gid)
        if not ADR_RE.match(adr.strip()):
            bad.append("entry-adr：%s ADR 列「%s」应为 `—` 或四位编号" % (gid, adr))
        blob = " ".join(cells)
        if ABS_PATH_RE.search(blob):
            bad.append("entry-hygiene：%s 写了绝对路径，一律仓内相对路径" % gid)
        if PLACEHOLDER_RE.search(blob):
            bad.append("entry-hygiene：%s 用了占位词（TODO／待定）" % gid)
        if EMOJI_RE.search(blob):
            bad.append("entry-hygiene：%s 带表情符号" % gid)
    return bad


SELFTEST_OK = """| G-07 | 病历落 JSONL，一行一手 | next | 复查脚本可整批读回 | 先定字段 | — |"""
SELFTEST_BAD = [
    """| G-08 | 治好点 | now | 好一些 | 待定 | — |""",
    """顺手把 preflight 也改了""",
    """| G-09 | 病历机读化 | next | 有脚本 | 马上做 | ADR-44 |""",
]


def main() -> int:
    ap = argparse.ArgumentParser(description="委托行格式校验（提交面）")
    ap.add_argument("--text", default=None, help="直接给一段提交行")
    ap.add_argument("--file", default=None, help="从文件读提交行")
    ap.add_argument("--selftest", action="store_true", help="内置正例反例自检")
    ap.add_argument("--canonical", action="store_true", help="按正本文件校验：只挑六列行，容许多余正文")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    a = ap.parse_args()

    if a.selftest:
        cases = [("正例", SELFTEST_OK, False)] + [
            ("反例%d" % (i + 1), t, True) for i, t in enumerate(SELFTEST_BAD)
        ]
        fails = []
        for label, text, want_bad in cases:
            bad = check(text)
            if bool(bad) != want_bad:
                fails.append("%s 预期%s，实得：%s" % (label, "判红" if want_bad else "全绿", bad or "全绿"))
        if fails:
            print("自检不过：" + "；".join(fails))
            return 1
        print("自检 %d 例通过（1 正 3 反）" % len(cases))
        return 0

    text = a.text
    if text is None and a.file:
        with open(a.file, encoding="utf-8") as f:
            text = f.read()
    if text is None:
        print("要给 --text 或 --file，或 --selftest")
        return 1

    bad = check(text, canonical=a.canonical)
    if a.json:
        print(json.dumps({"ok": not bad, "problems": bad}, ensure_ascii=False, indent=1))
    elif bad:
        print("委托行不合格（%d 项）：" % len(bad))
        for b in bad:
            print(" - " + b)
    else:
        print("委托行合格：六列齐、验收与下一步齐、无正文与绝对路径")
    return 0 if not bad else 1


if __name__ == "__main__":
    sys.exit(main())
