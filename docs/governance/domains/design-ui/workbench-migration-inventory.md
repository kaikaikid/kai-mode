# 工作台整体迁 astryx · 逐页迁移清单（历史清单，2026-12-15，13 页旧口径）

日期：2026-12-15｜基线：`us66dy3frhvkxp62wqr6s7vqxy` v2（21a177a 后重建未退役，返工版 ab32d72 已推）
状态：历史清单（2026-12-15，13 页旧口径），仅作存档；现行 10 页口径见 ADR-0061 D4a（`docs/adr/0061-workbench-unified-shell-and-content-model.md`）；分 3 批迁移，每批发布预演 artifact 与原页对照，不动 `us66…` 旧工作台直到全部验收。

## 批次划分

- 第 1 批（静态手册核心）：what(index)、install、tickets、progress
- 第 2 批（手册长文与数据）：studio、others、troubleshoot、skills
- 第 3 批（装配与特殊页）：plugins、make-agent-input、structure、console、console-center

## 逐页清单

| # | 页（id） | 数据来源 | 现有区块 → astryx 映射 | 缺失/待定 | 验收 |
|---|---|---|---|---|---|
| 1 | 这是什么（what） | `ui/artifacts/index.spec.json`（17 块） | heading/prose/callout/list(cards) → Heading/Text/Banner/Card；start-here 链接块 → Card+Link | 手写 SVG 入口图（4 图）以文字近似，图示待 archify figure 补 | 0 断链、键盘可达、标题导航一致 |
| 2 | 装好它（install） | `ui/artifacts/install.spec.json`（12 块） | steps → Stepper+Text；callout → Banner；cards → Card；档位表 → Table | 安装链路 SVG（4 图）以文字近似 | 0 断链、0 裸值、回执命令可达 |
| 3 | 开票与施工（tickets） | `ui/artifacts/tickets.spec.json`（10 块） | heading/list/table/callout/details → Heading/Table/Banner/Collapsible | 无 | 0 断链、AC 表完整、与旧页逐字对照 |
| 4 | 看进度（progress） | `ui/artifacts/progress.spec.json`（23 块） | heading/prose/callout → Heading/Text/Banner；记录图 → figure（archify）或 prose | 1 张手写 SVG 关系图待 figure 化 | 0 死锚、键盘可达 |
| 5 | 创作体系（studio） | `ui/artifacts/studio.spec.json`（29 块） | heading/table/callout → Table/Banner；岗位卡 → Card；六门 → Stepper | 1 图 + 1 大表（岗位/门）需拆表对齐列 | 表格列对齐、小数位保留 |
| 6 | 其他能力（others） | `ui/artifacts/others.spec.json`（23 块） | heading/table/callout → Table/Banner/Card | 2 表（口令表/六原则表）需保留触发词原样 | 口令不截断 |
| 7 | 遇到问题（troubleshoot） | `ui/artifacts/troubleshooting.spec.json`（42 块） | heading/callout/details → Heading/Banner/Collapsible | 7 个症状段逐条保留，不合并 | 症状标题与处置可检索 |
| 8 | 技能速查（skills） | `manual/assets/skills-data.js`（43 条）+ `skills.spec.json`（8 块） | cards → Card 网格；table → Table + TextInput 筛选（JS 筛选需复刻） | 旧页 JS 筛选/分组计数需在 React 复刻；版本栏保留 | 43 条不缺、筛选可用、计数与 doctor fact-sync 一致 |
| 9 | 插件与装配（plugins） | `ui/artifacts/plugins.spec.json`（27 块） | heading/table/callout → Heading/Table/Banner | 三层边界表结构复杂，需逐行对照 | 三层边界与 marketplace 一致 |
| 10 | 造 agent 输入卡（make-agent-input） | `ui/artifacts/make-agent-input.html`（表单静态页） | form → Field+TextInput+Button；提交走中控台 intent | 提交动作需接中控台 intent，不能假提交 | 表单可达、必填校验、提交反馈 |
| 11 | 结构快照（structure） | `kai-mode-structure-flow.html`（archify Viewer） | 整页 iframe(srcdoc) 承载，不重写 IR；外层用 AppShell+iframe | Viewer srcdoc 需保留交互（缩放/主题/导出） | iframe 真加载、非空白、可缩放 |
| 12 | 记忆控制台（console） | `engine/memory/hindsight/memory_console.py` 运行时页（artifact 快照） | 同 11：iframe 承载运行时页；启停走页面内 API | 运行时数据不进静态 spec | iframe 真加载、启停按钮有对象（8891 在跑） |
| 13 | 中控台（console-center） | `console/dist/kai-console.html`（8892 聚合服务） | 同 11：iframe 承载中控台快照；五步链泳道数据由 8892 供给 | 实时数据不进静态 bundle | iframe 真加载、泳道数据可见 |

## 通用验收（每页）

- 页面可开、标题与导航一致；无重复 id（我们 105 ids）、无死锚点（`#/` 路由全达）、控制台无报错。
- 无裸值：颜色/字号只用令牌（astryx 主题令牌或从 `ui/tokens.css` 派生，见令牌节）。
- 键盘可操作：焦点可见、Tab 顺序合理、图标按钮有可达名称。
- 与旧页对照：正文关键块计数与 spec 一致；差异写清。
