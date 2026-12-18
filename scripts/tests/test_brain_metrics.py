# -*- coding: utf-8 -*-
"""brain-metrics（#107）测试：review 计数、token 不可得标记、缺件三格报错。"""

import importlib.util
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SCRIPT = os.path.join(ROOT, "scripts", "brain-metrics.py")

spec = importlib.util.spec_from_file_location("kai_brain_metrics", SCRIPT)
bm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bm)


def _write_run(tmp_path, name, state):
    run = tmp_path / ".coding" / "runs" / name
    run.mkdir(parents=True)
    (run / "state.json").write_text(json.dumps(state), encoding="utf-8")
    return run


def test_review_counts_and_token_unavailable(tmp_path):
    """无 usage 回传：return/accept/defer 按任务数对，token 标不可得。"""
    _write_run(tmp_path, "r-demo", {
        "run_id": "r-demo",
        "spans": [
            {"kind": "review", "verdict": "return", "task_id": "t1"},
            {"kind": "review", "verdict": "return", "task_id": "t1"},
            {"kind": "review", "verdict": "accept", "task_id": "t1"},
            {"kind": "review", "verdict": "defer", "task_id": "t2"},
            {"kind": "session", "task_id": "t1"},
        ],
        "usage_log": [],
        "budget": {"max_tokens": 100, "used_tokens": 0},
    })
    payload, has_errors = bm.collect(str(tmp_path))
    assert not has_errors, payload["errors"]
    run = payload["runs"][0]
    by_id = {t["task_id"]: t for t in run["tasks"]}
    assert by_id["t1"]["review_return"] == 2
    assert by_id["t1"]["review_accept"] == 1
    assert by_id["t2"]["review_defer"] == 1
    assert run["token_usage_collected"] is False
    assert run["token_status"] == "不可得"
    assert payload["unavailable"][0]["item"] == "团长提问数"


def test_token_collected_when_usage_present(tmp_path):
    """有 usage 回传：used_tokens>0 时 collected=True，行级 task_id 归任务。"""
    _write_run(tmp_path, "r-demo", {
        "run_id": "r-demo",
        "spans": [{"kind": "review", "verdict": "accept", "task_id": "t1"}],
        "usage_log": [
            {"source": "worker", "input_tokens": 10, "output_tokens": 5, "task_id": "t1"},
            {"source": "worker", "input_tokens": 7, "output_tokens": 0},
        ],
        "budget": {"max_tokens": 100, "used_tokens": 22},
    })
    payload, has_errors = bm.collect(str(tmp_path))
    assert not has_errors
    run = payload["runs"][0]
    assert run["token_usage_collected"] is True
    assert run["totals"]["input_tokens"] == 17
    assert run["tasks"][0]["input_tokens"] == 10


def test_missing_spans_is_three_cell_error(tmp_path):
    """缺 spans 字段：errors 带缺件三格，不静默吞。"""
    _write_run(tmp_path, "r-bad", {"run_id": "r-bad"})
    payload, has_errors = bm.collect(str(tmp_path))
    assert has_errors
    assert payload["runs"] == []
    err = payload["errors"][0]
    assert err["run"] == "r-bad" and err["missing"] and err["stuck_at"] and err["who"]
    assert bm.main(["--root", str(tmp_path)]) == 1


def test_missing_runs_dir_errors(tmp_path):
    payload, has_errors = bm.collect(str(tmp_path))
    assert has_errors and payload["unavailable"]
