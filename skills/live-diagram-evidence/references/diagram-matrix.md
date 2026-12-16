# 54 图型能力矩阵

diagram-design 的 54 种图型契约与 `live_evidence.py` 证据之间的映射现状。
本文件由 `scripts/diagram_map.py --write-doc` 从规格表生成，**与代码同源**；改代码后重跑生成，不要手改表格。

## 三档支持度

| support | 含义 | 数量 |
|---|---|---|
| `derived` | 完全由 evidence 派生，`diagram_map.py` 直接产出该型所需 `data-*` 块 | 10 |
| `partial` | 主体结构可派生，补齐 `missing_inputs` 后才能合规渲染 | 12 |
| `external` | 核心输入不在代码里（人员、时间、业务语义、协议字段）。默认只声明缺口；按本表最后一列模板补齐外部输入后，`--inputs DIR` 即可出图 | 32 |

## external 型怎么出图

1. 打开该型的模板 `examples/external-inputs/<type>.json`，读 `fields`（每个字段的含义与类型）与 `sample`（可直接出图的最小示例）。
2. 把 `sample` 换成本项目的真实数据，`fields` / `needs` 保持不变，文件仍以图型名命名。
3. `python scripts/diagram_map.py --evidence evidence.json --out out/types --diagram <type> --inputs <你放模板的目录>`。
4. 产物里的 `external_input.provided=true` 表示 data 来自外部输入；`unknowns` 为空才代表该型数据齐全。
5. 不给模板、或用 `--diagram all` 而该型无模板时，仍然只返回 `needs-evidence-outside-code` 缺口，不会静默造图。

自检全部模板：`python scripts/diagram_map.py --check-inputs`。

## 全表

