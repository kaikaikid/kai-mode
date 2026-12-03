# -*- coding: utf-8 -*-
"""R8 执行契约：原子 JobLock、锁内状态提交、共享快照、读命令纯读。

删除测试：删掉 JobLock/snapshot 任一，受影响的断言会直接变红——
锁退回 check-then-write 会丢并发互斥，状态移出锁会丢"解锁前提交"，
dashboard 脱离 snapshot 会与 CLI 看到不同事实。
"""
import json
import os
import shutil
import subprocess
import sys

import pytest

SCRIPTS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCRIPTS not in sys.path:
    sys.path.insert(0, SCRIPTS)

import job_runner  # noqa: E402


@pytest.fixture()
def iso_dirs(tmp_path, monkeypatch):
    state = tmp_path / "state"
    logs = tmp_path / "logs"
    jobs = tmp_path / "jobs"
    jobs.mkdir()
    monkeypatch.setattr(job_runner, "STATE_DIR", str(state))
    monkeypatch.setattr(job_runner, "LOG_DIR", str(logs))
    monkeypatch.setattr(job_runner, "JOB_DIR", str(jobs))
    return state, logs, jobs


def _write_lock(path, pid):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"pid": pid, "since": job_runner.iso()}, f)


def test_second_acquire_fails_while_first_held(iso_dirs):
    state, _, _ = iso_dirs
    first = job_runner.JobLock("demo")
    assert first.acquire() is True
    try:
        assert job_runner.JobLock("demo").acquire() is False
    finally:
        first.release()
    assert not os.path.exists(os.path.join(str(state), "demo.lock"))


def test_stale_lock_is_reclaimable(iso_dirs):
    state, _, _ = iso_dirs
    _write_lock(os.path.join(str(state), "demo.lock"), -1)  # pid<=0 必死
    assert job_runner.JobLock("demo").acquire() is True


def test_corrupt_lock_is_reclaimable(iso_dirs):
    state, _, _ = iso_dirs
    os.makedirs(str(state), exist_ok=True)
    with open(os.path.join(str(state), "demo.lock"), "w", encoding="utf-8") as f:
        f.write("{not json")
    assert job_runner.JobLock("demo").acquire() is True


def test_release_only_removes_own_lock(iso_dirs):
    state, _, _ = iso_dirs
    mine = job_runner.JobLock("demo")
    assert mine.acquire() is True
    job_runner.JobLock("demo").release()  # 没持有：绝不能删别人的锁
    assert os.path.exists(os.path.join(str(state), "demo.lock"))
    mine.release()
    assert not os.path.exists(os.path.join(str(state), "demo.lock"))


def _ok_spec(name):
    return {"name": name, "title": name,
            "command": [sys.executable, "-c", "print('hi')"],
            "timeout_sec": 60, "enabled": True}


def test_acquire_returns_false_when_retries_exhausted_without_live_holder(
    iso_dirs, monkeypatch
):
    def collide(*args, **kwargs):
        raise FileExistsError

    monkeypatch.setattr(job_runner.os, "open", collide)
    monkeypatch.setattr(job_runner.JobLock, "_live_holder", lambda self: False)
    lock = job_runner.JobLock("demo")
    assert lock.acquire() is False
    assert lock._held is False

    calls = []
    monkeypatch.setattr(
        job_runner, "execute_once", lambda spec: calls.append(spec["name"]) or (0, "")
    )
    assert job_runner.run_job(_ok_spec("demo"), force=True) == 2
    assert calls == []


def test_acquire_does_not_report_success_when_lock_write_fails(iso_dirs, monkeypatch):
    def fail_fdopen(*args, **kwargs):
        raise OSError("write failed")

    monkeypatch.setattr(job_runner.os, "fdopen", fail_fdopen)
    lock = job_runner.JobLock("demo")
    assert lock.acquire() is False
    assert lock._held is False
    assert not os.path.exists(lock.path)


@pytest.mark.parametrize(
    ("codes", "expected"),
    [([1, 0], 1), ([2, 2], 2), ([0, 0], 0), ([0, 2], 0), ([], 2)],
)
def test_catch_up_aggregates_run_job_codes(iso_dirs, monkeypatch, codes, expected):
    names = ["a", "b"]
    by_name = dict(zip(names, codes))
    jobs = {
        name: {
            "name": name,
            "schedule": {"kind": "daily", "time": "09:00"},
            "enabled": True,
        }
        for name in by_name
    }
    monkeypatch.setattr(
        job_runner, "run_job", lambda spec, force=False: by_name[spec["name"]]
    )
    assert job_runner.catch_up(jobs, force=True) == expected


@pytest.mark.parametrize(("runner_code", "expected"), [(1, 1), (2, 2), (0, 0)])
def test_manual_ps1_propagates_job_exit_code(tmp_path, runner_code, expected):
    powershell = shutil.which("powershell") or shutil.which("pwsh")
    if not powershell:
        pytest.skip("PowerShell is not available")

    scripts = tmp_path / "scripts"
    scripts.mkdir()
    shutil.copyfile(
        os.path.join(SCRIPTS, "kai-jobs-manual.ps1"),
        scripts / "kai-jobs-manual.ps1",
    )
    (scripts / "job_runner.py").write_text(
        f"raise SystemExit({runner_code})\n", encoding="utf-8"
    )
    (scripts / "jobs-dashboard.py").write_text(
        "raise SystemExit(0)\n", encoding="utf-8"
    )
    proc = subprocess.run(
        [
            powershell,
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(scripts / "kai-jobs-manual.ps1"),
            "-Job",
            "demo",
        ],
        cwd=tmp_path,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
    )
    assert proc.returncode == expected, proc.stdout + proc.stderr


