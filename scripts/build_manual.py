#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统一手册生成器
=================
把 manual/ 下的手册正文接入 build_ui 统一外壳，产出单文件 HTML。

用法：
    python scripts/build_manual.py            # 生成 manual/*.html
    python scripts/build_manual.py --check    # 只校验（不写盘），不一致返回 1

约定：
  1. 正文源是 manual/_legacy/*.html（首次运行自动从 manual/ 现有页备份过去）。
     生成器只读 _legacy，写 manual/*.html，因此可反复重建、幂等。
  2. 页面不再手写顶栏/侧栏/翻页/主题：全部由 ui/kai-ui.js 按 ui/pages.json 渲染。
  3. 手册页在 manual/ 子目录，head 里写 <meta name="kai-base" content="../">，
     kai-ui.js 用它把注册表里的仓库根相对路径重算成当前目录相对路径。
  4. 样式内联 manual/assets/manual.css（全部走 ui/tokens.css 变量，无退役色值），
     再叠一段外壳适配补丁（旧壳的 .shell/.side/.pager 布局不再参与）。
  5. 技能速查页在构建期静态渲染（数据取 manual/assets/skills-data.js），
     不依赖运行时 JavaScript；筛选只做本地过滤。
"""

from __future__ import annotations

import io
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_ui  # noqa: E402

ROOT = os.path.dirname(HERE)
MANUAL = os.path.join(ROOT, "manual")
LEGACY = os.path.join(MANUAL, "_legacy")
CSS_PATH = os.path.join(MANUAL, "assets", "manual.css")
SKILLS_JS = os.path.join(MANUAL, "assets", "skills-data.js")

# (文件名, 注册表 id, 页面标题, 副标题)
PAGES = [
    ("index.html", "what", "kai-mode · 这是什么",
     "一句话说清你想要什么，它变成一张票，派给固定角色去做、去查，做完留记录。"),
    ("install.html", "install", "kai-mode · 装好它",
     "把一句安装的话发给 AI，它自己扫缺什么、只装缺的。"),
    ("tickets.html", "tickets", "kai-mode · 开票与施工",
     "开票 → 施工 → 审查 → 发货，一条线走完的最小例子。"),
    ("progress.html", "progress", "kai-mode · 看进度",
     "票到哪一步了、谁在干、卡在哪，三个地方各看什么。"),
    ("studio.html", "studio", "kai-mode · 创作体系",
     "六个岗位、六道门，内容活按部门流水线走。"),
    ("others.html", "others", "kai-mode · 其他能力",
     "想法池、事故处置、运维手册、看板，各管一摊。"),
    ("troubleshooting.html", "troubleshoot", "kai-mode · 遇到问题",
     "按症状查：装不上、跑不动、门禁红、发布失败。"),
    ("skills.html", "skills", "kai-mode · 技能速查",
     "42 个技能分七组，按名字、口令或关键词筛。"),
    ("plugins.html", "plugins", "kai-mode · 插件与装配",
     "七个插件怎么打包、怎么装进六家宿主。"),
]

# page-spec v0 已接管的页：正文源是 ui/artifacts/<id>.spec.json，由
# scripts/render_page_spec.py 统一渲染；build_manual 不再从 _legacy 覆盖它们。
SPEC_PAGES = {
    "index.html": "ui/artifacts/index.spec.json",
    "install.html": "ui/artifacts/install.spec.json",
    "tickets.html": "ui/artifacts/tickets.spec.json",
    "skills.html": "ui/artifacts/skills.spec.json",
    "progress.html": "ui/artifacts/progress.spec.json",
    "studio.html": "ui/artifacts/studio.spec.json",
    "others.html": "ui/artifacts/others.spec.json",
    "plugins.html": "ui/artifacts/plugins.spec.json",
    "troubleshooting.html": "ui/artifacts/troubleshooting.spec.json",
}

# 已失效的 artifact 发布地址 → 本地页（手册是唯一入口，不允许挂死链）
DEAD_ARTIFACTS = {
    "http://127.0.0.1:3425/a/fzy2gg4mvdy3nft5fik7waudzm/": "troubleshooting.html",
    "http://127.0.0.1:3425/a/fzy2gg4mvdy3nft5fik7waudzm": "troubleshooting.html",
    "file:///D:/kaikaikid/tools/kai-mode/manual/index.html": "index.html",
}

# 页面样式只认仓内 .css 文件：生成器不写样式字符串，只读取拼接。
_STYLE_DIR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ui", "styles"))


def _style(name):
    with open(os.path.join(_STYLE_DIR, name), encoding="utf-8") as fh:
        return fh.read()

SHELL_FIT_CSS = _style("manual.shell-fit.css")

SKILLS_FILTER_JS = """
(function () {
  var input = document.getElementById('skill-filter');
  var host = document.getElementById('skills-groups');
  var count = document.getElementById('skills-count');
  if (!input || !host) return;
  var groups = Array.prototype.slice.call(host.querySelectorAll('.skill-group'));
  var rows = Array.prototype.slice.call(host.querySelectorAll('tbody tr'));
  var total = rows.length;
  function apply() {
    var q = String(input.value || '').trim().toLowerCase();
    var shown = 0;
    groups.forEach(function (g) {
      var hit = 0;
      Array.prototype.forEach.call(g.querySelectorAll('tbody tr'), function (tr) {
        var ok = !q || tr.textContent.toLowerCase().indexOf(q) !== -1;
        tr.hidden = !ok;
        if (ok) hit++;
      });
      g.hidden = hit === 0;
      var badge = g.querySelector('summary .badge');
      if (badge) badge.textContent = String(hit);
      shown += hit;
    });
    if (count) count.textContent = '显示 ' + shown + ' / ' + total + ' 个技能';
  }
  input.addEventListener('input', apply);
  apply();
})();
"""


def _read(path: str) -> str:
    return io.open(path, encoding="utf-8").read()


def ensure_legacy() -> None:
    """首次运行：把现有手册页备份到 manual/_legacy，作为正文源。"""
    if os.path.isdir(LEGACY):
        return
    os.makedirs(LEGACY)
    for name, _active, _title, _sub in PAGES:
        src = os.path.join(MANUAL, name)
        if os.path.exists(src):
            shutil.copy2(src, os.path.join(LEGACY, name))
    print("已备份手册正文源 → manual/_legacy/")


def extract_main(html: str) -> str:
    m = re.search(r'<main[^>]*class="page"[^>]*>(.*?)</main>', html, re.S)
    if not m:
        raise SystemExit("未找到 <main class=\"page\">，正文抽取失败")
    inner = m.group(1)
    inner = re.sub(r'<nav[^>]*class="pager"[^>]*>.*?</nav>', "", inner, flags=re.S)
    inner = re.sub(r'<footer[^>]*class="page-foot"[^>]*>.*?</footer>', "", inner, flags=re.S)
    return fix_links(inner.strip())


def fix_links(text: str) -> str:
    for dead, live in DEAD_ARTIFACTS.items():
        text = text.replace('href="' + dead + '"', 'href="' + live + '"')
        text = text.replace(dead, live)
    return text


def load_skills() -> list[dict]:
    """从生成好的 skills-data.js 取技能数据（window.KAI_SKILLS = [...]）。"""
    if not os.path.exists(SKILLS_JS):
        return []
    text = _read(SKILLS_JS)
    i = text.find("[")
    j = text.rfind("]")
    if i < 0 or j < 0:
        return []
    return json.loads(text[i:j + 1])


def esc(value) -> str:
    return (str("" if value is None else value)
            .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def render_skills(inner: str) -> str:
    """技能速查：构建期静态渲染全部技能，运行时只做过滤。"""
    skills = load_skills()
    if not skills:
        return inner
    order = ["酒馆冒险团与安装", "执行内核", "武器集", "看板", "想法池", "事故与运维", "DNA 飞轮"]
    groups: dict[str, list] = {}
    for s in skills:
        groups.setdefault(s.get("group") or "其他", []).append(s)
    names = [g for g in order if g in groups] + [g for g in groups if g not in order]

    blocks = []
    for g in names:
        items = sorted(groups[g], key=lambda x: str(x.get("skill", "")))
        rows = []
        for s in items:
            version = ('<span class="badge">v%s</span>' % esc(s["version"])) if s.get("version") else ""
            command = ('<code>%s</code>' % esc(s["command"])) if s.get("command") else '<span class="d-l">—</span>'
            rows.append(
                "<tr><td>%s</td><td><strong>%s</strong>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                % (esc(s.get("plugin", "")), esc(s.get("skill", "")), version,
                   esc(s.get("oneLine", "")), esc(s.get("trigger", "—")), command))
        blocks.append(
            '<details class="skill-group" open><summary><span>%s</span>'
            '<span class="badge">%d</span></summary><div class="table-wrap"><table>'
            "<thead><tr><th>插件</th><th>技能</th><th>一句话</th><th>触发口令</th><th>命令</th></tr></thead>"
            "<tbody>%s</tbody></table></div></details>" % (esc(g), len(items), "".join(rows)))

    table = "".join(blocks)
    out, done = re.subn(r'(<div id="skills-groups"[^>]*>)\s*(</div>)',
                        lambda m: m.group(1) + table + m.group(2), inner)
    if done == 0:
        # 宿主容器名变了也要兜底：把整段表格追加到正文尾部
        out = inner + '\n<div id="skills-groups">' + table + "</div>"
    out = out.replace("41 份技能", "%d 个技能" % len(skills))
    out = out.replace("42 份技能", "%d 个技能" % len(skills))
    out = re.sub(r"\b47 份技能\b", "%d 个技能" % len(skills), out)
    out = re.sub(r"\b47 个技能\b", "%d 个技能" % len(skills), out)
    return out


def build_one(name: str, active: str, title: str, subtitle: str) -> str:
    inner = extract_main(_read(os.path.join(LEGACY, name)))
    if name == "skills.html":
        inner = render_skills(inner)
    css = _read(CSS_PATH) + SHELL_FIT_CSS
    head_extra = (
        '<meta name="kai-base" content="../">\n'
        '<meta name="kai-page-role" content="manual">\n'
        "<style>\n" + css + "\n</style>"
    )
    tail = ""
    if name == "skills.html":
        tail = "<script>\n" + SKILLS_FILTER_JS + "\n</script>"
    doc = build_ui.document(title, active, inner, subtitle=subtitle, head_extra=head_extra, tail=tail)
    return doc


def main(argv: list[str]) -> int:
    import render_page_spec as _rps
    ensure_legacy()
    check_only = "--check" in argv
    written, stale = [], []
    for name, active, title, subtitle in PAGES:
        if name in SPEC_PAGES:
            spec_path = os.path.join(ROOT, *SPEC_PAGES[name].split("/"))
            spec = json.load(open(spec_path, encoding="utf-8"))
            problems = _rps.validate(spec)
            if problems:
                print("page-spec 校验红：" + name + "：" + "；".join(problems))
                return 1
            doc = _rps.render_page(spec)
        else:
            doc = build_one(name, active, title, subtitle)
        target = os.path.join(MANUAL, name)
        old = _read(target) if os.path.exists(target) else ""
        if old == doc:
            continue
        if check_only:
            stale.append(name)
            continue
        io.open(target, "w", encoding="utf-8", newline="\n").write(doc)
        written.append((name, len(doc)))

    if check_only:
        if stale:
            print("手册产物与正文源不一致：" + "、".join(stale))
            return 1
        print("手册产物与正文源一致（%d 页）" % len(PAGES))
        return 0

    for name, n in written:
        print("  写入 manual/%-22s %6d 字符" % (name, n))
    print("共 %d 页；本次重建 %d 页" % (len(PAGES), len(written)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