| diagram | 中文 | support | 契约 data-* 属性数 | 节点上限 | 证据来源 | 缺失输入 | 外部输入模板 |
|---|---|---|---|---|---|---|---|
| `architecture` | 架构图 | `derived` | 12 | 12 | nodes + relationships | - | - |
| `architecture-delta` | 架构变更图 | `external` | 12 | 12 | 需要两次快照（before/after evidence） | 两份 evidence（旧版/新版）；变更语义（added/removed/changed）审批口径 | `examples/external-inputs/architecture-delta.json` |
| `axonometric-plan` | 轴测平面图 | `external` | 16 | 12 | 需要建筑/机位平面坐标 | 房间/机位的二维坐标与层高；焦点对象 | `examples/external-inputs/axonometric-plan.json` |
| `bar` | 柱状图 | `partial` | 0 | 12 | 目录 LOC / 符号数 / 依赖数 | 明确度量口径（LOC、符号数、入度或出度） | - |
| `data-flow` | 数据流图 | `derived` | 3 | 12 | relationships（import 方向） | - | - |
| `db-schema` | 数据库模式图 | `external` | 0 | 12 | 需要 DDL/迁移文件 | 建表/迁移 SQL 或 ORM 模型定义 | `examples/external-inputs/db-schema.json` |
| `dependency` | 依赖图 | `derived` | 8 | 9 | relationships + 入度/出度 | - | - |
| `deployment` | 部署图 | `external` | 0 | 12 | 需要环境与主机清单 | 运行环境/主机/容器清单；网络与端口拓扑 | `examples/external-inputs/deployment.json` |
| `dp-integration` | 数据平台集成图 | `external` | 0 | 12 | 需要平台组件清单 | 平台组件与集成链路清单 | `examples/external-inputs/dp-integration.json` |
| `dp-security-matrix` | 数据平台安全矩阵 | `external` | 1 | 12 | 需要权限矩阵 | 角色 × 资源权限矩阵 | `examples/external-inputs/dp-security-matrix.json` |
| `er` | ER 图 | `external` | 0 | 12 | 需要实体关系定义 | 实体、主键、外键定义（DDL 或 ORM） | `examples/external-inputs/er.json` |
| `event-modeling` | 事件建模图 | `external` | 9 | 12 | 需要业务事件与聚合定义 | 业务事件流（command/event/aggregate/view） | `examples/external-inputs/event-modeling.json` |
| `exploded` | 爆炸视图 | `external` | 15 | 12 | 需要零件层级与爆炸方向 | 零件层级与装配关系；爆炸距离与方向 | `examples/external-inputs/exploded.json` |
| `fishbone` | 鱼骨图 | `external` | 0 | 12 | 需要因果归因清单 | 问题与原因分类（人工归因） | `examples/external-inputs/fishbone.json` |
| `flowchart` | 流程图 | `external` | 0 | 12 | 需要决策逻辑 | 决策点与分支条件（代码里只有 import 图，没有业务流程） | `examples/external-inputs/flowchart.json` |
| `gantt` | 甘特图 | `external` | 0 | 12 | 需要任务排期 | 任务清单、起止日期、里程碑 | `examples/external-inputs/gantt.json` |
| `git-graph` | 提交图 | `derived` | 14 | 40 | git log | - | - |
| `heatmap` | 热力图 | `derived` | 4 | 40 | 目录 × 语言 文件数 | - | - |
| `high-level` | 高层视图 | `derived` | 0 | 12 | 顶层目录聚合 | - | - |
| `it-state` | IT 状态图 | `external` | 1 | 12 | 需要运行时健康数据 | 主机/服务的运行指标与健康状态 | `examples/external-inputs/it-state.json` |
| `journey` | 用户旅程图 | `external` | 1 | 12 | 需要用户行为数据 | 用户阶段、行为、情绪与触点 | `examples/external-inputs/journey.json` |
| `kanban` | 看板 | `external` | 0 | 12 | 需要任务状态 | 任务卡片与其状态列 | `examples/external-inputs/kanban.json` |
| `layers` | 分层图 | `derived` | 0 | 12 | 路径深度 + 目录 | - | - |
| `line` | 折线图 | `partial` | 19 | 12 | 按目录聚合的度量序列 | 时间序列（本技能只能给静态快照，时间维度需多次 capture） | - |
| `loop` | 闭环图 | `external` | 0 | 12 | 需要反馈回路语义 | 回路环节与反馈条件 | `examples/external-inputs/loop.json` |
| `medallion` | 数据湖分层图 | `external` | 2 | 12 | 需要数据分层定义 | bronze/silver/gold 等分层与存储位置 | `examples/external-inputs/medallion.json` |
| `nested` | 嵌套图 | `derived` | 0 | 12 | 目录树 | - | - |
| `org-chart` | 组织架构图 | `external` | 0 | 12 | 需要人员数据 | 人员与汇报关系 | `examples/external-inputs/org-chart.json` |
| `packet-structure` | 报文结构图 | `external` | 13 | 12 | 需要协议字段定义 | 报文/协议字段与其位宽定义 | `examples/external-inputs/packet-structure.json` |
| `polar` | 极坐标图 | `partial` | 7 | 12 | 多维度得分 | 多维度评分口径 | - |
| `procedure-chart` | 流程规程图 | `external` | 31 | 12 | 需要行政流程细节 | 流程步骤、承办角色、表单文书、时限与距离 | `examples/external-inputs/procedure-chart.json` |
| `process` | 过程图 | `partial` | 3 | 12 | import 方向（过程语义需人工确认） | 过程边界与输入输出语义 | - |
| `pyramid` | 金字塔图 | `external` | 0 | 12 | 需要层级语义 | 层级含义与各层条目 | `examples/external-inputs/pyramid.json` |
| `quadrant` | 四象限图 | `partial` | 0 | 9 | 入度/出度可作两轴 | 两个评价轴的业务含义 | - |
| `radar` | 雷达图 | `partial` | 0 | 12 | 多维度量 | 维度口径 | - |
| `requirement-traceability` | 需求可追溯图 | `external` | 8 | 6 | 需要需求条目（trace_to_svg.py 专责渲染） | 需求/设计/测试条目；条目到源码的行区间 | `examples/external-inputs/requirement-traceability.json` |
| `sankey` | 桑基图 | `external` | 0 | 12 | 需要流量数据 | 流量与流向数值 | `examples/external-inputs/sankey.json` |
| `sbgn` | 生物过程图 | `external` | 8 | 12 | 需要生物实体与过程 | 实体/过程/隔室定义 | `examples/external-inputs/sbgn.json` |
| `scatter` | 散点图 | `partial` | 15 | 40 | 模块坐标（x=出度, y=入度, value=LOC） | 两个可解释的度量轴（当前给的是度数与 LOC） | - |
| `schedule-network` | 进度网络图 | `external` | 15 | 9 | 需要工期与依赖 | 任务工期（ES/EF/LS/LF 需要工期数据） | `examples/external-inputs/schedule-network.json` |
| `sequence` | 时序图 | `partial` | 0 | 12 | 模块间依赖方向（消息顺序需运行时数据） | 消息先后顺序（需 trace 或日志） | - |
| `service-blueprint` | 服务蓝图 | `external` | 5 | 12 | 需要前端/后台触点分层 | 用户行为、前台触点、后台流程、支撑系统四层内容 | `examples/external-inputs/service-blueprint.json` |
| `state` | 状态机 | `external` | 0 | 12 | 需要状态与迁移条件 | 状态枚举与迁移条件（代码里的枚举不足以证明迁移） | `examples/external-inputs/state.json` |
| `steps` | 步骤图 | `partial` | 4 | 12 | 按路径深度的层级步骤 | 步骤的业务含义与顺序 | - |
| `story-map` | 故事地图 | `external` | 0 | 12 | 需要用户故事 | 用户活动/任务/故事条目 | `examples/external-inputs/story-map.json` |
| `swimlane` | 泳道图 | `external` | 0 | 12 | 需要角色与流程 | 角色划分与各角色步骤 | `examples/external-inputs/swimlane.json` |
| `timeline` | 时间轴 | `partial` | 0 | 12 | git 提交时间 | 里程碑语义（提交时间不等于业务里程碑） | - |
| `tree` | 树图 | `derived` | 0 | 12 | 单父依赖或目录归属 | - | - |
| `treemap` | 矩形树图 | `derived` | 10 | 12 | 目录树 + LOC | - | - |
| `uml-class` | UML 类图 | `partial` | 0 | 12 | 符号 kind=class/interface + 模块依赖 | 成员可见性与方法签名（cst-lite 只到符号级） | - |
| `unit-grid` | 单元格子图 | `external` | 9 | 12 | 需要完成度数据 | 每格对应实体的完成/占用状态 | `examples/external-inputs/unit-grid.json` |
| `venn` | 韦恩图 | `external` | 0 | 12 | 需要集合成员关系 | 集合定义与交集成员 | `examples/external-inputs/venn.json` |
| `wardley` | Wardley 地图 | `external` | 0 | 12 | 需要业务价值与演化阶段 | 组件价值链位置与演化阶段 | `examples/external-inputs/wardley.json` |
| `waterfall` | 瀑布图 | `partial` | 4 | 12 | 按语言 LOC 增减（需 --baseline 旧 evidence） | 旧版本 evidence.json（--baseline） | - |

## 重新生成

```bash
python scripts/diagram_map.py --write-doc references/diagram-matrix.md
```

统计：共 54 型，derived 10 / partial 12 / external 32。
