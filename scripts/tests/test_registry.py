# -*- coding: utf-8 -*-
"""注册表口径的测试：能解析、字段校验会拒非法取值、装机集只取 install:auto、没有注册表就回落。"""

import importlib.util
import json
import os
import sys

import pytest

sys.dont_write_bytecode = True  # 别在技能目录里落 __pycache__（会被装机尺当成正本差异）

REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MAGPIE = os.path.join(REPO, "core", "skills", "set-kai-mode", "scripts", "magpie-sync.py")


def _load():
    spec = importlib.util.spec_from_file_location("kai_mode_magpie_sync", MAGPIE)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


ms = _load()


def _entry(name="x", **kw):
    e = {"name": name, "path": f"skills/{name}", "kind": "framework", "scope": "global",
         "install": "auto", "summary": "一句话"}
    e.update(kw)
    return e


def _write(root, entries, schema=None):
    os.makedirs(root, exist_ok=True)
    with open(os.path.join(root, "registry.json"), "w", encoding="utf-8") as f:
        json.dump({"schema": schema or ms.REGISTRY_SCHEMA, "version": 1, "skills": entries},
                  f, ensure_ascii=False)
    return root


def _repo_inventory():
    """本仓的装机清单：优先 registry.json（老仓），否则由 marketplace 合成。"""
    data, err = ms.read_skill_registry(REPO)
    assert err is None, err
    assert data is not None, "本仓既没有 registry.json 也没有 .claude-plugin/marketplace.json"
    return data


def _plugin_skill_dirs():
    """盘上每个插件下的技能目录（marketplace 布局），repo 相对路径（正斜杠）。"""
    mp_path = os.path.join(REPO, ".claude-plugin", "marketplace.json")
    if not os.path.isfile(mp_path):
        return None
    with open(mp_path, encoding="utf-8") as f:
        mp = json.load(f)
    found = []
    for plugin in mp.get("plugins") or []:
        src = plugin.get("source")
        if not isinstance(src, str) or not os.path.isdir(os.path.join(REPO, *os.path.normpath(src).split(os.sep))):
            continue
        skills_dir = os.path.join(REPO, *os.path.normpath(src).split(os.sep), "skills")
        if not os.path.isdir(skills_dir):
            continue
        for name in os.listdir(skills_dir):
            if os.path.isfile(os.path.join(skills_dir, name, "SKILL.md")):
                found.append(name)
    return sorted(found)


def test_inventory_parses_and_is_valid():
    data = _repo_inventory()
    assert data["schema"] == ms.REGISTRY_SCHEMA
    assert isinstance(data["version"], int) and not isinstance(data["version"], bool)
    assert ms.registry_entry_problems(data) == []
    names = [e["name"] for e in data["skills"]]
    assert len(names) == len(set(names))


def test_inventory_covers_every_skill_dir_on_disk():
    """盘上每个技能目录都在清单里（清单不靠手工枚举：对着盘面数）。"""
    data = _repo_inventory()
    registered = sorted(e["name"] for e in data["skills"])
    on_disk = _plugin_skill_dirs()
    if on_disk is None:
        # 老仓：skills/ 平铺
        skills_dir = os.path.join(REPO, "skills")
        on_disk = sorted(n for n in os.listdir(skills_dir)
                         if os.path.isfile(os.path.join(skills_dir, n, "SKILL.md")))
    assert on_disk == registered


def test_inventory_paths_match_disk():
    data = _repo_inventory()
    for e in data["skills"]:
        assert os.path.isdir(os.path.join(REPO, *e["path"].split("/"))), e["name"]
        assert e["path"].split("/")[-1] == e["name"], e["name"]


@pytest.mark.parametrize("bad_field,bad_value", [
    ("kind", "weird"),
    ("scope", "planet"),
    ("install", "sometimes"),
])
def test_validation_rejects_illegal_enum(bad_field, bad_value):
    data = {"schema": ms.REGISTRY_SCHEMA, "version": 1, "skills": [_entry(**{bad_field: bad_value})]}
    problems = ms.registry_entry_problems(data)
    assert problems, f"{bad_field}={bad_value} 应当被拒"
    assert any(bad_field in p for p in problems)


