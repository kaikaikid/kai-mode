"""v8 角色契约渲染（契约面）：核心协议 L0 ＋ 角色指令 L1 ＋ Profile 授权面。

旧 canon×皮肤 契约链（render_contract_prompt / render_contracts_pack / CLI `contracts`）
已随 v8 退役，本文件改为直接验 `rolelib.render_v8_prompt` 的行为与失败关闭。
"""
from __future__ import annotations

import hashlib
import importlib.util
import shutil
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]


def _load_rolelib():
    spec = importlib.util.spec_from_file_location(
        "_test_rolelib_contracts", REPO / "scripts" / "rolelib.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


rl = _load_rolelib()


@pytest.fixture()
def repo_copy(tmp_path: Path) -> Path:
    """最小 v8 假仓：核心协议 ＋ 人文件 ＋ Profile 正本。"""
    root = tmp_path / "repo"
    (root / "roles").mkdir(parents=True)
    shutil.copytree(REPO / "roles" / "role-instructions", root / "roles" / "role-instructions")
    for extra in ("memory-bindings.json", "memory-bank-policy.md", "summary-slots.json"):
        f = REPO / "roles" / extra
        if f.is_file():
            shutil.copy2(f, root / "roles" / extra)
    (root / "core" / "protocol").mkdir(parents=True)
    shutil.copy2(REPO / "core" / "protocol" / "agent-core-protocol.md",
                 root / "core" / "protocol" / "agent-core-protocol.md")
    (root / "adapters").mkdir()
    shutil.copy2(REPO / "adapters" / "profiles.json", root / "adapters" / "profiles.json")
    return root


def test_v8_prompt_contains_core_protocol_and_role_instruction(repo_copy):
    core = (repo_copy / "core" / "protocol" / "agent-core-protocol.md").read_text(
        encoding="utf-8").strip()
    ri = (repo_copy / "roles" / "role-instructions" / "kona.md").read_text(
        encoding="utf-8").strip()
    out = rl.render_v8_prompt(repo_copy, "kona")
    assert core in out, "L0 核心协议未整段进入提示词"
    assert ri in out, "L1 角色指令未整段进入提示词"


def test_v8_prompt_missing_profile_fails_closed(repo_copy):
    with pytest.raises(rl.RoleError) as ei:
        rl.render_v8_prompt(repo_copy, "no_such_profile")
    assert "no_such_profile" in str(ei.value)


def test_v8_prompt_missing_core_protocol_fails_closed(repo_copy):
    (repo_copy / "core" / "protocol" / "agent-core-protocol.md").unlink()
    with pytest.raises(rl.RoleError) as ei:
        rl.render_v8_prompt(repo_copy, "kona")
    assert "核心协议" in str(ei.value)


def test_v8_prompt_missing_role_instruction_fails_closed(repo_copy):
    (repo_copy / "roles" / "role-instructions" / "kona.md").unlink()
    with pytest.raises(rl.RoleError) as ei:
        rl.render_v8_prompt(repo_copy, "kona")
    assert "role_instruction" in str(ei.value) or "角色指令" in str(ei.value)


def test_v8_authorization_surface_declared(repo_copy):
    out = rl.render_v8_prompt(repo_copy, "kona")
    for line in ("可加载技能", "可读记忆库", "可写记忆库", "权限档位"):
        assert line in out, f"授权面缺「{line}」这一行"


def test_v8_fingerprint_is_recomputable(repo_copy):
    out = rl.render_v8_prompt(repo_copy, "kona")
    first = out.splitlines()[0]
    assert first.startswith("<!-- kai-v8 "), first
    assert "profile=kona" in first
    core = (repo_copy / "core" / "protocol" / "agent-core-protocol.md").read_text(
        encoding="utf-8").strip()
    ri = (repo_copy / "roles" / "role-instructions" / "kona.md").read_text(
        encoding="utf-8").strip()
    assert hashlib.sha256(core.encode("utf-8")).hexdigest() in first
    assert hashlib.sha256(ri.encode("utf-8")).hexdigest() in first


def test_v8_prompt_is_stable(repo_copy):
    assert rl.render_v8_prompt(repo_copy, "kona") == rl.render_v8_prompt(repo_copy, "kona")


def test_v8_prompt_tracks_role_instruction(repo_copy):
    p = repo_copy / "roles" / "role-instructions" / "kona.md"
    p.write_text(p.read_text(encoding="utf-8") + "\n补一句。\n", encoding="utf-8")
    out = rl.render_v8_prompt(repo_copy, "kona")
    assert "补一句。" in out
    assert hashlib.sha256(p.read_text(encoding="utf-8").strip().encode("utf-8")).hexdigest() \
        in out.splitlines()[0]


def test_v8_prompt_has_no_skin_or_canon_vocabulary(repo_copy):
    """层级词不得漏进提示词：v8 只有 协议／角色指令／Profile。"""
    out = rl.render_v8_prompt(repo_copy, "kona")
    for banned in ("roles/canon", "roles/skins", "canon_sha256", "skin="):
        assert banned not in out, f"提示词里出现已退役的层级词 {banned}"


def test_cli_prompt_prints_v8_prompt():
    import subprocess
    import sys
    p = subprocess.run([sys.executable, str(REPO / "scripts" / "render-roles.py"),
                        "--root", str(REPO), "prompt", "--profile", "kona"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert p.returncode == 0, (p.stdout, p.stderr)
    assert p.stdout.startswith("<!-- kai-v8 "), p.stdout[:200]


# ---- CLI 机读面 / 零写盘 / 无旧渲染段：v8 删除旧契约链后必须自己长出来的覆盖 ----

def _run_cli(*args: str):
    import subprocess
    import sys
    return subprocess.run(
        [sys.executable, str(REPO / "scripts" / "render-roles.py"), "--root", str(REPO), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace")


def _repo_snapshot() -> set:
    """渲染器输入面指纹（大小＋mtime）。渲染器若偷写盘，指纹必然变。

    范围只含渲染器实际读面（roles/ ＋ adapters/ ＋ core/ ＋ 两个脚本本身）：
    旧实现快照全仓，窗口期（含 node_modules 扫描耗时）内后台守护
    （看板收口／refresh-watch／提交钩子）或并行 agent 改任何文件都会误报，
    全量跑时偶发红、单跑绿。收敛后仍覆盖渲染器可能写盘的路径面。
    """
    import os
    skip = {"__pycache__"}
    snap = set()

    def _add(p: Path):
        try:
            st = p.stat()
        except OSError:
            return
        snap.add((str(p.relative_to(REPO)), st.st_size, st.st_mtime_ns))

    for root in (REPO / "roles", REPO / "adapters", REPO / "core"):
        if not root.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in skip]
            for name in filenames:
                _add(Path(dirpath) / name)
    for f in (REPO / "scripts" / "render-roles.py", REPO / "scripts" / "rolelib.py"):
        if f.is_file():
            _add(f)
    return snap


def test_cli_validate_json_is_machine_readable():
    import json
    p = _run_cli("--json", "validate")
    assert p.returncode == 0, (p.stdout, p.stderr)
    data = json.loads(p.stdout)  # 整段 stdout 必须是纯 JSON，不能掺人话
    assert data["ok"] is True
    assert data["problems"] == []
    assert data["root"]


def test_cli_profiles_json_shape():
    import json
    p = _run_cli("--json", "profiles")
    assert p.returncode == 0, (p.stdout, p.stderr)
    data = json.loads(p.stdout)
    assert isinstance(data, dict) and "kona" in data
    assert data["kona"]["role"] == "kona"


def test_cli_prompt_json_shape():
    import json
    p = _run_cli("--json", "prompt", "--profile", "kona")
    assert p.returncode == 0, (p.stdout, p.stderr)
    data = json.loads(p.stdout)
    assert data["profile"] == "kona"
    assert data["prompt"].startswith("<!-- kai-v8 ")
    assert data["chars"] == len(data["prompt"])


def test_cli_prompt_writes_nothing_to_disk():
    before = _repo_snapshot()
    assert _run_cli("prompt", "--profile", "kona").returncode == 0
    assert _run_cli("--json", "prompt", "--profile", "kona").returncode == 0
    assert _run_cli("validate").returncode == 0
    assert _repo_snapshot() == before, "v8 提示词是现读现拼，任何写盘都是回归"


def test_v8_prompt_has_no_legacy_render_blocks(repo_copy):
    """旧契约链的三样（人格／总结体／载体路由段）不得再被拼进提示词。"""
    out = rl.render_v8_prompt(repo_copy, "kona")
    for banned in ("<!-- role=", "# 人格", "## 总结体", "# 皮肤", "路由表"):
        assert banned not in out, f"提示词里出现旧渲染段标记 {banned}"


def test_v8_prompt_does_not_leak_other_role_instruction(repo_copy):
    out = rl.render_v8_prompt(repo_copy, "kona")
    other = (repo_copy / "roles" / "role-instructions" / "reinhardt.md").read_text(
        encoding="utf-8").strip()
    assert other not in out, "别的角色的角色指令整段串进了本 Profile 的提示词"
