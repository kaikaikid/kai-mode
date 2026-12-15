#!/usr/bin/env python3
"""角色层只读派生登记导出（ADR-0034 D4/D5 门①）。

唯一导出入口（v8）：从 `core/protocol/agent-core-protocol.md`、`roles/role-instructions/`、
`adapters/profiles.json` 现读，产出一份只读 JSON：

  roles/registry/profile-registry/v1.json   Profile × 核心协议指纹 × 角色指令指纹

旧 profession-registry / role-registry 随 canon × 皮肤矩阵一并退役
（归档 C:/tmp/kai-mode-v7-archive/2026-12-07/）。

纪律：
- 不搬正文：只放名字、版本、指纹与团队归属占位；mission/boundaries/workflow/output_contract、
  personality 全文、identity_core 全文一律不导出。
- 指纹口径：核心协议与角色指令各取 LF 归一 sha256，与 `rolelib.render_v8_prompt` 页首指纹同源；
  旧 canon／skin／persona 指纹口径已随 v8 退役（旧口径见 git 历史）。
- 幂等：无时间戳、无路径、无随机量；连跑两次逐字节相等。
- 下游只读消费：kai-vass#2011（后端切源）· #2012（只读桥 + 前端页签）· #2013（四门验收）。

用法：
  python scripts/export-role-registry.py [--root <仓根>] [--out <输出目录>]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import memory_bindings as _mb  # noqa: E402 — R7: 绑定完整性唯一家
# v8：persona 模块已整模块退役（失败关闭桩），不再导入。
import rolelib  # noqa: E402

SCHEMA_PROFESSION = "profession-registry/v1"
SCHEMA_ROLE = "role-registry/v1"
# 版本策略：新增字段 = 次版本 +1（向后兼容，消费方按旧键读不受影响）；
# 删改既有字段语义 = 主版本 +1，并同步 kai-vass#2011/#2012/#2013 三个消费方。
# 1.1.0: 每条 role 增加 memory 段；文档顶层增加 memory 段（绑定正本见 roles/memory-bindings.json）。
CONTRACT_VERSION = "1.1.0"
SCHEMA_MEMORY_BINDINGS = _mb.SCHEMA_MEMORY_BINDINGS
MEMORY_BINDINGS_FILE = _mb.MEMORY_BINDINGS_FILE
ADR = "0034"
CONSUMERS = (
    "kai-vass#2011 后端切源（registry 为 seed 唯一来源）",
    "kai-vass#2012 只读桥 + 前端页签（按 registry 版本与 sha 对账）",
    "kai-vass#2013 四门验收（版本漂移 / seed 哈希 / UI 角标 / 旧柜只读）",
)
TEAM_PLACEHOLDER = {"team_id": None, "status": "pending"}


def _sha_json(obj) -> str:
    blob = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return rolelib.sha256_bytes(blob.encode("utf-8"))


def _header(schema: str) -> dict:
    return {
        "schema": schema,
        "contract_version": CONTRACT_VERSION,
        "generator": "export-role-registry",
        "adr": ADR,
        "consumers": list(CONSUMERS),
    }


def load_memory_bindings(root: Path) -> dict:
    """读绑定正本 roles/memory-bindings.json。

    正本是唯一可编辑源：bank 归属、人物映射、待确认项都写在这里，registry 只做派生。
    R7: 失败关闭——缺文件／schema 错／绑定违反完整性一律抛 SystemExit 并点名，
    不再输出空绑定 registry（空绑定曾经让悬空 bank 静默发布）。
    校验规则唯一家：scripts/memory_bindings.py。
    """
    return _mb.validated_bindings(root)


def build_registries(root: Path) -> dict[str, dict]:
    """返回 {相对输出路径: JSON 对象}；纯函数，供 doctor 对账复用。

    v8 只留一份 profile-registry（Profile × 核心协议 × 角色指令）。旧的两份
    profession-registry / role-registry 随 canon × 皮肤矩阵一并退役。
    """
    memory = load_memory_bindings(root)
    return {"profile-registry/v1.json": build_profile_registry(root, memory)}


def build_profile_registry(root: Path, memory: dict) -> dict:
    """v8 Profile registry：一条 Profile 一行（人 × 运行空间），取代 16 条能力包×皮肤。

    指纹改记「核心协议哈希 ＋ 角色指令哈希」——v8 没有 canon_sha256 / skin_sha256。
    """
    profiles = rolelib.load_profiles(Path(root))
    core = rolelib.load_core_protocol(Path(root))
    core_sha = rolelib._sha_text(core)

    entries = []
    for pid in sorted(profiles):
        pf = profiles[pid]
        role = str(pf.get("role") or "")
        ri_rel = str(pf.get("role_instruction") or f"{rolelib.ROLE_INSTRUCTIONS_DIR_REL}/{role}.md")
        ri_path = Path(root) / ri_rel
        ri_sha = (rolelib._sha_text(ri_path.read_text(encoding="utf-8").strip())
                  if ri_path.is_file() else None)
        mem = pf.get("memory") or {}
        sb = pf.get("sandbox") or {}
        entries.append({
            "profile_id": pid,
            "role": role,
            "role_instruction": ri_rel,
            "role_instruction_sha256": ri_sha,
            "core_protocol_sha256": core_sha,
            "status": str(pf.get("status") or ""),
            "tier": str(pf.get("tier") or ""),
            "model": dict(pf.get("model") or {}),
            "entry": dict(pf.get("entry") or {}),
            "state_dir": str(pf.get("state_dir") or ""),
            "sandbox": dict(sb),
            "skills": list(pf.get("skills") or []),
            "memory": {
                "read": list(mem.get("read") or []),
                "write": list(mem.get("write") or []),
                "bindings_ref": MEMORY_BINDINGS_FILE,
                "policy_ref": memory.get("policy_ref") or "roles/memory-bank-policy.md",
            },
        })

    doc = _header("kai-profile-registry/1")
    doc["profiles"] = entries
    doc["core_protocol"] = {
        "source": rolelib.CORE_PROTOCOL_REL,
        "sha256": core_sha,
    }
    doc["memory"] = {
        "schema": memory.get("schema"),
        "updated": memory.get("updated"),
        "shared_read": list(memory.get("shared_read") or []),
        "banks": dict(memory.get("banks") or {}),
        "agents": dict(memory.get("agents") or {}),
        "pending": list(memory.get("pending") or []),
        "bindings_ref": MEMORY_BINDINGS_FILE,
        "policy_ref": memory.get("policy_ref") or "roles/memory-bank-policy.md",
    }
    return doc


def render_bytes(doc: dict) -> bytes:
    """确定性 JSON 字节：键排序、两空格缩进、LF、无 BOM。"""
    return (json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def write_registries(root: Path, out_dir: Path) -> list[Path]:
    written = []
    for rel, doc in sorted(build_registries(root).items()):
        p = Path(out_dir) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(render_bytes(doc))
        written.append(p)
    return written


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="导出角色层只读派生登记（ADR-0034）")
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--out", default=None, help="输出目录（默认 <root>/roles/registry）")
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    out = Path(args.out).resolve() if args.out else root / "roles" / "registry"
    for p in write_registries(root, out):
        print(p)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
