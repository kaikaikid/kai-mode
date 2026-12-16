#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""artifact 域门禁：手册事实同步（T18）。

约定同 doctorlib 其它域：函数签名 (root, ms) -> (status, detail)，
status ∈ {"ok", "fail", "skip"}。判据只读，不改仓库。

只留下一件事：
- fact-sync：手册上写的技能数／插件数／ADR 数／默认入口，必须与正本一致；
  正本口径不复制第二份，插件与技能数直接 import scripts/plugin-check.py 的 discover。

2026-12-16 移除 artifact-fresh（原来比对「仓内源 mtime ↔ 本机 magpie 台账 meta.updated」）。
为什么移除，不是放宽：该门禁的比对对象是「本机 magpie 里那一版页面」，中控台页面在
ui/pages.json 里已标 status=retired（标题【已退役】），仓内又没有发布通道——magpie.exe
只给 artifacts open/delete，重发只能靠人工在宿主侧做。结果就是源一改必红、红了也修不了，
红灯变成噪声，久而久之所有人习惯无视它，比没有门禁更坏。要重新拿这条门禁，得先把
「发布」做成仓内可执行的一步（脚本或 CI 令牌），再连同重发一起加回来。
fact-sync 不受影响：它只核对手册文案与正本计数，外加「默认入口指向的 artifact 本机得有」。
"""

from __future__ import annotations

import glob
import importlib.util
import json
import os
import re

# magpie artifacts 落盘根：默认本机 magpie data 目录，测试用环境变量换掉。
# 只为 fact-sync 判「默认入口指向的那一版本机有没有」，不再做发布新鲜度比对。
ARTIFACT_HOME_ENV = "KAI_ARTIFACT_HOME"
DEFAULT_ARTIFACT_HOME = os.path.join("D:\\kaikaikid\\tools\\magpie", "data", "artifacts")

# 默认入口：中控台。入口地址必须是 artifact_host + id + "/"，且本机真有这一版。
DEFAULT_ENTRY_ID = "console-center"

# 手册面的事实数字：(文件, 正则)。手册是自己写的话，数字对不上正本即为旧话。
FACT_PATTERNS = (
    ("manual/index.html", r"(\d+)\s*个插件", "插件数"),
    ("manual/index.html", r"(\d+)\s*份技能", "技能数"),
    ("manual/skills.html", r"(\d+)\s*个技能", "技能数"),
)


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _artifact_home() -> str:
    return os.environ.get(ARTIFACT_HOME_ENV) or DEFAULT_ARTIFACT_HOME


def _artifacts_ready() -> bool:
    return os.path.isdir(_artifact_home())


def _read_json(path: str) -> dict:
    return json.loads(_read(path))


def _load_plugin_check(root: str):
    """加载 scripts/plugin-check.py（名字带连字符不能直接 import），只借它的计数口径。"""
    path = os.path.join(root, "scripts", "plugin-check.py")
    if not os.path.exists(path):
        return None
    spec = importlib.util.spec_from_file_location("kai_plugin_check_for_artifact", path)
    if spec is None or spec.loader is None:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _canon_counts(root: str):
    """(插件数, 技能数)，取不到返回 None。"""
    mod = _load_plugin_check(root)
    if mod is None or not hasattr(mod, "discover"):
        return None
    plugins, _problems = mod.discover(root)
    return len(plugins), sum(len(info.get("skills") or {}) for info in plugins.values())


def _canon_adr(root: str):
    """(ADR 正文数, 索引里写的份数或 None)。README 是派生视图，不算正文。"""
    adr_dir = os.path.join(root, "docs", "adr")
    if not os.path.isdir(adr_dir):
        return None
    files = [
        f
        for f in glob.glob(os.path.join(adr_dir, "*.md"))
        if os.path.basename(f).lower() != "readme.md"
    ]
    stated = None
    readme = os.path.join(adr_dir, "README.md")
    if os.path.exists(readme):
        found = re.search(r"共\s*(\d+)\s*份", _read(readme))
        if found:
            stated = int(found.group(1))
    return len(files), stated


def _pages(root: str):
    path = os.path.join(root, "ui", "pages.json")
    if not os.path.exists(path):
        return None
    try:
        return _read_json(path)
    except json.JSONDecodeError:
        return None


def _is_kai_mode_repo(root: str) -> bool:
    """判断这是不是"本仓"（有 UI 发布面的 kai-mode 仓），而不是别的什么目录。

    为什么需要：fact-sync 的比对对象是「手册页 ↔ 正本计数」，外加「默认入口指向的那一版
    artifact 在本机存不存在」。台账是全局的（magpie data/artifacts 里躺着本机所有页面），
    跑到别的仓、或测试用的最小假仓里跑 doctor 时，源文件天然不存在——那是「这里不是本仓」，
    不是「本仓把源删了」。留着判红只会让人以为门禁坏了，久了就学会无视红灯。
    所以：没有 UI 发布面（ui/pages.json）也没有手册页，就明说跳过。
    """
    markers = ("ui/pages.json", "manual/index.html")
    return any(os.path.exists(os.path.join(root, m.replace("/", os.sep))) for m in markers)


def chk_fact_sync(root: str, ms=None):
    """手册上的技能数／插件数／ADR 数／默认入口，与正本不一致即判红。"""
    if not _is_kai_mode_repo(root):
        return "skip", "这不是 kai-mode 仓（无 ui/pages.json／manual），手册与正本无从对比"

    problems = []

    counts = _canon_counts(root)
    if counts is None:
        problems.append("拿不到正本计数（scripts/plugin-check.py 的 discover 不可用）")
    else:
        canon_plugins, canon_skills = counts
        for rel, pattern, label in FACT_PATTERNS:
            path = os.path.join(root, rel.replace("/", os.sep))
            if not os.path.exists(path):
                problems.append("手册页不在：%s" % rel)
                continue
            text = _read(path)
            found = re.search(pattern, text)
            if found is None:
                problems.append("%s 里没写%s（正则 %s 无命中，口径不见了）" % (rel, label, pattern))
                continue
            said = int(found.group(1))
            canon = canon_plugins if label == "插件数" else canon_skills
            if said != canon:
                problems.append("%s 写%s %d，正本 %d" % (rel, label, said, canon))

    adr = _canon_adr(root)
    if adr is None:
        problems.append("没有 docs/adr 目录，ADR 数无从核对")
    else:
        adr_count, stated = adr
        if stated is not None and stated != adr_count:
            problems.append("ADR 索引写共 %d 份，正本正文 %d 份（重跑 gen-adr-index.py）" % (stated, adr_count))

    pages = _pages(root)
    if pages is None:
        problems.append("ui/pages.json 缺失或不是合法 JSON，默认入口无从核对")
    else:
        host = (pages.get("artifact_host") or "").rstrip("/") + "/"
        entry = next(
            (e for e in (pages.get("entries") or []) if e.get("id") == DEFAULT_ENTRY_ID), None
        )
        if entry is None:
            problems.append("pages.json 没有 %s 入口（中控台没登记）" % DEFAULT_ENTRY_ID)
        else:
            aid = entry.get("artifact") or ""
            href = entry.get("href") or ""
            want = host + aid + "/"
            if not aid:
                problems.append("%s 入口没写 artifact id" % DEFAULT_ENTRY_ID)
            elif href != want:
                problems.append("%s 入口地址 %s ≠ %s（artifact_host + id）" % (DEFAULT_ENTRY_ID, href, want))
            elif _artifacts_ready() and not os.path.exists(
                os.path.join(_artifact_home(), aid, "meta.json")
            ):
                problems.append("%s 入口指向 %s，本机 artifacts 里没有这一版" % (DEFAULT_ENTRY_ID, aid))

    if problems:
        return "fail", "；".join(problems[:6])

    canon_text = "插件 %d｜技能 %d" % counts if counts else "计数不可核对"
    adr_text = "｜ADR %d 份" % adr[0] if adr else ""
    return "ok", "手册与正本一致（%s%s｜默认入口 %s）" % (canon_text, adr_text, DEFAULT_ENTRY_ID)
