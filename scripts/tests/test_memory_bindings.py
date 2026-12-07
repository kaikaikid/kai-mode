"""R7: memory bindings validator — red-green + deletion tests.

Keyed by person_role_id × openbot_agent_id. The validator (not the
exporter, not the doctor gate) owns person existence, bank naming /
layer / retirement and unique-active-binding rules.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path

import pytest

WORKTREE = Path(__file__).resolve().parents[2]
REPO = Path(os.environ.get("KAI_MODE_REPO", WORKTREE)).resolve()
SCRIPTS = WORKTREE / "scripts"

sys.path.insert(0, str(SCRIPTS))
import memory_bindings as mb  # noqa: E402


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


PEOPLE = [
    {"person_role_id": "kona", "openbot_agent_id": "agent-kona", "status": "active"},
    {"person_role_id": "bob", "openbot_agent_id": "agent-bob", "status": "active"},
]


def _bindings(**over):
    doc = {
        "schema": "memory-bindings/v1",
        "shared_read": ["team", "personal"],
        "banks": {
            "team": "团队",
            "personal": "用户",
            "assistant:kona": "人物",
            "assistant:bob": "人物",
        },
        "layers": {
            "team": {"bank_ids": ["team"]},
            "user": {"bank_ids": ["personal"]},
            "person": {"bank_ids": ["assistant:kona", "assistant:bob"]},
        },
        "agents": {
            "agent-kona": {"role_id": "coordinator", "role_skin": "guild",
                           "bank_id": "assistant:kona"},
            "agent-bob": {"role_id": "reviewer", "role_skin": "generic",
                          "bank_id": "assistant:bob"},
        },
        "pending": [],
    }
    doc.update(over)
    return doc


@pytest.fixture()
def root_ok(tmp_path):
    r = tmp_path / "repo"
    (r / "adapters").mkdir(parents=True)
    (r / "adapters" / "role-person-ids.json").write_text(json.dumps(
        {"schema": "kai-person-role-ids/1", "version": 1, "entries": PEOPLE},
        ensure_ascii=False), encoding="utf-8")
    (r / "roles").mkdir()
    (r / "roles" / "memory-bindings.json").write_text(
        json.dumps(_bindings(), ensure_ascii=False), encoding="utf-8")
    return r


def _rewrite(root: Path, **over):
    p = root / "roles" / "memory-bindings.json"
    doc = _bindings(**over)
    p.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    return doc


# ── green ─────────────────────────────────────────────────────────────────
def test_real_repo_validates_clean():
    assert mb.validate(REPO) == []


def test_minimal_valid_fixture(root_ok):
    assert mb.validate(root_ok) == []


def test_legacy_guild_layer_key_still_reads(root_ok):
    """旧键 layers.guild 只读兼容一版（ADR-0054 D2）：新正本写 team，旧表仍能过校验。"""
    p = root_ok / "roles" / "memory-bindings.json"
    doc = _bindings()
    doc["layers"]["guild"] = doc["layers"].pop("team")
    p.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    assert mb.validate(root_ok) == []


def test_role_ids_mirror_rolelib():
    """v8：人物集与 rolelib 同源（皮肤层已退役，不再比对 SKINS）。"""
    import rolelib as rl
    assert set(mb.ROLE_IDS) == set(rl.ROLE_IDS)


# ── red ───────────────────────────────────────────────────────────────────
def test_missing_file_fails_closed(root_ok):
    (root_ok / "roles" / "memory-bindings.json").unlink()
    problems = mb.validate(root_ok)
    assert problems and any("缺绑定正本" in x for x in problems)


def test_unknown_bank_is_located(root_ok):
    doc = _bindings()
    doc["agents"]["agent-bob"]["bank_id"] = "assistant:ghost"
    (root_ok / "roles" / "memory-bindings.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    problems = mb.validate(root_ok)
    assert any("assistant:ghost" in x for x in problems)


@pytest.mark.parametrize("bad", [[], {}])
def test_bank_ids_rejects_unhashable_values_as_problems(root_ok, bad):
    doc = _bindings()
    doc["layers"]["team"]["bank_ids"].append(bad)
    (root_ok / "roles" / "memory-bindings.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    problems = mb.validate(root_ok)
    assert problems and any("bank_ids" in x for x in problems)


@pytest.mark.parametrize("bad", [[], {}])
def test_shared_read_rejects_unhashable_values_as_problems(root_ok, bad):
    doc = _bindings()
    doc["shared_read"].append(bad)
    (root_ok / "roles" / "memory-bindings.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    problems = mb.validate(root_ok)
    assert problems and any("shared_read" in x for x in problems)


def test_cross_layer_duplicate_bank_is_located(root_ok):
    doc = _bindings()
    doc["layers"]["user"]["bank_ids"].append("assistant:kona")
    (root_ok / "roles" / "memory-bindings.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    problems = mb.validate(root_ok)
    assert any("跨层重复" in x and "assistant:kona" in x for x in problems)


def test_confirmed_agent_without_person_fails(root_ok):
    doc = _bindings()
    doc["agents"]["agent-stranger"] = {"role_id": "writer", "role_skin": "guild",
                                      "bank_id": "assistant:stranger"}
    (root_ok / "roles" / "memory-bindings.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    problems = mb.validate(root_ok)
    assert any("未知人物" in x and "agent-stranger" in x for x in problems)


def test_duplicate_active_binding_for_one_person(root_ok, tmp_path):
    data = json.loads((root_ok / "adapters" / "role-person-ids.json").read_text(encoding="utf-8"))
    data["entries"].append({"person_role_id": "kona", "openbot_agent_id": "agent-kona-2",
                            "status": "active"})
    (root_ok / "adapters" / "role-person-ids.json").write_text(
        json.dumps(data, ensure_ascii=False), encoding="utf-8")
    doc = _bindings()
    doc["banks"]["assistant:kona-2"] = "第二库"
    doc["layers"]["person"]["bank_ids"].append("assistant:kona-2")
    doc["agents"]["agent-kona"]["bank_id"] = "assistant:kona"
    doc["agents"]["agent-kona-2"] = {"role_id": "writer", "role_skin": "guild",
                                    "bank_id": "assistant:kona"}
    (root_ok / "roles" / "memory-bindings.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    problems = mb.validate(root_ok)
    assert any("一人一库" in x for x in problems)


def test_retired_with_bank_fails_but_retired_without_passes(root_ok):
    """退役状态在正本（ADR-0053 D3），绑定表只管有没有挂库。"""
    data = json.loads((root_ok / "adapters" / "role-person-ids.json").read_text(encoding="utf-8"))
    data["entries"].append({"person_role_id": "old", "openbot_agent_id": "agent-old",
                            "status": "retired"})
    (root_ok / "adapters" / "role-person-ids.json").write_text(
        json.dumps(data, ensure_ascii=False), encoding="utf-8")
    doc = _bindings()
    doc["agents"]["agent-old"] = {"role_id": "writer", "role_skin": "guild",
                                 "bank_id": "assistant:old", "reason": "退役"}
    (root_ok / "roles" / "memory-bindings.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    assert any("退役" in x for x in mb.validate(root_ok))
    doc["agents"]["agent-old"] = {"role_id": "writer", "role_skin": "guild",
                                 "bank_id": None, "reason": "退役，库冻结"}
    (root_ok / "roles" / "memory-bindings.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    assert mb.validate(root_ok) == []


def test_binding_table_must_not_carry_status(root_ok):
    """状态唯一家在正本；绑定表再带一份 status 就是第二个可写家。"""
    doc = _bindings()
    doc["agents"]["agent-kona"]["status"] = "confirmed"
    (root_ok / "roles" / "memory-bindings.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    problems = mb.validate(root_ok)
    assert any("不该有 status 字段" in x for x in problems)


def test_active_person_without_binding_entry_fails(root_ok):
    """正本说在岗，绑定表必须真有库——反向对账，防「人退了但库还挂着」的镜像。"""
    data = json.loads((root_ok / "adapters" / "role-person-ids.json").read_text(encoding="utf-8"))
    data["entries"].append({"person_role_id": "ghost", "openbot_agent_id": "agent-ghost",
                            "status": "active"})
    (root_ok / "adapters" / "role-person-ids.json").write_text(
        json.dumps(data, ensure_ascii=False), encoding="utf-8")
    problems = mb.validate(root_ok)
    assert any("在岗人物" in x and "ghost" in x for x in problems)


def test_non_active_person_must_not_keep_bank(root_ok):
    """正本说无库/退役，绑定表不许留着库。"""
    data = json.loads((root_ok / "adapters" / "role-person-ids.json").read_text(encoding="utf-8"))
    data["entries"].append({"person_role_id": "idle", "openbot_agent_id": "agent-idle",
                            "status": "pending"})
    (root_ok / "adapters" / "role-person-ids.json").write_text(
        json.dumps(data, ensure_ascii=False), encoding="utf-8")
    doc = _bindings()
    doc["banks"]["assistant:idle"] = "人物"
    doc["layers"]["person"]["bank_ids"].append("assistant:idle")
    doc["agents"]["agent-idle"] = {"role_id": "writer", "role_skin": "guild",
                                   "bank_id": "assistant:idle"}
    (root_ok / "roles" / "memory-bindings.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    problems = mb.validate(root_ok)
    assert any("不该绑库" in x for x in problems)


def test_person_status_vocabulary_is_enforced(root_ok):
    """正本里的 status 必须在五态内——否则退役待岗这类口径会悄悄漂。"""
    data = json.loads((root_ok / "adapters" / "role-person-ids.json").read_text(encoding="utf-8"))
    data["entries"][0]["status"] = "approved"
    (root_ok / "adapters" / "role-person-ids.json").write_text(
        json.dumps(data, ensure_ascii=False), encoding="utf-8")
    problems = mb.validate(root_ok)
    assert any("status 非法" in x for x in problems)


def test_wrong_bank_name_for_person_fails(root_ok):
    doc = _bindings()
    doc["agents"]["agent-bob"]["bank_id"] = "assistant:kona"
    (root_ok / "roles" / "memory-bindings.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    problems = mb.validate(root_ok)
    assert any("assistant:bob" in x for x in problems)


# ── exporter fails closed through the validator ───────────────────────────
def _export_mod():
    return _load("_exp_r7", SCRIPTS / "export-role-registry.py")


def test_exporter_raises_on_bad_bank(root_ok):
    doc = _bindings()
    doc["agents"]["agent-bob"]["bank_id"] = "bank:nope"
    (root_ok / "roles" / "memory-bindings.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(SystemExit, match="绑定校验失败"):
        _export_mod().load_memory_bindings(root_ok)


def test_exporter_raises_on_missing_file(root_ok):
    (root_ok / "roles" / "memory-bindings.json").unlink()
    with pytest.raises(SystemExit, match="缺绑定正本"):
        _export_mod().load_memory_bindings(root_ok)


def test_deletion_bypassing_validator_silently_exports(root_ok, monkeypatch):
    """Deletion test: without the validator the exporter goes back to
    silently publishing — proving the validator is the gate."""
    doc = _bindings()
    doc["agents"]["agent-bob"]["bank_id"] = "bank:nope"
    (root_ok / "roles" / "memory-bindings.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    exp = _export_mod()
    monkeypatch.setattr(exp._mb, "validate", lambda root: [])
    bindings = exp.load_memory_bindings(root_ok)
    assert bindings["agents"]["agent-bob"]["bank_id"] == "bank:nope"


# ── doctor reuses the validator ───────────────────────────────────────────
def _checks():
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    from doctorlib import checks_roles
    return checks_roles


def _copy_validator(root: Path) -> None:
    (root / "scripts").mkdir(exist_ok=True)
    shutil.copy2(SCRIPTS / "memory_bindings.py", root / "scripts" / "memory_bindings.py")


def test_doctor_fails_on_bad_bank(root_ok):
    _copy_validator(root_ok)
    doc = _bindings()
    doc["agents"]["agent-bob"]["bank_id"] = "bank:nope"
    (root_ok / "roles" / "memory-bindings.json").write_text(
        json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    status, detail = _checks().chk_role_registry(str(root_ok), None)
    assert status == "fail"
    assert "bank:nope" in detail


def test_doctor_fails_closed_on_missing_file(root_ok):
    _copy_validator(root_ok)
    (root_ok / "roles" / "memory-bindings.json").unlink()
    status, detail = _checks().chk_role_registry(str(root_ok), None)
    assert status == "fail"
    assert "缺绑定正本" in detail
