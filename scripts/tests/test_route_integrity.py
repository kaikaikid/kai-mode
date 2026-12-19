# -*- coding: utf-8 -*-
"""route-integrity 门禁与 new-carrier --playbook 模式的守卫（设计 §四 L5 / §十一.3）。

真仓一条守「修完撞词应为 0」；假仓分别注入断链、孤儿、撞词与坏 workflow 点名，
证明检查真的会红（不是永远绿的空检查）；explicit 档技能撞词不计（它不靠模型自判触发）。
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parents[1]
REPO = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from doctorlib.checks_routes import chk_route_integrity  # noqa: E402

NEW_CARRIER = REPO / "skills" / "make-agent" / "scripts" / "new-carrier.py"


def _skill(root: Path, name: str, desc: str, explicit: bool = False) -> None:
    d = root / "skills" / name
    d.mkdir(parents=True, exist_ok=True)
    fm = (
        "---\n"
        f"name: {name}\n"
        "status: active\n"
        "approved_by: human:test\n"
        "approved: 2026-01-01\n"
        "sources: []\n"
        "description: >\n"
        f"  {desc}\n"
        "version: 0.1.0\n"
        "updated: 2026-01-01\n"
        "allowed-tools: Read\n"
    )
    if explicit:
        fm += "disable-model-invocation: true\n"
    fm += "---\n\n# body\n"
    (d / "SKILL.md").write_text(fm, encoding="utf-8")


def _mini_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    _skill(root, "gold", "唯一入口。触发：/gold。")
    _skill(root, "bar", "做条。触发：「打怪」。")
    gold = root / "skills" / "gold" / "SKILL.md"
    text = gold.read_text(encoding="utf-8")
    text += "\n| 干活 | [`playbooks/a.md`](playbooks/a.md) |\n"
    text += "| 直达 | [`../bar/SKILL.md`](../bar/SKILL.md) |\n"
    gold.write_text(text, encoding="utf-8")
    pb = root / "skills" / "gold" / "playbooks"
    pb.mkdir(parents=True, exist_ok=True)
    (pb / "a.md").write_text(
        "# A\n\n1. 按 `skills/bar/SKILL.md` 干，附带件见 `annex.md`。\n",
        encoding="utf-8")
    (pb / "annex.md").write_text("# 附带件\n\n细节。\n", encoding="utf-8")
    wf = root / "workflows"
    wf.mkdir(parents=True, exist_ok=True)
    (wf / "wf.md").write_text(
        "# WF\n\n## 步骤\n\n按 `skills/bar/SKILL.md` 执行。\n", encoding="utf-8")
    return root


def test_real_repo_route_integrity_is_ok():
    status, detail = chk_route_integrity(str(REPO), None)
    assert status == "ok", detail
    assert "零撞词" in detail


def test_mini_repo_ok(tmp_path):
    root = _mini_repo(tmp_path)
    status, detail = chk_route_integrity(str(root), None)
    assert status == "ok", detail


def test_broken_playbook_reference_is_red(tmp_path):
    root = _mini_repo(tmp_path)
    pb = root / "skills" / "gold" / "playbooks" / "a.md"
    pb.write_text("# A\n\n按 `skills/ghost/SKILL.md` 干。\n", encoding="utf-8")
    status, detail = chk_route_integrity(str(root), None)
    assert status == "fail"
    assert "ghost" in detail


def test_orphan_playbook_is_red(tmp_path):
    root = _mini_repo(tmp_path)
    (root / "skills" / "gold" / "playbooks" / "extra.md").write_text(
        "# 孤儿\n\n没人引我。\n", encoding="utf-8")
    status, detail = chk_route_integrity(str(root), None)
    assert status == "fail"
    assert "extra.md" in detail and "孤儿" in detail


def test_quoted_trigger_collision_is_red(tmp_path):
    root = _mini_repo(tmp_path)
    _skill(root, "foo", "做条。触发：「打怪」。")
    status, detail = chk_route_integrity(str(root), None)
    assert status == "fail"
    assert "打怪" in detail


def test_slash_command_against_name_collision_is_red(tmp_path):
    root = _mini_repo(tmp_path)
    _skill(root, "handoff", "交接。触发：「handoff」。")
    _skill(root, "design-handoff", "规格。触发：`/handoff`。")
    status, detail = chk_route_integrity(str(root), None)
    assert status == "fail"
    assert "handoff" in detail


def test_explicit_skill_collision_is_ignored(tmp_path):
    root = _mini_repo(tmp_path)
    _skill(root, "baz", "手动件。触发：「打怪」。", explicit=True)
    status, detail = chk_route_integrity(str(root), None)
    assert status == "ok", detail


def test_workflow_broken_reference_is_red(tmp_path):
    root = _mini_repo(tmp_path)
    (root / "workflows" / "wf.md").write_text(
        "# WF\n\n按 `skills/ghost/SKILL.md` 执行。\n", encoding="utf-8")
    status, detail = chk_route_integrity(str(root), None)
    assert status == "fail"
    assert "workflows/wf.md" in detail and "ghost" in detail


def test_sharpen_frontmatter_has_no_seat_binding():
    text = (REPO / "skills" / "sharpen" / "SKILL.md").read_text(encoding="utf-8")
    fm = text.split("---")[1]
    assert "owner_role" not in fm
    assert "allowed_roles" not in fm


def test_new_carrier_playbook_mode_shape(tmp_path):
    before = sorted(p.name for p in (REPO / "skills" / "gold" / "playbooks").glob("*.md"))
    target = tmp_path / "tmp-pb.md"
    proc = subprocess.run(
        [sys.executable, str(NEW_CARRIER), str(target), "--playbook",
         "--from", "测试任务类型", "--primary-domain", "coding",
         "--trigger", "测试触发"],
        capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    text = target.read_text(encoding="utf-8")
    fm_lines = text.split("---")[1].strip().splitlines()
    keys = [ln.split(":", 1)[0] for ln in fm_lines if ":" in ln]
    assert keys == ["name", "primary_domain", "trigger"]
    assert "name: tmp-pb" in text
    assert "primary_domain: coding" in text
    assert "一句话立场：" in text
    assert "## 步骤" in text and "\n1. " in text
    assert "## 回报格式" in text
    after = sorted(p.name for p in (REPO / "skills" / "gold" / "playbooks").glob("*.md"))
    assert before == after  # 临时件只落在 tmp，不进真 playbooks


def test_new_carrier_playbook_mode_dir_target(tmp_path):
    proc = subprocess.run(
        [sys.executable, str(NEW_CARRIER), str(tmp_path), "--playbook",
         "--name", "pb-two", "--job", "一句话立场内容。"],
        capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    made = tmp_path / "pb-two.md"
    assert made.is_file()
    assert "一句话立场内容。" in made.read_text(encoding="utf-8")


def test_new_carrier_agent_mode_still_requires_job(tmp_path):
    proc = subprocess.run(
        [sys.executable, str(NEW_CARRIER), str(tmp_path / "dest"),
         "--name", "some-skill"],
        capture_output=True, text=True, encoding="utf-8")
    assert proc.returncode == 1
    assert "--job" in proc.stdout
    assert not (tmp_path / "dest").exists()
