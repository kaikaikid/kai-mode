#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""大脑升级三指标只读采集（#107）：返工轮数机采 + token 回传核对。

口径（ADR-0072 D3 与基线件「后续采集口径」）：
- 返工轮数：`.coding/runs/<run>/state.json` 的 spans[] 里 kind=review 的
  verdict=return 次数，按 task_id 分组；accept/defer 同法计数。
- 任务级 token：同一 state 的 usage_log[]（宿主经 `fleet usage` 回传，
  cli.py 口径：budget.used_tokens 为 input+output 合计）与 budget.used_tokens。
  usage_log 为空即 token_usage_collected=False，输出「不可得」不猜数；
  usage_log 行无 task_id 时只计 run 级合计，不摊到任务。
- 团长提问数：无任务级采集路径，固定标不可得，不填零。

只读：不写任何文件、不改 state。缺件（runs 目录/state 文件/字段）按
缺件三格（缺什么/卡在哪步/要谁看）记进 errors 并以退出码 1 报告，
不静默吞；JSON 仍照常打到 stdout。

用法：python scripts/brain-metrics.py [--root <仓根>]
"""

from __future__ import annotations

import argparse
import json
import os
import sys

VERDICTS = ("return", "accept", "defer")


def _int_or_none(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def collect_run(state_path: str, errors: list) -> dict | None:
    run_dir = os.path.basename(os.path.dirname(state_path))
    try:
        with open(state_path, encoding="utf-8-sig") as f:
            state = json.load(f)
    except (OSError, ValueError) as exc:
        errors.append({"run": run_dir, "missing": f"state.json 读不出（{exc!r}）",
                       "stuck_at": "collect_run/read", "who": "run 所在仓的维护者"})
        return None
    if not isinstance(state, dict) or "spans" not in state:
        errors.append({"run": run_dir, "missing": "state 缺 spans 字段",
                       "stuck_at": "collect_run/spans", "who": "engine/coding 维护者"})
        return None

    tasks: dict[str, dict] = {}

    def task(task_id: str) -> dict:
        return tasks.setdefault(task_id, {
            "task_id": task_id,
            "review_return": 0, "review_accept": 0, "review_defer": 0,
            "usage_log_count": 0, "input_tokens": 0,
            "token_usage_collected": False,
        })

    for span in state.get("spans") or []:
        if not isinstance(span, dict) or span.get("kind") != "review":
            continue
        verdict = span.get("verdict")
        if verdict not in VERDICTS:
            continue
        task(str(span.get("task_id") or "-")).__setitem__(
            f"review_{verdict}", task(str(span.get("task_id") or "-"))[f"review_{verdict}"] + 1)

    usage = state.get("usage_log") or []
    run_input = 0
    for row in usage:
        if not isinstance(row, dict):
            continue
        n = _int_or_none(row.get("input_tokens")) or 0
        run_input += n
        if row.get("task_id"):
            t = task(str(row["task_id"]))
            t["usage_log_count"] += 1
            t["input_tokens"] += n
            t["token_usage_collected"] = True

    budget = state.get("budget") or {}
    used = _int_or_none(budget.get("used_tokens")) or 0
    collected = bool(usage) and used > 0
    return {
        "run_id": state.get("run_id") or run_dir,
        "tasks": [tasks[k] for k in sorted(tasks)],
        "totals": {
            "review_return": sum(t["review_return"] for t in tasks.values()),
            "review_accept": sum(t["review_accept"] for t in tasks.values()),
            "review_defer": sum(t["review_defer"] for t in tasks.values()),
            "usage_log_count": len(usage),
            "input_tokens": run_input,
        },
        "used_tokens": used,
        "token_usage_collected": collected,
        "token_status": "collected" if collected else "不可得",
    }


def collect(root: str) -> tuple[dict, bool]:
    """返回 (payload, has_errors)。"""
    runs_dir = os.path.join(root, ".coding", "runs")
    errors: list[dict] = []
    runs = []
    if not os.path.isdir(runs_dir):
        errors.append({"run": "-", "missing": f"runs 目录不存在：{runs_dir}",
                       "stuck_at": "collect/runs_dir", "who": "目标仓的维护者"})
    else:
        for name in sorted(os.listdir(runs_dir)):
            state_path = os.path.join(runs_dir, name, "state.json")
            if not os.path.isfile(state_path):
                continue  # 非 run 目录（如 sessions/），跳过不算缺件
            row = collect_run(state_path, errors)
            if row is not None:
                runs.append(row)
    payload = {
        "schema": "kai-brain-metrics/1",
        "root": root,
        "runs": runs,
        "unavailable": [
            {"item": "团长提问数", "reason": "无任务级采集路径，不填零"},
        ],
        "errors": errors,
    }
    return payload, bool(errors)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="大脑升级三指标只读采集（#107）")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    help="仓根（默认按脚本位置反查）")
    args = ap.parse_args(argv)
    payload, has_errors = collect(args.root)
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 1 if has_errors else 0


if __name__ == "__main__":
    sys.exit(main())
