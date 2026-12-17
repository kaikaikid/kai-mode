# -*- coding: utf-8 -*-
"""diagram_map 外部输入模板的最小回归：模板齐全、命中即出 data、未命中如实报缺口。

只读：不改夹具与模板，产物落 tmp_path。
"""
import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
SCRIPT = SKILL / "scripts" / "diagram_map.py"
FIXTURE = SKILL / "tests" / "fixtures" / "evidence.sample.json"
INPUTS = SKILL / "examples" / "external-inputs"


def _run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          capture_output=True, text=True, encoding="utf-8")


def test_check_inputs_all_templates_present():
    proc = _run("--check-inputs", str(INPUTS))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    data = json.loads(proc.stdout)
    assert data["ok"] is True
    assert data["templates"] == data["external_types"] == 32
    assert data["attrs_covered"] == data["attrs_total"]
    assert data["problems"] == []


def test_with_templates_gives_data(tmp_path):
    proc = _run("--evidence", str(FIXTURE), "--diagram", "state,gantt,db-schema",
                "--inputs", str(INPUTS), "--out", str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    data = json.loads(proc.stdout)
    assert data["with_data"] == 3 and data["external_input_used"] == 3
    for name in ("state", "gantt", "db-schema"):
        row = json.loads((tmp_path / f"{name}.json").read_text(encoding="utf-8"))
        assert row["external_input"]["provided"] is True
        assert row["data"] is not None
        assert row["unknowns"] == []


def test_without_templates_reports_gap(tmp_path):
    proc = _run("--evidence", str(FIXTURE), "--diagram", "state,gantt,db-schema",
                "--out", str(tmp_path))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    data = json.loads(proc.stdout)
    assert data["with_data"] == 0 and data["external_input_used"] == 0
    row = json.loads((tmp_path / "state.json").read_text(encoding="utf-8"))
    assert row["external_input"]["provided"] is False
    assert row["data"] is None
    reasons = [u.get("reason") for u in row["unknowns"] if isinstance(u, dict)]
    assert "needs-evidence-outside-code" in reasons
