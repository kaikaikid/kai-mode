#!/usr/bin/env python3
"""plugin-check —— 插件清单体检（KWP 形态的本地版）。

检查五件事：
  1. .claude-plugin/marketplace.json 是合法市场清单，本地 source 目录都在；
  2. 每个插件有两份 plugin.json（Claude Code / Qoder），name 与 version 一致且为 semver；
  3. 每个技能按 registry.json 的 skills[].path / plugin 定位：<path>/SKILL.md 的
     frontmatter name 与目录名一致、version 是 semver；
  4. 同一技能名不跨插件重复；每个插件至少一个技能（按 registry 路径计数）；
  5. manifests/install-profiles.json 的 core/full 只引用发现的自动技能，core ⊆ full，full 覆盖全部自动技能。

路径驱动（2026-12-15）：技能来源的唯一家是仓根 registry.json 的 skills[].path
（如 skills/<名>、apps/skills/smith）与 skills[].plugin；plugin-check 不再硬性要求每个插件目录下
有非空 skills/（那是旧布局的物理检查）。物理目录是断言对象，不是发现源。
R5 起应用层技能的 path 指向 apps/skills/<名>、layer=app：发现机制不变
（按 path 逐个断言 SKILL.md），只是汇总按 layer 分本体（core）／应用层（app）两组计数。
单技能插件（board／intake／dna）保插件结构：插件目录与 plugin.json 不动，
技能来源改指 apps/skills/ 后 discover 仍按 registry 路径找得到件，插件不空。

版本钉死：manifests/plugins.lock.json 记录每个插件的 version、内容摘要与逐技能版本。
默认运行比对锁文件；不一致即红，并提示跑 `--bump` 刷新。`--bump` 重写锁文件。

退出码：0 全绿；1 有红；2 市场清单缺失/不可读。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import install_equivalence as _ie  # noqa: E402 — R4 single home for copy equivalence

SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
FRONTMATTER_NAME_RE = re.compile(r"^name:\s*([^\s#]+)\s*$", re.M)
FRONTMATTER_VERSION_RE = re.compile(r"^version:\s*([^\s#]+)\s*$", re.M)
# 安装面排除口径唯一家：scripts/install_equivalence.py（R4）；这里只留别名。
EXCLUDE_DIRS = set(_ie.PAYLOAD_DEFAULT["exclude_dirs"])
EXCLUDE_SUFFIXES = _ie.PAYLOAD_DEFAULT["exclude_suffixes"]
MANUAL_SKILLS = {"harness-audit", "BOOK"}
REGISTRY_REL = "registry.json"
LOCK_REL = "manifests/plugins.lock.json"
PROFILES_REL = "manifests/install-profiles.json"
LOCK_SCHEMA = "kai-mode-plugins-lock/1"
# ADR-0049 D5 装配准入：外部技能（非本仓来源）的溯源四字段，落在既有锁里，
# 不新开 external-skills.lock.json（平行清单＝第二份真相）。本仓插件没有外来源，
# 四字段写 null；一旦声明了 source_url，就必须四字段齐。
LOCK_SOURCE_KEYS = ("source_url", "source_ref", "source_sha256", "audited_on")
# ADR-0049 W7 装配准入：审查类外部件（无本地插件目录，不参加安装面对账）
# 登记在锁的 external 段——同一份文件，不另开清单。装配是否装好不进 CI 门禁，
# 但登记本身要齐：装好的必须四字段全，没装的必须写清为什么没装。
LOCK_EXTERNAL_KEYS = ("kind", "status", "surface") + LOCK_SOURCE_KEYS
EXTERNAL_STATUS = ("installed", "missing")
PROFILES_SCHEMA = "kai-mode-install-profiles/1"


def read_json(path: str):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def registry_skills_by_plugin(root: str):
    """registry.json 的 skills[] 按 plugin 分组（路径驱动发现的唯一家）。

    返回 {插件名: [skills[] 条目]}；registry 缺失/不可读时返回 {}，
    调用方回落到旧的物理目录扫描。
    """
    path = os.path.join(root, *REGISTRY_REL.split("/"))
    if not os.path.isfile(path):
        return {}
    try:
        reg = read_json(path)
    except (OSError, ValueError):
        return {}
    out = {}
    for entry in reg.get("skills", []) if isinstance(reg, dict) else []:
        if not isinstance(entry, dict):
            continue
        plugin = entry.get("plugin")
        if not isinstance(plugin, str) or not plugin:
            continue
        out.setdefault(plugin, []).append(entry)
    return out


def registry_skill_layers(root: str):
    """registry.json 的技能名 -> layer（core=本体／app=应用层）。

    R5：12 件应用层技能标 layer=app、path 指向 apps/skills/；其余条目
    标 core。缺 layer 的旧条目按 path 兜底：apps/skills/ 开头算 app，
    其余算 core（boards 旧写法 body 也归一到 core）。
    """
    path = os.path.join(root, *REGISTRY_REL.split("/"))
    layers = {}
    if not os.path.isfile(path):
        return layers
    try:
        reg = read_json(path)
    except (OSError, ValueError):
        return layers
    for entry in reg.get("skills", []) if isinstance(reg, dict) else []:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name")
        if not isinstance(name, str) or not name:
            continue
        layer = entry.get("layer")
        if layer == "app":
            layers[name] = "app"
        elif layer in ("core", "body"):
            layers[name] = "core"
        elif str(entry.get("path") or "").replace("\\", "/").startswith("apps/skills/"):
            layers[name] = "app"
        else:
            layers[name] = "core"
    return layers


def sha256_file(path: str) -> str:
    """内容摘要：先把 CRLF 归一成 LF，保证 Windows 与 Linux 检出算同一个值。"""
    return _ie.sha256_file_crlf(path)

def plugin_digest(plugin_dir: str) -> str:
    """插件安装面的内容摘要：排除 tests/缓存，按相对路径排序。"""
    return _ie.plugin_digest_for_dir(plugin_dir, EXCLUDE_DIRS, EXCLUDE_SUFFIXES)


def frontmatter(text: str):
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    head = text[3:end] if end != -1 else text[3:]
    return {
        "name": (FRONTMATTER_NAME_RE.search(head) or [None, ""])[1],
        "version": (FRONTMATTER_VERSION_RE.search(head) or [None, ""])[1],
    }


def _manifest_rels(root: str):
    """宿主清单落点从适配层数据读（ADR-0054 D5）；缺表时回落到两种已知格式。"""
    path = os.path.join(root, "adapters", "host-paths.json")
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        rels = list((data.get("plugin_manifests") or {}).values())
        if rels and all(isinstance(x, str) and x for x in rels):
            return rels
    except (OSError, ValueError):
        pass
    return [".claude-plugin/plugin.json", ".qoder-plugin/plugin.json"]


def discover(root: str):
    """返回 (plugins, problems)。plugins[name] = {dir, version, skills{name: version}}。
    registry.json 的 plugins[] 是唯一源；旧仓没有 plugins[] 时才回落到市场清单。
    registry 标 retired 的技能保留在文件里作历史，但不进入安装面发现。"""
    entries = None
    registry_path = os.path.join(root, *REGISTRY_REL.split("/"))
    if os.path.isfile(registry_path):
        try:
            reg = read_json(registry_path)
        except (OSError, ValueError) as exc:
            return None, [f"注册表读不出：{exc}"]
        if isinstance(reg, dict) and isinstance(reg.get("plugins"), list) and reg["plugins"]:
            entries = reg["plugins"]
    if entries is None:
        market_path = os.path.join(root, ".claude-plugin", "marketplace.json")
        if not os.path.isfile(market_path):
            return None, [f"缺插件源：{registry_path} 没有 plugins[]，也没有市场清单"]
        try:
            market = read_json(market_path)
        except (OSError, ValueError) as exc:
            return None, [f"市场清单读不出：{exc}"]
        entries = market.get("plugins") if isinstance(market, dict) else None
    if not isinstance(entries, list) or not entries:
        return None, ["插件源没有 plugins[]"]

    plugins = {}
    problems = []

    for entry in entries:
        if not isinstance(entry, dict):
            problems.append(f"plugins[] 里有非对象条目：{entry!r}")
            continue
        name = entry.get("name")
        source = entry.get("source")
        if not isinstance(name, str) or not name:
            problems.append(f"插件条目缺 name：{entry!r}")
            continue
        if not isinstance(source, str) or not source.startswith("./"):
            problems.append(f"{name}：source 必须是本地相对目录（./<插件>），实到 {source!r}")
            continue
        plugin_dir = os.path.normpath(os.path.join(root, source))
        if not os.path.isdir(plugin_dir):
            problems.append(f"{name}：source 目录不存在：{source}")
            continue
        if name in plugins:
            problems.append(f"插件名重复：{name}")
            continue

        manifests = {}
        for rel in _manifest_rels(root):
            p = os.path.join(plugin_dir, *rel.split("/"))
            if not os.path.isfile(p):
                problems.append(f"{name}：缺 {rel}")
                continue
            try:
                manifests[rel] = read_json(p)
            except (OSError, ValueError) as exc:
                problems.append(f"{name}：{rel} 读不出：{exc}")
        versions = set()
        source = None
        for rel, data in manifests.items():
            if not isinstance(data, dict):
                problems.append(f"{name}：{rel} 不是对象")
                continue
            if data.get("name") != name:
                problems.append(f"{name}：{rel} 的 name={data.get('name')!r} 与市场清单不一致")
            ver = data.get("version")
            if not isinstance(ver, str) or not SEMVER_RE.match(ver):
                problems.append(f"{name}：{rel} 的 version 不是 semver：{ver!r}")
            else:
                versions.add(ver)
            if not data.get("description"):
                problems.append(f"{name}：{rel} 缺 description")
            if isinstance(data.get("source"), dict):
                source = data["source"]
        if len(versions) > 1:
            problems.append(f"{name}：两份 plugin.json 的 version 不一致：{sorted(versions)}")
        want_version = entry.get("version")
        if want_version is not None:
            if not isinstance(want_version, str) or not SEMVER_RE.match(want_version):
                problems.append(f"{name}：registry plugins[].version 不是 semver：{want_version!r}")
            elif versions and want_version not in versions:
                problems.append(f"{name}：registry version={want_version} 与 plugin.json 不一致：{sorted(versions)}")
            version = want_version if isinstance(want_version, str) else "0.0.0"
        else:
            version = next(iter(versions), "0.0.0")

        skills = {}
        # registry 路径驱动的技能发现：本插件在 registry.json 登记的技能条目，
        # 按各自的 path 逐个断言物理目录存在（断言对象≠发现源）。
        registered = registry_skills_by_plugin(root).get(name, [])
        if registered:
            for entry in registered:
                rel = (entry.get("path") or "").replace("/", os.sep)
                if not isinstance(rel, str) or not rel:
                    problems.append(f"{name}：registry skills[] 有缺 path 的条目：{entry!r}")
                    continue
                skill = os.path.basename(rel.rstrip(os.sep))
                smd = os.path.join(root, rel, "SKILL.md")
                if not os.path.isfile(smd):
                    problems.append(f"{name}/{skill}：registry 路径 {entry.get('path')}/SKILL.md 不存在")
                    continue
                try:
                    with open(smd, encoding="utf-8") as f:
                        fm = frontmatter(f.read())
                except (OSError, UnicodeDecodeError) as exc:
                    problems.append(f"{name}/{skill}：SKILL.md 读不出：{exc}")
                    continue
                if fm.get("name") != skill:
                    problems.append(f"{name}/{skill}：frontmatter name={fm.get('name')!r} 与目录名不一致")
                if not SEMVER_RE.match(fm.get("version", "")):
                    problems.append(f"{name}/{skill}：version 不是 semver：{fm.get('version')!r}")
                skills[skill] = fm.get("version", "")
        else:
            # 旧仓回落：没有 registry 登记时才扫物理 skills/ 目录。
            skills_dir = os.path.join(plugin_dir, "skills")
            if not os.path.isdir(skills_dir):
                problems.append(f"{name}：registry 无登记且没有 skills/ 目录")
            else:
                for skill in sorted(os.listdir(skills_dir)):
                    smd = os.path.join(skills_dir, skill, "SKILL.md")
                    if not os.path.isfile(smd):
                        continue
                    try:
                        with open(smd, encoding="utf-8") as f:
                            fm = frontmatter(f.read())
                    except (OSError, UnicodeDecodeError) as exc:
                        problems.append(f"{name}/{skill}：SKILL.md 读不出：{exc}")
                        continue
                    if fm.get("name") != skill:
                        problems.append(f"{name}/{skill}：frontmatter name={fm.get('name')!r} 与目录名不一致")
                    if not SEMVER_RE.match(fm.get("version", "")):
                        problems.append(f"{name}/{skill}：version 不是 semver：{fm.get('version')!r}")
                    skills[skill] = fm.get("version", "")
        if not skills:
            problems.append(f"{name}：一个技能都没有（registry 未登记或目录为空）")
        plugins[name] = {"dir": plugin_dir, "version": version, "skills": skills,
                         "source": source}

    # registry 标 retired 的技能不进入安装面/锁文件。
    retired = set()
    registry_path = os.path.join(root, *REGISTRY_REL.split("/"))
    if os.path.isfile(registry_path):
        try:
            registry = read_json(registry_path)
            retired = {s.get("name") for s in registry.get("skills", [])
                       if isinstance(s, dict) and s.get("status") == "retired"}
        except (OSError, ValueError):
            pass
    for info in plugins.values():
        for skill in list(info["skills"]):
            if skill in retired:
                del info["skills"][skill]

    # 技能名跨插件唯一
    seen = {}
    for name, info in plugins.items():
        for skill in info["skills"]:
            if skill in seen:
                problems.append(f"技能名跨插件重复：{skill}（{seen[skill]} 与 {name}）")
            seen[skill] = name
    return plugins, problems


def manual_skills(root: str):
    """手动件清单从 registry 的 install 字段派生（唯一家），常量只作旧仓兜底。"""
    path = os.path.join(root, *REGISTRY_REL.split("/"))
    try:
        data = read_json(path)
    except (OSError, ValueError):
        return set(MANUAL_SKILLS)
    names = {s.get("name") for s in data.get("skills", [])
             if isinstance(s, dict) and s.get("install") == "manual"}
    return names or set(MANUAL_SKILLS)


def check_profiles(root: str, plugins: dict):
    path = os.path.join(root, *PROFILES_REL.split("/"))
    if not os.path.isfile(path):
        return [f"缺档位清单：{PROFILES_REL}"]
    try:
        cfg = read_json(path)
    except (OSError, ValueError) as exc:
        return [f"{PROFILES_REL} 读不出：{exc}"]
    problems = []
    if not isinstance(cfg, dict) or cfg.get("schema") != PROFILES_SCHEMA:
        return [f"{PROFILES_REL} schema 不是 {PROFILES_SCHEMA}"]
    profiles = cfg.get("profiles")
    if not isinstance(profiles, dict) or not profiles:
        return [f"{PROFILES_REL} 没有 profiles"]
    auto = {s for info in plugins.values() for s in info["skills"] if s not in manual_skills(root)}
    expanded = {}
    for name in ("core", "full"):
        item = profiles.get(name)
        if not isinstance(item, dict):
            problems.append(f"缺档位 {name}")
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
            problems.append(f"{name} 引用了不存在的自动技能：{', '.join(unknown)}")
        expanded[name] = set(skills)
    if "core" in expanded and "full" in expanded:
        extra = sorted(expanded["core"] - expanded["full"])
        if extra:
            problems.append(f"core 不是 full 的子集：{', '.join(extra)}")
        missing = sorted(auto - expanded["full"])
        if missing:
            problems.append(f"full 漏了自动技能：{', '.join(missing)}")
    return problems


def lock_source(info: dict) -> dict:
    """把 plugin.json 的 source 摊成锁里的四字段；没声明就四个 null（本仓插件）。"""
    src = info.get("source") or {}
    return {
        "source_url": src.get("url"),
        "source_ref": src.get("ref"),          # commit 或 tag，二选一都塞这里
        "source_sha256": src.get("sha256"),
        "audited_on": src.get("audited_on"),
    }


def build_lock(plugins: dict, external: dict | None = None) -> dict:
    return {
        "schema": LOCK_SCHEMA,
        "_note": "版本钉死：由 scripts/plugin-check.py --bump 生成，不手改。"
                 "digest 是插件安装面的内容摘要；source_* / audited_on 是装配准入溯源（D5）。"
                 "external 段是审查件登记（W7），bump 时原样保留，不由 discover 生成。",
        # external 不是 discover 的产物：bump 必须原样带走，否则每刷一次锁就把装配登记抹掉一次。
        "external": dict(sorted((external or {}).items())),
        "plugins": {
            name: {
                "version": info["version"],
                "digest": plugin_digest(info["dir"]),
                "skills": dict(sorted(info["skills"].items())),
                **lock_source(info),
            }
            for name, info in sorted(plugins.items())
        },
    }


def read_external(root: str) -> dict:
    """取旧锁里的 external 段，供 bump 原样带走；读不到就当空。"""
    path = os.path.join(root, *LOCK_REL.split("/"))
    if not os.path.isfile(path):
        return {}
    try:
        lock = read_json(path)
    except (OSError, ValueError):
        return {}
    ext = lock.get("external") if isinstance(lock, dict) else None
    return ext if isinstance(ext, dict) else {}


def check_external(lock: dict):
    """校验 external 段。判的是登记质量，不是装配有没有装好。

    装好（installed）→ 必须四字段溯源齐、surface 写清它接管哪一段；
    没装（missing）→ 必须写清为什么没装，否则下一个人会以为「没人管」。
    """
    ext = lock.get("external")
    if ext is None:
        return []
    if not isinstance(ext, dict):
        return ["锁文件 external 段必须是对象"]
    problems = []
    for name, item in sorted(ext.items()):
        if not isinstance(item, dict):
            problems.append(f"external.{name}：条目必须是对象")
            continue
        status = item.get("status")
        if status not in EXTERNAL_STATUS:
            problems.append(f"external.{name}：status 必须是 {'/'.join(EXTERNAL_STATUS)}，实到 {status!r}")
            continue
        missing_keys = [k for k in ("kind", "surface") if not item.get(k)]
        if missing_keys:
            problems.append(f"external.{name}：登记不全，缺 {', '.join(missing_keys)}")
        if status == "installed":
            lack = [k for k in LOCK_EXTERNAL_KEYS if not item.get(k)]
            if lack:
                problems.append(f"external.{name}：装了就必须溯源齐，缺 {', '.join(lack)}")
        elif not item.get("reason"):
            problems.append(f"external.{name}：status=missing 必须写 reason（为什么没装/卡在哪）")
    return problems


def check_lock(root: str, plugins: dict):
    path = os.path.join(root, *LOCK_REL.split("/"))
    if not os.path.isfile(path):
        return [f"缺锁文件 {LOCK_REL}；跑 python scripts/plugin-check.py --bump 生成"]
    try:
        lock = read_json(path)
    except (OSError, ValueError) as exc:
        return [f"{LOCK_REL} 读不出：{exc}"]
    if not isinstance(lock, dict) or lock.get("schema") != LOCK_SCHEMA:
        return [f"{LOCK_REL} schema 不是 {LOCK_SCHEMA}"]
    pinned = lock.get("plugins") if isinstance(lock.get("plugins"), dict) else {}
    problems = []
    for name, info in sorted(plugins.items()):
        want = pinned.get(name)
        if not isinstance(want, dict):
            problems.append(f"{name}：锁文件没有这个插件；跑 --bump")
            continue
        if want.get("version") != info["version"]:
            problems.append(f"{name}：version 漂移（锁 {want.get('version')} / 实 {info['version']}）")
        if want.get("digest") != plugin_digest(info["dir"]):
            problems.append(f"{name}：内容摘要漂移；确认改动后跑 --bump")
        if want.get("skills") != dict(sorted(info["skills"].items())):
            problems.append(f"{name}：技能版本与锁文件不一致；跑 --bump")
        # 声明了外来源就必须四字段齐：准入靠溯源，不是靠自觉。
        if want.get("source_url"):
            missing = [k for k in LOCK_SOURCE_KEYS if not want.get(k)]
            if missing:
                problems.append(f"{name}：来源字段不全，缺 {', '.join(missing)}")
    for name in sorted(set(pinned) - set(plugins)):
        problems.append(f"锁文件里有已不存在的插件：{name}")
    problems += check_external(lock)
    return problems


def write_lock(root: str, plugins: dict):
    path = os.path.join(root, *LOCK_REL.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # 先写 .tmp 再 replace：锁文件是 doctor 的输入，中断留半截会被读成「锁坏了」（体检 M18）
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(build_lock(plugins, read_external(root)), f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)
    return path


def main() -> int:
    ap = argparse.ArgumentParser(description="kai-mode 插件清单体检")
    ap.add_argument("--root", default=None, help="仓根（默认＝脚本上溯一级）")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--bump", action="store_true", help="刷新 manifests/plugins.lock.json")
    args = ap.parse_args()
    root = os.path.abspath(args.root) if args.root else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    plugins, problems = discover(root)
    if plugins is None:
        for p in problems:
            print(f"[红] {p}")
        return 2
    problems += check_profiles(root, plugins)
    if args.bump:
        path = write_lock(root, plugins)
        print(f"[刷新] {os.path.relpath(path, root)}：{len(plugins)} 个插件")
    else:
        problems += check_lock(root, plugins)

    if args.json:
        layers = registry_skill_layers(root)
        by_layer = {"core": 0, "app": 0}
        for info in plugins.values():
            for skill in info["skills"]:
                by_layer[layers.get(skill, "core")] += 1
        print(json.dumps({"ok": not problems, "problems": problems,
                          "layers": by_layer,
                          "plugins": {n: {"version": i["version"], "skills": i["skills"]}
                                      for n, i in plugins.items()}}, ensure_ascii=False, indent=2))
    else:
        layers = registry_skill_layers(root)
        by_layer = {"core": 0, "app": 0}
        for info in plugins.values():
            for skill in info["skills"]:
                by_layer[layers.get(skill, "core")] += 1
        total = by_layer["core"] + by_layer["app"]
        print(f"plugin-check —— 根 {root}")
        for name, info in sorted(plugins.items()):
            print(f"[绿] {name:<8} v{info['version']:<6} skills={len(info['skills'])}")
        for p in problems:
            print(f"[红] {p}")
        print(f"总结：{len(plugins)} 个插件 / 本体 {by_layer['core']} ＋ 应用层 {by_layer['app']} ＝ {total} 个技能 / {len(problems)} 项红"
              + ("；结论：绿" if not problems else "；结论：红"))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
