#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""生成使用手册的技能数据
========================
用法：
    python scripts/manual-gen.py

做三件事：
  1. 从 marketplace.json 取插件顺序，从各插件 skills/*/SKILL.md 取技能名、版本、描述；
  2. 从各插件 commands/*.md 反查技能对应的斜杠命令；
  3. 读 manual/skills-plain.json 的人话覆盖，写出 manual/assets/skills-data.js。

输出只有数据，页面壳与侧栏在 manual/ 下手写；不联网、不装依赖。
技能数与 plugins.lock.json 不一致时返回 1，提醒先修清单。
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "registry.json"
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
LOCK = ROOT / "manifests" / "plugins.lock.json"
PLAIN = ROOT / "manual" / "skills-plain.json"
OUT = ROOT / "manual" / "assets" / "skills-data.js"

# 没有 commands/ 的插件里，这些技能本身就是口令
SELF_COMMAND_SKILLS = {
    "gold",
    "卓尔游侠", "符文法师", "矮人工匠", "德鲁伊", "游学者", "圣骑士",
    "producer", "lead-writer", "lead-artist", "director",
    "design-critique", "design-handoff", "prototype-demo", "alt-text", "accessibility-audit", "security-review-desk",
    "final-review", "marketing",
}

GROUP_BY_PLUGIN = {
    "core": "入口与装机",
    "engine": "执行内核",
    "studio": "武器集",
    "board": "任务看板",
    "intake": "想法与收料",
    "ops": "运维与事故",
}


def read_text(path: Path) -> str:
    # utf-8-sig：容错带 BOM 的文件（Windows 编辑器容易写入 BOM）
    return path.read_text(encoding="utf-8-sig")


def parse_frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"^---\s*\n(.*?)\n---\s*(?:\n|$)", text, re.S)
    if not match:
        return {}
    data: dict[str, str] = {}
    key = None
    buffer: list[str] = []
    for line in match.group(1).splitlines():
        top = re.match(r"^([A-Za-z_][\w-]*):(.*)$", line)
        if top:
            if key is not None:
                data[key] = "\n".join(buffer).strip()
            key = top.group(1)
            buffer = [top.group(2).strip()]
        elif key is not None:
            buffer.append(line)
    if key is not None:
        data[key] = "\n".join(buffer).strip()
    return data


def clean_text(value: str) -> str:
    value = (value or "").strip()
    value = re.sub(r"^[>|]\s*", "", value)
    value = value.replace("**", "").replace("`", "")
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def first_sentence(value: str, limit: int = 110) -> str:
    value = clean_text(value)
    if not value:
        return ""
    parts = re.split(r"(?<=[。！？；])", value)
    sentence = parts[0].strip()
    if len(sentence) > limit:
        sentence = sentence[:limit].rstrip("，,、；; ") + "…"
    return sentence


def extract_trigger(description: str) -> str:
    match = re.search(r"触发[：:]\s*(.+)", description)
    if not match:
        return ""
    trigger = re.split(r"[。]", match.group(1))[0]
    trigger = clean_text(trigger)
    if len(trigger) > 90:
        trigger = trigger[:90].rstrip("，,、；; ") + "…"
    return trigger


def command_map(plugin_dir: Path) -> dict[str, str]:
    mapping: dict[str, str] = {}
    commands_dir = plugin_dir / "commands"
    if not commands_dir.is_dir():
        return mapping
    for command_file in sorted(commands_dir.glob("*.md")):
        text = read_text(command_file)
        match = re.search(r"skills/([A-Za-z0-9_-]+)/SKILL\.md", text)
        if match:
            mapping.setdefault(match.group(1), "/" + command_file.stem)
    return mapping


def sync_facts(rows, plugins):
    """把手册页里写死的技能数／插件数按正本重写（一处正本，页面只认生成值）。

    只动四处口径：`N 份技能`、`N 个技能`、`N 个插件`、`合计 N 份插件技能（分项）`。
    返回被改写的页面名，便于调用方打印。
    """
    total_skills = len(rows)
    total_plugins = len(plugins)
    per_plugin: dict[str, int] = {}
    for row in rows:
        per_plugin[row["pluginId"]] = per_plugin.get(row["pluginId"], 0) + 1
    breakdown = " + ".join(
        f"<code>{p['name']}</code> {per_plugin[p['name']]}"
        for p in plugins
        if per_plugin.get(p["name"])
    )

    changed = []
    for page in sorted((ROOT / "manual").rglob("*.html")):
        if "assets" in page.relative_to(ROOT / "manual").parts:
            continue  # assets/ 是历史架构图与说明，叙述里的旧数字是史实，不参与同步
        text = read_text(page)
        new = re.sub(r"(?<!\d)\d+ 份技能", f"{total_skills} 份技能", text)
        new = re.sub(r"(?<![\d/] )(?<!\d)\d+ 个技能", f"{total_skills} 个技能", new)
        new = re.sub(r"(?<!\d)\d+ 个插件", f"{total_plugins} 个插件", new)
        new = re.sub(
            r"合计 \d+ 份插件技能（[^）]*）",
            f"合计 {total_skills} 份插件技能（{breakdown}）",
            new,
        )
        if new != text:
            page.write_text(new, encoding="utf-8")
            changed.append(page.name)
    return changed


def main() -> int:
    registry = json.loads(read_text(REGISTRY)) if REGISTRY.exists() else {}
    plugins = registry.get("plugins") or json.loads(read_text(MARKETPLACE))["plugins"]
    lock = json.loads(read_text(LOCK))
    plain = json.loads(read_text(PLAIN)) if PLAIN.exists() else {}

    rows = []
    missing_plain = []

    for plugin in plugins:
        plugin_dir = ROOT / plugin["source"].lstrip("./")
        commands = command_map(plugin_dir)
        # 2026-12-15 迁移后技能正本统一在顶层 skills/<名>/，按 registry.json
        # 的 skills[].plugin / path 归属分组；插件目录不再带 skills/。
        plugin_skills = [s for s in registry.get("skills", []) if s.get("plugin") == plugin["name"]]
        for entry in sorted(plugin_skills, key=lambda s: s.get("name", "")):
            skill_file = ROOT / entry["path"] / "SKILL.md"
            if not skill_file.is_file():
                continue
            skill_dir = skill_file.parent
            front = parse_frontmatter(read_text(skill_file))
            skill = clean_text(front.get("name", "")) or skill_dir.name
            version = clean_text(front.get("version", ""))
            description = front.get("description", "")

            override = plain.get(skill)
            if isinstance(override, str):
                override = {"oneLine": override}
            if not isinstance(override, dict):
                override = {}
                missing_plain.append(skill)

            one_line = override.get("oneLine") or first_sentence(description)
            trigger = override.get("trigger") or extract_trigger(description)

            command = commands.get(skill, "")
            if not command and skill in SELF_COMMAND_SKILLS:
                command = "/" + skill
            if not command and skill == "harness-audit":
                command = "手动技能"
            if not trigger:
                if skill == "fleet":
                    trigger = "由鲨鱼妹触发 /warp 或 /rush"
                elif skill == "studio":
                    trigger = "随六个创作口令自动带入"
                elif skill == "principles":
                    trigger = "自动带入"
                else:
                    trigger = "—"

            rows.append(
                {
                    # 分组名以 marketplace 的 displayName 为正本（一个语义一个家）；
                    # GROUP_BY_PLUGIN 只在老 marketplace 没写 displayName 时兜底。
                    "group": plugin.get("displayName") or GROUP_BY_PLUGIN.get(plugin["name"], "支持能力"),
                    "plugin": plugin.get("displayName", plugin["name"]),
                    "pluginId": plugin["name"],
                    "skill": skill,
                    "oneLine": one_line,
                    "trigger": trigger,
                    "command": command,
                    "version": version,
                }
            )

    expected = sum(len(item["skills"]) for item in lock["plugins"].values())
    if len(rows) != expected:
        print(
            f"技能数不一致：生成 {len(rows)} 条，锁文件 {expected} 条；"
            "先跑 python scripts/plugin-check.py --bump 或修清单。",
            file=sys.stderr,
        )
        return 1

    OUT.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(rows, ensure_ascii=False, indent=2)
    OUT.write_text(
        "/* 自动生成：python scripts/manual-gen.py；不要手改。 */\n"
        "window.KAI_SKILLS = " + payload + ";\n",
        encoding="utf-8",
    )

    touched = sync_facts(rows, plugins)
    if touched:
        print("按正本重写手册口径的页面：" + "、".join(touched))

    if missing_plain:
        print("没有手写人话、暂用 description 首句的技能：")
        for name in missing_plain:
            print("  -", name)
    print(
        f"写入 {OUT.relative_to(ROOT)}：{len(rows)} 个技能"
        f"（插件 {len(plugins)} 个）。"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
