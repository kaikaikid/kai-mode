# -*- coding: utf-8 -*-
"""R1：CommandContract 必须真正拥有执行语义（红灯测试）。

- root/save：dispatch 的 timeout 路径必须在同一个 root 上 load→mutate→save；
  自定义 root（A 仓）不能把 state 写回 cwd（B 仓）。
- 锁策略：warp/rush（含兼容别名 jump）的 contract 必须声明 post-lock auto，
  dispatch 不能在持外层锁时跑 handler（否则 auto 派生的 fleet 子进程抢同一把锁自锁）。
- 分类：实际写盘的 park/unpark/gc/assimilate 必须是 write＋持锁。
"""

from __future__ import annotations

import argparse
import contextlib
import dataclasses
import json
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from engine.coding import cli, command, state as st  # noqa: E402


def _prime_timeout_state(root: Path, run_id: str = "r-custom") -> None:
    coding = root / ".coding"
    (coding / "runs" / run_id).mkdir(parents=True, exist_ok=True)
    (coding / "config.json").write_text('{"timeout_minutes": 30}', encoding="utf-8")
    (coding / "runs" / run_id / "state.json").write_text(
        __import__("json").dumps({
            "schema_version": st.SCHEMA_VERSION,
            "run_id": run_id, "phase": "delegating",
            "events": [], "resume": {},
            "sessions": [{"id": "s1", "status": "running", "task_id": "t1",
                          "started_at": time.time() - 3600}],
            "tasks": [{"id": "t1", "status": "running"}],
        }),
        encoding="utf-8",
    )


def test_timeout_reuses_loaded_state_and_saves_to_same_root(tmp_path, monkeypatch):
    """自定义 root：timeout 判定必须落到 A 仓，cwd（B 仓）不能被污染。"""
    repo_a = tmp_path / "A"
    repo_b = tmp_path / "B"
    repo_a.mkdir()
    repo_b.mkdir()
    _prime_timeout_state(repo_a)
    monkeypatch.chdir(repo_b)  # cwd = B 仓：模拟宿主默认 root
    monkeypatch.setattr(cli, "_root", lambda: repo_b)
    assert cli._root() == repo_b

    seen = {}

    def handler(args, ctx):
        seen["locked_during_handler"] = ctx._locked
        seen["ctx_root"] = ctx.root

    args = argparse.Namespace(cmd="accept", func=handler, run_id="r-custom")
    command.dispatch(args, repo_a)

    assert seen["ctx_root"] == repo_a
    # 超时判定必须持久化（同一对象复用；旧 bug 会 load 两次导致丢失）
    after = st.load("r-custom", repo_a)
    assert after["sessions"][0]["status"] == "timeout"
    assert after["tasks"][0]["status"] == "failed"
    # B 仓不能被写
    assert not (repo_b / ".coding").exists()


def test_warp_rush_do_not_hold_outer_lock_for_post_auto(tmp_path):
    """warp/rush 跑 auto 编排：dispatch 不能持外层锁进 handler。

    jump 保留为 rush 的隐藏兼容别名，contract 必须与 rush 逐字相同。
    """
    for name in ("warp", "rush", "jump"):
        c = command.contract_of(name)
        assert c.write is True, name
        assert c.hold_lock is False, f"{name} must not hold outer lock (auto contends it)"
        assert c.post_auto is True, name
        assert "lock" not in c.needs, name

    assert dataclasses.replace(
        command.contract_of("jump"), command="rush"
    ) == command.contract_of("rush")

    seen = {}

    def handler(args, ctx):
        seen["locked_during_handler"] = ctx._locked

    for name in ("warp", "rush", "jump"):
        seen.clear()
        command.dispatch(argparse.Namespace(cmd=name, func=handler), tmp_path)
        assert seen["locked_during_handler"] is False, name


def test_rush_is_public_command_and_jump_is_hidden_alias():
    """rush 是正式命令名，jump 只作隐藏别名：同一 handler，help 里不再宣传 jump。"""
    parser = cli.build_parser()
    rush_args = parser.parse_args(["rush", "issue-1"])
    assert rush_args.cmd == "rush"
    assert rush_args.func is cli.cmd_rush

    jump_args = parser.parse_args(["jump", "issue-1"])
    assert jump_args.cmd == "jump"  # 旧脚本照常可用
    assert jump_args.func is cli.cmd_rush

    sub_action = next(
        a for a in parser._actions if isinstance(a, argparse._SubParsersAction)  # noqa: SLF001
    )
    pseudo = {ca.dest: ca.help for ca in sub_action._choices_actions}  # noqa: SLF001
    assert pseudo["rush"] == "urgent autopilot run (ships)"  # rush 在 help 里带说明
    assert "jump" not in pseudo  # jump 不占 help 描述行（隐藏别名）
    assert parser.format_help().count("urgent autopilot run (ships)") == 1


