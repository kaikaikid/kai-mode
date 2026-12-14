/* kai-mode 统一 UI 组件（原生实现，零依赖，可 file:// 直开）
 * 依据：ui/tokens.css 令牌 + ui/pages.json 注册表。
 * 页面用法：
 *   <div data-kai-shell data-kai-active="install"></div>
 *   <script src="assets/kai-ui.js"><\/script>   // 或构建期内联
 * 由 mountShell 渲染顶栏五入口 + 侧栏导航 + 翻页条，页面自身只写内容。
 */
(function (global) {
  'use strict';

  var FALLBACK_PAGES = { entries: [], nav: [] };
  var PAGES = global.KAI_PAGES || FALLBACK_PAGES;

  var THEME_KEY = 'kai-theme';
  var THEME_SVG = {
    light: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.6v2.2M12 19.2v2.2M2.6 12h2.2M19.2 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M18.7 5.3l-1.6 1.6M6.9 17.1l-1.6 1.6"/></svg>',
    dark: '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M20 14.5A8.5 8.5 0 1 1 9.5 4a6.8 6.8 0 0 0 10.5 10.5z"/></svg>'
  };

  /* ---------- 主题：全站唯一机制（data-theme + localStorage） ---------- */
  var theme = {
    get: function () {
      try { return localStorage.getItem(THEME_KEY) || 'light'; } catch (e) { return 'light'; }
    },
    set: function (value) {
      var v = value === 'dark' ? 'dark' : 'light';
      document.documentElement.setAttribute('data-theme', v);
      try { localStorage.setItem(THEME_KEY, v); } catch (e) {}
      var btn = document.querySelector('[data-kai-theme-toggle]');
      if (btn) { btn.innerHTML = THEME_SVG[v === 'dark' ? 'light' : 'dark']; btn.setAttribute('aria-label', v === 'dark' ? '切到浅色' : '切到深色'); }
      document.dispatchEvent(new CustomEvent('kai:theme', { detail: v }));
    },
    toggle: function () { theme.set(theme.get() === 'dark' ? 'light' : 'dark'); },
    init: function () { theme.set(theme.get()); }
  };

  /* ---------- 小工具 ---------- */
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function here() {
    var p = location.pathname.replace(/\\/g, '/').split('/');
    return p[p.length - 1] || 'index.html';
  }

  function currentId(active) {
    if (active) return active;
    var file = here();
    var id = null;
    (PAGES.nav || []).forEach(function (g) {
      (g.items || []).forEach(function (it) { if (it.file.split('/').pop() === file) id = it.id; });
    });
    return id;
  }

  function isExternal(href) { return /^(https?:)?\/\//.test(href || ''); }

  /* 子目录页（如 manual/）导航基准：head 里写 <meta name="kai-base" content="../"> */
  function basePrefix() {
    if (typeof document === 'undefined') return '';
    var m = document.querySelector('meta[name="kai-base"]');
    var v = (m && m.getAttribute('content')) || '';
    return v ? v.replace(/\/*$/, '/') : '';
  }

  function rel(href) {
    if (!href || isExternal(href) || href.charAt(0) === '#' || href.charAt(0) === '/') return href;
    return basePrefix() + href;
  }

  /* ---------- 顶栏 + 侧栏 + 翻页 ---------- */
  function renderTopbar(active) {
    var entryCount = (PAGES.entries || []).length;
    var entries = (PAGES.entries || []).map(function (e) {
      var cur = e.id === active ? ' aria-current="page"' : '';
      var ext = isExternal(e.href) ? ' target="_blank" rel="noreferrer"' : '';
      return '<a class="kai-entry" href="' + esc(rel(e.href)) + '"' + cur + ext + '>' + esc(e.label) + '</a>';
    }).join('');
    return '<div class="kai-topbar">' +
      '<a class="kai-brand" href="' + esc(rel((PAGES.entries[0] || {}).href || 'index.html')) + '">kai-mode<small>结构 · 手册 · 看板</small></a>' +
      '<nav class="kai-entries" aria-label="页面入口 ' + entryCount + ' 条">' + entries +
      '<button class="kai-theme-toggle" type="button" data-kai-theme-toggle aria-label="切换主题">' + THEME_SVG.light + '</button>' +
      '</nav></div>';
  }

  function renderSidebar(active) {
    var groups = (PAGES.nav || []).map(function (g) {
      var items = (g.items || []).map(function (it) {
        var cur = it.id === active ? ' aria-current="page"' : '';
        var tag = it.artifact ? '<span class="kai-ext" title="已发布 artifact">↗</span>' : '';
        return '<a class="kai-nav-item" href="' + esc(rel(it.file)) + '"' + cur + '>' + esc(it.label) + tag + '</a>';
      }).join('');
      return '<div class="kai-nav-group"><h3>' + esc(g.group) + '</h3>' + items + '</div>';
    }).join('');
    return '<aside class="kai-sidebar" aria-label="手册导航">' + groups + '</aside>';
  }

  function flatNav() {
    var out = [];
    (PAGES.nav || []).forEach(function (g) { (g.items || []).forEach(function (it) { out.push(it); }); });
    return out;
  }

  function renderPager(active) {
    var list = flatNav();
    var i = -1;
    for (var k = 0; k < list.length; k++) if (list[k].id === active) i = k;
    if (i < 0) return '';
    var prev = list[i - 1], next = list[i + 1];
    var left = prev ? '<a href="' + esc(rel(prev.file)) + '"><small>上一页</small><span>' + esc(prev.label) + '</span></a>' : '<span></span>';
    var right = next ? '<a class="kai-next" href="' + esc(rel(next.file)) + '"><small>下一页</small><span>' + esc(next.label) + '</span></a>' : '<span></span>';
    return '<nav class="kai-pager" aria-label="翻页">' + left + right + '</nav>';
  }

  function mountShell() {
    var host = document.querySelector('[data-kai-shell]');
    if (!host) return;
    var active = currentId(host.getAttribute('data-kai-active'));
    var main = document.createElement('div');
    main.className = 'kai-main';
    while (host.firstChild) main.appendChild(host.firstChild);

    var frame = document.createElement('div');
    frame.className = 'kai-frame';
    frame.appendChild(new DOMParser().parseFromString('<div>' + renderSidebar(active) + '</div>', 'text/html').body.firstChild);
    frame.appendChild(main);

    var wrap = document.createElement('div');
    wrap.innerHTML = renderTopbar(active);
    host.parentNode.insertBefore(wrap.firstChild, host);
    host.parentNode.insertBefore(frame, host);
    host.parentNode.removeChild(host);

    var pager = document.createElement('div');
    pager.innerHTML = renderPager(active);
    if (pager.firstChild) main.appendChild(pager.firstChild);

    var btn = document.querySelector('[data-kai-theme-toggle]');
    if (btn) btn.addEventListener('click', theme.toggle);
    theme.init();

    /* 键盘 ← / → 翻页：替代 manual.js 里硬编码的页名数组 */
    document.addEventListener('keydown', function (e) {
      if (e.target && /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
      if (e.metaKey || e.ctrlKey || e.altKey) return;
      var list = flatNav(), j = -1;
      for (var n = 0; n < list.length; n++) if (list[n].id === active) j = n;
      if (j < 0) return;
      if (e.key === 'ArrowLeft' && list[j - 1]) location.href = rel(list[j - 1].file);
      if (e.key === 'ArrowRight' && list[j + 1]) location.href = rel(list[j + 1].file);
    });
  }

  /* ---------- 组件 ---------- */
  function statCard(opts) {
    var tone = opts.tone ? ' data-tone="' + esc(opts.tone) + '"' : '';
    return '<div class="kai-stat"><span class="kai-label">' + esc(opts.label) + '</span>' +
      '<span class="kai-value">' + esc(opts.value) + (opts.unit ? '<small>' + esc(opts.unit) + '</small>' : '') + '</span>' +
      (opts.delta ? '<span class="kai-delta"' + tone + '>' + esc(opts.delta) + '</span>' : '') + '</div>';
  }

  function bot(size) {
    var s = size || 44, r = s / 2, eye = Math.max(2, Math.round(s * 0.09));
    return '<svg class="kai-bot" width="' + s + '" height="' + s + '" viewBox="0 0 ' + s + ' ' + s + '" aria-hidden="true">' +
      '<circle cx="' + r + '" cy="' + r + '" r="' + (r - 1) + '"/>' +
      '<circle class="kai-bot-eye" cx="' + (r - r * 0.3) + '" cy="' + (r - r * 0.12) + '" r="' + eye + '"/>' +
      '<circle class="kai-bot-eye" cx="' + (r + r * 0.3) + '" cy="' + (r - r * 0.12) + '" r="' + eye + '"/>' +
      '</svg>';
  }

  function stateBlock(opts) {
    return '<div class="kai-state">' + bot(opts.size || 44) +
      '<div><div class="kai-state-title">' + esc(opts.title) + '</div>' +
      '<div class="kai-state-desc">' + esc(opts.desc || '') + '</div></div></div>';
  }

  function tabs(items, activeId, onChange) {
    var box = document.createElement('div');
    box.className = 'kai-tabs';
    box.setAttribute('role', 'tablist');
    items.forEach(function (it) {
      var b = document.createElement('button');
      b.className = 'kai-tab';
      b.type = 'button';
      b.setAttribute('role', 'tab');
      b.setAttribute('aria-selected', String(it.id === activeId));
      b.textContent = it.label;
      b.addEventListener('click', function () {
        Array.prototype.forEach.call(box.children, function (c) { c.setAttribute('aria-selected', 'false'); });
        b.setAttribute('aria-selected', 'true');
        if (onChange) onChange(it.id);
      });
      box.appendChild(b);
    });
    return box;
  }

  global.KAI_UI = {
    pages: PAGES,
    theme: theme,
    mountShell: mountShell,
    statCard: statCard,
    bot: bot,
    stateBlock: stateBlock,
    tabs: tabs,
    esc: esc
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', mountShell);
  } else {
    mountShell();
  }
})(window);
