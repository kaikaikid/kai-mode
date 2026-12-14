"""单文件外壳：顶栏／分区切换／主题由 ui/kai-ui.js 与 ui/tokens.css 提供，页面不手写壳。

产物是一个自包含 HTML：tokens.css 与 kai-ui.js 在构建期内联，不引外链、不依赖相对路径，
因此既能 file:// 直开，也能整份发布为 artifact。

分区插槽：四个 section 由 console/sections/*.py 各自 render(ctx)，本文件只负责汇集与切换。
"""

import hashlib
import os

from . import home
from . import facts as F
from .sections import REGISTRY

# 页面级补充样式：只做布局与显隐，视觉一律吃 tokens 的 kai-* 组件类。
PAGE_CSS = """
.kc-bar { justify-content: flex-start; flex-wrap: wrap; margin: 0 0 var(--sp-3); }
.kai-tab[aria-selected="true"] { background: var(--paper); color: var(--ink); box-shadow: var(--shadow-float); }
.kc-pane { display: none; }
.kc-pane.is-on { display: block; }
.kc-home { display: grid; grid-template-rows: minmax(0, 1fr) auto auto auto;
  gap: var(--sp-3); height: calc(100vh - 200px); min-height: 420px; overflow: hidden; }
.kc-panorama { margin: 0; display: flex; align-items: center; justify-content: center; min-height: 0; }
.kc-panorama svg { width: 100%; height: 100%; max-height: 100%; }
.kc-stats { grid-template-columns: repeat(4, minmax(0, 1fr)); gap: var(--sp-3); }
.kc-advice { display: flex; align-items: center; gap: var(--sp-2); margin: 0; }
.kc-stamp { margin: 0; }
.kc-foot { margin-top: var(--sp-4); display: flex; flex-wrap: wrap; gap: var(--sp-2); align-items: center; }
.kc-degrade { margin-top: var(--sp-3); }

/* 三色状态点：红＝失败、黄＝跳过、绿＝通过；颜色一律吃 tokens，不写死。 */
.kc-dot { display: inline-block; width: .62em; height: .62em; border-radius: 50%;
  margin-right: .45em; vertical-align: middle; background: var(--ink-28); }
.kc-dot--red { background: var(--wine); }
.kc-dot--yellow { background: var(--ochre); }
.kc-dot--green { background: var(--olive); }

/* 取不到数据的统一样子：说清楚，不冒充零值。 */
.kc-miss { color: var(--ink-55); font-style: italic; margin: var(--sp-1) 0; }
.kc-chip--miss { border-style: dashed; color: var(--ink-55); }
.kc-src { display: inline; }
.kc-src > summary { cursor: pointer; color: var(--ink-72); }
.kc-src > summary:hover { color: var(--ink); }

/* 服务台：每个服务一行，状态由本页探活填，命令可复制。 */
.kc-svc-list { list-style: none; margin: var(--sp-2) 0; padding: 0; display: grid; gap: var(--sp-2); }
.kc-svc-row { display: flex; flex-wrap: wrap; align-items: baseline; gap: var(--sp-2);
  padding: var(--sp-1) 0; border-bottom: 1px dashed var(--line); }
.kc-svc-row:last-child { border-bottom: 0; }
.kc-svc-name { font-weight: 600; }
.kc-svc-state[data-state="ok"] { color: var(--olive); }
.kc-svc-state[data-state="miss"] { color: var(--wine); }
.kc-svc-state[data-state="wait"] { color: var(--ink-55); }
.kc-svc-row code { font-family: var(--font-mono); font-size: var(--fs-meta);
  background: var(--soft); padding: 2px 6px; border-radius: var(--r-input); }

/* 任务看板泳道：五步链一格一列，卡流各自滚动，票卡点开看判据与来源。
   色值一律吃 tokens，字号一律用 --fs-*（ui 门禁按这条口径扫产物）。 */
.kc-kb-board { display: flex; gap: var(--sp-3); align-items: flex-start; overflow-x: auto;
  padding: var(--sp-1) var(--sp-1) var(--sp-3); scroll-snap-type: x proximity; scrollbar-gutter: stable; }
.kc-kb-col { flex: 0 0 17rem; min-width: 15rem; max-width: 20rem; display: flex; flex-direction: column;
  max-height: clamp(20rem, 58vh, 44rem); background: var(--soft); border-radius: var(--r-card);
  scroll-snap-align: start; }
.kc-kb-col--off { background: var(--paper); border: 1px dashed var(--line); }
.kc-kb-head { display: flex; align-items: center; justify-content: space-between; gap: var(--sp-2);
  padding: var(--sp-2) var(--sp-3); border-bottom: 1px solid var(--line); }
.kc-kb-name { font-size: var(--fs-label); font-weight: 600; letter-spacing: .04em; color: var(--ink-72); }
.kc-kb-cnt { font-size: var(--fs-meta); font-variant-numeric: tabular-nums; color: var(--ink-55);
  background: var(--paper); border-radius: var(--r-input); padding: 1px var(--sp-2); }
.kc-kb-cards { flex: 1; min-height: 4rem; overflow-y: auto; overscroll-behavior: contain;
  padding: var(--sp-2) var(--sp-2) var(--sp-3); }
.kc-kb-card { margin: 0 0 var(--sp-1); padding: var(--sp-2) var(--sp-3); background: var(--paper);
  border: 1px solid var(--line); border-radius: var(--r-inner); box-shadow: var(--shadow-float); }
.kc-kb-card:hover { border-color: var(--ink-28); }
.kc-kb-card > summary { display: block; list-style: none; cursor: pointer; }
.kc-kb-card > summary::-webkit-details-marker { display: none; }
.kc-kb-ttl { display: block; font-size: var(--fs-body); line-height: 1.45; color: var(--ink); }
.kc-kb-no { margin-right: var(--sp-1); font-family: var(--font-mono); font-size: var(--fs-meta);
  font-weight: 600; color: var(--wine); }
.kc-kb-no--miss { color: var(--ink-42); font-style: italic; }
.kc-kb-meta { display: flex; flex-wrap: wrap; align-items: center; gap: var(--sp-1);
  margin-top: var(--sp-1); font-size: var(--fs-meta); color: var(--ink-55); }
.kc-kb-own { font-weight: 600; color: var(--ink); }
.kc-kb-msl, .kc-kb-tag { padding: 0 6px; border: 1px solid var(--line); border-radius: var(--r-input); }
.kc-kb-age { margin-left: auto; font-variant-numeric: tabular-nums; }
.kc-kb-kv { display: grid; grid-template-columns: 4.5rem minmax(0, 1fr); gap: 2px var(--sp-2);
  margin-top: var(--sp-2); padding-top: var(--sp-2); border-top: 1px dashed var(--line);
  font-size: var(--fs-meta); }
.kc-kb-k { color: var(--ink-55); }
.kc-kb-v { color: var(--ink-72); overflow-wrap: anywhere; }
.kc-kb-why { margin: var(--sp-1) 0 0; font-size: var(--fs-meta); color: var(--ink-55); line-height: 1.45; }
.kc-kb-link { font-size: var(--fs-meta); color: var(--wine); }
.kc-kb-empty { margin: 0; padding: var(--sp-2); font-size: var(--fs-meta); color: var(--ink-42); font-style: italic; }

/* 键盘可达：所有可聚焦元素都要看得见描边。 */
a:focus-visible, button:focus-visible, summary:focus-visible,
[tabindex]:focus-visible, input:focus-visible, select:focus-visible {
  outline: 2px solid var(--wine); outline-offset: 2px; border-radius: var(--r-input);
}
.kai-tab:focus-visible { outline-offset: 3px; }

/* 动效降级：连 SVG 里的动画与过渡一起停，不只是 CSS 过渡。 */
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after {
    animation-duration: .001ms !important; animation-iteration-count: 1 !important;
    transition-duration: .001ms !important; scroll-behavior: auto !important;
  }
  svg animate, svg animateTransform, svg animateMotion { display: none; }
  svg[class], .kc-panorama svg * { animation: none !important; transition: none !important; }
  .kai-tab, .kai-card { transition: none !important; }
}

@media (max-width: 900px) {
  .kc-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .kc-kb-col { flex-basis: 15rem; max-height: 60vh; }
  .kc-home { height: auto; min-height: 0; overflow: visible; }
  .kc-panorama svg { height: auto; }
  .kc-bar { gap: var(--sp-1); }
  .kai-card { overflow-x: auto; }
  .kai-table { min-width: 32rem; }
  .kc-svc-row code { width: 100%; }
}
"""

