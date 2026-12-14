"""首页总览：一屏不滚动的全景 SVG + 四个大数字 + 一句下一步建议。

数字全部来自 console.facts（构建期读正本）；取不到的项显示「本项不提供」和原因，
绝不显示 0（T17 的诚实标注在这里先立住，后面分区照此办理）。
样式一律复用 ui/tokens.css 的 kai-* 组件类，本文件不自造视觉。
"""

import figures  # ui/figures.py，构建期由 build_console.py 注入 sys.path

from . import facts as F

# 全景图四层：页面层 → 聚合层 → 数据层 → 产物层。坐标写死的是几何位置，不是事实数字。
LAYERS = (
    ("页面层（单文件产物）", "external", (
        ("home", "首页总览", 20),
        ("manual", "手册分区", 180),
        ("board", "看板分区", 340),
        ("memory", "记忆分区", 500),
        ("doctor", "体检分区", 660),
    )),
    ("聚合层（只读转发）", "security", (
        ("agg", "8892 聚合服务", 260),
    )),
    ("数据层（各自正本）", "backend", (
        ("bank", "8891 bank", 20),
        ("boardlive", "8791 看板", 200),
        ("memapi", "8888 记忆", 380),
        ("checks", "doctor 注册表", 560),
        ("registry", "registry.json", 720),
    )),
    ("产物层", "database", (
        ("artifact", "artifact 发布", 300),
    )),
)

LANE_H = 58
LANE_GAP = 10
BOX_W = 150
BOX_H = 32
LEGEND_KINDS = ("external", "security", "backend", "database")
LEGEND_LABELS = {"external": "页面", "security": "聚合", "backend": "数据正本", "database": "产物"}


def _esc(text):
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def panorama():
    """全景 SVG：四层链路 + 语义图元 + 图例，全部由 ui/figures.py 生成。"""
    width = 900
    height = (LANE_H + LANE_GAP) * len(LAYERS) + 40
    parts = ['<svg viewBox="0 0 %d %d" role="img" '
             'aria-label="kai-mode 中控台全景：页面层、聚合层、数据层、产物层">' % (width, height)]
    parts.append(figures.arrow_defs())
    tops = {}
    for lane_i, (title, kind, nodes) in enumerate(LAYERS):
        top = lane_i * (LANE_H + LANE_GAP)
        parts.append(figures.swimlane(title, 8, top, width - 16, LANE_H, kind))
        tops[lane_i] = top + 13
        for node_id, label, x in nodes:
            parts.append(figures.node(node_id, label, kind, x + 8, top + 13, BOX_W, BOX_H))
    # 页面层每个分区都从聚合服务取数（绝对地址，不直连原始端口）
    agg_top = tops[1]
    for node_id, _label, x in LAYERS[0][2]:
        parts.append(figures.edge(node_id, "agg",
                                  [(x + 8 + BOX_W // 2, tops[0] + BOX_H),
                                   (x + 8 + BOX_W // 2, agg_top)],
                                  "", "normal", 0))
    # 聚合层到数据层：只读转发
    for node_id, _label, x in LAYERS[2][2]:
        parts.append(figures.edge("agg", node_id,
                                  [(x + 8 + BOX_W // 2, agg_top + BOX_H),
                                   (x + 8 + BOX_W // 2, tops[2])],
                                  "", "faint", 0))
    # 看板正本到产物层：发布这一跳
    parts.append(figures.edge("boardlive", "artifact",
                              [(200 + 8 + BOX_W // 2, tops[2] + BOX_H),
                               (300 + 8 + BOX_W // 2, tops[3])],
                              "发布", "emphasis", 0))
    parts.append(figures.legend(kinds=LEGEND_KINDS, labels=LEGEND_LABELS,
                                x=20, y=height - 26, gap=96))
    parts.append("</svg>")
    return "\n".join(parts)


def _cell(label, item):
    """一个数字格子：有值给数字与来源，没值说「本项不提供」并给原因。"""
    value = F.fact_value(item)
    head = '<span class="kai-label">%s</span>' % _esc(label)
    if value is None:
        reason = item.get("reason") or "数据源不在"
        return ('<div class="kai-card kai-stat"><span class="kai-label">%s</span>'
                '<span class="kai-chip">本项不提供</span>'
                '<span class="kai-label">原因：%s</span></div>') % (_esc(label), _esc(reason))
    unit = item.get("unit") or ""
    return ('<div class="kai-card kai-stat">%s<b class="kai-value">%s</b>'
            '<span class="kai-label">%s · 源 %s</span></div>') % (
        head, value, _esc(unit), _esc(item.get("source") or ""))


def stat_cards(ctx):
    """四个大数字：技能 / 插件 / 门禁项 / 在办票。"""
    d = ctx["facts"]
    cards = (("技能", d["skills"]), ("插件", d["plugins"]),
             ("门禁项", d["checks"]), ("在办票", d["flights"]))
    return '<div class="kai-grid kai-stats">%s</div>' % "".join(_cell(k, v) for k, v in cards)


def advice(ctx):
    """一句「下一步建议」：由读数推出来，不写死。"""
    d = ctx["facts"]
    flights = d["flights"]
    if flights.get("value") is None:
        return "看板数据取不到，先跑一次采集，再回来看板分区。"
    stage = flights.get("stage_counts") or {}
    ready = stage.get("可领") or stage.get("ready") or 0
    if not flights["value"]:
        return "当前没有在办票，可以直接认领 #43 起的分区施工。"
    if ready:
        return "在办 %d 张、其中 %d 张可领：先动手把手册分区（T13）填起来。" % (flights["value"], ready)
    return "在办 %d 张都不在「可领」，推进审查与发货环节。" % flights["value"]


def render(ctx):
    d = ctx["facts"]
    snapshot = d.get("snapshot_at") or ""
    stamp = ('<p class="kai-label kc-stamp">构建期读数快照：%s（源 board.json）</p>'
             % _esc(snapshot)) if snapshot else ""
    return """
<section class="kc-pane is-on" id="pane-home" role="tabpanel" aria-labelledby="tab-home" tabindex="0">
  <div class="kc-home">
    <figure class="kai-figure kc-panorama">%s</figure>
    %s
    <p class="kai-card kai-card--plain kc-advice"><span class="kai-chip">下一步建议</span>%s</p>
    %s
  </div>
</section>""" % (panorama(), stat_cards(ctx), _esc(advice(ctx)), stamp)
