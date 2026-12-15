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
import glob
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


PREVIEW_BODY = os.path.join(os.path.dirname(TOKENS), "preview.body.html")
PREVIEW_INNER = _read(PREVIEW_BODY)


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


# ───────────────────────── 样式面口径 ─────────────────────────
# 约定：<style> 块与 style="" 属性是「页面样式面」，一律按声明级扫描；
#       CSS 注释不计分（注释里的例子不是生效值）。
STYLE_BLOCK_RE = re.compile(r"<style[^>]*>(.*?)</style>", re.S | re.I)
STYLE_ATTR_RE = re.compile(r'style="([^"]*)"')
CSS_COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)
DECL_RE = re.compile(r"(--[a-zA-Z0-9-]+|[a-zA-Z-]+)\s*:\s*([^;{}]+)")
HEX_RE = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{4}|[0-9a-fA-F]{3})\b")
RGB_ANY_RE = re.compile(r"\brgba?\(\s*\d", re.I)
HSL_ANY_RE = re.compile(r"\bhsla?\(", re.I)
VAR_REF_RE = re.compile(r"var\(\s*(--[a-z0-9-]+)")
VAR_CALL_RE = re.compile(r"var\(\s*--[a-z0-9-]+\s*(?:,[^()]*)?\)")
LITERAL_LEN_RE = re.compile(r"\d+(?:\.\d+)?\s*(?:px|rem|em|pt|vw|vh|%)|calc\(|clamp\(|min\(|max\(")

COLOR_PROPS = {
    "color", "background", "background-color", "background-image", "border", "border-top",
    "border-right", "border-bottom", "border-left", "border-color", "border-top-color",
    "border-right-color", "border-bottom-color", "border-left-color", "outline",
    "outline-color", "box-shadow", "text-shadow", "fill", "stroke", "stop-color",
    "flood-color", "lighting-color", "caret-color", "accent-color", "column-rule-color",
    "text-decoration-color", "-webkit-text-fill-color", "border-block", "border-inline",
}
RADIUS_PROPS = {
    "border-radius", "border-top-left-radius", "border-top-right-radius",
    "border-bottom-left-radius", "border-bottom-right-radius", "border-start-start-radius",
    "border-start-end-radius", "border-end-start-radius", "border-end-end-radius",
}
TYPE_PROPS = {"font-size", "font"}
# 间距档位只管“元素之间的呼吸”：gap / margin / padding。
# 定位（top/right/bottom/left/inset）是几何位置，不是间距刻度，不纳入 --sp-* 判据；
# 它仍会在“页面自建令牌”与私有机制变量里可见，不静默消失。
SPACE_PROPS = {
    "gap", "row-gap", "column-gap", "margin", "margin-top", "margin-right",
    "margin-bottom", "margin-left", "padding", "padding-top", "padding-right",
    "padding-bottom", "padding-left",
}
TEMPLATE_BLOCK_RE = re.compile(r"<template\b[^>]*>.*?</template>", re.S | re.I)
SCALE_SELECTORS = ("body", "h1", "h2")  # 兼容旧接口；新判据覆盖全部 font-size


KEYWORD_OK = {
    "0", "auto", "none", "inherit", "initial", "unset", "revert", "normal",
    "transparent", "currentcolor", "content-box", "border-box", "fit-content",
    "max-content", "min-content",
}

# 内嵌载体的显式豁免：整块样式不属于本站色板，但**纳入统计并具名**，绝不静默剔除。
EMBED_EXEMPT = {
    "svg": "内联 SVG 图形（archify 导出的节点图）：图形的深色底与描边是图形数据的一部分，"
           "按图例语义而非页面色板管理",
    "template": "template 承载的第三方 viewer 文档（结构快照）：宿主只摆放不改写，"
                "其样式属被承载文档",
}

# 退役留档页：已从导航摘除、不再发布，仅留证不再维护（checks_ui.RETIRED_DUPES 同一批）。
EXEMPT_ARTIFACTS = {
    "ui/dist/_verify_troubleshooting.html": "退役留证页（kai-retired）：迁移过程的对照快照，不发布、不参与阅读",
    "manual/assets/full-map.html": "退役留档页（kai-retired）：被 ui/dist/structure-viewer.html 取代的旧全图",
    "ui/dist/structure-viewer.html": "archify 导出的结构快照 viewer（被承载文档）：宿主只摆放不改写，"
                                     "其样式与私有变量属导出件本身，与本站色板分账",
}

