#!/usr/bin/env python3
"""kai-mode 统一 UI 构建器（零依赖，纯标准库）。

职责
----
1. 把 ui/tokens.css + ui/kai-ui.js + ui/pages.json 打成可内联的两段资产，
   供各 Python 生成器与手工页统一引用（发布为单文件 HTML 时直接内联）。
2. 提供 gizmo 级 API 给生成器：inline_style() / inline_script() / shell()。
3. `--check` 扫描全站 HTML 的违规色值与未迁移页面，供 doctor 门禁调用。

用法
----
    python scripts/build_ui.py            # 构建 ui/dist/*
    python scripts/build_ui.py --check    # 门禁扫描，违规 rc=1

在生成器中：
    sys.path.insert(0, os.path.dirname(__file__))
    import build_ui
    head = build_ui.inline_style() + build_ui.inline_script()
    body = build_ui.shell('progress', '<h1>看进度</h1>…')
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UI_DIR = os.path.join(ROOT, "ui")
DIST_DIR = os.path.join(UI_DIR, "dist")

TOKENS = os.path.join(UI_DIR, "tokens.css")
UI_JS = os.path.join(UI_DIR, "kai-ui.js")
PAGES = os.path.join(UI_DIR, "pages.json")

# 已退役色值：任何页面出现即违规（历史 8 套色板的残留）
BANNED = {
    "#faf9f5": "旧纸色（改用 --paper / --card）",
    "#141413": "旧墨色（改用 --ink）",
    "#d97757": "旧强调橙（改用 --ochre）",
    "#b3542f": "旧强调橙深（改用 --ochre）",
    "#4c8dff": "控制台蓝（退役）",
    "#2563eb": "审查台蓝（退役）",
    "#22d3ee": "全图青（退役）",
    "#67e8f9": "全图青浅（退役）",
    "#3fb950": "job 绿（改用 --olive）",
    "#3ddc84": "控制台绿（改用 --olive）",
    "#0f172a": "全图墨蓝（改用 --ink）",
    "#0f1216": "job 底色（改用 dark --paper）",
    "#0f1115": "控制台底色（改用 dark --paper）",
    "#f6f8fa": "审查台底色（改用 --paper）",
    "#eda283": "看板皮肤深色强调橙（改用 --ochre 系令牌）",
    "#8f4325": "看板皮肤强调橙深（改用 --ochre 系令牌）",
}

# 退役色值的 rgba/rgb 形态：与 BANNED 同罪，只认三元组不认透明度。
# 页面要半透明一律用 ui/tokens.css 里的 --halo-* / --ink-* 令牌。
BANNED_RGB = {
    (217, 119, 87): "旧强调橙 rgba 形态（改用 var(--halo-1)/var(--halo-2)）",
    (250, 249, 245): "旧纸色 rgba 形态（改用 var(--paper)/var(--ink-28)）",
    (20, 20, 19): "旧墨色 rgba 形态（改用 var(--ink-72)/var(--ink-28)）",
}

RGB_RE = re.compile(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})", re.I)

# 页面自建 CSS 不得改写的字号宿主（字号只能来自 ui/tokens.css 的 --fs-* 令牌）
SCALE_SELECTORS = ("body", "h1", "h2")
FS_TOKEN_RE = re.compile(r"var\(\s*--fs-[a-z0-9-]+\s*\)")

# 门禁扫描目标（人看得见的页面）
SCAN = [
    "kai-mode-manual.html",
    "kai-mode-structure-flow.html",
    "manual/index.html",
    "manual/install.html",
    "manual/others.html",
    "manual/plugins.html",
    "manual/progress.html",
    "manual/skills.html",
    "manual/studio.html",
    "manual/tickets.html",
    "manual/troubleshooting.html",
    "manual/assets/full-map.html",
    "boards/kai-mode/index.html",
    "state/jobs/dashboard.html",
    "engine/memory/hindsight/ui/index.html",
    "engine/memory/hindsight/console_artifact.html",
    "console/dist/kai-console.html",
    "workbench/dist/index.html",
]

HEX_RE = re.compile(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")


def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def load() -> dict:
    """读三件套原始文本。缺文件直接报错，不静默降级。"""
    missing = [p for p in (TOKENS, UI_JS, PAGES) if not os.path.exists(p)]
    if missing:
        raise SystemExit("build_ui: 缺少 UI 源文件：" + "、".join(os.path.relpath(p, ROOT) for p in missing))
    return {
        "css": _read(TOKENS),
        "js": _read(UI_JS),
        "pages": json.loads(_read(PAGES)),
    }


def inline_style(bundle: dict | None = None) -> str:
    b = bundle or load()
    return "<style>\n/* kai-mode tokens (generated) */\n" + b["css"].strip() + "\n</style>"


def _css_block(css: str, sel: str) -> str:
    """按选择器取出一段 {...} 原文，取不到返回空串。"""
    i = css.find(sel + " {")
    if i < 0:
        return ""
    j = css.find("{", i)
    depth = 0
    for k in range(j, len(css)):
        if css[k] == "{":
            depth += 1
        elif css[k] == "}":
            depth -= 1
            if depth == 0:
                return css[i:k + 1]
    return ""


def inline_tokens(bundle: dict | None = None, media_dark: bool = True) -> str:
    """只输出变量层（:root + 暗色），给自建 CSS 的页面复用令牌，不引入组件样式。"""
    b = bundle or load()
    root = _css_block(b["css"], ":root")
    dark = _css_block(b["css"], 'html[data-theme="dark"]')
    out = "<style>\n/* kai-mode tokens (vars only, generated) */\n" + root + "\n"
    if dark:
        out += dark + "\n"
        if media_dark:
            out += "@media (prefers-color-scheme: dark) {\n" + dark.replace('html[data-theme="dark"]', ":root") + "\n}\n"
    return out + "</style>"


def inline_script(bundle: dict | None = None, pages_url: str = "assets/kai-pages.js") -> str:
    """内联组件脚本；同时把注册表注入 window.KAI_PAGES（file:// 下不能 fetch）。"""
    b = bundle or load()
    payload = json.dumps(b["pages"], ensure_ascii=False, separators=(",", ":"))
    # 防御：脚本体里任何字面 </script 都会提前闭合 script 块，必须转义
    js = b["js"].strip().replace("</script", "<\\/script")
    return (
        "<script>window.KAI_PAGES=" + payload + ";</script>\n"
        "<script>\n/* kai-ui (generated) */\n" + js + "\n</script>"
    )


