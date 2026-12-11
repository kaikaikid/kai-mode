#!/usr/bin/env python3
"""把 manual/ 下的手写手册页内联成自包含单页，供 magpie artifacts 收编。

用法：
    python scripts/build_manual_page.py --page manual/troubleshooting.html \
        --out <绝对路径>.html --role troubleshooting --peer http://127.0.0.1:3425/a/<id>/

做的事：
1. 把 <link rel="stylesheet" href="assets/manual.css"> 换成内联 <style>；
2. 把 <script src="assets/manual.js"> 换成内联精简脚本（目录由正文 h2 现场生成，不依赖其它页面）；
3. 在 <head> 注入 kai-source-commit / kai-generated / kai-page-role / kai-peer；
4. 把页脚统一成结构页同一口径：HEAD <sha> <subject> · commit <时间> · 页面生成 <时间> · source_commit <sha>；
5. 把源页里的 data-scope="boundary" 块升级为带对侧页面链接的边界声明。

边界：只做单文件内联与口径注入，不改正文内容；不联网、不装依赖。
"""

from __future__ import annotations

import argparse
import html
import subprocess
import sys
from datetime import datetime
from pathlib import Path

REPO_DEFAULT = Path(__file__).resolve().parent.parent

ROLE_LABEL = {
    "troubleshooting": "排障手册",
    "structure": "结构快照",
}

PEER_LABEL = {
    "troubleshooting": "结构与数据流转",
    "structure": "遇到问题 · 排障手册",
}

SCOPE_CSS = """
.scope{margin:0 0 26px;padding:13px 16px;border-left:3px solid #2f6fd0;background:#f2f6fd;border-radius:0 8px 8px 0;font-size:13.5px;line-height:1.75;color:#31415c}
.scope b{color:#1d3557}
.scope a{color:#2f6fd0;text-decoration:none;border-bottom:1px solid currentColor}
[data-theme="dark"] .scope{background:#16202e;border-left-color:#5b9bf0;color:#b9c6d8}
[data-theme="dark"] .scope b{color:#dbe7f7}
[data-theme="dark"] .scope a{color:#7db2f5}
.page-foot .meta{display:block;margin-top:6px;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:11.5px;opacity:.72;word-break:break-all}
"""

INLINE_JS = """
(function(){
  var root = document.documentElement;
  var KEY = 'kai-manual-theme';
  var saved = null;
  try { saved = localStorage.getItem(KEY); } catch (e) {}
  if (saved) root.setAttribute('data-theme', saved);
  var btn = document.getElementById('theme-btn');
  function paint(){
    if (!btn) return;
    btn.textContent = root.getAttribute('data-theme') === 'dark' ? '浅色' : '深色';
  }
  paint();
  if (btn) {
    btn.addEventListener('click', function(){
      var dark = root.getAttribute('data-theme') === 'dark';
      root.setAttribute('data-theme', dark ? 'light' : 'dark');
      paint();
      try { localStorage.setItem(KEY, dark ? 'light' : 'dark'); } catch (e) {}
    });
  }
  var nav = document.getElementById('side-nav');
  var heads = Array.prototype.slice.call(document.querySelectorAll('main h2'));
  heads.forEach(function(h, i){ if (!h.id) h.id = 'sec-' + (i + 1); });
  if (nav && heads.length) {
    var buf = '<p class="nav-ttl">本页目录</p><ul class="nav-list">';
    heads.forEach(function(h, i){
      var no = String(i + 1).padStart(2, '0');
      buf += '<li><a href="#' + h.id + '"><span class="no">' + no + '</span><span class="tx">' +
             h.textContent.replace(/[<>&]/g, '') + '</span></a></li>';
    });
    buf += '</ul>';
    nav.innerHTML = buf;
  }
  var menu = document.getElementById('menu-btn');
  if (menu && nav) {
    menu.addEventListener('click', function(){
      var open = nav.classList.toggle('open');
      menu.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }
})();
"""

NAV_CSS = """
.nav-ttl{margin:14px 0 8px;padding-left:8px;font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;opacity:.6}
.nav-list{list-style:none;margin:0;padding:0}
.nav-list a{display:flex;gap:8px;align-items:baseline;padding:6px 9px;border-radius:7px;text-decoration:none;border-left:2px solid transparent}
.nav-list a:hover{background:rgba(47,111,208,.10);border-left-color:#2f6fd0}
.nav-list .no{flex:0 0 16px;font-family:ui-monospace,Menlo,Consolas,monospace;font-size:10.5px;opacity:.55;text-align:right}
.nav-list .tx{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
"""


