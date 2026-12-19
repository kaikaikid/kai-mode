---
id: design-ui-astryx-flow-005
kind: rule
title: 工作台默认流程为 astryx（建项目→生成→单文件→发布）
level: L1
domain: design-ui
type: decision
class: decision
status: active
version: 1.1.0
owner: kai-mode
scope: global
verification: apps/skills/ui-workbench-astryx/SKILL.md 流程 + astryx doctor --built 0 fail + doctor ui-* 绿
---

# astryx 默认流程

- 工程跟随 kai-mode：工作台工程在 `src/workbench-astryx`，不另立独立项目目录；走 astryx React、模板起架、单文件打包、官方通道发布。
- 单一外壳：一个 id 对应一个页面组件，页面只填中区，不自带顶栏、侧栏或主题切换；跳转只走左导航与顶栏帮助入口，每页有深链接。
- 禁止整页嵌套：不得把另一个完整页面套进中区充数；图优先走 diagram-design，数字一律来自真源（`registry.json`、`ui/pages.json`）。
- 发布只走一条命令的正规构建与官方 artifact 通道；自动刷新走低频守护，不并入 `kmm-hotupdate`。
- 令牌口径见 tokens-derivation.md 的 2026-12-17 定案；accent = ochre（`#96702A`），lilac 只标记 AI 产出。
- 旧工作台在新版逐页点击验收通过前不退役；退役只加前缀与登记，不物理删。
