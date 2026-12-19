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
import sys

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


# —— 全产物扫描：与 build_ui.py 共用同一套判据，不另立尺子 ——
#
# 口径（2026-12-14 收口后）：
#   1. 字面色值零容忍：页面样式面出现 #hex / rgb() 即红；ui/tokens.css 本身是唯一
#      允许写色值的地方（那是令牌定义），且只允许出现在 `--x: ...` 声明里。
#   2. 悬空令牌零容忍：产物里出现的每一个 var(--y) 都必须有来源——要么
#      ui/tokens.css 定义，要么该产物内自带定义（自建令牌单独计数，不判红）。
#   3. 字号 / 圆角 / 间距只认令牌：--fs-* / --r-* / --sp-*。
#   4. 内嵌载体（svg 图形、template 承载的第三方 viewer 文档）与运行时产物不再整块
#      静默剔除：按 build_ui.EMBED_EXEMPT / RUNTIME_EXEMPT / EXEMPT_ARTIFACTS 显式
#      分账，数量打进 detail，看得见才算豁免。


def _ui_scan(build_ui, root: str):
    """按 build_ui.SCAN 逐个产物扫，返回 (rows, exempt_rows, embed_counts)。

    rows: [(rel, result)] 需判红的产物；exempt_rows: [(rel, result, reason)] 显式豁免
    的留档/载体文件与运行时产物（仍参与统计，不进红账）。
    """
    rows, exempt_rows = [], []
    for rel in build_ui.SCAN:
        path = os.path.join(root, rel)
        if not os.path.exists(path):
            continue
        text = _read(path)
        page_css, exempt_css = build_ui.split_surfaces(text)
        local_defs = build_ui.local_token_defs(text) if hasattr(build_ui, "local_token_defs") else ()
        result = build_ui.scan_css(page_css, local_defs=local_defs)
        result["embed"] = {}
        for kind, css in exempt_css.items():
            sub = build_ui.scan_css(css, local_defs=local_defs)
            result["embed"][kind] = {
                "color": len(sub["color"]),
                "dangling": len(sub["dangling"]),
                "scale": len(sub["scale"]),
            }
        result["local_tokens"] = list(local_defs)
        reason = None
        if rel in getattr(build_ui, "RUNTIME_EXEMPT", {}):
            reason = build_ui.RUNTIME_EXEMPT[rel]
        elif rel in getattr(build_ui, "EXEMPT_ARTIFACTS", {}):
            reason = build_ui.EXEMPT_ARTIFACTS[rel]
        if reason:
            exempt_rows.append((rel, result, reason))
        else:
            rows.append((rel, result))
    return rows, exempt_rows


def _load_build_ui_or_skip(root: str):
    try:
        return _load_build_ui(root), None
    except Exception as exc:  # noqa: BLE001
        return None, ("skip", "仓库里没有可用的 scripts/build_ui.py（%s），统一 UI 地基不在，跳过" % exc)


def _embed_note(rows, exempt_rows) -> str:
    """豁免必须显式写出来：哪几类、各多少处、为什么。"""
    counts = {"svg": 0, "template": 0}
    for _rel, r in rows + [(r0, r1) for r0, r1, _x in exempt_rows]:
        for kind, sub in (r.get("embed") or {}).items():
            counts[kind] = counts.get(kind, 0) + sub["color"] + sub["dangling"] + sub["scale"]
    return "显式豁免：svg 内嵌图形 %d 处／template 载体 %d 处／留档·运行时产物 %d 个" % (
        counts.get("svg", 0), counts.get("template", 0), len(exempt_rows))


def chk_ui_legacy_palette(root: str, ms=None):
    """退役色值零容忍：全产物扫，任何字面色值都算红（令牌文件与注释除外）。"""
    build_ui, skip = _load_build_ui_or_skip(root)
    if skip:
        return skip

    rows, exempt_rows = _ui_scan(build_ui, root)
    offenders = [(rel, r["color"]) for rel, r in rows if r["color"]]
    if offenders:
        top = sorted(offenders, key=lambda kv: -len(kv[1]))[:3]
        return "fail", "字面色值 %d 处（应为 0）：%s" % (
            sum(len(v) for _k, v in offenders),
            "；".join("%s[%s]" % (rel, v[0]) for rel, v in top),
        )

    exempt_color = sum(len(r["color"]) for _rel, r, _why in exempt_rows)
    return "ok", "全产物 %d 个样式面零字面色值（令牌文件与注释除外）；%s；豁免件内色值 %d 处另账" % (
        len(rows), _embed_note(rows, exempt_rows), exempt_color)


def chk_ui_dangling_tokens(root: str, ms=None):
    """悬空令牌零容忍：var(--y) 必须有来源（tokens.css 或产物内自建定义）。"""
    build_ui, skip = _load_build_ui_or_skip(root)
    if skip:
        return skip

    rows, exempt_rows = _ui_scan(build_ui, root)
    bad = [(rel, r["dangling"]) for rel, r in rows if r["dangling"]]
    if bad:
        top = sorted(bad, key=lambda kv: -len(kv[1]))[:3]
        return "fail", "悬空令牌 %d 处（tokens.css 未定义且产物内无自建定义）：%s" % (
            sum(len(v) for _k, v in bad),
            "；".join("%s[%s]" % (rel, v[0]) for rel, v in top),
        )

    local = sum(len(r.get("local_tokens") or ()) for rel, r in rows)
    return "ok", "全产物零悬空令牌；产物内自建令牌 %d 个（自带定义，单独计数不判红）；豁免件内悬空 %d 处另账" % (
        local, sum(len(r["dangling"]) for _rel, r, _why in exempt_rows))


