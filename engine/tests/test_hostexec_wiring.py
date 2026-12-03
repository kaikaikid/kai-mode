# -*- coding: utf-8 -*-
"""R2：hostguard 批准的 one_shot 例外必须接进真实 auto/executor 路径（红灯测试）。

- worker 腿：批准的宿主对 + execution_kind=one_shot_build → 放行；
- reviewer 腿：即使有批准范围，也保持 role_instance（跨宿主仍拦）；
- executor 不得反向 import auto 私有 _spawn_worker（删掉它仍能跑）；
- 默认不变成 one_shot：不传 scope 时跨宿主仍拦。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from engine.coding import auto, executor, hostexec, hostguard as hg  # noqa: E402


TABLE = {"alpha": frozenset({"alpha-cli"}), "beta": frozenset({"beta-cli"})}
APPROVED = {"one_shot": {"kind": "one_shot_build",
                         "approved": [{"from": "alpha", "to": "beta"}]}}


def _root_with_table(tmp_path: Path, host: str = "alpha") -> Path:
    coding = tmp_path / ".coding"
    coding.mkdir(parents=True, exist_ok=True)
    (coding / "host-programs.json").write_text(
        json.dumps({"alpha": ["alpha-cli"], "beta": ["beta-cli"]}), encoding="utf-8")
    (coding / "config.json").write_text(
        json.dumps({"host": host,
                    "approved_exceptions": APPROVED}), encoding="utf-8")
    return tmp_path


def test_worker_leg_uses_approved_one_shot_scope(tmp_path, monkeypatch):
    """批准的 worker 对：hostexec 必须以 one_shot_build＋scope 放行。"""
    root = _root_with_table(tmp_path)
    calls = {}

    def fake_run(argv, **kw):
        calls["argv"] = argv
        calls["timeout"] = kw.get("timeout")
        return subprocess.CompletedProcess(argv, 0, stdout="", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    proc = hostexec.run_host_program(
        "beta-cli do {brief}", "hello", str(tmp_path), root=root,
        execution_kind="one_shot_build",
        approved_exceptions=hostexec.load_approved_exceptions(root),
    )
    assert proc.returncode == 0
    assert calls["timeout"] is not None  # 子进程必须有 timeout，不能无限等
    assert "hello" in calls["argv"]


def test_reviewer_leg_ignores_approved_scope_and_stays_role_instance(tmp_path):
    """reviewer 腿永远 role_instance：批准范围也不能让它跨宿主。"""
    with pytest.raises(hg.CrossHostError):
        hostexec.run_host_program(
            "beta-cli review", "prompt", str(tmp_path),
            root=_root_with_table(tmp_path),
            execution_kind="role_instance",  # reviewer 固定这个值
            approved_exceptions=APPROVED,
        )


def test_worker_without_scope_is_still_blocked(tmp_path):
    """默认不变成 one_shot：不传 scope 的跨宿主 worker 仍拦。"""
    with pytest.raises(hg.CrossHostError):
        hostexec.run_host_program(
            "beta-cli do", "prompt", str(tmp_path),
            root=_root_with_table(tmp_path),
            execution_kind="role_instance",
            approved_exceptions=None,
        )


def test_spawn_worker_wires_approved_scope_for_worker_only(tmp_path, monkeypatch):
    """auto._spawn_worker 走 one_shot＋scope；_spawn_reviewer 保持 role_instance。"""
    root = _root_with_table(tmp_path)
    monkeypatch.setattr(auto, "_root", lambda: root)
    monkeypatch.setattr("shutil.which", lambda p: "/usr/bin/" + p)
    seen = {}

    def fake_run(argv, **kw):
        seen["argv"] = argv
        return subprocess.CompletedProcess(argv, 0, stdout="ok", stderr="")

    monkeypatch.setattr(subprocess, "run", fake_run)
    card = {"task_id": "t1", "report_path": str(tmp_path / "rep.json"),
            "worktree": str(tmp_path), "brief": "b", "touchset": [], "ac": []}
    (tmp_path / "rep.json").write_text(json.dumps({"result": "done"}), encoding="utf-8")
    out = auto._spawn_worker(card, "beta-cli do {brief}")
    assert out == {"result": "done"}

    # reviewer 同样批准对仍拦（role_instance 不读 scope）
    rcard = {"task_id": "t1", "review_report_path": str(tmp_path / "v.json"),
             "worktree": str(tmp_path)}
    with pytest.raises(hg.CrossHostError):
        auto._spawn_reviewer(rcard, "beta-cli review {brief}")


def test_executor_does_not_import_auto_private(monkeypatch, tmp_path):
    """删掉 auto._spawn_worker 后，executor 仍能通过自身 interface 完成。"""
    monkeypatch.delattr(auto, "_spawn_worker", raising=False)
    assert not hasattr(auto, "_spawn_worker")
    import subprocess as _sp

    def fake_run(argv, **kw):
        return _sp.CompletedProcess(argv, 0, stdout="", stderr="")

    monkeypatch.setattr(_sp, "run", fake_run)
    monkeypatch.setattr("shutil.which", lambda p: "/usr/bin/" + p)
    (tmp_path / "rep.json").write_text(json.dumps({"result": "done"}), encoding="utf-8")
    card = {"task_id": "t1", "report_path": str(tmp_path / "rep.json"),
            "worktree": str(tmp_path)}
    out = executor.HostCommandExecutor("true {brief}").run(card)
    assert out == {"result": "done"}
