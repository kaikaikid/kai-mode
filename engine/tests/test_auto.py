# -*- coding: utf-8 -*-
"""auto 腿：无人值守循环的状态与宿主命令行为。

不测真子代理（不起宿主进程）；只测：
1. 宿主命令缺省时如实报缺件；
2. drive() 遇到终态/排队/blocked 立即停；
3. drive() 有 ready 任务时按 claim→worker→report→review→verdict 顺序调现有命令。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from engine.coding import auto, state as st


def test_no_worker_cmd_reports_missing(monkeypatch, tmp_path):
    monkeypatch.setenv("TRAVEL_WORKER_CMD", "")
    monkeypatch.setenv("TRAVEL_REVIEWER_CMD", "")
    card = {"task_id": "t1", "report_path": str(tmp_path / "r.json")}
    out = auto._spawn_worker(card, "")
    assert out.get("_needs_subagent") is True
    assert "card" in out


def test_no_reviewer_cmd_reports_missing(tmp_path):
    card = {"task_id": "t1", "review_report_path": str(tmp_path / "r.json")}
    out = auto._spawn_reviewer(card, "")
    assert out.get("_needs_subagent") is True
    assert "card" in out


def test_worker_cmd_not_found_reports_missing(tmp_path):
    card = {"task_id": "t1", "report_path": str(tmp_path / "r.json")}
    out = auto._spawn_worker(card, "definitely-not-a-real-binary-{brief}")
    assert "not found" in out["_error"]


def test_drive_stops_on_terminal_phase(tmp_path, monkeypatch, capsys):
    run_dir = tmp_path / ".coding" / "runs" / "r-test"
    run_dir.mkdir(parents=True)
    (run_dir / "state.json").write_text(json.dumps({
        "run_id": "r-test", "phase": "done", "tasks": [], "resume": {},
    }), encoding="utf-8")
    monkeypatch.setattr(auto, "_root", lambda: tmp_path)
    monkeypatch.setattr(st, "repo_root", lambda: tmp_path)
    result = auto.drive("r-test", worker_cmd="python w.py {brief}", reviewer_cmd="python r.py {brief}")
    assert result["phase"] == "done"
    assert "terminal" in result["log"][-1]


def test_drive_stops_on_blocked(tmp_path, monkeypatch):
    run_dir = tmp_path / ".coding" / "runs" / "r-test"
    run_dir.mkdir(parents=True)
    (run_dir / "state.json").write_text(json.dumps({
        "run_id": "r-test", "phase": "blocked", "tasks": [],
        "resume": {"next_action": "merge conflict"},
    }), encoding="utf-8")
    monkeypatch.setattr(auto, "_root", lambda: tmp_path)
    monkeypatch.setattr(st, "repo_root", lambda: tmp_path)
    result = auto.drive("r-test", worker_cmd="python w.py {brief}", reviewer_cmd="python r.py {brief}")
    assert result["phase"] == "blocked"
    assert "blocked" in result["log"][-1]


def test_drive_calls_commands_in_order(tmp_path, monkeypatch):
    """有 ready 任务时，循环按 claim→worker→report→review→verdict 调命令，不改状态。"""
    run_dir = tmp_path / ".coding" / "runs" / "r-test"
    run_dir.mkdir(parents=True)
    state = {
        "run_id": "r-test", "phase": "delegating",
        "tasks": [{"id": "t1", "status": "running"}],
        "resume": {}, "gates": {"g0": "approved", "g1": "skipped", "g2": "pending"},
    }
    (run_dir / "state.json").write_text(json.dumps(state), encoding="utf-8")
    monkeypatch.setattr(auto, "_root", lambda: tmp_path)
    monkeypatch.setattr(st, "repo_root", lambda: tmp_path)

    calls = []

    def fake_run_cmd(cmd_args, cwd=None):
        calls.append(cmd_args[0])
        if cmd_args[0] == "next":
            return [{"run_id": "r-test", "task_id": "t1"}]
        if cmd_args[0] == "claim":
            return {"task_id": "t1", "report_path": str(tmp_path / "report.json"),
                    "worktree": str(tmp_path), "brief": "b", "touchset": [], "ac": []}
        if cmd_args[0] == "review":
            return {"review_report_path": str(tmp_path / "verdict.json"),
                    "worktree": str(tmp_path)}
        return {}

    def fake_worker(card, cmd, root=None):
        (tmp_path / "report.json").write_text(json.dumps({"result": "done"}), encoding="utf-8")
        return {"result": "done"}

    def fake_reviewer(card, cmd, root=None):
        (tmp_path / "verdict.json").write_text(json.dumps({"verdict": "accept"}), encoding="utf-8")
        return {"verdict": "accept"}

    monkeypatch.setattr(auto, "DEFAULT_WORKER", "python w.py {brief}")
    monkeypatch.setattr(auto, "DEFAULT_REVIEWER", "python r.py {brief}")
    auto.DEFAULT_WORKER = "python w.py {brief}"
    auto.DEFAULT_REVIEWER = "python r.py {brief}"
    monkeypatch.setattr(auto, "_run_cmd", fake_run_cmd)
    monkeypatch.setattr(auto, "_spawn_worker", fake_worker)
    monkeypatch.setattr(auto, "_spawn_reviewer", fake_reviewer)

    auto.drive("r-test", worker_cmd="python w.py {brief}", reviewer_cmd="python r.py {brief}", max_rounds=2)
    assert "claim" in calls
    assert "report" in calls
    assert "review" in calls
    assert "verdict" in calls
    idx = [calls.index(c) for c in ("claim", "report", "review", "verdict")]
    assert idx == sorted(idx)


def _prime_drive_run(tmp_path, monkeypatch):
    run_dir = tmp_path / ".coding" / "runs" / "r-test"
    run_dir.mkdir(parents=True)
    (run_dir / "state.json").write_text(json.dumps({
        "run_id": "r-test", "phase": "delegating",
        "tasks": [{"id": "t1", "status": "running"}], "resume": {},
    }), encoding="utf-8")
    monkeypatch.setattr(auto, "_root", lambda: tmp_path)
    monkeypatch.setattr(st, "repo_root", lambda: tmp_path)


def test_run_cmd_nonzero_rc_wins_over_parseable_stdout(tmp_path, monkeypatch):
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: subprocess.CompletedProcess(
        a, 7, stdout='{"task_id":"t1"}', stderr="failed"))
    result = auto._run_cmd(["report", "r-test", "t1"], cwd=str(tmp_path))
    assert result["_rc"] == 7
    assert auto._command_failed(result) is True


def test_drive_report_nonzero_rc_stops_before_review(tmp_path, monkeypatch):
    _prime_drive_run(tmp_path, monkeypatch)
    calls = []

    def run_cmd(args, cwd=None):
        calls.append(args[0])
        if args[0] == "next":
            return [{"task_id": "t1"}]
        if args[0] == "claim":
            return {"task_id": "t1", "report_path": str(tmp_path / "report.json")}
        if args[0] == "report":
            return {"_rc": 2, "_err": "report rejected"}
        return {}

    monkeypatch.setattr(auto, "_run_cmd", run_cmd)
    monkeypatch.setattr(auto, "_spawn_worker", lambda *a, **k: {"result": "done"})
    auto.drive("r-test", worker_cmd="w", reviewer_cmd="r", max_rounds=2)
    assert "report" in calls and "review" not in calls and "verdict" not in calls


def test_drive_verdict_nonzero_rc_stops_next_round(tmp_path, monkeypatch):
    _prime_drive_run(tmp_path, monkeypatch)
    calls = []

    def run_cmd(args, cwd=None):
        calls.append(args[0])
        if args[0] == "next":
            return [{"task_id": "t1"}]
        if args[0] == "claim":
            return {"task_id": "t1", "report_path": str(tmp_path / "report.json")}
        if args[0] == "review":
            return {"review_report_path": str(tmp_path / "verdict.json")}
        if args[0] == "verdict":
            return {"_rc": 3, "_err": "verdict rejected"}
        return {}

    def reviewer(*a, **k):
        (tmp_path / "verdict.json").write_text('{"verdict":"accept"}', encoding="utf-8")
        return {"verdict": "accept"}

    monkeypatch.setattr(auto, "_run_cmd", run_cmd)
    monkeypatch.setattr(auto, "_spawn_worker", lambda *a, **k: {"result": "done"})
    monkeypatch.setattr(auto, "_spawn_reviewer", reviewer)
    auto.drive("r-test", worker_cmd="w", reviewer_cmd="r", max_rounds=2)
    assert calls.count("verdict") == 1
    assert calls.count("next") == 1


@pytest.mark.parametrize("failed_command", [
    "next", "resume", "claim", "release", "report", "review", "verdict",
])
def test_drive_nonzero_rc_stops_immediately(tmp_path, monkeypatch, failed_command):
    _prime_drive_run(tmp_path, monkeypatch)
    calls = []
    workers = []
    reviewers = []

    def run_cmd(args, cwd=None):
        command = args[0]
        calls.append(command)
        if command == failed_command:
            return {"_rc": 9, "_err": "control-plane command failed"}
        if command == "next":
            return [] if failed_command == "resume" else [{"task_id": "t1"}, {"task_id": "t2"}]
        if command == "claim":
            return {"task_id": args[2], "report_path": str(tmp_path / "report.json")}
        if command == "review":
            return {"review_report_path": str(tmp_path / "verdict.json")}
        return {}

    def worker(*args, **kwargs):
        workers.append(args[0]["task_id"])
        return {"_error": "worker failed"} if failed_command == "release" else {"result": "done"}

    def reviewer(*args, **kwargs):
        reviewers.append(args[0]["review_report_path"])
        (tmp_path / "verdict.json").write_text('{"verdict":"accept"}', encoding="utf-8")
        return {"verdict": "accept"}

    monkeypatch.setattr(auto, "_run_cmd", run_cmd)
    monkeypatch.setattr(auto, "_spawn_worker", worker)
    monkeypatch.setattr(auto, "_spawn_reviewer", reviewer)
    result = auto.drive("r-test", worker_cmd="w", reviewer_cmd="r", max_rounds=3)

    order = ["next", "resume", "claim", "release", "report", "review", "verdict"]
    assert calls[-1] == failed_command
    assert calls.count(failed_command) == 1
    assert calls.count("next") == 1
    assert result["phase"] == "error"
    assert result["command"] == failed_command
    assert result["rc"] == 9
    expected = {
        "next": ["next"],
        "resume": ["next", "resume"],
        "claim": ["next", "claim"],
        "release": ["next", "claim", "release"],
        "report": ["next", "claim", "report"],
        "review": ["next", "claim", "report", "review"],
        "verdict": ["next", "claim", "report", "review", "verdict"],
    }
    assert calls == expected[failed_command]
    assert workers == (["t1"] if failed_command in {"release", "report", "review", "verdict"} else [])
    assert reviewers == ([str(tmp_path / "verdict.json")] if failed_command == "verdict" else [])
    with st.lock(tmp_path):
        saved = st.load("r-test", tmp_path)
    assert saved["tasks"][0].get("auto_fails", 0) == (
        1 if failed_command in {"claim", "release", "report", "verdict"} else 0
    )
