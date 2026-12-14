#!/usr/bin/env python3
"""把「记忆控制台」运行时页面抓成可内嵌的静态源。

为什么要这一步：记忆控制台没有仓内静态源，页面由
engine/memory/hindsight/memory_console.py 运行时渲染，线上只有 artifact 快照
（pages.json 里 kind=artifact）。要把它内嵌进工作台单文件，就必须先落一份静态
副本，并且在落盘时就把「会把人带走的东西」摘掉——否则嵌进去等于给工作台开了
个后门：它自带的四个入口会跳到别处，artifact 地址还会另开新窗。

本脚本做三件事：
1. 抓 artifact 快照正文；
2. 剥掉页面自带的 .kai-entries-top 顶栏（那是同一套入口的第二份，工作台自己
   的左侧导航已经承担了这个职责，留着只会让用户在两套导航之间迷路）；
3. 注入内嵌护栏：点外链只提示不跳转、window.open 直接废掉、表单不提交。

产物写 ui/dist/memory-console.html，由 scripts/build_workbench.py 的
VIEWER_PAGES 以 iframe srcdoc 方式内嵌（sandbox 不含 allow-popups，也不含
allow-top-navigation，双保险）。

用法：
    python scripts/capture_memory_console.py [--url URL] [--dry-run]
"""

import argparse
import os
import re
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_URL = "http://127.0.0.1:3425/a/rd5u47nokqchzmnfj2xgxbw7v4/"
OUT = os.path.join(ROOT, "ui", "dist", "memory-console.html")

ENTRY_BAR_RE = re.compile(
    r'<div class="kai-entries-top"[^>]*>.*?</div>\s*', re.S | re.I)

GUARD = """<script>
/* 内嵌护栏：这一页现在住在工作台的 iframe 里，外链一律锁死。
   拦的是「把人带走」的动作，不是拦用户用页面本身的功能。 */
(function () {
  window.open = function () { return null; };
  document.addEventListener('click', function (e) {
    var a = e.target && e.target.closest ? e.target.closest('a[href]') : null;
    if (!a) return;
    var href = a.getAttribute('href') || '';
    if (!href || href.charAt(0) === '#') return;
    if (a.target && a.target !== '_self') a.removeAttribute('target');
    if (/^(https?:|file:)/i.test(href)) {
      e.preventDefault();
      e.stopPropagation();
      a.title = '外链已锁：内容都在工作台左侧导航里';
    }
  }, true);
  document.addEventListener('submit', function (e) { e.preventDefault(); }, true);
})();
</script>
"""


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "kai-mode/capture"})
    with urllib.request.urlopen(req, timeout=20) as fh:
        raw = fh.read()
    for enc in ("utf-8", "gb18030"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", "replace")


def strip_entry_bar(html: str) -> tuple:
    hits = ENTRY_BAR_RE.findall(html)
    if len(hits) != 1:
        raise SystemExit("capture_memory_console: 顶栏匹配 %d 处，预期 1 处，先看页面对不对"
                         % len(hits))
    return ENTRY_BAR_RE.sub("", html), len(hits[0])


def inject_guard(html: str) -> str:
    if "</body>" in html:
        return html.replace("</body>", GUARD + "</body>", 1)
    return html + GUARD


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="抓取记忆控制台并落成内嵌用静态源")
    ap.add_argument("--url", default=DEFAULT_URL)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    html = fetch(args.url)
    raw_len = len(html.encode("utf-8"))
    html, bar = strip_entry_bar(html)
    bar_len = len(bar.encode("utf-8"))
    html = inject_guard(html)

    if "kai-entries-top" in html.split("</style>")[-1]:
        raise SystemExit("capture_memory_console: 顶栏没剥干净")

    print("capture_memory_console: 抓取 %d 字节，剥掉顶栏 %d 字节，成稿 %d 字节"
          % (raw_len, bar_len, len(html.encode("utf-8"))))
    if args.dry_run:
        print("capture_memory_console: --dry-run，未写盘")
        return 0

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(html)
    print("capture_memory_console: -> %s" % os.path.relpath(OUT, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main())