def test_validation_requires_fields_and_summary():
    data = {"schema": ms.REGISTRY_SCHEMA, "version": 1, "skills": [
        {"name": "x", "path": "skills/x", "kind": "framework", "scope": "global", "install": "auto"},
    ]}
    problems = ms.registry_entry_problems(data)
    assert any("summary" in p for p in problems)

    data["skills"][0]["summary"] = "   "
    problems = ms.registry_entry_problems(data)
    assert any("summary" in p for p in problems)


def test_install_plan_takes_only_auto(tmp_path):
    root = str(tmp_path / "repo")
    _write(root, [_entry("auto-x"), _entry("manual-x", install="manual"), _entry("none-x", install="none")])
    plan = ms.install_plan(root)
    assert set(plan) == {"auto-x"}
    assert plan["auto-x"]["source"] == os.path.join(".ai", "skills", "project-skills", "auto-x")
    assert plan["auto-x"]["path"] == "skills/auto-x"  # 注册表原样（仓内相对路径，正斜杠可移植）


def test_install_plan_honours_registry_source(tmp_path):
    root = str(tmp_path / "repo")
    _write(root, [_entry("loop", source=".ai/skills/loop")])
    plan = ms.install_plan(root)
    assert plan["loop"]["source"] == ".ai/skills/loop"


def test_install_plan_falls_back_to_builtin_without_registry(tmp_path):
    root = str(tmp_path / "repo")
    os.makedirs(root, exist_ok=True)
    plan = ms.install_plan(root)
    assert set(plan) == set(ms.FAMILIES)
    assert len(plan) == 9
    assert plan["loop"]["source"] == os.path.join(".ai", "skills", "loop")
    assert plan["二副"]["source"] == os.path.join(".ai", "skills", "project-skills", "二副")  # canon:allow-retired


def test_unknown_schema_is_reported_not_guessed(tmp_path):
    root = str(tmp_path / "repo")
    _write(root, [_entry("x")], schema="some-other-schema/9")
    data, err = ms.read_skill_registry(root)
    assert data is None
    assert err and "schema" in err
    with pytest.raises(SystemExit):
        ms.install_plan(root)


def test_family_candidates_order_is_source_then_path_then_skills(tmp_path):
    root = str(tmp_path / "repo")
    _write(root, [_entry("x", source=".ai/skills/loop", path="skills/x")])
    plan = ms.install_plan(root)
    cands = ms.family_candidates("x", plan)
    # ① source ② 注册表 path ③ skills/<名>（②③ 归一化后同一个目录 ⇒ 去重）
    assert cands == [".ai/skills/loop", "skills/x"]
    assert len(cands) == len(set(os.path.normpath(c) for c in cands))


def test_source_marker_receipt_fields(tmp_path):
    lib = str(tmp_path / "data" / "library" / "skills")
    os.makedirs(lib)
    root = str(tmp_path / "repo")
    os.makedirs(root)
    ms.write_source_marker(lib, root, 2, profile="core", skill_names=["a", "b"],
                           hashes={"a": "h1", "b": "h2"}, source_commit="deadbeef")
    data = ms.read_source_marker(lib)
    assert data["profile"] == "core"
    assert data["skill_names"] == ["a", "b"]
    assert data["hashes"] == {"a": "h1", "b": "h2"}
    assert data["source_commit"] == "deadbeef"
    assert ms.marked_profile(lib) == "core"


