# -*- coding: utf-8 -*-
"""doctor 在假仓（tmp_path）上的行为：每种违规都得红，一切正常才绿。"""

import json
import os
import subprocess
import sys

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
DOCTOR = os.path.join(REPO, "scripts", "doctor.py")

SKILL_MD = """---
name: {name}
status: active
approved_by: human:kaikaikid
approved: 2026-10-22
sources:
  - resource: "x"
    note: "y"
description: >
  {name} 的说明。
version: 1.0.0
updated: 2026-10-22
---

# {name}

正文。
"""


def make_repo(tmp_path, skills=("alpha",)):
    """造一个处处合规的假仓：注册表、SKILL.md、VERSION、README、.gitattributes 都齐。"""
    root = tmp_path / "repo"
    (root / "skills").mkdir(parents=True)
    entries = []
    for name in skills:
        d = root / "skills" / name
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text(SKILL_MD.format(name=name), encoding="utf-8")
        entries.append({"name": name, "path": f"skills/{name}", "kind": "framework",
                        "scope": "global", "install": "auto", "summary": "一句话"})
    (root / "registry.json").write_text(
        json.dumps({"schema": "kai-mode-registry/1", "version": 1, "skills": entries}, ensure_ascii=False),
        encoding="utf-8")
    (root / "VERSION").write_text("9.9.9\n", encoding="utf-8")
    (root / "README.md").write_text("# 假仓\n\n状态：9.9.9\n", encoding="utf-8")
    (root / ".gitattributes").write_text("* text=auto\n*.bat text eol=crlf\n", encoding="utf-8")
    # pointer-targets 会解析 SKILL_WITH_CMD 里的 `python scripts/gate.py`：假仓也要有实体，
    # 否则「处处合规的假仓」被指针检查判红（假仓的合规面包含脚本可解析）。
    (root / "scripts").mkdir()
    (root / "scripts" / "gate.py").write_text("# 假门脚本\n", encoding="utf-8")
    # 15 handoff-slots / 18 canon-dup 的必需件：假仓也要齐，否则 clean_repo 不是绿的
    for slot in ("00-inbox", "10-session", "20-plan", "30-research",
                 "40-review", "50-comms", "60-board", "90-archive"):
        (root / "handoff" / slot).mkdir(parents=True, exist_ok=True)
    (root / "handoff" / "README.md").write_text("# handoff\n\n假仓规范。\n", encoding="utf-8")
    (root / "docs").mkdir()
    (root / "docs" / "canon.json").write_text(json.dumps({
        "retired_terms": [], "scan_roots": ["skills"], "exempt": [], "canon_keys": [],
    }, ensure_ascii=False), encoding="utf-8")
    # project-aliases 是解耦门取项目 legacy 名的唯一来源（ADR-0049 D9）：「处处合规的假仓」得带一份最小别名表，
    # 否则 project-aliases 判据自己会红，假仓不再「处处合规」。
    (root / "manifests").mkdir(exist_ok=True)
    (root / "manifests" / "project-aliases.json").write_text(json.dumps({
        "schema": "kai-project-aliases/1",
        "canonical": "fake-proj",
        "projects": [{"canonical": "fake-proj", "legacy": ["fake-legacy-proj"], "banks": {}, "data_face": []}],
    }, ensure_ascii=False), encoding="utf-8")
    return root


def make_library(tmp_path, root, skills=("alpha",), marker_root=None):
    """造假中央库：`<tmp>/lib/skills/<名>/…` ＋ 可选 `<tmp>/lib/.kai-mode-source.json`。"""
    lib_root = tmp_path / "lib"
    lib = lib_root / "skills"
    lib.mkdir(parents=True)
    for name in skills:
        d = lib / name
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text((root / "skills" / name / "SKILL.md").read_text(encoding="utf-8"),
                                    encoding="utf-8")
    if marker_root is not None:
        (lib_root / ".kai-mode-source.json").write_text(
            json.dumps({"schema": "kai-mode-source/1", "root": str(marker_root),
                        "applied_at": "2026-10-22T00:00:00+00:00", "skills": len(skills)},
                       ensure_ascii=False), encoding="utf-8")
    return lib


def run_doctor(root, *extra, library=None, isolate_home=True):
    """跑 doctor（子进程）。默认把中央库从环境里摘掉（HOME 指到空目录）⇒ 第 13 项跳过，
    免得测到本机真库；要用假库就传 `library=`。"""
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONDONTWRITEBYTECODE="1")
    env.pop("KAI_MAGPIE_LIBRARY", None)
    if library:
        env["KAI_MAGPIE_LIBRARY"] = str(library)
    if isolate_home:
        fake_home = str(root.parent / "fakehome")
        os.makedirs(fake_home, exist_ok=True)
        env["HOME"] = fake_home
        env["USERPROFILE"] = fake_home
    p = subprocess.run([sys.executable, DOCTOR, "--root", str(root), "--json", *extra],
                       capture_output=True, text=True, encoding="utf-8", env=env)
    return p.returncode, json.loads(p.stdout)


def status_of(data, cid):
    return next(c["status"] for c in data["checks"] if c["id"] == cid)


def detail_of(data, cid):
    return next(c["detail"] for c in data["checks"] if c["id"] == cid)


def test_clean_repo_is_green(tmp_path):
    root = make_repo(tmp_path)
    rc, data = run_doctor(root)
    assert data["ok"] is True
    assert rc == 0
    assert not [c for c in data["checks"] if c["status"] == "fail"]


def test_unregistered_skill_dir_is_red(tmp_path):
    root = make_repo(tmp_path)
    ghost = root / "skills" / "ghost"
    ghost.mkdir()
    (ghost / "SKILL.md").write_text(SKILL_MD.format(name="ghost"), encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "unregistered-skill") == "fail"
    assert "ghost" in detail_of(data, "unregistered-skill")


def test_missing_frontmatter_field_is_red(tmp_path):
    root = make_repo(tmp_path)
    md = root / "skills" / "alpha" / "SKILL.md"
    md.write_text(SKILL_MD.format(name="alpha").replace("approved_by: human:kaikaikid\n", ""),
                  encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "skill-frontmatter") == "fail"


def test_frontmatter_name_mismatch_is_red(tmp_path):
    root = make_repo(tmp_path)
    md = root / "skills" / "alpha" / "SKILL.md"
    md.write_text(SKILL_MD.format(name="alpha").replace("name: alpha", "name: beta"),
                  encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "skill-frontmatter") == "fail"
    assert "三处不一致" in detail_of(data, "skill-frontmatter")


def test_unquoted_colon_in_frontmatter_is_red(tmp_path):
    root = make_repo(tmp_path)
    md = root / "skills" / "alpha" / "SKILL.md"
    md.write_text(SKILL_MD.format(name="alpha").replace(
        "description: >\n  alpha 的说明。", "description: alpha: 冒号"), encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "frontmatter-yaml") == "fail"
    assert ": " in detail_of(data, "frontmatter-yaml")