# 分区切换：纯原生、零依赖。键盘 ←/→/Home/End 可用，选中态写 aria-selected（T17 无障碍基础）。
PAGE_JS = """
(function () {
  var API = "%(api)s";
  window.KAI_CONSOLE_API = API;
  var tabs = [].slice.call(document.querySelectorAll(".kc-bar .kai-tab"));
  var panes = [].slice.call(document.querySelectorAll(".kc-pane"));
  function show(id, focus) {
    tabs.forEach(function (t) {
      var on = t.getAttribute("data-pane") === id;
      t.setAttribute("aria-selected", on ? "true" : "false");
      t.setAttribute("tabindex", on ? "0" : "-1");
      if (on && focus) t.focus();
    });
    panes.forEach(function (p) {
      p.classList.toggle("is-on", p.id === "pane-" + id);
    });
    if (history.replaceState) history.replaceState(null, "", "#" + id);
  }
  tabs.forEach(function (t, i) {
    t.addEventListener("click", function () { show(t.getAttribute("data-pane"), false); });
    t.addEventListener("keydown", function (ev) {
      var k = ev.key, next = -1;
      if (k === "ArrowRight") next = (i + 1) %% tabs.length;
      else if (k === "ArrowLeft") next = (i - 1 + tabs.length) %% tabs.length;
      else if (k === "Home") next = 0;
      else if (k === "End") next = tabs.length - 1;
      if (next < 0) return;
      ev.preventDefault();
      show(tabs[next].getAttribute("data-pane"), true);
    });
  });
  var want = (location.hash || "").replace("#", "");
  if (want && document.getElementById("pane-" + want)) show(want, false);

  // 服务探活：只打 /health，跨源被拒或服务没起都写「读不到」，不写 0。
  function probe(row) {
    var url = row.getAttribute("data-health");
    var state = row.querySelector(".kc-svc-state");
    if (!url || !state) return;
    var done = false;
    function settle(text, kind) {
      if (done) return;
      done = true;
      state.textContent = text;
      state.setAttribute("data-state", kind);
    }
    var mode = row.getAttribute("data-mode") || "health";
    var timer = setTimeout(function () { settle("读不到（探活超时）", "miss"); }, 3000);
    if (!window.fetch) { clearTimeout(timer); settle("读不到（这个浏览器不支持 fetch）", "miss"); return; }
    fetch(url, { mode: mode === "opaque" ? "no-cors" : "cors", cache: "no-store" }).then(function (resp) {
      clearTimeout(timer);
      if (mode === "opaque") { settle("在线（端口通，响应不跨源可读）", "ok"); }
      else if (resp.ok) { settle("在线", "ok"); }
      else { settle("读不到（HTTP " + resp.status + "）", "miss"); }
    }).catch(function (err) {
      clearTimeout(timer);
      settle("读不到（未在线，或浏览器拒绝了这次跨源探测）", "miss");
    });
  }
  [].slice.call(document.querySelectorAll(".kc-svc-row")).forEach(probe);

  // 页面自己的错不吞：把它写到页面上，让人看得见。
  var box = document.getElementById("kc-err");
  function boom(msg) {
    if (!box) return;
    box.hidden = false;
    box.textContent = "页面脚本报错：" + msg;
  }
  window.addEventListener("error", function (ev) { boom(ev.message || "未知错误"); });
  window.addEventListener("unhandledrejection", function (ev) {
    boom((ev.reason && ev.reason.message) || String(ev.reason));
  });
})();
"""


