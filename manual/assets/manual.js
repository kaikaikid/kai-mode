/* kai-mode 使用手册 —— 共享导航、主题与技能表 */

(function () {
  "use strict";

  var NAV = [
    {
      group: "上手",
      items: [
        ["index.html", "这是什么"],
        ["install.html", "装好它"],
      ],
    },
    {
      group: "日常",
      items: [
        ["tickets.html", "开票与施工"],
        ["progress.html", "看进度"],
        ["studio.html", "创作体系"],
        ["others.html", "其他能力"],
      ],
    },
    {
      group: "卡住了",
      items: [["troubleshooting.html", "遇到问题怎么办"]],
    },
    {
      group: "查细节",
      items: [
        ["skills.html", "技能速查"],
        ["plugins.html", "插件与装配"],
      ],
    },
    {
      group: "手册之外 · 三个独立页面",
      items: [
        ["http://127.0.0.1:3425/a/i5fidc6ilfpvj4ril6q6ogd4wm/#page-structure", "结构快照（机器生成）"],
        ["http://127.0.0.1:3425/a/rd5u47nokqchzmnfj2xgxbw7v4/", "记忆控制台（启停）"],
        ["assets/full-map.html", "旧结构图（11/09 停更）"],
      ],
    },
  ];

  function currentPage() {
    var name = location.pathname.split("/").pop();
    return name && name !== "" ? name : "index.html";
  }

  /* 手册本体留在本地文件夹（九页 + assets，多页结构不打散）。
     打包成单页发布到 magpie artifacts 后，相对路径会落到 artifact 站点上 404，
     所以非手册形态一律用 file:/// 绝对地址回本地手册。 */
  var MANUAL_HOME_LOCAL = "file:///D:/kaikaikid/tools/kai-mode/manual/index.html";

  /* 四层入口：手册 / 结构快照 / 排障 / 记忆控制台。
     顺序即层级，改标题前缀时这里和 artifacts 的 title 必须同步。 */
  var ENTRIES = [
    ["index.html", "手册", "manual"],
    ["http://127.0.0.1:3425/a/i5fidc6ilfpvj4ril6q6ogd4wm/#page-structure", "结构快照", "structure"],
    ["http://127.0.0.1:3425/a/fzy2gg4mvdy3nft5fik7waudzm/", "排障", "troubleshoot"],
    ["http://127.0.0.1:3425/a/rd5u47nokqchzmnfj2xgxbw7v4/", "记忆控制台", "console"],
  ];

  var ROLE_BADGE = {
    manual: "使用手册",
    troubleshooting: "排障手册",
    structure: "结构快照",
    console: "记忆控制台",
  };

  /* 打包成单页时 build_manual_page.py 会注入 kai-page-role，用它区分形态 */
  function pageRole() {
    var m = document.querySelector('meta[name="kai-page-role"]');
    var v = m ? m.getAttribute("content") : "";
    return ROLE_BADGE[v] ? v : "manual";
  }

  function pageLabel(here) {
    var label = "";
    NAV.forEach(function (g) {
      g.items.forEach(function (it) {
        if (it[0] === here) label = it[1];
      });
    });
    if (label) return label;
    return (document.title.split("·")[0] || "").trim() || "使用手册";
  }

  /* 顶部条：任何一页第一眼都知道「我在哪一套里、还有哪几页」 */
  function renderTopbar() {
    var shell = document.querySelector(".shell");
    if (!shell || document.querySelector(".topbar")) return;
    var role = pageRole();
    var home = role === "manual" ? "index.html" : MANUAL_HOME_LOCAL;
    var badge = ROLE_BADGE[role];
    var html =
      '<header class="topbar">' +
      '<a class="topbar-home" href="' + home + '"><span class="dot"></span>kai-mode</a>' +
      '<span class="role-badge ' + role + '">' + badge + "</span>" +
      (role === "manual"
        ? '<nav class="crumbs" aria-label="面包屑"><a href="' + home + '">手册</a> › <b>' +
          escapeHtml(pageLabel(currentPage())) + "</b></nav>"
        : "") +
      '<div class="topbar-actions"><div class="entry-links">';
    ENTRIES.forEach(function (e) {
      var cur = e[2] === role ? ' aria-current="true"' : "";
      var href = e[2] === "manual" && role !== "manual" ? MANUAL_HOME_LOCAL : e[0];
      html += '<a href="' + href + '"' + cur + ">" + e[1] + "</a>";
    });
    html += "</div></div></header>";
    shell.insertAdjacentHTML("beforebegin", html);
  }

  function renderNav() {
    var host = document.getElementById("side-nav");
    if (!host) return;
    /* 单页形态（artifact）：没有同级页面可跳，侧栏改成本页章节 */
    if (pageRole() !== "manual") {
      var heads = [].slice.call(document.querySelectorAll("main h2"));
      heads.forEach(function (h, i) {
        if (!h.id) h.id = "sec-" + (i + 1);
      });
      var buf = '<p class="nav-ttl">本页章节</p><ul class="nav-list">';
      heads.forEach(function (h, i) {
        buf +=
          '<li><a href="#' + h.id + '"><span class="no">' + String(i + 1).padStart(2, "0") +
          '</span><span class="tx">' + escapeHtml(h.textContent.trim()) + "</span></a></li>";
      });
      buf += "</ul>";
      host.innerHTML = heads.length ? buf : "";
      return;
    }
    var current = currentPage();
    var html = "";
    NAV.forEach(function (group) {
      html += '<div class="nav-group"><h2>' + group.group + "</h2>";
      group.items.forEach(function (item) {
        var href = item[0];
        var label = item[1];
        var currentAttr = href === current ? ' aria-current="page"' : "";
        html += '<a href="' + href + '"' + currentAttr + ">" + label + "</a>";
      });
      html += "</div>";
    });
    host.innerHTML = html;
  }

  function initTheme() {
    var key = "kai-manual-theme";
    var root = document.documentElement;
    var saved = null;
    try {
      saved = localStorage.getItem(key);
    } catch (e) {}
    if (!saved && window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches) {
      saved = "dark";
    }
    if (saved === "dark") root.setAttribute("data-theme", "dark");

    var btn = document.getElementById("theme-btn");
    if (!btn) return;

    function label() {
      btn.textContent = root.getAttribute("data-theme") === "dark" ? "浅色" : "深色";
    }
    label();
    btn.addEventListener("click", function () {
      var next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try {
        localStorage.setItem(key, next);
      } catch (e) {}
      label();
    });
  }

  function initMenu() {
    var btn = document.getElementById("menu-btn");
    var side = document.querySelector(".side");
    if (!btn || !side) return;
    btn.addEventListener("click", function () {
      side.classList.toggle("open");
      var open = side.classList.contains("open");
      btn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  function escapeHtml(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function initSkills() {
    var host = document.getElementById("skills-groups");
    var input = document.getElementById("skill-filter");
    var count = document.getElementById("skills-count");
    if (!host) return;

    var skills = window.KAI_SKILLS || [];
    var GROUPS = ["酒馆冒险团与安装", "执行内核", "武器集", "看板", "想法池", "事故与运维", "支持能力", "外部方法"];

    function rowHtml(s) {
      var version = s.version ? '<span class="badge">v' + escapeHtml(s.version) + "</span>" : "";
      var command = s.command ? "<code>" + escapeHtml(s.command) + "</code>" : '<span class="d-l">—</span>';
      return (
        "<tr>" +
        "<td>" + escapeHtml(s.plugin) + "</td>" +
        "<td><strong>" + escapeHtml(s.skill) + "</strong>" + version + "</td>" +
        "<td>" + escapeHtml(s.oneLine) + "</td>" +
        "<td>" + escapeHtml(s.trigger || "—") + "</td>" +
        "<td>" + command + "</td>" +
        "</tr>"
      );
    }

    function render(query) {
      var q = String(query || "").trim().toLowerCase();
      var filtered = skills.filter(function (s) {
        if (!q) return true;
        return [s.group, s.plugin, s.skill, s.oneLine, s.trigger, s.command, s.version]
          .join(" ")
          .toLowerCase()
          .indexOf(q) !== -1;
      });

      var byGroup = {};
      filtered.forEach(function (s) {
        var key = s.group || "其他";
        if (!byGroup[key]) byGroup[key] = [];
        byGroup[key].push(s);
      });

      var html = "";
      GROUPS.forEach(function (group) {
        var items = byGroup[group] || [];
        if (q && items.length === 0) return;
        var rows = items.map(rowHtml).join("");
        if (!rows) {
          rows = '<tr><td colspan="5" class="empty">这一类没有匹配的技能。</td></tr>';
        }
        html +=
          '<details class="skill-group" open>' +
          '<summary><span>' + escapeHtml(group) + '</span><span class="badge">' + items.length + "</span></summary>" +
          '<div class="table-wrap"><table>' +
          "<thead><tr><th>插件</th><th>技能</th><th>一句话</th><th>触发口令</th><th>命令</th></tr></thead>" +
          "<tbody>" + rows + "</tbody></table></div>" +
          "</details>";
      });

      host.innerHTML = html || '<p class="empty">没有匹配的技能，换个词试试。</p>';
      if (count) {
        count.textContent = "显示 " + filtered.length + " / " + skills.length + " 个技能";
      }
    }

    render("");
    if (input) {
      input.addEventListener("input", function () {
        render(input.value);
      });
    }
  }

  /* 回顶：长页不必再滚回顶上 */
  function initToTop() {
    var btn = document.createElement("button");
    btn.type = "button";
    btn.className = "to-top";
    btn.textContent = "回顶部";
    btn.addEventListener("click", function () {
      window.scrollTo({ top: 0, behavior: "smooth" });
    });
    document.body.appendChild(btn);
    function onScroll() {
      btn.classList.toggle("show", (window.pageYOffset || 0) > 640);
    }
    window.addEventListener("scroll", onScroll, { passive: true });
    onScroll();
  }

  /* 页内目录：宽屏固定右侧，随滚动高亮当前一节 */
  function initPageToc() {
    var main = document.querySelector("main.page") || document.querySelector("main");
    if (!main) return;
    var heads = [].slice.call(main.querySelectorAll("h2"));
    var usable = heads.filter(function (h) {
      return h.textContent.trim().length > 0;
    });
    if (usable.length < 3) return;

    var box = document.createElement("nav");
    box.className = "page-toc";
    box.setAttribute("aria-label", "本页目录");
    var html = '<div class="toc-title">本页目录</div>';
    usable.forEach(function (h, i) {
      if (!h.id) h.id = "toc-" + (i + 1);
      html += '<a href="#' + h.id + '">' + escapeHtml(h.textContent.trim()) + "</a>";
    });
    box.innerHTML = html;
    document.body.appendChild(box);

    var links = [].slice.call(box.querySelectorAll("a"));
    if (!("IntersectionObserver" in window)) return;
    var io = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (en) {
          if (!en.isIntersecting) return;
          links.forEach(function (a) {
            a.classList.toggle("active", a.getAttribute("href") === "#" + en.target.id);
          });
        });
      },
      { rootMargin: "-15% 0px -70% 0px" }
    );
    usable.forEach(function (h) {
      io.observe(h);
    });
  }

  /* 键盘：t 切主题、/ 找搜索框、← → 翻页 */
  function initKeyboard() {
    var pages = [
      "index.html",
      "install.html",
      "tickets.html",
      "progress.html",
      "studio.html",
      "others.html",
      "troubleshooting.html",
      "skills.html",
      "plugins.html",
    ];
    document.addEventListener("keydown", function (e) {
      var tag = (e.target && e.target.tagName) || "";
      if (/input|textarea|select/i.test(tag) || e.metaKey || e.ctrlKey || e.altKey) return;
      var here = currentPage();
      var idx = pages.indexOf(here);
      if (e.key === "t" || e.key === "T") {
        var themeBtn = document.getElementById("theme-btn");
        if (themeBtn) {
          themeBtn.click();
          e.preventDefault();
        }
        return;
      }
      if (e.key === "/") {
        var search = document.querySelector(".search");
        if (search) {
          search.focus();
          e.preventDefault();
        }
        return;
      }
      if (idx >= 0 && (e.key === "ArrowRight" || e.key === "ArrowLeft")) {
        var next = e.key === "ArrowRight" ? pages[idx + 1] : pages[idx - 1];
        if (next) location.href = next;
      }
    });
  }

  function init() {
    renderTopbar();
    renderNav();
    initTheme();
    initMenu();
    initSkills();
    initToTop();
    initPageToc();
    initKeyboard();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