def test_quoted_colon_in_frontmatter_is_green(tmp_path):
    root = make_repo(tmp_path)
    md = root / "skills" / "alpha" / "SKILL.md"
    md.write_text(SKILL_MD.format(name="alpha").replace(
        "description: >\n  alpha 的说明。", 'description: "alpha: 冒号"'), encoding="utf-8")
    rc, data = run_doctor(root)
    assert status_of(data, "frontmatter-yaml") == "ok"
    assert rc == 0


def test_reserved_char_frontmatter_is_red(tmp_path):
    root = make_repo(tmp_path)
    md = root / "skills" / "alpha" / "SKILL.md"
    md.write_text(SKILL_MD.format(name="alpha").replace(
        "description: >\n  alpha 的说明。", "description: @reserved"), encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "frontmatter-yaml") == "fail"
    assert "保留字符" in detail_of(data, "frontmatter-yaml")


def test_host_token_in_skill_is_red(tmp_path):
    root = make_repo(tmp_path)
    (root / "skills" / "alpha" / "notes.md").write_text(
        "起会话用 create_chat_session。\n", encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "host-neutral") == "fail"
    assert "create_chat_session" in detail_of(data, "host-neutral")


def test_host_token_in_adapters_is_allowed(tmp_path):
    root = make_repo(tmp_path)
    (root / "adapters").mkdir()
    (root / "adapters" / "qoder.md").write_text("qoder_cron list\n", encoding="utf-8")
    rc, data = run_doctor(root)
    assert status_of(data, "host-neutral") == "ok"
    assert rc == 0


def test_broken_relative_link_is_red(tmp_path):
    root = make_repo(tmp_path)
    md = root / "skills" / "alpha" / "SKILL.md"
    md.write_text(SKILL_MD.format(name="alpha") + "\n见 [别的](../missing/SKILL.md)\n", encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "broken-link") == "fail"


def test_machine_absolute_path_is_red(tmp_path):
    root = make_repo(tmp_path)
    (root / "skills" / "alpha" / "notes.md").write_text("板写到 D:\\boards\\airport\n", encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "machine-path") == "fail"
    assert "D:" in detail_of(data, "machine-path")


def test_machine_path_allow_marker_is_exempt(tmp_path):
    root = make_repo(tmp_path)
    (root / "skills" / "alpha" / "notes.md").write_text(
        "板写到 D:\\boards\\airport  # doctor:allow-machine-path\n", encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 0
    assert status_of(data, "machine-path") == "ok"


def test_version_mismatch_is_red(tmp_path):
    root = make_repo(tmp_path)
    (root / "README.md").write_text("# 假仓\n\n状态：0.0.1\n", encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "version-in-readme") == "fail"


def test_missing_registry_is_red(tmp_path):
    root = make_repo(tmp_path)
    (root / "registry.json").unlink()
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "registry-file") == "fail"


def test_registered_path_missing_is_red(tmp_path):
    root = make_repo(tmp_path)
    (root / "skills" / "alpha" / "SKILL.md").unlink()
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "missing-skill-path") == "fail"


