---
id: design-ui-workbench-layout-006
kind: rule
title: 工作台一壳多页布局（左导航 / 中工作区 / 右补充信息栏）
level: L1
domain: design-ui
type: decision
class: decision
status: active
version: 2.0.0
owner: kai-mode
scope: global
verification: src/workbench-astryx 结构审查 + astryx doctor --built 0 fail + 逐页点击验收（每页给点入后标题与关键文本）
---

# 工作台一壳多页布局

以后新搭的工作台一律按本规范；例外必须在 ADR 里说明理由。

- **一壳多页**：一个 id 对应一个导航项与一个页面组件；加功能等于加一页加一项导航。当前 10 页为 9 个导航页加 1 个顶栏帮助页（合并口径见 `docs/governance/domains/design-ui/workbench-migration-inventory.md`）。
- **页面不自带外壳**：页面只填中区，不许自带顶栏、侧栏、主题切换；跳转只允许左导航与顶栏「遇到问题」入口；每页保留深链接，键盘可操作、窄屏可用。
- **右栏是补充信息栏（已收口）**：2026-12-18 B2（#143）外壳收口后外壳定型两栏（左导航／中工作区），原补充信息栏 `Monitor`/`pageInfo` 已移除——现场页全部原生进工作台、正文即本体，不再需要右栏重复来源与入口；如需恢复必须先给出信息栏内容清单。
- **现场页独立成页**：结构、记忆、看板与中控各自独立成页，不常驻套壳。默认只显摘要，完整原应用按需展开并给新标签入口；启停服务、换模型、加载卸载等写操作只在展开后的完整控制台里。
- **读不到就写原因**：现场数据读不到时不转圈等待，直接写明原因并给入口。
- **数据来自真源**：技能数、插件数、档位、页数只能来自 `registry.json`、`ui/pages.json`、`manifests/install-profiles.json` 的构建注入，页面不写字面量。
- **刷新**：自动重建走低频守护，不并入 `kmm-hotupdate`。
