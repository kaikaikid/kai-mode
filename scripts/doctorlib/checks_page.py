#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""结构页门禁：首屏必须是真矢量图，不是几张 CSS 卡片。

为什么要有这一项：v369 那版页头写着「先看图：四层怎么连起来」，页内 `<svg>` 是 0、
`<img>` 是 0，所谓四层链路其实是四个 `.fnode` 卡片 —— 文字说得像图，实际没图。
图这类东西一旦能靠卡片糊过去，就会一直糊下去，所以拿读数钉死。

判定只看图区（`<section class="flow" id="flow">` 那一段），不扫全页：
页面别处的正文里出现 "svg" 字样不算数。

页面是派生产物（不进 git 也不该进），仓里没有就跳过；但只要它在，就必须合格。
"""

from __future__ import annotations

import os
import re

PAGE_NAME = "kai-mode-structure-flow.html"
MIN_NODES = 12      # 四层实体铺开至少这个量；低于此说明层没画全
MIN_LEGEND = 4      # 场景/角色/工具/落点 是底线，记录层与门禁可另算


def _flow_segment(html: str) -> str:
    """抠出图区那一段；找不到返回空串。"""
    m = re.search(r'<section[^>]*class="[^"]*\bflow\b[^"]*"[^>]*>', html)
    if not m:
        return ""
    end = html.find("</section>", m.end())
    return html[m.end(): end if end != -1 else len(html)]


def chk_structure_page(root, ms=None):
    path = os.path.join(root, PAGE_NAME)
    if not os.path.isfile(path):
        return "skip", f"没有 {PAGE_NAME}（还没生成过，不适用）"
    try:
        with open(path, encoding="utf-8") as fh:
            html = fh.read()
    except (OSError, UnicodeDecodeError) as exc:
        return "fail", f"{PAGE_NAME} 读不出来：{exc!r}"

    seg = _flow_segment(html)
    if not seg:
        return "fail", (f'{PAGE_NAME} 里没有图区 <section class="flow" id="flow">，'
                        "首屏图整块丢了")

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
    if legend < MIN_LEGEND:
        bad.append(f"图例条目 {legend} 条 < {MIN_LEGEND}")
    if nodes < MIN_NODES:
        bad.append(f"图内节点 {nodes} 个 < {MIN_NODES}")
    if svg >= 1 and cards:
        bad.append(f"图区还留着 {cards} 张旧 .fnode 卡片（矢量图与卡片不应并存）")

    if bad:
        return "fail", "；".join(bad)
    return "ok", f"svg={svg} 节点={nodes} 图例={legend}"