def test_bad_install_enum_is_red(tmp_path):
    root = make_repo(tmp_path)
    data = json.loads((root / "registry.json").read_text(encoding="utf-8"))
    data["skills"][0]["install"] = "sometimes"
    (root / "registry.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    rc, out = run_doctor(root)
    assert rc == 1
    assert status_of(out, "registry-fields") == "fail"


def test_canon_wake_fence_phrase_is_red(tmp_path):
    root = make_repo(tmp_path)
    (root / "docs" / "canon.json").write_text(json.dumps({
        "retired_terms": [], "scan_roots": ["skills"], "exempt": [],
        "canon_keys": [{
            "key": "wake-fence",
            "home": "docs/adr/0010-role-wake-fence.md",
            "pattern": "拉起继任角色会话",
            "forbidden": ["skills"],
        }],
    }, ensure_ascii=False), encoding="utf-8")
    (root / "skills" / "alpha" / "notes.md").write_text(
        "发现停摆就拉起继任角色会话。\n", encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "canon-dup") == "fail"
    assert "wake-fence" in detail_of(data, "canon-dup")


def test_canon_value_restatement_is_red(tmp_path):
    """可调数值（施工中名额）只许住 home：技能里出现同义复述即红。"""
    root = make_repo(tmp_path)
    (root / "loops").mkdir()
    (root / "loops" / "loop-protocol.md").write_text("名额：各同时最多 2 张 issue。\n", encoding="utf-8")
    (root / "docs" / "canon.json").write_text(json.dumps({
        "retired_terms": [], "scan_roots": ["skills"], "exempt": [],
        "canon_keys": [{
            "key": "pilot-wip",
            "home": "loops/loop-protocol.md",
            "pattern": "(最多|各|只能)\\s*2\\s*张|2\\s*张施工中",
            "forbidden": ["skills"],
        }],
    }, ensure_ascii=False), encoding="utf-8")
    (root / "skills" / "alpha" / "notes.md").write_text("engineer 最多 2 张施工中。\n", encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "canon-dup") == "fail"
    assert "pilot-wip" in detail_of(data, "canon-dup")


def test_sources_dead_path_is_red(tmp_path):
    """sources 里的路径必须指向随装件；自然语言条目（含空白）不判路径。"""
    root = make_repo(tmp_path)
    md = root / "skills" / "alpha" / "SKILL.md"
    text = md.read_text(encoding="utf-8").replace(
                'sources:\n  - resource: "x"\n    note: "y"\n',
        'sources:\n'
        '  - resource: "references/nope.md"\n'
        '    note: "死指针"\n'
        '  - resource: "上游 mattpocock/skills 的某件（未入库）"\n'
        '    note: "自然语言出处，不该被判路径"\n')
    md.write_text(text, encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    detail = detail_of(data, "broken-link")
    assert "references/nope.md" in detail
    assert "mattpocock" not in detail


def test_sources_shipped_path_is_green(tmp_path):
    """sources 指向本技能内真实文件（含花括号展开）时不许假红。"""
    root = make_repo(tmp_path, skills=("alpha", "beta"))
    (root / "skills" / "alpha" / "references").mkdir()
    (root / "skills" / "alpha" / "references" / "source.md").write_text("x\n", encoding="utf-8")
    md = root / "skills" / "alpha" / "SKILL.md"
    md.write_text(md.read_text(encoding="utf-8").replace(
                'sources:\n  - resource: "x"\n    note: "y"\n',
        'sources:\n'
        '  - resource: "references/source.md"\n'
        '    note: "本技能文件"\n'
        '  - resource: "skills/{alpha,beta}/SKILL.md"\n'
        '    note: "花括号展开两条都真"\n'), encoding="utf-8")
    rc, data = run_doctor(root)
    assert status_of(data, "broken-link") == "ok", detail_of(data, "broken-link")


def test_install_profiles_bad_reference_is_red(tmp_path):
    root = make_repo(tmp_path)
    (root / "manifests").mkdir(exist_ok=True)
    (root / "manifests" / "install-profiles.json").write_text(json.dumps({
        "schema": "kai-mode-install-profiles/1", "version": 1,
        "profiles": {
            "core": {"skills": ["alpha"]},
            "full": {"skills": ["alpha", "ghost"]},
        },
    }, ensure_ascii=False), encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "install-profiles") == "fail"
    assert "ghost" in detail_of(data, "install-profiles")


def test_install_set_must_match_registry(tmp_path):
    """注册表说这条要装（install:auto），magpie-sync 却装不了（没 name）⇒ 两边对不上 ⇒ 红。"""
    root = make_repo(tmp_path)
    data = json.loads((root / "registry.json").read_text(encoding="utf-8"))
    data["skills"].append({"path": "skills/ghost2", "kind": "personal",
                            "scope": "owner", "install": "auto", "summary": "x"})
    (root / "registry.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    rc, out = run_doctor(root)
    assert rc == 1
    assert status_of(out, "install-set-match") == "fail"


# ── 13 install-sync：装机同步（库拷贝 vs 本仓 ＋ 装机来源标记）────────────────────


def test_install_sync_green_when_library_matches(tmp_path):
    root = make_repo(tmp_path)
    lib = make_library(tmp_path, root, marker_root=root)
    rc, data = run_doctor(root, library=lib)
    assert status_of(data, "install-sync") == "ok"
    assert "逐字相同" in detail_of(data, "install-sync")
    assert rc == 0


def test_install_sync_red_when_library_content_differs(tmp_path):
    root = make_repo(tmp_path)
    lib = make_library(tmp_path, root, marker_root=root)
    bad = lib / "alpha" / "SKILL.md"
    bad.write_text(bad.read_text(encoding="utf-8") + " ", encoding="utf-8")
    rc, data = run_doctor(root, library=lib)
    assert rc == 1
    assert status_of(data, "install-sync") == "fail"
    detail = detail_of(data, "install-sync")
    assert "alpha/SKILL.md" in detail and "内容不符" in detail
    assert "apply --root" in detail  # 给出修法


def test_install_sync_red_when_library_missing_a_file(tmp_path):
    root = make_repo(tmp_path)
    lib = make_library(tmp_path, root, marker_root=root)
    (lib / "alpha" / "SKILL.md").unlink()
    rc, data = run_doctor(root, library=lib)
    assert rc == 1
    assert status_of(data, "install-sync") == "fail"
    assert "缺件" in detail_of(data, "install-sync")


def test_install_sync_red_when_marker_missing(tmp_path):
    root = make_repo(tmp_path)
    lib = make_library(tmp_path, root, marker_root=None)  # 不写标记
    rc, data = run_doctor(root, library=lib)
    assert rc == 1
    assert status_of(data, "install-sync") == "fail"
    detail = detail_of(data, "install-sync")
    assert "没钉死" in detail
    assert "apply --root" in detail


def test_install_sync_red_when_marker_points_elsewhere(tmp_path):
    root = make_repo(tmp_path)
    other = tmp_path / "otherrepo"
    other.mkdir()
    lib = make_library(tmp_path, root, marker_root=other)
    rc, data = run_doctor(root, library=lib)
    assert rc == 1
    assert status_of(data, "install-sync") == "fail"
    detail = detail_of(data, "install-sync")
    assert str(other) in detail  # 点名那个别的仓


def test_install_sync_skipped_when_no_library(tmp_path):
    root = make_repo(tmp_path)
    rc, data = run_doctor(root)  # 不给 library，且 HOME 指向空目录 ⇒ 库定位不到
    assert status_of(data, "install-sync") == "skip"
    assert rc == 0  # 跳过不是红


def test_install_sync_present_in_json_output(tmp_path):
    root = make_repo(tmp_path)
    rc, data = run_doctor(root)
    ids = [c["id"] for c in data["checks"]]
    assert "install-sync" in ids
    assert len(ids) >= 19  # 项数随门增长；这里只锁 install-sync 在列，不锁死总数


# ── 24 package-layout：三层打包边界 ───────────────────────────────────────────
def add_layout(root, *, handoff_files=None, exclude_dirs=None, config_from=None):
    """给假仓加一份最小清单：安装面 + 骨架。"""
    (root / "manifests").mkdir(exist_ok=True)
    (root / "templates").mkdir(exist_ok=True)
    (root / "templates" / "kai-mode.project.json").write_text("{}\n", encoding="utf-8")
    (root / "templates" / "GLOSSARY.md").write_text("# GLOSSARY\n", encoding="utf-8")
    (root / "templates" / "push-policy.md").write_text("# 推送政策\n", encoding="utf-8")
    (root / "templates" / "dual-repo.md").write_text("# 双仓库开发规范\n\nQ1：{{Q1}}\n", encoding="utf-8")
    (root / "templates" / "agents").mkdir()
    for name in ("issue-tracker.md", "triage-labels.md", "domain.md"):
        (root / "templates" / "agents" / name).write_text("# 项目规范\n", encoding="utf-8")
    files = handoff_files if handoff_files is not None else {"handoff/README.md": "handoff/README.md"}
    layout = {
        "schema": "kai-mode-package-layout/1",
        "repo_only": ["docs/"],
        "host_payload": {
            "source": "registry.json#plugins",
            "exclude_dirs": exclude_dirs or ["tests", "__pycache__", ".pytest_cache"],
            "exclude_suffixes": [".pyc"],
        },
        "project_scaffold": {
            "config": {
                "from": config_from or "templates/kai-mode.project.json",
                "to": ".ai/kai-mode.project.json",
            },
            "glossary": {"from": "templates/GLOSSARY.md", "to": "GLOSSARY.md"},
            "push_policy": {"from": "templates/push-policy.md", "to": ".ai/push-policy.md"},
            "dual_repo": {"from": "templates/dual-repo.md", "to": ".ai/dual-repo.md"},
            "norms": {"files": {
                "templates/agents/issue-tracker.md": "docs/agents/issue-tracker.md",
                "templates/agents/triage-labels.md": "docs/agents/triage-labels.md",
                "templates/agents/domain.md": "docs/agents/domain.md",
            }},
            "handoff": {
                "slots": ["00-inbox", "60-board"],
                "monthly_slots": ["00-inbox"],
                "board_slot": "60-board",
                "board_children": ["open"],
                "files": files,
            },
            "adr_dir": "docs/adr",
            "placeholder": ".gitkeep",
        },
    }
    (root / "manifests" / "package-layout.json").write_text(
        json.dumps(layout, ensure_ascii=False), encoding="utf-8")


def test_package_layout_absent_is_skip(tmp_path):
    root = make_repo(tmp_path)
    rc, data = run_doctor(root)
    assert status_of(data, "package-layout") == "skip"
    assert rc == 0


def test_package_layout_source_tests_are_allowed(tmp_path):
    """源仓里的 tests/ 是本仓开发件：只要安装面排除它，就不该判红。"""
    root = make_repo(tmp_path)
    add_layout(root)
    (root / "skills" / "alpha" / "tests").mkdir()
    (root / "skills" / "alpha" / "tests" / "test_a.py").write_text("def test_a():\n    pass\n",
                                                                  encoding="utf-8")
    rc, data = run_doctor(root)
    assert status_of(data, "package-layout") == "ok"
    assert rc == 0


def test_package_layout_exclude_missing_is_red(tmp_path):
    root = make_repo(tmp_path)
    add_layout(root, exclude_dirs=["__pycache__", ".pytest_cache"])
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "package-layout") == "fail"
    assert "tests" in detail_of(data, "package-layout")


def test_package_layout_history_source_is_red(tmp_path):
    root = make_repo(tmp_path)
    hist = root / "handoff" / "40-review" / "2026-10"
    hist.mkdir(parents=True)
    (hist / "dev-record.md").write_text("# 本仓开发记录\n", encoding="utf-8")
    add_layout(root, handoff_files={"handoff/40-review/2026-10/dev-record.md": "handoff/x.md"})
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "package-layout") == "fail"
    assert "越界" in detail_of(data, "package-layout")


def test_package_layout_missing_source_is_red(tmp_path):
    root = make_repo(tmp_path)
    add_layout(root, config_from="templates/nope.json")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "package-layout") == "fail"
    assert "源件不存在" in detail_of(data, "package-layout")


