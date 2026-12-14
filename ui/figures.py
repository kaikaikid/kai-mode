#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""图元库：页面上每一张图只从这里出料，颜色只认 currentColor 与 var(--token)。

为什么要有这一层：
  v369 那版「四层怎么连起来」拿四张 CSS 卡片当图，页里 `<svg>` 是 0 —— 图能糊一次
  就会一直糊。T6 把图拆成六种可复用图元（节点 / 连线 / 箭头 / 状态徽章 / 泳道 /
  图例条），页面与生成器都从这儿取料，好让「真图判据」有统一的形状可数。

硬约束（单测 scripts/tests/test_figures.py 逐条钉住）：
  1. 颜色槽位只许 currentColor、var(--token)、none、transparent、inherit；
     写死 hex / rgb / rgba / hsl 一律算错，浅深色就靠这条自动跟随主题；
  2. 语义种类只认 SEMANTIC_KINDS，图例项与 data-legend-semantic-kind 一一对应；
  3. 所有图元带 data-node-id / data-edge-* / data-legend-semantic-kind 之一，
     让门禁能靠读数判定「这是图，不是卡片」。

不改别处：本模块只产字符串，不碰 DOM、不落盘、不引第三方依赖。
"""

from __future__ import annotations

import re
from xml.sax.saxutils import escape

# ── 语义种类 ───────────────────────────────────────────────────────
# 与结构页图例同源：结构页 data-legend-semantic-kind 用的就是这六个。
SEMANTIC_KINDS = (
    "backend",     # 编排层：脚本与判据
    "database",    # 落盘：账本与状态
    "cloud",       # 外部托管：远端仓与网关
    "security",    # 权限与边界
    "messagebus",  # 事件与钩子
    "external",    # 仓外宿主：桌面端与第三方
)

# 语义色只引令牌，深浅色由 ui/tokens.css 整块切换时自动跟随。
SEMANTIC_VAR = {
    "backend": "var(--layer-1)",
    "database": "var(--layer-2)",
    "cloud": "var(--layer-3)",
    "security": "var(--layer-4)",
    "messagebus": "var(--layer-5)",
    "external": "var(--ink-42)",
}

CURRENT = "currentColor"

# 允许出现在颜色槽位里的写法
# 颜色槽位白名单：写死色一律不认，图案引用 url(#id) 不是色值，放行
_ALLOWED_COLOR = re.compile(
    r"^(currentColor|inherit|none|transparent|var\(--[A-Za-z0-9_-]+\)|url\(#[A-Za-z0-9_-]+\))$"
)
# 颜色类属性名（只查这些属性里的值，避免把 data-* 正文误判）
_COLOR_ATTRS = ("fill", "stroke", "stop-color", "flood-color", "style")
# 字面色值形态：出现即错（style 里的声明交给 _ATTR_RE 逐项校验，这里只抓函数与 hex）
_LITERAL_COLOR = re.compile(r"#[0-9a-fA-F]{3,8}\b|rgba?\(|hsla?\(")

_ATTR_RE = re.compile(r'\b(fill|stroke|stop-color|flood-color|style)\s*=\s*"([^"]*)"')


def _check_kind(kind: str) -> str:
    if kind not in SEMANTIC_KINDS:
        raise ValueError("未知语义种类 %r，只认 %s" % (kind, "、".join(SEMANTIC_KINDS)))
    return kind


def num(value) -> str:
    """坐标输出保留两位，末尾 .0 去掉，免得同一图每次生成的串不一样。"""
    text = "%.2f" % float(value)
    return text.rstrip("0").rstrip(".") or "0"


# ── 主题安全校验（页面与生成器共用同一把尺） ────────────────────────

def theme_safe_errors(svg: str) -> list:
    """字符串里出现写死色值或越界颜色槽位就返回问题清单；空清单＝合格。"""
    problems = []
    for attr, value in _ATTR_RE.findall(svg):
        if attr == "style":
            for decl in value.split(";"):
                if ":" not in decl:
                    continue
                key, val = decl.split(":", 1)
                if key.strip().lower() in ("color", "fill", "stroke", "background"):
                    if not _ALLOWED_COLOR.match(val.strip()):
                        problems.append("style 里 %s 用了 %r" % (key.strip(), val.strip()))
            continue
        if not _ALLOWED_COLOR.match(value.strip()):
            problems.append("%s 用了 %r" % (attr, value.strip()))
    if _LITERAL_COLOR.search(svg):
        problems.append("出现写死色值：%r" % _LITERAL_COLOR.search(svg).group(0))
    return problems


# ── 六类图元 ───────────────────────────────────────────────────────

def arrow_defs() -> str:
    """箭头三档：emphasis / normal / faint。描边走 currentColor，交给 CSS 的 color 决定。"""
    out = ["<defs>"]
    for name, opacity in (("emphasis", "1"), ("normal", "1"), ("faint", ".55")):
        out.append(
            '<marker id="arrowhead-%s" viewBox="0 0 8 8" refX="7" refY="4" '
            'markerWidth="5.4" markerHeight="5.4" orient="auto-start-reverse">'
            '<path d="M 0 0 L 8 4 L 0 8 z" fill="%s" stroke="none" opacity="%s"/>'
            "</marker>" % (name, CURRENT, opacity)
        )
    out.append("</defs>")
    return "".join(out)


def node(node_id: str, label: str, kind: str, x, y, w=132, h=44) -> str:
    """节点：矩形 + 一行标签，带 data-node-id 供门禁点数。"""
    _check_kind(kind)
    color = SEMANTIC_VAR[kind]
    return (
        '<g data-node-id="{id}" class="semantic-sigil s-{kind}">'
        '<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" '
        'fill="none" stroke="{c}" stroke-width="1.4"/>'
        '<text x="{cx}" y="{cy}" text-anchor="middle" dominant-baseline="middle" '
        'fill="{cur}" class="t-primary">{label}</text>'
        "</g>"
    ).format(
        id=escape(node_id), kind=kind, x=num(x), y=num(y), w=num(w), h=num(h),
        c=color, cx=num(float(x) + float(w) / 2), cy=num(float(y) + float(h) / 2),
        cur=CURRENT, label=escape(label),
    )


def edge(from_id: str, to_id: str, points, label: str = "",
         tone: str = "normal", key: int = 0) -> str:
    """连线：折线路径 + 可选箭头；points 是 [(x, y), ...]。"""
    tone = tone if tone in ("emphasis", "normal", "faint") else "normal"
    pts = [(float(px), float(py)) for px, py in points]
    d = "M " + " L ".join("%s %s" % (num(px), num(py)) for px, py in pts)
    attrs = (
        ' data-edge-from="{a}" data-edge-to="{b}" data-edge-key="{k}"'
    ).format(a=escape(from_id), b=escape(to_id), k=key)
    if label:
        attrs += ' data-edge-label="%s"' % escape(label)
    return (
        '<path{attrs} d="{d}" class="a-{tone}" data-animate="edge" '
        'fill="none" stroke="{cur}" stroke-width="{sw}" '
        'marker-end="url(#arrowhead-{tone})"/>'
    ).format(attrs=attrs, d=d, tone=tone, cur=CURRENT,
             sw={"emphasis": "1.8", "normal": "1.4", "faint": "1.1"}[tone])


def badge(text: str, kind: str, x, y, w=86, h=20) -> str:
    """状态徽章：胶囊 + 短字，用作「已绿 / 待办 / 阻断」这类读数。"""
    _check_kind(kind)
    return (
        '<g data-badge-kind="{kind}">'
        '<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" '
        'fill="none" stroke="{c}" stroke-width="1.2"/>'
        '<text x="{cx}" y="{cy}" text-anchor="middle" dominant-baseline="middle" '
        'fill="{cur}" class="t-meta">{label}</text>'
        "</g>"
    ).format(
        kind=kind, x=num(x), y=num(y), w=num(w), h=num(h), r=num(float(h) / 2),
        c=SEMANTIC_VAR[kind], cx=num(float(x) + float(w) / 2),
        cy=num(float(y) + float(h) / 2), cur=CURRENT, label=escape(text),
    )


def swimlane(title: str, x, y, w, h, kind: str = "backend") -> str:
    """泳道：一条横向分区，标题钉在左上角。"""
    _check_kind(kind)
    return (
        '<g data-swimlane-kind="{kind}">'
        '<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" '
        'fill="none" stroke="{c}" stroke-width="1" stroke-dasharray="6 5"/>'
        '<text x="{tx}" y="{ty}" fill="{cur}" class="t-muted">{label}</text>'
        "</g>"
    ).format(
        kind=kind, x=num(x), y=num(y), w=num(w), h=num(h), c=SEMANTIC_VAR[kind],
        tx=num(float(x) + 12), ty=num(float(y) + 18), cur=CURRENT, label=escape(title),
    )


def legend_item(kind: str, label: str, x, y, swatch=12) -> str:
    """图例条单项：色块 + 文字，kind 就是 data-legend-semantic-kind。"""
    _check_kind(kind)
    return (
        '<g data-legend-semantic-kind="{kind}">'
        '<rect x="{x}" y="{y}" width="{s}" height="{s}" rx="3" '
        'fill="{c}" stroke="none"/>'
        '<text x="{tx}" y="{ty}" fill="{cur}" class="t-muted">{label}</text>'
        "</g>"
    ).format(
        kind=kind, x=num(x), y=num(y), s=num(swatch), c=SEMANTIC_VAR[kind],
        tx=num(float(x) + float(swatch) + 8), ty=num(float(y) + float(swatch) - 1),
        cur=CURRENT, label=escape(label),
    )


def legend(kinds=None, labels=None, x=0, y=0, title="图例", gap=104) -> str:
    """图例条整块：中文「图例」标题 + 每种语义一项，一项一个 kind，不许重样。"""
    kinds = list(kinds or SEMANTIC_KINDS)
    labels = labels or {}
    for kind in kinds:
        _check_kind(kind)
    if len(set(kinds)) != len(kinds):
        raise ValueError("图例里同一种语义出现了两次：%r" % kinds)
    head = (
        '<text x="{x}" y="{y}" fill="{cur}" class="t-muted">{title}</text>'
    ).format(x=num(x), y=num(y), cur=CURRENT, title=escape(title))
    items = [
        legend_item(kind, labels.get(kind, kind), float(x) + i * gap, float(y) + 12)
        for i, kind in enumerate(kinds)
    ]
    return head + "".join(items)


# ── 自检样例（供单测与人工比对，不进页面） ──────────────────────────

def demo_svg() -> str:
    """一张把六类图元都用上的样板图：既是单测夹具，也是浅深色比对的样板。

    刻意按门禁默认阈值（节点 >= 12、图例 >= 4）铺满，好让「真图能过检」这件事
    本身可被断言 —— 样板过不了检，说明判据或图元先坏了。
    """
    lanes = ("编排层", "落盘层", "外部层")
    parts = [
        '<svg viewBox="0 0 560 420" xmlns="http://www.w3.org/2000/svg" '
        'data-theme="dark" role="img" aria-label="图元库自检样例">',
        arrow_defs(),
    ]
    kinds = list(SEMANTIC_KINDS)
    row = 0
    for lane_i, lane in enumerate(lanes):
        top = 10 + lane_i * 120
        lane_kind = kinds[lane_i % len(kinds)]
        parts.append(swimlane(lane, 10, top, 540, 110, lane_kind))
        for col in range(4):
            kind = kinds[(row + col) % len(kinds)]
            nid = "demo_%d_%d" % (lane_i, col)
            parts.append(node(nid, kind, kind, 30 + col * 128, top + 34, 110, 40))
            if col:
                prev = "demo_%d_%d" % (lane_i, col - 1)
                parts.append(edge(prev, nid,
                                  [(30 + (col - 1) * 128 + 110, top + 54),
                                   (30 + col * 128, top + 54)],
                                  "%s→%s" % (prev, nid),
                                  "emphasis" if col == 1 else "normal", col))
        row += 4
    parts.append(badge("已绿", kinds[0], 30, 372))
    parts.append(badge("待办", kinds[1], 130, 372))
    parts.append(legend(x=250, y=368))
    parts.append("</svg>")
    return "\n".join(parts)
