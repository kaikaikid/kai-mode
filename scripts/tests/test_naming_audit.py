# -*- coding: utf-8 -*-
"""naming-audit：正例零命中；旧词／AI 称团长／宿主私有化三类反例必须红。"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "naming-audit.py"


def _load():
    spec = importlib.util.spec_from_file_location("naming_audit", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _repo(tmp_path, retired=("会长",), files=None):
    root = tmp_path / "repo"
    (root / "docs").mkdir(parents=True)
    canon = {
        "retired_terms": list(retired),
        "scan_roots": ["docs"],
        "exempt": [],
        "canon_text_ext": [".md"],
    }
    (root / "docs" / "canon.json").write_text(json.dumps(canon, ensure_ascii=False), encoding="utf-8")
    (root / "GLOSSARY.md").write_text("# GLOSSARY\n", encoding="utf-8")
    for rel, text in (files or {}).items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return root


def test_clean_repo_passes(tmp_path):
    root = _repo(tmp_path, files={"docs/a.md": "团长在群里。\n"})
    assert _load().audit(str(root))["ok"]


def test_old_term_hit_fails(tmp_path):
    root = _repo(tmp_path, files={"docs/a.md": "会长说。\n"})
    report = _load().audit(str(root))
    assert not report["ok"]
    assert report["violations"][0]["class"] == "old-term"


def test_ai_called_leader_fails(tmp_path):
    root = _repo(tmp_path, retired=(), files={"docs/a.md": "项目团长负责。\n"})
    report = _load().audit(str(root))
    assert not report["ok"]
    assert report["violations"][0]["class"] == "ai-called-leader"


def test_host_private_worktree_fails(tmp_path):
    root = _repo(tmp_path, retired=())
    (root / ".claude" / "worktrees").mkdir(parents=True)
    report = _load().audit(str(root))
    assert not report["ok"]
    assert any(v["class"] == "host-private-asset" for v in report["violations"])


def test_allow_retired_line_is_exempt(tmp_path):
    root = _repo(tmp_path, files={"docs/a.md": "旧名会长退役。 <!-- canon:allow-retired -->\n"})
    assert _load().audit(str(root))["ok"]