# ── 26 config-instance：实跑 init-project，实例里不许有虚构值 ────────────────
def add_init(root, gates_extra=None):
    """把真 init-project 装进假仓，并写一份最小 schema 模板；gates_extra 用来塞「没被问答的门」。"""
    import shutil
    (root / "scripts").mkdir(exist_ok=True)
    shutil.copyfile(os.path.join(REPO, "scripts", "init-project.py"),
                    str(root / "scripts" / "init-project.py"))
    tpl = {
        "schema": 5, "_note_0": "t", "project": "<project-name>",
        "host": {"_note": "n", "adapter": "<qoder|codex>"},
        "registry": {"_note": "n", "playbooks": [{"name": "gold", "trigger": "/gold",
                                                   "route": "gold", "notes": "n"}],
                     "adrs": {"dir": "<adr-dir>"}, "rules": {"dir": ".ai/rules"},
                     "skills": {"project_skills_dir": ".ai/skills/project-skills"}},
        "paths": {"_note": "n", "handoff_dir": "handoff", "ideas_dir": "ideas",
                  "audit_dir": None, "module_cards": None, "dashboard": None,
                  "state_dir": ".git/kai-mode"},
        "runtime": {"_note": "n",
                    "backend_python": {"discover": "env", "var": "KAI_BACKEND_PYTHON",
                                       "fallback": {"discover": "main_tree", "rel": "runtimes/python/Scripts/python.exe"}},
                    "node": {"discover": "main_tree", "rel": "runtimes/node/node.exe"},
                    "deps": {"check_dir_rel": None}},
        "gates": dict({"_note": "n", "finish_cmd": ""}, **(gates_extra or {})),
        "issue": {"_note": "n", "platform": "github", "repo": "<owner>/<repo>",
                  "boom_summary_ticket": None},
    }
    (root / "templates" / "kai-mode.project.json").write_text(
        json.dumps(tpl, ensure_ascii=False, indent=2), encoding="utf-8")


def test_config_instance_preset_gate_is_red(tmp_path):
    root = make_repo(tmp_path)
    add_layout(root)
    add_init(root, {"ready": "scripts/ready.py", "env_doctor": "scripts/env-doctor.py"})
    rc, data = run_doctor(root)
    assert rc == 1
    detail = detail_of(data, "config-instance")
    assert status_of(data, "config-instance") == "fail"
    assert "没被问答的门" in detail
    assert "ready" in detail and "env_doctor" in detail


