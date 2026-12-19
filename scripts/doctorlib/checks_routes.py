#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""路由完整性（设计 §四 L5）：gold 路由表与 playbook 引用、孤儿、撞词、workflow 点名。

四条判据：
① gold SKILL.md（含出口②直接条目）与每本 playbook 引用的技能／剧本路径都存在；
② playbooks 目录每份 md 不孤儿——被 gold 索引（主剧本），或被任一主剧本引用（附带件）；
③ 自动档技能（无 disable-model-invocation: true）触发词／命令不重复：词条来自技能名、
   metadata.alias、description 触发句里的引号词、斜杠命令与「触发：a、b」未加引号清单；
④ workflows/*.md 点名的技能／剧本路径都存在。
路径占位形如 skills/<名>/SKILL.md 不算引用（正则字符集天然排除尖括号段）。
"""

from __future__ import annotations

from .common import *  # noqa: F401,F403

# R5：应用层技能住 apps/skills/，路径引用写作 apps/skills/<名>/...；
# 可选 apps/ 前缀让 _SKILL_PATH_RE 一次吃全，避免截出半截 skills/<名>/... 误判断链。
_SKILL_PATH_RE = re.compile(r"(?<![A-Za-z0-9._-])(?:apps/)?skills/[A-Za-z0-9._/-]+\.(?:md|py)")
_PLAYBOOK_REF_RE = re.compile(r"(?:skills/gold/)?playbooks/([A-Za-z0-9._-]+\.md)")
_REL_REF_RE = re.compile(r"(?:\.\./)+[A-Za-z0-9._/-]+\.(?:md|py)")
_REFERENCES_REF_RE = re.compile(r"(?<![A-Za-z0-9._/-])references/[A-Za-z0-9._/-]+\.md")
_SLASH_CMD_RE = re.compile(
    r"(?<![A-Za-z0-9_一-鿿])(?:/[A-Za-z][A-Za-z0-9_-]*|/[一-鿿]+)")
_TRIGGER_MARKERS = ("触发", "Use when", "use when", "user says", "User says")
_QUOTED_RES = (
    re.compile(r"「([^」]+)」"),
    re.compile(r"“([^”]+)”"),
    re.compile(r'"([^"]+)"'),
    re.compile(r"`([^`]+)`"),
)


def _fm_lines(text: str) -> list:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return []
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines[1:i]
    return lines[1:]


def _description(lines: list) -> str:
    out, collecting = [], False
    for line in lines:
        if line.startswith("description:"):
            value = line.split(":", 1)[1].strip()
            if value in (">", ">-", "|", ""):
                collecting = True
            else:
                out.append(value.strip('"').replace('\\"', '"'))
            continue
        if collecting:
            if line.startswith(("  ", "\t")):
                out.append(line.strip())
            else:
                collecting = False
    return " ".join(out).replace('\\"', '"')


def _alias(lines: list) -> str:
    for line in lines:
        m = re.match(r"\s+alias:\s*(\S+)", line)
        if m:
            return m.group(1).strip("\"'")
    return ""


def _norm_token(token: str) -> str:
    token = token.strip().rstrip("\\").lstrip("/")
    token = re.sub(r"\s*<[^>]*>\s*$", "", token).strip()
    token = re.sub(r"[（(].*$", "", token).strip()
    token = token.strip("。！？；：、，. \t")
    return token.lower()


def _trigger_tokens(name: str, desc: str, alias: str) -> set:
    """一件自动档技能声明的触发词条（归一后）：名＋别名＋触发句里的各种写法。"""
    tokens = {name.lower()}
    if alias:
        tokens.add(_norm_token(alias))
    for segment in re.split(r"(?<=。)", desc):
        if not any(marker in segment for marker in _TRIGGER_MARKERS):
            continue
        for rx in _QUOTED_RES:
            for hit in rx.findall(segment):
                token = _norm_token(hit)
                if token:
                    tokens.add(token)
        for hit in _SLASH_CMD_RE.findall(segment):
            token = _norm_token(hit)
            if token:
                tokens.add(token)
        m = re.search(r"触发[^：:。]*[：:]", segment)
        if not m:
            continue
        rest = segment[m.end():].strip().rstrip("。")
        for idx, chunk in enumerate(rest.split("；")):
            chunk = re.sub(r"^（[^）]*）\s*", "", chunk.strip())
            pieces = re.split(r"[、，]", chunk)
            # 「触发：…；<一整句说明>」的后续说明句不是词条清单（无顿号、成句），跳过。
            if idx > 0 and len(pieces) == 1 and len(pieces[0].strip()) > 12:
                continue
            for piece in pieces:
                piece = piece.strip()
                if not piece:
                    continue
                if any(c in piece for c in "「」“”\"`"):
                    if piece.startswith("/"):
                        tokens.add(_norm_token(piece))
                    continue
                if "/" in piece:  # 「GitHub/飞书/Notion」这类罗列不是命令
                    continue
                token = _norm_token(piece)
                if 2 <= len(token) <= 30:
                    tokens.add(token)
    tokens.discard("")
    return tokens


def _path_refs(text: str, base_dir: str, root: str) -> list:
    """文本里仓内路径引用 → (引用原文, 相对仓根路径)；playbooks/ 恒指 gold 的剧本目录。"""
    refs, seen = [], set()

    def add(raw, rel):
        rel = os.path.normpath(rel).replace("\\", "/")
        if rel.startswith("../") or rel == "..":
            rel = "(越出仓根)" + rel
        key = (raw, rel)
        if key not in seen:
            seen.add(key)
            refs.append((raw, rel))

    for hit in _SKILL_PATH_RE.findall(text):
        add(hit, hit)
    for hit in _PLAYBOOK_REF_RE.findall(text):
        add("playbooks/" + hit, "skills/gold/playbooks/" + hit)
    for hit in _REL_REF_RE.findall(text):
        resolved = os.path.normpath(os.path.join(base_dir, hit))
        rel = os.path.relpath(resolved, root).replace("\\", "/")
        if rel.startswith("../") or rel == "..":
            rel = "(越出仓根)" + rel
        add(hit, rel)
    for hit in _REFERENCES_REF_RE.findall(text):
        resolved = os.path.normpath(os.path.join(base_dir, hit))
        rel = os.path.relpath(resolved, root).replace("\\", "/")
        if rel.startswith("../") or rel == "..":
            rel = "(越出仓根)" + rel
        add(hit, rel)
    return refs


def chk_route_integrity(root, ms):
    """路由完整性门禁（L5）：断链、孤儿、撞词、工作流点名四查，任一红即整体红。"""
    gold_dir = os.path.join(root, "skills", "gold")
    gold_md = os.path.join(gold_dir, "SKILL.md")
    if not os.path.isfile(gold_md):
        return "skip", "没有 skills/gold/SKILL.md（路由层未接入）"
    problems = []

    def _read(path):
        with open(path, encoding="utf-8") as f:
            return f.read()

    gold_text = _read(gold_md)
    playbooks_dir = os.path.join(gold_dir, "playbooks")
    playbook_files = []
    if os.path.isdir(playbooks_dir):
        playbook_files = sorted(
            f for f in os.listdir(playbooks_dir) if f.endswith(".md"))
    playbook_texts = {}
    for fn in playbook_files:
        playbook_texts[fn] = _read(os.path.join(playbooks_dir, fn))

    # ① gold 与每本 playbook 的路径引用都存在
    checked_refs = 0
    scopes = [("skills/gold/SKILL.md", gold_text, gold_dir)]
    scopes += [
        (f"skills/gold/playbooks/{fn}", playbook_texts[fn], playbooks_dir)
        for fn in playbook_files
    ]
    for rel_owner, text, base_dir in scopes:
        for raw, rel in _path_refs(text, base_dir, root):
            checked_refs += 1
            if not os.path.exists(os.path.join(root, *rel.split("/"))):
                problems.append(f"{rel_owner}：引用不存在 {raw}（解析为 {rel}）")

    # ② 无孤儿：主剧本＝被 gold 索引的；其余须被任一主剧本以文件名/路径引用。
    indexed = set(_PLAYBOOK_REF_RE.findall(gold_text))
    referenced = set()
    for fn in playbook_files:
        if fn not in indexed:
            continue
        text = playbook_texts[fn]
        for other in playbook_files:
            if other != fn and other in text:
                referenced.add(other)
    orphans = [fn for fn in playbook_files if fn not in indexed and fn not in referenced]
    for fn in orphans:
        problems.append(
            f"playbooks/{fn}：孤儿剧本（未被 gold 索引，也未被任一主剧本引用）")

    # ③ 自动档撞词：同义词条被两件自动档技能声明即红（显式档不计，它不靠模型自判触发）。
    # R5：应用层技能（apps/skills/）同样是自动发现档面，撞词采集一并扫——
    # 搬走后若只扫本体 skills/，应用层 12 件的触发词就脱离门禁（静默放宽）。
    token_owner = {}
    collisions, auto_count = [], 0
    for skills_dir in (os.path.join(root, "skills"), os.path.join(root, "apps", "skills")):
        if not os.path.isdir(skills_dir):
            continue
        for name in sorted(os.listdir(skills_dir)):
            md = os.path.join(skills_dir, name, "SKILL.md")
            if name.startswith(".") or not os.path.isfile(md):
                continue
            lines = _fm_lines(_read(md))
            if any(re.search(r"disable-model-invocation:\s*true", ln) for ln in lines):
                continue
            auto_count += 1
            for token in _trigger_tokens(name, _description(lines), _alias(lines)):
                if token in token_owner and token_owner[token] != name:
                    collisions.append(
                        f"触发词「{token}」撞词：{token_owner[token]} 与 {name}")
                else:
                    token_owner.setdefault(token, name)
    problems.extend(collisions)

    # ④ workflow 点名的技能／剧本路径都存在。
    wf_refs = 0
    workflows_dir = os.path.join(root, "workflows")
    if os.path.isdir(workflows_dir):
        for fn in sorted(f for f in os.listdir(workflows_dir) if f.endswith(".md")):
            text = _read(os.path.join(workflows_dir, fn))
            for raw, rel in _path_refs(text, workflows_dir, root):
                if not (rel.startswith("skills/") or rel.startswith("apps/skills/")):
                    continue
                wf_refs += 1
                if not os.path.exists(os.path.join(root, *rel.split("/"))):
                    problems.append(f"workflows/{fn}：点名不存在 {raw}")

    if problems:
        head = "；".join(problems[:8])
        more = f"（共 {len(problems)} 处）" if len(problems) > 8 else ""
        return "fail", ("route-integrity 红：" + head + more
                        + "。修法：断链改指现存路径或补文件；孤儿剧本加入 gold 索引或由主剧本引用；"
                          "撞词把一侧改成唯一触发词／命令")
    return "ok", (f"gold 与 {len(playbook_files)} 本 playbook 的 {checked_refs} 条路径引用全在；"
                  f"主剧本 {len(indexed & set(playbook_files))} 本被 gold 索引、附带件均被主剧本引用（无孤儿）；"
                  f"自动档 {auto_count} 件共 {len(token_owner)} 个触发词条零撞词；"
                  f"workflow 点名 {wf_refs} 条路径全在")
