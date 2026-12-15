#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""artifact 域门禁：发布新鲜度与手册事实同步（T18）。

约定同 doctorlib 其它域：函数签名 (root, ms) -> (status, detail)，
status ∈ {"ok", "fail", "skip"}。判据只读，不改仓库。

两项各管一件事：
- artifact-fresh：artifact 是快照。源码改了没重新发布，页面就是旧的那一版，
  这里拿 artifact 的 meta.updated 与源文件 mtime 比，源更新就判红。
- fact-sync：手册上写的技能数／插件数／ADR 数／默认入口，必须与正本一致；
  正本口径不复制第二份，插件与技能数直接 import scripts/plugin-check.py 的 discover。
"""

from __future__ import annotations

import glob
import importlib.util
import json
import os
import re
from datetime import datetime, timedelta, timezone

# artifact 的源文件登记：artifact id -> 仓内相对路径。
# 没登记的 artifact 不审：历史页面各有各的发布账，本项只管"自己发、自己改"的那几张。
# 看板（v2zdgzxzgs57bqa7z75e6pf7da）不登记：boards/kai-mode/index.html 由 board_live
# 实时重写，任一时刻都比快照新，比对必然伪造红项；实时口径看 live 服务，不看快照。
ARTIFACT_SOURCES = {
    "gbmaawfxm2sxyp4azf353a6u6u": "console/dist/kai-console.html",
    "dz7lr27xqsanj2vpmwoje7g6fi": "kai-mode-structure-flow.html",
    "fzy2gg4mvdy3nft5fik7waudzm": "manual/troubleshooting.html",
    "amja6fo5kwwsoukyxed3fe6qyq": "ui/artifacts/make-agent-input.html",
}

# magpie artifacts 落盘根：默认本机 magpie data 目录，测试用环境变量换掉。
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

# 源文件比发布时刻晚多少秒算"改了没重发"。1 秒容忍同一次构建里的时钟粒度。
STALE_TOLERANCE_SECONDS = 1


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _artifact_home() -> str:
    return os.environ.get(ARTIFACT_HOME_ENV) or DEFAULT_ARTIFACT_HOME


def _artifacts_ready() -> bool:
    return os.path.isdir(_artifact_home())


def _meta_updated(home: str, aid: str) -> str:
    """artifact 的最近发布时刻（ISO8601 UTC），没有就空串。"""
    path = os.path.join(home, aid, "meta.json")
    if not os.path.exists(path):
        return ""
    try:
        return (_read_json(path).get("updated") or "").strip()
    except (json.JSONDecodeError, OSError):
        return ""


def _read_json(path: str) -> dict:
    return json.loads(_read(path))


def _parse_iso(value: str) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def _mtime_utc(path: str) -> datetime:
    return datetime.fromtimestamp(os.path.getmtime(path), timezone.utc)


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

    为什么需要：artifact-fresh 与 fact-sync 的比对对象是「仓内源文件 ↔ 本机 magpie 台账」
    「手册页 ↔ 正本计数」。本机台账是全局的（~/.magpie/artifacts 里躺着本仓那 4 个 artifact），
    跑到别的仓、或测试用的最小假仓里跑 doctor 时，源文件天然不存在——那是「这里不是本仓」，
    不是「本仓把源删了」。留着判红只会让人以为门禁坏了，久了就学会无视红灯。
    所以：没有 UI 发布面（ui/pages.json）也没有手册页，就明说跳过。
    """
    markers = ("ui/pages.json", "manual/index.html")
    return any(os.path.exists(os.path.join(root, m.replace("/", os.sep))) for m in markers)


def chk_artifact_fresh(root: str, ms=None):
    """artifact 是快照：源文件比发布时刻新，就是"改了没重发"，判红。"""
    if not _artifacts_ready():
        return "skip", "本机没有 magpie artifacts 目录（%s），发布新鲜度无从比对" % _artifact_home()
    if not ARTIFACT_SOURCES:
        return "skip", "没有登记 artifact 源文件，本项无对象"
    if not _is_kai_mode_repo(root):
        return "skip", "这不是 kai-mode 仓（无 ui/pages.json／manual／plugin-check），发布表对不上号"

    stale, broken, checked = [], [], 0
    for aid, rel in sorted(ARTIFACT_SOURCES.items()):
        src = os.path.join(root, rel.replace("/", os.sep))
        updated = _meta_updated(_artifact_home(), aid)
        if not updated:
            broken.append("%s：本机 artifacts 里没有这一版（%s 没发布过）" % (aid, rel))
            continue
        if not os.path.exists(src):
            broken.append("%s：源文件不在（%s）" % (aid, rel))
            continue
        published_at = _parse_iso(updated)
        if published_at is None:
            broken.append("%s：meta.updated 读不懂（%r）" % (aid, updated))
            continue
        checked += 1
        changed_at = _mtime_utc(src)
        if changed_at > published_at + timedelta(seconds=STALE_TOLERANCE_SECONDS):
            stale.append(
                "%s：源 %s 改于 %s，晚于发布 %s —— 改了源码没重发，页面还是旧版"
                % (
                    aid,
                    rel,
                    changed_at.strftime("%Y-%m-%d %H:%M:%SZ"),
                    published_at.strftime("%Y-%m-%d %H:%M:%SZ"),
                )
            )

    if broken:
        return "fail", "；".join(broken[:5])
    if stale:
        return "fail", "；".join(stale[:5])
    return "ok", "%d 个 artifact 与源同代（源不新于发布）" % checked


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
