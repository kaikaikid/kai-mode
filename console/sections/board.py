"""看板分区（重做）：按内置看板的骨架，做真正的任务看板。

为什么重做：
- 旧版只读 board.json 的裁剪面，flights 被裁空 → 票表永远是空的，只剩几个 KPI 数字，
  不是任务看板；阶段键还写成 in_flight，与正本 flying 对不上。
- 现在数据取 `console/boardfeed.py`：构建期只读 board.db 的 v_flight，一张不落；
  正本 board.json 只负责元信息（方向句、采集时间、里程碑、降级项）。

结构（自上而下，与内置看板同构）：
1. 板头：板名/副标题/方向句/数据年龄/正本路径/刷新按钮
2. KPI 条：全部、在办、已收尾 + 主链各阶段计数
3. 主看板：五步链泳道（列头 + 计数 + 票卡流），票卡可点开看明细
4. 离链列：可领/已派未动/挡住/停滞/残留分支，与主链分开，不冒充正流程
5. 待发货队列、里程碑进度、流程卡点、降级项

口径：
- 只读正本，运行时不直连 8791；刷新一律打聚合服务 8892 的 /api/refresh；
- 每个数字带数据年龄；取不到写「本项不提供」，不填零；
- 图只由 ui/figures.py 出，样式吃 tokens 变量，不写死色值与字号。
"""

import figures  # ui/figures.py

from .. import boardfeed

ID = "board"
LABEL = "看板"

# 阶段链五步（正本 stage_chain 的固定顺序；正本板配置改了就跟着改这里）
STAGES = (
    ("queued", "排队", "backend"),
    ("flying", "施工中", "cloud"),
    ("review", "审查", "security"),
    ("to_ship", "待发货", "database"),
    ("closed", "已收尾", "external"),
)
STAGE_POS = {key: i for i, (key, _, _) in enumerate(STAGES)}
STAGE_KIND = {key: kind for key, _, kind in STAGES}