def shell(active: str, inner: str, title: str = "", subtitle: str = "") -> str:
    """统一外壳：页面只提供 header 文案与内容，导航由注册表渲染。"""
    head = ""
    if title:
        head += "<header><h1>" + title + "</h1>"
        if subtitle:
            head += "<p>" + subtitle + "</p>"
        head += "</header>"
    return (
        '<div data-kai-shell data-kai-active="' + active + '">\n'
        + head
        + '<div class="kai-main-body">\n' + inner + "\n</div>\n</div>"
    )


def document(title: str, active: str, inner: str, subtitle: str = "", theme_color: str = "#FFFFFF",
             head_extra: str = "", tail: str = "") -> str:
    """完整单文件文档（发布用）。

    head_extra：页面自带的 <meta>/<style>，插在令牌层之后、</head> 之前；
    tail：页面自带脚本，插在组件脚本之后、</body> 之前（确保外壳先挂载）。
    """
    b = load()
    return (
        "<!doctype html>\n<html lang=\"zh-CN\" data-theme=\"light\">\n<head>\n"
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="theme-color" content="' + theme_color + '">\n'
        "<title>" + title + "</title>\n"
        + inline_style(b) + "\n"
        + (head_extra.strip() + "\n" if head_extra.strip() else "")
        + "</head>\n<body>\n"
        + shell(active, inner, title.split(" · ")[0], subtitle) + "\n"
        + inline_script(b) + "\n"
        + (tail.strip() + "\n" if tail.strip() else "")
        + "</body>\n</html>\n"
    )


