# -*- coding: utf-8 -*-
"""看板脚本：按项目仓根与配置落卡片；找不到仓就报缺件，不猜目录。"""

import argparse
import importlib.util
import json
import os
import subprocess
import sys

import pytest

SCRIPT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                      "handoff-board.py")


def run(args, cwd):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    env.pop("KAI_REPO_ROOT", None)
    return subprocess.run([sys.executable, SCRIPT, *args], cwd=cwd, capture_output=True,
                          text=True, encoding="utf-8", errors="replace", env=env)


def make_repo(tmp_path, handoff_dir=None):
    repo = tmp_path / "repo"
    (repo / ".ai").mkdir(parents=True)
    cfg = {"schema": 3, "paths": {"handoff_dir": handoff_dir or "handoff"}}
    (repo / ".ai" / "kai-mode.project.json").write_text(
        json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    (repo / (handoff_dir or "handoff") / "60-board" / "open").mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    return repo


def test_new_card_uses_project_handoff_dir(tmp_path):
    repo = make_repo(tmp_path, handoff_dir="records/handoff")
    p = run(["new", "--title", "冒烟", "--ticket", "#1", "--role", "engineer"], repo)
    assert p.returncode == 0, p.stderr
    cards = list((repo / "records/handoff/60-board/open").glob("*.md"))
    assert len(cards) == 1
    text = cards[0].read_text(encoding="utf-8")
    assert 'ticket: "#1"' in text  # 不加引号会被 YAML 当注释吞掉
    q = run(["list"], repo)
    assert q.returncode == 0
    assert "票=#1" in q.stdout


def test_no_repo_root_is_reported(tmp_path):
    plain = tmp_path / "plain"
    plain.mkdir()
    p = run(["list"], plain)
    assert p.returncode == 2
    assert "找不到项目仓" in p.stderr


def _load_module(repo):
    spec = importlib.util.spec_from_file_location("handoff_board_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    mod.ROOT = str(repo)
    mod.BOARD = str(repo / "handoff" / "60-board")
    return mod


def _make_sync_repo(tmp_path, platform="github", repo="o/r"):
    root = make_repo(tmp_path)
    cfg = {"schema": 3, "paths": {"handoff_dir": "handoff"},
           "issue": {"platform": platform, "repo": repo if platform == "github" else None}}
    (root / ".ai" / "kai-mode.project.json").write_text(
        json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    return root


def _write_card(mod, repo, state, **fields):
    base = {"id": "20261218-01", "slot": "60-board", "type": "task", "ticket": "-",
            "title": "t", "state": state, "role": "engineer", "persona": "engineer",
            "created_at": "2026-12-18 10:00", "claimed_by": "-", "claimed_at": "-",
            "closed_at": "-", "outcome": "-"}
    base.update(fields)
    d = repo / "handoff" / "60-board" / state
    d.mkdir(parents=True, exist_ok=True)
    cid = base["id"]
    fn = f"{cid[:4]}-{cid[4:6]}-{cid[6:8]}-{cid.split('-')[1]}-{base['type']}.md"
    p = d / fn
    p.write_text(mod.fm_write(base), encoding="utf-8")
    return p


def test_github_sync_new_claim_close(tmp_path, monkeypatch):
    repo = _make_sync_repo(tmp_path)
    mod = _load_module(repo)
    calls = []

    def fake_gh(args, cwd, timeout=60):
        calls.append(list(args))
        if args[:2] == ["issue", "create"]:
            return 0, "https://github.com/o/r/issues/123\n", ""
        return 0, "", ""

    monkeypatch.setattr(mod, "_gh", fake_gh)
    out = mod.cmd_new(argparse.Namespace(title="同步测试", ticket="-", type="task",
                                         role="engineer", persona="engineer"))
    assert "GitHub #123 已同步开票" in out
    cards = list((repo / "handoff/60-board/open").glob("*.md"))
    assert len(cards) == 1
    text = cards[0].read_text(encoding="utf-8")
    assert 'ticket: "#123"' in text
    assert calls[0][:5] == ["issue", "create", "--repo", "o/r", "--title"]
    cid = mod.fm_read(str(cards[0]))["id"]

    out = mod.cmd_claim(argparse.Namespace(id=cid, by="reinhardt"))
    assert "已同步认领" in out
    assert calls[-1] == ["issue", "edit", "123", "--repo", "o/r", "--add-assignee", "@me"]
    moved = list((repo / "handoff/60-board/claimed").glob("*.md"))
    assert len(moved) == 1 and mod.fm_read(str(moved[0]))["state"] == "claimed"

    out = mod.cmd_close(argparse.Namespace(id=cid, outcome="已修好"))
    assert "已同步关票" in out
    assert any(c[:3] == ["issue", "comment", "123"] and "--body" in c for c in calls)
    assert ["issue", "close", "123", "--repo", "o/r"] in calls
    done = list((repo / "handoff/60-board/done").glob("*.md"))
    assert len(done) == 1
    fm = mod.fm_read(str(done[0]))
    assert fm["state"] == "done" and fm["outcome"] == "已修好"


def test_github_failure_leaves_local_card_untouched(tmp_path, monkeypatch):
    repo = _make_sync_repo(tmp_path)
    mod = _load_module(repo)
    monkeypatch.setattr(mod, "_gh", lambda args, cwd, timeout=60: (1, "", "boom"))
    with pytest.raises(mod.SyncError):
        mod.cmd_new(argparse.Namespace(title="会失败", ticket="-", type="task",
                                       role="engineer", persona="engineer"))
    assert not list((repo / "handoff/60-board/open").glob("*.md"))

    p = _write_card(mod, repo, "claimed", id="20261218-02", ticket="#7", title="关票失败")
    with pytest.raises(mod.SyncError):
        mod.cmd_close(argparse.Namespace(id="20261218-02", outcome="完成"))
    assert p.exists()  # 远端失败，本地不能先落 done


def test_none_platform_uses_local_board_only(tmp_path, monkeypatch):
    repo = _make_sync_repo(tmp_path, platform="none")
    mod = _load_module(repo)

    def must_not_call(args, cwd, timeout=60):
        raise AssertionError("platform=none 不应调用 gh")

    monkeypatch.setattr(mod, "_gh", must_not_call)
    out = mod.cmd_new(argparse.Namespace(title="本地热修", ticket="-", type="task",
                                         role="engineer", persona="engineer"))
    assert "GitHub" not in out
    cards = list((repo / "handoff/60-board/open").glob("*.md"))
    assert len(cards) == 1 and "ticket: -" in cards[0].read_text(encoding="utf-8")
    rec = mod.cmd_reconcile(argparse.Namespace(limit=20))
    assert "只用本地看板" in rec


def test_close_preserves_card_body(tmp_path, monkeypatch):
    repo = _make_sync_repo(tmp_path, platform="none")
    mod = _load_module(repo)
    p = _write_card(mod, repo, "claimed", id="20261218-09", ticket="-", title="保正文")
    body_before = p.read_text(encoding="utf-8").split("---", 2)[2]
    p.write_text(p.read_text(encoding="utf-8") + "\n动作：保正文专有行\n", encoding="utf-8")
    body_before = p.read_text(encoding="utf-8").split("---", 2)[2]
    mod.cmd_close(argparse.Namespace(id="20261218-09", outcome="已完成", allow_open=False))
    done = list((repo / "handoff/60-board/done").glob("*.md"))
    assert len(done) == 1
    done_text = done[0].read_text(encoding="utf-8")
    assert "动作：保正文专有行" in done_text
    assert done_text.split("---", 2)[2].strip() == body_before.strip()


def test_allow_open_aligns_only_when_github_closed(tmp_path, monkeypatch):
    repo = _make_sync_repo(tmp_path)
    mod = _load_module(repo)
    p = _write_card(mod, repo, "open", id="20261218-10", ticket="#56", title="历史对齐")
    state = {"value": "OPEN"}

    def fake_gh(args, cwd, timeout=60):
        if args[:2] == ["issue", "view"]:
            return 0, json.dumps({"number": 56, "state": state["value"]}), ""
        return 0, "", ""

    monkeypatch.setattr(mod, "_gh", fake_gh)
    # GitHub 还开着：--allow-open 也拒绝，卡片留在 open/
    try:
        mod.cmd_close(argparse.Namespace(id="20261218-10", outcome="对齐", allow_open=True))
        raise AssertionError("GitHub 未关时应拒绝")
    except mod.SyncError as e:
        assert "尚未关闭" in str(e)
    assert p.exists()
    # GitHub 已关：放行，认领时间不伪造
    state["value"] = "CLOSED"
    out = mod.cmd_close(argparse.Namespace(id="20261218-10", outcome="历史对齐关闭",
                                           allow_open=True))
    assert "历史对齐" in out
    done = list((repo / "handoff/60-board/done").glob("*.md"))
    assert len(done) == 1
    fm = mod.fm_read(str(done[0]))
    assert fm["state"] == "done" and fm["claimed_by"] == "-" and fm["claimed_at"] == "-"


def test_reconcile_reports_three_drift_classes(tmp_path, monkeypatch):
    repo = _make_sync_repo(tmp_path)
    mod = _load_module(repo)
    _write_card(mod, repo, "open", id="20261218-01", ticket="#1", title="一致")
    _write_card(mod, repo, "done", id="20261218-02", ticket="#2", title="状态不一致")
    _write_card(mod, repo, "open", id="20261218-03", ticket="#99", title="卡有票无")
    _write_card(mod, repo, "open", id="20261218-04", ticket="-", title="未开票")
    _write_card(mod, repo, "archive", id="20261218-05", ticket="#3", title="已归档一致",
                closed_at="2026-12-01 10:00")
    issues = [
        {"number": 1, "title": "一致", "state": "OPEN"},
        {"number": 2, "title": "状态不一致", "state": "OPEN"},
        {"number": 3, "title": "已归档一致", "state": "CLOSED"},
        {"number": 4, "title": "票有卡无", "state": "OPEN"},
    ]
    monkeypatch.setattr(mod, "_gh", lambda args, cwd, timeout=60:
                        (0, json.dumps(issues, ensure_ascii=False), ""))
    out = mod.cmd_reconcile(argparse.Namespace(limit=20))
    assert "issue 有卡无：1 张（open 1 / closed 0）" in out
    assert "#4 [OPEN] 票有卡无" in out
    assert "卡有 issue 无：1 张" in out
    assert "卡片 20261218-03 ticket=#99 state=open" in out
    assert "状态不一致：1 张" in out
    assert "#2 卡片 20261218-02 在 done/，issue 是 OPEN" in out
    assert "未开票的本地卡（ticket=-，open/claimed）：1 张" in out
