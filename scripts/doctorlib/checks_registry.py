#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""注册表与装机清单：registry-file/fields、plugin-manifest、unregistered-skill、missing-skill-path、install-set-match/profiles/receipt、skill-bindings。

判据自 scripts/doctor.py 原样迁入，未改一字。"""

from __future__ import annotations

from .common import *  # noqa: F401,F403


def chk_install_profiles(root: str, ms):
    """安装档位清单：schema 合法、core/full 存在、只引用 install:auto、core ⊆ full。"""
    path = os.path.join(root, *PROFILES_REL.split("/"))
    if not os.path.isfile(path):
        return "skip", f"没有 {PROFILES_REL}（旧仓不适用）"
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"注册表不可用（01 已报）：{err}"
    try:
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError) as exc:
        return "fail", f"{PROFILES_REL} 读不出：{exc}"
    if not isinstance(cfg, dict) or cfg.get("schema") != PROFILES_SCHEMA:
        return "fail", f"{PROFILES_REL} schema 不是 {PROFILES_SCHEMA}"
    profiles = cfg.get("profiles")
    if not isinstance(profiles, dict) or not profiles:
        return "fail", f"{PROFILES_REL} 没有 profiles"
    auto = {e.get("name") for e in data.get("skills") or []
            if isinstance(e, dict) and e.get("install") == "auto"}
    problems = []
    for name in ("core", "full"):
        if name not in profiles:
            problems.append(f"缺档位 {name}")
    expanded = {}
    for name, item in sorted(profiles.items()):
        if not isinstance(item, dict):
            problems.append(f"{name} 不是对象")
            continue
        skills = item.get("skills")
        if not isinstance(skills, list) or not skills:
            problems.append(f"{name}.skills 必须是非空数组")
            continue
        dup = sorted({x for x in skills if skills.count(x) > 1})
        if dup:
            problems.append(f"{name}.skills 重复：{', '.join(dup)}")
        unknown = sorted(set(skills) - auto)
        if unknown:
            problems.append(f"{name} 引用了非 install:auto 条目：{', '.join(unknown)}")
        expanded[name] = set(skills)
    if "core" in expanded and "full" in expanded:
        extra = sorted(expanded["core"] - expanded["full"])
        if extra:
            problems.append(f"core 不是 full 的子集：{', '.join(extra)}")
    if problems:
        return "fail", "；".join(problems[:6]) + (f"（共 {len(problems)} 处）" if len(problems) > 6 else "")
    return "ok", f"{len(profiles)} 个档位；core {len(expanded.get('core', []))} 条 ⊆ full {len(expanded.get('full', []))} 条"


def chk_install_receipt(root: str, ms):
    """安装回执：库根来源标记里的 profile／skill_names／hashes 与库现状一致。
    旧回执没有 skill_names ⇒ skip（不把旧装机判红）。"""
    if ms is None:
        return "fail", "magpie-sync 读不出来"
    lib = ms.find_library()
    if not lib or not os.path.isdir(lib):
        return "skip", "中央库定位不到（安装回执不适用）"
    marker = ms.read_source_marker(lib)
    if marker is None:
        return "skip", "库根没有新格式安装回执（旧装机／未装）"
    names = marker.get("skill_names")
    if not isinstance(names, list) or not names:
        return "skip", "旧回执没有 skill_names（不判红）"
    hashes = marker.get("hashes")
    if not isinstance(hashes, dict):
        return "fail", "回执缺 hashes；修法：重跑 magpie-sync apply --root <本仓>"
    bad = []
    for name in names:
        d = os.path.join(lib, name)
        if not os.path.isdir(d):
            bad.append(f"{name}：库内缺件")
            continue
        want = hashes.get(name)
        if not want:
            bad.append(f"{name}：回执无哈希")
        elif ms.tree_digest(d, ms.payload_rules(root)) != want:
            bad.append(f"{name}：哈希不符")
    profile = marker.get("profile")
    if profile:
        try:
            ms.install_plan(root, profile)
        except SystemExit as exc:
            bad.append(f"profile={profile}：{exc}")
    if bad:
        return "fail", "；".join(bad[:6]) + (f"（共 {len(bad)} 处）" if len(bad) > 6 else "")
    return "ok", f"回执 {len(names)} 条技能、档位={profile or 'full'}；哈希与库一致"


def chk_install_set(root, ms):
    """10 magpie-sync 派生的装机集合 == 注册表 install:auto 的集合
    （import 那个模块比，不复制逻辑）。ADR-0073 起收编件照常进中央库
    （只注册本仓版），不再从期望装机集合里扣除。"""
    if ms is None:
        return "fail", "magpie-sync 读不出来"
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"注册表不可用（01 已报）：{err}"
    auto = [e.get("name") for e in data.get("skills") or []
            if isinstance(e, dict) and e.get("install") == "auto"]
    auto_set = set(auto)
    expected = auto_set
    try:
        plan = ms.install_plan(root)
    except SystemExit as exc:
        return "fail", f"magpie-sync 拒绝这份注册表：{exc}"
    derived = set(plan)
    if derived != expected:
        return "fail", (f"不一致：期望装机（注册表 auto {len(expected)} 件）={sorted(x for x in expected if x)}，"
                        f"magpie-sync 派生={sorted(derived)}")
    return "ok", (f"一致：{len(expected)} 条进中央库"
                  f"（{'、'.join(sorted(x for x in expected if x))}）")


def chk_missing_path(root, ms):
    """05 注册条目的路径不存在 ⇒ 红。"""
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"注册表不可用（01 已报）：{err}"
    missing = []
    for entry in data.get("skills") or []:
        if not isinstance(entry, dict):
            continue
        rel = str(entry.get("path") or "")
        if not rel:
            continue
        d = os.path.join(root, *rel.split("/"))
        if not os.path.isdir(d):
            missing.append(f"{rel}（目录不在）")
        elif not os.path.isfile(os.path.join(d, "SKILL.md")):
            missing.append(f"{rel}（没有 SKILL.md）")
    if missing:
        return "fail", "；".join(missing[:6]) + (f"（共 {len(missing)} 处）" if len(missing) > 6 else "")
    return "ok", f"{len(data.get('skills') or [])} 条路径与 SKILL.md 都在"


def chk_plugin_manifest(root: str, ms=None):
    """29 插件清单与版本锁：调用 scripts/plugin-check.py，清单/版本/摘要/档位不一致即红。"""
    script = os.path.join(root, "scripts", "plugin-check.py")
    if not os.path.isfile(script):
        return "skip", "没有 scripts/plugin-check.py（旧仓不适用）"
    try:
        p = subprocess.run([sys.executable, script, "--root", root], cwd=root,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
    except (OSError, ValueError) as exc:
        return "fail", f"跑不动 plugin-check：{exc}"
    out = " ".join(x.strip() for x in ((p.stdout or "") + (p.stderr or "")).splitlines() if x.strip())
    if p.returncode != 0:
        return "fail", f"plugin-check rc={p.returncode}：{out[:600]}"
    return "ok", out.split("总结：")[-1][:300] if "总结：" in out else out[:300]


def chk_capability_registry(root: str, ms=None):
    """能力登记册六项校验：调用 scripts/check-registry.py，任一红即红。"""
    script = os.path.join(root, "scripts", "check-registry.py")
    if not os.path.isfile(script):
        return "skip", "没有 scripts/check-registry.py（旧仓不适用）"
    try:
        p = subprocess.run([sys.executable, script], cwd=root,
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return "fail", f"跑不动 check-registry：{exc}"
    out = " ".join(x.strip() for x in ((p.stdout or "") + (p.stderr or "")).splitlines() if x.strip())
    if p.returncode != 0:
        return "fail", f"check-registry rc={p.returncode}：{out[:600]}"
    detail = ""
    for line in (p.stdout or "").splitlines():
        if line.startswith("PASS ⑥"):
            detail = line.strip()
            break
    return "ok", ("check-registry 6/6 PASS；" + detail) if detail else out[:300]


def chk_registry_fields(root, ms):
    """02 每条：字段齐全、kind/scope/install 取值合法、summary 非空。"""
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"注册表不可用（01 已报）：{err}"
    problems = ms.registry_entry_problems(data)
    if problems:
        head = "；".join(problems[:6])
        more = f"（共 {len(problems)} 处）" if len(problems) > 6 else ""
        return "fail", head + more
    return "ok", f"{len(data.get('skills') or [])} 条字段齐全、kind/scope/install 合法、summary 非空"


def chk_registry_file(root, ms):
    """01 registry.json 或 .claude-plugin/marketplace.json 存在、schema 认识、version 是整数。"""
    registry_path = os.path.join(root, "registry.json")
    marketplace_path = os.path.join(root, ".claude-plugin", "marketplace.json")

    # Check legacy registry.json first
    if os.path.isfile(registry_path):
        data, err = registry(root, ms)
        if data is None:
            return "fail", err
        ver = data.get("version")
        if not isinstance(ver, int) or isinstance(ver, bool):
            return "fail", f"version 不是整数：{ver!r}"
        return "ok", f"registry.json schema={data.get('schema')}，version={ver}，条目 {len(data.get('skills') or [])} 条"

    # Check marketplace.json
    if os.path.isfile(marketplace_path):
        try:
            with open(marketplace_path, encoding="utf-8") as f:
                marketplace = json.load(f)
        except (OSError, ValueError) as exc:
            return "fail", f"市场清单 JSON 解析失败：{exc}"

        if not isinstance(marketplace, dict) or "plugins" not in marketplace:
            return "fail", "市场清单格式错误：缺少 'plugins' 键"

        plugins = marketplace.get("plugins", [])
        if not isinstance(plugins, list) or not plugins:
            return "fail", "市场清单 plugins 为空"

        # Validate each plugin
        for plugin in plugins:
            if not isinstance(plugin, dict):
                return "fail", f"插件不是对象：{plugin}"

            if "name" not in plugin or "source" not in plugin or "description" not in plugin:
                return "fail", f"插件缺少必要字段：{plugin}"

            plugin_name = plugin.get("name")
            plugin_source = plugin.get("source")

            if not isinstance(plugin_name, str) or not isinstance(plugin_source, str):
                return "fail", f"插件 name/source 不是字符串：{plugin}"

            # Check local plugin directory
            plugin_dir = os.path.normpath(os.path.join(root, plugin_source))
            if not os.path.isdir(plugin_dir):
                return "fail", f"插件目录不存在：{plugin_dir}"

            # Check plugin manifest
            manifest_path = os.path.join(plugin_dir, ".claude-plugin", "plugin.json")
            if not os.path.isfile(manifest_path):
                return "fail", f"插件清单不存在：{manifest_path}"

            try:
                with open(manifest_path, encoding="utf-8") as f:
                    manifest = json.load(f)
            except (OSError, ValueError) as exc:
                return "fail", f"插件清单 JSON 解析失败：{manifest_path} ({exc})"

            if not isinstance(manifest, dict) or manifest.get("name") != plugin_name:
                return "fail", f"插件清单 name 不匹配：{manifest_path}"

            version = manifest.get("version")
            if not isinstance(version, str) or not re.match(r"^\d+\.\d+\.\d+(-[a-zA-Z0-9-]+)?$", version):
                return "fail", f"插件版本格式错误：{version}"

        return "ok", f"marketplace.json plugins={len(plugins)} 个，插件清单与版本格式正确"

    return "fail", f"注册表不存在：{registry_path} 且市场清单不存在：{marketplace_path}"


def chk_skill_bindings(root, ms):
    """技能归属绑定：how/why 的 metadata.owner_role 与 allowed_roles 必须是 v8 在册角色之一。

    sharpen 的席位字段已按 R4 剥离（武器集取消，Q2 定）：不再要求 owner/allowed，
    且 frontmatter 再出现 owner_role／allowed_roles 即红，防止席位绑定回流。
    """
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"注册表不可用（01 已报）：{err}"
    roles_dir = os.path.join(root, "roles", "role-instructions")
    role_ids = (
        {f[:-3] for f in os.listdir(roles_dir) if f.endswith(".md")}
        if os.path.isdir(roles_dir) else set()
    )
    if not role_ids:
        return "skip", "没有 roles/role-instructions/"
    problems, checked = [], 0
    for entry in data.get("skills") or []:
        name = entry.get("name") if isinstance(entry, dict) else None
        if name not in ("how", "why", "sharpen"):
            continue
        rel = str(entry.get("path") or "")
        if not rel:
            continue
        md = os.path.join(root, *rel.split("/"), "SKILL.md")
        if not os.path.isfile(md):
            continue  # 路径缺失归 05 报
        with open(md, encoding="utf-8") as f:
            fm = f.read().split("\n---", 1)[0]
        if name == "sharpen":
            if re.search(r"^\s+(owner_role|allowed_roles):", fm, re.M):
                problems.append("sharpen：仍带已剥离的席位字段 owner_role／allowed_roles（武器集已取消，须剥离）")
            continue
        checked += 1
        owner = re.search(r"^\s+owner_role:\s*([A-Za-z0-9_-]+)\s*$", fm, re.M)
        allowed = re.search(r"^\s+allowed_roles:\s*\[(.*?)\]", fm, re.M)
        if owner is None:
            problems.append(f"{name}：缺 metadata.owner_role")
        elif owner.group(1) not in role_ids:
            problems.append(f"{name}：owner_role={owner.group(1)} 不在 v8 在册角色")
        if allowed is None:
            problems.append(f"{name}：缺 metadata.allowed_roles")
        else:
            bad = [x.strip() for x in allowed.group(1).split(",")
                   if x.strip() and x.strip() not in role_ids]
            if bad:
                problems.append(f"{name}：allowed_roles 含未知角色 {'、'.join(bad)}")
    if problems:
        return "fail", "；".join(problems[:6])
    if checked == 0:
        return "skip", "没有 how/why 技能"
    return "ok", (f"{checked} 个方法技能的 owner/allowed 角色都在 v8 在册角色内"
                  "；sharpen 席位字段已剥离（无 owner_role／allowed_roles）")


def chk_unregistered(root, ms):
    """04 盘上有技能目录但没登记 ⇒ 红；插件目录没进市场清单也红。"""
    data, _ = registry(root, ms)
    inventory = set()
    for entry in (data or {}).get("skills") or []:
        if isinstance(entry, dict) and entry.get("path"):
            inventory.add(str(entry["path"]).replace("\\", "/").strip("/"))

    # 旧布局：仓根 skills/<名>/SKILL.md 必须登记。
    # 2026-10-28：旧布局命中不再 early-return——否则后面插件布局与市场孤儿检查会被静默遮蔽
    # （skills/ 下只要出现一个带 SKILL.md 的目录，孤儿插件检查就再也不跑）。三类问题合并上报。
    legacy = os.path.join(root, "skills")
    legacy_on_disk = {f"skills/{n}" for n in sorted(os.listdir(legacy))
                      if os.path.isfile(os.path.join(legacy, n, "SKILL.md"))} if os.path.isdir(legacy) else set()
    legacy_extra = sorted(legacy_on_disk - inventory)
    problems = []
    if legacy_extra:
        problems.append(f"盘上有技能目录没登记：{'、'.join(legacy_extra)}（补市场清单/插件目录）")

    # R5 应用层布局：apps/skills/<名>/SKILL.md 同样必须登记（防应用层孤儿）。
    apps_dir = os.path.join(root, "apps", "skills")
    apps_on_disk = {f"apps/skills/{n}" for n in sorted(os.listdir(apps_dir))
                    if os.path.isfile(os.path.join(apps_dir, n, "SKILL.md"))} if os.path.isdir(apps_dir) else set()
    apps_extra = sorted(apps_on_disk - inventory)
    if apps_extra:
        problems.append(f"盘上有应用层技能目录没登记：{'、'.join(apps_extra)}（补 registry.json 登记）")

    # 插件布局：registry.plugins[] 里的每个插件 skills/* 必须在清单里；
    # 旧仓没有 plugins[] 时才回落到市场清单。有 plugin.json 却没登记的目录也红。
    plugins = [x for x in ((data or {}).get("plugins") or []) if isinstance(x, dict)]
    if not plugins:
        market = os.path.join(root, ".claude-plugin", "marketplace.json")
        if not os.path.isfile(market):
            if problems:
                return "fail", "；".join(problems)
            return "skip", "没有 skills/、registry.plugins 与市场清单"
        try:
            with open(market, encoding="utf-8") as f:
                m = json.load(f)
        except (OSError, ValueError):
            return "skip", "市场清单 JSON 解析失败"
        plugins = [x for x in (m.get("plugins") or []) if isinstance(x, dict)]
    # 插件源里的 skills/* 也计入清单（旧仓只有 marketplace 时，registry 合成已退役）。
    for plugin in plugins:
        pname, src = plugin.get("name"), plugin.get("source")
        if not isinstance(pname, str) or not isinstance(src, str):
            continue
        if src.startswith(("http://", "https://", "git@", "github.com", "gitlab.com")):
            continue
        sd = os.path.join(root, *src.replace("\\", "/").split("/"), "skills")
        if not os.path.isdir(sd):
            continue
        for sk in os.listdir(sd):
            if os.path.isfile(os.path.join(sd, sk, "SKILL.md")):
                inventory.add(f"{pname}/skills/{sk}")
    names = {x.get("name") for x in plugins if isinstance(x.get("name"), str)}
    on_disk = set()
    for plugin in plugins:
        name, src = plugin.get("name"), plugin.get("source")
        if not isinstance(name, str) or not isinstance(src, str):
            continue
        if src.startswith(("http://", "https://", "git@", "github.com", "gitlab.com")):
            continue
        sd = os.path.join(root, *src.replace("\\", "/").split("/"), "skills")
        if os.path.isdir(sd):
            for sk in os.listdir(sd):
                if os.path.isfile(os.path.join(sd, sk, "SKILL.md")):
                    on_disk.add(f"{name}/skills/{sk}")
    extra = sorted(on_disk - inventory)
    if extra:
        problems.append(f"盘上有技能目录没登记：{'、'.join(extra)}（补市场清单/插件目录）")
    # 有 plugin.json 却没进市场清单的顶层目录
    orphans = []
    for d in sorted(os.listdir(root)):
        pd = os.path.join(root, d)
        if d.startswith(".") or not os.path.isdir(pd):
            continue
        if os.path.isfile(os.path.join(pd, ".claude-plugin", "plugin.json")) and d not in names:
            orphans.append(d)
    if orphans:
        problems.append(f"插件目录没进插件源：{'、'.join(orphans)}（补 registry.json 的 plugins[]）")
    if problems:
        return "fail", "；".join(problems)
    msg = f"插件源中 {len(on_disk)} 个技能都登记了；插件 {len(names)} 个"
    if legacy_on_disk:
        msg += f"；skills/ 旧布局 {len(legacy_on_disk)} 个都登记了"
    if apps_on_disk:
        msg += f"；apps/skills/ 应用层 {len(apps_on_disk)} 个都登记了"
    return "ok", msg
