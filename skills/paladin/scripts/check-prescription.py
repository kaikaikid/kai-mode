#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""圣骑士处方 JSON 校验器（G-03 P0）。

用法：
    python check-prescription.py <处方.json> [...]

字段（缺一即红，rc=1）：
    目标 goal ／ 动作 actions ／ 依据 basis ／ 回滚 rollback ／ 禁改 forbidden
    ＋ 团长签字 approved_by（human:<名>）与签字日期 approved（YYYY-MM-DD）

只读校验，不写盘。rc=0 全绿，rc=1 有红。
"""
from __future__ import annotations

import json
import re
import sys

REQUIRED = (
    ("goal", "目标"),
    ("actions", "动作"),
    ("basis", "依据"),
    ("rollback", "回滚"),
    ("forbidden", "禁改"),
    ("approved_by", "团长签字"),
    ("approved", "签字日期"),
)
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _text(value):
    return isinstance(value, str) and value.strip() != ""


def check_prescription(path):
    """返回问题列表；空列表表示处方合法。"""
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError) as exc:
        return [f"读不出处方 JSON：{exc}"]
    if not isinstance(doc, dict):
        return ["处方必须是 JSON 对象"]
    problems = []
    if doc.get("schema") != "kai-mode-prescription/1":
        problems.append("schema 须为 kai-mode-prescription/1")
    for key, label in REQUIRED:
        if key not in doc or doc[key] in (None, "", [], {}):
            problems.append(f"缺字段 {key}（{label}）")
    if "goal" in doc and not _text(doc.get("goal")):
        problems.append("goal（目标）须为非空字符串")
    if "actions" in doc:
        acts = doc.get("actions")
        if not isinstance(acts, list) or not acts:
            problems.append("actions（动作）须为非空数组")
        else:
            for i, item in enumerate(acts):
                if not isinstance(item, dict) or not _text(item.get("target")) or not _text(item.get("action")):
                    problems.append(f"actions[{i}] 须含 target 与 action")
    if "basis" in doc:
        basis = doc.get("basis")
        if not isinstance(basis, list) or not basis or not all(_text(x) for x in basis):
            problems.append("basis（依据）须为非空字符串数组")
    if "rollback" in doc and not _text(doc.get("rollback")):
        problems.append("rollback（回滚）须为非空字符串")
    if "forbidden" in doc:
        forbidden = doc.get("forbidden")
        if not isinstance(forbidden, list) or not forbidden or not all(_text(x) for x in forbidden):
            problems.append("forbidden（禁改）须为非空字符串数组")
    if "approved_by" in doc and not (isinstance(doc.get("approved_by"), str)
                                     and doc["approved_by"].startswith("human:")):
        problems.append("approved_by（团长签字）须形如 human:<名>")
    if "approved" in doc and not (isinstance(doc.get("approved"), str)
                                  and DATE_RE.match(doc["approved"])):
        problems.append("approved（签字日期）须为 YYYY-MM-DD")
    return problems


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    if not args:
        print(__doc__)
        return 2
    bad = 0
    for path in args:
        problems = check_prescription(path)
        if problems:
            bad += 1
            print(f"[FAIL] {path}")
            for item in problems:
                print(f"       - {item}")
        else:
            print(f"[OK  ] {path}：处方字段齐、团长签字在位")
    print(f"--- {len(args) - bad}/{len(args)} 份处方通过")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
