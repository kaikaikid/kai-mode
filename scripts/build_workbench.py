#!/usr/bin/env python3
"""构建《kai-mode 工作台》：单文件真合并，页与页直接换 DOM，不用 iframe 套壳。

做什么：
  1. 把手册 9 页、造 agent 输入卡、结构快照、看板、中控台的全部正文抽出来，
     按 ui/pages.json 的分组顺序拼成一个 index.html 的 <section data-page>；
  2. 样式收敛：令牌只认 ui/tokens.css 一份；各页自带 <style> 去重后合并，
     html/body/* 这类全局规则剥掉，避免各页抢 body 与根字号；
  3. 脚本收敛：页面注册表与 kai-ui 外壳脚本不收（工作台自己管导航），
     其余页级脚本按页登记为 window.WB_INIT[<id>]，切到该页时才首次执行；
  4. 站内相对链接（install.html 之类）改写成 #/<id> 路由；
  5. --check 比对指纹，供 doctor 门禁调用。

用法：
  python scripts/build_workbench.py            # 构建
  python scripts/build_workbench.py --check    # 门禁：产物是否由当前源码生成
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI_DIR = os.path.join(ROOT, "ui")
TOKENS = os.path.join(UI_DIR, "tokens.css")
PAGES_JSON = os.path.join(UI_DIR, "pages.json")
OUT_DIR = os.path.join(ROOT, "workbench", "dist")
STAMP = os.path.join(OUT_DIR, ".workbench-stamp")

TITLE = "kai-mode 工作台"

# 页面源文件：pages.json 里的 file 字段 -> 仓内真实源。
# 值为 None 表示仓内没有静态源，只能外链（不内联）。
SOURCES = {
    "manual/index.html": "manual/index.html",
    "manual/install.html": "manual/install.html",
    "manual/tickets.html": "manual/tickets.html",
    "manual/progress.html": "manual/progress.html",
    "manual/studio.html": "manual/studio.html",
    "manual/others.html": "manual/others.html",
    "manual/troubleshooting.html": "manual/troubleshooting.html",
    "manual/skills.html": "manual/skills.html",
    "manual/plugins.html": "manual/plugins.html",
    "boards/kai-mode/index.html": "boards/kai-mode/index.html",
    "console/dist/kai-console.html": "console/dist/kai-console.html",
    # 输入卡在 pages.json 里是 artifact 地址，仓内其实有源，内联进来
    "ui/artifacts/make-agent-input.html": "ui/artifacts/make-agent-input.html",
    # 结构快照壳页只有跳转，真正要看的是现场快照
    "ui/dist/structure-entry.html": "kai-mode-structure-flow.html",
    # 记忆控制台由 memory_console.py 运行时生成，仓内无静态源 -> 外链
    "http://127.0.0.1:3425/a/rd5u47nokqchzmnfj2xgxbw7v4/": None,
}

# artifact 地址里带 id 的页，若仓内其实有静态源，就在这里声明，构建期内联进来
ARTIFACT_SOURCES = {
    "amja6fo5kwwsoukyxed3fe6qyq": "ui/artifacts/make-agent-input.html",   # 造 agent 输入卡
    "gbmaawfxm2sxyp4azf353a6u6u": "console/dist/kai-console.html",        # 中控台
    "dz7lr27xqsanj2vpmwoje7g6fi": "kai-mode-structure-flow.html",         # 结构快照现场版
    # 记忆控制台本身无静态源，这份是 scripts/capture_memory_console.py 落的快照：
    # 抓运行时页面 -> 剥掉它自带的四个入口顶栏 -> 注内嵌护栏，再进工作台
    "rd5u47nokqchzmnfj2xgxbw7v4": "ui/dist/memory-console.html",
}

# 工作台内用的短标签（pages.json 里的 label 是给旧导航写的，带壳页说明）
# 走原生 Viewer 内嵌的页：pid -> 仓内 Viewer 文件。
# 这些页不再把源 HTML 拆成正文+样式+脚本并进本站，而是整份放进 <template>，
# 首次切入时赋给 iframe.srcdoc——Viewer 必须待在自己的 document 里才能工作。
VIEWER_PAGES = {
    "structure": "ui/dist/structure-viewer.html",
    "console": "ui/dist/memory-console.html",
}

VIEWER_BOOT_JS = """  var tpl = root.querySelector('template[id="wb-viewer-src-%s"]');
  var fr = root.querySelector('iframe.wb-viewer');
  if (tpl && fr && fr.getAttribute('data-loaded') !== '1') {
    fr.srcdoc = tpl.innerHTML;
    fr.setAttribute('data-loaded', '1');
  }"""

LABEL_OVERRIDE = {
    "structure": "结构快照",
    "console": "记忆控制台",
    "console-center": "中控台",
    "make-agent-input": "造 agent 输入卡",
}

# 站内相对链接 -> 路由 id（合并后原文件不存在，必须改写）
ROUTE_ALIAS = {
    "index.html": "what",
    "install.html": "install",
    "tickets.html": "tickets",
    "progress.html": "progress",
    "studio.html": "studio",
    "others.html": "others",
    "troubleshooting.html": "troubleshoot",
    "skills.html": "skills",
    "plugins.html": "plugins",
    "board.html": "board",
    "console.html": "console-center",
    "kai-console.html": "console-center",
    "make-agent-input.html": "make-agent-input",
}

SHELL_CSS = """
*,*::before,*::after{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--font-sans);
     font-size:var(--fs-body);line-height:1.55;-webkit-font-smoothing:antialiased}
