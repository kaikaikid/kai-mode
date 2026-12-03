"""命令层护栏（ADR-0047）：needs 表与 parser 对齐、出口持锁只加一次、只读命令不推 run。"""
from __future__ import annotations

import argparse
import time

import pytest

from engine.coding import cli, command, state as st

WRITE_COMMANDS = ("run", "adopt", "plan", "gate", "claim", "report", "accept",
                    "park", "unpark", "gc", "assimilate")
READONLY_COMMANDS = ("status", "next", "dirty", "doctor")


def test_needs_table_matches_parser():
    parser = cli.build_parser()
    command.assert_parity(parser)  # 不抛即对齐
    for name in WRITE_COMMANDS:
        assert "lock" in command.needs_of(name), name
    for name in READONLY_COMMANDS:
        assert "lock" not in command.needs_of(name), name
        assert "promote" not in command.needs_of(name), name


def test_exclusive_holds_lock_once_and_degrades(tmp_path):
    """出口持锁后，命令体里的 ctx.lock() 退化为空上下文（state.lock 不可重入）。"""
    hits: list[float] = []
    real = st.lock

    def counting_lock(root=None, timeout=30.0):
        hits.append(timeout)
        return real(root, timeout)

    st.lock = counting_lock
    cli.st.lock = counting_lock
    try:
        seen = {}
        ctx = command.Ctx(args=argparse.Namespace(), root=tmp_path)

        def handler(args, ctx):  # 模拟命令体：沿用原有 with ctx.lock()
            seen["locked"] = ctx._locked
            before = len(hits)
            with ctx.lock():
                with ctx.lock():  # 嵌套也不能真加锁
                    pass
            seen["added"] = len(hits) - before  # 命令体自己一次都不加

        args = argparse.Namespace(cmd="accept", func=handler, run_id=None)
        command.dispatch(args, tmp_path)
    finally:
        st.lock = real
        cli.st.lock = real

    assert seen["locked"] is True
    assert ctx._locked is False  # 退出后复位
    assert seen["added"] == 0  # 命令体里的 ctx.lock() 全部退化


def test_readonly_command_does_not_promote(tmp_path):
    promoted: list[object] = []
    seen = {}
    real_exit = command.EXITS.get("promote")
    command.EXITS["promote"] = lambda root: promoted.append(root)
    try:
        def handler(args, ctx):
            seen["locked"] = ctx._locked

        args = argparse.Namespace(cmd="status", func=handler)
        command.dispatch(args, tmp_path)
    finally:
        if real_exit is None:
            command.EXITS.pop("promote", None)
        else:
            command.EXITS["promote"] = real_exit

    assert seen["locked"] is False  # 只读命令出口不持锁
    assert promoted == []  # 也不再顺带推 run


def test_exclusive_reentrant_is_fast(tmp_path):
    ctx = command.Ctx(args=argparse.Namespace(), root=tmp_path)
    t0 = time.time()
    with ctx.exclusive():
        with ctx.lock():
            pass
    assert time.time() - t0 < 1.0


def test_unknown_command_fails_loudly():
    with pytest.raises(RuntimeError):
        command.needs_of("nope-not-a-command")


def test_command_contract_is_single_execution_interface():
    """deletion test：contract 若只是 needs 的别名，这些 capability 会散回各命令体。"""
    contract = command.contract_of("accept")
    assert contract.command == "accept"
    assert set(contract.needs) == {"sweep", "run", "lock", "promote"}
    assert contract.write is True
    assert contract.timeout is True
    assert contract.root is None

    readonly = command.contract_of("status")
    assert readonly.write is False
    assert readonly.timeout is False
    assert readonly.needs == ("sweep",)


def test_dispatch_applies_timeout_via_contract(tmp_path, monkeypatch):
    coding = st.coding_dir(tmp_path)
    coding.mkdir(parents=True, exist_ok=True)
    (coding / "config.json").write_text('{"timeout_minutes": 30}', encoding="utf-8")
    seen = {"timeout": 0, "saved": False}

    def make_state():
        return {
            "schema_version": st.SCHEMA_VERSION,
            "events": [], "resume": {},
            "sessions": [{"id": "s1", "status": "running", "task_id": "t1",
                          "started_at": time.time() - 3600}],
            "tasks": [{"id": "t1", "status": "running"}],
        }

    monkeypatch.setattr(cli, "_check_timeouts",
                        lambda s, root: seen.__setitem__("timeout", 1) or 1)
    monkeypatch.setattr(command, "EXITS", dict(
        command.EXITS,
        timeout=lambda s, root: seen.__setitem__("timeout", 1) or 1,
        save=lambda s, root: seen.__setitem__("saved", True),
    ))

    def handler(args, ctx):
        assert ctx.state()["tasks"][0]["id"] == "t1"

    args = argparse.Namespace(cmd="accept", func=handler, run_id="r1")
    orig_ctx_for = command.ctx_for
    monkeypatch.setattr(command, "ctx_for",
                        lambda a, root=None, command="": orig_ctx_for(a, tmp_path, command))
    monkeypatch.setattr(st, "load", lambda rid, root, verify=True: make_state())

    command.dispatch(args, tmp_path)
    assert seen == {"timeout": 1, "saved": True}


def test_check_timeouts_reports_change(tmp_path):
    """补装超时靠返回值决定是否落账：无超时返 0（不写盘），命中返 1。"""
    coding = st.coding_dir(tmp_path)
    coding.mkdir(parents=True, exist_ok=True)
    (coding / "config.json").write_text('{"timeout_minutes": 30}', encoding="utf-8")

    def make(started_ago: float):
        return {
            "schema_version": st.SCHEMA_VERSION,
            "events": [],
            "resume": {},
            "sessions": [{"id": "s1", "status": "running", "task_id": "t1",
                          "started_at": time.time() - started_ago}],
            "tasks": [{"id": "t1", "status": "running"}],
        }

    assert cli._check_timeouts(make(0), tmp_path) == 0  # 未到期：不动
    s = make(3600)
    assert cli._check_timeouts(s, tmp_path) == 1  # 命中：报改动
    assert s["sessions"][0]["status"] == "timeout"
    assert s["tasks"][0]["status"] == "failed"
    assert cli._check_timeouts(s, tmp_path) == 0  # 幂等：已是 timeout 不再计数
