# -*- coding: utf-8 -*-
"""R1：CommandContract 必须真正拥有执行语义（红灯测试）。

- root/save：dispatch 的 timeout 路径必须在同一个 root 上 load→mutate→save；
  自定义 root（A 仓）不能把 state 写回 cwd（B 仓）。
- 锁策略：warp/jump 的 contract 必须声明 post-lock auto，dispatch 不能在持外层锁
  时跑 handler（否则 auto 派生的 fleet 子进程抢同一把锁自锁）。
- 分类：实际写盘的 park/unpark/gc/assimilate 必须是 write＋持锁。
"""

from __future__ import annotations

import argparse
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
    monkeypatch.chdir(repo_b)  # cwd = B 仓：_root() 会是 B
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


def test_warp_jump_do_not_hold_outer_lock_for_post_auto(tmp_path):
    """warp/jump 跑 auto 编排：dispatch 不能持外层锁进 handler。"""
    for name in ("warp", "jump"):
        c = command.contract_of(name)
        assert c.write is True, name
        assert c.hold_lock is False, f"{name} must not hold outer lock (auto contends it)"
        assert c.post_auto is True, name
        assert "lock" not in c.needs, name

    seen = {}

    def handler(args, ctx):
        seen["locked_during_handler"] = ctx._locked

    for name in ("warp", "jump"):
        seen.clear()
        command.dispatch(argparse.Namespace(cmd=name, func=handler), tmp_path)
        assert seen["locked_during_handler"] is False, name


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
