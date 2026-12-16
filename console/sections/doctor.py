"""体检分区（T16）：红／黄／绿三色分明，逐项对齐 doctor，不静默过滤。

口径：
1. 只读聚合服务 8892 的 /api/doctor（它自带 TTL 缓存），页面不直接跑 doctor；
2. 每组给出总数／红／黄／通过，红项与黄项都能展开看细目与一句话修；
3. 服务不通就说「体检读数取不到」并给终端命令，绝不把「没读到」画成「全绿」。
"""

import json
import urllib.error
import urllib.request

ID = "doctor"
LABEL = "体检"

API = "http://127.0.0.1:8892"
TIMEOUT = 90.0

STATUS_STYLE = {
    "fail": ("红", "kc-dot--red"),
    "skip": ("黄", "kc-dot--yellow"),
    "ok": ("绿", "kc-dot--green"),
}

FIX_RULES = (
    ("ui-scale", "python scripts/build_ui.py --check"),
    ("ui-", "python scripts/build_ui.py --check"),
    ("plugin-check", "python scripts/plugin-check.py --bump"),
    ("package-layout", "在 manifests/package-layout.json 的 repo_only 里补登记该项"),
    ("payload-", "看 detail 指向的清单文件补齐引用"),
    ("handoff", "补 handoff frontmatter 六字段（date／from／to／scope／status／next）"),
    ("skill-tests", "python -m pytest scripts -q（要跑全量技能测试时加 --with-tests）"),
    ("install-", "核对 tools 正本仓的安装源与 marker"),
    ("registry", "改 registry.json 后重跑 python scripts/doctor.py"),
)


def _esc(text):
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _fix_for(check_id):
    for key, cmd in FIX_RULES:
        if str(check_id).startswith(key):
            return cmd
    return "python scripts/doctor.py（看该 id 的 detail 再对症改）"


def _fetch():
    try:
        with urllib.request.urlopen(API + "/api/doctor", timeout=TIMEOUT) as resp:
            return json.loads(resp.read().decode("utf-8")), ""
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", "ignore")[:160]
        except Exception:
            body = ""
        return None, "体检读数取不到（HTTP %s）%s" % (exc.code, body)
    except Exception as exc:
        return None, "体检读数取不到（%s 不在线）：%s" % (API, str(exc)[:90])


def _age_text(payload):
    parts = []
    if payload.get("checked_at"):
        parts.append("体检时间 %s" % str(payload["checked_at"]).replace("T", " "))
    cached = payload.get("cached")
    if cached is True:
        # 只写「来自缓存」，不写「N 秒前」：相对秒数每次渲染都在变，同一份读数
        # 两次构建就会产出不同字节，产物幂等（对比提交版）当场误报。
        parts.append("读数来自服务缓存")
    elif cached is False:
        parts.append("读数刚跑过，耗时 %s 秒" % payload.get("run_seconds"))
    if payload.get("ttl_seconds") is not None:
        parts.append("缓存 %s 秒" % payload["ttl_seconds"])
    return "｜".join(str(p) for p in parts)


def render(ctx):
    payload, err = _fetch()
    if payload is None:
        return """
<section class="kc-pane" id="pane-doctor" role="tabpanel" aria-labelledby="tab-doctor" tabindex="0">
  <div class="kai-card kai-card--plain">
    <h2>体检 %s</h2>
    <p class="kc-miss">%s</p>
    <p class="kai-label">读数取不到就是取不到，不画成全绿。终端里自己跑：<code>python scripts/doctor.py</code>
    （要机器读数就加 <code>--json</code>）；聚合服务在 8892，起法见 <code>engine/console/kai-console-8892.vbs</code>。</p>
  </div>
</section>""" % ('<span class="kai-chip kc-chip--miss">不提供</span>', _esc(err))

    groups = payload.get("groups") or {}
    total = payload.get("total") or 0
    red = yellow = green = 0
    body_parts = []
    for key, grp in groups.items():
        items = grp.get("items") or []
        g_red = sum(1 for i in items if i.get("status") == "fail")
        g_yellow = sum(1 for i in items if i.get("status") == "skip")
        g_green = sum(1 for i in items if i.get("status") == "ok")
        red += g_red
        yellow += g_yellow
        green += g_green
        rows = []
        for item in items:
            label, dot = STATUS_STYLE.get(item.get("status"), ("未标", "kc-dot--yellow"))
            detail = item.get("detail") or "该项没写说明"
            open_attr = " open" if item.get("status") != "ok" else ""
            rows.append(
                '<tr><td><span class="%s" aria-hidden="true"></span>%s</td><td><code>%s</code></td>'
                '<td><details class="kc-src"%s><summary>%s</summary>'
                '<p class="kai-label">一句话修：<code>%s</code></p></details></td></tr>'
                % (dot, label, _esc(item.get("id")), open_attr,
                   _esc(detail if len(detail) <= 46 else detail[:46] + "…"),
                   _esc(_fix_for(item.get("id"))))
            )
        head_cls = "kc-dot--red" if g_red else ("kc-dot--yellow" if g_yellow else "kc-dot--green")
        body_parts.append("""
  <div class="kai-card kai-card--plain">
    <h2><span class="%s" aria-hidden="true"></span>%s</h2>
    <p class="kai-label">共 %s 项｜红 %s｜黄 %s｜绿 %s</p>
    <table class="kai-table"><thead><tr><th>状态</th><th>项</th><th>说明与修法</th></tr></thead>
    <tbody>%s</tbody></table>
  </div>""" % (head_cls, _esc(grp.get("title") or key), grp.get("total", len(items)),
               g_red, g_yellow, g_green, "".join(rows)))

    verdict_cls = "kc-dot--red" if red else "kc-dot--green"
    verdict = "红（%d 项要修）" % red if red else "绿（红项 0）"
    return """
<section class="kc-pane" id="pane-doctor" role="tabpanel" aria-labelledby="tab-doctor" tabindex="0">
  <div class="kai-card kai-card--plain">
    <h2><span class="%s" aria-hidden="true"></span>体检 %s</h2>
    <p class="kai-label">%s 项｜红 %s｜黄 %s｜绿 %s｜结论 %s</p>
    <p class="kai-label">%s</p>
    <p class="kai-label">红＝该跑没过；黄＝按条件跳过（附跳过原因，不算通过）；绿＝过了。
    页面只读聚合服务的缓存读数，不在这里真跑体检——要重跑在终端敲 <code>python scripts/doctor.py</code>。</p>
  </div>
%s
</section>""" % (verdict_cls, _esc(verdict), _esc(total), red, yellow, green,
                _esc(verdict), _esc(_age_text(payload)), "".join(body_parts))
