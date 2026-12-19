import importlib.util
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
spec = importlib.util.spec_from_file_location(
    "upgrade_impact", os.path.join(ROOT, "scripts", "upgrade-impact.py"))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def test_collect_finds_relations_and_text_hits(tmp_path):
    reg = tmp_path / "docs" / "governance" / "registry"
    reg.mkdir(parents=True)
    (reg / "rules.json").write_text(json.dumps(
        [{"id": "demo-rule-001", "title": "示例", "status": "active"}]), encoding="utf-8")
    (reg / "relations.json").write_text(json.dumps(
        [{"from": "demo-rule-001", "to": "apps/skills/board", "type": "verified-by", "evidence": "x"}]),
        encoding="utf-8")
    (tmp_path / "note.md").write_text("引用 demo-rule-001 一处\n", encoding="utf-8")
    report = mod.collect(str(tmp_path), "demo-rule-001")
    assert report["registered"]["title"] == "示例"
    assert len(report["relations"]) == 1
    assert report["text_hits"] == ["note.md"]


def test_collect_unknown_rule(tmp_path):
    report = mod.collect(str(tmp_path), "nope-001")
    assert report["registered"] is None
    assert report["relations"] == []
    assert report["text_hits"] == []