def test_marketplace_synthesis(tmp_path):
    """测试从 marketplace.json 合成注册表"""
    root = str(tmp_path / "repo")
    os.makedirs(root, exist_ok=True)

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
    os.makedirs(os.path.join(root, ".claude-plugin"), exist_ok=True)
    with open(os.path.join(root, ".claude-plugin", "marketplace.json"), "w", encoding="utf-8") as f:
        json.dump(marketplace, f, ensure_ascii=False)

    # Create plugin manifests
    for plugin in ["airport", "core"]:
        plugin_dir = os.path.join(root, plugin)
        os.makedirs(plugin_dir, exist_ok=True)
        os.makedirs(os.path.join(plugin_dir, ".claude-plugin"), exist_ok=True)

        manifest = {
            "name": plugin,
            "version": "1.0.0",
            "description": f"{plugin} 描述"
        }
        with open(os.path.join(plugin_dir, ".claude-plugin", "plugin.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False)

        # Create some skills
        skills_dir = os.path.join(plugin_dir, "skills")
        os.makedirs(skills_dir, exist_ok=True)

        for skill in ["test-skill-1", "test-skill-2"]:
            skill_dir = os.path.join(skills_dir, skill)
            os.makedirs(skill_dir, exist_ok=True)

            # Create SKILL.md with frontmatter
            skill_md = f"""---
name: {skill}
status: active
approved_by: human:test
approved: 2026-10-27
sources:
  - resource: "test"
    note: "test"
description: >
  {skill} 的说明。
version: 1.0.0
updated: 2026-10-27
---

# {skill}

正文。
"""
            with open(os.path.join(skill_dir, "SKILL.md"), "w", encoding="utf-8") as f:
                f.write(skill_md)

    # Test synthesis
    data, err = ms.read_skill_registry(root)
    assert data is not None
    assert err is None
    assert data["schema"] == "kai-mode-registry/1"
    assert data["version"] == 1

    # Check skills
    skills = data["skills"]
    assert len(skills) == 4  # 2 plugins × 2 skills each

    # Verify skill structure
    skill_names = [s["name"] for s in skills]
    assert "test-skill-1" in skill_names
    assert "test-skill-2" in skill_names

    # Check specific skill
    skill = next(s for s in skills if s["name"] == "test-skill-1")
    assert skill["path"] in ["./airport/skills/test-skill-1", "./core/skills/test-skill-1", "airport/skills/test-skill-1", "core/skills/test-skill-1"]
    assert skill["kind"] == "framework"
    assert skill["scope"] == "global"
    assert skill["install"] == "auto"
    assert skill["plugin"] in ["airport", "core"]
    assert skill["version"] == "1.0.0"
    assert skill["since"] == "1.0.0"


def test_marketplace_synthesis_fallback_to_legacy(tmp_path):
    """测试当 registry.json 存在时优先使用它"""
    root = str(tmp_path / "repo")
    os.makedirs(root, exist_ok=True)

    # Create registry.json
    _write(root, [_entry("legacy-skill")])

    # Also create marketplace.json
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
    os.makedirs(os.path.join(root, ".claude-plugin"), exist_ok=True)
    with open(os.path.join(root, ".claude-plugin", "marketplace.json"), "w", encoding="utf-8") as f:
        json.dump(marketplace, f, ensure_ascii=False)

    # Test that registry.json takes precedence
    data, err = ms.read_skill_registry(root)
    assert data is not None
    assert err is None
    assert len(data["skills"]) == 1
    assert data["skills"][0]["name"] == "legacy-skill"


def test_marketplace_invalid_format_errors(tmp_path):
    """测试无效的 marketplace.json 格式会报错"""
    root = str(tmp_path / "repo")
    os.makedirs(root, exist_ok=True)

    # Invalid marketplace - missing plugins
    os.makedirs(os.path.join(root, ".claude-plugin"), exist_ok=True)
    with open(os.path.join(root, ".claude-plugin", "marketplace.json"), "w", encoding="utf-8") as f:
        json.dump({"name": "test"}, f, ensure_ascii=False)

    data, err = ms.read_skill_registry(root)
    assert data is None
    assert "plugins" in err


def test_marketplace_remote_source_skipped(tmp_path):
    """测试远程 source 的插件会被跳过"""
    root = str(tmp_path / "repo")
    os.makedirs(root, exist_ok=True)

    # Marketplace with remote source
    marketplace = {
        "name": "kai-mode",
        "plugins": [
            {
                "name": "remote-plugin",
                "source": "https://github.com/example/plugin",
                "description": "远程插件"
            },
            {
                "name": "local-plugin",
                "source": "./local-plugin",
                "description": "本地插件"
            }
        ]
    }
    os.makedirs(os.path.join(root, ".claude-plugin"), exist_ok=True)
    with open(os.path.join(root, ".claude-plugin", "marketplace.json"), "w", encoding="utf-8") as f:
        json.dump(marketplace, f, ensure_ascii=False)

    # Create local plugin
    plugin_dir = os.path.join(root, "local-plugin")
    os.makedirs(plugin_dir, exist_ok=True)
    os.makedirs(os.path.join(plugin_dir, ".claude-plugin"), exist_ok=True)

    manifest = {
        "name": "local-plugin",
        "version": "1.0.0",
        "description": "本地插件描述"
    }
    with open(os.path.join(plugin_dir, ".claude-plugin", "plugin.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False)

    # Add one skill inside the local plugin
    skill_dir = os.path.join(plugin_dir, "skills", "local-skill")
    os.makedirs(skill_dir)
    with open(os.path.join(skill_dir, "SKILL.md"), "w", encoding="utf-8") as f:
        f.write("---\nname: local-skill\ndescription: >\n  本地技能。\n---\n\n# local-skill\n")

    # Test synthesis
    data, err = ms.read_skill_registry(root)
    assert data is not None
    assert err is None

    # Only local plugin skills should be included
    skills = data["skills"]
    skill_names = [s["name"] for s in skills]
    assert "local-plugin" not in skill_names  # The plugin itself is not a skill
    assert "local-skill" in skill_names
    assert any("local-plugin/skills/" in s["path"] for s in skills)


def test_backup_and_restore_roundtrip(tmp_path):
    lib = str(tmp_path / "data" / "library" / "skills")
    os.makedirs(os.path.join(lib, "alpha"))
    with open(os.path.join(lib, "alpha", "SKILL.md"), "w", encoding="utf-8") as f:
        f.write("# before\n")
    reg = ms.registry_path(lib)
    with open(reg, "w", encoding="utf-8") as f:
        json.dump({"skills": []}, f)
    backup = ms.backup_library(lib)
    assert backup and os.path.isdir(backup)
    with open(os.path.join(lib, "alpha", "SKILL.md"), "w", encoding="utf-8") as f:
        f.write("# after\n")
    os.remove(reg)
    assert ms.restore_library(lib, backup) is True
    assert open(os.path.join(lib, "alpha", "SKILL.md"), encoding="utf-8").read() == "# before\n"
    assert os.path.isfile(reg)


def test_retire_registry_entries_only_removes_named(tmp_path):
    # 旧中文目录名是退役反查表（FAMILIES / LEGACY_ALIASES）的键，属被测契约，不是现行口径
    lib = str(tmp_path / "data" / "library" / "skills")
    os.makedirs(lib)
    reg = ms.registry_path(lib)
    before = {
        "skills": [{"name": "塔台", "agents": ["qoder"]}, {"name": "tower"}],  # canon:allow-retired
        "applied": {"qoder": {"skills": ["塔台", "tower"], "mcp": ["keep"]}},  # canon:allow-retired
        "icons": {"x": 1},
    }
    with open(reg, "w", encoding="utf-8") as f:
        json.dump(before, f, ensure_ascii=False)
    removed = ms.retire_registry_entries(lib, {"塔台"})  # canon:allow-retired
    assert removed == ["塔台"]  # canon:allow-retired
    after = json.loads(open(reg, encoding="utf-8").read())
    assert [s["name"] for s in after["skills"]] == ["tower"]
    assert after["applied"]["qoder"]["skills"] == ["tower"]
    assert after["applied"]["qoder"]["mcp"] == ["keep"]
    assert after["icons"] == {"x": 1}


def test_retire_legacy_moves_dir_and_unlinks(tmp_path):
    lib = str(tmp_path / "data" / "library" / "skills")
    for name in (ms.ANCHOR, "kai-mode", "塔台", "tower"):  # canon:allow-retired
        os.makedirs(os.path.join(lib, name))
        with open(os.path.join(lib, name, "SKILL.md"), "w", encoding="utf-8") as f:
            f.write(f"# {name}\n")
    home = str(tmp_path / "home")
    face = os.path.join(home, ".fake", "skills")
    os.makedirs(face)
    os.symlink(os.path.join(lib, ms.ANCHOR), os.path.join(face, ms.ANCHOR),
               target_is_directory=True)
    os.symlink(os.path.join(lib, "塔台"), os.path.join(face, "塔台"), target_is_directory=True)  # canon:allow-retired
    # 有些 Windows 主机（安全策略或缺少符号链接权限）连悬空重解析点都删不掉，
    # 连 RemoveDirectoryW/DeleteFileW 也返回 Access Denied；那是环境问题不是代码问题，跳过。
    probe = tmp_path / "probe"
    (probe / "t").mkdir(parents=True)
    try:
        os.symlink(str(probe / "t"), str(probe / "l"), target_is_directory=True)
        os.rename(str(probe / "t"), str(probe / "t2"))
        ms._unlink(str(probe / "l"))
    except OSError as exc:
        pytest.skip(f"本机不允许删除符号链接：{exc}")
    moved, unlinked, skipped = ms.retire_legacy(lib, home=home)
    assert moved and unlinked and not skipped
    assert not os.path.exists(os.path.join(lib, "塔台"))  # canon:allow-retired
    assert not os.path.lexists(os.path.join(face, "塔台"))  # canon:allow-retired
    assert os.path.isdir(os.path.join(lib, "tower"))


def test_retire_legacy_dry_run_does_not_move(tmp_path):
    lib = str(tmp_path / "data" / "library" / "skills")
    os.makedirs(os.path.join(lib, "塔台"))  # canon:allow-retired
    home = str(tmp_path / "home")
    moved, unlinked, skipped = ms.retire_legacy(lib, home=home, dry=True)
    assert moved
    assert os.path.isdir(os.path.join(lib, "塔台"))  # canon:allow-retired


def test_source_marker_roundtrip(tmp_path):
    """装机来源标记：写在库根，记住「这个库是从哪个仓装来的」。"""
    library = str(tmp_path / "data" / "library" / "skills")
    os.makedirs(library)
    src_root = str(tmp_path / "repo")
    os.makedirs(src_root)
    path = ms.write_source_marker(library, src_root, 8)
    assert path == os.path.join(str(tmp_path / "data" / "library"), ".kai-mode-source.json")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    assert data["schema"] == "kai-mode-source/1"
    assert os.path.normcase(data["root"]) == os.path.normcase(os.path.abspath(src_root))
    assert data["skills"] == 8
    assert data["applied_at"]
    # 标记解回正本根
    assert os.path.normcase(ms.marked_root(ms.library_root(library))) == os.path.normcase(os.path.abspath(src_root))


def test_marked_root_refuses_broken_markers(tmp_path):
    """标记缺失／损坏／schema 不认识／目录没了 ⇒ None（不硬失败，走老路）。"""
    lib_root = str(tmp_path / "data" / "library")
    os.makedirs(lib_root)
    assert ms.marked_root(lib_root) is None
    marker = os.path.join(lib_root, ".kai-mode-source.json")
    with open(marker, "w", encoding="utf-8") as f:
        f.write("{ 这不是 json")
    assert ms.marked_root(lib_root) is None
    with open(marker, "w", encoding="utf-8") as f:
        json.dump({"schema": "别的/1", "root": lib_root}, f)
    assert ms.marked_root(lib_root) is None
    with open(marker, "w", encoding="utf-8") as f:
        json.dump({"schema": "kai-mode-source/1", "root": os.path.join(lib_root, "没了")}, f)
    assert ms.marked_root(lib_root) is None


def test_marker_does_not_change_install_plan(tmp_path):
    """标记只管「正本根从哪来」，不改变装机清单。"""
    root = str(tmp_path / "repo")
    _write(root, [_entry("auto-x"), _entry("manual-x", install="manual")])
    before = ms.install_plan(root)
    os.makedirs(os.path.join(root, "skills", "auto-x"), exist_ok=True)
    lib = str(tmp_path / "lib" / "skills")
    os.makedirs(lib)
    ms.write_source_marker(lib, root, 1)
    assert ms.install_plan(root) == before


def _write_profiles(root, profiles):
    d = os.path.join(root, "manifests")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "install-profiles.json"), "w", encoding="utf-8") as f:
        json.dump({"schema": ms.PROFILES_SCHEMA, "version": 1, "profiles": profiles},
                  f, ensure_ascii=False)


def test_install_plan_profile_filters(tmp_path):
    root = str(tmp_path / "repo")
    _write(root, [_entry("a"), _entry("b"), _entry("c", install="manual")])
    _write_profiles(root, {
        "core": {"skills": ["a"]},
        "full": {"skills": ["a", "b"]},
    })
    assert set(ms.install_plan(root, "core")) == {"a"}
    assert set(ms.install_plan(root, "full")) == {"a", "b"}
    assert set(ms.install_plan(root)) == {"a", "b"}


def test_install_plan_rejects_unknown_or_non_auto_profile(tmp_path):
    root = str(tmp_path / "repo")
    _write(root, [_entry("a"), _entry("b", install="manual")])
    _write_profiles(root, {
        "core": {"skills": ["a"]},
        "full": {"skills": ["a", "b"]},
    })
    with pytest.raises(SystemExit):
        ms.install_plan(root, "nope")
    with pytest.raises(SystemExit):
        ms.install_plan(root, "full")


def test_repo_install_profiles_are_valid():
    with open(os.path.join(REPO, "manifests", "install-profiles.json"), encoding="utf-8") as f:
        cfg = json.load(f)
    assert cfg["schema"] == ms.PROFILES_SCHEMA
    reg = _repo_inventory()
    auto = {e["name"] for e in reg["skills"] if e.get("install") == "auto"}
    for name in ("core", "full"):
        assert name in cfg["profiles"]
        assert set(cfg["profiles"][name]["skills"]) <= auto
    assert set(cfg["profiles"]["core"]["skills"]) <= set(cfg["profiles"]["full"]["skills"])


def test_install_plan_without_profiles_rejects_profile(tmp_path):
    root = str(tmp_path / "repo")
    _write(root, [_entry("a"), _entry("b")])
    with pytest.raises(SystemExit):
        ms.install_plan(root, "core")  # 无 profiles 文件 ⇒ 指定档位应报错，不静默全装


def _mk_skill(base, name, body):
    d = os.path.join(str(base), name)
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as f:
        f.write(f"---\nname: {name}\n---\n{body}\n")


def _fake_plan(*names):
    # source 缺省，让候选顺序落到 path（`skills/<名>`）；写死 source="skills" 会把整棵 skills 当正本。
    return {n: {"path": f"skills/{n}"} for n in names}


def _read(base, name):
    with open(os.path.join(str(base), name, "SKILL.md"), encoding="utf-8") as f:
        return f.read()


def test_conflict_rows_only_flags_same_name_different_content(tmp_path):
    """库内已有同名但内容不同 ⇒ 冲突（要用户抉择）；库内没有 ⇒ 只是缺件，不算冲突。"""
    root, lib = tmp_path / "repo", tmp_path / "lib"
    _mk_skill(root / "skills", "tower", "# ours")
    _mk_skill(root / "skills", "other", "# ours other")
    _mk_skill(lib, "tower", "# theirs")
    plan = _fake_plan("tower", "other")
    rows, drifted, _ = ms.check(str(root), str(lib), plan=plan)
    assert drifted
    conflicts = ms.conflict_rows(rows, plan)
    assert [c["name"] for c in conflicts] == ["tower"]
    assert conflicts[0]["status"] == "漂移"


def test_apply_skip_keeps_existing_copy_and_writes_the_rest(tmp_path):
    root, lib, home = tmp_path / "repo", tmp_path / "data" / "library" / "skills", tmp_path / "home"
    _mk_skill(root / "skills", "tower", "# ours")
    _mk_skill(root / "skills", "other", "# ours other")
    _mk_skill(lib, "tower", "# theirs")
    with open(os.path.join(str(tmp_path / "data"), "library.json"), "w", encoding="utf-8") as f:
        json.dump({"skills": [], "icons": {}}, f)
    plan = _fake_plan("tower", "other")
    rc = ms.apply(str(root), str(lib), dry=False, home=str(home), plan=plan, skip={"tower"})
    assert rc == 0
    assert "# theirs" in _read(lib, "tower"), "选了保留现有就不许覆盖"
    assert "# ours other" in _read(lib, "other"), "未冲突项照常安装"


def test_apply_without_skip_overwrites_after_user_choice(tmp_path):
    root, lib, home = tmp_path / "repo", tmp_path / "data" / "library" / "skills", tmp_path / "home"
    _mk_skill(root / "skills", "tower", "# ours")
    _mk_skill(lib, "tower", "# theirs")
    with open(os.path.join(str(tmp_path / "data"), "library.json"), "w", encoding="utf-8") as f:
        json.dump({"skills": [], "icons": {}}, f)
    plan = _fake_plan("tower")
    rc = ms.apply(str(root), str(lib), dry=False, home=str(home), plan=plan)
    assert rc == 0
    assert "# ours" in _read(lib, "tower")


# ── Issue #2：正本根解析两坑（钉子——撤掉任一处修法，对应这条必须红）──────────────

def _norm(p):
    return os.path.normcase(os.path.abspath(str(p)))


def test_issue2_plugin_subdir_hits_anchor_but_is_not_repo_root(tmp_path):
    """坑 A 的病灶必须真实存在：<repo>/core 也命中 anchor，但它不是仓根。
    先断言 has_anchor(core) 为真，否则这条尺是空转（永远绿）。"""
    repo = tmp_path / "repo"
    _mk_skill(repo / "core" / "skills", ms.ANCHOR, "# 插件目录里的 anchor")
    (repo / "manifests").mkdir(parents=True)
    (repo / "manifests" / "package-layout.json").write_text("{}\n", encoding="utf-8")
    assert ms.has_anchor(str(repo / "core")), "预置失败：core/ 没命中 anchor，断言是空转"
    assert not ms.is_source_root(str(repo / "core"))
    assert ms.is_source_root(str(repo))


def test_issue2_real_repo_core_is_not_root():
    """本仓实况：core/ 有 anchor 却不是仓根（VERSION／打包清单只在仓根）。"""
    core = os.path.join(REPO, "core")
    assert ms.has_anchor(core)
    assert not ms.is_source_root(core)
    assert ms.is_source_root(REPO)


def test_issue2_resolve_root_from_plugin_scripts_lands_on_repo(tmp_path, monkeypatch):
    """从 <repo>/core/skills/set-kai-mode/scripts 跑，正本根必须是仓根而不是 core/。"""
    repo = tmp_path / "repo"
    _mk_skill(repo / "core" / "skills", ms.ANCHOR, "# anchor")
    (repo / "manifests").mkdir(parents=True)
    (repo / "manifests" / "package-layout.json").write_text("{}\n", encoding="utf-8")
    script = repo / "core" / "skills" / "set-kai-mode" / "scripts"
    script.mkdir(parents=True)
    (repo / "manifests" / "install-profiles.json").write_text(
        json.dumps({"schema": ms.PROFILES_SCHEMA, "profiles": {"full": {"skills": [ms.ANCHOR]}}}),
        encoding="utf-8")
    monkeypatch.setenv(ms.LIBRARY_ENV, str(tmp_path / "nolib" / "skills"))
    monkeypatch.chdir(str(tmp_path))
    resolved = ms.resolve_root(script_dir=str(script))
    assert _norm(resolved) == _norm(repo)
    # 票面症状：根认错 ⇒ read_profiles 读空 ⇒ 报「指定了 --profile full，但清单不存在」
    assert ms.read_profiles(resolved) is not None
    assert ms.profile_skill_names(resolved, "full") == [ms.ANCHOR]


def test_issue2_marked_root_accepts_library_skills_dir(tmp_path):
    """坑 B：find_library() 返回 <库根>/skills，标记在上一级 ⇒ 两种递法都要解出同一个仓。"""
    lib_root = tmp_path / "data" / "library"
    lib = lib_root / "skills"
    lib.mkdir(parents=True)
    repo = tmp_path / "repo"
    repo.mkdir()
    ms.write_source_marker(str(lib), str(repo), 3, profile="full")
    assert _norm(ms.marked_root(str(lib_root))) == _norm(repo)
    assert _norm(ms.marked_root(str(lib))) == _norm(repo), "坑 B：递 skills 目录时读空"
    assert ms.marked_profile(str(lib)) == "full"


def test_issue2_library_marker_wins_when_library_is_off_the_ancestor_chain(tmp_path, monkeypatch):
    """坑 B 的真正病灶：库住自己的数据目录，**不在**脚本／cwd 的上溯链上 ⇒
    只走祖先链永远撞不到库根，「谁跑都回本仓」整段失效。"""
    repo = tmp_path / "framework"
    _mk_skill(repo / "core" / "skills", ms.ANCHOR, "# anchor")
    (repo / "manifests").mkdir(parents=True)
    (repo / "manifests" / "package-layout.json").write_text("{}\n", encoding="utf-8")
    proj = tmp_path / "elsewhere" / "project"
    _mk_skill(proj / ".ai" / "skills" / "project-skills", ms.ANCHOR, "# 项目仓")
    lib_root = tmp_path / "tools" / "magpie" / "data" / "library"
    lib = lib_root / "skills"
    lib.mkdir(parents=True)
    ms.write_source_marker(str(lib), str(repo), 1)
    script = tmp_path / "unrelated" / "scripts"
    script.mkdir(parents=True)
    monkeypatch.setenv(ms.LIBRARY_ENV, str(lib))
    monkeypatch.chdir(str(proj))
    assert _norm(ms.resolve_root(script_dir=str(script))) == _norm(repo)
    # 反向自证：摘掉标记就回落老路（cwd 链上的项目仓）——证明上面那条不是恒真
    os.remove(os.path.join(str(lib_root), ms.SOURCE_MARKER_NAME))
    assert _norm(ms.resolve_root(script_dir=str(script))) == _norm(proj)