# 源码指纹：管「代码改没改」，不管「正本数据刷没刷新」。
# 正本自己会动（看板每 10 分钟一刷、体检读数带缓存），拿全文字节比新鲜度只会误报；
# 指纹只算构建逻辑与静态资源，数据差异交给数据自己的判据。
DIGEST_TARGETS = (("console", ".py"), ("ui", ".css"), ("ui", ".js"))


def source_digest(root):
    """返回构建源文件的 sha256 前 16 位，写进产物 meta，供 --check 与单测比对。"""
    h = hashlib.sha256()
    files = []
    for sub, ext in DIGEST_TARGETS:
        for dirpath, dirnames, filenames in os.walk(os.path.join(root, sub)):
            dirnames[:] = sorted(d for d in dirnames if d != "__pycache__")
            for name in sorted(filenames):
                if name.endswith(ext):
                    files.append(os.path.join(dirpath, name))
    for path in sorted(files):
        rel = os.path.relpath(path, root).replace(os.sep, "/")
        h.update(rel.encode("utf-8"))
        with open(path, "rb") as fh:
            h.update(fh.read())
    return h.hexdigest()[:16]


def _read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def _tabs():
    out = ['<nav class="kai-tabs kc-bar" role="tablist" aria-label="中控台分区">',
           '<button class="kai-tab" type="button" role="tab" id="tab-home" data-pane="home" '
           'aria-controls="pane-home" aria-selected="true" tabindex="0">总览</button>']
    for mod in REGISTRY:
        out.append('<button class="kai-tab" type="button" role="tab" id="tab-%s" data-pane="%s" '
                   'aria-controls="pane-%s" aria-selected="false" tabindex="-1">%s</button>'
                   % (mod.ID, mod.ID, mod.ID, mod.LABEL))
    out.append("</nav>")
    return "\n".join(out)


