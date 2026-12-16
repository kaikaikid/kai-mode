# -*- coding: utf-8 -*-
"""牧师病历 JSONL：追加可整批读回、字段齐；缺字段判红。"""
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "record.py"


def _run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          capture_output=True, text=True, encoding="utf-8")


def test_append_and_check_roundtrip(tmp_path):
    run_dir = tmp_path / "run-01"
    for i in (1, 2):
        proc = _run("append", "--run-dir", str(run_dir), "--goal", f"目标{i}",
                    "--action", f"动作{i}", "--basis", "依据X", "--rollback", "git checkout -- x")
        assert proc.returncode == 0, proc.stdout + proc.stderr
    path = run_dir / "medical.jsonl"
    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    assert len(lines) == 2
    for row in lines:
        assert set(row) == {"goal", "action", "basis", "rollback", "time"}
        assert row["time"]
    proc = _run("check", "--run-dir", str(run_dir))
    assert proc.returncode == 0
    assert "2 行" in proc.stdout


def test_missing_field_is_red(tmp_path):
    run_dir = tmp_path / "run-02"
    run_dir.mkdir()
    path = run_dir / "medical.jsonl"
    path.write_text(json.dumps({"goal": "g", "action": "a", "rollback": "r", "time": "t"}) + "\n",
                    encoding="utf-8")
    proc = _run("check", "--run-dir", str(run_dir))
    assert proc.returncode == 1
    assert "basis" in proc.stdout


def test_empty_record_is_red(tmp_path):
    run_dir = tmp_path / "run-03"
    run_dir.mkdir()
    (run_dir / "medical.jsonl").write_text("", encoding="utf-8")
    assert _run("check", "--run-dir", str(run_dir)).returncode == 1
