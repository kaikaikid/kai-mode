"""R6: OpenBot projection plan — red-green + shared-semantics tests.

CLI (scripts/render-openbot.py) and doctor (openbot-projection gate) must
say the same thing about the same repo: "not configured" vs
"configured but missing source" are different verdicts, and a missing
source is never a silent shrink of the verified set.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

WORKTREE = Path(__file__).resolve().parents[2]
SCRIPTS = WORKTREE / "scripts"

sys.path.insert(0, str(SCRIPTS))
import openbot_plan as plan  # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def _write_ids(root: Path, entries) -> None:
    ad = root / "adapters"
    (ad / "openbot" / "agents").mkdir(parents=True)
    (ad / "role-person-ids.json").write_text(json.dumps(
        {"schema": "kai-person-role-ids/1", "version": 1, "entries": entries},
        ensure_ascii=False), encoding="utf-8")


def _write_src(root: Path, person: str, body: str = "正文") -> None:
    (root / "adapters" / "openbot" / "agents" / f"{person}.md").write_text(
        body, encoding="utf-8")


@pytest.fixture()
def root_ok(tmp_path):
    r = tmp_path / "repo"
    _write_ids(r, [
        {"person_role_id": "alice", "openbot_agent_id": "agent-1", "status": "approved"},
        {"person_role_id": "bob", "openbot_agent_id": "agent-2", "status": "approved"},
    ])
    _write_src(r, "alice", "爱丽丝正文")
    _write_src(r, "bob", "鲍勃正文")
    (r / "scripts").mkdir()
    return r


# ── plan ──────────────────────────────────────────────────────────────────
def test_valid_plan_has_entries_and_no_problems(root_ok):
    p = plan.build_plan(str(root_ok))
    assert p["configured"] is True
    assert p["problems"] == []
    assert {(e["person"], e["agent"]) for e in p["entries"]} == {
        ("alice", "agent-1"), ("bob", "agent-2")}


def test_missing_source_is_a_problem_not_a_skip(root_ok):
    (root_ok / "adapters" / "openbot" / "agents" / "bob.md").unlink()
    p = plan.build_plan(str(root_ok))
    assert p["configured"] is True
    assert len(p["entries"]) == 1
    assert any("bob" in x and "缺正本源文件" in x for x in p["problems"])


def test_missing_source_dir_is_configured_problem(root_ok, tmp_path, monkeypatch):
    import shutil
    shutil.rmtree(root_ok / "adapters" / "openbot" / "agents")
    p = plan.build_plan(str(root_ok))
    assert p["configured"] is True
    assert p["entries"] == []
    assert any(plan.SOURCE_DIR_REL in x for x in p["problems"])
    assert _cli().main(["--check", "--root", str(root_ok),
                        "--agents-root", str(tmp_path / "agents")]) == 1
    _copy_plan_module(root_ok)
    monkeypatch.setenv("KAI_DOCTOR_FAKE_HOME", str(tmp_path))
    status, detail = _checks().chk_openbot_projection(str(root_ok), None)
    assert status == "fail"
    assert plan.SOURCE_DIR_REL in detail


def test_entry_without_agent_id_is_a_problem(root_ok):
    data = json.loads((root_ok / "adapters" / "role-person-ids.json").read_text(encoding="utf-8"))
    # status 不是 draft：这是「已承诺落点却漏登 agent id」，必须判红。
    data["entries"].append({"person_role_id": "ghost", "status": "approved"})
    (root_ok / "adapters" / "role-person-ids.json").write_text(
        json.dumps(data, ensure_ascii=False), encoding="utf-8")
    _write_src(root_ok, "ghost", "x")
    p = plan.build_plan(str(root_ok))
    assert any("ghost" in x and "openbot_agent_id" in x for x in p["problems"])


def test_draft_seat_without_agent_is_pending_not_problem(root_ok):
    """候选席位（status=draft，人物卡已登记、OpenBot 侧还没建 agent）只报数不判红。"""
    import json
    ids = root_ok / "adapters" / "role-person-ids.json"
    data = json.loads(ids.read_text(encoding="utf-8"))
    data["entries"].append({"person_role_id": "tirion", "status": "draft",
                            "openbot_agent_id": None})
    ids.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    _write_src(root_ok, "tirion", "x")
    p = plan.build_plan(str(root_ok))
    assert p["problems"] == []
    assert p["pending"] == ["tirion"]
    assert all(e["person"] != "tirion" for e in p["entries"])


def test_pending_seat_without_agent_is_pending_not_problem(root_ok):
    """有卡无 agent（status=pending，本机无 agent 目录）同 draft：不建投影、不判红，只报数。"""
    import json
    ids = root_ok / "adapters" / "role-person-ids.json"
    data = json.loads(ids.read_text(encoding="utf-8"))
    data["entries"].append({"person_role_id": "machao", "status": "pending",
                            "openbot_agent_id": None})
    ids.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    _write_src(root_ok, "machao", "x")
    p = plan.build_plan(str(root_ok))
    assert p["problems"] == []
    assert p["pending"] == ["machao"]
    assert all(e["person"] != "machao" for e in p["entries"])


def test_not_configured_without_mapping(tmp_path):
    p = plan.build_plan(str(tmp_path))
    assert p["configured"] is False
    assert p["entries"] == [] and p["problems"] == []


def test_corrupt_mapping_is_a_problem_not_silent(tmp_path):
    _write_ids(tmp_path, [{"person_role_id": "a", "openbot_agent_id": "g"}])
    (tmp_path / "adapters" / "role-person-ids.json").write_text("{坏", encoding="utf-8")
    p = plan.build_plan(str(tmp_path))
    assert p["configured"] is True
    assert p["problems"]


# ── fingerprint EOL stability (align-03) ────────────────────────────────────
def test_fingerprint_same_for_lf_and_crlf_source(root_ok):
    """同一正文 LF/CRLF/CR 三种行尾落地，指纹与期望投影全文必须一致。

    复现 align-03：仓内钉 eol=lf，但某次投影从 CRLF 工作树写入后，干净 LF
    树上 --check 永远 drift。归一口径与 rolelib.sha256_normalized 同源。
    """
    import hashlib

    src = root_ok / "adapters" / "openbot" / "agents" / "alice.md"
    body_lf = "第一行\n第二行\n第三行\n"
    fps, copies = [], []
    for body in (body_lf, body_lf.replace("\n", "\r\n"), body_lf.replace("\n", "\r")):
        src.write_bytes(body.encode("utf-8"))
        fps.append(plan.fingerprint("alice", str(src), str(root_ok)))
        copies.append(plan.expected_copy("alice", str(src), str(root_ok)))
    assert len(set(fps)) == 1, fps
    assert len(set(copies)) == 1
    want_sha = hashlib.sha256(body_lf.encode("utf-8")).hexdigest()
    assert f"sha256={want_sha}" in fps[0]
    src.write_bytes(body_lf.replace("\n", "\r\n").encode("utf-8"))
    assert plan.sha256_file(str(src)) == want_sha


def test_fingerprint_still_differs_when_body_differs(root_ok):
    src = root_ok / "adapters" / "openbot" / "agents" / "alice.md"
    src.write_bytes("甲\n乙\n".encode("utf-8"))
    fp_a = plan.fingerprint("alice", str(src), str(root_ok))
    src.write_bytes("甲\r\n丙\r\n".encode("utf-8"))
    fp_b = plan.fingerprint("alice", str(src), str(root_ok))
    assert fp_a != fp_b


def test_cli_check_synced_after_source_eol_flip(root_ok, tmp_path):
    """LF 源 --apply 后把源改成 CRLF 落地，--check 仍 synced（不震荡）。"""
    agents = tmp_path / "agents"
    src = root_ok / "adapters" / "openbot" / "agents" / "alice.md"
    src.write_bytes("爱丽丝\n正文\n".encode("utf-8"))
    assert _cli().main(["--apply", "--root", str(root_ok),
                        "--agents-root", str(agents)]) == 0
    src.write_bytes("爱丽丝\r\n正文\r\n".encode("utf-8"))
    assert _cli().main(["--check", "--root", str(root_ok),
                        "--agents-root", str(agents)]) == 0


# ── CLI consumes the same plan ────────────────────────────────────────────
def _cli():
    return _load("_ro_cli", SCRIPTS / "render-openbot.py")


def test_cli_check_nonzero_on_missing_source(root_ok, tmp_path):
    (root_ok / "adapters" / "openbot" / "agents" / "bob.md").unlink()
    rc = _cli().main(["--check", "--root", str(root_ok),
                      "--agents-root", str(tmp_path / "agents")])
    assert rc == 1


def test_cli_exit_2_when_not_configured(tmp_path):
    assert _cli().main(["--check", "--root", str(tmp_path),
                        "--agents-root", str(tmp_path / "agents")]) == 2


def test_cli_apply_still_syncs_ok_entries_but_reports_missing(root_ok, tmp_path):
    (root_ok / "adapters" / "openbot" / "agents" / "bob.md").unlink()
    agents = tmp_path / "agents"
    rc = _cli().main(["--apply", "--root", str(root_ok), "--agents-root", str(agents)])
    assert rc == 1
    assert (agents / "agent-1" / "AGENTS.md").is_file()
    assert not (agents / "agent-2" / "AGENTS.md").exists()


def test_cli_check_green_when_fully_synced(root_ok, tmp_path):
    agents = tmp_path / "agents"
    assert _cli().main(["--apply", "--root", str(root_ok),
                        "--agents-root", str(agents)]) == 0
    assert _cli().main(["--check", "--root", str(root_ok),
                        "--agents-root", str(agents)]) == 0


# ── doctor consumes the same plan ─────────────────────────────────────────
def _checks():
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    from doctorlib import checks_roles
    return checks_roles


def _copy_plan_module(root: Path) -> None:
    (root / "scripts").mkdir(exist_ok=True)
    import shutil
    shutil.copy2(SCRIPTS / "openbot_plan.py", root / "scripts" / "openbot_plan.py")


def test_doctor_fails_on_missing_source(root_ok, tmp_path, monkeypatch):
    _copy_plan_module(root_ok)
    (root_ok / "adapters" / "openbot" / "agents" / "bob.md").unlink()
    monkeypatch.setenv("KAI_DOCTOR_FAKE_HOME", str(tmp_path))
    status, detail = _checks().chk_openbot_projection(str(root_ok), None)
    assert status == "fail"
    assert "bob" in detail and "缺正本源文件" in detail


def test_doctor_skips_when_not_configured(tmp_path):
    status, _ = _checks().chk_openbot_projection(str(tmp_path), None)
    assert status == "skip"


def test_cli_and_doctor_agree_on_the_missing_piece(root_ok, tmp_path,
                                                   monkeypatch, capsys):
    _copy_plan_module(root_ok)
    (root_ok / "adapters" / "openbot" / "agents" / "bob.md").unlink()
    _cli().main(["--check", "--root", str(root_ok),
                 "--agents-root", str(tmp_path / "agents")])
    cli_out = capsys.readouterr().out
    monkeypatch.setenv("KAI_DOCTOR_FAKE_HOME", str(tmp_path))
    status, detail = _checks().chk_openbot_projection(str(root_ok), None)
    assert status == "fail"
    missing = next(x for x in plan.build_plan(str(root_ok))["problems"])
    assert missing in cli_out
    assert "bob" in detail
