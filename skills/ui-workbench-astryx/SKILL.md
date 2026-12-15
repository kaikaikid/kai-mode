---
name: ui-workbench-astryx
status: active
approved_by: human:kaikaikid
approved: 2026-12-15
sources:
  - resource: "skills/gold/SKILL.md"
    note: "流程入口与规范指针约定"
description: >
  工作台 astryx 默认流程：建项目 → 生成页面 → 单文件打包 → 发布 artifact。
  触发：工作台迁移、astryx 工作台、新页起架、page-spec 落地。
  不做：不改 kai-mode 13 页工作台正本、不并行两套强调色。
version: 1.0.0
updated: 2026-12-15
---

# ui-workbench-astryx —— 工作台 astryx 默认流程

## 适用

新建 React 19+ 工作台页，或把既有手册页迁到 astryx 时调用本技能。
既有单文件工作台（us66…）在新流程验收通过前不退役。

## 步骤

1. **建项目**（独立目录，不进 kai-mode 正本）：`pnpm init` 后装
   `@astryxdesign/core @astryxdesign/theme-neutral @stylexjs/stylex`，
   `pnpm add -D @astryxdesign/cli vite @vitejs/plugin-react vite-plugin-singlefile`；
   React 主版本固定 19。模板页缺的包按 CLI 提示装（recharts、heroicons 等）。
2. **生成**：`astryx template <页型> ./src/app` 起架；用组件前先
   `astryx component <Name> --dense` 读 props。主题：`astryx theme add neutral`
   后 eject 本地 fork，accent 按主人定案改 ochre（`#96702A`，白底 4.52:1），
   lilac 只标记 AI 产出。字体本地化（@fontsource/figtree）保证单文件自包含。
3. **单文件打包**：Vite + `vite-plugin-singlefile`，`assetsInlineLimit` 放开，
   产物单个 `dist/index.html`，无 CDN、无外链脚本。
4. **发布**：走 Magpie 官方 `publish_artifact` 通道（补 description），
   不手改 artifact 目录；发布后核列表出现与页面 200。
5. **验收**：每页能开、导航一致、无重复 id、无死锚、键盘可达；
   跑 `astryx doctor --built dist/index.html`（0 fail）与 kai-mode doctor。

## 规则

- 令牌：astryx 主题从 `ui/tokens.css` 派生（映射见 tokens-derivation.md），不两套并行。
- 强调色只有一个：accent = ochre；lilac 只用于 AI 产出标记。
- 每批 3–4 页，预演 artifact 与原页对照后才覆盖，旧件不裸删。
