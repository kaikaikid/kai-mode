#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""牧师病历 JSONL（G-03 P0）：每手一行落 run 目录（<run-dir>/medical.jsonl）。

字段（缺一即红）：goal 目标 / action 动作 / basis 依据 / rollback 回滚 / time 时间

用法：
    python record.py append --run-dir <dir> --goal ... --action ... --basis ... --rollback ... [--time ISO]
    python record.py check --run-dir <dir> [--file <path>]

只追加与只读复查；不改历史行。rc=0 全绿，rc=1 有红。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime

FIELDS = (
    ("goal", "目标"),
    ("action", "动作"),
    ("basis", "依据"),
    ("rollback", "回滚"),
    ("time", "时间"),
)
RECORD_NAME = "medical.jsonl"


def record_path(run_dir, file_path=None):
    return file_path or os.path.join(run_dir, RECORD_NAME)


def append_record(path, entry):
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
    with open(path, encoding="utf-8") as f:
        return sum(1 for _ in f)


def check_file(path):
    """整批读回：返回 (行数, 问题列表)。"""
    if not os.path.isfile(path):
        return 0, [f"病历不存在：{path}"]
    problems = []
    count = 0
    with open(path, encoding="utf-8") as f:
        for lineno, raw in enumerate(f, 1):
            line = raw.strip()
            if not line:
                continue
            count += 1
            try:
                doc = json.loads(line)
            except ValueError as exc:
                problems.append(f"第 {lineno} 行不是 JSON：{exc}")
                continue
            if not isinstance(doc, dict):
                problems.append(f"第 {lineno} 行不是对象")
                continue
            for key, label in FIELDS:
                value = doc.get(key)
                if not isinstance(value, str) or not value.strip():
                    problems.append(f"第 {lineno} 行缺字段 {key}（{label}）")
    if count == 0:
        problems.append("病历为空")
    return count, problems


def main(argv=None):
    ap = argparse.ArgumentParser(description="牧师病历 JSONL")
    sub = ap.add_subparsers(dest="cmd", required=True)

    app = sub.add_parser("append", help="追加一手病历")
    app.add_argument("--run-dir", default="", help="run 目录")
    app.add_argument("--file", default="", help="直接指定 JSONL 文件")
    app.add_argument("--goal", required=True)
    app.add_argument("--action", required=True)
    app.add_argument("--basis", required=True)
    app.add_argument("--rollback", required=True)
    app.add_argument("--time", default="", help="ISO 时间，默认当前时间")

    chk = sub.add_parser("check", help="整批读回并校验字段")
    chk.add_argument("--run-dir", default="")
    chk.add_argument("--file", default="")

    args = ap.parse_args(argv)
    if not args.run_dir and not args.file:
        ap.error("需要 --run-dir 或 --file")
    path = record_path(args.run_dir, args.file or None)

    if args.cmd == "append":
        entry = {
            "goal": args.goal.strip(),
            "action": args.action.strip(),
            "basis": args.basis.strip(),
            "rollback": args.rollback.strip(),
            "time": (args.time or datetime.now().astimezone().isoformat(timespec="seconds")).strip(),
        }
        missing = [f"{k}（{label}）" for k, label in FIELDS if not entry[k]]
        if missing:
            print("[FAIL] 病历字段为空：" + "、".join(missing))
            return 1
        lineno = append_record(path, entry)
        print(f"[OK  ] 病历已记：{path}（第 {lineno} 行）")
        return 0

    count, problems = check_file(path)
    if problems:
        print(f"[FAIL] {path}")
        for item in problems:
            print(f"       - {item}")
        return 1
    print(f"[OK  ] {path}：{count} 行，字段齐（目标/动作/依据/回滚/时间）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
