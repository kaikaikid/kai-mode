#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
kai-mode 框架仓 doctor（单一校验入口）
=====================================
用法：
    python scripts/doctor.py                # 逐项检查（29 项）
    python scripts/doctor.py --with-tests   # 追加跑各技能自己的 pytest
    python scripts/doctor.py --json         # 机器可读：{"ok":bool,"checks":[{id,status,detail}]}

仓根默认＝脚本上溯一级（`<仓根>/scripts/doctor.py` → `<仓根>`），`--root` 可指到别的根（假仓自测用）。
只读：除 pytest 自己的缓存外不写盘；只用标准库，不装任何东西。
注册表口径只有一份：本仓 `core/skills/set-kai-mode/scripts/magpie-sync.py` 里的注册表读写与装机集派生，
这里 import 那个模块来比，不复制第二份逻辑。
第 13 项 `install-sync` 依赖宿主状态（中央库在不在、装没装）：库定位不到 ⇒ 跳过，不是红。
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import os
import re
import subprocess
import sys
import shutil
import tempfile

try:  # Windows 控制台下中文输出
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# import magpie-sync 时别在技能目录里落 __pycache__（那会被装机尺当成正本差异带进中央库）
sys.dont_write_bytecode = True

HERE = os.path.dirname(os.path.abspath(__file__))
OWN_ROOT = os.path.abspath(os.path.join(HERE, ".."))
MAGPIE_SYNC = os.path.join(OWN_ROOT, "core", "skills", "set-kai-mode", "scripts", "magpie-sync.py")

FRONTMATTER_ORDER = ("name", "status", "approved_by", "approved", "sources", "description", "version", "updated")
TEXT_EXT = (".md", ".py", ".bat", ".cmd", ".ps1", ".json", ".yml", ".yaml", ".txt", ".cfg", ".ini", ".sh")
# 机器绝对路径：盘符路径、\Users\ 家目录、/home/、%USERPROFILE%
MACHINE_RE = (
    (re.compile(r"[A-Za-z]:\\"), "drive"),
    (re.compile(r"\\Users\\"), "other"),
    (re.compile(r"/home/"), "other"),
    (re.compile(r"%USERPROFILE%"), "other"),
)
# 用法例句豁免要显式标记：早期版本只认一个「例」字，正文里「例外」「比例」也会整行放行（体检 M8）。
EXAMPLE_RE = re.compile(r"示例|例如[：:]|例句|用法[:：]|e\.g\.|\bexample\b", re.IGNORECASE)
LINK_RE = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
ALLOW_MARK = "# doctor:allow-machine-path"

# ── 14 解耦门（ADR-0004「代价与迁移」）：项目硬路径不许回流进框架正本 ──────────
DECOUPLE_DIRS = ("core", "board", "intake", "ops", "templates")
DECOUPLE_EXT = (".md", ".py", ".json", ".bat", ".tsv")
# 模式按 ADR 判据的 grep 口径（大小写敏感）；命中行报「文件:行号:模式」。
DECOUPLE_PATTERNS = ("kai-vass", ".ai/router", ".ai/tasks", "docs/artifacts/adrs", ".ai/scope", "kai-vass-v2")
# 配置模板本体是项目差异层的载体：audit_dir 等字段采样值就是硬路径的合法新家（ADR-0004 D2 把
# .ai/scope/audit 收编进 paths.audit_dir），所以模板只对 .ai/scope 豁免；退役面（.ai/router）与
# 项目专名（kai-vass）在模板里同样不许出现，照扫。
CONFIG_TEMPLATE_REL = "templates/kai-mode.project.json"
CONFIG_TEMPLATE_EXEMPT = (".ai/scope",)
# 模型 slug 黑名单：框架仓与配置模板都不许写死具体模型（ADR-0008 D3：模型是用户的决定）。
SLUG_MARKS = ("group/", "-xhigh", "claude", "grok", "gpt", "gemini", "deepseek", "qwen",
              "kimi", "glm-", "minimax", "anthropic")
DECOUPLE_FIX = ("修法：硬路径改读项目配置实例字段（<项目仓根>/.ai/kai-mode.project.json，schema 4），"
                "字段映射见 docs/adr/0004-project-config-schema.md D2；读不到实例就 rc≠0 报缺件清单，别猜路径；"
                "模型只按人格配（models.agents.<人格>.model，null=宿主默认），见 docs/adr/0008")


def load_magpie_sync():
    """import 本仓的 magpie-sync（注册表口径只有它一份）。"""
    if not os.path.isfile(MAGPIE_SYNC):
        return None
    spec = importlib.util.spec_from_file_location("kai_mode_magpie_sync", MAGPIE_SYNC)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def registry(root, ms):
    """注册表读不出来就返回 (None, 说明)，不抛。"""
    if ms is None:
        return None, "magpie-sync 读不出来"
    data, err = ms.read_skill_registry(root)
    if err:
        return None, err
    if data is None:
        return None, "注册表不存在"
    return data, None


def parse_frontmatter(path: str):
    """返回 (顶层键顺序, name 值, 错误)：只认顶层 `key:`，缩进块（sources/description）不算键。"""
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    if not lines or lines[0].strip() != "---":
        return None, None, "没有 frontmatter"
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return None, None, "frontmatter 没闭合"
    keys, name = [], None
    for line in lines[1:end]:
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):(.*)$", line)
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip()
        keys.append(key)
        if key == "name":
            name = val.strip().strip('"').strip("'")
    return keys, name, None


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


def chk_frontmatter(root, ms):
    """03 每条：SKILL.md frontmatter 八字段齐全且顺序固定；name 与目录名、与注册表名三处一致。"""
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"注册表不可用（01 已报）：{err}"
    problems = []
    for entry in data.get("skills") or []:
        if not isinstance(entry, dict):
            continue
        rel = str(entry.get("path") or "")
        if not rel:
            continue
        md = os.path.join(root, *rel.split("/"), "SKILL.md")
        if not os.path.isfile(md):
            continue  # 路径缺失归 05 报
        keys, name, ferr = parse_frontmatter(md)
        if ferr:
            problems.append(f"{rel}/SKILL.md：{ferr}")
            continue
        ks = tuple(keys or [])
        # 八字段必须齐全且相对顺序不变；Agent Skills 1.2 的扩展字段
        # （dependencies/allowed-tools/license/compatibility/metadata）允许补充，不判红
        core = tuple(k for k in ks if k in FRONTMATTER_ORDER)
        if core != FRONTMATTER_ORDER:
            missing = [k for k in FRONTMATTER_ORDER if k not in ks]
            problems.append(f"{rel}/SKILL.md：frontmatter 八字段/顺序不对（缺 {missing} 实到 {ks}）")
            continue
        dirname = os.path.basename(rel.replace("\\", "/").rstrip("/"))
        if name != dirname or name != entry.get("name"):
            problems.append(f"{rel}/SKILL.md：name 三处不一致"
                            f"（frontmatter={name!r} 目录={dirname!r} 注册表={entry.get('name')!r}）")
    if problems:
        head = "；".join(problems[:6])
        more = f"（共 {len(problems)} 处）" if len(problems) > 6 else ""
        return "fail", head + more
    return "ok", f"{len(data.get('skills') or [])} 条 frontmatter 八字段齐全、顺序一致、name 三处一致"


def chk_skill_bindings(root, ms):
    """技能归属绑定：how/why/sharpen 的 metadata.owner_role 与 allowed_roles 必须是七角色之一。"""
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"注册表不可用（01 已报）：{err}"
    canon = os.path.join(root, "roles", "canon")
    role_ids = (
        {f[:-3] for f in os.listdir(canon) if f.endswith(".md")}
        if os.path.isdir(canon) else set()
    )
    if not role_ids:
        return "skip", "没有 roles/canon/"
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
        checked += 1
        owner = re.search(r"^\s+owner_role:\s*([A-Za-z0-9_-]+)\s*$", fm, re.M)
        allowed = re.search(r"^\s+allowed_roles:\s*\[(.*?)\]", fm, re.M)
        if owner is None:
            problems.append(f"{name}：缺 metadata.owner_role")
        elif owner.group(1) not in role_ids:
            problems.append(f"{name}：owner_role={owner.group(1)} 不在七角色")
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
        return "skip", "没有 how/why/sharpen 技能"
    return "ok", f"{checked} 个方法技能的 owner/allowed 角色都在七角色内"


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

    # 插件布局：市场清单里的每个插件 skills/* 必须在清单里；有 plugin.json 却没进市场的目录也红
    market = os.path.join(root, ".claude-plugin", "marketplace.json")
    if not os.path.isfile(market):
        if problems:
            return "fail", "；".join(problems)
        return "skip", "没有 skills/ 也没有市场清单"
    try:
        with open(market, encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError):
        return "skip", "市场清单 JSON 解析失败"
    plugins = [x for x in (m.get("plugins") or []) if isinstance(x, dict)]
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
        problems.append(f"插件目录没进市场清单：{'、'.join(orphans)}（补 .claude-plugin/marketplace.json）")
    if problems:
        return "fail", "；".join(problems)
    msg = f"市场布局中 {len(on_disk)} 个技能都登记了；市场插件 {len(names)} 个"
    if legacy_on_disk:
        msg += f"；skills/ 旧布局 {len(legacy_on_disk)} 个都登记了"
    return "ok", msg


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


def chk_machine_path(root, ms):
    """06 技能正文/脚本里的机器绝对路径 ⇒ 红。
    豁免三种（都不放行真实机器路径以外的误伤）：
      · 该行有 `# doctor:allow-machine-path` 标记
      · 该文件在仓根 `doctor.allowlist.json` 里（没有这个文件就不建）
      · 该行是用法例句（例/示例/example）或转义字面量（`"D:\\\\"` 这种，不是路径）"""
    allow_path = os.path.join(root, "doctor.allowlist.json")
    allow_files = set()
    if os.path.isfile(allow_path):
        try:
            with open(allow_path, encoding="utf-8") as f:
                data = json.load(f)
            raw = data.get("files") if isinstance(data, dict) else data
            allow_files = {str(x).replace("\\", "/") for x in (raw or [])}
        except (OSError, ValueError):
            allow_files = set()
    # 2026-10-28：扫描面从根 skills/ 扩到插件 skills×5 ＋ templates/adapters/manifests。
    # 旧扫描面在本仓只含一个 .vbs（不在 TEXT_EXT）——循环 0 次执行、构造性恒绿（体检 H5）。
    scan_roots = [os.path.join(root, "skills")]
    scan_roots += [os.path.join(root, p, "skills") for p in ("core", "board", "intake", "ops")]
    scan_roots += [os.path.join(root, d) for d in ("templates", "adapters", "manifests")]
    scan_roots = [d for d in scan_roots if os.path.isdir(d)]
    if not scan_roots:
        return "skip", "没有 skills/ 目录"
    scan_files = []
    for skills_dir in scan_roots:
        for base, dirs, files in os.walk(skills_dir):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            scan_files.extend(os.path.join(base, fn) for fn in files if fn.lower().endswith(TEXT_EXT))
    hits, exempt = [], []
    for p in scan_files:
        rel = os.path.relpath(p, root).replace("\\", "/")
        if rel in allow_files:
            exempt.append(f"{rel}（allowlist）")
            continue
        try:
            with open(p, encoding="utf-8") as f:
                lines = f.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for i, line in enumerate(lines, 1):
            if ALLOW_MARK in line:
                continue
            real, escaped = [], False
            for rx, kind in MACHINE_RE:
                for m in rx.finditer(line):
                    # 转义字面量＝`"D:\\"` 这种描述转义本身的写法；`Path("D:\\data")` 是真硬编码，
                    # 早期版本只要盘符后跟反斜杠就放行，等于给真路径开了后门（体检 M8）。
                    if kind == "drive" and line.startswith("\\\\", m.end()):
                        if line[m.end() + 2:].strip()[:1] in ("", '"', "'", ")"):
                            escaped = True
                            continue
                    real.append(m)
            if real:
                if EXAMPLE_RE.search(line):
                    exempt.append(f"{rel}:{i}（用法例句）")
                else:
                    hits.append(f"{rel}:{i}：{line.strip()[:80]}")
            elif escaped:
                exempt.append(f"{rel}:{i}（转义字面量）")
    if not scan_files:
        return "fail", "扫描面为空（0 个文件被量）——machine-path 的尺是瞎的，先修扫描面"
    if hits:
        return "fail", "；".join(hits[:6]) + (f"（共 {len(hits)} 处）" if len(hits) > 6 else "")
    tail = f"，豁免 {len(exempt)} 处" if exempt else ""
    return "ok", f"没有机器绝对路径（量了 {len(scan_files)} 个文件{tail}）"


RESOURCE_RE = re.compile(r'^\s*-\s*resource:\s*["\']?([^"\'\n]+?)["\']?\s*$', re.M)
BRACE_RE = re.compile(r"\{([^{}]+)\}")


def _expand_braces(value: str) -> list:
    m = BRACE_RE.search(value)
    if not m:
        return [value]
    out = []
    for alt in m.group(1).split(","):
        out.extend(_expand_braces(value[:m.start()] + alt.strip() + value[m.end():]))
    return out


def _dead_sources(root: str, rel: str, skill_dir: str, text: str) -> tuple:
    """sources[].resource 里的路径必须指向随装件（本技能自己的文件或 skills/<名>/…）。
    不含 "/" 或含空白的条目是自然语言引用（项目配置字段、票源、上游出处），不判路径。
    只校 install:auto 的技能：manual 件本来就不随装，它的 sources 指向框架仓文档是设计内。"""
    bad, checked = [], 0
    for m in RESOURCE_RE.finditer(text):
        res = m.group(1).strip()
        if "/" not in res or any(ch.isspace() for ch in res):
            continue  # 自然语言引用（项目配置字段、票源、上游出处）不判路径；路径项不含空白
        for variant in _expand_braces(res.split("#", 1)[0]):
            checked += 1
            if variant.startswith("skills/"):
                p = os.path.join(root, *variant.split("/"))
            else:
                p = os.path.join(skill_dir, *variant.split("/"))
            if not os.path.exists(p):
                bad.append(f"{rel}/SKILL.md sources → {variant}")
    return bad, checked


def chk_broken_link(root, ms):
    """07 SKILL.md 里的相对 markdown 链接 + sources 随装件路径，指向的东西不存在 ⇒ 红。"""
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"注册表不可用（01 已报）：{err}"
    broken, scanned, res_checked = [], 0, 0
    for entry in data.get("skills") or []:
        if not isinstance(entry, dict):
            continue
        rel = str(entry.get("path") or "")
        if not rel:
            continue
        md = os.path.join(root, *rel.split("/"), "SKILL.md")
        if not os.path.isfile(md):
            continue
        scanned += 1
        with open(md, encoding="utf-8") as f:
            text = f.read()
        for m in LINK_RE.finditer(text):
            target = m.group(1).strip()
            if not target or target.startswith(("#", "http://", "https://", "mailto:", "/")):
                continue
            if re.match(r"^[A-Za-z]:[\\/]", target):
                continue
            target = target.split("#", 1)[0]
            if not target:
                continue
            resolved = os.path.normpath(os.path.join(os.path.dirname(md), *target.split("/")))
            if not os.path.exists(resolved):
                broken.append(f"{rel}/SKILL.md → {target}")
        if str(entry.get("install") or "") == "auto":
            dead, n = _dead_sources(root, rel, os.path.join(root, *rel.split("/")), text)
            broken.extend(dead)
            res_checked += n
    if broken:
        return "fail", "；".join(broken[:6]) + (f"（共 {len(broken)} 处）" if len(broken) > 6 else "")
    return "ok", f"{scanned} 份 SKILL.md 的相对链接都在；sources 随装件路径 {res_checked} 条都在"


TRACKED_DATA_SUFFIXES = (".pyc", ".pyo", ".db", ".db-wal", ".db-shm", ".db-journal",
                         ".sqlite", ".sqlite3", ".log", ".tmp", ".pid", ".jsonl")
TRACKED_DATA_DIRS = ("__pycache__", ".pytest_cache", ".workbuddy")
TRACKED_DATA_ROOT_DIRS = ("agent-data", ".agent-data", "verify", "logs", ".cache")
HANDOFF_MONTH_SEGMENT_RE = re.compile(r"^\d{4}-\d{2}$")


def _is_tracked_handoff_flow(path):
    """本仓 handoff/ 里被跟踪的文件，哪些算开发流水（GitHub 上不该看见）。"""
    if not path.startswith("handoff/"):
        return False
    parts = path.split("/")
    if any(HANDOFF_MONTH_SEGMENT_RE.match(seg) for seg in parts[1:-1]):
        return True                              # 住在日期目录里的，连 .gitkeep 一起
    if SCAFFOLD_HANDOFF_SOURCE_RE.match(path):
        return False                             # 四件规范／模板＝init-project 的骨架源
    if parts[-1] == ".gitkeep":
        return len(parts) > 4                    # 槽位与看板状态目录之外的占位
    return True                                  # 其余（看板工单等）


