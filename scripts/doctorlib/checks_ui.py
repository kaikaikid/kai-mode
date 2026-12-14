#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""UI 域门禁：设计系统单一真源、退役色值棘轮、页面注册表自洽。

约定同 doctorlib 其它域：函数签名 (root, ms) -> (status, detail)，
status ∈ {"ok", "fail", "skip"}。判据只读，不改仓库。
"""

from __future__ import annotations

import importlib.util
import json
import os
import re

# 退役色值命中总量基线：只许降不许升。改造推进后应主动下调，不自动放宽。
# 2026-12-13 基线 45：首测 46，手册首页迁完降 1，每迁一页都要手动下调。
LEGACY_BASELINE = 0

# 字号尺度存量基线：页面产物里的写死字号，只许降不许升。
# manual/assets/manual.css 是手写正本，不在基线里——它任何时候都必须是 0。
UI_SCALE_BASELINE = 0
# 2026-12-14 基线 55 → 0：T5 首测 55 处，作为页面产物棘轮记存；同日清零——
# 16 个被扫页面里 body/h1/h2 的写死字号已全部换成 --fs-* 令牌（含结构页与记忆控制台
# 各自生成器/源样式同步改），棘轮触底，此后任何新增写死字号即判红。

# 已知重复页（T7）：统一处置口径是不许物理删除——留档、打 kai-retired、移出导航。
# 名单写死在这里，是为了让「四份都处理过」可被断言，而不是靠谁记得。
RETIRED_DUPES = (
    "ui/dist/_verify_troubleshooting.html",
    "ui/dist/preview.html",
    "docs/使用手册.md",
    "manual/assets/full-map.html",
)


HEX_RE = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")


def _load_build_ui(root: str):
    path = os.path.join(root, "scripts", "build_ui.py")
    if not os.path.exists(path):
        raise FileNotFoundError("scripts/build_ui.py 不存在，统一 UI 地基缺失")
    spec = importlib.util.spec_from_file_location("kai_build_ui", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def chk_ui_single_source(root: str, ms=None):
    """令牌一处、组件一处、注册表一处；别名层不得写回字面色值。"""
    required = ["ui/tokens.css", "ui/kai-ui.js", "ui/pages.json"]
    missing = [r for r in required if not os.path.exists(os.path.join(root, r))]
    if missing:
        # 旧仓／空仓还没有统一 UI 三件套，本项无从校验
        return "skip", "统一 UI 三件套未接入本仓（缺 " + "、".join(missing) + "），跳过"

    alias = os.path.join(root, "manual", "assets", "manual.css")
    if not os.path.exists(alias):
        return "skip", "manual/assets/manual.css 不存在，别名校验无从进行"

    text = _read(alias)
    # 注释里允许出现色值说明，先剥掉注释再数
    body = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    hexes = sorted(set(HEX_RE.findall(body)))
    if hexes:
        return "fail", "manual.css 仍有字面色值 %d 个（应全部改 var(--token)）：%s" % (
            len(hexes),
            "、".join("#" + h for h in hexes[:6]),
        )

    dark_blocks = body.count('html[data-theme="dark"]')
    if dark_blocks:
        return "fail", "manual.css 自带深色段 %d 处，深色应由 ui/tokens.css 独家负责" % dark_blocks

    return "ok", "令牌 %d 字节／组件 %d 字节／别名层零字面色值" % (
        os.path.getsize(os.path.join(root, "ui/tokens.css")),
        os.path.getsize(os.path.join(root, "ui/kai-ui.js")),
    )


# 内嵌原生文档：结构快照 Viewer、记忆控制台这类页没有可拆的静态源，整份塞进
# <template> 再赋给 iframe.srcdoc。它们活在自己的 document 里，样式在自己的
# 作用域生效，既不吃本站 --fs-* 令牌，也不该受本站退役色值约束——拿本站尺子量
# 外部文档只会量出一堆假红。所以量之前先把这部分剔掉，只量本站自己写的部分。
TEMPLATE_BLOCK_RE = re.compile(r"<template\b[^>]*>.*?</template>", re.S | re.I)


def _strip_embedded_docs(text: str) -> str:
    return TEMPLATE_BLOCK_RE.sub("", text)


def chk_ui_legacy_palette(root: str, ms=None):
    """退役色值棘轮：总量不增；已接统一外壳的页面必须为零。"""
    try:
        build_ui = _load_build_ui(root)
    except Exception:  # noqa: BLE001
        # 旧仓／空仓没有统一 UI 地基，本项无从判断——跳过，别把“没东西可查”算成红
        return "skip", "仓库里没有 scripts/build_ui.py，统一 UI 地基不在，跳过字号尺度检查"

    offenders = {}
    migrated_dirty = []
    for rel in build_ui.SCAN:
        path = os.path.join(root, rel)
        if not os.path.exists(path):
            continue
        text = _strip_embedded_docs(_read(path))
        hits = build_ui.scan_text(text)
        if not hits:
            continue
        total = sum(hits.values())
        offenders[rel] = (total, hits)
        if "data-kai-shell" in text or "kai-ui.js" in text:
            migrated_dirty.append((rel, total))

    grand = sum(v[0] for v in offenders.values())

    if migrated_dirty:
        return "fail", "已接统一外壳却仍用退役色值：" + "、".join("%s(%d处)" % x for x in migrated_dirty)

    if grand > LEGACY_BASELINE:
        top = sorted(offenders.items(), key=lambda kv: -kv[1][0])[:3]
        return "fail", "退役色值 %d 处 > 基线 %d（新增 %d）。最重：%s" % (
            grand,
            LEGACY_BASELINE,
            grand - LEGACY_BASELINE,
            "、".join("%s %d 处" % (k, v[0]) for k, v in top),
        )

    if grand < LEGACY_BASELINE:
        return "ok", "退役色值 %d 处，低于基线 %d，可把 LEGACY_BASELINE 下调至 %d" % (
            grand,
            LEGACY_BASELINE,
            grand,
        )

    return "ok", "退役色值 %d 处（基线 %d，%d 个页面待迁移，只减不增）" % (
        grand,
        LEGACY_BASELINE,
        len(offenders),
    )


def chk_ui_scale(root: str, ms=None):
    """字号尺度：body/h1/h2 的字号只能来自令牌，手写正本必须零写死。"""
    try:
        build_ui = _load_build_ui(root)
    except Exception:  # noqa: BLE001
        # 旧仓／空仓没有统一 UI 地基，本项无从判断——跳过，别把“没东西可查”算成红
        return "skip", "仓库里没有 scripts/build_ui.py，统一 UI 地基不在，跳过字号尺度检查"

    # 手写正本：任何时候都必须为 0
    manual = os.path.join(root, "manual", "assets", "manual.css")
    manual_bad = []
    if os.path.exists(manual):
        body = re.sub(r"/\*.*?\*/", "", _read(manual), flags=re.S)
        manual_bad = build_ui.ui_scale_violations(body)
    if manual_bad:
        sample = "、".join("%s {%s}" % (sel, d) for sel, d, _why in manual_bad[:3])
        return "fail", "manual.css 仍写死字号 %d 处：%s" % (len(manual_bad), sample)

    # 页面产物：棘轮，只降不升（T12 页面重建后归零）
    offenders = {}
    grand = 0
    for rel in build_ui.SCAN:
        path = os.path.join(root, rel)
        if not os.path.exists(path):
            continue
        text = _strip_embedded_docs(_read(path))
        bad = []
        for block in re.findall(r"<style[^>]*>(.*?)</style>", text, re.S | re.I):
            bad.extend(build_ui.ui_scale_violations(block))
        if bad:
            offenders[rel] = bad
            grand += len(bad)

    if grand > UI_SCALE_BASELINE:
        top = sorted(offenders.items(), key=lambda kv: -len(kv[1]))[:3]
        return "fail", "页面写死字号 %d 处 > 基线 %d（新增 %d）。最重：%s" % (
            grand,
            UI_SCALE_BASELINE,
            grand - UI_SCALE_BASELINE,
            "、".join("%s %d 处" % (k, len(v)) for k, v in top),
        )

    if grand < UI_SCALE_BASELINE:
        return "ok", "页面写死字号 %d 处，低于基线 %d，可把 UI_SCALE_BASELINE 下调至 %d" % (
            grand,
            UI_SCALE_BASELINE,
            grand,
        )

    return "ok", "页面写死字号 %d 处（body/h1/h2 全令牌，manual.css 零写死）" % grand


def chk_ui_registry(root: str, ms=None):
    """注册表自洽：可解析、id 唯一、本地页存在、四入口齐。"""
    path = os.path.join(root, "ui", "pages.json")
    if not os.path.exists(path):
        # 注册表本身不在（旧仓／空仓），没有“入口口径”这回事
        return "skip", "仓库里没有 ui/pages.json，页面注册表不在此仓，跳过"
    try:
        data = json.loads(_read(path))
    except json.JSONDecodeError as exc:
        return "fail", "pages.json 不是合法 JSON：%s" % exc

    entries = data.get("entries") or []
    nav = data.get("nav") or []
    if not entries:
        return "fail", "pages.json 没有 entries（四入口）"

    ids = [e.get("id") for e in entries]
    if len(ids) != len(set(ids)):
        return "fail", "entries 里 id 重复：%s" % ids

    problems = []
    for e in entries:
        for field in ("id", "label", "href"):
            if not e.get(field):
                problems.append("入口缺 %s：%r" % (field, e))
        href = e.get("href") or ""
        if href and not re.match(r"^https?://", href) and not os.path.exists(os.path.join(root, href)):
            problems.append("入口指向不存在的页：%s" % href)

    nav_count = 0
    for group in nav:
        if not group.get("group") or not group.get("items"):
            problems.append("导航分组为空或缺 group：%r" % (group,))
            continue
        for item in group["items"]:
            nav_count += 1
            href = item.get("file", "")
            if not href:
                problems.append("导航项缺 file：%r" % (item,))
                continue
            if re.match(r"^https?://", href):
                continue
            # 注册表口径：所有本地路径一律相对仓库根（与 entries 一致，页内由 kai-base 换算）
            if not os.path.exists(os.path.join(root, href)):
                problems.append("导航项指向不存在的页：%s" % href)

    if problems:
        return "fail", "；".join(problems[:5])

    # —— 入口口径牙（T7）：一个入口、一份注册表、退役页不上导航 ——

    # 1) 同一 id 在 entries 与 nav 里必须指向同一 href，否则“从哪进来”有两种答案
    by_id = {e.get("id"): e.get("href", "") for e in entries}
    for group in nav:
        for item in group["items"]:
            iid = item.get("id")
            if iid in by_id:
                a = (by_id[iid] or "").split("#")[0]
                b = (item.get("file") or "").split("#")[0]
                if a != b:
                    problems.append("入口口径不一：%s entries=%s nav=%s" % (iid, a, b))

    # 2) 标了 kai-retired 的页不得再出现在导航里（退役页还在导航＝用户还能点进去）
    for group in nav:
        for item in group["items"]:
            rel = item.get("file") or ""
            if not rel or re.match(r"^https?://", rel):
                continue
            fp = os.path.join(root, rel)
            if os.path.exists(fp) and "kai-retired" in _read(fp):
                problems.append("退役页仍在导航：%s" % rel)

    # 3) 条数口径：界面显示数取注册表，aria-label 不得写死
    js_src = os.path.join(root, "ui", "kai-ui.js")
    js_dist = os.path.join(root, "ui", "dist", "kai-ui.js")
    if not os.path.exists(js_src):
        problems.append("缺外壳正本 ui/kai-ui.js")
    else:
        js = _read(js_src)
        if 'aria-label="四入口"' in js:
            problems.append('外壳把入口数写死成 aria-label="四入口"，与注册表条目数脱钩')
        if "entryCount" not in js:
            problems.append("外壳未按 entries 长度渲染入口数（缺 entryCount）")
        # dist 是 build_ui.py 的产物（头加 generated 注释 + 内联 KAI_PAGES），不比字节；
        # 但要钉住“内联的那份注册表没过期”，否则 file:// 直开会读到旧入口。
        if os.path.exists(js_dist):
            jsd = _read(js_dist)
            if "entryCount" not in jsd:
                problems.append("ui/dist/kai-ui.js 落后于正本（缺 entryCount），重跑 build_ui.py")
            m = re.search(r"window\.KAI_PAGES=(\{.*?\});", jsd, re.S)
            if not m:
                problems.append("ui/dist/kai-ui.js 没有内联 KAI_PAGES（file:// 直开会没有导航）")
            else:
                try:
                    inlined = json.loads(m.group(1))
                except json.JSONDecodeError:
                    inlined = None
                if inlined is None:
                    problems.append("ui/dist/kai-ui.js 内联的 KAI_PAGES 不是合法 JSON")
                elif len(inlined.get("entries") or []) != len(entries):
                    problems.append("内联 KAI_PAGES 入口数 %d ≠ pages.json %d（重跑 build_ui.py）"
                                    % (len(inlined.get("entries") or []), len(entries)))

    # 4) 结构页入口必须是不 404 的壳页，且壳页确实指向现场快照
    struct = next((e for e in entries if e.get("id") == "structure"), None)
    if struct is None:
        problems.append("注册表缺结构快照入口")
    else:
        href = struct.get("href") or ""
        fp = os.path.join(root, href)
        if re.match(r"^https?://", href) or not os.path.exists(fp):
            problems.append("结构快照入口会 404：%s（快照不入库，入口须指向入库壳页）" % href)
        elif "kai-mode-structure-flow.html" not in _read(fp):
            problems.append("结构快照壳页没有指向现场快照：%s" % href)

    # 5) 重复页处置：不许物理删除，必须留档且打退役标记
    for dup in RETIRED_DUPES:
        fp = os.path.join(root, dup)
        if not os.path.exists(fp):
            problems.append("重复页被物理删除（应留档＋标退役）：%s" % dup)
        elif "kai-retired" not in _read(fp):
            problems.append("重复页未进门禁也未标退役：%s" % dup)

    if problems:
        return "fail", "；".join(problems[:5])

    return "ok", "四入口 %d 条／导航 %d 组 %d 项／本地目标全部存在／口径统一" % (len(entries), len(nav), nav_count)
