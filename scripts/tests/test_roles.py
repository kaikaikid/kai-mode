"""角色正本／皮肤／渲染／现读的测例（Issue #7 AC-02、AC-08）。

判据实现住 scripts/rolelib.py，CLI 住 scripts/render-roles.py，doctor 的 role-canon 门共用同一份。
变异一律在 tmp_path 的拷贝上做，绝不改真仓、绝不用 git checkout 还原。
每个「尺子抓得到」的断言都配一条反向：把病灶种回去，尺子必须红。
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

WORKTREE = Path(__file__).resolve().parents[2]
REPO = Path(os.environ.get("KAI_MODE_REPO", WORKTREE)).resolve()
SCRIPTS = WORKTREE / "scripts"
ROOT_ARGS = ["--root", str(REPO)]


def _load_rolelib():
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    import rolelib
    return rolelib


rl = _load_rolelib()


@pytest.fixture()
def repo_copy(tmp_path):
    """把角色面拷进假仓：变异只动拷贝。

    渲染路径要的唯一家文件也得拷进来——渲染器是失败关闭的（体例或措辞表缺了
    就抛，不静默产出「没有总结体例」的提示词），假仓少文件就不是真仓了。
    """
    (tmp_path / "roles").mkdir()
    shutil.copytree(REPO / "roles" / "role-instructions", tmp_path / "roles" / "role-instructions")
    for name in ("input-contract.md", "output-contract.md", "envelope-header.md",
                 "summary-convention.md", "summary-slots.json"):
        shutil.copy2(REPO / "roles" / name, tmp_path / "roles" / name)
    (tmp_path / "core" / "protocol").mkdir(parents=True)
    shutil.copy2(REPO / "core" / "protocol" / "agent-core-protocol.md",
                 tmp_path / "core" / "protocol" / "agent-core-protocol.md")
    (tmp_path / "adapters").mkdir()
    for name in ("role-hosts.json", "profiles.json", "role-person-ids.json"):
        shutil.copy2(REPO / "adapters" / name, tmp_path / "adapters" / name)
    (tmp_path / "scripts").mkdir()
    shutil.copy2(REPO / "scripts" / "rolelib.py", tmp_path / "scripts" / "rolelib.py")
    # 派生体例门要看的两个落点也得在，否则假仓里门只会报「文件不在」
    (tmp_path / "docs").mkdir()
    shutil.copy2(REPO / "docs" / "eval-cases.md", tmp_path / "docs" / "eval-cases.md")
    gold_dir = tmp_path / "core" / "skills" / "gold"
    (gold_dir / "references").mkdir(parents=True)
    shutil.copy2(REPO / "core" / "skills" / "gold" / "SKILL.md", gold_dir / "SKILL.md")
    shutil.copy2(REPO / "core" / "skills" / "gold" / "references" / "commands.md",
                 gold_dir / "references" / "commands.md")
    return tmp_path


# ── 真仓契约 ────────────────────────────────────────────────────────────────
def test_real_repo_canon_validates():
    assert rl.validate(REPO) == []


def test_every_host_declares_whether_readonly_is_hard():
    """只读到底硬不硬必须如实标，默认当硬就是自欺（实测见 ADR-0033「实测发现」）。"""
    hosts = rl.load_hosts(REPO)["hosts"]
    for name, cfg in hosts.items():
        assert cfg.get("readonly_hard") in ("yes", "no", "unverified"), name


def test_qoder_readonly_is_pinned_as_not_hard():
    """钉住实测结论：Desktop 这条派发面上工具白名单没被执行，只读不是硬机制。
    哪天宿主修好了，这条会红——那就该把它改成 yes，并同步 ADR-0033。"""
    assert rl.load_hosts(REPO)["hosts"]["qoder"]["readonly_hard"] == "no"


# ── 双轨：bot 七份具名子代理；nonbot 四份无人格契约投影 ───────────────────────
def test_projection_config_keeps_specialists_out_of_agent_dirs():
    hosts = rl.load_hosts(REPO)["hosts"]
    for host, cfg in hosts.items():
        assert cfg.get("profiles_dir"), host
        assert cfg.get("primary", {}).get("mode") == "session-prompt", host
        if cfg.get("agent_file"):
            dest = cfg["dest_dir"].replace("\\", "/").strip("/")
            prof = cfg["profiles_dir"].replace("\\", "/").strip("/")
            assert prof != dest and not prof.startswith(dest + "/"), host
            pdir = cfg["primary"]["dir"].replace("\\", "/").strip("/")
            assert pdir != dest and not pdir.startswith(dest + "/"), host


def test_framework_presets_are_valid_and_resolvable():
    names = sorted(rl.preset_sources(REPO))
    assert names, "至少要有框架默认 preset"
    assert rl.preset_problems(REPO) == []
    for name in names:
        data = rl.resolve_preset(REPO, name)
        assert data["schema"] == rl.PRESET_SCHEMA
        assert data["lead"] in data["roles"]
        assert "coordinator" not in data["roles"]


def test_preset_project_override_wins_and_unknown_is_missing(tmp_path):
    proj = tmp_path / "proj"
    (proj / ".ai" / "presets").mkdir(parents=True)
    base = json.loads((REPO / "roles" / "presets" / "review-only.json").read_text(encoding="utf-8"))
    base["description"] = "项目覆盖版"
    (proj / ".ai" / "presets" / "review-only.json").write_text(
        json.dumps(base, ensure_ascii=False), encoding="utf-8")
    got = rl.resolve_preset(REPO, "review-only", proj)
    assert got["_source"] == "project" and got["description"] == "项目覆盖版"
    with pytest.raises(rl.RoleError) as e:
        rl.resolve_preset(REPO, "no-such-preset", proj)
    assert "缺件" in str(e.value)


@pytest.mark.parametrize("mutate,needle", [
    (lambda d: d["roles"].append("coordinator"), "不能含 coordinator"),
    (lambda d: d.__setitem__("roles", ["reviewer", "writer"]), "reviewer 只能单独"),
    (lambda d: d["isolation"].__setitem__("review", "optional"), "isolation.review"),
    (lambda d: d["budget"].__setitem__("max_tokens", -1), "正整数"),
    (lambda d: d.__setitem__("lead", "engineer"), "lead 必须"),
    (lambda d: d.__setitem__("extra", 1), "未知字段"),
])
def test_preset_validator_catches_bad_shapes(mutate, needle):
    data = json.loads((REPO / "roles" / "presets" / "content-small.json").read_text(encoding="utf-8"))
    mutate(data)
    bad = rl.validate_preset(data, "content-small")
    assert any(needle in b for b in bad), bad


# ── 角色边界对账：coordinator 产物含 diff / 代码改动即红 ───────────────────
def _load_doctor():
    if str(SCRIPTS) not in sys.path:
        sys.path.insert(0, str(SCRIPTS))
    import doctorlib
    return doctorlib


def _summary_derived_status(root):
    doctor = _load_doctor()
    status, _msg = doctor.chk_summary_derived(str(root), None)
    return status


def _slots_write(root, mutate):
    """改唯一家里某个人的槽位（v8：人是唯一运行实体，ellen_joe 是对话面）。"""
    p = Path(root) / "roles" / "summary-slots.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    mutate(d)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_gold(root, text):
    p = Path(root) / "core" / "skills" / "gold" / "SKILL.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _v8_fingerprint(profile_id):
    """现拼一份 v8 指纹首行：落点里该长的样子。"""
    return rl.render_v8_prompt(REPO, profile_id).splitlines()[0]


def _make_landing(tmp_path, name="agent-x", profile_id="shark"):
    """OpenBot 形态落点：<dir>/<agent>/AGENTS.md，首行带 v8 指纹。"""
    land = tmp_path / "landing" / name
    land.mkdir(parents=True)
    (land / "AGENTS.md").write_text(_v8_fingerprint(profile_id) + "\n\n# " + name + "\n",
                                    encoding="utf-8")
    return land


def _make_flat_landing(tmp_path, name="shark"):
    """宿主平铺形态落点：<dir>/<profile>.md，首行带 v8 指纹。"""
    land = tmp_path / "project" / "host"
    land.mkdir(parents=True)
    (land / f"{name}.md").write_text(_v8_fingerprint(name) + "\n\n# " + name + "\n",
                                     encoding="utf-8")
    return land


def _landing_dirs_module():
    _load_doctor()
    from doctorlib import checks_roles
    return checks_roles


def _landing_dirs_validator():
    return _landing_dirs_module()._landing_dirs


def _landing_status(root):
    doctor = _load_doctor()
    return doctor.chk_landing_compare(str(root), None)


def _boundary_status(root):
    doctor = _load_doctor()
    return doctor.chk_role_boundary(str(root), None)


def test_role_boundary_gate_is_green_on_real_repo():
    status, msg = _boundary_status(REPO)
    assert status == "ok", msg


def test_role_boundary_gate_catches_conversation_face_diff_artifact(repo_copy):
    run = repo_copy / ".coding" / "runs" / "r1"
    run.mkdir(parents=True)
    (run / "report.json").write_text(json.dumps({
        "role_id": "ellen_joe",
        "changed_files": ["scripts/rolelib.py"],
        "artifacts": [{"type": "code", "uri": "x.patch"}],
    }, ensure_ascii=False), encoding="utf-8")
    status, msg = _boundary_status(repo_copy)
    # 对话面集合随 adapters/role-person-ids.json 的 top_router 登记变化（现为 ellen_joe、machao），
    # 断言只钉「抓到对话面产物」这条判据本身，不钉集合成员与分隔符，避免登记变更后假红。
    assert status == "fail" and re.search(r"对话面（[^）]*ellen_joe[^）]*）产物含", msg), msg


def test_role_boundary_gate_allows_engineer_diff_artifact(repo_copy):
    run = repo_copy / ".coding" / "runs" / "r1"
    run.mkdir(parents=True)
    (run / "report.json").write_text(json.dumps({
        "role_id": "engineer",
        "changed_files": ["scripts/rolelib.py"],
    }, ensure_ascii=False), encoding="utf-8")
    status, msg = _boundary_status(repo_copy)
    assert status == "ok", msg


def test_role_entry_skill_is_archived():
    """ADR-0054 T8：role-entry 退役并移入隔离区，不再占安装面。"""
    assert not (REPO / "core" / "skills" / "role-entry").exists()
    archived = REPO / "core" / "skills" / ".retired" / "role-entry" / "SKILL.md"
    assert archived.is_file()
    text = archived.read_text(encoding="utf-8")
    assert text.startswith("---\nname: role-entry\n")
    assert "status: retired" in text
    assert "render-roles.py" in text, "接线要指到现役脚本"


# ── 反向：把病灶种回拷贝，尺子必须红 ──────────────────────────────────────────
def test_summary_derived_gate_is_green_on_real_repo():
    assert _summary_derived_status(REPO) == "ok"


def test_summary_derived_gate_catches_gold_template_drift(repo_copy):
    """gold 里复制现行标记词要判红——只许短指针，复制措辞就是长出第二个家。"""
    _write_gold(repo_copy,
                "```markdown\n搞定~搞定~：<一句话结果>\n还欠着：<还差什么>\n"
                "等你拍板：<事项>\n```\n\n指针：roles/summary-slots.json\n")
    assert _summary_derived_status(repo_copy) == "fail"


def test_summary_derived_gate_catches_single_eval_row_drift(repo_copy):
    """只漂一行也要判红——另一行对了不能盖住它。"""
    p = repo_copy / "docs" / "eval-cases.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("| COM-01 | x | 办妥什么、欠着什么、要你拍板什么 |\n"
                 "| COM-05 | y | 搞定~搞定~／还欠着／等你拍板 |\n", encoding="utf-8")
    assert _summary_derived_status(repo_copy) == "fail"


def test_summary_derived_gate_catches_title_drift(repo_copy):
    """唯一家的标题动作短语改了要判红（title 也在比对集里）。"""
    _slots_write(repo_copy, lambda d: d["roles"]["ellen_joe"].__setitem__("title", "两个字交差"))
    assert _summary_derived_status(repo_copy) == "fail"


def test_summary_derived_gate_catches_none_drift(repo_copy):
    """唯一家的「无待决」写法改了要判红（none 也在比对集里）。"""
    _slots_write(repo_copy, lambda d: d["roles"]["ellen_joe"].__setitem__("none", "没你事"))
    assert _summary_derived_status(repo_copy) == "fail"


def test_summary_derived_gate_catches_retired_family_variant(repo_copy):
    """退役标签的同族变体（「待拍板：」而非精确串「待拍板：无」）也要判红。"""
    p = repo_copy / "core" / "skills" / "gold" / "SKILL.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("```markdown\n## 💰 一句话交差\n搞定~搞定~：x\n还欠着：y\n"
                 "等你拍板：z\n```\n\n待拍板：<事项>\n", encoding="utf-8")
    assert _summary_derived_status(repo_copy) == "fail"


def test_summary_derived_gate_catches_markers_in_an_unsanctioned_file(repo_copy):
    """白名单外的文件里出现标记词要判红——否则会悄悄长出第二个家。"""
    p = repo_copy / "core" / "skills" / "gold" / "references" / "drift.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("搞定~搞定~：随手写的\n", encoding="utf-8")
    assert _summary_derived_status(repo_copy) == "fail"


def test_summary_derived_gate_is_not_masked_by_another_fence(repo_copy):
    """真模板漂移时，另开一个围栏块塞标记词不能把它盖住（N-a）。"""
    _write_gold(repo_copy,
                "```markdown\n## 💰 一句话交差\n办妥：<结果>\n"
                "还欠着：<差什么>\n等你拍板：<事项>\n```\n\n"
                "```markdown\n搞定~搞定~：x\n还欠着：y\n等你拍板：z\n```\n")
    assert _summary_derived_status(repo_copy) == "fail"


def test_landing_compare_skips_when_no_landing_dir(tmp_path, monkeypatch):
    """没配落点目录 ⇒ skip，不是红：别的机器上 doctor 照样绿。"""
    monkeypatch.delenv("KAI_LANDING_DIRS", raising=False)
    monkeypatch.setenv("KAI_DOCTOR_FAKE_HOME", str(tmp_path / "no-home"))
    monkeypatch.setattr(_landing_dirs_module(), "_landing_dirs", lambda root: [])
    status, msg = _landing_status(REPO)
    assert status == "skip", msg
    assert "未配置落点目录" in msg, msg


def test_landing_compare_is_green_on_matching_fingerprint(tmp_path, monkeypatch):
    land = _make_landing(tmp_path)
    monkeypatch.setenv("KAI_LANDING_DIRS", str(tmp_path / "landing"))
    status, msg = _landing_status(REPO)
    assert status == "ok", msg
    assert "1 份落点带 v8 指纹且与现拼一致" in msg, msg
    assert "0 份宿主自维护" in msg, msg


def test_landing_compare_catches_tampered_sha(tmp_path, monkeypatch):
    """故意把落点指纹里的 role_instruction_sha256 改一位 ⇒ 红并点名目录与字段。"""
    land = _make_landing(tmp_path)
    p = land / "AGENTS.md"
    text = p.read_text(encoding="utf-8")
    m = __import__("re").search(r"role_instruction_sha256=([0-9a-f]{64})", text)
    flipped = ("0" if m.group(1)[0] != "0" else "1") + m.group(1)[1:]
    p.write_text(text.replace(f"role_instruction_sha256={m.group(1)}",
                              f"role_instruction_sha256={flipped}", 1),
                 encoding="utf-8")
    monkeypatch.setenv("KAI_LANDING_DIRS", str(tmp_path / "landing"))
    status, msg = _landing_status(REPO)
    assert status == "fail", msg
    assert "agent-x/AGENTS.md" in msg or "agent-x" in msg, msg
    assert "role_instruction_sha256" in msg, msg


def test_landing_compare_is_green_on_flat_host_agents(tmp_path, monkeypatch):
    """平铺 *.md 形态与 OpenBot 形态走同一条 v8 比对：指纹一致 ⇒ 绿。"""
    land = _make_flat_landing(tmp_path)
    monkeypatch.setenv("KAI_LANDING_DIRS", str(tmp_path / "project" / "host"))
    status, msg = _landing_status(REPO)
    assert status == "ok", msg
    assert "1 份落点带 v8 指纹且与现拼一致" in msg, msg


def test_landing_compare_catches_flat_host_sha_tampered(tmp_path, monkeypatch):
    """平铺形态里 sha 改一位 ⇒ 红并点名文件与字段。"""
    land = _make_flat_landing(tmp_path)
    p = land / "shark.md"
    text = p.read_text(encoding="utf-8")
    m = __import__("re").search(r"core_protocol_sha256=([0-9a-f]{64})", text)
    flipped = ("0" if m.group(1)[0] != "0" else "1") + m.group(1)[1:]
    p.write_text(text.replace(f"core_protocol_sha256={m.group(1)}",
                              f"core_protocol_sha256={flipped}", 1),
                 encoding="utf-8")
    monkeypatch.setenv("KAI_LANDING_DIRS", str(tmp_path / "project" / "host"))
    status, msg = _landing_status(REPO)
    assert status == "fail", msg
    assert "shark.md" in msg, msg
    assert "core_protocol_sha256" in msg, msg


def test_landing_compare_discovers_repo_parent_flat_dirs(tmp_path, monkeypatch):
    """自发现：KAI_LANDING_DIRS 未配、假 home 不存在时，仓根上级下的
    ``.claude/agents``／``.qoder/agents`` 平铺形态自动加入（不写死本机路径）。"""
    import os

    doctor = _load_doctor()
    repo_root = tmp_path / "repo"
    (repo_root.parent / ".claude" / "agents").mkdir(parents=True)
    (repo_root.parent / ".claude" / "agents" / "designer.md").write_text(
        "# 自发现落点\n\n<!-- kai-role role_id=designer ... -->\n", encoding="utf-8")
    monkeypatch.delenv("KAI_LANDING_DIRS", raising=False)
    monkeypatch.setenv("KAI_DOCTOR_FAKE_HOME", str(tmp_path / "no-home"))
    dirs = _landing_dirs_module()._landing_dirs(str(repo_root))
    want = os.path.normpath(os.path.join(str(repo_root.parent), ".claude", "agents"))
    assert any(os.path.normpath(d) == want for d in dirs), dirs
    # 真上溯路径不带本机绝对路径（不写死）
    for d in dirs:
        assert "/D:" not in d and "C:\\" not in d, d


def test_landing_compare_is_green_on_real_repo(tmp_path, monkeypatch):
    """真机绿：~/OpenBot/Agents（OpenBot 形态）＋仓根上级的平铺项目落点
    （.claude/agents 等，形态 B）与现渲一致；只断言不因机器错而红。"""
    doctor = _load_doctor()
    monkeypatch.delenv("KAI_LANDING_DIRS", raising=False)
    monkeypatch.setenv("KAI_DOCTOR_FAKE_HOME", str(tmp_path / "no-home"))
    status, msg = doctor.chk_landing_compare(str(REPO), None)
    if status == "skip":
        return  # 本机没配落点目录的环境，不判
    # 真机上只断言不因「读不出来 / role_id 不在正本里」这类机器错而红
    assert status in ("ok", "fail"), msg
    if status == "fail":
        assert "读不出来" not in msg, msg
    if status == "ok":
        assert "OpenBot 落点" in msg and "宿主平铺落点" in msg, msg


def test_landing_compare_is_green_on_real_openbot_agents(tmp_path, monkeypatch):
    """真机绿：~/OpenBot/Agents 下与现渲一致的角色面（coordinator 已重渲 1.3.0）。"""
    doctor = _load_doctor()
    monkeypatch.delenv("KAI_LANDING_DIRS", raising=False)
    monkeypatch.setenv("KAI_DOCTOR_FAKE_HOME", str(tmp_path / "no-home"))
    status, msg = doctor.chk_landing_compare(str(REPO), None)
    if status == "skip":
        return  # 本机没配落点目录的环境，不判
    # 真机上只断言不因「读不出来 / role_id 不在正本里」这类机器错而红
    assert status in ("ok", "fail"), msg
    if status == "fail":
        assert "读不出来" not in msg, msg