def git(*args: str) -> str:
    try:
        out = subprocess.run(
            ["git", *args], cwd=str(REPO_DEFAULT), capture_output=True, text=True,
            encoding="utf-8", errors="replace",
        )
        return out.stdout.strip() if out.returncode == 0 else ""
    except OSError:
        return ""


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def build(page: Path, role: str, peer: str) -> str:
    doc = read(page)
    assets = page.parent / "assets"

    css = read(assets / "manual.css") if (assets / "manual.css").exists() else ""

    link = '<link rel="stylesheet" href="assets/manual.css">'
    if link not in doc:
        raise SystemExit(f"[红] {page} 里没找到 {link}，页面壳可能已改，先对齐再内联")
    doc = doc.replace(link, f"<style>\n{css}\n{SCOPE_CSS}\n{NAV_CSS}\n</style>")

    script = '<script src="assets/manual.js"></script>'
    if script not in doc:
        raise SystemExit(f"[红] {page} 里没找到 {script}，页面壳可能已改，先对齐再内联")
    doc = doc.replace(script, f"<script>{INLINE_JS}</script>")

    # 侧栏品牌不再指向 index.html（单页无同级页）
    doc = doc.replace('<a class="brand" href="index.html">', '<a class="brand" href="#">')

    sha = git("rev-parse", "--short", "HEAD") or "未读取到"
    subject = git("log", "-1", "--format=%s") or ""
    commit_time = git("log", "-1", "--format=%ci") or ""
    generated = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    role_label = ROLE_LABEL.get(role, role)
    peer_label = PEER_LABEL.get(role, "对侧页面")

    head_meta = (
        f'<meta name="kai-source-commit" content="{html.escape(sha)}">\n'
        f'<meta name="kai-generated" content="{html.escape(generated)}">\n'
        f'<meta name="kai-page-role" content="{html.escape(role)}">\n'
    )
    if peer:
        head_meta += f'<meta name="kai-peer" content="{html.escape(peer)}">\n'
    doc = doc.replace("</head>", head_meta + "</head>", 1)

    # 边界声明升级为带对侧链接
    start = doc.find('<div class="scope"')
    if start >= 0:
        end = doc.find("</div>", start) + len("</div>")
        peer_link = (
            f'，结构快照见 <a href="{html.escape(peer)}">{html.escape(peer_label)}</a>' if peer else ""
        )
        doc = doc[:start] + (
            f'<div class="scope"><b>本页边界</b>：这页只答'
            f'「{html.escape(role_label)}」里的事——症状怎么认、处置怎么做；'
            f'不画仓库结构与数据流{peer_link}。</div>'
        ) + doc[end:]

    # 页脚统一口径
    foot_start = doc.find('<footer class="page-foot">')
    if foot_start >= 0:
        foot_end = doc.find("</footer>", foot_start) + len("</footer>")
        peer_a = (
            f'<span><a href="{html.escape(peer)}">{html.escape(peer_label)} →</a></span>' if peer else ""
        )
        doc = doc[:foot_start] + (
            f'<footer class="page-foot">\n'
            f'  <span>{html.escape(role_label)} · 人工维护</span>\n'
            f'  {peer_a}\n'
            f'  <span class="meta">HEAD {html.escape(sha)} {html.escape(subject)} · '
            f'commit {html.escape(commit_time)} · 页面生成 {html.escape(generated)} · '
            f'source_commit {html.escape(sha)}</span>\n'
            f"</footer>"
        ) + doc[foot_end:]

    return doc


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="把手写手册页内联成自包含单页")
    ap.add_argument("--page", required=True, help="源页面，如 manual/troubleshooting.html")
    ap.add_argument("--out", required=True, help="输出文件路径")
    ap.add_argument("--role", default="troubleshooting", help="页面角色：troubleshooting / structure")
    ap.add_argument("--peer", default="", help="对侧页面地址（发布后才有，第二遍发布时回填）")
    args = ap.parse_args(argv)

    page = Path(args.page)
    if not page.is_absolute():
        page = REPO_DEFAULT / page
    if not page.exists():
        print(f"[红] 源页面不存在：{page}", file=sys.stderr)
        return 1

    out = build(page, args.role, args.peer)
    target = Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(out, encoding="utf-8")

    print(f"[绿] 已内联：{page.name} → {target}（{len(out)} 字符）")
    print(f"     角色 {args.role} · 对侧 {args.peer or '未填'} · source_commit "
          f"{git('rev-parse', '--short', 'HEAD') or '未读取到'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
