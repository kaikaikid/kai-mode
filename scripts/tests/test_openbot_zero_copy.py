# -*- coding: utf-8 -*-
"""openbot-zero-copy: junction layout passes; real copies and unregistered local skills fail."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "scripts" / "openbot-zero-copy.py"


def _load():
    spec = importlib.util.spec_from_file_location("openbot_zero_copy", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _repo(tmp_path):
    root = tmp_path / "repo"
    (root / "docs").mkdir(parents=True)
    canon = {"retired_terms": [], "scan_roots": [], "exempt": [], "canon_text_ext": [".md"]}
    (root / "docs" / "canon.json").write_text(json.dumps(canon, ensure_ascii=False), encoding="utf-8")
    (root / "registry.json").write_text(
        json.dumps({"skills": [{"name": "gold"}, {"name": "staff"}]}, ensure_ascii=False),
        encoding="utf-8")
    (root / "docs" / "openbot-local-skills.md").write_text(
        "# wl\n\n- `local-only`\n", encoding="utf-8")
    return root


def _agent(root, name, layout):
    """layout: {face/skill: kind} with kind in junction/link/symlink/real."""
    import os
    base = root / "agents" / name
    (base / ".claude" / "skills").mkdir(parents=True, exist_ok=True)
    for rel, kind in layout.items():
        d = base / rel
        if kind == "real":
            d.mkdir(parents=True, exist_ok=True)
            (d / "SKILL.md").write_text("# x\n", encoding="utf-8")
        elif kind in ("junction", "link", "symlink"):
            if os.name == "nt" and kind in ("junction", "link"):
                import subprocess
                subprocess.run(["cmd", "/c", "mklink", "/J", str(d), str(base)],
                               capture_output=True, check=False)
            else:
                d.symlink_to(base, target_is_directory=True)
    return base


def test_all_junction_passes(tmp_path):
    root = _repo(tmp_path)
    _agent(root, "agent-1", {".claude/skills/gold": "junction"})
    mod = _load()
    r = mod.audit(str(root), str(root / "agents"), ["agent-1"])
    assert r["ok"] and r["checked"] == 1, r


def test_real_copy_fails(tmp_path):
    root = _repo(tmp_path)
    _agent(root, "agent-1", {".claude/skills/gold": "real"})
    mod = _load()
    r = mod.audit(str(root), str(root / "agents"), ["agent-1"])
    assert not r["ok"] and any("gold" in v for v in r["violations"])


def test_registered_local_only_is_not_a_violation(tmp_path):
    root = _repo(tmp_path)
    _agent(root, "agent-1", {".claude/skills/local-only": "real"})
    mod = _load()
    r = mod.audit(str(root), str(root / "agents"), ["agent-1"])
    assert r["ok"] and not r["unaccounted_local"] and r["registered_local"] == ["agent-1/.claude/skills/local-only"], r


def test_unregistered_local_only_is_reported(tmp_path):
    root = _repo(tmp_path)
    _agent(root, "agent-1", {".claude/skills/mystery": "real"})
    mod = _load()
    r = mod.audit(str(root), str(root / "agents"), ["agent-1"])
    assert r["ok"] and r["unaccounted_local"] == ["agent-1/.claude/skills/mystery"], r