def build_document(root, ctx=None):
    """返回单文件 HTML 全文。同一份事实快照重复构建得到同一字节流（幂等）。"""
    ctx = ctx or {"facts": F.read_facts(root), "root": root}
    tokens = _read(os.path.join(root, "ui", "tokens.css"))
    ui_js = _read(os.path.join(root, "ui", "kai-ui.js"))
    panes = "\n".join(mod.render(ctx) for mod in REGISTRY)
    slug = ", ".join(m.ID for m in REGISTRY)
    digest = source_digest(root)
    return """<!doctype html>
<html lang="zh-CN" data-kai-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>kai-mode 中控台</title>
<meta name="kai-api" content="%(api)s">
<meta name="kai-sections" content="home, %(slug)s">
<meta name="kai-build-digest" content="%(digest)s">
<meta name="description" content="手册、看板、记忆、体检四个分区收在一页；数字来自各自正本，取不到就说取不到。">
<style>
%(tokens)s
</style>
<style>
%(page_css)s
</style>
</head>
<body>
<div data-kai-shell data-kai-active="console">
%(tabs)s
%(home)s
%(panes)s
%(svc)s
<footer class="kc-foot">
  <span class="kai-chip">数据快照 %(snapshot)s</span>
  <span class="kai-label">聚合服务 %(api)s（取不到时各分区给一句话命令，不显示零值）</span>
</footer>
</div>
<script>
%(ui_js)s
</script>
<script>
%(page_js)s
</script>
</body>
</html>
""" % {
        "api": F.API_BASE,
        "slug": slug,
        "digest": digest,
        "tokens": tokens,
        "page_css": PAGE_CSS,
        "tabs": _tabs(),
        "home": home.render(ctx),
        "panes": panes,
        "svc": _svc(),
        "snapshot": _snap(ctx),
        "ui_js": ui_js,
        "page_js": PAGE_JS % {"api": F.API_BASE},
    }


# 服务台：谁在线、谁没起、起它敲哪一行。探活靠浏览器 fetch，读不到就如实写读不到。
SERVICES = (
    {
        "port": 8892,
        "name": "聚合服务",
        "role": "中控台四个分区的读数都过它",
        "mode": "health",
        "url": "http://127.0.0.1:8892/health",
        "cmd": "wscript engine\\console\\kai-console-8892.vbs",
    },
    {
        "port": 8791,
        "name": "看板实时服务",
        "role": "看板页的实时面板",
        "mode": "opaque",
        "url": "http://127.0.0.1:8791/",
        "cmd": "wscript scripts\\board_live_ensure.vbs",
    },
    {
        "port": 8888,
        "name": "记忆 API",
        "role": "记忆分区的三块状态",
        "mode": "health",
        "url": "http://127.0.0.1:8888/health",
        "cmd": "wscript engine\\memory\\hindsight\\启动记忆服务.vbs",
    },
    {
        "port": 8891,
        "name": "记忆控制台",
        "role": "记忆分区的只读跳转",
        "mode": "opaque",
        "url": "http://127.0.0.1:8891/",
        "cmd": "wscript engine\\memory\\hindsight\\kai-console.vbs",
    },
)


def _svc():
    rows = []
    for svc in SERVICES:
        rows.append(
            '<li class="kc-svc-row" data-health="%s" data-mode="%s">'
            '<span class="kc-dot" aria-hidden="true"></span>'
            '<span class="kc-svc-name">%s %s</span>'
            '<span class="kc-svc-state" data-state="wait">检测中…</span>'
            '<span class="kai-label">%s</span>'
            '<code>%s</code></li>'
            % (svc["url"], svc["mode"], svc["name"], svc["port"], svc["role"], svc["cmd"])
        )
    return """<div class="kai-card kai-card--plain kc-svc" id="kc-svc">
  <h2>服务台</h2>
  <p class="kai-label">本页只探活，不替你起服务；某行读不到，就照它后面那行命令在仓库根敲一遍。</p>
  <ul class="kc-svc-list">
    %s
  </ul>
  <p class="kc-miss" id="kc-err" hidden></p>
</div>""" % "\n    ".join(rows)


def _snap(ctx):
    stamp = ctx.get("facts", {}).get("snapshot_at") or ""
    if not stamp:
        return "本项不提供（board.json 里没有 generated_at）"
    return stamp
