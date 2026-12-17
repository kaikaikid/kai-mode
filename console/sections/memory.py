"""记忆分区（T15）：最近决策、记忆变更、可回溯原文三块，各自标可用性。

口径：
1. 只读 8888 记忆服务的既有端点（banks/…/stats、memories/list、audit-logs），不做语义检索、不写、不带令牌；
2. 服务不在线就直说「记忆服务未在线」并给一句话启动命令，绝不显示 0 冒充空库；
3. 高亮定位要令牌（T9 未批），这里降级为只读跳转，页面明示降级，令牌一律不进源码。
"""

import json
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

ID = "memory"
LABEL = "记忆"

MEMORY_API = "http://127.0.0.1:8888"
MEMORY_UI = "http://127.0.0.1:8889"
BANK = "kai-mode"
TIMEOUT = 4.0
DECISION_TYPES = ("decision", "decisions", "policy", "commitment")
RECENT_LIMIT = 8


def _esc(text):
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _age(stamp, now=None):
    if not stamp:
        return "数据年龄不明（服务没给写入时间）"
    try:
        when = datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except Exception:
        return "数据年龄不明（时间戳读不动）"
    if when.tzinfo is None:
        when = when.replace(tzinfo=timezone.utc)
    # 构建时刻由 ctx 注入（未注入时退回当前时间），同一份 ctx 重复构建字节一致；线上仍显示真实年龄。
    seconds = ((now or datetime.now(timezone.utc)) - when).total_seconds()
    if seconds < 0:
        return "数据年龄：写入时间在未来"
    if seconds < 90:
        return "数据年龄：%d 秒前" % int(seconds)
    if seconds < 5400:
        return "数据年龄：%d 分钟前" % int(seconds // 60)
    if seconds < 129600:
        return "数据年龄：%d 小时前" % int(seconds // 3600)
    return "数据年龄：%d 天前" % int(seconds // 86400)


def _get(path):
    """只读一次：返回 (data, err)。任何异常都转成一句话原因，不抛。"""
    url = MEMORY_API + path
    try:
        with urllib.request.urlopen(url, timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8")), ""
    except urllib.error.HTTPError as exc:
        return None, "记忆服务回了 HTTP %s（%s）" % (exc.code, path)
    except Exception as exc:
        return None, "记忆服务未在线（%s）：%s" % (MEMORY_API, str(exc)[:80])


def _bank():
    data, err = _get("/v1/default/banks")
    if data is None:
        return BANK, err
    rows = data.get("banks") or data.get("items") or []
    for row in rows:
        name = row.get("bank_id") or row.get("bid")
        if name == BANK:
            return BANK, ""
    if rows:
        first = rows[0].get("bank_id") or rows[0].get("bid")
        if first:
            return first, ""
    return BANK, "记忆服务里没有 %s 库" % BANK


def _badge(text, ok):
    cls = "kai-chip" if ok else "kai-chip kc-chip--miss"
    return '<span class="%s">%s</span>' % (cls, _esc(text))


def _collect():
    bank, err = _bank()
    if err:
        return {"online": False, "err": err, "bank": BANK}
    stats, stats_err = _get("/v1/default/banks/%s/stats" % urllib.parse.quote(bank))
    recent, recent_err = _get("/v1/default/banks/%s/memories/list?limit=%d"
                              % (urllib.parse.quote(bank), RECENT_LIMIT))
    audit, audit_err = _get("/v1/default/banks/%s/audit-logs?limit=5" % urllib.parse.quote(bank))
    return {
        "online": True, "err": "", "bank": bank,
        "stats": stats, "stats_err": stats_err,
        "recent": recent, "recent_err": recent_err,
        "audit": audit, "audit_err": audit_err,
    }


def _recent_rows(data):
    items = (data or {}).get("memories") or (data or {}).get("items") or (data or {}).get("data") or []
    rows = []
    for it in items:
        text = (it.get("text") or "").strip().replace("\n", " ")
        if len(text) > 60:
            text = text[:60] + "…"
        doc = it.get("document_id") or ""
        chunk = it.get("chunk_id") or it.get("id") or ""
        link = ("%s/?bank=%s&document=%s" % (MEMORY_UI, urllib.parse.quote(BANK),
                                            urllib.parse.quote(str(doc)))) if doc else MEMORY_UI
        rows.append({
            "text": text or "（这条没写正文）",
            "fact_type": it.get("fact_type") or "未标类型",
            "date": (it.get("date") or it.get("occurred_start") or it.get("mentioned_at") or "")[:19],
            "doc": doc or "（无出处文档）",
            "chunk": chunk,
            "link": link,
        })
    return rows


def render(ctx):
    snap = _collect()
    head = """
<div class="kai-card kai-card--plain">
  <h2>记忆</h2>
  <p class="kai-label">记忆服务 %s（库 %s）｜可回溯原文入口 %s｜本分区只读，不做语义检索、不写、不代做高亮定位。</p>
</div>""" % (_esc(MEMORY_API), _esc(snap.get("bank") or BANK), _esc(MEMORY_UI))

    if not snap.get("online"):
        return """
<section class="kc-pane" id="pane-memory" role="tabpanel" aria-labelledby="tab-memory" tabindex="0">
%s
  <div class="kai-card kai-card--plain">
    <h2>最近决策 %s</h2>
    <p class="kc-miss">本项不提供（%s）</p>
  </div>
  <div class="kai-card kai-card--plain">
    <h2>记忆变更 %s</h2>
    <p class="kc-miss">本项不提供（记忆服务未在线，读不到写入与整合状态）</p>
    <p class="kai-label">一句话修：<code>python engine/memory/hindsight/ui-server.py</code> 或按引擎自带启动脚本起 8888。</p>
  </div>
  <div class="kai-card kai-card--plain">
    <h2>可回溯原文 %s</h2>
    <p class="kc-miss">本项不提供（库里读不到条目，就没有能回溯的原文）</p>
  </div>
</section>""" % (head, _badge("不提供", False), _esc(snap.get("err")),
                _badge("不提供", False), _badge("不提供", False))

    stats = snap.get("stats") or {}
    recent = _recent_rows(snap.get("recent"))
    decisions = [r for r in recent if str(r["fact_type"]).lower() in DECISION_TYPES]
    decision_block = decisions or recent
    decision_ok = bool(decision_block)

    stat_rows = []
    if stats:
        types = stats.get("nodes_by_fact_type") or {}
        # 顺序必须定死：正本给的是 dict，按条数降序、键名升序取前六，构建才幂等。
        picked = sorted(types.items(), key=lambda kv: (-(kv[1] or 0), str(kv[0])))[:6]
        type_text = "、".join("%s %s" % (k, v) for k, v in picked) or "服务没给类型分布"
        stat_rows = [
            ("记忆条目", stats.get("total_nodes"), ""),
            ("文档", stats.get("total_documents"), ""),
            ("观测", stats.get("total_observations"), ""),
            ("待处理操作", stats.get("pending_operations"), ""),
            ("失败操作", stats.get("failed_operations"), ""),
            ("最近写入", stats.get("last_memory_write_at"), _age(stats.get("last_memory_write_at"), (ctx or {}).get("built_at"))),
            ("最近整合", stats.get("last_consolidated_at"), _age(stats.get("last_consolidated_at"), (ctx or {}).get("built_at"))),
        ]
        stat_rows.append(("类型分布", type_text, ""))

    def _val(value):
        if value in (None, ""):
            return '<span class="kc-miss">本项不提供</span>'
        return _esc(value)

    stat_html = "".join(
        "<tr><td>%s</td><td>%s</td><td>%s</td></tr>" % (_esc(k), _val(v), _esc(age))
        for k, v, age in stat_rows
    ) or '<tr><td colspan="3" class="kc-miss">本项不提供（%s）</td></tr>' % _esc(
        snap.get("stats_err") or "服务没给统计")

    audit = snap.get("audit") or {}
    audit_total = audit.get("total")
    audit_html = '<p class="kc-miss">本项不提供（%s）</p>' % _esc(snap.get("audit_err")) \
        if snap.get("audit_err") else (
            '<p class="kai-label">审计日志 %s 条（该库未开启审计，变更看上面的写入与整合时间）。</p>'
            % _esc(audit_total if audit_total is not None else "本项不提供"))

    if decision_ok:
        rows = "".join(
            '<tr><td>%s</td><td>%s</td><td>%s</td><td><a href="%s">%s</a>'
            '<details class="kc-src"><summary>chunk</summary><code>%s</code></details></td></tr>'
            % (_esc(r["text"]), _esc(r["fact_type"]), _esc(r["date"] or "未标日期"),
               _esc(r["link"]), _esc(r["doc"]), _esc(r["chunk"]))
            for r in decision_block
        )
        decision_html = ('<table class="kai-table"><thead><tr><th>内容</th><th>类型</th>'
                         '<th>日期</th><th>原文出处</th></tr></thead><tbody>%s</tbody></table>' % rows)
        decision_badge = _badge("可用", True)
    else:
        decision_html = '<p class="kc-miss">本项不提供（%s）</p>' % _esc(
            snap.get("recent_err") or "库里没有可展示的条目")
        decision_badge = _badge("不提供", False)

    return """
<section class="kc-pane" id="pane-memory" role="tabpanel" aria-labelledby="tab-memory" tabindex="0">
%s
  <div class="kai-card kai-card--plain">
    <h2>最近决策 %s</h2>
    <p class="kai-label">按最近写入取 %d 条；没有决策类标记的条目时，如实退回展示最近条目并注明。</p>
    %s
  </div>
  <div class="kai-card kai-card--plain">
    <h2>记忆变更 %s</h2>
    <table class="kai-table"><thead><tr><th>项</th><th>读数</th><th>数据年龄</th></tr></thead>
    <tbody>%s</tbody></table>
    %s
  </div>
  <div class="kai-card kai-card--plain">
    <h2>可回溯原文 %s</h2>
    <p class="kai-label">点出处跳到记忆服务的原文页（只读）。高亮定位要写动作令牌，令牌这版没批（T9 未放行），
    所以本分区只做跳转、不代做定位，令牌不出现在本页任何位置。</p>
    <p class="kai-label">降级说明：%s</p>
  </div>
</section>""" % (
        head,
        decision_badge, RECENT_LIMIT, decision_html,
        _badge("可用" if stat_rows else "不提供", bool(stat_rows)), stat_html, audit_html,
        _badge("降级为只读跳转", True),
        _esc("原定「可逆高亮定位」需聚合服务令牌；T9（8891 bank 代理 + 写动作令牌）未放行，按票面降级为只读跳转。"),
    )
