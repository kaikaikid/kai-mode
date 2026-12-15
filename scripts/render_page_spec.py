#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""page-spec v0 渲染器（试点：manual/tickets.html，doc 原型）。

规格来源：unified-ui-spec-plan-2026-12-15 §5（信封 + 通用区块 + 四原型白名单）。
设计：规格只写「有什么」，不写「长什么样」——颜色/字号/间距全部引用 ui/tokens.css。
校验三层：结构校验（本脚本）→ doctor page-spec 门 → 渲染前无裸值。

用法：
    python scripts/render_page_spec.py --spec ui/artifacts/tickets.spec.json
    python scripts/render_page_spec.py --spec ui/artifacts/tickets.spec.json --check
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_ui

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

WHITELIST = {
    "doc": {"heading", "prose", "list", "table", "code", "callout", "details", "figure", "chart"},
    "data": {"stats", "filters", "table", "chart", "details", "empty", "callout"},
    "ops": {"form", "live", "actions", "table", "callout", "details", "empty"},
    "figure": {"figure", "prose", "list", "details", "callout"},
}
ALL_TYPES = set().union(*WHITELIST.values()) | {"heading"}


def _bare_value_problems(obj, path="spec"):
    bad = []
    if isinstance(obj, str):
        if re.search(r"#[0-9a-fA-F]{3,8}\b", obj) or "rgba(" in obj or "rgb(" in obj:
            bad.append(f"{path}: 规格出现裸色值 {obj[:40]!r}（禁止：只用令牌）")
        if re.search(r"\b\d{2,}px\b", obj):
            bad.append(f"{path}: 规格出现裸字号 {obj[:40]!r}（禁止：只用令牌）")
    elif isinstance(obj, dict):
        for k, v in obj.items():
            bad += _bare_value_problems(v, path + "." + k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            bad += _bare_value_problems(v, f"{path}[{i}]")
    return bad


def validate(spec: dict) -> list:
    problems = []
    for field in ("specVersion", "kind", "id", "title", "summary", "nav", "meta", "blocks"):
        if field not in spec:
            problems.append(f"缺字段：{field}")
    kind = spec.get("kind")
    if kind not in WHITELIST:
        problems.append(f"kind 非法：{kind!r}（只认 doc/data/ops/figure）")
    blocks = spec.get("blocks") or []
    if not blocks:
        problems.append("blocks 至少一个")
    allowed = WHITELIST.get(kind, set())
    figures = 0
    for i, b in enumerate(blocks):
        if not isinstance(b, dict):
            problems.append(f"blocks[{i}] 不是对象")
            continue
        t = b.get("type")
        if t == "figure":
            figures += 1
        if t not in ALL_TYPES:
            problems.append(f"blocks[{i}] type 未知：{t!r}")
        elif kind and t not in allowed:
            problems.append(f"blocks[{i}] type {t!r} 不在 {kind} 原型白名单（{kind} 允许：{sorted(allowed)}）")
    if kind == "figure" and figures != 1:
        problems.append(f"figure 原型必须恰一个 figure 区块，实得 {figures}")
    meta = spec.get("meta") or {}
    for field in ("source", "owner"):
        if not meta.get(field):
            problems.append(f"meta 缺 {field}")
    problems += _bare_value_problems(spec)
    title = spec.get("title") or ""
    if len(title) > 40:
        problems.append(f"title 超过 40 字（{len(title)}）")
    return problems


def _esc(text: str) -> str:
    return html.escape(str(text or ""), quote=True)


def _inline(text: str) -> str:
    """有限行内 Markdown：只认 [label](href)，href 限相对路径/http/https/#锚点。"""
    raw = _esc(text)

    def repl(m):
        label, href = m.group(1), m.group(2)
        if href.startswith(("javascript:", "data:")):
            return label
        return '<a href="' + href + '">' + label + "</a>"

    return re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", repl, raw)


def render_inner(spec: dict) -> str:
    out = ['<p class="kicker">' + _esc((spec.get("nav") or {}).get("group", "")) + "</p>"]
    out.append("<h1>" + _esc(spec["title"]) + "</h1>")
    if spec.get("summary"):
        out.append('<p class="lede">' + _esc(spec["summary"]) + "</p>")
    toc = [b for b in spec["blocks"] if b.get("type") == "heading" and b.get("id")]
    if toc:
        out.append('<nav class="toc"><ol>')
        for b in toc:
            out.append('<li><a href="#' + _esc(b["id"]) + '">' + _esc(b.get("text", "")) + "</a></li>")
        out.append("</ol></nav>")
    for b in spec["blocks"]:
        t = b.get("type")
        if t == "heading":
            lvl = int(b.get("level", 2))
            aid = (' id="' + _esc(b["id"]) + '"') if b.get("id") else ""
            out.append(f"<h{lvl}{aid}>{_esc(b.get('text', ''))}</h{lvl}>")
        elif t == "prose":
            out.append("<p>" + _inline(b.get("text", "")) + "</p>")
        elif t == "list":
            # 卡片列表：items 是 {title,text} 且非有序时，走 cards 布局（manual 既有样式）。
            items = b.get("items", [])
            if not b.get("ordered") and items and all(isinstance(x, dict) for x in items):
                out.append('<div class="cards">')
                for item in items:
                    out.append('<div class="card"><h3>' + _inline(item.get("title", "")) + "</h3><p>" + _inline(item.get("text", "")) + "</p></div>")
                out.append("</div>")
            else:
                tag = "ol" if b.get("ordered") else "ul"
                cls = ' class="steps"' if b.get("ordered") else ""
                out.append(f"<{tag}{cls}>")
                for item in items:
                    if isinstance(item, dict):
                        out.append("<li><h3>" + _inline(item.get("title", "")) + "</h3><p>" + _inline(item.get("text", "")) + "</p></li>")
                    else:
                        out.append("<li>" + _inline(item) + "</li>")
                out.append(f"</{tag}>")
        elif t == "table":
            cols = b.get("columns", []) or []
            out.append('<div class="table-wrap"><table><thead><tr>')
            for c in cols:
                out.append("<th>" + _esc(c.get("label", c.get("key", ""))) + "</th>")
            out.append("</tr></thead><tbody>")
            for row in b.get("rows", []):
                out.append("<tr>")
                for c in cols:
                    key = c.get("key", "")
                    val = row.get(key, "") if isinstance(row, dict) else ""
                    out.append("<td>" + _esc(val) + "</td>")
                out.append("</tr>")
            out.append("</tbody></table></div>")
        elif t == "code":
            out.append('<pre class="code" data-lang="' + _esc(b.get("lang", "")) + '"><code>' + _esc(b.get("text", "")) + "</code></pre>")
        elif t == "callout":
            out.append('<div class="callout" data-tone="' + _esc(b.get("tone", "info")) + '">')
            if b.get("title"):
                out.append('<span class="label">' + _esc(b["title"]) + "</span>")
            out.append("<p>" + _inline(b.get("text", "")) + "</p></div>")
        elif t == "details":
            out.append('<details class="fold"><summary>' + _esc(b.get("summary", "")) + '</summary><div class="fold-body">')
            for nb in (b.get("blocks") or []):
                out.append(render_block(nb))
            out.append("</div></details>")
        elif t == "chart":
            ch = b.get("chart") or {}
            out.append('<div class="chart" data-chart-type="' + _esc(ch.get("type", "")) + '"><h3>' + _esc(ch.get("title", "")) + "</h3>")
            if ch.get("unit"):
                out.append('<p class="chart-unit">' + _esc(ch["unit"]) + "</p>")
            out.append("</div>")
        elif t == "figure":
            out.append('<figure class="figure"><figcaption>' + _esc(b.get("caption", "")) + "</figcaption></figure>")
        elif t == "stats":
            out.append('<div class="stats">')
            for it in (b.get("items") or []):
                out.append('<div class="stat"><span class="label">' + _esc(it.get("label", "")) + '</span><strong>' + _esc(it.get("value", "")) + "</strong></div>")
            out.append("</div>")
        elif t == "filters":
            out.append('<div class="filters">')
            for fd in (b.get("fields") or []):
                out.append('<label>' + _esc(fd.get("label", fd.get("key", ""))) + '<input data-filter="' + _esc(fd.get("key", "")) + '"></label>')
            out.append("</div>")
        elif t == "form":
            out.append('<form class="form" data-action="' + _esc((b.get("submit") or {}).get("action", "")) + '">')
            for fd in (b.get("fields") or []):
                req = " required" if fd.get("required") else ""
                out.append('<label>' + _esc(fd.get("label", fd.get("key", ""))) + '<input name="' + _esc(fd.get("key", "")) + '" type="text"' + req + "></label>")
            out.append('<button type="submit">' + _esc((b.get("submit") or {}).get("label", "提交")) + "</button></form>")
        elif t == "live":
            out.append('<div class="live" data-endpoint="' + _esc(b.get("endpoint", "")) + '" data-refresh="' + str(b.get("refreshSeconds", 60)) + '">' + _esc(b.get("fallback", "服务未连上")) + "</div>")
        elif t == "actions":
            out.append('<div class="actions">')
            for it in (b.get("items") or []):
                out.append('<button type="button" data-action="' + _esc(it.get("action", "")) + '">' + _esc(it.get("label", "")) + "</button>")
            out.append("</div>")
        elif t == "empty":
            out.append('<div class="empty"><h3>' + _esc(b.get("title", "")) + "</h3><p>" + _esc(b.get("text", "")) + "</p></div>")
    return "\n".join(out)


def render_block(b: dict) -> str:
    tmp = {"type": b.get("type")}
    if b.get("type") == "prose":
        tmp["text"] = b.get("text", "")
        return "<p>" + _esc(tmp["text"]) + "</p>"
    return ""


def render_page(spec: dict) -> str:
    nav = spec.get("nav") or {}
    active = {
        "manual-index": "what",
        "manual-install": "install",
        "manual-tickets": "tickets",
        "manual-skills": "skills",
        "manual-progress": "progress",
        "manual-studio": "studio",
        "manual-others": "others",
        "manual-plugins": "plugins",
        "manual-troubleshoot": "troubleshoot",
    }.get(spec["id"], spec["id"])
    title = spec["title"]
    full_title = "kai-mode · " + title if not title.startswith("kai-mode") else title
    head_extra = ""
    manual_css = open(os.path.join(ROOT, "manual", "assets", "manual.css"), encoding="utf-8").read().strip()
    if manual_css:
        head_extra = "<style>\n/* kai-manual (generated by render_page_spec) */\n" + manual_css + "\n</style>"
    inner = render_inner(spec)
    return build_ui.document(full_title, active, inner, "", "#FFFFFF", head_extra)


def main() -> int:
    ap = argparse.ArgumentParser(description="page-spec v0 渲染器")
    ap.add_argument("--spec", required=True, help="规格 JSON 路径（相对仓根或绝对）")
    ap.add_argument("--out", default=None, help="输出 HTML（缺省：仓根下对应 manual/*.html）")
    ap.add_argument("--check", action="store_true", help="只校验不写盘")
    a = ap.parse_args()
    spec_path = a.spec if os.path.isabs(a.spec) else os.path.join(ROOT, a.spec)
    spec = json.load(open(spec_path, encoding="utf-8"))
    problems = validate(spec)
    if problems:
        for p in problems:
            print("[红]", p)
        return 1
    print(f"[校验绿] {spec['id']} kind={spec['kind']} blocks={len(spec['blocks'])}")
    if a.check:
        return 0
    default_out = {
        "manual-index": "index.html",
        "manual-install": "install.html",
        "manual-tickets": "tickets.html",
        "manual-skills": "skills.html",
        "manual-progress": "progress.html",
        "manual-studio": "studio.html",
        "manual-others": "others.html",
        "manual-plugins": "plugins.html",
        "manual-troubleshoot": "troubleshooting.html",
    }.get(spec["id"], "tickets.html")
    out_path = a.out or os.path.join(ROOT, "manual", default_out)
    html_text = render_page(spec)
    with open(out_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(html_text)
    print(f"[写出] {out_path} {len(html_text)} bytes")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
