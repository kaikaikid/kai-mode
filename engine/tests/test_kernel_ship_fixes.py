# -*- coding: utf-8 -*-
"""内核收口修复回归：
K-1 verdict defects 形状归一（dict[] 不再炸 join）；
K-2 no_commit 票面 ship 代提交收口；
K-3 push 退出码假阴性对账 + run 分支缺失按已发货收账。
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
CODING = REPO / "engine" / "coding_main.py"
sys.path.insert(0, str(REPO / "engine"))

from coding import worktree as wt  # noqa: E402

PY = sys.executable


def cli(root: Path, *args: str, expect: int = 0) -> subprocess.CompletedProcess:
    r = subprocess.run([PY, str(CODING), *args], cwd=str(root), capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    assert r.returncode == expect, (
        f"{args} -> rc={r.returncode} (expected {expect})\nSTDOUT:\n{r.stdout}\nSTDERR:\n{r.stderr}")
    return r


def git(root: Path, *args: str, expect: int = 0) -> subprocess.CompletedProcess:
    r = subprocess.run(["git", *args], cwd=str(root), capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    assert r.returncode == expect, f"git {args} -> rc={r.returncode}\n{r.stderr}"
    return r


def setup_ship_repo(tmp_path: Path, run_id: str) -> Path:
    """主干仓 + bare origin，main 上一个基线提交。"""
    root = tmp_path / "repo"
    root.mkdir()
    git(root, "init", "-b", "main")
    git(root, "config", "user.email", "kai-test@example.invalid")
    git(root, "config", "user.name", "kai-test")
    (root / "a.txt").write_text("base\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-m", "base")
    bare = tmp_path / "origin.git"
    subprocess.run(["git", "init", "--bare", str(bare)], check=True, capture_output=True)
    git(root, "remote", "add", "origin", str(bare))
    git(root, "push", "origin", "main")
    return root


def write_state(root: Path, run_id: str, *, worktree: str | None = None,
                tasks: list[dict] | None = None) -> Path:
    d = root / ".coding" / "runs" / run_id
    d.mkdir(parents=True, exist_ok=True)
    state = {
        "run_id": run_id, "phase": "closing", "issue": "#1 kernel fixes",
        "priority": "normal", "fleet_id": "host-1", "ship_limit": 1, "crew_limit": 5,
        "base_branch": "main", "branch": f"travel/{run_id}", "worktree": worktree or "",
        "can_ship": True,
        "gates": {"g0": "approved", "g1": "skipped", "g2": "pending"},
        "tasks": tasks or [{"id": "t1", "title": "t1", "brief": "do t1", "tier": "light",
                            "deps": [], "touchset": ["t1.py"], "ac": ["t1 ok"], "ui": False,
                            "status": "accepted", "attempts": 0, "session_id": None}],
        "sessions": [],
        "resume": {"last_accepted": "t1", "next_action": "ship"},
    }
    p = d / "state.json"
    p.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    return p


# --- K-1：verdict defects 形状归一 -------------------------------------------------

def test_verdict_dict_defects_are_normalized(tmp_path: Path):
    root = tmp_path / "ws"
    root.mkdir()
    run = "r-def"
    d = root / ".coding" / "runs" / run
    d.mkdir(parents=True)
    state = {
        "run_id": run, "phase": "reviewing", "issue": "#2",
        "priority": "normal", "fleet_id": "host-1", "ship_limit": 1, "crew_limit": 5,
        "base_branch": "main", "branch": f"travel/{run}", "worktree": str(root),
        "gates": {"g0": "approved", "g1": "skipped", "g2": "pending"},
        "tasks": [{"id": "t1", "title": "t1", "brief": "x", "tier": "light", "deps": [],
                   "touchset": [], "ac": [], "ui": False, "status": "review",
                   "attempts": 0, "session_id": None}],
        "sessions": [],
        "resume": {"last_accepted": None, "next_action": "review"},
    }
    (d / "state.json").write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
    vf = root / "v.json"
    vf.write_text(json.dumps({
        "verdict": "return",
        "defects": [
            {"id": "AC1", "severity": "high", "description": "缺验收截图"},
            {"title": "AC2", "reason": "报告与 diff 不符"},
            "纯文本缺陷",
        ],
        "reason": "返工",
    }, ensure_ascii=False), encoding="utf-8")
    cli(root, "verdict", run, "t1", "--file", str(vf))
    s = json.loads((d / "state.json").read_text(encoding="utf-8"))
    t = s["tasks"][0]
    assert t["status"] == "returned"
    assert t["defects"] == "AC1: 缺验收截图; AC2: 报告与 diff 不符; 纯文本缺陷"
    assert t["review"]["defects"][0] == "AC1: 缺验收截图"


# --- K-2：no_commit 票面 ship 代提交 -----------------------------------------------

def test_ship_no_commit_ticket_commits_on_behalf(tmp_path: Path):
    root = setup_ship_repo(tmp_path, "r-nc")
    wtdir = tmp_path / "wt"
    git(root, "worktree", "add", str(wtdir), "-b", "travel/r-nc")
    (wtdir / "a.txt").write_text("worker change\n", encoding="utf-8")
    (wtdir / "b.txt").write_text("untracked artifact\n", encoding="utf-8")
    write_state(root, "r-nc", worktree=str(wtdir),
                tasks=[{"id": "t1", "title": "t1", "brief": "不提交", "tier": "light",
                        "deps": [], "touchset": ["a.txt"], "ac": [], "ui": False,
                        "commit_policy": "no_commit",
                        "status": "accepted", "attempts": 0, "session_id": None}])
    cli(root, "gate", "r-nc", "g2", "approve")
    log = git(root, "log", "main", "--oneline", "-3").stdout
    assert "merge travel/r-nc" in log
    branch_tip = git(root, "log", "travel/r-nc", "--oneline", "-1").stdout
    assert "commit on behalf" in branch_tip
    s = json.loads((root / ".coding" / "runs" / "r-nc" / "state.json").read_text(encoding="utf-8"))
    assert s["gates"]["g2"] == "approved" and s["phase"] == "done"


def test_ship_dirty_without_no_commit_policy_still_fails(tmp_path: Path):
    root = setup_ship_repo(tmp_path, "r-dirty")
    wtdir = tmp_path / "wt"
    git(root, "worktree", "add", str(wtdir), "-b", "travel/r-dirty")
    (wtdir / "a.txt").write_text("worker change\n", encoding="utf-8")
    write_state(root, "r-dirty", worktree=str(wtdir))
    cli(root, "gate", "r-dirty", "g2", "approve", expect=1)
    s = json.loads((root / ".coding" / "runs" / "r-dirty" / "state.json").read_text(encoding="utf-8"))
    assert s["phase"] == "blocked" and s["blocked_reason"] == "ship_failed"


# --- K-3：push 假阴性对账 + 分支缺失收账 -------------------------------------------

def test_push_matches_remote_reconciles(tmp_path: Path):
    root = setup_ship_repo(tmp_path, "r-push")
    assert wt.push_matches_remote("main", root), "同步后对账应为真"
    (root / "a.txt").write_text("local only\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-m", "local ahead")
    assert not wt.push_matches_remote("main", root), "本地领先未推送时对账应为假"


def test_ship_missing_branch_accounts_as_shipped(tmp_path: Path):
    root = setup_ship_repo(tmp_path, "r-gone")
    write_state(root, "r-gone", worktree="")
    cli(root, "gate", "r-gone", "g2", "approve")
    s = json.loads((root / ".coding" / "runs" / "r-gone" / "state.json").read_text(encoding="utf-8"))
    assert s["phase"] == "done" and s["gates"]["g2"] == "approved"
    local = git(root, "rev-parse", "main").stdout.strip()
    remote = git(root, "rev-parse", "origin/main").stdout.strip()
    assert local == remote
