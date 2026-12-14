"""手册分区（T13）：把 manual/ 九页按「我要做事」重组成五组，每组一图一表。

三条口径：
1. 图只由 ui/figures.py 出，本文件不写一行 SVG 字面串，也不写死色值；
2. 事实数字一律从 console.facts（ctx["facts"]）取，取不到说「本项不提供」，不填零；
3. 术语三级落地：日常词（系统词）+ 折叠的原文出处，想深造自己展开。

允许改：本文件（T13 票面限定 console/sections/manual.py）。
"""

import figures  # ui/figures.py，构建期由 build_console.py 注入 sys.path

ID = "manual"
LABEL = "手册"

SVG_W = 900
NODE_W = 150
NODE_H = 40
NODE_GAP = 30


def _esc(text):
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _fact(facts, key, unit=""):
    """取正本数字：取不到就明说本项不提供 + 原因，绝不填零。"""
    item = (facts or {}).get(key) or {}
    value = item.get("value")
    if value is None:
        why = item.get("reason") or "正本没给出读数"
        return '<span class="kc-miss">本项不提供（%s）</span>' % _esc(why)
    return "<strong>%s</strong>%s" % (_esc(value), _esc(unit or item.get("unit") or ""))


def _flow(steps, lane_title, lane_kind="backend"):
    """横向流程 SVG：一条泳道 + N 个节点 + 依序连线 + 图例（全部图元库出）。"""
    count = len(steps)
    total = count * NODE_W + (count - 1) * NODE_GAP
    x0 = max(20, int((SVG_W - total) / 2))
    height = 150
    parts = ['<svg class="kc-figure" viewBox="0 0 %d %d" role="img" aria-label="%s">'
             % (SVG_W, height, _esc(lane_title))]
    parts.append(figures.arrow_defs())
    parts.append(figures.swimlane(lane_title, 8, 8, SVG_W - 16, 78, lane_kind))
    y = 30
    boxes = []
    for i, (node_id, label, kind) in enumerate(steps):
        x = x0 + i * (NODE_W + NODE_GAP)
        parts.append(figures.node(node_id, label, kind, x, y, NODE_W, NODE_H))
        boxes.append((node_id, x))
    for i in range(count - 1):
        left_id, left_x = boxes[i]
        right_id, _ = boxes[i + 1]
        sx = left_x + NODE_W
        ex = left_x + NODE_W + NODE_GAP
        parts.append(figures.edge(left_id, right_id, [(sx, y + NODE_H / 2), (ex, y + NODE_H / 2)]))
    kinds = []
    for _, _, kind in steps:
        if kind not in kinds:
            kinds.append(kind)
    parts.append(figures.legend(kinds=kinds, labels=LEGEND_LABELS, x=20, y=104))
    parts.append("</svg>")
    return "".join(parts)


LEGEND_LABELS = {
    "backend": "数据正本",
    "database": "落盘产物",
    "cloud": "宿主",
    "security": "权限口",
    "messagebus": "你的一句话",
    "external": "外部服务",
}


