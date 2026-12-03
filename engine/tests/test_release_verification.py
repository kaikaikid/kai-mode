"""R11: release verification is injectable and G2-bound, without changing ship semantics."""
from __future__ import annotations

import json
from pathlib import Path

from engine.coding import cli, release_verification


def test_default_framework_root_resolves_repo_gate(tmp_path, monkeypatch):
    (tmp_path / ".coding").mkdir()
    (tmp_path / ".coding" / "local-deploy.json").write_text("{}", encoding="utf-8")
    seen = {}

    def runner(argv, cwd):
        seen["script"] = Path(argv[1])
        return {"rc": 0, "stdout": "", "stderr": ""}

    rec = release_verification.verify(tmp_path, runner=runner)
    assert seen["script"] == Path(__file__).resolve().parents[2] / "scripts" / "local-release-gate.py"
    assert seen["script"].is_file()
    assert rec["decision"] == "pass"


def test_release_verification_missing_config_is_not_applicable(tmp_path):
    rec = release_verification.verify(tmp_path,
                                      kai_mode_root=tmp_path.parent)
    assert rec["decision"] == "not_applicable"


def test_release_verification_missing_script_blocks_when_configured(tmp_path):
    (tmp_path / ".coding").mkdir()
    (tmp_path / ".coding" / "local-deploy.json").write_text("{}", encoding="utf-8")
    rec = release_verification.verify(tmp_path, kai_mode_root=tmp_path / "missing-framework")
    assert rec["decision"] == "block"
    assert rec["reason"] == "release gate script missing"


def test_release_verification_receipt_binds_head_and_blocks(tmp_path):
    (tmp_path / ".coding").mkdir()
    (tmp_path / ".coding" / "local-deploy.json").write_text("{}", encoding="utf-8")
    gate_root = tmp_path.parent
    (gate_root / "scripts").mkdir(exist_ok=True)
    (gate_root / "scripts" / "local-release-gate.py").write_text("# stub", encoding="utf-8")
    rec = release_verification.verify(
        tmp_path,
        runner=lambda argv, cwd: {"rc": 1, "stdout": "", "stderr": "failed"},
        kai_mode_root=gate_root,
    )
    assert rec["decision"] == "block"
    assert "head" in rec and "config" in rec
