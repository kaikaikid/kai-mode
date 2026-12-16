# -*- coding: utf-8 -*-
"""牧师 preflight 处方消费校验：处方缺失/缺签字 rc=1，齐备 rc=0。"""
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "preflight.py"

VALID = {
    "schema": "kai-mode-prescription/1",
    "goal": "测试目标",
    "actions": [{"target": "a.txt", "action": "改一行"}],
    "basis": ["依据"],
    "rollback": "git checkout -- a.txt",
    "forbidden": ["不动其它文件"],
    "approved_by": "human:kaikaikid",
    "approved": "2026-12-17",
}


def _repo(tmp_path):
    root = tmp_path / "repo"
    (root / ".git").mkdir(parents=True)
    target = root / "a.txt"
    target.write_text("x", encoding="utf-8")
    return root, target


def _run(target, *extra):
    return subprocess.run([sys.executable, str(SCRIPT), str(target), *extra],
                          capture_output=True, text=True, encoding="utf-8")


def test_prescription_missing_is_red(tmp_path):
    _, target = _repo(tmp_path)
    assert _run(target).returncode == 1
    assert _run(target, "--prescription", str(tmp_path / "nope.json")).returncode == 1


def test_valid_prescription_passes(tmp_path):
    _, target = _repo(tmp_path)
    rx = tmp_path / "rx.json"
    rx.write_text(json.dumps(VALID, ensure_ascii=False), encoding="utf-8")
    proc = _run(target, "--prescription", str(rx))
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "处方过圣骑士校验" in proc.stdout


def test_unsigned_prescription_is_red(tmp_path):
    _, target = _repo(tmp_path)
    bad = dict(VALID)
    bad["approved_by"] = ""
    rx = tmp_path / "rx-bad.json"
    rx.write_text(json.dumps(bad, ensure_ascii=False), encoding="utf-8")
    assert _run(target, "--prescription", str(rx)).returncode == 1