def test_config_instance_machine_path_is_red(tmp_path):
    root = make_repo(tmp_path)
    add_layout(root)
    add_init(root)
    p = root / "templates" / "kai-mode.project.json"
    tpl = json.loads(p.read_text(encoding="utf-8"))
    tpl["paths"]["audit_dir"] = "C:" + chr(92) + "Users" + chr(92) + "kaikaikid" + chr(92) + "audit"
    p.write_text(json.dumps(tpl, ensure_ascii=False, indent=2), encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert "机器绝对路径进了实例" in detail_of(data, "config-instance")


def test_config_instance_clean_is_green(tmp_path):
    root = make_repo(tmp_path)
    add_layout(root)
    add_init(root)
    rc, data = run_doctor(root)
    assert status_of(data, "config-instance") == "ok", detail_of(data, "config-instance")


# ── 25 payload-refs：安装面零开发史引用（ADR-0013） ──────────────────────────
def test_payload_refs_external_link_is_red(tmp_path):
    root = make_repo(tmp_path)
    (root / "skills" / "alpha" / "notes.md").write_text(
        "[协议](../../loops/loop-protocol.md)\n", encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "payload-refs") == "fail"
    assert "不随技能安装" in detail_of(data, "payload-refs")


def test_payload_refs_framework_url_is_red(tmp_path):
    root = make_repo(tmp_path)
    # 框架仓 URL 的匹配式从市场清单的 owner+name 派生（体检 L9），假仓也要有这两项
    (root / ".claude-plugin").mkdir(exist_ok=True)
    (root / ".claude-plugin" / "marketplace.json").write_text(
        json.dumps({"name": "kai-mode", "owner": {"name": "kaikaikid"}, "plugins": []},
                   ensure_ascii=False), encoding="utf-8")
    (root / "skills" / "alpha" / "notes.md").write_text(
        "详见 [README](https://github.com/kaikaikid/kai-mode/blob/main/README.md)\n",
        encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    detail = detail_of(data, "payload-refs")
    assert status_of(data, "payload-refs") == "fail"
    assert "框架仓 URL" in detail


def test_payload_refs_adr_citation_is_red(tmp_path):
    root = make_repo(tmp_path)
    (root / "skills" / "alpha" / "notes.md").write_text(
        "唤醒围栏的判据正本：ADR-0010。\n", encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    assert "框架 ADR 编号" in detail_of(data, "payload-refs")


def test_payload_refs_maintainer_gate_is_red(tmp_path):
    root = make_repo(tmp_path)
    (root / "skills" / "alpha" / "notes.md").write_text(
        "- `python scripts/doctor.py --with-tests` 全绿。\n"
        "- 项目仓 `python scripts/env-doctor.py --hooks` 全绿（这条合法）。\n",
        encoding="utf-8")
    rc, data = run_doctor(root)
    assert rc == 1
    detail = detail_of(data, "payload-refs")
    assert "维护者门禁命令" in detail
    assert "env-doctor" not in detail


def test_payload_refs_sibling_skill_is_green(tmp_path):
    root = make_repo(tmp_path, skills=("alpha", "beta"))
    (root / "skills" / "alpha" / "notes.md").write_text(
        "[beta](../beta/SKILL.md)\n\n判据正本：框架仓 `loops/loop-protocol.md`（不随技能安装）。\n",
        encoding="utf-8")
    rc, data = run_doctor(root)
    assert status_of(data, "payload-refs") == "ok"
    assert rc == 0


# ── 08 tracked-cache：缓存、运行数据与本仓开发流水都不许被跟踪 ────────────────
def _git_init_add(root, force_paths=()):
    subprocess.run(["git", "-C", str(root), "init", "-q"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True, capture_output=True)
    for rel in force_paths:
        subprocess.run(["git", "-C", str(root), "add", "-f", rel], check=True,
                       capture_output=True)


def test_tracked_runtime_data_is_red(tmp_path):
    root = make_repo(tmp_path)
    (root / "session.db").write_text("x", encoding="utf-8")
    (root / "agent-data").mkdir()
    (root / "agent-data" / "run.txt").write_text("x", encoding="utf-8")
    _git_init_add(root, ("session.db", "agent-data/run.txt"))
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "tracked-cache") == "fail"
    detail = detail_of(data, "tracked-cache")
    assert "session.db" in detail
    assert "agent-data" in detail


def test_tracked_clean_repo_is_green(tmp_path):
    root = make_repo(tmp_path)
    _git_init_add(root)
    rc, data = run_doctor(root)
    assert status_of(data, "tracked-cache") == "ok"
    assert rc == 0


def test_tracked_handoff_flow_is_red(tmp_path):
    """本仓开发流水（日期目录里的评审件、看板工单）被跟踪 ⇒ 红。"""
    root = make_repo(tmp_path)
    add_layout(root)
    d = root / "handoff" / "40-review" / "2026-10"
    d.mkdir(parents=True)
    (d / "2026-10-24-x-review.md").write_text("# 评审\n", encoding="utf-8")
    b = root / "handoff" / "60-board" / "open"
    b.mkdir(parents=True)
    (b / "2026-10-24-x-task.md").write_text("# 工单\n", encoding="utf-8")
    _git_init_add(root)
    rc, data = run_doctor(root)
    assert rc == 1
    detail = detail_of(data, "tracked-cache")
    assert "2026-10-24-x-review.md" in detail
    assert "2026-10-24-x-task.md" in detail
    assert "handoff/README.md" not in detail


def test_tracked_handoff_spec_files_are_green(tmp_path):
    """规范件、模板与槽位/看板状态占位 .gitkeep 是骨架源 ⇒ 绿。"""
    root = make_repo(tmp_path)
    add_layout(root, handoff_files={
        "handoff/README.md": "handoff/README.md",
        "handoff/60-board/README.md": "handoff/60-board/README.md",
        "handoff/templates/HANDOFF-template.md": "handoff/templates/HANDOFF-template.md",
    })
    (root / "handoff" / "60-board" / "README.md").write_text("# 看板\n", encoding="utf-8")
    (root / "handoff" / "templates").mkdir()
    (root / "handoff" / "templates" / "HANDOFF-template.md").write_text("# 模板\n", encoding="utf-8")
    (root / "handoff" / "40-review" / ".gitkeep").write_text("", encoding="utf-8")
    (root / "handoff" / "60-board" / "open").mkdir()
    (root / "handoff" / "60-board" / "open" / ".gitkeep").write_text("", encoding="utf-8")
    _git_init_add(root)
    rc, data = run_doctor(root)
    assert status_of(data, "tracked-cache") == "ok"


# ── 28 command-surface ──────────────────────────────────────────────────────

SKILL_WITH_CMD = """---
name: {name}
status: active
approved_by: human:kaikaikid
approved: 2026-10-26
sources: []
description: >
  {name} 的说明。
version: 1.0.0
updated: 2026-10-26
allowed-tools: {at}
---

# {name}

## 验证命令

```bash
python scripts/gate.py --ticket 1
```
"""


def _set_skill_md(root, name, at):
    (root / "skills" / name / "SKILL.md").write_text(
        SKILL_WITH_CMD.format(name=name, at=at), encoding="utf-8")


def test_command_surface_uncovered_is_red(tmp_path):
    """正文声明要跑 python，工具面只给 git ⇒ 必须红，并点名是哪个技能缺哪个命令。"""
    root = make_repo(tmp_path)
    _set_skill_md(root, "alpha", "Bash(git:*) Read Grep")
    rc, data = run_doctor(root)
    assert rc == 1
    assert status_of(data, "command-surface") == "fail"
    detail = detail_of(data, "command-surface")
    assert "alpha 缺 Bash(python:*)" in detail
    assert "Bash(python:*)" in detail


def test_command_surface_covered_is_green(tmp_path):
    """同一条命令登记进 allowed-tools 就绿，且绿话要打印覆盖面（扫了几份、几条）。"""
    root = make_repo(tmp_path)
    _set_skill_md(root, "alpha", "Bash(git:*) Bash(python:*) Read Grep")
    rc, data = run_doctor(root)
    assert rc == 0, data
    assert status_of(data, "command-surface") == "ok"
    assert "1 条命令" in detail_of(data, "command-surface")


def test_command_surface_wildcard_bash_is_green(tmp_path):
    """`Bash(*)` 与裸 `Bash` 都算全覆盖；串接命令按每段各量一次。"""
    root = make_repo(tmp_path)
    _set_skill_md(root, "alpha", "Bash(*) Read")
    assert status_of(run_doctor(root)[1], "command-surface") == "ok"
    _set_skill_md(root, "alpha", "Read Grep Bash")
    assert status_of(run_doctor(root)[1], "command-surface") == "ok"
    _set_skill_md(root, "alpha", "Bash(gh:*) Bash(python:*)")
    (root / "skills" / "alpha" / "SKILL.md").write_text(
        SKILL_WITH_CMD.format(name="alpha", at="Bash(gh:*) Bash(python:*)").replace(
            "python scripts/gate.py --ticket 1",
            "cd repo && python scripts/gate.py; gh issue view 1"),
        encoding="utf-8")
    rc, data = run_doctor(root)
    assert status_of(data, "command-surface") == "ok", detail_of(data, "command-surface")


def test_command_surface_shape_edge_cases(tmp_path):
    """量具本身不能假绿也不能假红：真管道要量到、jq 程序与 heredoc 正文不算命令、
    大写与 `$( )` 与行内注释都要归一、细粒度 `Bash(git:add:*)` 算覆盖。"""
    root = make_repo(tmp_path)

    def one(cmd, at):
        p = root / "skills" / "alpha" / "SKILL.md"
        base = SKILL_WITH_CMD.split("```bash")[0].replace("{at}", at).replace("{name}", "alpha")
        p.write_text(base + "```bash\n" + cmd + "\n```\n", encoding="utf-8")
        return run_doctor(root)[1]

    # ① 真管道后的命令必须量到：jq 没登记 ⇒ 红（假绿＝漏量）
    data = one("git log --oneline | jq .title", "Bash(git:*) Read")
    assert status_of(data, "command-surface") == "fail"
    assert "alpha 缺 Bash(jq:*)" in detail_of(data, "command-surface")
    # ② jq 里的程序文本不是命令（假红）：`--jq '{…select(.body|startswith(…))…}'`
    data = one('gh issue view 1 --jq \'{[.comments[]|select(.body|startswith("verdict="))]|last}\'',
               "Bash(gh:*) Read")
    assert status_of(data, "command-surface") == "ok", detail_of(data, "command-surface")
    # ③ 花括号展开 `main|deputy` 不是命令（假红）
    data = one("python gate.py --lane main|deputy", "Bash(python:*) Read")
    assert status_of(data, "command-surface") == "ok", detail_of(data, "command-surface")
    # ④ heredoc 正文不算命令（假红）
    data = one("cat > f.json <<EOF\npython -c 'x'\nEOF", "Bash(cat:*) Read")
    assert status_of(data, "command-surface") == "ok", detail_of(data, "command-surface")
    # ⑤ 大写首词、`$( )`、行内注释都要归一
    data = one("Python gate.py --check  # 跑一下", "Bash(python:*) Read")
    assert status_of(data, "command-surface") == "ok", detail_of(data, "command-surface")
    data = one("echo $(python gate.py) && gh issue close 1", "Bash(echo:*) Bash(gh:*) Read")
    assert status_of(data, "command-surface") == "ok", detail_of(data, "command-surface")
    data = one("echo $(python gate.py) && gh issue close 1", "Bash(echo:*) Read")
    assert status_of(data, "command-surface") == "fail"
    assert "alpha 缺 Bash(gh:*)" in detail_of(data, "command-surface")
    # ⑥ 细粒度前缀算覆盖
    data = one("git add -A", "Bash(git:add:*) Read")
    assert status_of(data, "command-surface") == "ok", detail_of(data, "command-surface")


def test_marketplace_layout_registry_file_check(tmp_path):
    """测试市场清单的注册表文件检查"""
    root = tmp_path / "repo"
    root.mkdir()

    # Create marketplace.json
    marketplace = {
        "name": "kai-mode",
        "plugins": [
            {
                "name": "airport",
                "source": "./airport",
                "description": "五岗位剧本"
            },
            {
                "name": "core",
                "source": "./core",
                "description": "统一入口、装机"
            }
        ]
    }
    (root / ".claude-plugin").mkdir()
    with open(root / ".claude-plugin" / "marketplace.json", "w", encoding="utf-8") as f:
        json.dump(marketplace, f, ensure_ascii=False)

    # Create plugin manifests
    for plugin in ["airport", "core"]:
        plugin_dir = root / plugin
        plugin_dir.mkdir()
        (plugin_dir / ".claude-plugin").mkdir()

        manifest = {
            "name": plugin,
            "version": "1.0.0",
            "description": f"{plugin} 描述"
        }
        with open(plugin_dir / ".claude-plugin" / "plugin.json", "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False)

    rc, data = run_doctor(root)
    assert status_of(data, "registry-file") == "ok"
    assert "marketplace.json" in detail_of(data, "registry-file")


def test_marketplace_layout_skills_registered_correctly(tmp_path):
    """测试市场布局中技能正确登记"""
    root = tmp_path / "repo"
    root.mkdir()

    # Create marketplace.json
    marketplace = {
        "name": "kai-mode",
        "plugins": [
            {
                "name": "core",
                "source": "./core",
                "description": "统一入口、装机"
            }
        ]
    }
    (root / ".claude-plugin").mkdir()
    with open(root / ".claude-plugin" / "marketplace.json", "w", encoding="utf-8") as f:
        json.dump(marketplace, f, ensure_ascii=False)

    # Create plugin manifest
    plugin_dir = root / "core"
    plugin_dir.mkdir()
    (plugin_dir / ".claude-plugin").mkdir()

    manifest = {
        "name": "core",
        "version": "1.0.0",
        "description": "核心插件"
    }
    with open(plugin_dir / ".claude-plugin" / "plugin.json", "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False)

    # Create skills in core plugin
    skills_dir = plugin_dir / "skills"
    skills_dir.mkdir()

    # Create skill
    skill_dir = skills_dir / "test-skill"
    skill_dir.mkdir()
    with open(skill_dir / "SKILL.md", "w", encoding="utf-8") as f:
        f.write("---\nname: test-skill\nstatus: active\napproved_by: human:test\napproved: 2026-10-27\nsources:\n  - resource: \"test\"\n    note: \"test\"\ndescription: >\n  Test skill.\nversion: 1.0.0\nupdated: 2026-10-27\n---\n\n# Test Skill\n\n正文。\n")

    rc, data = run_doctor(root)
    assert status_of(data, "unregistered-skill") == "ok"
    assert "插件源中 1 个技能都登记了" in detail_of(data, "unregistered-skill")


def test_marketplace_layout_payload_budget_paths(tmp_path):
    """测试市场布局的 payload 预算路径"""
    root = tmp_path / "repo"
    root.mkdir()

    # Create files for new layout
    (root / "airport" / "skills" / "loop" / "references").mkdir(parents=True)
    (root / "airport" / "skills" / "loop" / "references" / "protocol.md").write_text("x\n", encoding="utf-8")

    (root / "adapters").mkdir()
    (root / "adapters" / "README.md").write_text("x\n", encoding="utf-8")

    # Create some skills
    for plugin in ["airport", "core"]:
        (root / plugin / "skills").mkdir(parents=True, exist_ok=True)
        for skill in ["test-skill-1", "test-skill-2"]:
            (root / plugin / "skills" / skill).mkdir(exist_ok=True)
            with open(root / plugin / "skills" / skill / "SKILL.md", "w", encoding="utf-8") as f:
                f.write("---\nname: test-skill\n---\n# Test Skill\n")

    rc, data = run_doctor(root)
    assert status_of(data, "payload-budget") == "ok" or status_of(data, "payload-budget") == "note"


# ── 口径尺（canon-dup / --list-retired）：会响、会豁免、会把清单吐全 ──────────────

def _canon_fixture(tmp_path):
    """最小仓：一份退役词表 ＋ 三种文件（普通命中／行内豁免／目录豁免）。"""
    (tmp_path / "docs" / "adr").mkdir(parents=True)
    (tmp_path / "docs" / "canon.json").write_text(json.dumps({
        "retired_terms": ["ZZZ-retired"],
        "scan_roots": ["docs"],
        "exempt": ["docs/adr", "docs/canon.json"],
        "canon_text_ext": [".md", ".json"],
        "canon_keys": [],
    }, ensure_ascii=False), encoding="utf-8")
    (tmp_path / "docs" / "live.md").write_text(
        "第一行是活的旧词：ZZZ-retired\n"
        "第二行是退役声明：ZZZ-retired <!-- canon:allow-retired -->\n",
        encoding="utf-8")
    (tmp_path / "docs" / "adr" / "old.md").write_text("历史件里的ZZZ-retired\n", encoding="utf-8")
    return tmp_path


def test_list_retired_reports_hits_and_honours_exemptions(tmp_path):
    root = _canon_fixture(tmp_path)
    p = subprocess.run([sys.executable, DOCTOR, "--root", str(root), "--list-retired"],
                       capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 1, p.stdout + p.stderr
    assert "docs/live.md:1" in p.stdout, p.stdout          # 活文案必须报，带行号
    assert "live.md:2" not in p.stdout, p.stdout           # 行内标记豁免那一行
    assert "old.md" not in p.stdout, p.stdout              # 目录豁免
    assert "命中 1 处" in p.stdout, p.stdout                # 报数要与逐条清单一致


def test_list_retired_green_when_only_exempt_lines_remain(tmp_path):
    root = _canon_fixture(tmp_path)
    (root / "docs" / "live.md").write_text(
        "ZZZ-retired <!-- canon:allow-retired -->\n", encoding="utf-8")
    p = subprocess.run([sys.executable, DOCTOR, "--root", str(root), "--list-retired"],
                       capture_output=True, text=True, encoding="utf-8")
    assert p.returncode == 0, p.stdout + p.stderr
    assert "命中 0 处" in p.stdout, p.stdout


V8_ROLES = ("ellen_joe", "koichi_araki", "kona", "reinhardt", "snow")


def _add_role_canon(root):
    """造 v8 L1 角色指令层：roles/role-instructions/ 下按人一份。

    技能归属门禁（skill-bindings）取的在册角色就是这层文件名，v7 的 roles/canon 已退役。
    """
    ri = root / "roles" / "role-instructions"
    ri.mkdir(parents=True, exist_ok=True)
    for rid in V8_ROLES:
        (ri / f"{rid}.md").write_text(f"# {rid}\n\n正文。\n", encoding="utf-8")


def _skill_with_binding(root, name, owner, allowed):
    md = SKILL_MD.format(name=name)
    extra = f"metadata:\n  owner_role: {owner}\n  allowed_roles: [{allowed}]\n"
    path = root / "skills" / name / "SKILL.md"
    path.write_text(md.replace("\n---\n\n# ", "\n" + extra + "---\n\n# ", 1), encoding="utf-8")


def test_skill_bindings_unknown_role_is_red(tmp_path):
    root = make_repo(tmp_path, skills=("how",))
    _add_role_canon(root)
    _skill_with_binding(root, "how", owner="ghost", allowed="kona")
    _rc, data = run_doctor(root)
    assert status_of(data, "skill-bindings") == "fail"
    assert "ghost" in detail_of(data, "skill-bindings")


def test_skill_bindings_known_roles_are_green(tmp_path):
    root = make_repo(tmp_path, skills=("how",))
    _add_role_canon(root)
    _skill_with_binding(root, "how", owner="reinhardt", allowed="kona")
    _rc, data = run_doctor(root)
    assert status_of(data, "skill-bindings") == "ok"


def _v8_layer_repo(tmp_path):
    """只把 v8 角色层接进来（roles/role-instructions/），不造 profiles 与 workflows。"""
    root = make_repo(tmp_path)
    (root / "roles" / "role-instructions").mkdir(parents=True)
    (root / "roles" / "role-instructions" / "kona.md").write_text("# kona\n", encoding="utf-8")
    return root


def test_profiles_missing_is_red_when_v8_layer_present(tmp_path):
    """v8 已接入却缺 adapters/profiles.json ⇒ 授权面没有声明家，判红不是跳过。"""
    root = _v8_layer_repo(tmp_path)
    _rc, data = run_doctor(root)
    assert status_of(data, "profiles") == "fail"
    assert "adapters/profiles.json" in detail_of(data, "profiles")


def test_workflows_missing_is_red_when_v8_layer_present(tmp_path):
    """v8 已接入却缺 workflows/ ⇒ L4 工作流层残缺，判红不是跳过。"""
    root = _v8_layer_repo(tmp_path)
    _rc, data = run_doctor(root)
    assert status_of(data, "workflows") == "fail"
    assert "workflows/" in detail_of(data, "workflows")


def test_workflows_empty_dir_is_red(tmp_path):
    """目录建了但一个流程都没有 ⇒ 空壳，判红。"""
    root = make_repo(tmp_path)
    (root / "workflows").mkdir()
    _rc, data = run_doctor(root)
    assert status_of(data, "workflows") == "fail"


def test_legacy_repo_without_v8_layer_still_skips(tmp_path):
    """旧仓（无 roles/、无 core/protocol）不在 v8 口径内，两层仍按不适用跳过，假仓保持全绿。"""
    root = make_repo(tmp_path)
    _rc, data = run_doctor(root)
    assert status_of(data, "profiles") == "skip"
    assert status_of(data, "workflows") == "skip"
    assert data["ok"] is True


# ── pointer-targets 引用分类：runtime 目录不该按源文件存在性判红 ──────────────

def _pointer_repo(tmp_path):
    root = make_repo(tmp_path, skills=("alpha",))
    cfg = json.loads((root / "docs" / "canon.json").read_text(encoding="utf-8"))
    cfg["scan_roots"] = ["docs", "skills"]
    cfg["runtime_roots"] = ["state", "logs"]
    (root / "docs" / "canon.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    return root


def test_pointer_runtime_path_is_green_without_file(tmp_path):
    root = _pointer_repo(tmp_path)
    (root / "skills" / "alpha" / "notes.md").write_text(
        "运行期看 `state/jobs/scheduler-mode.json` 与 `logs/dream/run.log`。\n", encoding="utf-8")
    _rc, data = run_doctor(root)
    assert status_of(data, "pointer-targets") == "ok"
    assert "runtime" in detail_of(data, "pointer-targets")


def test_pointer_source_missing_is_red(tmp_path):
    root = _pointer_repo(tmp_path)
    (root / "skills" / "alpha" / "notes.md").write_text(
        "正本见 `docs/missing.md`。\n", encoding="utf-8")
    _rc, data = run_doctor(root)
    assert status_of(data, "pointer-targets") == "fail"
    assert "docs/missing.md" in detail_of(data, "pointer-targets")


def test_pointer_unregistered_runtime_root_is_red(tmp_path):
    """runtime_roots 是唯一声明面；未登记的目录仍按 source 严格判红。"""
    root = _pointer_repo(tmp_path)
    (root / "skills" / "alpha" / "notes.md").write_text(
        "运行期看 `cache/compiled/index.json`。\n", encoding="utf-8")
    _rc, data = run_doctor(root)
    assert status_of(data, "pointer-targets") == "fail"
    assert "cache/compiled/index.json" in detail_of(data, "pointer-targets")


def test_output_contract_runs_repo_first_and_appends_external_roots(tmp_path, monkeypatch):
    sys.path.insert(0, os.path.join(REPO, "scripts"))
    from doctorlib.checks_contracts import chk_output_contract

    root = make_repo(tmp_path)
    (root / "scripts" / "output-contract.py").write_text("# fixture\n", encoding="utf-8")
    library = tmp_path / "library"
    library.mkdir()
    marked = tmp_path / "installed"
    marked.mkdir()

    class Magpie:
        def find_library(self):
            return str(library)

        def library_root(self, lib):
            return str(tmp_path)

        def marked_root(self, lib_root):
            return str(marked)

        def find_kai_faces(self, lib):
            return []

    calls = []

    class Result:
        returncode = 0
        stdout = "output-contract: PASS\n"
        stderr = ""

    def fake_run(args, **kwargs):
        calls.append(args)
        return Result()

    monkeypatch.setattr("doctorlib.checks_contracts.subprocess.run", fake_run)
    status, detail = chk_output_contract(str(root), Magpie())
    assert status == "ok" and "repo" in detail
    assert len(calls) == 2
    assert "--repo" in calls[0] and "--library-root" not in calls[0]
    assert calls[0].index(str(root)) < calls[1].index("--library-root")


def test_output_contract_repo_only_is_checked_not_skipped(tmp_path, monkeypatch):
    sys.path.insert(0, os.path.join(REPO, "scripts"))
    from doctorlib.checks_contracts import chk_output_contract

    root = make_repo(tmp_path)
    (root / "scripts" / "output-contract.py").write_text("# fixture\n", encoding="utf-8")
    calls = []

    class Result:
        returncode = 0
        stdout = "output-contract: PASS\n"
        stderr = ""

    def fake_run(args, **kwargs):
        calls.append(args)
        return Result()

    monkeypatch.setattr("doctorlib.checks_contracts.subprocess.run", fake_run)
    status, detail = chk_output_contract(str(root), None)
    assert status == "ok" and detail == "output-contract 全过（repo）"
    assert len(calls) == 1


def test_output_contract_repo_failure_stops_before_external_discovery(tmp_path, monkeypatch):
    sys.path.insert(0, os.path.join(REPO, "scripts"))
    from doctorlib.checks_contracts import chk_output_contract

    root = make_repo(tmp_path)
    (root / "scripts" / "output-contract.py").write_text("# fixture\n", encoding="utf-8")

    class Magpie:
        def find_library(self):
            raise AssertionError("repo failure must stop before external discovery")

    class Result:
        returncode = 1
        stdout = "[missing] roles/output-contract.md\n"
        stderr = ""

    monkeypatch.setattr("doctorlib.checks_contracts.subprocess.run", lambda *a, **k: Result())
    status, detail = chk_output_contract(str(root), Magpie())
    assert status == "fail" and "roles/output-contract.md" in detail


def test_pointer_runtime_classifier_deletion_test(tmp_path):
    """删除判据：删掉 runtime_roots 后，运行路径必须重新按 source 判红。"""
    root = _pointer_repo(tmp_path)
    (root / "skills" / "alpha" / "notes.md").write_text(
        "运行期看 `state/jobs/scheduler-mode.json`。\n", encoding="utf-8")
    cfg = json.loads((root / "docs" / "canon.json").read_text(encoding="utf-8"))
    cfg.pop("runtime_roots")
    (root / "docs" / "canon.json").write_text(json.dumps(cfg, ensure_ascii=False), encoding="utf-8")
    _rc, data = run_doctor(root)
    assert status_of(data, "pointer-targets") == "fail"
    assert "state/jobs/scheduler-mode.json" in detail_of(data, "pointer-targets")


def _board_reconcile_root(tmp_path, reconcile_out):
    """造只够 chk_board_reconcile 跑的假根：handoff-board.py 用桩模块冒充，
    对账输出由参数定，不然要真 gh 和真卡才测得了零卡跳过口径。"""
    root = tmp_path / "repo"
    script_dir = root / "skills" / "handoff" / "scripts"
    script_dir.mkdir(parents=True)
    (root / "handoff" / "60-board").mkdir(parents=True)
    stub = (
        "OUT = %r\n"
        "def _sync_repo(root):\n"
        "    return 'x/y'\n"
        "def cmd_reconcile(a):\n"
        "    return OUT\n"
    ) % reconcile_out
    (script_dir / "handoff-board.py").write_text(stub, encoding="utf-8")
    return str(root)


def test_board_reconcile_skips_zero_local_cards(tmp_path):
    """干净 checkout：卡片是 gitignore 本机件、本地零卡时整仓 issue 不算缺卡，skip 不判红。"""
    sys.path.insert(0, os.path.join(REPO, "scripts"))
    from doctorlib.checks_handoff import chk_board_reconcile

    out = (
        "对账 repo=x/y：本地卡片 0 张（含归档），GitHub issue 174 张\n"
        "issue 有卡无：174 张（open 3 / closed 171）\n"
        "卡有 issue 无：0 张\n"
        "状态不一致：0 张\n"
        "未开票的本地卡（ticket=-，open/claimed）：0 张"
    )
    status, detail = chk_board_reconcile(_board_reconcile_root(tmp_path, out), None)
    assert status == "skip" and "本地看板零卡" in detail


def test_board_reconcile_fails_when_cards_exist_but_incomplete(tmp_path):
    """本地有卡时照常判红：零卡跳过不能把真缺卡也放过去。"""
    sys.path.insert(0, os.path.join(REPO, "scripts"))
    from doctorlib.checks_handoff import chk_board_reconcile

    out = (
        "对账 repo=x/y：本地卡片 5 张（含归档），GitHub issue 6 张\n"
        "issue 有卡无：1 张（open 1 / closed 0）\n"
        "卡有 issue 无：0 张\n"
        "状态不一致：0 张\n"
        "未开票的本地卡（ticket=-，open/claimed）：0 张"
    )
    status, detail = chk_board_reconcile(_board_reconcile_root(tmp_path, out), None)
    assert status == "fail" and "issue有卡无 1 张" in detail
