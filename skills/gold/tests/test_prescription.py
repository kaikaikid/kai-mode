# -*- coding: utf-8 -*-
"""圣骑士处方 JSON 校验：正例全绿、缺字段判红。"""
import copy
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check-prescription.py"


def _load():
    spec = importlib.util.spec_from_file_location("check_prescription", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


VALID = {
    "schema": "kai-mode-prescription/1",
    "goal": "清理三处死指针",
    "actions": [{"target": "docs/example.md", "action": "把旧路径改为新路径"}],
    "basis": ["诊断清单 D-01", "doctor pointer-targets 读数"],
    "rollback": "git checkout -- docs/example.md",
    "forbidden": ["不删门禁", "不动其它项目仓"],
    "approved_by": "human:kaikaikid",
    "approved": "2026-12-17",
}


def test_valid_prescription_passes(tmp_path):
    path = tmp_path / "rx.json"
    path.write_text(json.dumps(VALID, ensure_ascii=False), encoding="utf-8")
    assert _load().check_prescription(str(path)) == []
    proc = subprocess.run([sys.executable, str(SCRIPT), str(path)],
                          capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0
    assert "[OK  ]" in proc.stdout


def test_missing_each_required_field_is_red(tmp_path):
    mod = _load()
    for key in ("goal", "actions", "basis", "rollback", "forbidden", "approved_by", "approved"):
        doc = copy.deepcopy(VALID)
        doc.pop(key)
        path = tmp_path / f"missing-{key}.json"
        path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        problems = mod.check_prescription(str(path))
        assert any(key in p for p in problems), (key, problems)
        proc = subprocess.run([sys.executable, str(SCRIPT), str(path)],
                              capture_output=True, text=True, encoding="utf-8")
        assert proc.returncode == 1


def test_missing_signature_and_bad_json_are_red(tmp_path):
    mod = _load()
    doc = copy.deepcopy(VALID)
    doc["approved_by"] = "kaikaikid"
    path = tmp_path / "bad-sign.json"
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    assert any("approved_by" in p for p in mod.check_prescription(str(path)))

    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")
    assert mod.check_prescription(str(broken))
