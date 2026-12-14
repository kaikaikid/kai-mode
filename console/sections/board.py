"""看板分区（T14）：流程卡点、里程碑、待发货、交接日报、刷新按钮、数据年龄。

口径：
1. 只读 boards/kai-mode/board.json（看板正本）；运行时不直连 8791，刷新一律打聚合服务 8892 的 /api/refresh；
2. 每个数字都带数据年龄角标；正本没给的项写「本项不提供」，不填零；
3. 图只由 ui/figures.py 出，不写 SVG 字面串、不写死色值。
"""

import json
import os
from datetime import datetime, timezone

import figures  # ui/figures.py

# 看板链路五步（正本 stage_chain 的固定顺序）
STAGES = (
    ("queued", "排队", "backend"),
    ("in_flight", "施工中", "cloud"),
    ("review", "审查", "security"),
    ("to_ship", "待发货", "database"),
    ("closed", "已收尾", "external"),
)
STAGE_POS = {key: i for i, (key, _, _) in enumerate(STAGES)}

ID = "board"
LABEL = "看板"
BOARD_REL = os.path.join("boards", "kai-mode", "board.json")


def _esc(text):
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _age(stamp):
    """数据年龄：正本时间戳到构建时刻的差，说人话。"""
    if not stamp:
        return "数据年龄不明（正本没写采集时间）"
    try:
        when = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except Exception:
        return "数据年龄不明（时间戳读不动：%s）" % _esc(stamp)
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    seconds = (datetime.now(timezone.utc) - when).total_seconds()
    if seconds < 0:
        return "数据年龄：正本时间在未来（%s）" % _esc(stamp)
    if seconds < 90:
        return "数据年龄：%d 秒前" % int(seconds)
    if seconds < 5400:
        return "数据年龄：%d 分钟前" % int(seconds // 60)
    if seconds < 129600:
        return "数据年龄：%d 小时前" % int(seconds // 3600)
    return "数据年龄：%d 天前" % int(seconds // 86400)


def _load(root):
    path = os.path.join(root, BOARD_REL) if root else ""
    if not path or not os.path.exists(path):
        return None, "看板正本不在库里（%s），先跑一次采集" % BOARD_REL
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh), ""
    except Exception as exc:
        return None, "看板正本解析失败：%s" % exc


def _stat(value, label, age_html, unit=""):
    if value is None:
        return ('<div class="kai-card kai-card--plain kc-stat">'
                '<span class="kai-label">%s</span>'
                '<p class="kc-miss">本项不提供</p>'
                '<span class="kai-chip">数据年龄不明</span></div>') % _esc(label)
    return ('<div class="kai-card kai-card--plain kc-stat">'
            '<span class="kai-label">%s</span>'
            '<p><strong>%s</strong>%s</p>'
            '<span class="kai-chip">%s</span></div>') % (
        _esc(label), _esc(value), _esc(unit), age_html)


def _flow(kpi):
    """票→run→门→发货 五步流程 SVG，并把当前卡点标出来。"""
    width, height = 900, 168
    node_w, node_h, gap = 150, 40, 30
    total = len(STAGES) * node_w + (len(STAGES) - 1) * gap
    x0 = max(20, int((width - total) / 2))
    y = 34
    parts = ['<svg class="kc-figure" viewBox="0 0 %d %d" role="img" '
             'aria-label="票从排队到已收尾的五步链路，标出当前卡点">' % (width, height)]
    parts.append(figures.arrow_defs())
    parts.append(figures.swimlane("票的链路：排队 → 施工中 → 审查 → 待发货 → 已收尾",
                                  8, 8, width - 16, 88, "backend"))
    xs = []
    for i, (key, label, kind) in enumerate(STAGES):
        x = x0 + i * (node_w + gap)
        xs.append(x)
        parts.append(figures.node(key, label, kind, x, y, node_w, node_h))
    for i in range(len(STAGES) - 1):
        sx = xs[i] + node_w
        ex = xs[i + 1]
        parts.append(figures.edge(STAGES[i][0], STAGES[i + 1][0],
                                  [(sx, y + node_h / 2), (ex, y + node_h / 2)]))
    spot = _spot(kpi)
    if spot:
        idx = STAGE_POS.get(spot[0])
        if idx is not None:
            parts.append(figures.badge("当前 %s 张" % spot[2], "security", xs[idx], y + node_h + 8, 96))
    kinds = []
    for _, _, kind in STAGES:
        if kind not in kinds:
            kinds.append(kind)
    parts.append(figures.legend(kinds=kinds, x=20, y=144,
                                labels={"backend": "排队等槽", "cloud": "施工中", "security": "审查口",
                                        "database": "待发货", "external": "已收尾"}))
    parts.append("</svg>")
    return "".join(parts)


def _spot(kpi):
    """当前卡在哪一步：取数量最多的在办阶段，全零就说没有在办。"""
    if not isinstance(kpi, dict):
        return None
    order = ("in_flight", "to_ship", "ready", "queued")
    best = None
    for key in order:
        value = kpi.get(key)
        if isinstance(value, int) and value > 0:
            best = (("in_flight" if key == "ready" else key), value)
            break
    if not best:
        return None
    stage = "queued" if best[0] == "ready" else best[0]
    return (stage, best[1], best[1])


def _rows(items, columns, empty_text):
    if not items:
        return '<p class="kc-miss">%s</p>' % _esc(empty_text)
    head = "".join("<th>%s</th>" % _esc(c[1]) for c in columns)
    body = []
    for row in items:
        cells = []
        for key, _ in columns:
            value = row.get(key)
            cells.append("<td>%s</td>" % (_esc(value) if value not in (None, "") else "—"))
        body.append("<tr>%s</tr>" % "".join(cells))
    return ('<table class="kai-table"><thead><tr>%s</tr></thead><tbody>%s</tbody></table>'
            % (head, "".join(body)))


REFRESH_JS = """
(function () {
  var btn = document.getElementById("kc-refresh");
  var out = document.getElementById("kc-refresh-msg");
  if (!btn || !out) return;
  var FALLBACK = "python board/skills/board/scripts/refresh_if_dirty.py --repo-root . --config boards/kai-mode/board.config.json --max-age 30";
  function say(text) { out.innerHTML = ""; out.appendChild(document.createTextNode(text)); }
  btn.addEventListener("click", function () {
    var api = (window.KAI_CONSOLE_API || "") + "/api/refresh";
    say("正在请聚合服务重采……");
    btn.disabled = true;
    fetch(api, {method: "POST"})
      .then(function (resp) {
        if (!resp.ok) {
          say("聚合服务没接这活（HTTP " + resp.status + "）：手动跑 " + FALLBACK);
          return null;
        }
        return resp.json();
      })
      .then(function (data) {
        if (!data) return;
        if (data.refreshed === false && data.next_allowed_in) {
          say("刷新太频繁（限流）：还要等 " + data.next_allowed_in + " 秒；急用就手动跑 " + FALLBACK);
          return;
        }
        if (data.ok === false) {
          say("重采失败：" + (data.detail || data.reason || "聚合服务没给原因") + "；手动跑 " + FALLBACK);
          return;
        }
        say("已重采（run " + (data.run_id || "未给") + "），刷新本页看新读数。");
      })
      .catch(function () {
        say("聚合服务没起来（8892 不在线）：先跑 python engine/console/server.py，或手动跑 " + FALLBACK);
      })
      .then(function () { btn.disabled = false; });
  });
})();
"""


def render(ctx):
    root = (ctx or {}).get("root")
    board, why = _load(root)
    if board is None:
        return """
<section class="kc-pane" id="pane-board" role="tabpanel" aria-labelledby="tab-board" tabindex="0">
  <div class="kai-card kai-card--plain">
    <h2>看板</h2>
    <p class="kc-miss">本项不提供（%s）</p>
    <p class="kai-label">一句话修：<code>python board/skills/board/scripts/refresh_if_dirty.py --repo-root . --config boards/kai-mode/board.config.json --max-age 30</code></p>
  </div>
</section>""" % _esc(why)

    kpi = board.get("kpi") or {}
    stamp = board.get("generated_at") or ""
    age = _age(stamp)
    flights = board.get("flights") or []
    to_ship = [f for f in flights if f.get("stage") == "to_ship"]
    milestones = board.get("milestones") or []
    handoffs = board.get("handoffs") or []
    degraded = board.get("degraded") or []

    stats = "".join([
        _stat(kpi.get("total"), "全部票", age),
        _stat(kpi.get("open"), "在办票", age),
        _stat(kpi.get("in_flight"), "施工中", age),
        _stat(kpi.get("to_ship"), "待发货", age),
        _stat(kpi.get("ready"), "可领", age),
        _stat(kpi.get("queued"), "排队", age),
    ])

    degraded_html = ""
    if degraded:
        degraded_html = """
  <div class="kai-card kai-card--plain">
    <h2>这一份读数的降级项</h2>
    <p class="kai-label">这些源没读到，页面如实标注，不当成零。</p>
    <ul class="kai-list">%s</ul>
  </div>""" % "".join(
            '<li><code>%s</code>：%s（%s）</li>' % (_esc(d.get("id")), _esc(d.get("detail")),
                                                   _esc(d.get("status")))
            for d in degraded)

    return """
<section class="kc-pane" id="pane-board" role="tabpanel" aria-labelledby="tab-board" tabindex="0">
  <div class="kai-card kai-card--plain">
    <h2>看板</h2>
    <p class="kai-label">%s｜正本 <code>boards/kai-mode/board.json</code>｜%s</p>
    <p class="kai-label">%s</p>
    <div class="kc-toolbar">
      <button class="kai-btn" type="button" id="kc-refresh">立即刷新</button>
      <span class="kai-label" id="kc-refresh-msg">刷新走聚合服务 8892 的 /api/refresh；60 秒内重复点会被限流并提示还需等几秒。</span>
    </div>
  </div>
  <div class="kai-cards kc-stats">%s</div>
  %s
  <div class="kai-card kai-card--plain">
    <h2>当前卡在哪一步</h2>
    %s
  </div>
  <div class="kai-card kai-card--plain">
    <h2>待发货</h2>
    %s
  </div>
  <div class="kai-card kai-card--plain">
    <h2>里程碑</h2>
    %s
  </div>
  <div class="kai-card kai-card--plain">
    <h2>交接日报</h2>
    %s
  </div>
</section>
<script>%s</script>""" % (
        _esc(age), _esc(stamp),
        _esc(board.get("direction") or "正本没给方向建议"),
        stats,
        degraded_html,
        _flow(kpi),
        _rows(to_ship, (("ticket", "票"), ("title", "标题"), ("stage_label", "阶段"), ("owner", "承接")),
              "当前没有待发货的票（正本 to_ship=0）"),
        _rows(milestones, (("name", "里程碑"), ("done", "已收"), ("total", "总数")),
              "本项不提供（正本没有里程碑）"),
        _rows(handoffs, (("date", "日期"), ("title", "标题"), ("owner", "承接")),
              "本项不提供（正本没有交接日报）"),
        REFRESH_JS,
    )