def test_final_status_committed_before_unlock(iso_dirs, monkeypatch):
    """final 状态必须在锁内提交：release 时快照已是 success。"""
    _, _, _ = iso_dirs
    orig_release = job_runner.JobLock.release
    seen = {}

    def spy_release(self):
        seen["at_release"] = job_runner.read_status("tjob").get("status")
        return orig_release(self)

    monkeypatch.setattr(job_runner.JobLock, "release", spy_release)
    rc = job_runner.run_job(_ok_spec("tjob"), force=True)
    assert rc == 0
    assert seen["at_release"] == "success"
    st = job_runner.read_status("tjob")
    assert st["status"] == "success" and st["attempts"] == 1
    assert st["last_success_date"] == job_runner.today()
    assert not os.path.exists(job_runner.lock_path("tjob"))


def test_run_job_keeps_previous_success_date_on_failure(iso_dirs):
    _, _, _ = iso_dirs
    assert job_runner.run_job(_ok_spec("tjob"), force=True) == 0
    bad = _ok_spec("tjob")
    bad["command"] = [sys.executable, "-c", "import sys; sys.exit(7)"]
    bad["retry"] = {"max_retries": 0}
    assert job_runner.run_job(bad, force=True) == 1
    st = job_runner.read_status("tjob")
    assert st["status"] == "failed"
    assert st["last_success_date"] == job_runner.today()  # 失败不许清掉上次成功


def test_read_commands_are_pure_read(iso_dirs, capsys):
    """list/status 不得建目录、不得 prune 日志、不写任何文件。"""
    state, logs, jobs = iso_dirs
    assert job_runner.main(["list"]) == 0
    assert job_runner.main(["status"]) == 0
    capsys.readouterr()
    assert not os.path.exists(str(state))
    assert not os.path.exists(str(logs))
    assert list(os.listdir(str(jobs))) == []


def test_snapshot_is_shared_source_of_truth(iso_dirs):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "jobs_dashboard", os.path.join(SCRIPTS, "jobs-dashboard.py"))
    jobs_dashboard = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(jobs_dashboard)

    state, _, jobs = iso_dirs
    with open(os.path.join(str(jobs), "alpha.json"), "w", encoding="utf-8") as f:
        json.dump({"name": "alpha", "title": "A 任务",
                   "schedule": {"kind": "daily", "time": "09:00"},
                   "command": ["python", "-c", "pass"], "enabled": True}, f)
    with open(os.path.join(str(jobs), "beta.json"), "w", encoding="utf-8") as f:
        json.dump({"name": "beta", "title": "B 任务",
                   "schedule": {"kind": "daily", "time": "09:00"},
                   "command": ["python", "-c", "pass"], "enabled": True}, f)
    os.makedirs(str(state), exist_ok=True)
    with open(os.path.join(str(state), "alpha.status.json"), "w", encoding="utf-8") as f:
        json.dump({"job": "alpha", "title": "A 任务", "status": "success",
                   "last_run_at": "2026-12-03T09:00:00",
                   "last_success_at": "2026-12-03T09:00:00",
                   "attempts": 1, "exit_code": 0,
                   "message": "ok", "log": "", "schedule": {}}, f)
    snap = {r["job"]: r for r in job_runner.build_snapshot(job_runner.load_jobs())}
    assert set(snap) == {"alpha", "beta"}  # 无状态文件的 job 也必须出现
    assert snap["alpha"]["status"] == "success"
    assert snap["beta"]["status"] == "never"

    import tempfile
    dash_out = os.path.join(tempfile.gettempdir(), "jobs-dashboard-test.html")
    old_state, old_out = jobs_dashboard.STATE, jobs_dashboard.OUT
    jobs_dashboard.STATE, jobs_dashboard.OUT = str(state), dash_out
    try:
        _, rows = jobs_dashboard.render()
    finally:
        jobs_dashboard.STATE, jobs_dashboard.OUT = old_state, old_out
    got = {r["name"]: r["label"] for r in rows}
    assert got == {"alpha": "成功", "beta": "未知"}  # dashboard 与 CLI 同一份事实


def test_manual_ps1_norun_path_does_no_projection_sync():
    """-NoRun（纯读）路径永远不同步投影；同步只走显式 -SyncProjection。"""
    import re
    text = open(os.path.join(SCRIPTS, "kai-jobs-manual.ps1"), encoding="utf-8").read()
    assert "SyncProjection" in text  # 同步是显式开关，不是顺手动作
    m = re.search(r"if\s*\(\$SyncProjection\s*-and\s*\(-not\s*\$NoRun\)\)", text)
    assert m, "-NoRun 路径必须被挡在投影同步之外"
    code = [l for l in text.splitlines()
            if l.strip() and not l.strip().startswith("#")]
    sync = [l for l in code if "render-openbot" in l]
    assert len(sync) == 1, "投影同步只许有一处显式调用（注释里的说明不算）"
    sync_pos = text.find(sync[0])
    assert sync_pos > m.start(), "投影同步只许出现在显式守卫之后"
