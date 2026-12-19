#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""结构页门禁：首屏必须是真矢量图，不是几张 CSS 卡片。

为什么要有这一项：v369 那版页头写着「先看图：四层怎么连起来」，页内 `<svg>` 是 0、
`<img>` 是 0，所谓四层链路其实是四个 `.fnode` 卡片 —— 文字说得像图，实际没图。
图这类东西一旦能靠卡片糊过去，就会一直糊下去，所以拿读数钉死。

T6 把这把尺从「只量结构页那一段」推广成「谁都能量」：
  · FIGURE_TARGETS 里登记一个目标（页面 + 图区选择器 + 节点/图例下限），门禁就量它；
  · 想量任意页面或任意分区，直接调 audit_figure() / enforce_figure_page()，不必改本文件；
  · 图例与图内语义一一对应：`data-legend-semantic-kind` 不许重复、不许越界（种类正本
    在 ui/figures.py 的 SEMANTIC_KINDS），图里出现的语义种类必须被图例点名。

判定只看图区（默认 `<section class="flow" id="flow">` 那一段），不扫全页：
页面别处的正文里出现 "svg" 字样不算数。

页面是派生产物（不进 git 也不该进），仓里没有就跳过；但只要它在，就必须合格。

归口交接（R5）：本门禁的 owner 不再是 smith 技能本身（smith 已迁应用层
`apps/skills/smith/`，只保留铸件流水线的使用说明）；结构页门禁的继任归口是
本文件（doctor `structure-page` 项），图数据侧归口在 `scripts/archify_build.py`
与 `scripts/archify_flow.py`。改图先改 archify_build 的几何，门禁口径改本文件。
"""

from __future__ import annotations

import os
import re
import sys

PAGE_NAME = "kai-mode-structure-flow.html"
MIN_NODES = 12      # 四层实体铺开至少这个量；低于此说明层没画全
MIN_LEGEND = 4      # 场景/角色/工具/落点 是底线，记录层与门禁可另算

_FLOW_SELECTOR = r'<section[^>]*class="[^"]*\bflow\b[^"]*"[^>]*>'

# 需要量的图区登记表：(页面, 图区开标签正则, 节点下限, 图例下限, 说明)
# 加一条就多量一处；页面不存在时自动跳过，不当红。
FIGURE_TARGETS = (
    (PAGE_NAME, _FLOW_SELECTOR, MIN_NODES, MIN_LEGEND, "四层链路首屏"),
)


def _figures_module():
    """把 ui/figures.py 捞进来取语义种类正本；拿不到就退化成内置清单。"""
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    path = os.path.join(root, "ui", "figures.py")
    if not os.path.isfile(path):
        return None
    try:
        import importlib.util

        spec = importlib.util.spec_from_file_location("kai_ui_figures", path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules.setdefault("kai_ui_figures", mod)
        spec.loader.exec_module(mod)
        return mod
    except Exception:      # 图元库自身出错不该把门禁带红，退化成内置清单
        return None


_FALLBACK_KINDS = ("backend", "database", "cloud", "security", "messagebus", "external")


def semantic_kinds():
    mod = _figures_module()
    return tuple(getattr(mod, "SEMANTIC_KINDS", _FALLBACK_KINDS)) if mod else _FALLBACK_KINDS


def _tag_name(open_tag: str) -> str:
    m = re.match(r"<\s*([A-Za-z][A-Za-z0-9-]*)", open_tag)
    return (m.group(1).lower() if m else "section")


def segment_of(html: str, selector: str = _FLOW_SELECTOR) -> str:
    """按开标签正则抠出该块（同名标签配平），返回到闭合标签前的内容；找不到返回空串。"""
    m = re.search(selector, html)
    if not m:
        return ""
    tag = _tag_name(m.group(0))
    open_re = re.compile(r"<\s*%s\b" % re.escape(tag), re.I)
    close_re = re.compile(r"</\s*%s\s*>" % re.escape(tag), re.I)
    depth = 1
    pos = m.end()
    while depth > 0:
        o = open_re.search(html, pos)
        c = close_re.search(html, pos)
        if not c:
            return html[m.end():]
        if o and o.start() < c.start():
            depth += 1
            pos = o.end()
            continue
        depth -= 1
        if depth == 0:
            return html[m.end(): c.start()]
        pos = c.end()
    return html[m.end():]


# 老名字留着：别处的调用点仍按 _flow_segment 走
_flow_segment = segment_of


def _legend_problems(seg: str) -> list:
    """图例与图内语义一一对应：不重样、不越界、图里有的图例必须点名。"""
    kinds = semantic_kinds()
    bad = []
    legend = re.findall(r'data-legend-semantic-kind="([^"]*)"', seg)
    dups = sorted({k for k in legend if legend.count(k) > 1})
    if dups:
        bad.append("图例种类重复：%s" % "、".join(dups))
    unknown = sorted({k for k in legend if k not in kinds})
    if unknown:
        bad.append("图例出现越界种类：%s（只认 %s）" % ("、".join(unknown), "、".join(kinds)))
    used = {k for k in re.findall(r"semantic-sigil\s+s-([A-Za-z0-9_-]+)", seg) if k in kinds}
    missing = sorted(used - set(legend))
    if missing:
        bad.append("图里用到但图例没点名：%s" % "、".join(missing))
    return bad


def audit_figure(seg: str, min_nodes: int = MIN_NODES, min_legend: int = MIN_LEGEND) -> list:
    """量一段图区，返回问题清单；空清单＝这是真图。"""
    bad = []
    svg = seg.count("<svg")
    nodes = seg.count('data-node-id="')
    legend = seg.count('data-legend-semantic-kind="')
    cards = seg.count('class="fnode"')

    if svg < 1:
        bad.append("图区没有内联 <svg>（四张 CSS 卡片不算图）")
    else:
        if 'data-theme="dark"' not in seg:
            bad.append('<svg> 缺 data-theme="dark"（配色靠页面 CSS 变量，漏了就是一片黑底黑线）')
        if ">图例<" not in seg and ">图例</text>" not in seg:
            bad.append("图区没有中文「图例」标题（archify 会写死成 Legend）")
    if legend < min_legend:
        bad.append("图例条目 %s 条 < %s" % (legend, min_legend))
    if nodes < min_nodes:
        bad.append("图内节点 %s 个 < %s" % (nodes, min_nodes))
    if svg >= 1 and cards:
        bad.append("图区还留着 %s 张旧 .fnode 卡片（矢量图与卡片不应并存）" % cards)
    bad.extend(_legend_problems(seg))
    return bad


def enforce_figure_page(root, page, selector=_FLOW_SELECTOR,
                    min_nodes=MIN_NODES, min_legend=MIN_LEGEND):
    """量任意页面 / 任意分区：T6 之后所有图都走这条，不必各自造轮子。"""
    path = os.path.join(root, page)
    if not os.path.isfile(path):
        return "skip", "没有 %s（还没生成过，不适用）" % page
    try:
        with open(path, encoding="utf-8") as fh:
            html = fh.read()
    except (OSError, UnicodeDecodeError) as exc:
        return "fail", "%s 读不出来：%r" % (page, exc)

    seg = segment_of(html, selector)
    if not seg:
        return "fail", '%s 里没有图区 %s，首屏图整块丢了' % (page, selector)
    bad = audit_figure(seg, min_nodes, min_legend)
    if bad:
        return "fail", "；".join(bad)
    return "ok", "svg=%s 节点=%s 图例=%s" % (
        seg.count("<svg"), seg.count('data-node-id="'),
        seg.count('data-legend-semantic-kind="'))


def chk_structure_page(root, ms=None):
    """门禁入口：把登记表里在仓的页面挨个量一遍，全合格才算绿。"""
    checked, skipped, fails = [], [], []
    for page, selector, min_nodes, min_legend, note in FIGURE_TARGETS:
        status, detail = enforce_figure_page(root, page, selector, min_nodes, min_legend)
        if status == "skip":
            skipped.append(page)
        elif status == "fail":
            fails.append("%s（%s）：%s" % (page, note, detail))
        else:
            checked.append("%s（%s）：%s" % (page, note, detail))
    if fails:
        return "fail", "；".join(fails)
    if not checked:
        return "skip", "登记表里的图页都还没生成，不适用（%s）" % "、".join(skipped)
    return "ok", "；".join(checked)