def chk_ui_scale(root: str, ms=None):
    """字号尺度：全部 font-size / 圆角 / 间距只认令牌，零字面量（流体 clamp 除外）。"""
    build_ui, skip = _load_build_ui_or_skip(root)
    if skip:
        return skip

    # 手写正本：任何时候都必须为 0，且不参与基线
    manual = os.path.join(root, "manual", "assets", "manual.css")
    if os.path.exists(manual):
        body = re.sub(r"/\*.*?\*/", "", _read(manual), flags=re.S)
        manual_bad = build_ui.ui_scale_violations(body)
        if manual_bad:
            sample = "、".join("%s {%s}" % (sel, d) for sel, d, _why in manual_bad[:3])
            return "fail", "manual.css 仍写死尺度 %d 处：%s" % (len(manual_bad), sample)

    rows, exempt_rows = _ui_scan(build_ui, root)
    bad = [(rel, r["scale"]) for rel, r in rows if r["scale"]]
    if bad:
        top = sorted(bad, key=lambda kv: -len(kv[1]))[:3]
        return "fail", "字面尺度 %d 处（字号/圆角/间距应引 --fs-* / --r-* / --sp-*）：%s" % (
            sum(len(v) for _k, v in bad),
            "；".join("%s[%s]" % (rel, v[0]) for rel, v in top),
        )

    return "ok", "全产物零字面尺度（font-size 全覆盖，非只 body/h1/h2）；manual.css 零写死；豁免件内 %d 处另账" % (
        sum(len(r["scale"]) for _rel, r, _why in exempt_rows))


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


def chk_board_tokens_sync(root: str, ms=None):
    """看板插件内的令牌副本必须与正本 ui/tokens.css 逐值一致。

    为什么单列一条：board 是独立插件，随插件分发到别的仓时没有仓根 ui/tokens.css，
    产物又必须单文件自包含，所以插件内带了一份派生副本
    （apps/skills/board/boarddata/assets/tokens.css，R5 迁应用层）。
    副本一旦漂移，看板就静默换皮；而 111845f 的教训是——源头被改、产物裸奔，
    全仓其它判据都看不见。这里把「副本 = 正本」钉死，改令牌忘了同步就红。
    """
    import subprocess
    sync = os.path.join(root, "scripts", "sync_board_tokens.py")
    if not os.path.exists(sync):
        return "skip", "缺 scripts/sync_board_tokens.py，看板令牌副本无同步入口"
    if not os.path.exists(os.path.join(root, "ui", "tokens.css")):
        return "skip", "非仓内运行，缺 ui/tokens.css（插件独立分发场景）"
    r = subprocess.run([sys.executable, sync, "--check"], cwd=root,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = (r.stdout or "").strip().splitlines()
    head = out[0] if out else "（无输出）"
    if r.returncode != 0:
        detail = "；".join(out[1:4])
        return "fail", head + ("：" + detail if detail else "")
    return "ok", head


def chk_diagram_contrast(root: str, ms=None):
    """diagram-design 对比度门禁：本仓收编的 verify-contrast.py 必须对 style-guide 与本机 kai-mode profile 都跑绿。

    脚本为上游基线原文（source.md 差异表登记）；判据不放宽——正文 4.5:1、大字与非文字 3:1。
    profile 只存在于本机 ~/.diagram-design/profiles/，不在仓内：缺文件时子项跳过并在读数里明说，
    不冒充已检。仓根 .diagram-design 标记给出 profile 名。
    """
    import subprocess
    script = os.path.join(root, "skills", "diagram-design", "scripts", "verify-contrast.py")
    if not os.path.exists(script):
        return "skip", "缺 skills/diagram-design/scripts/verify-contrast.py（对比度脚本未入库）"
    targets = []
    guide = os.path.join(root, "skills", "diagram-design", "references", "style-guide.md")
    if os.path.exists(guide):
        targets.append(("style-guide", guide))
    profile_name = ""
    marker = os.path.join(root, ".diagram-design")
    if os.path.exists(marker):
        try:
            for line in _read(marker).splitlines():
                line = line.lstrip("﻿").strip()
                if line.startswith("profile:"):
                    profile_name = line.split(":", 1)[1].strip()
        except OSError:
            profile_name = ""
    profile_note = "（无仓根标记，profile 子项未检）"
    if profile_name:
        prof = os.path.join(os.path.expanduser("~"), ".diagram-design", "profiles", profile_name + ".md")
        if os.path.exists(prof):
            targets.append(("profile:" + profile_name, prof))
            profile_note = ""
        else:
            profile_note = "（profile %s 不在本机，子项跳过）" % profile_name
    if not targets:
        return "skip", "无可检目标（style-guide 不在仓内）"
    done = []
    for label, path in targets:
        r = subprocess.run([sys.executable, script, "--style-guide", path, "--quiet"],
                           cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            lines = [ln for ln in (r.stdout or "").strip().splitlines() if ln.strip()]
            tail = "；".join(lines[-3:]) if lines else (r.stderr or "无输出").strip()
            return "fail", "%s 对比度不过线：%s" % (label, tail)
        lines = [ln for ln in (r.stdout or "").strip().splitlines() if "OK" in ln]
        done.append("%s %s" % (label, lines[-1] if lines else "通过"))
    return "ok", "；".join(done) + profile_note
