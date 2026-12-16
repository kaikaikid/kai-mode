#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""牧师病历 JSONL（G-03 P0）：每手一行落 run 目录（<run-dir>/medical.jsonl）。

字段（缺一即红）：goal 目标 / action 动作 / basis 依据 / rollback 回滚 / time 时间
另记 prescription（处方路径）与 target（下手路径）：处方缺失即红，
且 target 必须在处方的 actions[].target 里（处方外一字节不碰）。

用法：
    python record.py append --run-dir <dir> --prescription <处方.json> --target <路径> \
        --goal ... --action ... --basis ... --rollback ... [--time ISO]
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
OPTIONAL_FIELDS = (("prescription", "处方"), ("target", "下手路径"))
RECORD_NAME = "medical.jsonl"


def record_path(run_dir, file_path=None):
    return file_path or os.path.join(run_dir, RECORD_NAME)


def append_record(path, entry):
    os.makedirs(os.path.dirname(os.path.abspath(path)) or ".", exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
    with open(path, encoding="utf-8") as f:
        return sum(1 for _ in f)


def load_prescription(path):
    """读处方并返回 (处方对象, 问题列表)。"""
    try:
        with open(path, encoding="utf-8") as f:
            doc = json.load(f)
    except (OSError, ValueError) as exc:
        return None, ["处方读不出：%s" % exc]
    if not isinstance(doc, dict):
        return None, ["处方不是 JSON 对象"]
    return doc, []


def prescription_targets(doc):
    return [str(a.get("target")) for a in (doc.get("actions") or [])
            if isinstance(a, dict) and a.get("target")]


def check_file(path, prescription=None):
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
            for key, label in FIELDS + OPTIONAL_FIELDS:
                value = doc.get(key)
                if not isinstance(value, str) or not value.strip():
                    problems.append(f"第 {lineno} 行缺字段 {key}（{label}）")
            rx_value = doc.get("prescription")
            if isinstance(rx_value, str) and rx_value.strip():
                if prescription and rx_value != prescription:
                    problems.append(f"第 {lineno} 行处方与本 run 不一致：{rx_value}")
                doc_rx, errs = load_prescription(rx_value)
                if errs:
                    problems.append(f"第 {lineno} 行处方不可读：" + "；".join(errs))
                elif doc_rx and doc.get("target") not in prescription_targets(doc_rx):
                    problems.append(f"第 {lineno} 行下手路径不在处方 actions 里：{doc.get('target')}")
    if count == 0:
        problems.append("病历为空")
    return count, problems


def main(argv=None):
    ap = argparse.ArgumentParser(description="牧师病历 JSONL")
    sub = ap.add_subparsers(dest="cmd", required=True)

    app = sub.add_parser("append", help="追加一手病历")
    app.add_argument("--run-dir", default="", help="run 目录")
    app.add_argument("--file", default="", help="直接指定 JSONL 文件")
    app.add_argument("--prescription", default="", help="处方 JSON 路径（必填）")
    app.add_argument("--target", default="", help="本手下手的路径（必填，须在处方 actions 里）")
    app.add_argument("--goal", required=True)
    app.add_argument("--action", required=True)
    app.add_argument("--basis", required=True)
    app.add_argument("--rollback", required=True)
    app.add_argument("--time", default="", help="ISO 时间，默认当前时间")

    chk = sub.add_parser("check", help="整批读回并校验字段")
    chk.add_argument("--run-dir", default="")
    chk.add_argument("--file", default="")
    chk.add_argument("--prescription", default="", help="本 run 的处方路径（给了则核对每行处方一致）")

    args = ap.parse_args(argv)
    if not args.run_dir and not args.file:
        ap.error("需要 --run-dir 或 --file")
    path = record_path(args.run_dir, args.file or None)

    if args.cmd == "append":
        if not args.prescription or not args.target:
            print("[FAIL] 病历必须带 --prescription 与 --target（处方外一字节不碰）")
            return 1
        doc_rx, errs = load_prescription(args.prescription)
        if errs:
            print("[FAIL] " + "；".join(errs))
            return 1
        if args.target not in prescription_targets(doc_rx):
            print("[FAIL] 下手路径不在处方 actions 里：%s（允许：%s）"
                  % (args.target, "、".join(prescription_targets(doc_rx)) or "无"))
            return 1
        entry = {
            "goal": args.goal.strip(),
            "action": args.action.strip(),
            "basis": args.basis.strip(),
            "rollback": args.rollback.strip(),
            "prescription": os.path.abspath(args.prescription),
            "target": args.target,
            "time": (args.time or datetime.now().astimezone().isoformat(timespec="seconds")).strip(),
        }
        missing = [f"{k}（{label}）" for k, label in FIELDS if not entry[k]]
        if missing:
            print("[FAIL] 病历字段为空：" + "、".join(missing))
            return 1
        lineno = append_record(path, entry)
        print(f"[OK  ] 病历已记：{path}（第 {lineno} 行）")
        return 0

    count, problems = check_file(path, getattr(args, "prescription", "") or None)
    if problems:
        print(f"[FAIL] {path}")
        for item in problems:
            print(f"       - {item}")
        return 1
    print(f"[OK  ] {path}：{count} 行，字段齐（目标/动作/依据/回滚/时间）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
