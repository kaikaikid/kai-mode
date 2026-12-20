# -*- coding: utf-8 -*-
"""kai-team-align-check：活文档零退役名；标记行与 allowlist 豁免；roster 跟 registry 对账；
在册覆盖/席位计数/歧义退役/旧头衔四守卫（align-02）正负例。"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "kai-team-align-check.py"
AGENT_ID = "agent-11111111-2222-3333-4444-555555555555"
ACTIVE_COVER = "在岗甲 active1\n"


def _load():
    spec = importlib.util.spec_from_file_location("kai_team_align_check", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _repo(tmp_path, files=None, roster=True):
    root = tmp_path / "kai-team"
    (root / "teams").mkdir(parents=True)
    registry = {
        "entries": [
            {"person_role_id": "active1", "display_name": "在岗甲",
             "openbot_agent_id": AGENT_ID, "status": "active"},
            {"person_role_id": "old1", "display_name": "退场乙",
             "openbot_agent_id": None, "status": "retired"},
        ]
    }
    reg_path = tmp_path / "role-person-ids.json"
    reg_path.write_text(json.dumps(registry, ensure_ascii=False), encoding="utf-8")
    # coverage guard: 在册条目须在四份活文档各出现一次，fixture 默认四份齐全
    for rel in ("TEAM.md", "kai-mode-tool-map.md", "permission-matrix.md"):
        (root / rel).write_text(ACTIVE_COVER, encoding="utf-8")
    if roster:
        (root / "teams" / "roster.md").write_text(
            f"状态正本：`adapters/role-person-ids.json`。在岗甲 `{AGENT_ID}`\n", encoding="utf-8")
    for rel, text in (files or {}).items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return root, reg_path


def test_clean_docs_pass(tmp_path):
    root, reg = _repo(tmp_path, files={"TEAM.md": "在岗甲 active1，当前在册一席。\n"})
    assert _load().audit(str(root), str(reg))["ok"]


def test_retired_name_fails(tmp_path):
    root, reg = _repo(tmp_path, files={"TEAM.md": "在岗甲 active1。退场乙负责记忆。\n"})
    report = _load().audit(str(root), str(reg))
    assert not report["ok"]
    assert any(v["kind"] == "retired-name" for v in report["violations"])


def test_marker_line_passes(tmp_path):
    root, reg = _repo(tmp_path, files={
        "TEAM.md": "在岗甲 active1。退场乙（旧任） <!-- canon:allow-retired -->\n"})
    assert _load().audit(str(root), str(reg))["ok"]


def test_allowlisted_file_passes(tmp_path):
    root, reg = _repo(tmp_path, files={"stop-ledger.md": "退场乙的历史条目。\n"})
    report = _load().audit(str(root), str(reg))
    assert report["ok"]
    assert report["allowlisted"] and report["allowlisted"][0]["reason"]


def test_roster_missing_agent_fails(tmp_path):
    root, reg = _repo(tmp_path, roster=False)
    (root / "teams" / "roster.md").write_text(
        "状态正本：`adapters/role-person-ids.json`。在岗甲，但还没同步新 agent。\n", encoding="utf-8")
    report = _load().audit(str(root), str(reg))
    assert not report["ok"]
    assert any(v["kind"] == "roster-missing-agent" for v in report["violations"])


def test_team_stale_count_fails(tmp_path):
    root, reg = _repo(tmp_path, files={"TEAM.md": "在岗甲 active1。## 五常驻\n"})
    report = _load().audit(str(root), str(reg))
    assert not report["ok"]
    assert any(v["kind"] == "stale-count" for v in report["violations"])


def test_coverage_missing_fails(tmp_path):
    root, reg = _repo(tmp_path, files={"kai-mode-tool-map.md": "（未提及任何在册条目）\n"})
    report = _load().audit(str(root), str(reg))
    assert not report["ok"]
    assert any(v["kind"] == "coverage-missing" and v["file"] == "kai-mode-tool-map.md"
               for v in report["violations"])


def test_coverage_missing_file_fails(tmp_path):
    root, reg = _repo(tmp_path)
    (root / "permission-matrix.md").unlink()
    report = _load().audit(str(root), str(reg))
    assert not report["ok"]
    assert any(v["kind"] == "coverage-missing-file" for v in report["violations"])


def test_seat_count_mismatch_anywhere_fails(tmp_path):
    root, reg = _repo(tmp_path, files={"kai-mode-tool-map.md": "在岗甲 active1。共三席。\n"})
    report = _load().audit(str(root), str(reg))
    assert not report["ok"]
    assert any(v["kind"] == "stale-count" for v in report["violations"])


def test_ambiguous_retired_fails(tmp_path):
    root, reg = _repo(tmp_path, files={"TEAM.md": "在岗甲 active1。原在岗甲已退役。\n"})
    report = _load().audit(str(root), str(reg))
    assert not report["ok"]
    assert any(v["kind"] == "ambiguous-retired" for v in report["violations"])


def test_ambiguous_retired_marked_passes(tmp_path):
    root, reg = _repo(tmp_path, files={
        "TEAM.md": "在岗甲 active1。原在岗甲已退役（交接行） <!-- canon:allow-retired -->\n"})
    assert _load().audit(str(root), str(reg))["ok"]


def test_old_title_fails(tmp_path):
    root, reg = _repo(tmp_path, files={
        "permission-matrix.md": "在岗甲 active1。参谋长现行负责方案。\n"})
    report = _load().audit(str(root), str(reg))
    assert not report["ok"]
    assert any(v["kind"] == "old-title" for v in report["violations"])


def test_old_title_marked_passes(tmp_path):
    root, reg = _repo(tmp_path, files={
        "permission-matrix.md": "在岗甲 active1。旧称参谋长（历史） <!-- canon:allow-retired -->\n"})
    assert _load().audit(str(root), str(reg))["ok"]


def test_current_title_counselor_passes(tmp_path):
    """v5 改名后参谋是现行词：fixture 里参谋现行表述不报 old-title，参谋长仍报（见 test_old_title_fails）。"""
    root, reg = _repo(tmp_path, files={
        "permission-matrix.md": "在岗甲 active1。参谋现行负责方案核对。\n"})
    report = _load().audit(str(root), str(reg))
    assert report["ok"]
    assert not any(v["kind"] == "old-title" for v in report["violations"])
