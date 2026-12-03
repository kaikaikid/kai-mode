# -*- coding: utf-8 -*-
"""R3：状态推进与发货副作用分离：effects/receipt seam（红灯测试）。

- advance() 只做纯状态推进并产出 effect，不直接 merge/push/close/delete；
- shipping module 拥有 dirty 策略、merge、finish、push 对账、关票与 cleanup，
  返回 receipt（含部分成功）；
- 部分成功可恢复：push 失败后补推成功 → done（幂等，不重跑 merge）。
"""

from __future__ import annotations

import argparse
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from engine.coding import cli, command, shipping, state as st  # noqa: E402


def _closing_state(worktree: str = "") -> dict:
    return {
        "run_id": "r-ship", "phase": "closing", "issue": "#1",
        "priority": "normal", "fleet_id": "h-1", "ship_limit": 1, "crew_limit": 5,
        "base_branch": "main", "branch": "run-r-ship", "worktree": worktree,
        "can_ship": True, "autopilot": True,
        "gates": {"g0": "approved", "g1": "skipped", "g2": "pending"},
        "tasks": [{"id": "t1", "status": "accepted"}],
        "sessions": [], "events": [],
        "resume": {"next_action": "ship"},
    }


def _ok_deps(**overrides):
    calls = []

    def rec(name):
        def fn(*a, **k):
            calls.append(name)
            return True
        return fn

    deps = {
        "tracked_dirty": lambda root: [],
        "ensure_on_base": lambda base, root: (True, ""),
        "merge": lambda s, root: (True, "merged"),
        "finish": lambda cmd, root: (True, "ok"),
        "push": lambda base, root: (True, "shipped"),
        "close_issue": lambda s, root: (False, "no issue reference"),
        "cleanup": lambda s, root: calls.append("cleanup") or True,
    }
    deps.update(overrides)
    return deps, calls


def test_advance_plans_ship_effect_without_executing(tmp_path):
    """plan 只产出 effect：不碰 git/gh/删树，状态原地不动；执行是显式的另一步。"""
    s = _closing_state()
    effect = shipping.plan_ship(s)
    assert effect is not None and effect["op"] == "ship"
    assert effect["run_id"] == "r-ship"
    assert s["phase"] == "closing"  # plan 不改状态
    assert "ship" not in s

    assert shipping.plan_ship({**s, "phase": "delegating"}) is None
    gate_approved = {**s, "gates": {"g0": "approved", "g1": "skipped", "g2": "approved"}}
    # 人工 gate 先批后发：approved 在发货点上，仍产出 effect（cmd_gate 流程）
    assert shipping.plan_ship(gate_approved)["op"] == "ship"

    # 执行是显式的另一步：apply_plan 走 seam，全绿才 done
    deps, _ = _ok_deps()
    receipt = shipping.apply_plan(s, effect, tmp_path, deps=deps)
    assert receipt["ok"] is True
    assert s["phase"] == "done"


def test_advance_does_not_call_worktree_directly(tmp_path, monkeypatch):
    """seam 归属：advance 必须经 shipping 执行，不能直调 worktree.ship。"""
    import subprocess as _sp

    from engine.coding import worktree as wt
    root = tmp_path / "repo"
    root.mkdir()
    _sp.run(["git", "init", "-b", "main", str(root)], check=True, capture_output=True)
    _sp.run(["git", "config", "user.email", "t@example.invalid"], cwd=str(root), check=True,
            capture_output=True)
    _sp.run(["git", "config", "user.name", "t"], cwd=str(root), check=True, capture_output=True)
    (root / "a.txt").write_text("base\n", encoding="utf-8")
    _sp.run(["git", "add", "-A"], cwd=str(root), check=True, capture_output=True)
    _sp.run(["git", "commit", "-qm", "base"], cwd=str(root), check=True, capture_output=True)

    s = _closing_state()
    s["issue"] = "no link here"  # 关票识别不到就跳过，不阻塞

    def boom(*a, **k):
        raise AssertionError("advance must not call worktree.ship directly")

    monkeypatch.setattr(wt, "ship", boom)
    monkeypatch.setattr(cli.st, "repo_root", lambda: root)
    cli.advance(s, root)
    assert s["phase"] == "done"


def test_partial_success_push_failure_blocks_with_receipt(tmp_path):
    """merge 成功但 push 失败 → receipt 部分成功；apply 后 blocked，不删树。"""
    s = _closing_state()
    deps, calls = _ok_deps(push=lambda base, root: (False, "push origin main failed: net"))
    receipt = shipping.execute_ship(s, tmp_path, deps=deps)
    assert receipt["ok"] is False
    assert receipt["steps"]["merged"] is True
    assert receipt["steps"]["pushed"] is False
    assert s["phase"] == "closing"  # execute 只产 receipt，不改状态
    assert "ship" not in s
    shipping.apply_receipt(s, receipt)
    assert s["phase"] == "blocked"
    assert s["ship"]["receipt"]["steps"]["pushed"] is False
    assert "cleanup" not in calls  # 失败不删树