PREVIEW_INNER = """
<div class="kai-grid">
  <div class="kai-card kai-card--span3"><div class="kai-stat"><span class="kai-label">门禁项</span><span class="kai-value">54</span><span class="kai-delta" data-tone="up">绿 52 · 红 0</span></div></div>
  <div class="kai-card kai-card--span3"><div class="kai-stat"><span class="kai-label">结构节点</span><span class="kai-value">26</span><span class="kai-delta">svg 1 · 图例 6</span></div></div>
  <div class="kai-card kai-card--span3"><div class="kai-stat"><span class="kai-label">页面</span><span class="kai-value">17</span><span class="kai-delta" data-tone="warn">收敛至 4</span></div></div>
  <div class="kai-card kai-card--span3"><div class="kai-stat"><span class="kai-label">色板</span><span class="kai-value">1</span><span class="kai-delta" data-tone="up">由 8 套统一</span></div></div>

  <div class="kai-card kai-card--span6">
    <h2>状态位</h2>
    <div class="kai-state" style="background:var(--soft)">
      <svg class="kai-bot" width="44" height="44" viewBox="0 0 44 44" aria-hidden="true"><circle cx="22" cy="22" r="21"/><circle class="kai-bot-eye" cx="15.4" cy="19.4" r="4"/><circle class="kai-bot-eye" cx="28.6" cy="19.4" r="4"/></svg>
      <div><div class="kai-state-title">还没有内容</div><div class="kai-state-desc">空 / 载入 / 失败 / 成功四态共用这一套。</div></div>
    </div>
  </div>

  <div class="kai-card kai-card--span6">
    <h2>语义色</h2>
    <p style="color:var(--ink-55);font-size:12px">一个屏最多一个强调，颜色只用于状态与数据。</p>
    <div class="kai-legend" style="margin-top:12px">
      <span><i style="background:var(--ink)"></i>层 1 结构</span>
      <span><i style="background:var(--olive)"></i>通过</span>
      <span><i style="background:var(--ochre)"></i>需注意</span>
      <span><i style="background:var(--lilac)"></i>AI 产物</span>
      <span><i style="background:var(--wine)"></i>阻塞</span>
    </div>
  </div>

  <div class="kai-card">
    <h2>按钮与芯片</h2>
    <p style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin:0">
      <button class="kai-btn kai-btn--primary" type="button">保存改动</button>
      <button class="kai-btn" type="button">取消</button>
      <span class="kai-chip" data-tone="ok">通过</span>
      <span class="kai-chip" data-tone="fail">失败</span>
      <span class="kai-chip" data-tone="warn">待复核</span>
      <span class="kai-chip" data-tone="ai">模型产出</span>
    </p>
  </div>

  <div class="kai-card">
    <h2>表格</h2>
    <table class="kai-table">
      <thead><tr><th>页面</th><th>形态</th><th>状态</th></tr></thead>
      <tbody>
        <tr><td class="kai-key">manual/index.html</td><td>手写多页</td><td><span class="kai-dot" data-tone="warn"></span> 待迁移</td></tr>
        <tr><td class="kai-key">structure-flow</td><td>单文件 + 内联 SVG</td><td><span class="kai-dot" data-tone="warn"></span> 待迁移</td></tr>
        <tr><td class="kai-key">ui/tokens.css</td><td>唯一令牌</td><td><span class="kai-dot" data-tone="ok"></span> 已就位</td></tr>
      </tbody>
    </table>
  </div>
</div>
"""


