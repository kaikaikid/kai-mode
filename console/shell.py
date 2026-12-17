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
# 页面样式只认仓内 .css 文件：生成器不写样式字符串，只读取拼接。
_STYLE_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ui", "styles"))


def _style(name):
    with open(os.path.join(_STYLE_DIR, name), encoding="utf-8") as fh:
        return fh.read()

PAGE_CSS = _style("console.css")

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
    if "built_at" not in ctx:
        from datetime import datetime, timezone
        ctx["built_at"] = datetime.now(timezone.utc)
    # 数据年龄等相对时间统一取一个构建时刻（写进 ctx，同一次构建内所有分区一致；
    # 同一份 ctx 重复构建字节一致，避免幂等测试被「N 秒前」误伤）。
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