def _tracked_dev_records(root, paths):
    """返回 git 跟踪文件里属于「开发期间数据」的那些：缓存／运行产物 + 本仓 handoff 流水。"""
    roots = tuple(d + "/" for d in TRACKED_DATA_ROOT_DIRS)
    has_layout = os.path.isfile(os.path.join(root, *LAYOUT_REL.split("/")))
    out = []
    for x in paths:
        path = x.replace("\\", "/")
        if (path.endswith(TRACKED_DATA_SUFFIXES)
                or any(seg in TRACKED_DATA_DIRS for seg in path.split("/"))
                or path.startswith(roots)):
            out.append(x)
        elif has_layout and _is_tracked_handoff_flow(path):
            out.append(x)
    return out


def _in_git_repo(root):
    """linked worktree 的 .git 是文件不是目录——isdir 会误判；以 git rev-parse 为准（体检 M6）。"""
    try:
        p = subprocess.run(["git", "-C", root, "rev-parse", "--git-dir"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        return p.returncode == 0
    except (OSError, ValueError):
        return False


def chk_tracked_cache(root, ms):
    """08 git 跟踪的文件里出现缓存、运行数据或本仓开发流水 ⇒ 红。"""
    if not _in_git_repo(root):
        return "skip", "不是 git 仓（不适用）"
    try:
        p = subprocess.run(["git", "-C", root, "ls-files"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
    except (OSError, ValueError) as exc:
        return "skip", f"git 不可用：{exc}"
    if p.returncode != 0:
        return "skip", "git ls-files 失败（不适用）"
    bad = _tracked_dev_records(root, p.stdout.splitlines())
    if bad:
        return "fail", "；".join(bad[:6]) + (f"（共 {len(bad)} 处）" if len(bad) > 6 else "")
    return "ok", "git 跟踪的文件里没有缓存/运行数据/开发流水"


def chk_gitattributes(root, ms):
    """09 .gitattributes 里要有 `*.bat text eol=crlf`（.bat 落回 LF 会让 cmd 直接崩）。"""
    path = os.path.join(root, ".gitattributes")
    if not os.path.isfile(path):
        return "fail", f"没有 .gitattributes：{path}"
    with open(path, encoding="utf-8") as f:
        lines = [l.strip() for l in f.read().splitlines()]
    want = "*.bat text eol=crlf"
    if want in lines:
        return "ok", f".gitattributes 有 `{want}`"
    near = [l for l in lines if l.startswith("*.bat")]
    return "fail", f".gitattributes 缺 `{want}`（现有：{near or '无 *.bat 行'}）"


def chk_install_set(root, ms):
    """10 magpie-sync 派生的装机集合 == 注册表里 install:auto 的集合（import 那个模块比，不复制逻辑）。"""
    if ms is None:
        return "fail", "magpie-sync 读不出来"
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"注册表不可用（01 已报）：{err}"
    auto = [e.get("name") for e in data.get("skills") or []
            if isinstance(e, dict) and e.get("install") == "auto"]
    auto_set = set(auto)
    try:
        plan = ms.install_plan(root)
    except SystemExit as exc:
        return "fail", f"magpie-sync 拒绝这份注册表：{exc}"
    derived = set(plan)
    if derived != auto_set:
        return "fail", (f"不一致：注册表 auto={sorted(x for x in auto_set if x)}，"
                        f"magpie-sync 派生={sorted(derived)}")
    return "ok", f"一致：{len(auto_set)} 条（{'、'.join(sorted(x for x in auto_set if x))}）"


def chk_version_readme(root, ms):
    """11 VERSION 的版本串要出现在 README.md 里（两处版本口径必须一致）。"""
    vf, rf = os.path.join(root, "VERSION"), os.path.join(root, "README.md")
    if not os.path.isfile(vf):
        return "fail", f"没有 VERSION 文件：{vf}"
    with open(vf, encoding="utf-8") as f:
        ver = f.read().strip()
    if not os.path.isfile(rf):
        return "fail", f"没有 README.md：{rf}"
    with open(rf, encoding="utf-8") as f:
        text = f.read()
    if ver not in text:
        return "fail", f"VERSION={ver} 没出现在 README.md（两处版本口径不一致）"
    return "ok", f"VERSION={ver} 出现在 README.md"


def chk_skill_tests(root, ms):
    """12 --with-tests：跑各技能自带测试 + 仓级 `scripts/tests`、`engine/tests`。
    有 pytest 用 pytest；技能测试在没有 pytest 时退化到标准库 unittest；
    仓级测试是 doctor 自己的回归网，pytest 不可用即如实报红，不静默跳过。"""
    skills_dir = os.path.join(root, "skills")
    targets = []
    seen = set()
    # 新布局：按清单里每个技能的路径找自带测试；老布局：skills/<名> 平铺
    data, _ = registry(root, ms)
    skill_dirs = []
    for entry in (data or {}).get("skills") or []:
        rel = str((entry or {}).get("path") or "")
        if rel:
            skill_dirs.append((str(entry.get("name") or rel), os.path.join(root, *rel.split("/"))))
    if os.path.isdir(skills_dir):
        for name in sorted(os.listdir(skills_dir)):
            skill_dirs.append((name, os.path.join(skills_dir, name)))
    for name, skill_dir in skill_dirs:
        for sub in ("scripts/tests", "tests"):
            d = os.path.join(skill_dir, *sub.split("/"))
            if os.path.isdir(d) and d not in seen:
                seen.add(d)
                targets.append((name, d))
    repo_tests_dirs = [os.path.join(root, "scripts", "tests"), os.path.join(root, "engine", "tests")]
    repo_tests_dirs = [d for d in repo_tests_dirs if os.path.isdir(d)]
    has_repo_tests = bool(repo_tests_dirs)
    if not targets and not has_repo_tests:
        return "skip", "没有技能自带的测试目录，也没有仓级测试目录"

    def _run(args):
        return subprocess.run([sys.executable] + args, capture_output=True, text=True,
                              encoding="utf-8", errors="replace", cwd=root)

    bad, mode = [], ""
    for name, d in targets:
        p = _run(["-m", "pytest", d, "-q", "-p", "no:cacheprovider"])
        if p.returncode != 0 and "No module named pytest" in (p.stderr or ""):
            mode = "unittest"
            p = _run(["-m", "unittest", "discover", "-s", d])
        elif p.returncode == 0:
            mode = mode or "pytest"
        if p.returncode != 0:
            tail = ((p.stdout or "") + (p.stderr or "")).strip().splitlines()[-1:] or [""]
            bad.append(f"{name}：{tail[0][:120]}")
    if has_repo_tests:
        for repo_tests in repo_tests_dirs:
            label = "仓级 " + os.path.relpath(repo_tests, root).replace(os.sep, "/")
            p = _run(["-m", "pytest", repo_tests, "-q", "-p", "no:cacheprovider"])
            if p.returncode != 0 and "No module named pytest" in (p.stderr or ""):
                bad.append(f"{label}：pytest 不可用，未跑")
            elif p.returncode != 0:
                tail = ((p.stdout or "") + (p.stderr or "")).strip().splitlines()[-1:] or [""]
                bad.append(f"{label}：{tail[0][:120]}")
            else:
                mode = mode or "pytest"
    if bad:
        return "fail", "；".join(bad[:6]) + (f"（共 {len(bad)} 处）" if len(bad) > 6 else "")
    label = f"{len(targets)} 个技能测试目录" if targets else "无技能测试目录"
    repo_label = " ＋ ".join("仓级 " + os.path.relpath(d, root).replace(os.sep, "/")
                            for d in repo_tests_dirs)
    return "ok", f"{label} ＋ {repo_label} 全绿（跑法 {mode or 'pytest'}）"


def chk_install_sync(root, ms):
    """13 装机同步：中央库里的技能副本还等于本仓吗？库记住的装机来源是不是本仓？（只读，不写盘）
    这是「本仓为准」从口头约定变成可发现的关键闸：项目仓那份旧脚本若被再跑会把库刷回旧版，
    这项检查当场点名并给修法。库定位不到 ⇒ 跳过（本仓可以脱离宿主单跑）。"""
    if ms is None:
        return "fail", "magpie-sync 读不出来"
    lib = ms.find_library()
    if not lib or not os.path.isdir(lib):
        return "skip", f"中央库定位不到（{getattr(ms, 'LIBRARY_ENV', 'KAI_MAGPIE_LIBRARY')} 未设，~/*/skills/staff 没有指向库的链接）"
    fix = (f"python core/skills/set-kai-mode/scripts/magpie-sync.py apply --root {root} --library {lib}")
    try:
        plan = ms.install_plan(root)
    except SystemExit as exc:
        return "fail", f"magpie-sync 拒绝这份注册表：{exc}"
    profile = ms.marked_profile(lib)
    if profile:
        try:
            plan = ms.install_plan(root, profile)
        except SystemExit as exc:
            return "fail", f"回执档位 {profile} 读不出：{exc}"
    problems = []
    blocked = []
    rules = ms.payload_rules(root)
    # ① 库副本 vs 本仓正本：逐文件 SHA-256（payload_files 跳过 tests/ 与缓存产物，
    #    技能自带测试是本仓开发件，不进安装面，也不该出现在库里）
    for name in plan:
        src = ms.family_src(root, name, plan)
        dst = os.path.join(lib, name)
        if not os.path.isdir(src):
            problems.append(f"{name}：注册表指向的正本目录不存在（{src}）")
            continue
        try:
            a = ms.payload_files(src, rules)
        except PermissionError:
            # 环境（安全层/占用）拦读源件：这一条核对不了，如实记账，不判红也不假装通过
            blocked.append(name)
            continue
        if not a:
            # tree_files 用 os.walk，被安全层拦时会静默返回空树 —— 当拦读处理，不当「库内缺件」
            blocked.append(name)
            continue
        if not os.path.isdir(dst):
            # 库里没有这一条。先确认源件**内容**真的读得出来：读不出说明是环境拦读，
            # 这不是「内容不符」，不能当成缺陷让人去修。
            try:
                ms.sha256(next(iter(a.values())))
            except (PermissionError, OSError):
                blocked.append(name)
                continue
            problems.append(f"{name}：库内没有这一条")
            continue
        try:
            b = ms.payload_files(dst, rules)
        except PermissionError:
            blocked.append(name)
            continue
        for p in sorted(x for x in set(a) & set(b) if ms.sha256(a[x]) != ms.sha256(b[x])):
            problems.append(f"{name}/{p}：内容不符")
        for p in sorted(set(a) - set(b)):
            problems.append(f"{name}/{p}：库内缺件")
        for p in sorted(set(b) - set(a)):
            problems.append(f"{name}/{p}：库内多出")
    # ② 装机来源标记：库得记得自己是从本仓装的（判据用 magpie-sync 的 marked_root，这里只补人话原因）
    lib_root = ms.library_root(lib)
    marker_path = ms.source_marker_path(lib)
    marked = ms.marked_root(lib_root)
    # 团长拍板另有所指的正本仓时，本仓（分支/工作区 clone）不做安装源核对：
    # 库的来源标记本就不该指向本仓，误判 fail 只会诱导 apply 反向覆盖正本。
    # 用环境变量点名，不在正本里写机器路径；marker 缺失/损坏的 fail 语义不变。
    canonical = os.environ.get("KAI_CANONICAL_INSTALL_ROOT", "").strip()
    if canonical and marked is not None and os.path.normcase(marked) == os.path.normcase(os.path.abspath(canonical)):
        return "skip", (f"库来源按团长拍板指向正本仓（{canonical}），工作区仓不做安装源核对；"
                        f"保留 tools 正本自身全绿语义与 marker 缺失/坏 marker 的 fail")
    if marked is None:
        if not os.path.isfile(marker_path):
            problems.append(f"装机来源没钉死：库根没有 {marker_path}（谁在别的仓目录下跑装机器就会刷回旧版）")
        else:
            problems.append(f"装机来源没钉死：标记读不出用不了（{marker_path} 损坏／schema 不认识／指向的仓不在了）")
    elif os.path.normcase(marked) != os.path.normcase(os.path.abspath(root)):
        problems.append(f"这个库是从 {marked} 装的，不是本仓")
    # ③ 库内不得残留开发件（tests/、缓存）：apply 会清，这里量盘上现状
    for name in plan:
        d = os.path.join(lib, name)
        if not os.path.isdir(d):
            continue
        for base, dnames, fnames in os.walk(d):
            for x in list(dnames):
                if x in rules.get("exclude_dirs", ()):
                    rel = os.path.relpath(os.path.join(base, x), d).replace(os.sep, "/")
                    problems.append(f"{name}/{rel}：库内残留开发件")
                    dnames.remove(x)
            for f in fnames:
                if f.endswith(tuple(rules.get("exclude_suffixes") or ())):
                    rel = os.path.relpath(os.path.join(base, f), d).replace(os.sep, "/")
                    problems.append(f"{name}/{rel}：库内残留开发件")
    if problems:
        head = "；".join(problems[:6])
        more = f"（共 {len(problems)} 处）" if len(problems) > 6 else ""
        return "fail", f"{head}{more}。修法：{fix}"
    if blocked:
        tail = f"其余 {len(plan) - len(blocked)} 个逐字相同"
        return "skip", (f"{len(blocked)} 个技能源件被环境拦读、核对不了（{'、'.join(blocked)}）；{tail}。"
                        f"安全层放行后复跑本项")
    return "ok", (f"{len(plan)} 个技能副本与本仓逐字相同；档位={profile or 'full'}；"
                  f"装机来源＝本仓（{root}）")


PROFILES_REL = "manifests/install-profiles.json"
PROFILES_SCHEMA = "kai-mode-install-profiles/1"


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


LAYOUT_REL = "manifests/package-layout.json"
LAYOUT_SCHEMA = "kai-mode-package-layout/1"
SCAFFOLD_HANDOFF_SOURCE_RE = re.compile(
    r"^handoff/(?:README\.md|60-board/README\.md|templates/[^/]+\.md)$")


def _safe_rel(value) -> bool:
    """落点必须留在目标仓内：非空、相对、不含 ..。"""
    if not isinstance(value, str) or not value.strip():
        return False
    norm = value.replace("\\", "/")
    if norm.startswith("/") or re.match(r"^[A-Za-z]:", norm):
        return False
    return ".." not in norm.split("/")


def chk_package_layout(root: str, ms):
    """24 三层打包边界（ADR-0011）：本仓开发件不进宿主库，也不进项目骨架。
    静态查清单与安装面；有 scripts/init-project.py 就实跑一次，生成文件集合必须与清单逐件相等。"""
    path = os.path.join(root, *LAYOUT_REL.split("/"))
    if not os.path.isfile(path):
        return "skip", f"没有 {LAYOUT_REL}（旧仓不适用）"
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as exc:
        return "fail", f"{LAYOUT_REL} 读不出：{exc}"
    if not isinstance(data, dict) or data.get("schema") != LAYOUT_SCHEMA:
        return "fail", f"{LAYOUT_REL} schema 不是 {LAYOUT_SCHEMA}"
    problems = []
    repo_only = data.get("repo_only")
    if (not isinstance(repo_only, list) or not repo_only
            or not all(isinstance(x, str) and x for x in repo_only)):
        problems.append("repo_only 必须是非空字符串数组")
    hp = data.get("host_payload") if isinstance(data.get("host_payload"), dict) else {}
    if hp.get("source") != ".claude-plugin/marketplace.json#plugin-skills":
        problems.append("host_payload.source 必须指向 .claude-plugin/marketplace.json#plugin-skills（名单不另抄一份）")
    dirs = hp.get("exclude_dirs")
    sufs = hp.get("exclude_suffixes")
    need_dirs = {"tests", "__pycache__", ".pytest_cache"}
    if not isinstance(dirs, list) or not need_dirs <= set(dirs):
        problems.append("host_payload.exclude_dirs 必须含 " + "／".join(sorted(need_dirs)))
    if not isinstance(sufs, list) or ".pyc" not in sufs:
        problems.append("host_payload.exclude_suffixes 必须含 .pyc")
    spec = data.get("project_scaffold") if isinstance(data.get("project_scaffold"), dict) else {}
    if not spec:
        problems.append("缺 project_scaffold")
    else:
        pp = spec.get("push_policy")
        if not (isinstance(pp, dict) and pp.get("from") and pp.get("to")):
            problems.append("缺 project_scaffold.push_policy（初始化必铺推送边界）")
        dr = spec.get("dual_repo")
        if not (isinstance(dr, dict) and dr.get("from") and dr.get("to")):
            problems.append("缺 project_scaffold.dual_repo（初始化必铺双仓库开发规范）")
    # 安装面实量：payload 不得含被排除的开发件（防安装器与清单脱钩）
    reg, reg_err = registry(root, ms) if ms is not None else (None, "magpie-sync 读不出来")
    if reg is None:
        problems.append(f"注册表不可用：{reg_err}")
    else:
        rules = ms.payload_rules(root)
        dirs_ex = set(rules.get("exclude_dirs") or ())
        suf_ex = tuple(rules.get("exclude_suffixes") or ())
        for entry in reg.get("skills") or []:
            if not isinstance(entry, dict) or entry.get("install") != "auto":
                continue
            rel = str(entry.get("path") or "")
            src = os.path.join(root, *rel.split("/")) if rel else ""
            if not src or not os.path.isdir(src):
                continue
            leaked = sorted(
                p for p in ms.payload_files(src, rules)
                if any(seg in dirs_ex for seg in p.split("/")[:-1]) or p.endswith(suf_ex)
            )
            if leaked:
                problems.append(
                    f"{entry.get('name')} 安装面混入开发件（清单排除没生效）：{'、'.join(leaked[:4])}")
    # 骨架源与落点
    cfg = spec.get("config") if isinstance(spec.get("config"), dict) else {}
    gloss = spec.get("glossary") if isinstance(spec.get("glossary"), dict) else {}
    ppol = spec.get("push_policy") if isinstance(spec.get("push_policy"), dict) else {}
    drep = spec.get("dual_repo") if isinstance(spec.get("dual_repo"), dict) else {}
    hand = spec.get("handoff") if isinstance(spec.get("handoff"), dict) else {}
    sources = []
    for label, item in (("config", cfg), ("glossary", gloss),
                        ("push_policy", ppol), ("dual_repo", drep)):
        frm, to = item.get("from"), item.get("to")
        if not isinstance(frm, str) or not frm or not _safe_rel(to):
            problems.append(f"project_scaffold.{label} 的 from/to 不合法")
            continue
        sources.append(frm)
        if not os.path.isfile(os.path.join(root, *frm.split("/"))):
            problems.append(f"{label} 源件不存在：{frm}")
    hand_files = hand.get("files") if isinstance(hand.get("files"), dict) else {}
    if not hand_files:
        problems.append("project_scaffold.handoff.files 必须是非空映射")
    for frm, to in hand_files.items():
        sources.append(frm)
        if not SCAFFOLD_HANDOFF_SOURCE_RE.match(frm):
            problems.append(f"交接骨架源越界（只许 README／看板 README／templates 模板）：{frm}")
        if not isinstance(to, str) or not to.startswith("handoff/") or not _safe_rel(to):
            problems.append(f"交接骨架落点必须留在 handoff/：{to!r}")
        if not os.path.isfile(os.path.join(root, *frm.split("/"))):
            problems.append(f"交接骨架源件不存在：{frm}")
    for frm in sources:
        if frm == "docs" or frm.startswith("docs/"):
            problems.append(f"骨架源件来自 docs/（本仓正本，不许复制）：{frm}")
    if not _safe_rel(spec.get("adr_dir")):
        problems.append("project_scaffold.adr_dir 必须是仓内相对路径")
    placeholder = spec.get("placeholder")
    if not isinstance(placeholder, str) or not placeholder:
        problems.append("project_scaffold.placeholder 必须是非空文件名")
    slots = hand.get("slots") if isinstance(hand.get("slots"), list) else []
    monthly = hand.get("monthly_slots") if isinstance(hand.get("monthly_slots"), list) else []
    board_slot = hand.get("board_slot")
    board_children = hand.get("board_children") if isinstance(hand.get("board_children"), list) else []
    if not slots:
        problems.append("handoff.slots 必须是非空数组")
    if board_slot not in slots:
        problems.append("handoff.board_slot 必须在 slots 里")
    if not board_children:
        problems.append("handoff.board_children 必须是非空数组")
    if set(monthly) | {board_slot} != set(slots):
        problems.append("handoff.monthly_slots ＋ board_slot 必须正好覆盖 slots")
    if problems:
        return "fail", "；".join(problems[:6]) + (f"（共 {len(problems)} 处）" if len(problems) > 6 else "")
    # 实跑对账：生成面必须与清单逐件相等
    init = os.path.join(root, "scripts", "init-project.py")
    if not os.path.isfile(init):
        return "ok", "清单与安装面通过（没有 scripts/init-project.py，未实跑骨架）"
    with tempfile.TemporaryDirectory(prefix="kai-layout-") as tmp:
        target = os.path.join(tmp, "proj")
        os.makedirs(target)
        answers = {
            "project": "layout-probe", "ticket_source": "github", "repo_slug": "probe/probe",
            "handoff_dir": "handoff", "ideas_dir": "ideas",
            "adr_dir": spec["adr_dir"], "rules_dir": ".ai/rules", "host": "qoder",
            "finish_gate": "scripts/finish.py",
            "boom_summary_ticket": "", "agent_models": None, "push_policy": "workspace-local",
        }
        apath = os.path.join(tmp, "answers.json")
        with open(apath, "w", encoding="utf-8") as f:
            json.dump(answers, f, ensure_ascii=False)
        p = subprocess.run([sys.executable, init, "--repo", target, "--answers", apath],
                           capture_output=True, text=True, encoding="utf-8",
                           errors="replace", cwd=root)
        if p.returncode != 0:
            tail = ((p.stdout or "") + (p.stderr or "")).strip().splitlines()[-2:]
            return "fail", f"init-project 实跑失败 rc={p.returncode}：{' '.join(tail)[:240]}"
        actual = set()
        for base, _d, files in os.walk(target):
            for fn in files:
                actual.add(os.path.relpath(os.path.join(base, fn), target).replace(os.sep, "/"))
        adr_src = os.path.join(root, "docs", "adr")
        adr_names = sorted(fn for fn in os.listdir(adr_src)
                           if fn.endswith(".md")) if os.path.isdir(adr_src) else []
        leaked = []
        if adr_names:
            for rel in sorted(actual):
                try:
                    with open(os.path.join(target, *rel.split("/")), encoding="utf-8",
                              errors="replace") as f:
                        text = f.read()
                except OSError:
                    continue
                hit = [n for n in adr_names if n in text]
                if hit:
                    leaked.append(f"{rel} ← {'、'.join(hit[:2])}")
        if leaked:
            return "fail", "骨架夹带本仓 ADR 文件名（开发记录混入）：" + "；".join(leaked[:4])
        month = dt.date.today().strftime("%Y-%m")
        expected = {cfg["to"], gloss["to"], ppol["to"], f"{spec['adr_dir']}/{placeholder}"}
        if drep.get("to"):
            expected.add(drep["to"])
        expected |= set(hand_files.values())
        for slot in slots:
            subs = board_children if slot == board_slot else [month]
            for sub in subs:
                expected.add(f"handoff/{slot}/{sub}/{placeholder}")
        missing, extra = sorted(expected - actual), sorted(actual - expected)
        if missing or extra:
            bits = []
            if missing:
                bits.append("缺：" + "、".join(missing[:6]))
            if extra:
                bits.append("多：" + "、".join(extra[:6]))
            return "fail", "骨架实跑与清单不一致（" + "；".join(bits) + "）"
    n_auto = sum(1 for e in (reg.get("skills") or [])
                 if isinstance(e, dict) and e.get("install") == "auto")
    return "ok", (f"三层边界通过：安装面 {n_auto} 条无开发件；骨架 {len(slots)} 槽／"
                  f"{len(expected)} 件与清单逐件一致")


CFG_ASKED_GATES = ("finish_cmd",)
MACHINE_PATH_RE = re.compile(r"^([A-Za-z]:[\\/]|[\\\\]{2})")


def _cfg_leaves(node, prefix=""):
    out = set()
    if isinstance(node, dict):
        for k, v in node.items():
            if str(k).startswith("_") or k == "schema":
                continue
            p = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, dict) and v:
                out |= _cfg_leaves(v, p)
            elif isinstance(v, list) and v and isinstance(v[0], dict):
                out |= {f"{p}.{kk}" for kk in v[0] if not str(kk).startswith("_")}
            else:
                out.add(p)
    return out


def _cfg_values(node, prefix=""):
    out = []
    if isinstance(node, dict):
        for k, v in node.items():
            if str(k).startswith("_"):
                continue
            p = f"{prefix}.{k}" if prefix else str(k)
            if isinstance(v, (dict, list)):
                out.extend(_cfg_values(v, p))
            else:
                out.append((p, v))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            p = f"{prefix}[{i}]"
            if isinstance(v, (dict, list)):
                out.extend(_cfg_values(v, p))
            else:
                out.append((p, v))
    return out


def chk_config_instance(root: str, ms):
    """26 配置实例零虚构值：实跑一次 init-project，生成的实例必须
    ①键集与模板一致 ②值里不留 <占位>（没问出来就 null）③不留机器绝对路径
    ④gates 里非 null 的键只能是问答过的门。模板没问的字段预置本仓的值 ⇒ 红。"""
    tpl_rel = os.path.join(root, *LAYOUT_REL.split("/"))
    if not os.path.isfile(tpl_rel):
        return "skip", f"没有 {LAYOUT_REL}（不适用）"
    try:
        with open(tpl_rel, encoding="utf-8") as f:
            layout = json.load(f)
        spec = layout["project_scaffold"]
        cfg_from = os.path.join(root, *spec["config"]["from"].split("/"))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return "fail", f"{LAYOUT_REL} 读不出配置模板落点：{exc}"
    init_py = os.path.join(root, "scripts", "init-project.py")
    if not (os.path.isfile(cfg_from) and os.path.isfile(init_py)):
        return "skip", "没有配置模板或初始化器（不适用）"
    tmp = tempfile.mkdtemp(prefix="kai-doctor-cfg-")
    try:
        if subprocess.run(["git", "-C", tmp, "init", "-q"], capture_output=True).returncode != 0:
            return "skip", "git 不可用（不适用）"
        answers = {
            "project": "doctor-probe", "ticket_source": "github", "repo_slug": "probe/proj",
            "handoff_dir": "handoff", "ideas_dir": "ideas",
            "adr_dir": "docs/adr", "rules_dir": ".ai/rules", "host": "qoder", "finish_gate": "",
            "boom_summary_ticket": "", "agent_models": None, "push_policy": "workspace-local",
        }
        ans_file = os.path.join(tmp, "answers.json")
        with open(ans_file, "w", encoding="utf-8") as f:
            json.dump(answers, f, ensure_ascii=False)
        p = subprocess.run([sys.executable, init_py, "--repo", tmp, "--answers", ans_file],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        inst = os.path.join(tmp, *spec["config"]["to"].split("/"))
        if p.returncode != 0 or not os.path.isfile(inst):
            return "fail", "实跑 init-project 没生成实例（rc=%s）：%s" % (
                p.returncode, (p.stdout or p.stderr or "").strip()[:160])
        with open(cfg_from, encoding="utf-8") as f:
            tpl = json.load(f)
        with open(inst, encoding="utf-8") as f:
            got = json.load(f)
        problems = []
        tkeys, gkeys = _cfg_leaves(tpl), _cfg_leaves(got)
        if tkeys != gkeys:
            miss = sorted(tkeys - gkeys)
            extra = sorted(gkeys - tkeys)
            problems.append("键集不一致（模板缺 %s／实例多 %s）" % (miss[:4] or "无", extra[:4] or "无"))
        for k, v in _cfg_values(got):
            if isinstance(v, str) and "<" in v and ">" in v:
                problems.append(f"占位没答就落盘：{k}")
            elif isinstance(v, str) and MACHINE_PATH_RE.match(v):
                problems.append(f"机器绝对路径进了实例：{k}")
        fake = sorted(k.split(".")[-1] for k, v in _cfg_values(got.get("gates") or {})
                      if v not in (None,) and k.split(".")[-1] not in CFG_ASKED_GATES)
        if fake:
            problems.append("模板预置了没被问答的门：" + "、".join(fake[:5]))
        if problems:
            return "fail", "；".join(problems[:5]) + (f"（共 {len(problems)} 处）"
                                                    if len(problems) > 5 else "")
        gates_live = [k for k in (got.get("gates") or {}) if not k.startswith("_")]  # 注释键不算门
        return "ok", ("实跑生成实例通过：%d 个叶子键与模板一致，零占位、零机器路径；"
                      "gates %d 键里只有问答过的非 null" % (len(gkeys), len(gates_live)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


PAYLOAD_TEXT_SUFFIXES = (".md", ".py", ".json", ".ps1", ".sh", ".sql", ".yaml", ".yml", ".txt")


def _framework_url_rx(root: str):
    """框架仓 URL 的匹配式从市场清单派生（owner + name），换组织不用改代码（体检 L9）。
    清单读不出来就不查这一条——宁可少一条，不写死一个会过期的地址。"""
    try:
        with open(os.path.join(root, ".claude-plugin", "marketplace.json"), encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError):
        return None
    owner = (m.get("owner") or {}).get("name") if isinstance(m.get("owner"), dict) else None
    name = m.get("name")
    if not (isinstance(owner, str) and isinstance(name, str) and owner and name):
        return None
    return re.compile(r"github\.com/" + re.escape(owner) + r"/" + re.escape(name), re.IGNORECASE)


PAYLOAD_FORBIDDEN = (
    ("框架 ADR 文件名", re.compile(r"docs/adr/0\d{3}")),
    ("框架 ADR 编号", re.compile(r"ADR-?\s?0\d{3}")),
    ("维护者门禁命令", re.compile(r"(?<!env-)doctor\.py")),
    ("裸 ADR 编号", re.compile(r"(?<![\w/`.-])0\d{3}(?![\d.])")),
)


def chk_payload_refs(root: str, ms):
    """25 安装面零开发史（ADR-0013）：install:auto 的 payload 里不得出现框架仓 URL、
    ADR 编号／文件名、维护者门禁命令，Markdown 相对链接也不得指向装不走的本仓开发件。
    `install:manual` 是维护侧件，豁免。"""
    if ms is None:
        return "fail", "magpie-sync 读不出来"
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"注册表不可用（01 已报）：{err}"
    rules = ms.payload_rules(root)
    active = []
    for entry in data.get("skills") or []:
        if not isinstance(entry, dict) or entry.get("install") != "auto":
            continue
        rel = str(entry.get("path") or "").strip("/")
        if rel:
            active.append((entry.get("name"), rel))
    allowed = [rel for _name, rel in active]
    url_rx = _framework_url_rx(root)
    rules_all = ([("框架仓 URL", url_rx)] if url_rx else []) + list(PAYLOAD_FORBIDDEN)
    scanned, bad = 0, []
    for name, rel in active:
        src = os.path.join(root, *rel.split("/"))
        if not os.path.isdir(src):
            continue
        for path in ms.payload_files(src, rules).values():
            if not path.endswith(PAYLOAD_TEXT_SUFFIXES):
                continue
            scanned += 1
            with open(path, encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()  # 只读一遍：早期版本 md 被读两次（体检 L13）
            where = f"{name}/{os.path.relpath(path, src)}"
            for label, rx in rules_all:
                for lineno, line in enumerate(lines, 1):
                    if rx.search(line):
                        bad.append(f"{where}:{lineno} → {label}「{line.strip()[:40]}」")
            if not path.endswith(".md"):
                continue
            fenced = False
            for lineno, line in enumerate(lines, 1):
                stripped = line.lstrip()
                if stripped.startswith("```") or stripped.startswith("~~~"):
                    fenced = not fenced
                    continue
                if fenced:
                    continue
                for m in LINK_RE.finditer(line):
                    raw = m.group(1).strip()
                    if (not raw or raw.startswith(("#", "mailto:", "/"))
                            or re.match(r"^[A-Za-z]:[\\/]", raw)):
                        continue
                    where = f"{name}/{os.path.relpath(path, src)}:{lineno}"
                    if raw.startswith(("http://", "https://")):
                        continue
                    target = raw.split("#", 1)[0]
                    if not target:
                        continue
                    resolved = os.path.normpath(os.path.join(os.path.dirname(path), *target.split("/")))
                    relres = os.path.relpath(resolved, root).replace(os.sep, "/")
                    if relres == ".." or relres.startswith("../"):
                        bad.append(f"{where} → {m.group(1)}（越出本仓）")
                    elif not any(relres == d or relres.startswith(d + "/") for d in allowed):
                        bad.append(f"{where} → {m.group(1)}（指向 {relres}，不随技能安装）")
    if bad:
        return "fail", "；".join(bad[:6]) + (f"（共 {len(bad)} 处）" if len(bad) > 6 else "")
    return "ok", f"{scanned} 份安装面文本：框架仓 URL／ADR 编号与文件名／维护者门禁命令 0 处（manual 件豁免）"


def _decouple_whitelisted(rel: str) -> bool:
    """解耦门白名单（仓内相对路径、正斜杠）：docs/adr（出处注记区）、_superseded/ 归档、
    缓存产物、本门自己的测试 fixture（scripts/tests/；当前扫描面不含 scripts/，这条防扫描面日后扩大）。"""
    segs = rel.split("/")
    if rel.endswith(".pyc") or "__pycache__" in segs or ".pytest_cache" in segs:
        return True
    if "_superseded" in segs[:-1]:  # 归档目录（仓根或任意层级）不算正本
        return True
    if any(segs[i] == "docs" and segs[i + 1] == "adr" for i in range(len(segs) - 1)):
        return True
    return rel.startswith("scripts/tests/")


def _template_models_problems(tpl, personas=()) -> list:
    """schema 3/4 配置模板的 models 子检查（ADR-0008 D3）：只许 {_note, agents}；
    `agents.<人格>.model` 只许 null（框架不写死模型）；键集与盘上人格双向一致。
    models 段已被移除（schema 4+），只检查当它存在时。"""
    problems = []
    models = tpl.get("models")
    if not models:
        return []  # models 段已退役，不报错
    if not isinstance(models, dict):
        return ["models 段不是对象（模型配置必须有家）"]
    for k in ("tiers", "default", "roles"):
        if k in models:
            problems.append(f"models.{k} 已退役（六档词表已退役，ADR-0008 D3）——模型只按人格配")
    extra = sorted(k for k in models if k not in ("_note", "agents"))
    if extra:
        problems.append(f"models 多余键 {', '.join(extra)}（只许 _note/agents）")
    agents = models.get("agents")
    if not isinstance(agents, dict):
        problems.append("models.agents 缺失或不是对象")
        return problems
    for name, spec in sorted(agents.items()):
        if not isinstance(spec, dict):
            problems.append(f"models.agents.{name} 不是对象")
            continue
        junk = sorted(k for k in spec if k != "model")
        if junk:
            problems.append(f"models.agents.{name} 多余键 {', '.join(junk)}（只许 model）")
        if "model" not in spec:
            problems.append(f"models.agents.{name} 缺 model（写 null = 宿主默认）")
        elif spec["model"] is not None:
            problems.append(f"models.agents.{name}.model={spec['model']!r}（模板只许 null：框架不写死模型）")
    if personas:
        missing = sorted(set(personas) - set(agents))
        ghost = sorted(set(agents) - set(personas))
        if missing:
            problems.append(f"models.agents 缺人格：{', '.join(missing)}")
        if ghost:
            problems.append(f"models.agents 有盘上不存在的人格：{', '.join(ghost)}")
    return problems


def chk_decoupling(root, ms):
    """14 解耦门（ADR-0004「代价与迁移」）：skills/ loops/ templates/ 的文本文件里不许再有项目硬路径
    （kai-vass、.ai/router、.ai/tasks、docs/artifacts/adrs、.ai/scope、kai-vass-v2），命中即红并按
    「文件:行号:模式」点名。白名单：docs/adr（出处注记）、_superseded/、缓存产物、本门测试 fixture；
    配置模板本体只对 .ai/scope 豁免（字段采样值是硬路径的合法新家），其余模式照扫。
    子检查：配置模板 schema==3 时，models 段只许按人格配、值只许 null（ADR-0008 D3）。"""
    bases = [os.path.join(root, d) for d in DECOUPLE_DIRS if os.path.isdir(os.path.join(root, d))]
    if not bases:
        return "skip", "没有插件目录或 templates/（不适用）"
    hits, scanned = [], 0
    for base in bases:
        for b, dirs, files in os.walk(base):
            dirs[:] = [x for x in dirs if x not in ("__pycache__", ".pytest_cache")]
            for fn in sorted(files):
                if not fn.lower().endswith(DECOUPLE_EXT):
                    continue
                p = os.path.join(b, fn)
                rel = os.path.relpath(p, root).replace("\\", "/")
                if _decouple_whitelisted(rel):
                    continue
                scanned += 1
                pats = [x for x in DECOUPLE_PATTERNS
                        if rel != CONFIG_TEMPLATE_REL or x not in CONFIG_TEMPLATE_EXEMPT]
                try:
                    with open(p, encoding="utf-8") as f:
                        lines = f.read().splitlines()
                except (OSError, UnicodeDecodeError):
                    continue
                for i, line in enumerate(lines, 1):
                    matched = [x for x in pats if x in line]
                    # 长模式命中就不再报被它包含的短模式（kai-vass-v2 命中不重复报 kai-vass）
                    matched = [x for x in matched if not any(x != y and x in y for y in matched)]
                    hits.extend(f"{rel}:{i}:{x}" for x in matched)
    problems = []
    if hits:
        head = "；".join(hits[:6]) + (f"（共 {len(hits)} 处）" if len(hits) > 6 else "")
        problems.append(f"硬路径残留：{head}")
    tpl_note = ""
    tpl_path = os.path.join(root, *CONFIG_TEMPLATE_REL.split("/"))
    if os.path.isfile(tpl_path):
        try:
            with open(tpl_path, encoding="utf-8") as f:
                tpl = json.load(f)
        except (OSError, ValueError) as exc:
            problems.append(f"{CONFIG_TEMPLATE_REL} 不是合法 JSON：{exc}")
        else:
            if tpl.get("schema") in (3, 4):
                problems.extend(_template_models_problems(tpl))
            else:
                tpl_note = f"；配置模板 schema={tpl.get('schema')!r}，models 子检查只对 schema 3/4 生效"
    else:
        tpl_note = "；配置模板不在，models 子检查跳过"
    if problems:
        return "fail", "；".join(problems) + "。" + DECOUPLE_FIX
    return "ok", (f"{'/'.join(DECOUPLE_DIRS)} 扫了 {scanned} 份文本文件，六种硬路径 0 命中；"
                  f"配置模板 models 只按人格配、无模型 slug{tpl_note}")


# ── 15 交接文档分类（handoff/）：两级路径 / 命名 / frontmatter / 类型词与槽位一致 ────
HANDOFF_SLOTS = ("00-inbox", "10-session", "20-plan", "30-research", "40-review",
                 "50-comms", "60-board", "90-archive")
# 60-board 按「工作流状态」分（角色与人格划分还在演进，目录不绑架未定概念）
HANDOFF_BOARD_STATES = ("open", "claimed", "done")
HANDOFF_ARCHIVE = "archive"  # 看板归档：60-board/archive/YYYY-MM/ + 月度索引 YYYY-MM.md
# 类型词 → 槽位（正本在 handoff/README.md §二 槽位判定表，两处必须一致）
HANDOFF_TYPE2SLOT = {
    "handoff": "10-session", "carry": "10-session",
    "plan": "20-plan", "fixplan": "20-plan", "design": "20-plan", "spec": "20-plan", "roadmap": "20-plan",
    "research": "30-research", "analysis": "30-research", "comparison": "30-research",
    "census": "30-research", "survey": "30-research",
    "review": "40-review", "audit": "40-review", "triage": "40-review",
    "postmortem": "40-review", "acceptance": "40-review",
    "msg": "50-comms", "ask": "50-comms", "answer": "50-comms", "notice": "50-comms",
    "task": "60-board", "dispatch": "60-board", "claim": "60-board", "blocked": "60-board",
    "hotfix": "60-board",
}
HANDOFF_NAME_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2})-(.+)\.md$")
HANDOFF_MONTH_RE = re.compile(r"^(\d{4})-(\d{2})$")
ROOT_MD_ALLOWED = ("README.md", "AGENTS.md", "CHANGELOG.md", "GLOSSARY.md")
INBOX_TTL_DAYS = 7


def _fm_fields(path):
    """读文件头 frontmatter 的 key→value（只取顶层 `key:`，剥掉行内 # 注释）。没有则 None。"""
    try:
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    except (OSError, UnicodeDecodeError):
        return None
    if not lines or lines[0].strip() != "---":
        return None
    out = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", line)
        if m:
            out[m.group(1)] = re.split(r"\s+#", m.group(2), maxsplit=1)[0].strip().strip('"').strip("'")
    return out


def _handoff_files(root):
    """handoff/ 下受检的 .md（规范本体 README.md 与 templates/ 不参与命名检查）。"""
    hd = os.path.join(root, "handoff")
    out = []
    for base, _dirs, files in os.walk(hd):
        rel_dir = os.path.relpath(base, root).replace("\\", "/")
        if rel_dir.split("/")[1:2] == ["templates"]:
            continue
        for fn in files:
            if not fn.endswith(".md"):
                continue
            rel = f"{rel_dir}/{fn}"
            if fn == "README.md":
                continue  # 规范本体与槽级协议（如 60-board/README.md）不参与命名检查
            out.append((rel, os.path.join(base, fn)))
    return sorted(out)


def chk_handoff(root, ms):
    """15 交接文档分类：八槽齐全 / 两级路径 / 命名 / frontmatter 一致 / 类型词对槽 / inbox 不滞留 / 仓根无散落。"""
    hd = os.path.join(root, "handoff")
    if not os.path.isdir(hd):
        return "fail", "没有 handoff/（交接文档唯一落点，规范见 handoff/README.md）"
    bad, warns = [], []
    for slot in HANDOFF_SLOTS:
        if not os.path.isdir(os.path.join(hd, slot)):
            bad.append(f"缺槽位 handoff/{slot}/")
    for name in sorted(os.listdir(hd)):
        if os.path.isdir(os.path.join(hd, name)) and name not in HANDOFF_SLOTS and name != "templates":
            bad.append(f"handoff/ 下非法子目录 {name}/（只许八槽 + templates）")
    if not os.path.isfile(os.path.join(hd, "README.md")):
        bad.append("handoff/README.md 缺失（分类规范入口）")

    today = dt.date.today()
    files = _handoff_files(root)
    for rel, path in files:
        fn = os.path.basename(path)
        parts = rel.split("/")
        # 两级：handoff/<槽>/<YYYY-MM 或状态>/<文件>（看板归档多一层月份）
        slot, sub = (parts[1], parts[2]) if len(parts) >= 3 else ("", "")
        if slot == "60-board" and sub == HANDOFF_ARCHIVE:
            if len(parts) == 4:
                continue  # 月度生命周期索引（handoff-board.py archive 生成），豁免
            if len(parts) != 5 or not HANDOFF_MONTH_RE.match(parts[3]):
                bad.append(f"{rel}：看板归档应为 60-board/archive/YYYY-MM/")
        elif len(parts) != 4:
            bad.append(f"{rel}：必须落在两级目录（handoff/<槽>/<YYYY-MM|状态>/）")
            continue
        m = HANDOFF_NAME_RE.match(fn)
        if not m:
            bad.append(f"{rel}：命名不合 YYYY-MM-DD-<slug>-<类型>.md")
            continue
        try:
            filedate = dt.date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
        except ValueError:
            bad.append(f"{rel}：文件名日期不合法")
            continue
        if slot == "60-board" and sub != HANDOFF_ARCHIVE:
            if sub not in HANDOFF_BOARD_STATES:
                bad.append(f"{rel}：看板子目录只许 {'/'.join(HANDOFF_BOARD_STATES)}")
        elif slot != "60-board":  # 看板不按月分，按状态分
            mm = HANDOFF_MONTH_RE.match(sub)
            if not mm:
                bad.append(f"{rel}：二级目录应是 YYYY-MM，实际 {sub}/")
            elif sub != f"{m.group(1)}-{m.group(2)}":
                bad.append(f"{rel}：文件名年月 {m.group(1)}-{m.group(2)} 与所在目录 {sub}/ 不符")
        if slot == "00-inbox" and (today - filedate).days > INBOX_TTL_DAYS:
            # 提示不判红：滞留天数随日期自己变，判红会把「停机前必须绿」变成跨天时间弹（体检 L8）
            warns.append(f"{rel} 收件箱滞留 {(today - filedate).days} 天（>{INBOX_TTL_DAYS} 天该归位）")

        # 归档区保留原件：类型词与 frontmatter 的 slot 都按原槽留痕，只校验命名与年月。
        if slot == "90-archive":
            continue

        tword = fn[:-3].rsplit("-", 1)[-1].lower()
        want = HANDOFF_TYPE2SLOT.get(tword)
        if want is None:
            bad.append(f"{rel}：类型词 {tword} 未在 handoff/README.md 登记")
        elif want != slot:
            bad.append(f"{rel}：类型词 {tword} 该落 {want}/，现在在 {slot}/")

        # frontmatter 是 AI 识别用途的机器正本：slot/type 必须与落位一致
        fm = _fm_fields(path)
        if fm is None:
            bad.append(f"{rel}：缺 frontmatter（slot/type 是机器认用途的正本，见 templates/）")
        else:
            if fm.get("slot") and fm["slot"] != slot:
                bad.append(f"{rel}：frontmatter slot={fm['slot']} 与实际槽 {slot}/ 不符")
            if fm.get("type") and fm["type"].lower() != tword:
                bad.append(f"{rel}：frontmatter type={fm['type']} 与文件名类型词 {tword} 不符")

        try:
            with open(path, encoding="utf-8") as f:
                lines = f.read().splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        fence = False
        for i, line in enumerate(lines, 1):
            if line.lstrip().startswith("```"):
                fence = not fence
                continue
            if fence or ALLOW_MARK in line or EXAMPLE_RE.search(line):
                continue
            for rx, kind in MACHINE_RE:
                hit = rx.search(line)
                if hit and not (kind == "drive" and line.startswith("\\\\", hit.end())
                                and line[hit.end() + 2:].strip()[:1] in ("", '"', "'", ")")):
                    bad.append(f"{rel}:{i}：机器绝对路径（应写相对仓根）")
                    break

    for fn in sorted(os.listdir(root)):
        if fn.endswith(".md") and fn not in ROOT_MD_ALLOWED:
            bad.append(f"仓根散落文档 {fn}（应进 handoff/ 对应槽）")

    if bad:
        return "fail", "；".join(bad[:6]) + (f"（共 {len(bad)} 处）" if len(bad) > 6 else "")
    tail = ("；提示：" + "；".join(warns[:3])) if warns else ""
    return "ok", f"handoff/ 八槽齐全，{len(files)} 份文档两级路径·命名·frontmatter 均合规{tail}"


# ── 16 技能格式对齐 Agent Skills 规范 1.2（Anthropic 开放标准，Claude/Codex/Cursor/Copilot 采纳）──
# 规范要点：name 与目录名一致（小写字母数字+连字符）、version 必填且 semver、
# description ≤1024 字符、SKILL.md < 500 行、未知顶层字段忽略（故本仓扩展字段不违规）。
SPEC_MAX_LINES = 500
SPEC_MAX_DESC = 1024
SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")
KEBAB_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def chk_skill_spec(root, ms):
    """16 技能格式对齐规范 1.2：version(semver) / description(≤1024) / SKILL.md(<500 行) / name 与目录名一致。"""
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"注册表不可用（01 已报）：{err}"
    bad, nonkebab, scanned = [], [], 0
    for e in data.get("skills") or []:
        if not isinstance(e, dict):
            continue
        d = os.path.join(root, e.get("path", ""))
        p = os.path.join(d, "SKILL.md")
        if not os.path.isfile(p):
            continue
        try:
            with open(p, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        scanned += 1
        nm = e.get("name", "?")
        lines = text.splitlines()
        if len(lines) > SPEC_MAX_LINES:
            bad.append(f"{nm}：SKILL.md {len(lines)} 行 > {SPEC_MAX_LINES}（细则应拆进 references/）")
        fm = {}
        if lines and lines[0].strip() == "---":
            for line in lines[1:]:
                if line.strip() == "---":
                    break
                m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", line)
                if m:
                    fm[m.group(1)] = m.group(2).strip()
        if not fm:
            bad.append(f"{nm}：没有 frontmatter")
            continue
        ver = fm.get("version", "")
        if not SEMVER_RE.match(ver):
            bad.append(f"{nm}：version 不是 semver（{ver or '缺'}）")
        m = re.search(r"description: >?\n((?:  .*\n)+)", text)
        desc = " ".join(x.strip() for x in m.group(1).splitlines()) if m else fm.get("description", "")
        if not desc:
            bad.append(f"{nm}：description 为空")
        elif len(desc) > SPEC_MAX_DESC:
            bad.append(f"{nm}：description {len(desc)} 字符 > {SPEC_MAX_DESC}")
        if fm.get("name", "") != os.path.basename(d):
            bad.append(f"{nm}：frontmatter name 与目录名不一致")
        if not KEBAB_RE.match(fm.get("name", "")):
            nonkebab.append(fm.get("name", ""))
    tail = f"；非 kebab-case 名 {len(nonkebab)} 个（中文口令是有意偏离，不判红）" if nonkebab else ""
    if bad:
        return "fail", "；".join(bad[:6]) + (f"（共 {len(bad)} 处）" if len(bad) > 6 else "")
    return "ok", f"{scanned} 份 SKILL.md 对齐规范 1.2（version/description/行数/name）{tail}"



# ── 18 判据归属门（ADR-0007）：一条判据一个家，退役词与平行正本都要红 ──────────
CANON_REL = "docs/canon.json"


def canon_scan(root):
    """扫判据归属：返回 (hits, scanned, err)。hits 逐条 (relf, lineno, kind, term)。
    与 chk_canon 共用同一把尺——`--list-retired` 打印的就是门自己会红的那些条，
    不是另写一份 grep（两份尺必然漂）。"""
    path = os.path.join(root, CANON_REL)
    if not os.path.isfile(path):
        return [], 0, f"缺件：{CANON_REL}（判据归属表正本）"
    try:
        with open(path, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return [], 0, f"{CANON_REL} 读不出来：{exc!r}"
    retired = cfg.get("retired_terms") or []
    exempt = tuple(cfg.get("exempt") or ())
    keys = cfg.get("canon_keys") or []
    # 口径面比通用文本面宽：手册 .html/.js 与看板 .sql 注释也是人读的活文案。
    exts = tuple(cfg.get("canon_text_ext") or TEXT_EXT)
    files = []
    for rel in cfg.get("scan_roots") or []:
        p = os.path.join(root, rel)
        if os.path.isfile(p):
            files.append(p)
        elif os.path.isdir(p):
            for dirpath, dirs, names in os.walk(p):
                dirs[:] = [x for x in dirs if x not in ("__pycache__", ".pytest_cache")]
                for fn in names:
                    if fn.endswith(exts):
                        files.append(os.path.join(dirpath, fn))
    hits, scanned = [], 0
    for fp in files:
        relf = os.path.relpath(fp, root).replace("\\", "/")
        if any(relf.startswith(e) for e in exempt):
            continue
        try:
            with open(fp, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        scanned += 1
        for i, ln in enumerate(text.splitlines(), 1):
            if "canon:allow-retired" in ln:
                continue  # 显式声明某词已退役的那一行，豁免
            for term in retired:
                if term in ln:
                    hits.append((relf, i, "退役词", term))
            for ck in keys:
                if relf == ck.get("home"):
                    continue
                if not any(relf.startswith(x) for x in (ck.get("forbidden") or [])):
                    continue
                try:
                    if re.search(ck["pattern"], ln):
                        hits.append((relf, i, "平行正本", f"{ck['key']}（家={ck['home']}）"))
                except re.error:
                    hits.append((relf, i, "判据键正则非法", str(ck.get("key"))))
    return hits, scanned, None


def chk_canon(root, ms):
    """18 判据归属：退役词黑名单 + 每个判据键只许住 home，不许出现在 forbidden 目录。"""
    hits, scanned, err = canon_scan(root)
    if err:
        return "fail", err
    try:
        with open(os.path.join(root, CANON_REL), encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        cfg = {}
    if hits:
        bad = [f"{relf}:{i} {kind}「{term}」" for relf, i, kind, term in hits]
        return "fail", "；".join(bad[:6]) + (
            f"（共 {len(bad)} 处；逐条清单跑 doctor.py --list-retired）" if len(bad) > 6 else "")
    return "ok", (f"{scanned} 个文件：退役词 {len(cfg.get('retired_terms') or [])} 个零命中，"
                  f"判据键 {len(cfg.get('canon_keys') or [])} 条单点住家")


# ── 宿主中立（ADR-0008）：宿主专有 token 只许住 adapters/ ─────────────────
HOST_NEUTRAL_DIRS = ("core", "board", "intake", "ops", "methods", "skills")
HOST_TOKENS = (
    (re.compile(r"\$\{?CLAUDE_"), "CLAUDE_*"),
    (re.compile(r"\$\{?ARGUMENTS\}?"), "$ARGUMENTS"),
    (re.compile(r"\bqoder_cron\b"), "qoder_cron"),
    (re.compile(r"\bcreate_chat_session\b"), "create_chat_session"),
    (re.compile(r"~/\.claude/"), "~/.claude"),
    (re.compile(r"\.claude/"), ".claude/"),
    (re.compile(r"\.opencode/"), ".opencode/"),
    (re.compile(r"\.codex/"), ".codex/"),
    (re.compile(r"\bcodex exec\b"), "codex exec"),
    (re.compile(r"\bopencode run\b"), "opencode run"),
    (re.compile(r"\bmcp__[A-Za-z0-9_]+"), "mcp__*"),
    # 自然语言点名宿主（体检 M2）：字面 token 黑名单抓不到「Claude Code / Qoder」这类正文措辞。
    # 大小写敏感是有意的——CSS 的 `cursor:pointer` 不能算命中。
    (re.compile(r"\bClaude Code\b"), "Claude Code"),
    (re.compile(r"\bQoder\b"), "Qoder"),
    (re.compile(r"\bCodex\b"), "Codex"),
    (re.compile(r"\bOpenCode\b"), "OpenCode"),
)
# 安装器按宿主分腿，点名宿主是它的职责（各宿主 flag 仍应下沉 adapters，见体检 M2 未完成项）
HOST_NEUTRAL_ALLOW = ("core/skills/set-kai-mode/",)
# 角色提示词指纹注释解析正则（落点对照门与自发现共用，只扫一次）。
KAI_ROLE_FP_RE = re.compile(r"<!--\s*kai-role\s+(.*?)\s*-->")
# ── 角色层（ADR-0033）：正本／皮肤／宿主投影 ────────────────────────────────
def _load_rolelib(root: str):
    """按路径加载 scripts/rolelib.py：与 render-roles.py 共用同一套判据，不写第二份。"""
    import importlib.util
    p = os.path.join(root, "scripts", "rolelib.py")
    if not os.path.isfile(p):
        return None
    spec = importlib.util.spec_from_file_location("_kai_rolelib", p)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_registry_export(root: str):
    """按路径加载 scripts/export-role-registry.py；registry 门与导出命令共用同一份。"""
    import importlib.util
    p = os.path.join(root, "scripts", "export-role-registry.py")
    if not os.path.isfile(p):
        return None
    spec = importlib.util.spec_from_file_location("_kai_registry_export", p)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _first_registry_diff(want, got, path="root"):
    """首个差异的可读路径；用于点名哪份文件/哪条/哪个字段漂了。"""
    if type(want) is not type(got):
        return f"{path} 类型 {type(got).__name__} ≠ 期望 {type(want).__name__}"
    if isinstance(want, dict):
        missing = sorted(set(want) - set(got))
        extra = sorted(set(got) - set(want))
        if missing:
            return f"{path} 缺字段 {missing[0]!r}"
        if extra:
            return f"{path} 多字段 {extra[0]!r}"
        for k in want:
            d = _first_registry_diff(want[k], got[k], f"{path}.{k}")
            if d:
                return d
        return None
    if isinstance(want, list):
        if len(want) != len(got):
            return f"{path} 条数 {len(got)} ≠ 期望 {len(want)}"
        key = next((k for k in ("role_id", "profession_id")
                    if all(isinstance(x, dict) and k in x for x in want + got)), None)
        if key:
            def _key(x):
                base = str(x[key])
                return f"{base}:{x['skin']}" if "skin" in x else base
            wm = {_key(x): x for x in want}
            gm = {_key(x): x for x in got}
            for k in sorted(set(wm) | set(gm)):
                if k not in gm:
                    return f"{path} 缺 {k}"
                if k not in wm:
                    return f"{path} 多 {k}"
                d = _first_registry_diff(wm[k], gm[k], f"{path}[{k}]")
                if d:
                    return d
            return None
        for i, (a, b) in enumerate(zip(want, got)):
            d = _first_registry_diff(a, b, f"{path}[{i}]")
            if d:
                return d
        return None
    return None if want == got else f"{path} 期望 {want!r} 实际 {got!r}"


def chk_role_registry(root: str, ms):
    """registry 与正本一致：canon/skin/persona 任一漂移或手改 registry 都红。"""
    from pathlib import Path as _P
    mod = _load_registry_export(root)
    if mod is None:
        return "skip", "没有 scripts/export-role-registry.py（registry 导出未接入）"
    if not os.path.isdir(os.path.join(root, "roles", "registry")):
        return "fail", "registry 未导出：缺 roles/registry/"
    try:
        expected = mod.build_registries(_P(root))
    except Exception as exc:
        return "fail", f"registry 重建失败：{exc!r}"
    for rel, want in sorted(expected.items()):
        p = os.path.join(root, "roles", "registry", *rel.split("/"))
        if not os.path.isfile(p):
            return "fail", f"registry 未导出：缺 {rel}"
        try:
            with open(p, encoding="utf-8") as f:
                got = json.load(f)
        except Exception as exc:
            return "fail", f"{rel} 不是合法 JSON：{exc}"
        if got != want:
            return "fail", (f"registry 与正本不一致：{rel} → "
                            f"{_first_registry_diff(want, got)}；手改或未重导出")
    return "ok", "2 份 registry 与 7 份正本/皮肤/persona 一致"


def chk_persona(root: str, ms):
    """人格层契约：七份 persona；原初内核只读、ego 只放引用、记忆只走 shaman。"""
    from pathlib import Path as _P
    pdir = os.path.join(root, "roles", "persona")
    if not os.path.isdir(pdir):
        return "skip", "没有 roles/persona/（人格层未接入）"
    sys.path.insert(0, os.path.join(root, "scripts"))
    try:
        import persona as _p
    except Exception as e:
        return "fail", f"scripts/persona.py 不可导入：{e}"
    errs = _p.validate(_P(root))
    if errs:
        return "fail", "人格层不合契约： " + "；".join(errs[:6])
    # 原初内核是身份正文的只读基线：identity_core.identity 必须与 guild 皮肤逐字一致。
    # 两份家只许一起动（团长批准＋版本递增），静默只改一边即红。
    try:
        import rolelib as _rl0
        guild = _rl0.load_skin(_P(root), "guild")
        kern_errs = []
        for rid in _p.ROLE_IDS:
            core = (_p.load(_P(root), rid) or {}).get("identity_core") or {}
            face = str(((guild.get("roles") or {}).get(rid) or {}).get("identity", ""))
            if str(core.get("identity", "")) != face:
                kern_errs.append(rid)
        if kern_errs:
            return "fail", ("原初内核与 guild 皮肤身份分叉（" + "、".join(kern_errs)
                             + "）：identity_core.identity 是该身份的只读基线，"
                               "两边必须逐字一致；改要团长批准＋版本递增，一起动")
    except Exception as e:
        return "fail", f"内核-皮肤一致性门跑不起来： {e}"
    # 深度人格层是按需层：默认渲染（render_prompt / render_primary）不得内联 depth 正文。
    # 这条门拦的是「有人改渲染器把 depth 又塞回 system prompt」——那样常驻层会重新膨胀。
    try:
        import rolelib as _rl
        depth_roles = []
        probes = []
        for rid in _p.ROLE_IDS:
            depth = (_p.load(_P(root), rid) or {}).get("depth")
            if not depth:
                continue
            depth_roles.append(rid)
            for k in _p.DEPTH_SECTIONS:
                blob = str(depth.get(k) or "")
                for tok in _rl.HOST_TOKENS:
                    if tok in blob:
                        errs.append(f"{rid}.depth.{k} 含宿主专有词「{tok}」（该住 adapters/）")
                body = blob.strip()
                if not body:
                    continue
                # 探针要能扛住改写与折行：段首 40 字符 + 每行前 16 字符。
                ps = {body[:40].strip()}
                for line in body.splitlines()[:3]:
                    s = line.strip()
                    if len(s) >= 8:
                        ps.add(s[:16])
                probes.append((rid, k, ps))
        # 渲染泄漏门：render_prompt（七角色 × 两皮）＋ render_primary（两皮）两条腿都要查。
        for rid, k, ps in probes:
            for sk in _rl.SKINS:
                rendered = _rl.render_prompt(_P(root), rid, sk)
                if any(p and p in rendered for p in ps):
                    errs.append(f"{rid}.depth.{k} 混进了 {sk} 皮肤的默认渲染"
                                f"（深度层按需，不许内联进 system prompt）")
        for sk in _rl.SKINS:
            primary = _rl.render_primary(_P(root), sk)
            for rid, k, ps in probes:
                if any(p and p in primary for p in ps):
                    errs.append(f"{rid}.depth.{k} 混进了 {sk} 皮肤的主 AI 人格渲染"
                                f"（深度层按需，不许内联进 system prompt）")
        if errs:
            return "fail", "深度层门不过： " + "；".join(errs[:6])
    except Exception as e:
        return "fail", f"深度层渲染门跑不起来：{e}"
    n = len(depth_roles)
    tail = f"；深度层按需 {n}/{len(_p.ROLE_IDS)} 份已接入" if n else "；深度层未接入"
    return "ok", (f"{len(_p.ROLE_IDS)} 份人格层：原初内核只读、ego 只放引用、"
                  f"记忆走 shaman（外部存储）{tail}")


def chk_spec_shared(root: str, ms):
    """共享契约一个家：canon 不许抄共享块，渲染必须四块都在且顺序正确。

    机器面规格（信封头三行、claims 四类、状态词）与输出契约（详略 D0–D3、载体枚举）现在住共享块，
    由渲染器逐字前置。canon 里若还抄一份，就是第二个可写家——八份各抄一遍
    必然漂；抄之前那句「见 roles/xxx.md」更是死指针（子代理没有读仓的工具）。
    """
    from pathlib import Path as _P
    cdir = os.path.join(root, "roles", "canon")
    if not os.path.isdir(cdir):
        return "skip", "没有 roles/canon/（角色层未接入）"
    sys.path.insert(0, os.path.join(root, "scripts"))
    try:
        import rolelib as _rl
    except Exception as e:
        return "fail", f"scripts/rolelib.py 不可导入：{e}"
    errs = []
    # (1) canon 不许抄共享块内容，也不许留死指针
    banned = (
        "`schema_version`", "`idempotency_key`", "`fact` 必带 `evidence_refs`",
        "Writing（文字）", "Video（视频）",
        "状态词只用：完成 / 部分完成 / 阻塞 / 失败",
    )
    for rid in _rl.ROLE_IDS:
        p = _P(root) / "roles" / "canon" / f"{rid}.md"
        if not p.is_file():
            errs.append(f"{rid} 缺正本")
            continue
        text = p.read_text(encoding="utf-8")
        for b in banned:
            if b in text:
                errs.append(f"roles/canon/{rid}.md 抄了共享块内容「{b}」"
                            f"（规格只有共享块一个家）")
    # (2) 渲染：四块共享契约都在，且顺序正确
    heads = (
        ("## 输入契约", _rl.load_input_contract(_P(root))),
        ("## 信封规格", _rl.load_envelope_spec(_P(root))),
        ("## 输出契约", _rl.load_output_contract(_P(root))),
        ("## 总结体例", _rl.load_summary_convention(_P(root))),
    )
    for rid in _rl.ROLE_IDS:
        for sk in _rl.SKINS:
            try:
                rendered = _rl.render_prompt(_P(root), rid, sk)
            except Exception as e:
                errs.append(f"{rid}/{sk} 渲染失败：{e}")
                continue
            pos = []
            for head, block in heads:
                if block not in rendered:
                    errs.append(f"{rid}/{sk} 渲染里缺共享块「{head}」")
                    pos.append(-1)
                    continue
                pos.append(rendered.index(block))
            if pos[0] < 0:
                continue
            if rendered.find("## identity") > pos[0]:
                errs.append(f"{rid}/{sk} 的 identity 排在共享契约之后（人格应在前）")
            if any(pos[i] >= pos[i + 1] for i in range(len(pos) - 1)):
                errs.append(f"{rid}/{sk} 共享块顺序不对（应按 输入契约→信封规格→输出契约→总结体例）")
    if errs:
        return "fail", "共享契约一个家不过： " + "；".join(errs[:6])
    return "ok", (f"canon 零抄写（{len(_rl.ROLE_IDS)} 份）；"
                  f"四块共享契约在 {len(_rl.ROLE_IDS)}×{len(_rl.SKINS)} 份渲染里齐全且顺序正确")


def chk_output_contract(root: str, ms):
    """Reuse the single output-contract CLI; discover external roots, never hardcode them."""
    script = os.path.join(root, "scripts", "output-contract.py")
    if not os.path.isfile(script):
        return "skip", "没有 scripts/output-contract.py（旧仓不适用）"
    args = [sys.executable, script, "check", "--repo", root]
    used = []
    lib = None
    homes = set()
    if ms is not None:
        try:
            lib = ms.find_library()
            if lib and os.path.isdir(lib):
                args += ["--library-root", lib]
                used.append("library")
                try:
                    marked = ms.marked_root(ms.library_root(lib))
                except Exception:
                    marked = None
                if marked and os.path.isdir(marked):
                    args += ["--installed-copy", marked]
                    used.append("install")
                for face in ms.find_kai_faces(lib):
                    homes.add(os.path.dirname(os.path.dirname(face)))
        except Exception as exc:
            return "fail", f"外部根发现失败：{exc}"
    if lib and not homes:
        homes.add(os.path.expanduser("~"))
    for home in sorted(homes):
        candidate = os.path.join(home, "OpenBot", "Agents")
        if os.path.isdir(candidate):
            args += ["--agent-root", candidate]
            used.append("agent")
            break
    for home in sorted(homes):
        candidate = os.path.join(home, "OpenBot", "Shared", "kai-team")
        if os.path.isdir(candidate):
            args += ["--shared-root", candidate]
            used.append("shared")
            break
    if not used:
        return "skip", "output-contract repo-only：未发现外部 library/agent/shared roots（安装面未验）"
    try:
        p = subprocess.run(args, cwd=root, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
    except (OSError, ValueError) as exc:
        return "fail", f"跑不动 output-contract：{exc}"
    out = " ".join(x.strip() for x in ((p.stdout or "") + (p.stderr or "")).splitlines() if x.strip())
    if p.returncode == 0:
        return "ok", "output-contract 全过（repo＋" + "＋".join(used) + "）"
    if p.returncode == 2:
        return "fail", "output-contract 参数/解析失败"
    return "fail", out[:500] or "output-contract 违规"


def chk_depth_publish(root: str, ms):
    """深度人格层 → 安装面技能资源：投影必须与 persona 正本逐字一致。

    `roles/` 属 repo_only，装机面到不了；深度材料要随技能发布，就得有投影。
    投影是生成物（正文由 render_depth 现拼），手改即红——权威源永远是 persona 的 depth 块。
    """
    script = os.path.join(root, "scripts", "depth-publish.py")
    if not os.path.isfile(script):
        return "skip", "没有 scripts/depth-publish.py（旧仓不适用）"
    try:
        p = subprocess.run([sys.executable, script, "--root", root, "--check"], cwd=root,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
    except (OSError, ValueError) as exc:
        return "fail", f"跑不动 depth-publish：{exc}"
    out = " ".join(x.strip() for x in ((p.stdout or "") + (p.stderr or "")).splitlines() if x.strip())
    if p.returncode != 0:
        return "fail", f"深度层投影漂移：{out[:400]}"
    return "ok", out[:300]


def _fenced_blocks(text: str) -> list:
    """把围栏代码块拆成「块」——每块一组行。判模板块要按块判，不能把所有围栏行混在一起。"""
    blocks, cur = [], None
    for line in text.splitlines():
        if line.strip().startswith("```"):
            if cur is None:
                cur = []
            else:
                blocks.append(cur)
                cur = None
            continue
        if cur is not None:
            cur.append(line)
    if cur:
        blocks.append(cur)
    return blocks


def _fenced_lines(text: str) -> list:
    """兼容包装：所有围栏行拉平。⚠ 判「那个模板块」不要用它，用 _fenced_blocks。"""
    return [l for b in _fenced_blocks(text) for l in b]


def _norm_fence_line(line: str) -> str:
    """去掉排版噪声（列表符／引用符／缩进），让「- 搞定：x」也算以「搞定：」开头。"""
    s = line.strip()
    while s[:1] in ("-", "*", "+", ">"):
        s = s[1:].lstrip()
    return s


# 退役的总结标签「家族」——不只两串精确串，同族变体也算退役：
# 「待拍板：无」／「待拍板（无则写…）」／「做完了：」／「还差什么：」／旧标题式。
# 「等你拍板：」是现行措辞，不算；日报的「待拍板」段与正文里的「待拍板项」是另一件东西，排除。
RETIRED_SUMMARY_RE = re.compile(
    r"结果总结｜只看这里"
    r"|结果总结规则"
    r"|(?<!等)待拍板(?![」项])"
    r"|(?<!等)做完了："
    r"|(?<!等)还差什么："
    r"|要你拍(?!板)"
    r"|不用你管"
)
# 真正的表情（不含 → ≤ 这类箭头与数学符号）
EMOJI_RE = re.compile("[☀-➿⬀-⯿️🀀-🫿]")


def chk_summary_derived(root: str, ms):
    """派生体例检查：安装面里出现的总结措辞必须与 summary-slots.json 的 coordinator 条目一致。

    判据是**位置性**的，不��「标记词字面出现过就算」——那会让散文里的「搞定／还欠着／
    等你拍板」把模板本身的漂移盖住（prose 里出现过，模板已经改了，门还是绿的）。
    - roles/summary-convention.md：三槽语义、顺序、指向 summary-slots.json 的指针。
    - roles/summary-slots.json：各角色槽位标记与标题短语（唯一家）。
    - gold/SKILL.md：只许短指针，不要求模板块；不得硬编码 coordinator 的标记词或退役标签。
    - gold/references/commands.md：角色无关的通用表述，不许硬编码康娜的标记词，
      且必须指向唯一家。
    - eval-cases.md：COM-01 与 COM-05 **逐行**判，各行各自要含现行标记词。
    退役标签一律零命中。
    """
    import json as _json
    sp = os.path.join(root, "roles", "summary-slots.json")
    if not os.path.isfile(sp):
        return "skip", "没有 roles/summary-slots.json"
    try:
        data = _json.loads(open(sp, encoding="utf-8").read())
    except Exception as e:
        return "fail", f"summary-slots.json 读不出来：{e}"
    entry = (data.get("roles") or {}).get("coordinator") or {}
    marks = {k: str(entry.get(k) or "").strip() for k in ("done", "open", "ask", "none")}
    title = str(entry.get("title") or "").strip()
    from pathlib import Path as _P
    emoji = ""
    try:
        import rolelib as _rl
        emoji = str((_rl.load_skin(_P(root), "guild")["roles"]["coordinator"]
                     .get("summary_emoji") or "")).strip()
    except Exception as e:
        return "fail", f"读 coordinator 的 summary_emoji 失败：{e}"
    if not all(marks.values()) or not title:
        return "fail", "summary-slots.json 缺 coordinator 的槽位标记词或标题动作短语"

    bad = []
    conv_path = os.path.join(root, "roles", "summary-convention.md")
    if not os.path.isfile(conv_path):
        bad.append("roles/summary-convention.md：文件不在")
    else:
        conv = open(conv_path, encoding="utf-8").read()
        for phrase in ("三槽", "本次结论", "未完成项", "待用户决定", "roles/summary-slots.json"):
            if phrase not in conv:
                bad.append(f"roles/summary-convention.md：缺固定语义/指针「{phrase}」")
    for rid, slot in (data.get("roles") or {}).items():
        for key in ("title", "done", "open", "ask", "none", "tone_cap"):
            if not str(slot.get(key) or "").strip():
                bad.append(f"summary-slots.json：{rid} 缺 {key}")
        for key in ("done", "open", "ask"):
            if not str((slot.get("slot_sources") or {}).get(key) or "").strip():
                bad.append(f"summary-slots.json：{rid} 缺 slot_sources.{key}")

    gold = os.path.join(root, "core", "skills", "gold", "SKILL.md")
    if os.path.isfile(gold):
        text = open(gold, encoding="utf-8").read()
        hit = RETIRED_SUMMARY_RE.search(text)
        if hit:
            bad.append(f"gold/SKILL.md：仍有退役标签「{hit.group(0)}」")
        for k in ("done", "open", "ask", "none"):
            if marks[k] and marks[k] in text:
                bad.append(f"gold/SKILL.md：硬编码了 coordinator 的槽位词「{marks[k]}」；只许短指针")
        if not any(ptr in text for ptr in ("roles/output-contract.md", "roles/summary-convention.md", "roles/summary-slots.json")):
            bad.append("gold/SKILL.md：缺指向输出契约/总结体例/措辞唯一家的短指针")
    else:
        bad.append("gold/SKILL.md：文件不在")

    cmds = os.path.join(root, "core", "skills", "gold", "references", "commands.md")
    if os.path.isfile(cmds):
        with open(cmds, encoding="utf-8") as fh:
            text = fh.read()
        hit = RETIRED_SUMMARY_RE.search(text)
        if hit:
            bad.append(f"gold/references/commands.md：仍有退役标签「{hit.group(0)}」")
        for k in ("done", "open", "ask"):
            if marks[k] in text:
                bad.append(f"gold/references/commands.md：硬编码了 coordinator 的标记词"
                           f"「{marks[k]}」——这里应是角色无关表述")
        if "summary-slots.json" not in text:
            bad.append("gold/references/commands.md：没指向唯一家 roles/summary-slots.json")
    else:
        bad.append("gold/references/commands.md：文件不在")

    ev = os.path.join(root, "docs", "eval-cases.md")
    if os.path.isfile(ev):
        with open(ev, encoding="utf-8") as fh:
            rows = [l for l in fh.read().splitlines()
                    if l.strip().startswith("| COM-01") or l.strip().startswith("| COM-05")]
        if len(rows) != 2:
            bad.append(f"eval-cases.md：COM-01／COM-05 应各一行，实到 {len(rows)} 行")
        # 逐行判：两行各自都要含现行标记词——否则一行对了能盖住另一行漂移。
        for row in rows:
            tag = row.strip().split("|")[1].strip() if "|" in row else "?"
            for k in ("done", "open", "ask", "none"):
                if marks[k] not in row:
                    bad.append(f"eval-cases.md：{tag} 行里缺现行标记词「{marks[k]}」")
            if tag == "COM-05" and title not in row:
                bad.append(f"eval-cases.md：{tag} 行里缺现行标题动作短语「{title}」")
            hit = RETIRED_SUMMARY_RE.search(row)
            if hit:
                bad.append(f"eval-cases.md：{tag} 行仍有退役标签「{hit.group(0)}」")
    else:
        bad.append("eval-cases.md：文件不在")

    # 反向扫描：三个标记词只许出现在唯一家与两份受准派生件里；别处出现即第二个家。
    sanctioned = {"core/skills/gold/SKILL.md", "docs/eval-cases.md"}
    generated = "core/skills/kai-persona-deep/resources"   # 由 persona depth 生成的投影，不算拷贝
    home = "roles/summary-slots.json"                      # 唯一家自身
    for tree in ("core", "docs", "roles"):
        base = os.path.join(root, *tree.split("/"))
        for dirpath, _dirs, files in os.walk(base):
            rel_dir = os.path.relpath(dirpath, root).replace("\\", "/")
            if rel_dir.startswith(generated):
                continue
            for fn in files:
                if not fn.endswith(".md"):
                    continue
                rel = f"{rel_dir}/{fn}"
                if rel in sanctioned or rel == home:
                    continue
                fp = os.path.join(dirpath, fn)
                try:
                    body = open(fp, encoding="utf-8").read()
                except OSError:
                    continue
                for k in ("done", "open", "ask"):
                    if marks[k] and marks[k] in body:
                        bad.append(f"{rel}：出现了 coordinator 的槽位标记词「{marks[k]}」"
                                   f"——只有唯一家与受准派生件可以带它")
                        break
    if bad:
        return "fail", "派生体例漂移： " + "；".join(bad[:6])
    return "ok", "summary-convention／summary-slots 派生一致；gold 仅短指针；commands／eval-cases 对齐，退役标签零命中"


def chk_emoji_derivation(root: str, ms):
    """表情派生门：正本里出现的表情，必须是该角色皮肤 summary_emoji 的值。

    表情的唯一家是皮肤（roles/skins/<skin>.json 的 summary_emoji）；正本里
    硬抄一个字面量，就是皮肤与正本两份家——皮肤改了表情，正本会悄悄漂。
    这道门把「正本里的表情」钉成「从皮肤派生的值」。

    另：通用皮与酒馆皮对同一角色的表情必须一致——不一致说明「表情属于角色
    还是属于皮主题」没定，属于要团长裁的口径问题，这里按现状锁死并报出来。
    """
    import json as _json
    from pathlib import Path as _P
    bad = []
    skins = {}
    for skin in ("generic", "guild"):
        fp = os.path.join(root, "roles", "skins", f"{skin}.json")
        if not os.path.isfile(fp):
            return "skip", f"没有 roles/skins/{skin}.json"
        try:
            skins[skin] = _json.loads(open(fp, encoding="utf-8").read())
        except Exception as e:
            return "fail", f"{skin}.json 读不出来：{e}"
    roles = sorted(skins["guild"].get("roles") or {})
    for rid in roles:
        vals = {s: str((skins[s].get("roles") or {}).get(rid, {}).get("summary_emoji") or "")
                for s in skins}
        if len(set(vals.values())) != 1:
            bad.append(f"{rid}：两皮表情不一致（{vals}）——表情属于角色还是皮主题，未定")
            continue
        mine = next(iter(vals.values()))
        if not mine:
            continue
        canon_p = os.path.join(root, "roles", "canon", f"{rid}.md")
        if not os.path.isfile(canon_p):
            continue
        body = open(canon_p, encoding="utf-8").read()
        for hit in EMOJI_RE.findall(body):
            if hit != mine:
                bad.append(f"{rid}.md：正本里出现表情「{hit}」，但皮肤 summary_emoji 是「{mine}」"
                           f"——表情的唯一家是皮肤，正本只该引用它")
                break
    if bad:
        return "fail", "表情派生漂移： " + "；".join(bad[:6])
    return "ok", "正本里的表情都等于皮肤的 summary_emoji，两皮逐角色一致"


def _repo_parent(root: str):
    """doctor 仓根的上级目录（自发现项目宿主落点的父级锚点，不写死本机路径）。"""
    return os.path.dirname(os.path.abspath(os.path.expanduser(root)))


def _auto_landing_dirs(root: str):
    """除 OpenBot 约定目录外的自发现落点：仓根上级目录下的平铺宿主 agents 目录。

    形态是「一个目录里平铺八个 ``*.md``」（如 ``.claude/agents``／``.qoder/agents``，
    每份带 ``kai-role`` 指纹），OpenBot Agents 是「子目录＋AGENTS.md」。没有则空表，
    不硬编码本机路径——别的机器 clone 下来也能能量到。
    """
    base = _repo_parent(root)
    extra = []
    for rel in (".claude/agents", ".qoder/agents"):
        cand = os.path.join(base, rel)
        if os.path.isdir(cand) and cand not in extra:
            extra.append(cand)
    return extra


def _landing_dirs(root: str):
    """落点目录列表：环境变量优先，其次 OpenBot 宿主约定目录，再自发现平铺宿主目录。

    环境变量 ``KAI_LANDING_DIRS`` 用分号或 os.pathsep 分隔；没配且
    ``~/OpenBot/Agents`` 不存在 ⇒ 空表（调用方按「未配置」跳过，不判红）。
    自发现只在环境变量未配置时追加，已配则完全按变量，不叠加。
    """
    raw = os.environ.get("KAI_LANDING_DIRS", "")
    dirs = []
    for chunk in re.split(r"[;%s]" % re.escape(os.pathsep), raw or ""):
        chunk = chunk.strip()
        if chunk:
            dirs.append(chunk)
    if dirs:
        return dirs
    home = os.environ.get("KAI_DOCTOR_FAKE_HOME") or os.path.expanduser("~")
    default = os.path.join(home, "OpenBot", "Agents")
    if os.path.isdir(default):
        dirs.append(default)
    dirs.extend(_auto_landing_dirs(root))
    return dirs


def chk_landing_compare(root: str, ms):
    """落点对照：已装配到宿主目录的角色提示词，其指纹必须与现渲一致。

    治的病：正本／渲染器改了，但装到宿主目录的那份提示词没跟着重渲——指纹
    落在 ``<!-- kai-role ... -->`` 注释里，比对只看它，不重渲、不写盘。
    """
    from pathlib import Path as _P
    rl = _load_rolelib(root)
    if rl is None:
        return "skip", "没有 scripts/rolelib.py（角色层未接入）"
    dirs = _landing_dirs(root)
    if not dirs:
        return "skip", "未配置落点目录（KAI_LANDING_DIRS 或 ~/OpenBot/Agents），跳过"
    try:
        canon = rl.load_canon(_P(root))
    except Exception as e:
        return "fail", f"正本读不出来：{e}"
    skins = {}
    for skin in rl.SKINS:
        try:
            skins[skin] = rl.load_skin(_P(root), skin)
        except Exception:
            continue

    checked = 0
    skipped = 0
    bad = []
    # 形态计数（detail 分开报数，不合并成糊数）
    opened = 0
    opened_skipped = 0
    flat_checked = 0
    flat_skipped = 0
    for base in dirs:
        if not os.path.isdir(base):
            continue
        for name in sorted(os.listdir(base)):
            sub = os.path.join(base, name)
            agents_md = os.path.join(sub, "AGENTS.md")
            if os.path.isfile(agents_md):
                opened += 1
                _compare_file(base, name, agents_md, checked, skipped, bad, opened_skipped, canon, skins, rl)
                continue
            md_flat = os.path.join(base, name)
            if name.endswith(".md") and os.path.isfile(md_flat):
                flat_checked += 1
                _compare_file(base, name, md_flat, checked, skipped, bad, flat_skipped, canon, skins, rl)
    if bad:
        tail = f"（共 {len(bad)} 处）" if len(bad) > 6 else ""
        return "fail", "落点与现渲不一致：" + "；".join(bad[:6]) + tail
    detail = (
        f"{opened} 份 OpenBot 落点（子目录 AGENTS.md，无指纹跳过 {opened_skipped} 份）＋ "
        f"{flat_checked} 份宿主平铺落点一致（无指纹跳过 {flat_skipped} 份），"
        + ("（含自发现项目落点）" if _auto_landing_dirs(root) else "")
    )
    return "ok", detail


def _compare_file(base: str, name: str, path: str, checked: int, skipped: int, bad: list,
                  skip_skipped: int, canon: dict, skins: dict, rl):
    """两类宿主形态共用同一段指纹比对：读文件 → 取指纹 → 五项比对 → 计数。

    ``skip_skipped`` 是本形态的无指纹跳过计数，回传调用方做分形态 detail 报数。
    """
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError as e:
        bad.append(f"{name}/{path} 读不出来：{e}")
        return
    m = KAI_ROLE_FP_RE.search(text)
    if not m:
        skip_skipped += 1
        return
    fields = dict(
        (kv.split("=", 1)[0].strip(), kv.split("=", 1)[1].strip())
        for kv in m.group(1).split()
        if "=" in kv
    )
    rid = fields.get("role_id")
    skin = fields.get("skin")
    c = canon.get(rid)
    if c is None:
        bad.append(f"{rid} 落点（{os.path.basename(path)}）：指纹里的 role_id={rid!r} 不在正本里")
        return
    sk = skins.get(skin)
    if sk is None:
        bad.append(f"{rid} 落点（{os.path.basename(path)}）：指纹里的 skin={skin!r} 不是已知皮肤")
        return
    entry = (sk.get("roles") or {}).get(rid)
    if entry is None:
        bad.append(f"{rid} 落点（{os.path.basename(path)}）：皮肤 {skin} 里没有角色 {rid}")
        return
    expected = {
        "canon_version": c["meta"].get("canon_version", ""),
        "canon_sha256": rl.sha256_normalized(c["raw"]),
        "skin_version": str(sk.get("skin_version", "")),
        "skin_sha256": rl.entry_sha256(entry),
    }
    checked += 1
    for key, want in expected.items():
        got = fields.get(key, "")
        if got != want:
            where = f"{name}/{os.path.basename(path)}"
            bad.append(
                f"{where}：{rid} 的 {key} 落点值 {got[:12]} ≠ 现渲值 {want[:12]}"
            )
    return checked


def chk_slot_binding(root: str, ms):
    """槽位绑定：slot_sources 里点名的机器面字段，必须还活着在该角色 canon 正本里。

    「绑定」光查得出「没写」不够——还要查得出「写的那个字段已经不存在了」。
    提取 slot_sources 里的 ASCII 标识符（字段名／枚举值），逐个在该角色的
    canon 正文与皮肤条目里找。找不到即红。
    """
    import json as _json
    import re as _re
    sp = os.path.join(root, "roles", "summary-slots.json")
    if not os.path.isfile(sp):
        return "skip", "没有 roles/summary-slots.json"
    try:
        data = _json.loads(open(sp, encoding="utf-8").read())
    except Exception as e:
        return "fail", f"summary-slots.json 读不出来：{e}"
    roles = data.get("roles") or {}
    if not roles:
        return "fail", "summary-slots.json 没有 roles"

    ident = _re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\[\])?")
    bad = []
    checked = 0
    for rid, entry in sorted(roles.items()):
        src = (entry or {}).get("slot_sources") or {}
        canon_p = os.path.join(root, "roles", "canon", f"{rid}.md")
        if not os.path.isfile(canon_p):
            bad.append(f"{rid}：缺 canon 正本 {roles/canon}/{rid}.md")
            continue
        with open(canon_p, encoding="utf-8") as fh:
            canon_text = fh.read()
        haystack = canon_text
        for k in ("done", "open", "ask"):
            blob = str(src.get(k) or "")
            for tok in ident.findall(blob):
                if len(tok) < 5:
                    continue
                checked += 1
                if tok not in haystack:
                    bad.append(f"{rid}.slot_sources.{k}：点名的「{tok}」在该角色 canon 正本里"
                               f"找不到（字段被删或改名了？）")
    if bad:
        return "fail", "槽位绑定失效： " + "；".join(bad[:6])
    return "ok", f"槽位绑定有效：{len(roles)} 个角色的 {checked} 个字段名都能在各自 canon 正本里找到"


def chk_role_canon(root: str, ms):
    """角色正本契约：八份正本 × 两套皮肤 × 六家宿主；换皮肤只换 identity/personality。"""
    from pathlib import Path as _P
    rl = _load_rolelib(root)
    if rl is None or not os.path.isdir(os.path.join(root, "roles")):
        return "skip", "没有 roles/ 或 scripts/rolelib.py（角色层未接入）"
    bad = rl.validate(_P(root))
    if bad:
        tail = f"（共 {len(bad)} 处）" if len(bad) > 6 else ""
        return "fail", "角色正本不合契约： " + "；".join(bad[:6]) + tail
    canon = rl.load_canon(_P(root))
    hosts = rl.load_hosts(_P(root))["hosts"]
    return "ok", (f"{len(canon)} 份正本 × {len(rl.SKINS)} 套皮肤 × {len(hosts)} 家宿主："
                  f"四块职责逐字共用，指纹可复算")


def chk_role_projection(root: str, ms):
    """投影分层（ADR-0036 D3）：主 AI 会话 prompt / 核心 2 agent 目录 / 专家 4 profiles。"""
    from pathlib import Path as _P
    rl = _load_rolelib(root)
    if rl is None or not os.path.isdir(os.path.join(root, "roles")):
        return "skip", "没有 roles/ 或 scripts/rolelib.py（角色层未接入）"
    bad = rl.projection_problems(_P(root))
    if bad:
        tail = f"（共 {len(bad)} 处）" if len(bad) > 6 else ""
        return "fail", "投影分层不合契约： " + "；".join(bad[:6]) + tail
    est = rl.discoverable_estimate(_P(root))
    if est["over"]:
        return "fail", (f"可发现预算超限：估算 {est['tokens_est']} token > {est['limit']}"
                        f"（字符数/4；先裁描述，不裁契约）")
    return "ok", (f"核心 2 → dest_dir（{'、'.join(rl.CORE_IDS)}）；"
                  f"专家 4 → profiles_dir（{'、'.join(rl.SPECIALIST_IDS)}）；"
                  f"主 AI 走会话 prompt 不进 agent 目录；"
                  f"可发现预算估算 {est['tokens_est']}/{est['limit']} token（估算）")


def chk_dispatch_preset(root: str, ms):
    """dispatch preset：框架默认逐份校验；未知 preset 由解析口报缺件。"""
    from pathlib import Path as _P
    rl = _load_rolelib(root)
    if rl is None:
        return "skip", "没有 scripts/rolelib.py（角色层未接入）"
    bad = rl.preset_problems(_P(root))
    if bad:
        tail = f"（共 {len(bad)} 处）" if len(bad) > 6 else ""
        return "fail", "dispatch preset 不合契约： " + "；".join(bad[:6]) + tail
    names = sorted(rl.preset_sources(_P(root)))
    if not names:
        return "skip", "没有 roles/presets（preset 未接入）"
    return "ok", f"{len(names)} 个框架 preset 合法：{'、'.join(names)}"


def _coordinator_diff_hits(node, in_coord: bool = False) -> list[str]:
    """在一个 JSON 子树里找「coordinator 产出的 diff／代码改动」的结构性证据。"""
    hits: list[str] = []
    if isinstance(node, dict):
        role = node.get("role_id") or node.get("created_by") or node.get("role")
        coord = in_coord or (isinstance(role, str) and role == "coordinator")
        if coord:
            for key in ("diff", "patch", "code_changes"):
                if node.get(key):
                    hits.append(key)
            changed = node.get("changed_files")
            if isinstance(changed, list) and changed:
                hits.append("changed_files")
            arts = node.get("artifacts")
            if isinstance(arts, list):
                for art in arts:
                    if not isinstance(art, dict):
                        continue
                    if str(art.get("type") or "") == "code":
                        hits.append("artifact type=code")
                    if str(art.get("format") or "").lower() in ("diff", "patch"):
                        hits.append(f"artifact format={art.get('format')}")
                    if str(art.get("uri") or "").lower().endswith((".diff", ".patch")):
                        hits.append("artifact uri=.diff/.patch")
        for value in node.values():
            hits.extend(_coordinator_diff_hits(value, coord))
    elif isinstance(node, list):
        for value in node:
            hits.extend(_coordinator_diff_hits(value, in_coord))
    return hits


def chk_role_boundary(root: str, ms):
    """角色边界对账（ADR-0036 D6）：coordinator 只调度；产物含 diff / 代码改动即红。"""
    from pathlib import Path as _P
    rl = _load_rolelib(root)
    if rl is None or not os.path.isdir(os.path.join(root, "roles")):
        return "skip", "没有 roles/ 或 scripts/rolelib.py（角色层未接入）"
    bad: list[str] = []
    coord = os.path.join(root, "roles", "canon", "coordinator.md")
    if not os.path.isfile(coord):
        bad.append("缺 roles/canon/coordinator.md")
    else:
        text = open(coord, encoding="utf-8").read()
        for phrase in ("小修补", "小调查", "自办硬门槛"):
            if phrase in text:
                bad.append(f"coordinator 正本仍写「{phrase}」：再小的修也派 worker，主 AI 只验收")
    gold = os.path.join(root, "core", "skills", "gold", "SKILL.md")
    if os.path.isfile(gold):
        text = open(gold, encoding="utf-8").read()
        for phrase in ("免票热修", "默认 0 个子代理"):
            if phrase in text:
                bad.append(f"gold 仍写「{phrase}」：热修例外已退役，施工一律派 worker")
    adr20 = os.path.join(root, "docs", "adr", "0020-ace-pilot-expedited-lane.md")
    if os.path.isfile(adr20):
        text = open(adr20, encoding="utf-8").read()
        if "ADR-0036" not in text:
            bad.append("ADR-0020 D5 未登记退役（应由 ADR-0036 D6 取代）")

    runs = os.path.join(root, ".coding", "runs")
    scanned = 0
    if os.path.isdir(runs):
        for base, dirs, files in os.walk(runs):
            dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git")]
            for fn in sorted(files):
                if not fn.lower().endswith(".json"):
                    continue
                p = os.path.join(base, fn)
                try:
                    data = json.loads(open(p, encoding="utf-8").read())
                except (OSError, ValueError):
                    continue
                scanned += 1
                rel = os.path.relpath(p, root).replace("\\", "/")
                for hit in _coordinator_diff_hits(data):
                    bad.append(f"{rel}：coordinator 产物含 {hit}（主 AI 不施工）")
                    if len(bad) >= 6:
                        break
    if bad:
        tail = f"（共 {len(bad)} 处）" if len(bad) > 6 else ""
        return "fail", "角色边界对账失败： " + "；".join(bad[:6]) + tail
    run_note = f"运行记录 {scanned} 份，无 coordinator 代码产物" if runs else "无 .coding/runs（运行面未接入）"
    return "ok", f"coordinator 只调度、gold 无热修例外、ADR-0020 D5 已退役；{run_note}"


# ── 21 frontmatter YAML 形状（skills / agents）：不引 PyYAML，只拦最常见的粘连 ──
YAML_RESERVED_START = ("@", "`")


def chk_host_neutral(root: str, ms):
    """宿主专有 token 不许进 skills/ loops/ agents/：那些细节归 adapters/<宿主>.md。
    需要保留的说明行写 `canon:allow-host`。"""
    hits, scanned = [], 0
    for d in HOST_NEUTRAL_DIRS:
        base = os.path.join(root, d)
        if not os.path.isdir(base):
            continue
        for b, dirs, files in os.walk(base):
            dirs[:] = [x for x in dirs if x not in ("__pycache__", ".pytest_cache", "commands")]
            for fn in sorted(files):
                if not fn.lower().endswith(TEXT_EXT):
                    continue
                p = os.path.join(b, fn)
                rel = os.path.relpath(p, root).replace("\\", "/")
                if rel.startswith(HOST_NEUTRAL_ALLOW):
                    continue
                try:
                    with open(p, encoding="utf-8") as f:
                        lines = f.read().splitlines()
                except (OSError, UnicodeDecodeError):
                    continue
                scanned += 1
                for i, line in enumerate(lines, 1):
                    if "canon:allow-host" in line:
                        continue
                    for rx, label in HOST_TOKENS:
                        if rx.search(line):
                            hits.append(f"{rel}:{i}:{label}")
    if hits:
        return "fail", ("宿主专有 token 进正本： " + "；".join(hits[:6])
                        + ("（共 %d 处）" % len(hits) if len(hits) > 6 else "")
                        + "。修法：宿主细节移入 adapters/<宿主>.md，本处留指针")
    return "ok", f"插件目录（commands/ 是宿主面，豁免）扫了 {scanned} 份文本文件，宿主专有 token 0 命中"


def _frontmatter_yaml_problems(text: str) -> list:
    """frontmatter 的 YAML 形状：未加引号的 `: `、`@`/反引号开头的值。
    只做最常见、能从 markdown 行直接判的拦截；复杂 YAML 解析仍不引依赖。"""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ["没有 frontmatter"]
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return ["frontmatter 没闭合"]
    bad = []
    for i, line in enumerate(lines[1:end], 2):
        m = re.match(r"^([A-Za-z_][A-Za-z0-9_-]*):\s*(.*)$", line)
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip()
        if not val or val.startswith(("'", '"')):
            continue
        if ": " in val:
            bad.append(f"{key} 的未加引号值含 ': '（第 {i} 行）——加引号或把下一键分行")
        if val.startswith(YAML_RESERVED_START):
            bad.append(f"{key} 的未加引号值以 {val[0]!r} 开头（第 {i} 行）——YAML 保留字符，需加引号")
    return bad


def chk_frontmatter_yaml(root: str, ms):
    """已登记 SKILL.md 的 frontmatter YAML 形状（agents/ 人格层已退役，不再扫）。"""
    targets = []
    data, err = registry(root, ms)
    if data is not None:
        for entry in data.get("skills") or []:
            if isinstance(entry, dict) and entry.get("path"):
                p = os.path.join(root, *str(entry["path"]).split("/"), "SKILL.md")
                if os.path.isfile(p):
                    targets.append(p)
    bad, scanned = [], 0
    for p in targets:
        try:
            with open(p, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        scanned += 1
        rel = os.path.relpath(p, root).replace("\\", "/")
        for problem in _frontmatter_yaml_problems(text):
            bad.append(f"{rel}：{problem}")
    if bad:
        return "fail", "；".join(bad[:6]) + (f"（共 {len(bad)} 处）" if len(bad) > 6 else "")
    return "ok", f"{scanned} 份 frontmatter YAML 形状合规（无未加引号的 ': ' / 保留字符开头）"


# ── 28 命令面覆盖：技能正文 ```bash 块里声明要跑的命令，必须在它自己的 allowed-tools 里 ──
CMD_FENCE_RE = re.compile(r"^```[ \t]*(?:bash|sh|shell|console)[ \t]*\n(.*?)^```", re.S | re.M)
CMD_LEAD_RE = re.compile(r"^\s*(?:[A-Za-z_][A-Za-z0-9_]*=\S+\s+)*([A-Za-z][A-Za-z0-9._-]{1,24})\b")
CMD_SKIP_WORDS = {"cd", "export", "set", "echo", "if", "then", "else", "elif", "for", "while",
                  "do", "done", "true", "false", "source", "exit", "test", "and", "or"}
CMD_PREFIX_WORDS = {"command", "sudo", "time", "env", "nohup", "npx"}


def _skill_allowed_tools(text: str) -> str:
    """取 SKILL.md frontmatter 里的 allowed-tools 值（折叠标量的续行也算，不限行数）。"""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    value, collecting = "", False
    for ln in lines[1:]:
        if ln.strip() == "---":
            break
        if collecting:
            if ln.startswith(("  ", "\t")):
                value += " " + ln.strip()
                continue
            break
        if ln.startswith("allowed-tools:"):
            value = ln.split(":", 1)[1].strip()
            collecting = True
    return value


def _bash_covers(allowed: str, biname: str) -> bool:
    """`Bash(<命令>:*)`、更细的 `Bash(<命令>:<子命令>:*)`、`Bash(*)` 与裸 `Bash` 都算覆盖。"""
    for tok in re.findall(r"Bash\(([^)]*)\)", allowed):
        head = tok.split(":")[0].strip().lower()
        if head == biname or head == "*":
            return True
    return re.search(r"(^|[\s,])Bash($|[\s,])", allowed) is not None


def _cmd_binaries(block: str) -> set:
    """一个 bash 块里每条命令的起始二进制名（小写归一）。
    先抹引号与 `$( )`／反引号里的文本（`--jq '{…}'` 的 `select(` 不是命令）、去行内注释、
    跳过 heredoc 正文；`&&`、`;`、带空格的管道分段；`sudo`/`time`/`env` 这类前缀词后移。"""
    found, heredoc = set(), None
    for raw in block.splitlines():
        line = raw.strip()
        if heredoc:
            if line == heredoc:
                heredoc = None
            continue
        if not line or line.startswith("#"):
            continue
        hd = re.search(r"<<-?\s*['\"]?([A-Za-z_]\w*)['\"]?", line)
        if hd:
            heredoc = hd.group(1)
        line = line.lstrip("$").strip()
        line = re.sub(r"'[^']*'", "''", line)
        line = re.sub(r'"[^"]*"', '""', line)
        line = re.sub(r"\$\([^)]*\)", "()", line)
        line = re.sub(r"`[^`]*`", "()", line)
        line = re.sub(r"\s+#\s.*$", "", line)
        for seg in re.split(r"&&|;|\s\|\s", line):
            seg = seg.strip()
            while True:
                m = CMD_LEAD_RE.match(seg)
                if not m:
                    break
                word = m.group(1).lower()
                if word in CMD_PREFIX_WORDS:
                    seg = seg[m.end():].strip()
                    continue
                if word not in CMD_SKIP_WORDS:
                    found.add(word)
                break
    return found


def chk_command_surface(root: str, ms=None):
    """技能自己声明要跑的命令，工具面没登记 ⇒ 到会硬拦白名单的宿主上就是一步步弹审批、停下来问人。
    `Bash(*)`、`Bash(<命令>:*)`、`Bash(<命令>:<子>:*)` 与裸 `Bash` 都算覆盖；
    不认为该命令由本技能跑的，把它移出 ```bash 块。"""
    data, err = registry(root, ms)
    if data is None:
        return "skip", f"技能清单不可用（01 已报）：{err}"
    bad, scanned, cmds = [], 0, 0
    for entry in sorted((e for e in data.get("skills") or [] if isinstance(e, dict)),
                        key=lambda e: str(e.get("name"))):
        name = str(entry.get("name") or "?")
        md = os.path.join(root, *str(entry.get("path") or "").split("/"), "SKILL.md")
        if not os.path.isfile(md):
            continue
        try:
            with open(md, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError) as exc:
            bad.append(f"{name}：读不出来 {exc!r}")
            continue
        scanned += 1
        at = _skill_allowed_tools(text)
        fences = CMD_FENCE_RE.findall(text)
        if fences and not at:
            bad.append(f"{name}：有 ```bash 块却没登记 allowed-tools")
        for block in fences:
            for biname in sorted(_cmd_binaries(block)):
                cmds += 1
                if _bash_covers(at, biname):
                    continue
                bad.append(f"{name} 缺 Bash({biname}:*)")
    if bad:
        uniq = sorted(set(bad))
        return "fail", (f"{len(bad)} 条声明要跑的命令不在该技能 allowed-tools 里：" + "；".join(uniq[:8])
                        + (f"（共 {len(uniq)} 处）" if len(uniq) > 8 else "")
                        + "。修法：按上面点名的 Bash(<命令>:*) 补进那个技能的 allowed-tools；"
                          "不该它跑的移出 ```bash 块")
    return "ok", (f"command-surface 扫了 {scanned} 份 SKILL.md 的 ```bash 块，"
                  f"{cmds} 条命令全部在各自 allowed-tools 内（无 bash 块的技能不计）")


BUDGETS = (  # 层 → (glob 列表, 上限字节)。与项目仓治理体量的上限同尺，项目可更严、不可更松
    ("AGENTS.md", ("AGENTS.md",), 12 * 1024),
    ("适配说明", ("adapters/*.md",), 16 * 1024),
    ("安装面 SKILL.md", ("*/skills/*/SKILL.md", "skills/*/SKILL.md"), 40 * 1024),
    ("技能内其它 md", ("*/skills/**/*.md", "skills/**/*.md"), 64 * 1024),
)


def chk_payload_budget(root: str, ms=None):
    """反膨胀的尺：按层卡字节，绿也打印每层最大件与余量（半盲的 ✅ 不算尺）。"""
    import glob as _glob

    lines, over, total = [], [], 0
    for label, patterns, cap in BUDGETS:
        files = []
        for pat in patterns:
            files.extend(_glob.glob(os.path.join(root, pat), recursive=True))
        files = [f for f in files if "__pycache__" not in f.split(os.sep)]
        if label == "技能内其它 md":
            files = [f for f in files if os.path.basename(f) != "SKILL.md"]
        if not files:
            continue
        sizes = {f: os.path.getsize(f) for f in files}
        total += sum(sizes.values())
        top = max(sizes, key=sizes.get)
        size = sizes[top]
        rel = os.path.relpath(top, root).replace(os.sep, "/")
        lines.append(f"{label} ≤{cap // 1024}KB：最大 {rel} {size / 1024:.1f}KB（{size * 100 // cap}%）")
        if size > cap:
            over.append(f"{rel} {size / 1024:.1f}KB > {cap // 1024}KB")
    if not lines:
        return "fail", "五层一层都没量到——量具覆盖为空＝这把尺是瞎的"
    if over:
        return "fail", "；".join(over[:4]) + f"（共 {len(over)} 层超限；量了 {len(lines)} 层 / 合计 {total / 1024:.0f}KB）"
    return "ok", "；".join(lines) + f"（合计 {total / 1024:.0f}KB）"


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


# ── 指针可解析性（2026-10-28 体检新增）：正文引用的仓内路径必须真实存在 ──────────
POINTER_PATH_RE = re.compile(
    r"^[A-Za-z0-9._][A-Za-z0-9._-]*(?:/[A-Za-z0-9._-]+)*\.(?:md|py|json|ya?ml|txt|ps1|vbs|sh|bat|cmd|cfg|ini)$")
PY_SCRIPT_RE = re.compile(r"\bpython3?\s+((?:[A-Za-z0-9._-]+/)*[A-Za-z0-9._-]+\.py)")
PS1_SCRIPT_RE = re.compile(r"-File\s+((?:[A-Za-z0-9._-]+/)*[A-Za-z0-9._-]+\.ps1)")
FENCE_RE = re.compile(r"```[^\n]*\n(.*?)```", re.S)
BACKTICK_RE = re.compile(r"`([^`\n]+)`")
# 条件提及（路径在本仓不存在是正当的）：宿主侧落点、项目仓脚本、已知缺件
POINTER_ALLOW = {
    "loops/loop-protocol.md",       # 协议正本头部：项目仓旧镜像位（条件提及）
    ".ai/kai-mode.project.json",    # 项目侧配置实例，不进本仓
    "set-kai-mode/scripts/issue-guard.py",  # adapters 按「宿主技能目录」相对引用，装机后存在
    # 宿主侧落点：adapters 描述的是装到宿主机器上的文件，本仓没有
    ".claude/settings.json",
    ".claude/agents/Explore.md",   # 子代理模板：装到项目 agent 目录后才存在
    ".claude/agents/Plan.md",
    ".claude/agents/general-purpose.md",
    ".qoder-plugin/plugin.json",
    ".qoder/scheduled_tasks.json",
    # 项目仓脚本：技能正文明写「脚本在项目仓」，框架仓不提供
    "scripts/env-doctor.py",
    "scripts/framework-gate.py",
    "scripts/ready.py",
    "scripts/main-tree-residue-census.py",
    # 已知缺件（体检 H3）：量具只住项目仓，协议已降级为「约定（无门）」
    "scripts/inflight-budget.py",
}


def chk_pointer_targets(root, ms):
    """?? 正文（md）里的仓内路径指针必须可解析——反引号路径与 bash 块里的脚本路径都要真实存在。
    broken-link 只查 markdown 链接与 sources；反引号与代码块里的死命令（体检 H3/H8/H12 类）此前全放行。
    三级解析：仓根 → 所在文件目录 → 上一级目录（references/ 内引用技能目录件）。
    含 <占位>/~/*/http 的 token 与 docs/adr、docs/design、handoff（历史与前瞻）豁免。"""
    canon_path = os.path.join(root, CANON_REL)
    if not os.path.isfile(canon_path):
        return "skip", "缺 canon.json（扫描面无从派生）"
    try:
        with open(canon_path, encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        return "skip", "canon.json 读不出来"
    exempt = tuple(cfg.get("exempt") or ()) + ("docs/design",)
    files = []
    for rel in cfg.get("scan_roots") or []:
        p = os.path.join(root, rel)
        if os.path.isfile(p):
            files.append(p)
        elif os.path.isdir(p):
            for dirpath, dirs, names in os.walk(p):
                dirs[:] = [x for x in dirs if x not in ("__pycache__", ".pytest_cache")]
                files.extend(os.path.join(dirpath, fn) for fn in names if fn.endswith(".md"))
    missing, scanned = [], 0
    for fp in files:
        relf = os.path.relpath(fp, root).replace("\\", "/")
        if any(relf == e or relf.startswith(e.rstrip("/") + "/") for e in exempt):
            continue
        try:
            with open(fp, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):
            continue
        scanned += 1
        # `.coding/` 是运行期目录（gitignore，永不进仓）：指向它的指针不可能是仓内文件，
        # 指过去是「让读的人去自己的仓里找」，不是死链。
        tokens = {m.group(1).strip() for m in BACKTICK_RE.finditer(text)
                  if not m.group(1).strip().startswith(".coding/")}
        for fb in FENCE_RE.finditer(text):
            for line in fb.group(1).splitlines():
                for rx in (PY_SCRIPT_RE, PS1_SCRIPT_RE):
                    tokens.update(m.group(1) for m in rx.finditer(line))
        base_dir = os.path.dirname(fp)
        bases = (root, base_dir, os.path.dirname(base_dir))
        for tok in sorted(tokens):
            if (tok in POINTER_ALLOW or tok.startswith("paths.")  # 配置键（paths.state_dir/…），不是仓内文件
                    or "/" not in tok or any(c in tok for c in "<>*~${(")):
                continue
            if not POINTER_PATH_RE.match(tok):
                continue
            if any(os.path.isfile(os.path.join(b, *tok.split("/"))) for b in bases):
                continue
            missing.append(f"{relf} → {tok}")
    if missing:
        uniq = sorted(set(missing))
        return "fail", "指针断了：" + "；".join(uniq[:6]) + (f"（共 {len(uniq)} 处）" if len(uniq) > 6 else "")
    if scanned == 0:
        return "skip", "扫描面为空"
    return "ok", f"{scanned} 份正文的仓内路径指针都可解析"


CHECKS = (
    ("registry-file", "市场清单/注册表", chk_registry_file),
    ("registry-fields", "注册表字段", chk_registry_fields),
    ("plugin-manifest", "插件清单与版本锁", chk_plugin_manifest),
    ("skill-frontmatter", "frontmatter 与 name 三处一致", chk_frontmatter),
    ("frontmatter-yaml", "frontmatter YAML 形状", chk_frontmatter_yaml),
    ("skill-bindings", "方法技能归属绑定（owner/allowed 角色）", chk_skill_bindings),
    ("unregistered-skill", "盘上技能都登记了", chk_unregistered),
    ("missing-skill-path", "注册条目路径都在", chk_missing_path),
    ("machine-path", "没有机器绝对路径", chk_machine_path),
    ("broken-link", "SKILL.md 相对链接都在", chk_broken_link),
    ("pointer-targets", "正文指针指向的仓内文件都在", chk_pointer_targets),
    ("tracked-cache", "git 跟踪文件无缓存/运行数据/开发流水", chk_tracked_cache),
    ("gitattributes-bat", ".gitattributes 钉住 .bat 行尾", chk_gitattributes),
    ("install-set-match", "装机集合与注册表一致", chk_install_set),
    ("version-in-readme", "VERSION 与 README 口径一致", chk_version_readme),
    ("skill-tests", "各技能 pytest 全绿", chk_skill_tests),
    ("install-sync", "装机同步（库副本与来源）", chk_install_sync),
    ("install-profiles", "安装档位清单（core/full）", chk_install_profiles),
    ("install-receipt", "安装回执（档位/技能/哈希）", chk_install_receipt),
    ("package-layout", "三层打包边界（开发件/安装件/骨架）", chk_package_layout),
    ("config-instance", "配置实例零虚构值（实跑 init-project）", chk_config_instance),
    ("payload-refs", "安装面零开发史引用", chk_payload_refs),
    ("decoupling-gate", "解耦门（项目硬路径零残留）", chk_decoupling),
    ("host-neutral", "宿主专有 token 不进正本", chk_host_neutral),
    ("role-canon", "角色正本契约（七角色 × 双皮 × 六宿主）", chk_role_canon),
    ("role-projection", "角色投影分层（会话/agent/profile + 15k 预算）", chk_role_projection),
    ("dispatch-preset", "dispatch preset 合法（schema/角色/lead/review）", chk_dispatch_preset),
    ("role-boundary", "角色边界对账（coordinator 只调度，产物无 diff）", chk_role_boundary),
    ("role-registry", "registry 与正本一致（profession/role v1）", chk_role_registry),
    ("landing-compare", "落点对照（agent 指纹与现渲一致）", chk_landing_compare),
    ("persona-layer", "人格层契约（原初内核只读 / ego 只放引用 / 记忆走 shaman）", chk_persona),
    ("spec-shared", "共享契约一个家（canon 零抄写 / 四块共享块齐全有序）", chk_spec_shared),
    ("output-contract", "输出契约门禁（唯一家／指纹／副本／安装一致／路由）", chk_output_contract),
    ("depth-publish", "深度层投影（安装面资源与 persona 正本逐字一致）", chk_depth_publish),
    ("summary-derived", "派生体例（gold／eval-cases 的总结措辞跟唯一家一致）", chk_summary_derived),
    ("slot-binding", "槽位绑定（点名的机器面字段还活着）", chk_slot_binding),
    ("emoji-derived", "表情派生（正本里的表情来自皮肤 summary_emoji）", chk_emoji_derivation),
    ("handoff-slots", "交接文档分类（槽位/命名/归位）", chk_handoff),
    ("skill-spec", "技能格式对齐 Agent Skills 1.2", chk_skill_spec),
    ("command-surface", "技能声明的命令在自己工具面里", chk_command_surface),
    ("canon-dup", "判据一个家（退役词/平行正本）", chk_canon),
    ("payload-budget", "安装面字节预算（分层反膨胀）", chk_payload_budget),
)


def run_checks(root: str, with_tests: bool = False) -> list:
    ms = load_magpie_sync()
    results = []
    for cid, _title, fn in CHECKS:
        if cid == "skill-tests" and not with_tests:
            results.append({"id": cid, "status": "skip", "detail": "未加 --with-tests，跳过"})
            continue
        try:
            status, detail = fn(root, ms)
        except PermissionError as exc:  # 权限/安全层拦读：记跳过，不记红（红要能修）
            status, detail = "skip", f"读不到被拦的文件，本项跳过：{(exc.filename or exc)!r}"
        except Exception as exc:  # 校验器自身出错 ⇒ 记红，不吞
            status, detail = "fail", f"检查器异常：{exc!r}"
        results.append({"id": cid, "status": status, "detail": detail})
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description="kai-mode 框架仓 doctor")
    ap.add_argument("--root", default=None, help="仓根（默认＝脚本上溯一级）")
    ap.add_argument("--with-tests", action="store_true", help="追加跑各技能自己的 pytest")
    ap.add_argument("--json", action="store_true", help="机器可读输出")
    ap.add_argument("--list-retired", action="store_true",
                    help="只跑口径尺并逐条打印全部命中（file:line 类别 词）；不跑其它门")
    a = ap.parse_args()
    root = os.path.abspath(a.root) if a.root else OWN_ROOT
    if a.list_retired:
        hits, scanned, err = canon_scan(root)
        if err:
            print(err)
            return 1
        print(f"口径尺 —— 根 {root}｜扫了 {scanned} 个文件｜命中 {len(hits)} 处")
        for relf, i, kind, term in hits:
            print(f"{relf}:{i}\t{kind}\t{term}")
        return 1 if hits else 0
    results = run_checks(root, a.with_tests)
    reds = [r for r in results if r["status"] == "fail"]
    ok = not reds
    if a.json:
        print(json.dumps({"ok": ok, "checks": results}, ensure_ascii=False, indent=2))
    else:
        titles = {cid: title for cid, title, _ in CHECKS}
        print(f"kai-mode doctor —— 根 {root}")
        for r in results:
            label = {"ok": "绿", "fail": "红", "skip": "跳过"}[r["status"]]
            print(f"[{label}] {r['id']:<19} {titles.get(r['id'], '')}：{r['detail']}")
        n_ok = sum(1 for r in results if r["status"] == "ok")
        n_skip = sum(1 for r in results if r["status"] == "skip")
        print(f"总结：{len(results)} 项 ｜ 绿 {n_ok} ｜ 红 {len(reds)} ｜ 跳过 {n_skip} ｜ "
              f"结论：{'绿' if ok else '红'}（rc={0 if ok else 1}）")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