def build(write: bool = True) -> dict:
    b = load()
    os.makedirs(DIST_DIR, exist_ok=True)
    css_out = os.path.join(DIST_DIR, "kai-ui.css")
    js_out = os.path.join(DIST_DIR, "kai-ui.js")
    preview_out = os.path.join(DIST_DIR, "preview.html")

    if write:
        with open(css_out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("/* generated by scripts/build_ui.py · 勿手改 */\n" + b["css"])
        with open(js_out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("/* generated by scripts/build_ui.py · 勿手改 */\n")
            fh.write("window.KAI_PAGES=" + json.dumps(b["pages"], ensure_ascii=False, separators=(",", ":")) + ";\n")
            fh.write(b["js"])
        with open(preview_out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(document("kai-mode · 设计系统预览", "manual", PREVIEW_INNER,
                              "一套令牌、一个外壳、一份注册表。此页为统一 UI 的验收基准。"))

    return {
        "css_bytes": len(b["css"].encode("utf-8")),
        "js_bytes": len(b["js"].encode("utf-8")),
        "entries": len(b["pages"].get("entries", [])),
        "nav_items": sum(len(g.get("items", [])) for g in b["pages"].get("nav", [])),
        "dist": DIST_DIR,
    }


CSS_RULE_RE = re.compile(r"([^{}]+)\{([^{}]*)\}", re.S)
LITERAL_SIZE_RE = re.compile(r"\d+(?:\.\d+)?\s*(?:px|rem|em|pt|%)|clamp\(|calc\(")


def scan_text(text: str) -> dict:
    """统计文本里的退役色命中：{形态: 次数}，形态形如 '#d97757' 或 'rgb(217,119,87)'。"""
    low = text.lower()
    hits = {}
    for hex_val in BANNED:
        n = low.count(hex_val.lower())
        if n:
            hits[hex_val] = n
    for triple in RGB_RE.findall(text):
        rgb = tuple(int(part) for part in triple)
        if rgb in BANNED_RGB:
            key = "rgb(%d,%d,%d)" % rgb
            hits[key] = hits.get(key, 0) + 1
    return hits


def _norm_selector(sel: str) -> str:
    """选择器末位简单名：'html body' → 'body'，'h1:hover' → 'h1'。"""
    sel = re.sub(r"::?[a-zA-Z-]+(\([^)]*\))?", "", sel)
    m = re.search(r"([a-zA-Z][a-zA-Z0-9-]*)\s*$", sel.strip())
    return m.group(1).lower() if m else ""


def _is_pseudo_element(sel: str) -> bool:
    """h1::before / h2::after 这类是伪元素，字号归伪元素自己，不算改写宿主。"""
    return bool(re.search(r"::?(before|after|marker|first-line|first-letter|placeholder|selection|backdrop)\b",
                          sel, re.I))


def ui_scale_violations(css: str) -> list:
    """页面自建 CSS 在 body/h1/h2 上写死字号 → 违规列表 [(选择器, 声明, 原因)]。"""
    out = []
    for rule in CSS_RULE_RE.finditer(css):
        selectors = [s.strip() for s in rule.group(1).split(",")]
        targets = [s for s in selectors
                   if _norm_selector(s) in SCALE_SELECTORS and not _is_pseudo_element(s)]
        if not targets:
            continue
        for decl in rule.group(2).split(";"):
            d = decl.strip()
            if ":" not in d:
                continue
            key, val = d.split(":", 1)
            key = key.strip().lower()
            if key == "font-size":
                if not FS_TOKEN_RE.search(val):
                    out.append((targets[0], d, "font-size 未引 --fs-* 令牌"))
            elif key == "font":
                if LITERAL_SIZE_RE.search(val) and not FS_TOKEN_RE.search(val):
                    out.append((targets[0], d, "font 简写含字面尺寸"))
    return out


def _style_blocks(html: str) -> list:
    return re.findall(r"<style[^>]*>(.*?)</style>", html, re.S | re.I)


def check(quiet: bool = False) -> int:
    """扫描全站页面：退役色值 + 是否已接入统一外壳 + 深色机制是否唯一 + 字号尺度是否守令牌。"""
    rows = []
    offenders = 0
    scale_total = 0
    for rel in SCAN:
        path = os.path.join(ROOT, rel)
        if not os.path.exists(path):
            continue
        text = _read(path)
        hits = scan_text(text)
        alias = 'name="kai-alias"' in text
        migrated = "data-kai-shell" in text or "kai-ui.js" in text or alias
        media_dark = "prefers-color-scheme: dark" in text or "prefers-color-scheme:dark" in text
        scale_hits = []
        for block in _style_blocks(text):
            scale_hits.extend(ui_scale_violations(block))
        scale_total += len(scale_hits)
        if hits:
            offenders += sum(hits.values())
        rows.append((rel, sum(hits.values()), migrated, media_dark, hits, len(scale_hits)))

    if not quiet:
        print("ui-token 扫描（退役色值 / 统一外壳 / 深色机制 / 字号尺度）")
        print("-" * 96)
        for rel, n, migrated, media_dark, hits, scale_n in rows:
            flag = "OK " if n == 0 else "BAD"
            print("%-4s %-52s 违规色值=%d  已接壳=%s  媒体查询深色=%s  字号溢出=%d"
                  % (flag, rel, n, "是" if migrated else "否", "是" if media_dark else "否", scale_n))
            if hits:
                detail = "、".join("%s×%d" % (k, v) for k, v in sorted(hits.items()))
                print("      退役色：" + detail)
        print("-" * 96)
        done = sum(1 for r in rows if r[2])
        print("共 %d 个页面；已接入统一外壳 %d 个；待迁移 %d 个；退役色值命中 %d 处；字号溢出 %d 处"
              % (len(rows), done, len(rows) - done, offenders, scale_total))
    # rc 只由退役色决定；字号尺度是棘轮项，由 doctor 的 ui-scale 判据带基线裁决。
    return 1 if offenders else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="kai-mode 统一 UI 构建器")
    ap.add_argument("--check", action="store_true", help="门禁扫描，违规时 rc=1")
    ap.add_argument("--quiet", action="store_true", help="只返回码，不打印")
    args = ap.parse_args(argv)

    if args.check:
        return check(args.quiet)

    info = build()
    print("已构建统一 UI：css %d 字节 / js %d 字节 / 入口 %d / 导航项 %d"
          % (info["css_bytes"], info["js_bytes"], info["entries"], info["nav_items"]))
    print("产物目录：" + info["dist"])
    print("预览页：" + os.path.join(info["dist"], "preview.html"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