# 非构建产物：由常驻服务在运行时刷新，改源样式够不着当前这份文件。显式列出、纳入统计。
# 2026-12-15：这里原挂着 boards/kai-mode/index.html，理由写「运行时刷新、非构建产物」。
# 那条理由掩盖了真问题——111845f 口径清理把 render.css 的 :root 令牌块整段删掉、
# 又把旧令牌改名成主站令牌，看板产物于是 29 个 var() 全部解析不出来（版式裸奔），
# 却因为挂在这张豁免表下，没有任何判据看得见。看板是活的正本产物，现纳入扫描。
RUNTIME_EXEMPT = {}

_TOKEN_CACHE = {}


def token_names() -> set:
    """ui/tokens.css 里定义的令牌名集合（单一真源）。"""
    if "names" not in _TOKEN_CACHE:
        text = _read(TOKENS) if os.path.exists(TOKENS) else ""
        _TOKEN_CACHE["names"] = set(re.findall(r"(--[a-z0-9-]+)\s*:", CSS_COMMENT_RE.sub("", text)))
    return _TOKEN_CACHE["names"]


def _css_of(text: str) -> str:
    """把一段 HTML/CSS 文本压成待扫的 CSS 文本：<style> 内容 + style 属性值。"""
    blocks = STYLE_BLOCK_RE.findall(text)
    attrs = STYLE_ATTR_RE.findall(text)
    if not blocks and not attrs:
        return text  # 纯 .css 文件
    return "\n".join(blocks + ["%s" % a for a in attrs])


def split_surfaces(text: str) -> tuple:
    """(页面样式面, {豁免类: [样式文本]})：先摘内嵌载体，再拿剩下的页面样式面。"""
    exempt = {}
    rest = text
    for kind, pattern in (("template", TEMPLATE_BLOCK_RE),
                          ("svg", re.compile(r"<svg\b.*?</svg>", re.S | re.I))):
        found = pattern.findall(rest)
        if found:
            exempt.setdefault(kind, []).extend(found)
            rest = pattern.sub("", rest)
    return _css_of(rest), {k: _css_of("\n".join(v)) for k, v in exempt.items()}


def _decls(css: str):
    """逐条声明：跳过注释，跳过自定义属性定义（令牌定义处允许写字面值）。"""
    body = CSS_COMMENT_RE.sub("", css)
    for prop, val in DECL_RE.findall(body):
        if prop.startswith("--"):
            continue
        # 值边界：遇到换行 / 尖括号 / 引号 / 注释就截断，避免把后面的正文当成样式值
        val = re.split(r"[\n<>\"']|/\*", val)[0].strip()
        yield prop.lower(), val


def literal_color_hits(css: str) -> list:
    """字面色值：hex / rgb() / hsl()。令牌定义处（--x: 值）不计。"""
    out = []
    for prop, val in _decls(css):
        if prop not in COLOR_PROPS:
            continue
        for pat in (HEX_RE, RGB_ANY_RE, HSL_ANY_RE):
            if pat.search(val):
                out.append("%s: %s" % (prop, val[:48]))
                break
    return out


def dangling_tokens(css: str, tokens=None) -> list:
    """颜色/字号/圆角/间距类属性上引用了“全产物内都没有定义”的 var(--x)。

    tokens 传入的是“令牌真源 + 本产物内自建定义”的并集：页内自建的机制变量（由 JS
    或内联 style 赋值的几何量）不算悬空，但会单独计数进“页面自建令牌”，不会被吃掉。
    """
    tokens = token_names() if tokens is None else tokens
    guard = COLOR_PROPS | RADIUS_PROPS | TYPE_PROPS | SPACE_PROPS
    out = []
    for prop, val in _decls(css):
        if prop not in guard:
            continue
        for name in VAR_REF_RE.findall(val):
            if name not in tokens:
                out.append("%s: var(%s)" % (prop, name))
    return out


def private_mechanism_vars(css: str, tokens=None) -> list:
    """非颜色/字号/圆角/间距用途的私有变量（动效/位移/尺寸机制），只统计不判红。"""
    tokens = token_names() if tokens is None else tokens
    guard = COLOR_PROPS | RADIUS_PROPS | TYPE_PROPS | SPACE_PROPS
    out = []
    for prop, val in _decls(css):
        if prop in guard:
            continue
        for name in VAR_REF_RE.findall(val):
            if name not in tokens:
                out.append(name)
    return out