def test_write_classification_covers_disk_mutating_commands():
    for name in ("park", "unpark", "gc", "assimilate"):
        c = command.contract_of(name)
        assert c.write is True, name
        assert c.hold_lock is True, name


def test_readonly_commands_stay_lock_free():
    for name in ("status", "next", "dirty", "doctor", "emit", "tick"):
        c = command.contract_of(name)
        assert c.write is False, name
        assert c.hold_lock is False, name
        assert c.timeout is False, name


def test_contract_is_deletion_proof():
    """删掉 contract 后这些判据无处可去：write/hold_lock/post_auto 必须在 contract 上。"""
    c = command.contract_of("accept")
    assert (c.write, c.hold_lock, c.timeout, c.post_auto) == (True, True, True, False)
    assert command.contract_of("auto").hold_lock is False
    assert command.contract_of("auto").post_auto is False
    assert command.contract_of("status").root is None


def test_timeout_and_handler_share_one_lock(tmp_path, monkeypatch):
    depth = 0
    seen = {}

    @contextlib.contextmanager
    def lock(root=None, timeout=30.0):
        nonlocal depth
        depth += 1
        try:
            yield
        finally:
            depth -= 1

    def timeout_fn(s, root):
        seen["timeout_depth"] = depth
        return 1

    def save_fn(s, root):
        seen["save_depth"] = depth

    def handler(args, ctx):
        seen["handler_depth"] = depth

    monkeypatch.setattr(st, "lock", lock)
    monkeypatch.setattr(st, "load", lambda *a, **k: {})
    monkeypatch.setitem(command.EXITS, "timeout", timeout_fn)
    monkeypatch.setitem(command.EXITS, "save", save_fn)
    command.dispatch(argparse.Namespace(cmd="accept", func=handler, run_id="r1"), tmp_path)
    assert seen == {"timeout_depth": 1, "save_depth": 1, "handler_depth": 1}


def test_stop_contract_skips_verify_and_still_kills(tmp_path, monkeypatch):
    run_dir = tmp_path / ".coding" / "runs" / "r-stop"
    run_dir.mkdir(parents=True)
    state = {"schema_version": st.SCHEMA_VERSION, "run_id": "r-stop", "phase": "running",
             "tasks": [], "sessions": [{"id": "s1", "status": "running", "pid": 123}],
             "resume": {}, "events": [], "integrity": "tampered"}
    (run_dir / "state.json").write_text(json.dumps(state), encoding="utf-8")
    killed = []
    monkeypatch.setattr(st, "_pid_alive", lambda pid: True)
    monkeypatch.setattr(cli, "_kill_tree", killed.append)
    assert command.contract_of("stop").verify is False
    command.dispatch(argparse.Namespace(cmd="stop", run_id="r-stop", func=cli.cmd_stop), tmp_path)
    assert killed == [123]
    after = st.load("r-stop", tmp_path)
    assert after["phase"] == "cancelled"
    assert after["sessions"][0]["status"] == "stopped"


def test_review_diff_base_uses_ctx_root(tmp_path, monkeypatch):
    root_a = tmp_path / "A"
    root_b = tmp_path / "B"
    run_dir = root_a / ".coding" / "runs" / "r-review"
    run_dir.mkdir(parents=True)
    root_b.mkdir()
    (run_dir / "state.json").write_text(json.dumps({
        "schema_version": st.SCHEMA_VERSION, "run_id": "r-review", "phase": "reviewing",
        "base_branch": "main", "branch": "run-r-review", "tasks": [
            {"id": "t1", "status": "review", "ac": [], "touchset": []},
        ], "sessions": [], "events": [], "resume": {},
    }), encoding="utf-8")
    monkeypatch.chdir(root_b)
    seen = []

    def git(*args, **kwargs):
        seen.append(kwargs.get("cwd"))
        return type("R", (), {"stdout": "base-sha", "returncode": 0})()

    monkeypatch.setattr(cli.worktree, "_git", git)
    ctx = command.ctx_for(argparse.Namespace(run_id="r-review", task_id="t1"), root_a, "review")
    card = cli.cmd_review_native(ctx.args, ctx)
    assert card["diff_base"] == "base-sha"
    assert seen and all(path == root_a for path in seen)