.wb-app{display:grid;grid-template-rows:56px minmax(0,1fr);height:100vh;height:100dvh}
.wb-top{display:flex;align-items:center;gap:var(--sp-4);padding:0 var(--sp-4);
  border-bottom:1px solid var(--line);background:var(--paper)}
.wb-brand{display:flex;align-items:baseline;gap:var(--sp-2);white-space:nowrap;
  font-size:var(--fs-card-title);font-weight:600;letter-spacing:-.01em;text-decoration:none;color:var(--ink)}
.wb-brand small{font-size:var(--fs-meta);font-weight:400;color:var(--ink-42)}
.wb-tabs{display:flex;flex:1;gap:2px;overflow-x:auto;scrollbar-width:none}
.wb-tabs::-webkit-scrollbar{display:none}
.wb-tab{border:0;background:transparent;color:var(--ink-55);font:inherit;
  font-size:var(--fs-meta);padding:5px 12px;border-radius:999px;cursor:pointer;white-space:nowrap}
.wb-tab:hover{background:var(--soft);color:var(--ink)}
.wb-tab[aria-selected="true"]{background:var(--soft);color:var(--ink);font-weight:600}
.wb-actions{display:flex;align-items:center;gap:var(--sp-2)}
.wb-chip{display:inline-flex;align-items:center;gap:6px;height:26px;padding:0 10px;
  border-radius:999px;background:var(--soft);color:var(--ink-42);
  font-family:var(--font-mono);font-size:var(--fs-label);white-space:nowrap}
.wb-dot{width:6px;height:6px;border-radius:50%;background:var(--olive)}
.wb-theme{width:32px;height:32px;display:grid;place-items:center;border:1px solid var(--line);
  border-radius:999px;background:var(--paper);color:var(--ink);cursor:pointer}
.wb-theme:hover{background:var(--soft)}
.wb-body{display:grid;grid-template-columns:212px minmax(0,1fr);min-height:0}
.wb-side{overflow-y:auto;padding:var(--sp-3) var(--sp-2);border-right:1px solid var(--line);
  background:var(--paper);scrollbar-width:thin}
.wb-group{margin:var(--sp-3) 0 var(--sp-1);padding:0 10px;color:var(--ink-42);
  font-size:var(--fs-label);letter-spacing:.08em}
