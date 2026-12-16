# -*- coding: utf-8 -*-
"""牧师病历 JSONL：追加可整批读回、字段齐；缺字段判红。"""
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "record.py"

VALID_RX = {
    "schema": "kai-mode-prescription/1",
    "goal": "清一处死指针",
    "actions": [{"target": "x.md", "action": "改路径"}],
    "basis": ["依据"],
    "rollback": "git checkout -- x.md",
    "forbidden": ["不动其它文件"],
    "approved_by": "human:kaikaikid",
    "approved": "2026-12-17",
}


def _rx(tmp_path):
    path = tmp_path / "rx.json"
    path.write_text(json.dumps(VALID_RX, ensure_ascii=False), encoding="utf-8")
    return str(path)


def _run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *args],
                          capture_output=True, text=True, encoding="utf-8")


def test_append_and_check_roundtrip(tmp_path):
    run_dir = tmp_path / "run-01"
    rx = _rx(tmp_path)
    for i in (1, 2):
        proc = _run("append", "--run-dir", str(run_dir), "--goal", f"目标{i}",
                    "--action", f"动作{i}", "--basis", "依据X", "--rollback", "git checkout -- x",
                    "--prescription", rx, "--target", "x.md")
        assert proc.returncode == 0, proc.stdout + proc.stderr
    path = run_dir / "medical.jsonl"
    lines = [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]
    assert len(lines) == 2
    for row in lines:
        assert set(row) == {"goal", "action", "basis", "rollback", "time", "prescription", "target"}
        assert row["time"]
    proc = _run("check", "--run-dir", str(run_dir))
    assert proc.returncode == 0
    assert "2 行" in proc.stdout


def test_missing_field_is_red(tmp_path):
    run_dir = tmp_path / "run-02"
    run_dir.mkdir()
    path = run_dir / "medical.jsonl"
    path.write_text(json.dumps({"goal": "g", "action": "a", "rollback": "r", "time": "t",
                                "prescription": "p", "target": "x.md"}) + "\n",
                    encoding="utf-8")
    proc = _run("check", "--run-dir", str(run_dir))
    assert proc.returncode == 1
    assert "basis" in proc.stdout


def test_empty_record_is_red(tmp_path):
    run_dir = tmp_path / "run-03"
    run_dir.mkdir()
    (run_dir / "medical.jsonl").write_text("", encoding="utf-8")
    assert _run("check", "--run-dir", str(run_dir)).returncode == 1


def test_append_without_prescription_or_outside_scope_is_red(tmp_path):
    run_dir = tmp_path / "run-04"
    rx = _rx(tmp_path)
    base = ["append", "--run-dir", str(run_dir), "--goal", "g", "--action", "a",
            "--basis", "b", "--rollback", "r"]
    assert _run(*base, "--target", "x.md").returncode == 1
    assert _run(*base, "--prescription", rx, "--target", "y.md").returncode == 1
    ok = _run(*base, "--prescription", rx, "--target", "x.md")
    assert ok.returncode == 0, ok.stdout + ok.stderr


def test_record_outside_prescription_is_red_on_check(tmp_path):
    run_dir = tmp_path / "run-05"
    run_dir.mkdir()
    rx = _rx(tmp_path)
    (run_dir / "medical.jsonl").write_text(json.dumps({
        "goal": "g", "action": "a", "basis": "b", "rollback": "r", "time": "t",
        "prescription": rx, "target": "y.md"}) + "\n", encoding="utf-8")
    proc = _run("check", "--run-dir", str(run_dir))
    assert proc.returncode == 1 and "不在处方 actions 里" in proc.stdout