FLUID_RE = re.compile(r"\b(?:clamp|min|max|calc)\(")
VIEWPORT_RE = re.compile(r"\d(?:vw|vh|vmin|vmax|dvw|dvh|svh|lvh|%)")


def _is_fluid(val: str) -> bool:
    """响应式流体值（clamp/calc 且含视口单位）不是硬档位：它随视口伸缩，没有固定刻度。"""
    return bool(FLUID_RE.search(val)) and bool(VIEWPORT_RE.search(val))


def scale_violations(css: str) -> list:
    """字号 / 圆角 / 间距只认令牌：字面 px、半档、自造档位一律违规。"""
    out = []
    for prop, val in _decls(css):
        low = val.lower()
        if _is_fluid(val):
            continue
        if prop in TYPE_PROPS:
            if not re.search(r"var\(\s*--fs-", val) and low not in KEYWORD_OK:
                out.append("字号未引 --fs-*：%s: %s" % (prop, val[:40]))
            elif LITERAL_LEN_RE.search(VAR_CALL_RE.sub("", val)):
                out.append("字号字面量：%s: %s" % (prop, val[:40]))
        elif prop in RADIUS_PROPS:
            residue = VAR_CALL_RE.sub("", val)
            if not re.search(r"var\(\s*--r-", val) and not re.fullmatch(r"[\s0]*", residue):
                out.append("圆角未引 --r-*：%s: %s" % (prop, val[:40]))
        elif prop in SPACE_PROPS:
            residue = VAR_CALL_RE.sub("", val)
            residue = re.sub(r"\b[a-zA-Z-]+\b", lambda m: "" if m.group(0).lower() in KEYWORD_OK else m.group(0), residue)
            residue = re.sub(r"[\s0.,/;]*", "", residue)
            if residue:
                out.append("间距未引 --sp-*：%s: %s" % (prop, val[:40]))
    return out


def local_token_defs(text: str) -> set:
    """产物内一切自定义属性定义（含 <style>、内联 style、脚本里 setProperty）。"""
    return set(re.findall(r"(--[a-z0-9-]+)\s*:", CSS_COMMENT_RE.sub("", text)))


def scan_css(css: str, tokens=None, local_defs=None) -> dict:
    """单一样式面的全量判据结果（含内嵌载体的分类豁免与运行时产物分账）。"""
    base = token_names() if tokens is None else set(tokens)
    known = base | set(local_defs or ())
    return {
        "color": literal_color_hits(css),
        "dangling": dangling_tokens(css, known),
        "scale": scale_violations(css),
        "private": private_mechanism_vars(css, known),
        "local_tokens": sorted((set(local_defs or ()) - base)),
    }


def scan_text(text: str) -> dict:
    """退役色值兼容接口（BANNED 黑名单）。新判据走 scan_css 的零字面口径。"""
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



def _strip_embedded_docs(text: str) -> str:
    """兼容旧接口：只剥 template 载体。门禁统计改为显式豁免+计数，不再整块剔除。"""
    return TEMPLATE_BLOCK_RE.sub("", text)


def ui_scale_violations(css: str) -> list:
    """兼容旧接口：字号/圆角/间距的字面量违规（覆盖全部选择器，不再只限 body/h1/h2）。"""
    return scale_violations(css)

SCAN_STATIC = [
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
    "manual/assets/manual.css",
    "boards/kai-mode/index.html",
    "state/jobs/dashboard.html",
    "engine/memory/hindsight/ui/index.html",
    "engine/memory/hindsight/console_artifact.html",
    "console/dist/kai-console.html",
    "workbench/dist/index.html",
]
# 发布产物按目录收口，避免新增页面漏扫（新增产物自动纳入，不再靠人工登记）。
SCAN_GLOBS = (
    "ui/dist/*.html",
    "ui/dist/*.css",
    "ui/artifacts/*.html",
    "ui/styles/*.css",
    "manual/*.html",
    "console/dist/*.html",
    "workbench/dist/*.html",
)


def scan_paths() -> list:
    """全部发布产物 + 全部样式物理源 + 已登记页面，去重后返回相对路径。"""
    rels = list(SCAN_STATIC)
    for pattern in SCAN_GLOBS:
        for abs_path in sorted(glob.glob(os.path.join(ROOT, pattern))):
            rels.append(os.path.relpath(abs_path, ROOT).replace(os.sep, "/"))
    seen, out = set(), []
    for rel in rels:
        if rel in seen:
            continue
        seen.add(rel)
        out.append(rel)
    return out


