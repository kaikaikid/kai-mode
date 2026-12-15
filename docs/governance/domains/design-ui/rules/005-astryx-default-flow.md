---
id: design-ui-astryx-flow-005
kind: rule
title: 工作台默认流程为 astryx（建项目→生成→单文件→发布）
level: L1
domain: design-ui
type: decision
class: decision
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: skills/ui-workbench-astryx/SKILL.md 流程 + astryx doctor --built 0 fail
---

# astryx 默认流程

- 新工作台页默认走 astryx React：独立项目目录、模板起架、单文件打包、官方通道发布。
- 令牌从 `ui/tokens.css` 派生（见 tokens-derivation.md）；accent = ochre（`#96702A`），lilac 只标记 AI 产出。
- 每批 3–4 页预演 artifact 对照验收后覆盖；旧工作台在新版验收通过前不退役。
