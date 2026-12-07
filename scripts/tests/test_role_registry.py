"""角色层只读派生登记（v8）：导出幂等 + doctor 指纹门（ADR-0034 D4/D5 门①）。

v8 口径：registry 只有一份 `profile-registry/v1.json`，一条 Profile 一行（人 × 运行空间），
指纹记「核心协议哈希 ＋ 角色指令哈希」。canon / 皮肤 / persona 三件套已退役。
路径：roles/registry/profile-registry/v1.json。
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
REGISTRY_REL = ("profile-registry/v1.json",)


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


export = _load("_test_registry_export", REPO / "scripts" / "export-role-registry.py")


def _load_checks():
    """判据住家：doctor 已拆包，角色面检查在 scripts/doctorlib/checks_roles.py。"""
    if "doctorlib" in sys.modules:
        return sys.modules["doctorlib.checks_roles"]
    pkg = REPO / "scripts" / "doctorlib"
    if (pkg / "__init__.py").is_file():
        sys.path.insert(0, str(REPO / "scripts"))
        import doctorlib.checks_roles as m  # noqa: F401
        return m
    sys.path.insert(0, str(REPO / "scripts"))
    spec = importlib.util.spec_from_file_location("checks_roles", pkg / "checks_roles.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _root(tmp_path: Path) -> Path:
    """最小可导出/可体检的假仓：v8 三层（核心协议 ＋ 角色指令 ＋ Profile）全拷。"""
    root = tmp_path / "repo"
    shutil.copytree(REPO / "roles", root / "roles",
                    ignore=shutil.ignore_patterns("registry"))
    (root / "core" / "protocol").mkdir(parents=True, exist_ok=True)
    shutil.copy2(REPO / "core" / "protocol" / "agent-core-protocol.md",
                 root / "core" / "protocol" / "agent-core-protocol.md")
    shutil.copytree(REPO / "adapters", root / "adapters",
                    ignore=shutil.ignore_patterns("*.bak"))
    scripts = root / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    for name in ("rolelib.py", "memory_bindings.py", "export-role-registry.py"):
        shutil.copy2(REPO / "scripts" / name, scripts / name)
    return root


def _export(root: Path) -> dict[str, bytes]:
    out = root / "roles" / "registry"
    export.write_registries(root, out)
    return {rel: (out / rel).read_bytes() for rel in REGISTRY_REL}


def _atomic_write(path: Path, data: bytes) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)


def test_export_is_idempotent_and_lf(tmp_path):
    root = _root(tmp_path)
    first = _export(root)
    second = _export(root)
    assert first == second
    for rel, blob in first.items():
        assert not blob.startswith(b"\xef\xbb\xbf"), rel
        assert b"\r\n" not in blob, rel


def test_export_same_sha_under_crlf_worktree(tmp_path):
    root = _root(tmp_path)
    _export(root)
    p = root / "roles" / "role-instructions" / "reinhardt.md"
    original = p.read_bytes()
    p.write_bytes(original.replace(b"\n", b"\r\n"))
    again = _export(root)
    p.write_bytes(original)
    assert again == _export(root)


def test_doctor_red_when_instruction_changed_without_reexport(tmp_path):
    ch = _load_checks()
    root = _root(tmp_path)
    _export(root)
    assert ch.chk_role_registry(str(root), None)[0] == "ok"
    p = root / "roles" / "role-instructions" / "reinhardt.md"
    p.write_text(p.read_text(encoding="utf-8") + "\n补一句没重导出。\n", encoding="utf-8")
    status, detail = ch.chk_role_registry(str(root), None)
    assert status == "fail"
    assert "profile-registry/v1.json" in detail and "reinhardt" in detail, detail
    _export(root)
    assert ch.chk_role_registry(str(root), None)[0] == "ok"


def test_doctor_red_on_manual_registry_edit(tmp_path):
    ch = _load_checks()
    root = _root(tmp_path)
    _export(root)
    reg = root / "roles" / "registry" / "profile-registry" / "v1.json"
    doc = json.loads(reg.read_text(encoding="utf-8"))
    doc["profiles"][0]["role_instruction_sha256"] = "0" * 64
    _atomic_write(reg, (json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8"))
    status, detail = ch.chk_role_registry(str(root), None)
    assert status == "fail"
    assert "profile-registry/v1.json" in detail and "role_instruction_sha256" in detail, detail
    _export(root)
    assert ch.chk_role_registry(str(root), None)[0] == "ok"


def test_doctor_red_when_registry_missing(tmp_path):
    ch = _load_checks()
    root = _root(tmp_path)
    status, detail = ch.chk_role_registry(str(root), None)
    assert status == "fail"
    assert "未导出" in detail, detail


def test_registry_has_pointers_not_bodies(tmp_path):
    """注册档只放指针，不放正文：一条 Profile 只带身份、哈希、权限面，正文一律留在家文件。"""
    root = _root(tmp_path)
    rel, blob = next(iter(_export(root).items()))
    doc = json.loads(blob.decode("utf-8"))
    assert doc["schema"] == "kai-profile-registry/1", doc.get("schema")
    assert doc["core_protocol"]["source"] == "core/protocol/agent-core-protocol.md"
    assert len(doc["profiles"]) >= 1
    must = {"profile_id", "role", "role_instruction", "role_instruction_sha256",
            "core_protocol_sha256", "status", "model", "skills", "memory"}
    for entry in doc["profiles"]:
        assert must <= set(entry), (entry.get("profile_id"), must - set(entry))
    banned = {"mission", "boundaries", "workflow", "output_contract",
              "personality", "identity_core"}
    assert not (banned & set(doc)), f"{rel} 顶层出现正文键 {sorted(banned & set(doc))}"
    for entry in doc["profiles"]:
        assert not (banned & set(entry)), \
            f"{rel} 的 {entry.get('profile_id')} 出现正文键 {sorted(banned & set(entry))}"


def test_registry_covers_every_profile(tmp_path):
    """一条 Profile 一行：registry 的 profile_id 集合必须与 adapters/profiles.json 完全一致。"""
    root = _root(tmp_path)
    rel, blob = next(iter(_export(root).items()))
    doc = json.loads(blob.decode("utf-8"))
    got = {e["profile_id"] for e in doc["profiles"]}
    doc_profiles = json.loads((root / "adapters" / "profiles.json").read_text(encoding="utf-8"))["profiles"]
    want = {str(e["profile_id"]) for e in doc_profiles if isinstance(e, dict) and e.get("profile_id")}
    assert got == want, (sorted(got), sorted(want))