SCAN = scan_paths()


def scan_artifact(rel: str) -> dict:
    """单个产物：页面样式面严格扫，内嵌载体按类豁免但计数。"""
    path = os.path.join(ROOT, rel)
    if not os.path.exists(path):
        return {"missing": True}
    text = _read(path)
    page_css, exempt_css = split_surfaces(text)
    result = scan_css(page_css, local_defs=local_token_defs(text))
    result["exempt"] = {}
    for kind, css in exempt_css.items():
        sub = scan_css(css, local_defs=local_token_defs(text))
        result["exempt"][kind] = {
            "color": len(sub["color"]),
            "dangling": len(sub["dangling"]),
            "scale": len(sub["scale"]),
            "reason": EMBED_EXEMPT.get(kind, ""),
        }
    result["missing"] = False
    return result


def check(quiet: bool = False) -> int:
    """零容忍门禁：字面色值 / 悬空令牌 / 字号圆角间距字面量，全产物一起扫。"""
    rows = []
    totals = {"color": 0, "dangling": 0, "scale": 0, "private": 0}
    exempt_totals = {"svg": 0, "template": 0}
    runtime_rows = []
    retired_rows = []
    local_total = 0
    for rel in SCAN:
        r = scan_artifact(rel)
        if r["missing"]:
            continue
        local_total += len(r.get("local_tokens") or ())
        if rel in RUNTIME_EXEMPT:
            runtime_rows.append((rel, r))
            continue
        if rel in EXEMPT_ARTIFACTS:
            retired_rows.append((rel, r))
            continue
        rows.append((rel, r))
        for key in totals:
            totals[key] += len(r[key])
        for kind, sub in r["exempt"].items():
            exempt_totals[kind] = exempt_totals.get(kind, 0) + sub["color"] + sub["dangling"] + sub["scale"]

    if not quiet:
        print("ui 样式门禁（零字面色值 / 零悬空令牌 / 字号圆角间距只认令牌）")
        print("-" * 96)
        for rel, r in rows:
            flag = "OK " if not (r["color"] or r["dangling"] or r["scale"]) else "BAD"
            print("%-4s %-46s 色值=%-3d 悬空=%-3d 尺度=%-3d 私有变量=%d"
                  % (flag, rel, len(r["color"]), len(r["dangling"]), len(r["scale"]), len(r["private"])))
            for key, label in (("color", "字面色值"), ("dangling", "悬空令牌"), ("scale", "字面尺度")):
                if r[key]:
                    print("      %s：" % label + "；".join(r[key][:4]))
            for kind, sub in r["exempt"].items():
                if sub["color"] or sub["dangling"] or sub["scale"]:
                    print("      豁免[%s] 色值=%d 悬空=%d 尺度=%d —— %s"
                          % (kind, sub["color"], sub["dangling"], sub["scale"], sub["reason"]))
        print("-" * 96)
        print("共 %d 个产物；字面色值 %d 处；悬空令牌 %d 处；字面尺度 %d 处；私有机制变量 %d 处"
              % (len(rows), totals["color"], totals["dangling"], totals["scale"], totals["private"]))
        for rel, r in retired_rows:
            print("留档/载体文件（显式豁免，纳入统计）：%-32s 色值=%d 悬空=%d 尺度=%d —— %s"
                  % (rel, len(r["color"]), len(r["dangling"]), len(r["scale"]), EXEMPT_ARTIFACTS[rel]))
        for rel, r in runtime_rows:
            print("运行时产物（显式豁免，纳入统计）：%-36s 色值=%d 悬空=%d 尺度=%d —— %s"
                  % (rel, len(r["color"]), len(r["dangling"]), len(r["scale"]), RUNTIME_EXEMPT[rel]))
        print("显式豁免（纳入统计，不静默剔除）：svg 内嵌图形 %d 处；template 载体 %d 处；"
              "运行时产物 %d 个；留档/载体文件 %d 个" % (exempt_totals.get("svg", 0), exempt_totals.get("template", 0),
                                    len(runtime_rows), len(retired_rows)))
        print("页面自建令牌（产物内自带定义、不在 ui/tokens.css）：%d 个，仅统计不判红"
              % local_total)
    return 1 if (totals["color"] or totals["dangling"] or totals["scale"]) else 0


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