def _esc(text):
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _age(stamp, now=None):
    """数据年龄：正本时间戳到构建时刻的差，说人话。"""
    from datetime import datetime, timezone
    if not stamp:
        return "数据年龄不明（正本没写采集时间）"
    try:
        when = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except Exception:
        return "数据年龄不明（时间戳读不动：%s）" % _esc(stamp)
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    seconds = ((now or datetime.now(timezone.utc)) - when).total_seconds()
    if seconds < 0:
        return "数据年龄：正本时间在未来（%s）" % _esc(stamp)
    if seconds < 90:
        return "数据年龄：%d 秒前" % int(seconds)
    if seconds < 5400:
        return "数据年龄：%d 分钟前" % int(seconds // 60)
    if seconds < 129600:
        return "数据年龄：%d 小时前" % int(seconds // 3600)
    return "数据年龄：%d 天前" % int(seconds // 86400)


def _chip(text, kind=""):
    cls = "kai-chip" + (" kc-chip--%s" % kind if kind else "")
    return '<span class="%s">%s</span>' % (cls, _esc(text))


def _card(card, now=None):
    """一张票卡：票号 + 标题打头，承接/里程碑/标签一行，why 两行截断，年龄靠右。"""
    meta = []
    meta.append('<span class="kc-kb-own">%s</span>' % _esc(card["owner"]))
    if card["milestone"]:
        meta.append('<span class="kc-kb-msl">%s</span>' % _esc(card["milestone"]))
    for label in card["labels"][:3]:
        meta.append('<span class="kc-kb-tag">%s</span>' % _esc(label))

    detail = [
        ("承接", card["owner"]),
        ("阶段", card["stage_label"]),
        ("里程碑", card["milestone"] or "（未挂里程碑）"),
        ("判据 / 下一步", card["why"] or "正本没写判据"),
        ("更新", card["updated_at"] or "正本没给更新时间"),
        ("票号", card["no"]),
        ("来源", card["source"] or "未标来源"),
    ]
    if card["stale_days"] not in (None, ""):
        detail.append(("停滞", "%s 天未动" % card["stale_days"]))
    if card["planned"]:
        detail.append(("计划内", "是"))
    kv = "".join('<span class="kc-kb-k">%s</span><span class="kc-kb-v">%s</span>'
                 % (_esc(k), _esc(v)) for k, v in detail)
    link = ('<a class="kc-kb-link" href="%s">打开票面</a>' % _esc(card["url"])) if card["url"] else ""

    no_cls = "kc-kb-no" if card["has_ticket"] else "kc-kb-no kc-kb-no--miss"
    return """<details class="kc-kb-card">
  <summary>
    <span class="kc-kb-ttl"><span class="%s">%s</span>%s</span>
    <span class="kc-kb-meta">%s<span class="kc-kb-age">%s</span></span>
  </summary>
  <div class="kc-kb-kv">%s</div>
  <p class="kc-kb-why">%s</p>
  %s
</details>""" % (
        no_cls, _esc(card["no"]), _esc(card["title"]),
        "".join(meta), _esc(_age(card["updated_at"], now).replace("数据年龄：", "")),
        kv, _esc(card["why"] or "正本没写判据 / 下一步"),
        link,
    )


def _lane(lane, now=None):
    """一列泳道：列头（名字 + 计数）+ 卡流。空列也留着，让人看见这一格确实没人。"""
    body = "".join(_card(c, now) for c in lane["cards"])
    if not body:
        body = '<p class="kc-kb-empty">这一格没有票</p>'
    kind = lane.get("kind", "chain")
    return """<div class="kc-kb-col kc-kb-col--%(kind)s" data-stage="%(key)s">
  <div class="kc-kb-head"><span class="kc-kb-name">%(label)s</span><span class="kc-kb-cnt">%(count)d</span></div>
  <div class="kc-kb-cards">%(body)s</div>
</div>""" % {"kind": _esc(kind), "key": _esc(lane["key"]), "label": _esc(lane["label"]),
            "count": lane["count"], "body": body}


def _flow(snap):
    """票→run→门→发货 五步链路 SVG，标出当前卡点。只由 figures 出图。"""
    kpi = snap.get("kpi") or {}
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
    spot = _spot(snap)
    if spot:
        idx = STAGE_POS.get(spot[0])
        if idx is not None:
            parts.append(figures.badge("当前 %s 张" % spot[1], "security", xs[idx], y + node_h + 8, 96))
    kinds = []
    for _, _, kind in STAGES:
        if kind not in kinds:
            kinds.append(kind)
    parts.append(figures.legend(kinds=kinds, x=20, y=144,
                                labels={"backend": "排队等槽", "cloud": "施工中", "security": "审查口",
                                        "database": "待发货", "external": "已收尾"}))
    parts.append("</svg>")
    return "".join(parts)


def _spot(snap):
    """当前卡在哪一步：主链上票最多的一格（已收尾不算卡点）。"""
    best = None
    for lane in snap.get("lanes") or []:
        if lane["key"] == "closed" or not lane["count"]:
            continue
        if best is None or lane["count"] > best[2]:
            best = (lane["key"], lane["count"], lane["count"])
    return best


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
  var API = window.KAI_CONSOLE_API || "http://127.0.0.1:8892";
  var FALLBACK = "python apps/skills/board/scripts/refresh_if_dirty.py --repo-root . --config boards/kai-mode/board.config.json --max-age 30";
  function say(text) { out.textContent = text; }
  function isLive() { return location.port === "8892"; }
  function link(url) {
    var a = document.createElement("a");
    a.className = "kc-kb-link"; a.href = url; a.target = "_blank"; a.rel = "noopener";
    a.textContent = url; out.appendChild(document.createTextNode(" ")); out.appendChild(a);
  }
  btn.addEventListener("click", function () {
    btn.disabled = true;
    say("正在请聚合服务重采……");
    fetch(API + "/api/refresh", {cache: "no-store"})
      .then(function (resp) {
        if (!resp.ok) { throw new Error("HTTP " + resp.status); }
        return resp.json();
      })
      .then(function (data) {
        if (data.refreshed === false && data.next_allowed_in) {
          say("刷新太频繁（60 秒限流）：还要等 " + data.next_allowed_in + " 秒；急用就手动跑 " + FALLBACK); return;
        }
        if (data.ok === false) {
          say("重采失败：" + (data.detail || data.reason || "聚合服务没给原因") + "；手动跑 " + FALLBACK); return;
        }
        if (isLive()) { say("已重采，按新数据重载本页……"); location.reload(); return; }
        say("已重采完成。本页是静态产物，数据定格在构建时刻；看实时读数请开："); link(API + "/console");
      })
      .catch(function (err) {
        say("聚合服务没接上（8892 不在线）：" + err.message + "。先跑 wscript engine\\\\console\\\\kai-console-8892.vbs，或手动跑 " + FALLBACK);
      })
      .then(function () { btn.disabled = false; });
  });

  var rbtn = document.getElementById("kc-restart");
  if (!rbtn) return;
  rbtn.addEventListener("click", function () {
    rbtn.disabled = true;
    say("正在重启聚合服务（8892）……");
    fetch(API + "/api/restart", {cache: "no-store"})
      .then(function (resp) { return resp.json(); })
      .then(function (data) {
        say(data.ok ? "服务已收到重启指令，正在等它回来……" : "重启没被接（" + (data.error || "没给原因") + "）");
        var tries = 0;
        var timer = setInterval(function () {
          tries += 1;
          fetch(API + "/health", {cache: "no-store"})
            .then(function (r) { return r.json(); })
            .then(function (h) {
              if (h && h.ok) {
                clearInterval(timer);
                say("服务回来了，重载页面……");
                if (isLive()) { location.reload(); }
              }
            })
            .catch(function () {});
          if (tries > 40) {
            clearInterval(timer);
            say("等太久（约 20 秒）没等到服务回来：手动跑 wscript engine\\\\console\\\\kai-console-8892.vbs");
          }
        }, 500);
      })
      .catch(function (err) { say("重启没发出去：" + err.message); })
      .then(function () { rbtn.disabled = false; });
  });
})();
"""


def render(ctx):
    root = (ctx or {}).get("root")
    snap, why = boardfeed.read_board(root)
    if snap is None:
        return """
<section class="kc-pane" id="pane-board" role="tabpanel" aria-labelledby="tab-board" tabindex="0">
  <div class="kai-card kai-card--plain">
    <h2>看板</h2>
    <p class="kc-miss">本项不提供（%s）</p>
    <p class="kai-label">一句话修：<code>python apps/skills/board/scripts/refresh_if_dirty.py --repo-root . --config boards/kai-mode/board.config.json --max-age 30</code></p>
  </div>
</section>""" % _esc(why)

    board = snap.get("board") or {}
    now = (ctx or {}).get("built_at")
    age = _age(snap.get("generated_at"), now)

    # KPI 条：正面数字 + 主链各格计数，全部来自 v_flight 现算，不抄摘要面
    kpi_rows = [("全部票", snap["total"]), ("在办", snap["open_total"]),
                ("已收尾", snap["closed_total"])]
    kpi_rows += [(lane["label"], lane["count"]) for lane in snap["lanes"] if lane["key"] != "closed"]
    stats = "".join(
        '<div class="kai-card kai-card--plain kc-stat"><span class="kai-label">%s</span>'
        '<p><strong>%s</strong></p><span class="kai-chip">%s</span></div>'
        % (_esc(label), _esc(value), _esc(age)) for label, value in kpi_rows)

    chain_html = "".join(_lane(lane, now) for lane in snap["lanes"])
    off_html = "".join(_lane(lane, now) for lane in snap["off_lanes"])
    off_block = ""
    if off_html:
        off_block = """
  <div class="kai-card kai-card--plain">
    <h2>离链：不在正流程里的票 %s</h2>
    <p class="kai-label">可领、已派未动、挡住、停滞、残留分支都算离链；单列出来，不混进五步链。</p>
    <div class="kc-kb-board kc-kb-board--off">%s</div>
  </div>""" % (_chip("%d 张" % sum(l["count"] for l in snap["off_lanes"]), "miss"), off_html)

    to_ship = [c for lane in snap["lanes"] if lane["key"] == "to_ship" for c in lane["cards"]]
    to_ship_rows = [{"ticket": c["no"], "title": c["title"], "owner": c["owner"]} for c in to_ship]
    flying = [c for lane in snap["lanes"] if lane["key"] == "flying" for c in lane["cards"]]

    milestones = snap.get("milestones") or []
    ms_rows = []
    for m in milestones:
        total = m.get("total")
        done = m.get("done")
        pct = int(round(100.0 * (done or 0) / total)) if total else None
        ms_rows.append({"name": m.get("name") or "（未命名）", "done": done,
                        "total": total, "pct": ("%d%%" % pct) if pct is not None else "—"})

    degraded = snap.get("degraded") or []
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

    stage_hint = "、".join("%s %d" % (lane["label"], lane["count"]) for lane in snap["lanes"])

    return """
<section class="kc-pane" id="pane-board" role="tabpanel" aria-labelledby="tab-board" tabindex="0">
  <div class="kai-card kai-card--plain">
    <h2>%(title)s</h2>
    <p class="kai-label">%(subtitle)s｜%(stamp)s｜%(age)s</p>
    <p class="kai-label">%(direction)s</p>
    <p class="kai-label">正本 <code>%(db)s</code>（票全量 %(total)d 张）｜阶段配置 <code>%(cfg)s</code>｜分布：%(hint)s</p>
    <div class="kc-toolbar">
      <button class="kai-btn" type="button" id="kc-refresh">立即刷新</button>
      <button class="kai-btn" type="button" id="kc-restart">重启服务</button>
      <a class="kai-btn" href="http://127.0.0.1:8892/console" target="_blank" rel="noopener">打开实时页</a>
      <span class="kai-label" id="kc-refresh-msg">刷新走聚合服务 8892 的 /api/refresh（60 秒限流）；实时页按仓内现状现构建，静态产物里的数据定格在构建时刻。</span>
    </div>
  </div>
  <div class="kai-cards kc-stats">%(stats)s</div>
  <div class="kai-card kai-card--plain">
    <h2>任务看板 %(chain)s</h2>
    <p class="kai-label">五步链一格一列，票卡点开看判据与来源；列头数字是这一格现算的张数，不是抄来的摘要。</p>
    <div class="kc-kb-board">%(chain_html)s</div>
  </div>
  %(off_block)s
  <div class="kai-card kai-card--plain">
    <h2>施工中 %(flying)s</h2>
    %(flying_html)s
  </div>
  <div class="kai-card kai-card--plain">
    <h2>待发货 %(toship)s</h2>
    %(toship_html)s
  </div>
  <div class="kai-card kai-card--plain">
    <h2>里程碑进度</h2>
    %(ms_html)s
  </div>
  <div class="kai-card kai-card--plain">
    <h2>当前卡在哪一步</h2>
    %(flow)s
  </div>
  %(degraded)s
</section>
<script>%(js)s</script>""" % {
        "title": _esc(board.get("title") or "kai-mode 任务看板"),
        "subtitle": _esc(board.get("subtitle") or "看板分区重做版"),
        "stamp": _esc(snap.get("generated_at") or "正本没写采集时间"),
        "age": _esc(age),
        "direction": _esc(snap.get("direction") or "正本没给方向建议"),
        "db": _esc(snap["source"]),
        "cfg": _esc(snap["config_source"]),
        "total": snap["total"],
        "hint": _esc(stage_hint),
        "stats": stats,
        "chain": _chip("%d 张在链上" % sum(l["count"] for l in snap["lanes"]), "miss"),
        "chain_html": chain_html,
        "off_block": off_block,
        "flying": _chip("%d 张" % len(flying), "miss" if not flying else ""),
        "flying_html": "".join(_card(c, now) for c in flying) or
                       '<p class="kc-miss">当前没有在施工的票（正本 flying=0）</p>',
        "toship": _chip("%d 张" % len(to_ship), "miss" if not to_ship else ""),
        "toship_html": _rows(to_ship_rows, (("ticket", "票"), ("title", "标题"), ("owner", "承接")),
                             "当前没有待发货的票（正本 to_ship=0）"),
        "ms_html": _rows(ms_rows, (("name", "里程碑"), ("done", "已收"), ("total", "总数"), ("pct", "完成")),
                         "本项不提供（正本没有里程碑）"),
        "flow": _flow(snap),
        "degraded": degraded_html,
        "js": REFRESH_JS,
    }