.wb-group:first-child{margin-top:0}
.wb-side nav{display:flex;flex-direction:column;gap:1px}
.wb-side a{display:block;padding:6px 10px;border-radius:var(--r-input);color:var(--ink-72);
  text-decoration:none;font-size:var(--fs-meta);line-height:1.4}
.wb-side a:hover{background:var(--soft);color:var(--ink)}
.wb-side a[aria-current="page"]{background:var(--soft);color:var(--ink);font-weight:600}
.wb-side a .wb-ext{color:var(--ink-28);font-size:var(--fs-label)}
.wb-main{overflow-y:auto;position:relative;background:var(--paper);scrollbar-width:thin}
#wb-main{display:block;grid-template-columns:none;width:100%;max-width:none}
.wb-page[hidden]{display:none}
.wb-page > .kai-main-body{max-width:none;margin:0 auto;padding:var(--sp-4) clamp(16px,3vw,44px) 64px}
.wb-page > .kai-main-body > .kicker:first-child{margin-top:0}
.wb-page iframe{max-width:100%;border:0}
.wb-page svg{max-width:100%}

/* 原生 Viewer 页：宿主只给位置，交互全在框内完成 */
.wb-page[data-page="structure"]{padding:0}
.wb-viewer-bar{display:flex;align-items:center;gap:12px;flex-wrap:wrap;
  padding:10px clamp(16px,3vw,44px);border-bottom:1px solid var(--line);
  font-size:var(--fs-meta);color:var(--ink-60)}