def test_recovery_retry_after_push_fixed_is_idempotent(tmp_path):
    """恢复：push 修好后重试 → merge 幂等跳过，直接 done。"""
    s = _closing_state()
    box = {"push_ok": False}
    merges = []

    def flaky_push(base, root):
        return (True, "shipped") if box["push_ok"] else (False, "net down")

    def counting_merge(s, root):
        merges.append(1)
        return (True, "merged")

    deps, _ = _ok_deps(push=flaky_push, merge=counting_merge)
    r1 = shipping.apply_plan(s, {"op": "ship", "run_id": "r-ship"}, tmp_path, deps=deps)
    assert r1["ok"] is False and s["phase"] == "blocked"

    box["push_ok"] = True
    r2 = shipping.apply_plan(s, {"op": "ship", "run_id": "r-ship"}, tmp_path, deps=deps)
    assert r2["ok"] is True
    assert r2["steps"]["merge_skipped"] is True  # 已合入不再重跑
    assert s["phase"] == "done" and s["gates"]["g2"] == "approved"


def test_autopilot_release_block_has_no_ship_side_effects(tmp_path, monkeypatch):
    s = _closing_state()
    calls = []
    monkeypatch.setattr(shipping.release_verification, "verify",
                        lambda root: {"decision": "block", "stderr": "blocked verifier"})
    for name in ("_merge", "_push", "_close_issue", "_cleanup"):
        monkeypatch.setattr(shipping, name, lambda *a, _name=name, **k: calls.append(_name))
    cli.advance(s, tmp_path)
    assert s["phase"] == "blocked"
    assert s["blocked_reason"] == "ship_failed"
    assert s["ship"]["release_verification"]["decision"] == "block"
    assert s["ship"]["receipt"]["steps"]["release_verification"]["decision"] == "block"
    assert calls == []


def test_autopilot_verdict_persists_blocked_release_receipt(tmp_path, monkeypatch):
    run_dir = tmp_path / ".coding" / "runs" / "r-ship"
    run_dir.mkdir(parents=True)
    s = _closing_state()
    s["phase"] = "reviewing"
    s["tasks"][0]["status"] = "review"
    st.save(s, tmp_path)
    verdict = tmp_path / "verdict.json"
    verdict.write_text(json.dumps({"verdict": "accept"}), encoding="utf-8")
    monkeypatch.setattr(shipping.release_verification, "verify",
                        lambda root: {"decision": "block", "stderr": "blocked verifier"})
    for name in ("_merge", "_push", "_close_issue", "_cleanup"):
        monkeypatch.setattr(shipping, name,
                            lambda *a, _name=name, **k: (_ for _ in ()).throw(
                                AssertionError(f"unexpected side effect: {_name}")))
    args = argparse.Namespace(cmd="verdict", run_id="r-ship", task_id="t1", file=str(verdict),
                              func=cli.cmd_verdict)
    command.dispatch(args, tmp_path)
    saved = st.load("r-ship", tmp_path)
    assert saved["phase"] == "blocked"
    assert saved["ship"]["receipt"]["steps"]["release_verification"]["decision"] == "block"


def test_real_commit_helper_does_not_mutate_input_state(tmp_path):
    wt = tmp_path / "wt"
    wt.mkdir()
    subprocess.run(["git", "init", "-b", "run-r-ship", str(wt)], check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@example.invalid"], cwd=wt, check=True,
                   capture_output=True)
    subprocess.run(["git", "config", "user.name", "t"], cwd=wt, check=True, capture_output=True)
    (wt / "a.txt").write_text("change\n", encoding="utf-8")
    s = _closing_state(str(wt))
    s["tasks"][0]["commit_policy"] = "no_commit"
    before = copy.deepcopy(s)
    deps, _ = _ok_deps()
    receipt = shipping.execute_ship(s, tmp_path, deps=deps)
    assert receipt["ok"] is True
    assert s == before
    event = receipt["steps"]["commit_on_behalf_event"]
    assert event["kind"] == "commit_on_behalf" and event["worktree"] == str(wt)
    assert all(e.get("kind") != "commit_on_behalf" for e in s.get("events", []))


def test_cli_ship_delegates_only_to_apply_plan(tmp_path, monkeypatch):
    s = _closing_state()
    seen = {}

    def apply_plan(state, effect, root):
        seen["effect"] = effect
        return {"ok": True, "message": "shipped"}

    def boom(*a, **k):
        raise AssertionError("cli._ship must not call execute_ship directly")

    monkeypatch.setattr(cli, "_apply_ship_plan", apply_plan)
    monkeypatch.setattr(shipping, "execute_ship", boom)
    assert cli._ship(s, tmp_path) == (True, "shipped")
    assert seen["effect"]["op"] == "ship"
