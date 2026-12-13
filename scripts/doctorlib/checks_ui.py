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
        return "fail", "统一 UI 三件套缺：" + "、".join(missing)

    alias = os.path.join(root, "manual", "assets", "manual.css")
    if not os.path.exists(alias):
        return "fail", "manual/assets/manual.css 不存在，别名校验无从进行"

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


def chk_ui_legacy_palette(root: str, ms=None):
    """退役色值棘轮：总量不增；已接统一外壳的页面必须为零。"""
    try:
        build_ui = _load_build_ui(root)
    except Exception as exc:  # noqa: BLE001
        return "fail", "加载 build_ui 失败：%r" % (exc,)

    offenders = {}
    migrated_dirty = []
    for rel in build_ui.SCAN:
        path = os.path.join(root, rel)
        if not os.path.exists(path):
            continue
        text = _read(path)
        low = text.lower()
        hits = {h: low.count(h.lower()) for h in build_ui.BANNED if low.count(h.lower())}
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


def chk_ui_registry(root: str, ms=None):
    """注册表自洽：可解析、id 唯一、本地页存在、四入口齐。"""
    path = os.path.join(root, "ui", "pages.json")
    if not os.path.exists(path):
        return "fail", "ui/pages.json 不存在"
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

    return "ok", "四入口 %d 条／导航 %d 组 %d 项／本地目标全部存在" % (len(entries), len(nav), nav_count)
