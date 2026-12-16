# 接入 diagram-design：data-trace 契约与校验器红线

diagram-design 提供 54 种图型契约与校验器族，**自身零采集能力**（AST / call graph / git rev-parse 在 85 个 references/scripts 文件中 0 命中）。证据必须由本技能喂进去：本技能给事实，它给渲染与几何校验。

## 落点属性

| 属性 | 挂在哪 | 值 |
|---|---|---|
| `data-trace-row` | 行容器 `<g>` | `REQ-01`（1–6 行，不可重复） |
| `data-trace-source` | 行容器 `<g>` | `path:start-end`，必须与该行 source 单元的 `data-source-ref` **完全一致** |
| `data-trace-kind` | 单元 `<g>` | `source` / `requirement` / `design` / `test` |
| `data-trace-id` | 单元 `<g>` | 前缀强制：`SRC-` / `REQ-` / `DES-` / `TST-`，**全局唯一**，且该字符串必须被打印在单元内 |
| `data-source-ref` | source 单元 | 与行的 `data-trace-source` 相同 |
| `data-trace-rel` | 关系 `<g>` | `derives` / `satisfies` / `verifies` |
| `data-trace-from` | 关系 `<g>` | 同类单元的 `data-trace-id` |
| `data-trace-to` | 关系 `<g>` | 必须等于本行 `data-trace-row`（**一律指向 requirement**） |
| `data-trace-missing` | 关系 `<g>` | `true` 时配 `data-trace-rel`，且必须有可见的断裂标签 |

行内约束：每行**恰好** 1 个 source + 1 个 requirement，design 与 test **各最多 1 个**；requirement 单元打印的 ID 必须等于 `data-trace-row`；design 单元文本必须含 `satisfies`，test 单元文本必须含 `verifies`；同一行所有单元的第一个 `<rect>` 必须 top/bottom 完全一致（同一 row band）。

## 页面骨架（一字不能改）

校验器把页面当模板比对，自拟 CSS 必失败：

- `<link rel="stylesheet" href="...">` 的 URL 必须是模板原文那串 Google Fonts（含 Geist、Geist Mono、Instrument Serif、Noto 系列），少一个 family 就报 `stylesheet href must match the template`
- `<style>` 内容必须与 `TEMPLATE_CSS` 一致，**多一条少一条都报** `page CSS differs from the template`
- 结构固定：`body > div.frame > (p.eyebrow, h1, p.subtitle, div.canvas > svg)`；`div` 的 class 只能是 `frame` / `canvas` / `cards`，`p` 只能是 `eyebrow` / `subtitle`

正确做法：从校验器源码里读 `TEMPLATE_CSS` 与 `FONTS_HREF` 两个字面量照抄，别手写。`trace_to_svg.py` 已内置正确版本。

## 几何红线

| 项 | 限制 |
|---|---|
| viewBox | `0 0 1200 H`，368 ≤ H ≤ 1248 |
| 根属性 | 仅 viewBox / role / aria-labelledby / data-diagram-type（外加 xmlns） |
| 字号 | 8–32 |
| stroke-width | ≤ 4 |
| 不透明度 | ≥ 0.4 |
| 字体 | 仅 `geist,sans-serif` 与 `geist mono,monospace` |
| 标签 | 必须 start 锚点（`text-anchor` 缺省即 start），且横向落在自身单元 rect 内 |
| 颜色 | 仅 house ink：纸 `#f5f5f5`、墨 `#2d3142`、强调 `#bf4520`、规线 `#bfc0c0` |
| 纸底 | 必须有覆盖整个 viewBox 的 `<rect fill="#f5f5f5">` |

## 实测踩过的四个坑

1. **`letter-spacing` 不是合法 SVG 属性** → 报 `unsupported SVG property on text`。字间距只能靠字号/字距感调，不能写属性。
2. **列标题必须是 `<svg>` 的直接子级 `<text>`**，且其 `x` 必须落在对应列单元 rect 的横向范围内，否则报 `cell is not under its column heading`。
3. **连接线端点不能贴住 rect 边界**（哪怕只是相切）→ 报 `SVG line crosses a cell and can cover its content`。端点要收进列间隙、留 4px 余量。
4. **三条关系链全指向 requirement，必有一条跨列**。强行画线会被判"横穿单元"，改用 `<title>` 承载语义、不落几何；`data-trace-rel` / `from` / `to` 照样齐全，校验通过。

## 校验命令

```bash
# 回溯型专项（181 行，内部已含静态几何校验）
python <diagram-design>/scripts/verify-requirement-traceability.py out/traceability.html

# 只查静态可见性与几何
python <diagram-design>/scripts/verify_static_svg_visibility.py out/traceability.html
```

通过时输出 `OK <path>`、退出码 0。（校验器在 diagram-design 技能内，不在本技能目录）`trace_to_svg.py` 传 `--verifier <路径>` 会在生成后自动校验，可直接当 CI 用。

## 谁来管布局

diagram-design 的布局是模板化的（列位置固定、行高固定），agent 只需决定"哪条证据放哪一行"，不碰坐标。这与 archify 的 `layout.mode=auto` 相反，别把两边混用：archify 是全自动排布的编译器，diagram-design 是契约+校验器的渲染层，本技能只负责给后者喂证据。
