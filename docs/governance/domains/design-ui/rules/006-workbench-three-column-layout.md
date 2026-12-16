---
id: design-ui-workbench-layout-006
kind: rule
title: 工作台统一三栏布局（左导航 / 中工作区 / 右监视器）
level: L1
domain: design-ui
type: decision
class: decision
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: src/workbench-astryx 结构审查 + astryx doctor --built 0 fail
---

# 工作台统一三栏布局

以后新搭的工作台一律按本规范；例外必须在 ADR 里说明理由。

- **三栏**：左导航、中工作区、右监视器；顶栏一条，全局唯一。中区内容随窗口动态调整（自适应宽度，保留最小宽度）。
- **左右可折叠**：左导航与右监视器都能收起；右监视器没有内容时默认折叠。折叠状态记 localStorage。
- **组件分工**：左导航用 astryx `SideNav`（`collapsible` + `resizable`）；顶栏用 `TopNav`；中区用 `LayoutContent`；右监视器是独立容器，不套第二个 `SideNav`。
- **外壳唯一**：页面不各画外壳，只有 `shell.tsx` 一份。
- **现场页进右监视器**：结构快照、记忆控制台、中控台、看板这类实时视图放右监视器；中区只放可读内容与操作。
- **内嵌页用相对路径**：iframe 一律 `"/a/<artifact-id>/"`，不写 `127.0.0.1:port`；沙箱不含 `allow-same-origin`。
- **数据来自真源**：技能数、插件数、档位、页数只能来自 `registry.json` / `ui/pages.json` 构建期注入（`window.__KAI_DATA__`），页面不写字面量。
- **刷新**：页面内注入被动刷新（轮询自身版本，变了就重载），顶栏有手动刷新按钮；自动重建走低频守护，不并入 `kmm-hotupdate`。
