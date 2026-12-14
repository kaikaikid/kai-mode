"""单文件外壳：顶栏／分区切换／主题由 ui/kai-ui.js 与 ui/tokens.css 提供，页面不手写壳。

产物是一个自包含 HTML：tokens.css 与 kai-ui.js 在构建期内联，不引外链、不依赖相对路径，
因此既能 file:// 直开，也能整份发布为 artifact。

分区插槽：四个 section 由 console/sections/*.py 各自 render(ctx)，本文件只负责汇集与切换。
"""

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
@media (max-width: 900px) {
  .kc-stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .kc-home { height: auto; min-height: 0; overflow: visible; }
  .kc-panorama svg { height: auto; }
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
})();
"""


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
    return """<!doctype html>
<html lang="zh-CN" data-kai-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>kai-mode 中控台</title>
<meta name="kai-api" content="%(api)s">
<meta name="kai-sections" content="home, %(slug)s">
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
        "tokens": tokens,
        "page_css": PAGE_CSS,
        "tabs": _tabs(),
        "home": home.render(ctx),
        "panes": panes,
        "snapshot": _snap(ctx),
        "ui_js": ui_js,
        "page_js": PAGE_JS % {"api": F.API_BASE},
    }


def _snap(ctx):
    stamp = ctx.get("facts", {}).get("snapshot_at") or ""
    if not stamp:
        return "本项不提供（board.json 里没有 generated_at）"
    return stamp