GROUPS = (
    {
        "id": "setup",
        "title": "一、装好它",
        "lede": "第一次用，先把东西装到位，再试一句话确认通了。",
        "lane": "装好它：宿主 → 技能与插件 → 自检 → 试一句话",
        "lane_kind": "cloud",
        "steps": (
            ("host", "六家宿主", "cloud"),
            ("install", "装技能与插件", "security"),
            ("probe", "跑一次自检", "backend"),
            ("try", "试一句话", "messagebus"),
        ),
        "points": (
            ("装上就能用（技能装配）",
             "把 SKILL.md 落到宿主的技能目录，宿主自己就能认出；装完不必重启。",
             "manual/install.html、core/skills/*/SKILL.md"),
            ("插件（插件包）",
             "技能按域打成七个插件包，一个插件里放同一摊事的技能。",
             "registry.json、plugins/*/.claude-plugin/plugin.json"),
            ("自检（doctor 门禁）",
             "一条命令把仓库里该有的一致性全查一遍，红了先修再用。",
             "scripts/doctor.py"),
        ),
    },
    {
        "id": "ticket",
        "title": "二、开票与施工",
        "lede": "需求进票、票进 run、run 出货，只有鲨鱼妹一个出口。",
        "lane": "开票与施工：说需求 → 开票 → 开 run → 门卫 → 发货",
        "lane_kind": "messagebus",
        "steps": (
            ("ask", "说需求", "messagebus"),
            ("ticket", "开票", "backend"),
            ("run", "开 run 施工", "cloud"),
            ("guard", "门卫审查", "security"),
            ("ship", "发货关票", "database"),
        ),
        "points": (
            ("一张票（issue）",
             "票上写清目标、验收标准、能改什么、禁止改什么、怎么验证。",
             "manual/tickets.html、jobs/*.json"),
            ("开个 run（run 分支）",
             "一张票一个 run，代码只在 run 分支里长，聊天记录不算证据。",
             "engine/、fleet jump"),
            ("门卫（独立审查子会话）",
             "换一段新上下文逐条对验收标准判 accept / return，不认主会话的口头总结。",
             "core/skills/warrior/SKILL.md"),
        ),
    },
    {
        "id": "progress",
        "title": "三、看进度",
        "lede": "三处可看：这一页、看板产物、直接问一句。",
        "lane": "看进度：正本 → 聚合服务 → 这一页 / 看板 / 问一句",
        "lane_kind": "security",
        "steps": (
            ("boardjson", "看板正本", "backend"),
            ("agg", "8892 聚合", "security"),
            ("console", "这一页", "external"),
            ("ask", "问一句", "messagebus"),
        ),
        "points": (
            ("看板（board.json）",
             "在办票、阶段分布、最近一次采集时间都在里面，页面只读它。",
             "boards/kai-mode/board.json"),
            ("这一页（中控台）",
             "手册、看板、记忆、体检收在一页；数字全来自正本，取不到就说取不到。",
             "console/dist/kai-console.html"),
            ("问一句（自然语言）",
             "「现在卡在哪张票」比翻文件快，回答口径与看板一致。",
             "manual/progress.html"),
        ),
    },
    {
        "id": "stuck",
        "title": "四、卡住了",
        "lede": "先认症状，再对一条可复制的命令，别硬猜。",
        "lane": "卡住了：认症状 → 对条目 → 一句话修 → 复跑门禁",
        "lane_kind": "external",
        "steps": (
            ("symptom", "认症状", "external"),
            ("locate", "对条目", "backend"),
            ("fix", "一句话修", "security"),
            ("recheck", "复跑门禁", "cloud"),
        ),
        "points": (
            ("体检红了（门禁失败）",
             "先看红的是哪一项、它的人话解释，再按提示改；不要为了绿去放宽门禁。",
             "scripts/doctor.py、scripts/doctorlib/"),
            ("技能没出现（装歪了）",
             "看宿主技能目录里有没有对应 SKILL.md，缺就重跑安装。",
             "manual/troubleshooting.html"),
            ("票卡住（run 停了）",
             "看 run 分支还在不在、门卫回的是 accept 还是 return，按回执续跑。",
             "manual/troubleshooting.html、engine/"),
        ),
    },
    {
        "id": "detail",
        "title": "五、查细节",
        "lede": "要原表、要正本、要逐条口径，从这里往下钻。",
        "lane": "查细节：速查表 → 插件装配 → 其余能力 → 正本指针",
        "lane_kind": "database",
        "steps": (
            ("skills", "技能速查", "backend"),
            ("plugins", "插件装配", "database"),
            ("others", "其余能力", "external"),
            ("source", "正本指针", "security"),
        ),
        "points": (
            ("技能速查（skills 表）",
             "每个技能一句话、触发词、对口命令，按七组归类。",
             "manual/skills.html、manual/assets/skills-data.js"),
            ("插件装配（七个插件）",
             "三层打包边界、装配链路、六家宿主落法不同。",
             "manual/plugins.html、registry.json"),
            ("正本指针（单一口径）",
             "同一事实只说一次：入口认 AGENTS.md，目录认 registry.json，方法认 SKILL.md。",
             "AGENTS.md、registry.json、core/skills/*/SKILL.md"),
        ),
    },
)


def _group_html(group, facts):
    rows = []
    for daily, plain, source in group["points"]:
        rows.append(
            '<tr><td><strong>%s</strong></td><td>%s'
            '<details class="kc-src"><summary>原文出处</summary><code>%s</code></details></td></tr>'
            % (_esc(daily), _esc(plain), _esc(source))
        )
    return """
<div class="kai-card kai-card--plain kc-group" id="manual-%s">
  <h2>%s</h2>
  <p class="kai-label">%s</p>
  %s
  <table class="kai-table">
    <thead><tr><th>日常怎么说</th><th>系统里叫什么（含原文出处）</th></tr></thead>
    <tbody>%s</tbody>
  </table>
</div>""" % (
        group["id"], _esc(group["title"]), _esc(group["lede"]),
        _flow(group["steps"], group["lane"], group["lane_kind"]),
        "".join(rows),
    )


def render(ctx):
    facts = (ctx or {}).get("facts") or {}
    body = [_group_html(g, facts) for g in GROUPS]
    head = """
<div class="kai-card kai-card--plain">
  <h2>五组手册，一页看全</h2>
  <p class="kai-label">按「我现在要做什么」分组，不按文件分。图是链路，表是术语与原文出处。</p>
  <ul class="kai-list">
    <li>技能 %s · 插件 %s · 门禁项 %s · 在办票 %s</li>
    <li>数字全部构建期从正本取；取不到的项写「本项不提供」，不显示零值。</li>
  </ul>
  <nav class="kai-nav kc-jump">
    %s
  </nav>
</div>""" % (
        _fact(facts, "skills"),
        _fact(facts, "plugins"),
        _fact(facts, "checks"),
        _fact(facts, "flights"),
        "".join('<a class="kai-chip" href="#manual-%s">%s</a>' % (g["id"], _esc(g["title"]))
                for g in GROUPS),
    )
    return """
<section class="kc-pane" id="pane-manual" role="tabpanel" aria-labelledby="tab-manual" tabindex="0">
%s%s
</section>""" % (head, "".join(body))
