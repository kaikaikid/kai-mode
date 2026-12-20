# -*- coding: utf-8 -*-
"""kai-team-align-check：活文档零退役名；标记行与 allowlist 豁免；roster 必须跟 registry 对账。"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "kai-team-align-check.py"
AGENT_ID = "agent-11111111-2222-3333-4444-555555555555"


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
    if roster:
        (root / "teams" / "roster.md").write_text(
            f"状态正本：`adapters/role-person-ids.json`。在岗甲 `{AGENT_ID}`\n", encoding="utf-8")
    for rel, text in (files or {}).items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return root, reg_path


def test_clean_docs_pass(tmp_path):
    root, reg = _repo(tmp_path, files={"TEAM.md": "名单见 teams/roster.md。\n"})
    assert _load().audit(str(root), str(reg))["ok"]


def test_retired_name_fails(tmp_path):
    root, reg = _repo(tmp_path, files={"TEAM.md": "退场乙负责记忆。\n"})
    report = _load().audit(str(root), str(reg))
    assert not report["ok"]
    assert report["violations"][0]["kind"] == "retired-name"


def test_marker_line_passes(tmp_path):
    root, reg = _repo(tmp_path, files={"TEAM.md": "退场乙（旧任） <!-- canon:allow-retired -->\n"})
    assert _load().audit(str(root), str(reg))["ok"]


def test_allowlisted_file_passes(tmp_path):
    root, reg = _repo(tmp_path, files={"stop-ledger.md": "退场乙的历史条目。\n"})
    report = _load().audit(str(root), str(reg))
    assert report["ok"]
    assert report["allowlisted"] and report["allowlisted"][0]["reason"]


def test_roster_missing_agent_fails(tmp_path):
    root, reg = _repo(tmp_path, roster=False)
    (root / "teams" / "roster.md").write_text(
        "状态正本：`adapters/role-person-ids.json`，但还没同步新 agent。\n", encoding="utf-8")
    report = _load().audit(str(root), str(reg))
    assert not report["ok"]
    assert any(v["kind"] == "roster-missing-agent" for v in report["violations"])


def test_team_stale_count_fails(tmp_path):
    root, reg = _repo(tmp_path, files={"TEAM.md": "## 五常驻\n"})
    report = _load().audit(str(root), str(reg))
    assert not report["ok"]
    assert any(v["kind"] == "stale-count" for v in report["violations"])