.wb-viewer-bar strong{color:var(--ink);font-size:var(--fs-card-title)}
.wb-viewer-host{height:calc(100vh - 148px);min-height:620px}
.wb-viewer{width:100%;height:100%;border:0;display:block;background:var(--paper)}
@media (max-width:900px){
  .wb-app{grid-template-rows:auto minmax(0,1fr)}
  .wb-top{flex-wrap:wrap;gap:var(--sp-2);padding:var(--sp-2) var(--sp-3);height:auto}
  .wb-body{grid-template-columns:1fr}
  .wb-side{border-right:0;border-bottom:1px solid var(--line);max-height:30vh}
  .wb-page > .kai-main-body{padding:var(--sp-3) var(--sp-2) 48px}
}
"""

SHELL_JS = """
(function () {
  var NAV = window.WB_NAV || [];
  var TITLE = window.WB_TITLE || 'kai-mode 工作台';
  var KEY = 'kai-theme';
  var theme = 'light';
  try { theme = localStorage.getItem(KEY) || 'light'; } catch (e) {}
  var tabsEl = document.getElementById('wb-tabs');
  var sideEl = document.getElementById('wb-side');
  var mainEl = document.getElementById('wb-main');
  var toggle = document.getElementById('wb-theme');
  var current = null;
  var inited = {};

  var flat = [];
  NAV.forEach(function (g) {
    g.items.forEach(function (it) { flat.push({ group: g.title, item: it }); });
  });

  function paintTheme() {
    document.documentElement.setAttribute('data-theme', theme);
    if (toggle) {
      toggle.setAttribute('aria-label', theme === 'dark' ? '切到浅色' : '切到深色');
      toggle.innerHTML = theme === 'dark'
        ? '<svg width="15" height="15" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><circle cx="8" cy="8" r="3.2"/><path d="M8 1v2M8 13v2M1 8h2M13 8h2M3.1 3.1l1.4 1.4M11.5 11.5l1.4 1.4M12.9 3.1l-1.4 1.4M4.5 11.5l-1.4 1.4"/></svg>'
        : '<svg width="15" height="15" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4"><path d="M13 9.4A5.6 5.6 0 0 1 6.6 3a5.6 5.6 0 1 0 6.4 6.4z"/></svg>';
    }
  }

  function renderTabs(group) {
    tabsEl.innerHTML = '';
    NAV.forEach(function (g) {
      var b = document.createElement('button');
      b.type = 'button';
      b.className = 'wb-tab';
      b.setAttribute('role', 'tab');
      b.setAttribute('aria-selected', String(g.title === group));
      b.textContent = g.title;
      b.addEventListener('click', function () { if (g.items[0]) go(g.items[0].id); });
      tabsEl.appendChild(b);
    });
  }

  function renderSide() {
    sideEl.innerHTML = '';
    NAV.forEach(function (g) {
      var h = document.createElement('div');
      h.className = 'wb-group';
      h.textContent = g.title;
      sideEl.appendChild(h);
      var nav = document.createElement('nav');
      g.items.forEach(function (it) {
        var a = document.createElement('a');
        a.href = it.ext ? it.href : '#/' + it.id;
        a.textContent = it.title;
        if (it.ext) {
          a.target = '_blank';
          a.rel = 'noopener';
          var s = document.createElement('span');
          s.className = 'wb-ext';
          s.textContent = ' ↗';
          a.appendChild(s);
        }
        if (it.id === current) a.setAttribute('aria-current', 'page');
        a.addEventListener('click', function (e) {
          if (it.ext) return;
          e.preventDefault();
          go(it.id);
        });
        nav.appendChild(a);
      });
      sideEl.appendChild(nav);
    });
  }

  function find(id) {
    for (var i = 0; i < flat.length; i++) if (flat[i].item.id === id) return flat[i];
    return null;
  }

  function activate(id) {
    var page = document.querySelector('[data-page="' + id + '"]');
    if (!page) return null;
    Array.prototype.forEach.call(mainEl.children, function (el) {
      if (el.hasAttribute('data-page')) el.hidden = el !== page;
    });
    var hooks = (window.WB_INIT && window.WB_INIT[id]) || [];
    if (hooks.length && !inited[id]) {
      inited[id] = true;
      for (var i = 0; i < hooks.length; i++) {
        try { hooks[i](page); } catch (err) { console.error('[wb] init ' + id + '#' + i, err); }
      }
    }
    mainEl.scrollTop = 0;
    return page;
  }

  function go(id, replace) {
    var hit = find(id);
    if (!hit) {
      if (!flat.length) return;
      hit = flat[0];
    }
    if (hit.item.ext) { window.open(hit.item.href, '_blank', 'noopener'); return; }
    current = hit.item.id;
    activate(current);
    renderTabs(hit.group);
    renderSide();
    if (replace) history.replaceState(null, '', '#/' + current);
    else if (location.hash !== '#/' + current) location.hash = '#/' + current;
    document.title = TITLE + ' · ' + hit.item.title;
  }

  if (toggle) {
    toggle.addEventListener('click', function () {
      theme = theme === 'dark' ? 'light' : 'dark';
      try { localStorage.setItem(KEY, theme); } catch (e) {}
      paintTheme();
    });
  }
  window.addEventListener('hashchange', function () {
    var id = (location.hash || '').replace(/^#\/?/, '');
    if (id && id !== current) go(id, true);
  });
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[href^="#/"]') : null;
    if (!a) return;
    e.preventDefault();
    go(a.getAttribute('href').slice(2));
  });

  paintTheme();

  // 页级脚本在 body 末尾才登记 WB_INIT，首屏那次 go() 必然扑空。
  // 让产物里登记的脚本跑完后回头补一次，首屏页的 init 才不会丢。
  window.__wbFlush = function () {
    if (!current) return;
    inited[current] = false;
    activate(current);
  };

  var start = (location.hash || '').replace(/^#\/?/, '');
  go(start || (flat[0] && flat[0].item.id), true);
})();
"""

STRIP_SELECTORS = re.compile(r"^(html|body|\*|:root)", re.I)
DECL_RE = re.compile(r"--([a-z0-9-]+)\s*:[^;}]*;?")
COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)
SHELL_RE = re.compile(r"<div[^>]*data-kai-shell[^>]*>", re.I)


def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def strip_comments(css: str) -> str:
    return COMMENT_RE.sub("", css)


def strip_token_decls(css: str, names: set) -> str:
    """只删与统一令牌同名的声明，页内自有局部变量保留。"""
    return DECL_RE.sub(lambda m: "" if m.group(1) in names else m.group(0), css)


def strip_global_rules(css: str) -> str:
    """剥掉会污染整站的 html/body/*/:root 规则，@media 内也照剥。"""
    out = []
    i = 0
    n = len(css)
    while i < n:
        brace = css.find("{", i)
        if brace < 0:
            out.append(css[i:])
            break
        head = css[i:brace]
        depth = 0
        j = brace
        while j < n:
            if css[j] == "{":
                depth += 1
            elif css[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        block = css[brace:j + 1]
        selector = head.strip()
        if selector.startswith("@media") or selector.startswith("@supports"):
            inner = block[1:-1]
            out.append(head + "{" + strip_global_rules(inner) + "}")
        elif selector.startswith("@"):
            out.append(head + block)
        else:
            parts = [s.strip() for s in selector.split(",")]
            keep = [s for s in parts if s and not STRIP_SELECTORS.match(s)]
            if keep:
                out.append(",\n".join(keep) + block)
        i = j + 1
    return "".join(out)


def extract_shell(html: str) -> str:
    """取 <div data-kai-shell> 的内层 HTML（工作台只要正文，不要页面自带外壳）。"""
    m = SHELL_RE.search(html)
    if not m:
        body = re.search(r"<body[^>]*>(.*)</body>", html, re.S | re.I)
        return body.group(1) if body else html
    start = m.end()
    depth = 1
    i = start
    open_re = re.compile(r"<div\b|</div>", re.I)
    while True:
        nxt = open_re.search(html, i)
        if not nxt:
            return html[start:]
        if nxt.group(0).lower() == "</div>":
            depth -= 1
            if depth == 0:
                return html[start:nxt.start()]
        else:
            depth += 1
        i = nxt.end()


def strip_page_header(inner: str) -> str:
    """删掉每页自带的站点标题 header（工作台已有顶栏，否则两层标题）。"""
    m = re.search(r"<header[^>]*>.*?</header>", inner, re.S | re.I)
    if m and len(m.group(0)) < 4000:
        return inner[:m.start()] + inner[m.end():]
    return inner


def rewrite_links(inner: str) -> str:
    def repl(m):
        attr, url = m.group(1), m.group(2)
        if url.startswith("http") or url.startswith("#") or url.startswith("mailto:"):
            return m.group(0)
        frag = ""
        if "#" in url:
            url, frag = url.split("#", 1)
        base = url.split("/")[-1]
        if base in ROUTE_ALIAS:
            target = "#/" + ROUTE_ALIAS[base] + (("#" + frag) if frag else "")
            return '%s="%s"' % (attr, target)
        return m.group(0)
    return re.sub(r'(href)="([^"]+)"', repl, inner)


def split_scripts(html: str):
    """分出页级脚本：页面注册表与 kai-ui 外壳脚本不收。"""
    out = []
    for attr, body in re.findall(r"<script([^>]*)>(.*?)</script>", html, re.S | re.I):
        if "src=" in attr:
            continue
        b = body.strip()
        if not b:
            continue
        if "window.KAI_PAGES" in b:
            continue
        if "kai-ui (generated)" in b or "mountShell" in b:
            continue
        out.append(b)
    return out


LAYOUT_ELEM_RE = re.compile(r"""(?<![\w.#\[:>+~-])(main|header|footer|nav|article|aside|body|html)(?![\w-])""")


def scope_layout_selectors(css: str, pid: str) -> str:
    """把裸布局元素选择器（main／header／body …）限定到本页 section 内。

    为什么要有这一步：页级样式是整站共用一张表的，一条裸 `main{display:grid;
    grid-template-columns:…}` 就会命中工作台自己的 <main class="wb-main">，把整站
    内容切成左右两列、每页只剩半边可用宽。页内 68ch 之类的正常限宽不受影响，
    受影响的只有这七个元素级选择器。
    """
    scope = '[data-page="%s"] ' % pid
    out = []
    i, n = 0, len(css)
    while i < n:
        brace = css.find("{", i)
        if brace < 0:
            out.append(css[i:])
            break
        head = css[i:brace]
        depth, j = 0, brace
        while j < n:
            if css[j] == "{":
                depth += 1
            elif css[j] == "}":
                depth -= 1
                if depth == 0:
                    break
            j += 1
        block = css[brace:j + 1]
        selector = head.strip()
        if selector.startswith("@media") or selector.startswith("@supports"):
            inner = block[1:-1]
            out.append(head + "{" + scope_layout_selectors(inner, pid) + "}")
        elif selector.startswith("@"):
            out.append(head + block)
        else:
            parts = []
            for s in (x.strip() for x in selector.split(",")):
                if not s:
                    continue
                parts.append(LAYOUT_ELEM_RE.sub(lambda m: scope + m.group(1), s, count=1)
                             if LAYOUT_ELEM_RE.search(s) else s)
            if parts:
                out.append("\n" + ",\n".join(parts) + block)
        i = j + 1
    return "".join(out)


def collect_styles(html: str, token_names: set, pid: str = ""):
    styles = []
    for block in re.findall(r"<style[^>]*>(.*?)</style>", html, re.S | re.I):
        css = strip_global_rules(strip_token_decls(strip_comments(block), token_names))
        if pid:
            css = scope_layout_selectors(css, pid)
        css = css.strip()
        if css:
            styles.append(css)
    return styles


def build_pages(pages: dict, token_names: set):
    nav = []
    sections = []
    scripts = []
    styles = []
    seen_css = set()
    seen_script = set()
    meta = {}

    def take_viewer(pid, label, src):
        """原生 Viewer 页：占位 iframe + 模板承载全文，首次切入时注入 srcdoc。

        为什么不把 Viewer 的样式和脚本直接并进本站：Viewer 自带 4 段 style、5 段
        script、211 个元素 id、118 处 document.getElementById、40+ 处
        document.documentElement，还有一支 MutationObserver 盯着 documentElement。
        本站只有一个 <html>，塞进 <section> 或 Shadow Root 都会让这些引用指向宿主根
        （Shadow 更狠，内部 id 不进 document 索引，118 处查询全落空）。这是作用域
        问题，改样式改不回来。所以让它留在自己的 document 里，宿主只负责摆放。

        sandbox 里不给 allow-popups：Viewer 里任何 window.open 都被挡掉，天然满足
        「不另开新窗」；allow-same-origin 保住它自己的 localStorage 与 Blob 导出。
        """
        viewer = _read(os.path.join(ROOT, src))
        if "</template" in viewer.lower():
            raise SystemExit("Viewer 里含 </template>，模板承载会被截断：" + src)
        bar = ('<div class="wb-viewer-bar"><strong>%s</strong>'
               '<span>原生 Viewer：可缩放、切主题、导出 SVG；内容在独立文档里，'
               '不跳页、不另开新窗</span></div>' % label)
        sections.append(
            '<section class="wb-page" data-page="%s" data-src="%s" hidden>\n%s\n'
            '<div class="wb-viewer-host"><iframe class="wb-viewer" title="%s（交互视图）" '
            'sandbox="allow-scripts allow-same-origin allow-downloads" loading="lazy"></iframe>'
            '</div>\n<template id="wb-viewer-src-%s">%s</template>\n</section>'
            % (pid, src, bar, label, pid, viewer)
        )
        scripts.append([pid, VIEWER_BOOT_JS % pid])
        meta[pid] = {"title": label, "src": src, "viewer": True}

    def take(pid, label, src):
        if pid in VIEWER_PAGES:
            return take_viewer(pid, label, VIEWER_PAGES[pid])
        html = _read(os.path.join(ROOT, src))
        inner = rewrite_links(strip_page_header(extract_shell(html)))
        for css in collect_styles(html, token_names, pid):
            h = hashlib.sha256(css.encode("utf-8")).hexdigest()
            if h not in seen_css:
                seen_css.add(h)
                styles.append(css)
        for js in split_scripts(html):
            h = hashlib.sha256(js.encode("utf-8")).hexdigest()
            if h in seen_script:
                continue
            seen_script.add(h)
            scripts.append([pid, js])
        sections.append(
            '<section class="wb-page" data-page="%s" data-src="%s" hidden>\n%s\n</section>'
            % (pid, src, inner.strip())
        )
        meta[pid] = {"title": label, "src": src}

    for group in pages.get("nav", []):
        items = []
        for it in group.get("items", []):
            pid = it["id"]
            label = LABEL_OVERRIDE.get(pid) or it.get("label", pid)
            f = it.get("file", "")
            src = SOURCES.get(f)
            if src is None and f.startswith("http"):
                # artifact 地址：仓内有静态源就内联，没有才外链
                aid = it.get("artifact") or ""
                if not aid:
                    m = re.search(r"/a/([0-9a-z]+)/", f)
                    aid = m.group(1) if m else ""
                src = ARTIFACT_SOURCES.get(aid)
                if src is None:
                    items.append({"id": pid, "title": label, "ext": True, "href": f})
                    continue
            if src is None:
                if f.startswith("http"):
                    items.append({"id": pid, "title": label, "ext": True, "href": f})
                    continue
                if os.path.exists(os.path.join(ROOT, f)):
                    src = f
                else:
                    raise SystemExit("build_workbench: 找不到页面源：" + f)
            if not os.path.exists(os.path.join(ROOT, src)):
                raise SystemExit("build_workbench: 源文件不存在：" + src)
            take(pid, label, src)
            items.append({"id": pid, "title": label, "ext": False})
        nav.append({"title": group.get("group", ""), "items": items})

    # 看板页（boards/kai-mode/index.html）已标 kai-retired，内容由中控台承载，不单独收进工作台

    return nav, sections, styles, scripts, meta


def render_index(tokens: str, nav: list, sections: list, styles: list, scripts: list, meta: dict, built: str) -> str:
    pages_n = len(sections)
    payload_nav = json.dumps(nav, ensure_ascii=False, separators=(",", ":"))
    payload_meta = json.dumps(meta, ensure_ascii=False, separators=(",", ":"))
    init_src = []
    for pid, js in scripts:
        q = json.dumps(pid)
        init_src.append("(window.WB_INIT[%s]=window.WB_INIT[%s]||[]).push(function(root){\n%s\n});"
                        % (q, q, js))
    init_src.append("if (window.__wbFlush) window.__wbFlush();")
    css_pages = "\n".join(styles)
    html_sections = "\n".join(sections)
    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{TITLE}</title>
<style id="wb-tokens">
{tokens}
</style>
<style id="wb-pages">
{css_pages}
</style>
<style id="wb-shell">
{SHELL_CSS}
</style>
</head>
<body data-kai-shell="workbench">
<div class="wb-app">
  <header class="wb-top">
    <a class="wb-brand" href="#/what">kai-mode<small>工作台</small></a>
    <div class="wb-tabs" id="wb-tabs" role="tablist" aria-label="分组"></div>
    <div class="wb-actions">
      <span class="wb-chip" title="变量唯一来源 ui/tokens.css"><span class="wb-dot"></span>{pages_n} 页 · 单文件 · tokens {built}</span>
      <button class="wb-theme" id="wb-theme" type="button" aria-label="切到深色"></button>
    </div>
  </header>
  <div class="wb-body">
    <aside class="wb-side" id="wb-side" aria-label="页面"></aside>
    <main class="wb-main" id="wb-main">
{html_sections}
    </main>
  </div>
</div>
<script>window.WB_NAV={payload_nav};window.WB_META={payload_meta};window.WB_TITLE={json.dumps(TITLE, ensure_ascii=False)};window.WB_INIT={{}};</script>
<script>
{SHELL_JS}
</script>
<script id="wb-page-scripts">
{chr(10).join(init_src)}
</script>
</body>
</html>
"""


def _digest(tokens: str, index_html: str) -> str:
    h = hashlib.sha256()
    h.update(tokens.encode("utf-8"))
    h.update(index_html.encode("utf-8"))
    return h.hexdigest()


def build(check: bool = False) -> int:
    if not os.path.exists(TOKENS):
        raise SystemExit("build_workbench: 缺少 ui/tokens.css")
    tokens = _read(TOKENS)
    token_names = {m.group(1) for m in DECL_RE.finditer(tokens)}
    pages = json.loads(_read(PAGES_JSON))
    nav, sections, styles, scripts, meta = build_pages(pages, token_names)
    token_tag = hashlib.sha256(tokens.encode("utf-8")).hexdigest()[:8]
    index_html = render_index(tokens, nav, sections, styles, scripts, meta, token_tag)
    stamp_now = _digest(tokens, index_html)

    if check:
        if not os.path.exists(STAMP):
            print("build_workbench --check: 未构建过（缺 workbench/dist/.workbench-stamp）")
            return 1
        if _read(STAMP).strip() != stamp_now:
            print("build_workbench --check: 产物与当前源码不一致，请重跑 python scripts/build_workbench.py")
            return 1
        print("build_workbench --check: 单文件产物由当前源码生成（指纹一致，无套壳 iframe）")
        return 0

    os.makedirs(OUT_DIR, exist_ok=True)
    entry = os.path.join(OUT_DIR, "index.html")
    with open(entry, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(index_html)
    with open(STAMP, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(stamp_now)
    with open(os.path.join(OUT_DIR, "files.json"), "w", encoding="utf-8", newline="\n") as fh:
        json.dump({"file_path": entry, "files": {}}, fh, ensure_ascii=False, indent=1)

    if re.search(r'<iframe[^>]*\ssrc\s*=', index_html, re.I):
        raise SystemExit("build_workbench: 产物里有 src 型 iframe（套壳），只允许 srcdoc 内嵌")
    if "wb-viewer-src-" in index_html:
        if "iframe.wb-viewer" not in index_html or "srcdoc" not in index_html:
            raise SystemExit("build_workbench: Viewer 模板与 iframe/srcdoc 注入不配套")
        for pid in VIEWER_PAGES:
            if 'wb-viewer-src-%s"' % pid not in index_html:
                raise SystemExit("build_workbench: 缺 Viewer 模板 %s" % pid)
    if 'sandbox="' in index_html and "allow-popups" in index_html:
        raise SystemExit("build_workbench: Viewer sandbox 不许放 allow-popups（会另开新窗）")
    size = os.path.getsize(entry)
    print("build_workbench: 入口 workbench/dist/index.html（单文件，无套壳 iframe）")
    print("  %d 页 · %d 分组 · %d 段样式 · %d 段页级脚本 · %.1f KB"
          % (len(sections), len(nav), len(styles), len(scripts), size / 1024))
    print("  令牌唯一来源 ui/tokens.css（%d 条变量，tokens %s）" % (len(token_names), token_tag))
    legacy = os.path.join(OUT_DIR, "pages")
    if os.path.isdir(legacy):
        print("  注意：旧套壳遗留目录 workbench/dist/pages 仍在，需清掉后重发")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="构建 kai-mode 工作台 artifact（单文件真合并）")
    ap.add_argument("--check", action="store_true", help="只校验产物指纹，供 doctor 门禁")
    args = ap.parse_args(argv)
    return build(check=args.check)


if __name__ == "__main__":
    sys.exit(main())
