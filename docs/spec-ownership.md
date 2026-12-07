---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_8dca3599f06411f1961f525400f8a581
    ReservedCode1: uLEFRF7mG2fdgiyOsmuRilMpIgj/YBbCoeaaak9sGIUw5ONJijxjPv8NMtfAna0XobCxEoho92qjlC2at25p0ezgD5GaNcCc5hv/Bkmue/Y3mxEr1JQM6xYzOg/ZHJ+jpDPK32wpmLZ6VwkZCZxbBDLbWOfgOsmJcz20E0FShyYb+wUaKLsjk+JkLvM=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_8dca3599f06411f1961f525400f8a581
    ReservedCode2: uLEFRF7mG2fdgiyOsmuRilMpIgj/YBbCoeaaak9sGIUw5ONJijxjPv8NMtfAna0XobCxEoho92qjlC2at25p0ezgD5GaNcCc5hv/Bkmue/Y3mxEr1JQM6xYzOg/ZHJ+jpDPK32wpmLZ6VwkZCZxbBDLbWOfgOsmJcz20E0FShyYb+wUaKLsjk+JkLvM=
---

# 规范归属清单（登记件）

本页是**登记件，不是定义件**：只登记仓内每个规范件的家在哪，**不复述任何判据正文**。
归属判据的唯一正本在 **ADR-0016 的 D1**（`docs/adr/0016-convergence-design-and-byte-budget.md`）；
本页「判据依据」列只写指针，判定句本身不在本页重复，也不在此另立一套说法。

两列语义：

- **公共**：跨项目通用件，正本住本仓，按打包规则下发到宿主库或项目骨架。
- **项目内**：某个项目专用件，正本留项目仓，本仓只出模板/源件。

本页与 `docs/canon.json` 的分工：`canon.json` 管机械校验（退役词、单点住家、扫描根），本页管人读导览（这件规范住哪）。二者不一致时，以 `docs/canon.json` 与 ADR-0016 D1 为准，并回改本页。

## 一、仓级与 docs/（公共，repo_only）

`docs/` 与 `README.md`、`AGENTS.md`、`GLOSSARY.md` 均属 repo_only：只在本仓，不进宿主库、不进项目骨架（见 `manifests/package-layout.json` 的 `repo_only`）。

| 规范件 | 归属 | 判据依据 | 备注 |
| --- | --- | --- | --- |
| `README.md` | 公共 | ADR-0016 D1 | 仓导览；仓定位段只出「Framework repo」词条指针，不复述 |
| `AGENTS.md` | 公共 | ADR-0016 D1 | 仓级契约与入口；首段定位句 |
| `GLOSSARY.md` | 公共 | ADR-0016 D1 | 词义正本（词条层），`vocab-mapping` 键的住家 |
| `docs/canon.json` | 公共 | ADR-0016 D1 | 判据归属正本：退役词、判据键住家、扫描根与豁免 |
| `docs/spec-ownership.md` | 公共 | ADR-0016 D1 | 本页：归属登记 |
| `docs/adr/`（`*.md` 正文） | 公共 | ADR-0016 D1 | 决策正本；`layer-ownership` 键的住家在其 0016 号 |
| `docs/adr/README.md` | 公共 | ADR-0016 D1 | 派生索引，由 `scripts/gen-adr-index.py` 生成，不手改 |
| `docs/projects-index.md` | 公共 | ADR-0016 D1 | 项目索引正本；命令读取走 `scripts/list-projects.py` |
| `docs/schema.md` | 公共 | ADR-0016 D1 | 字段与映射正本 |
| `docs/package-layout.md` | 公共 | ADR-0016 D1 | 三层打包边界的说明件；机械正本是 `manifests/package-layout.json` |
| `docs/skill-layout.md` | 公共 | ADR-0016 D1 | 技能目录布局与命令别名 |
| `docs/method-pointers.md` | 公共 | ADR-0016 D1 | 上游方法只存指针，不存拷贝 |
| `docs/agent-data-layout.md` | 公共 | ADR-0016 D1 | agent 数据目录布局 |
| `docs/prompt-spec.md` | 公共 | ADR-0016 D1 | prompt 结构规范 |
| `docs/persona-layer.md` | 公共 | ADR-0016 D1 | 人格层设计（已随 v8 退役，仅历史） |
| `docs/persona-pilot-acceptance.md` | 公共 | ADR-0016 D1 | 人格试点验收判据 |
| `docs/eval-cases.md` | 公共 | ADR-0016 D1 | 评测用例 |
| `docs/jobs.md` | 公共 | ADR-0016 D1 | 定时任务口径 |
| `docs/guide-landing.md` | 公共 | ADR-0016 D1 | 攻略落地说明 |
| `docs/skills-index.md` | 公共 | ADR-0016 D1 | 技能索引，派生件 |
| `docs/skill-demand-radar.md` | 公共 | ADR-0016 D1 | 技能需求雷达口径 |
| `docs/role-id-framework-placeholder.md` | 公共 | ADR-0016 D1 | role_id 占位约定 |
| `docs/v2-organisation-mapping.md` | 公共 | ADR-0016 D1 | v2 组织映射说明 |
| `docs/workflow-single-branch.md` | 公共 | ADR-0016 D1 | 单分支工作流 |
| `.gitignore` | 公共 | ADR-0016 D1 | 入库边界：运行产物、日期槽、日志不入库 |

## 二、角色层、适配层与打包边界（公共）

| 规范件 | 归属 | 判据依据 | 备注 |
| --- | --- | --- | --- |
| `roles/README.md` | 公共 | ADR-0016 D1 | 角色层导览 |
| `roles/input-contract.md`、`output-contract.md`、`output-routing.md`、`envelope-header.md`、`summary-convention.md`、`relationship-card.md`、`memory-bank-policy.md` | 公共 | ADR-0016 D1 | 角色间契约正本，人读 |
| `roles/memory-bindings.json`、`roles/summary-slots.json` | 公共 | ADR-0016 D1 | 同上契约的机器可读面 |
| `adapters/README.md` | 公共 | ADR-0016 D1 | 宿主派发口径的唯一家（`role-host-dispatch` 键） |
| `manifests/package-layout.json` | 公共 | ADR-0016 D1 | 三层打包边界的机械正本 |
| `registry.json` | 公共 | ADR-0016 D1 | 插件源单一事实源；marketplace 与 plugin.json 为生成物 |
| `core/PLAYBOOK.md`、`board/PLAYBOOK.md`、`intake/PLAYBOOK.md`、`ops/PLAYBOOK.md`、`studio/PLAYBOOK.md` | 公共 | ADR-0016 D1 | 五个域各自的剧本，随插件走 |
| `core/skills/*/SKILL.md` | 公共 | ADR-0016 D1 | 技能正文；每份的家＝自身插件目录，清单以 registry.json 为准 |
| `scripts/`（含 `scripts/tests/`） | 公共 | ADR-0016 D1 | 判据实现与门禁脚本，不承载口径 |

## 三、模板源（公共源件 → 项目内产物）

源件住本仓 `templates/` 与 `handoff/`，落点写死在 `manifests/package-layout.json` 的 `project_scaffold`，由 `init-project.py` 逐字复制；`docs/` 里的任何文件都不是生成源。

| 规范件 | 归属 | 判据依据 | 备注 |
| --- | --- | --- | --- |
| `templates/kai-mode.project.json` | 公共 | ADR-0016 D1 | 源；生成 `<项目>/.ai/kai-mode.project.json`（schema 5） |
| `templates/GLOSSARY.md` | 公共 | ADR-0016 D1 | 源；生成 `<项目>/GLOSSARY.md` |
| `templates/dual-repo.md` | 公共 | ADR-0016 D1 | 源；生成 `<项目>/.ai/dual-repo.md` |
| `templates/push-policy.md` | 公共 | ADR-0016 D1 | 源；生成 `<项目>/.ai/push-policy.md` |
| `templates/README-template.md` | 公共 | ADR-0016 D1 | 源；项目攻略 README 起草模板 |
| `templates/skill/` | 公共 | ADR-0016 D1 | 源；技能骨架模板 |
| `handoff/README.md`、`handoff/60-board/README.md`、`handoff/templates/HANDOFF-template.md`、`handoff/templates/COMMS-template.md` | 公共 | ADR-0016 D1 | 源；同址复制进项目骨架（`handoff.files` 四件） |

## 四、项目内规范件（正本留项目仓，本仓只出模板）

| 规范件 | 归属 | 判据依据 | 备注 |
| --- | --- | --- | --- |
| `<项目>/.ai/kai-mode.project.json` | 项目内 | ADR-0016 D1 | 项目事实取值的唯一家（票源、状态细节） |
| `<项目>/.ai/dual-repo.md` | 项目内 | ADR-0016 D1 | 项目侧双仓边界 |
| `<项目>/.ai/push-policy.md` | 项目内 | ADR-0016 D1 | 项目侧推送边界 |
| `<项目>/.ai/rules/` | 项目内 | ADR-0016 D1 | 项目专用规则，不进本仓 |
| `<项目>/.ai/README.md` | 项目内 | ADR-0016 D1 | 项目人读说明 |
| `<项目>/GLOSSARY.md` | 项目内 | ADR-0016 D1 | 项目词表，从模板复制后随项目走 |
| `<项目>/docs/adr/` | 项目内 | ADR-0016 D1 | 项目自己的决策正本 |
| `<项目>/handoff/` | 项目内 | ADR-0016 D1 | 交接记录槽与看板工单 |

## 五、实现与派生件（公共）

这几类不是规范件，但同住扫描根，一并登记以免漏件；它们不承载口径。

| 规范件 | 归属 | 判据依据 | 备注 |
| --- | --- | --- | --- |
| `engine/`（`engine/bin/`、`coding/`、`memory/`、`skills/`、`tests/`、`*.py`、`README.md`） | 公共 | ADR-0016 D1 | 执行内核与测试，属实现 |
| `engine/.claude-plugin/`、`engine/.qoder-plugin/` | 公共 | ADR-0016 D1 | 安装件清单，随插件走 |
| `manual/`（`*.html`、`skills-plain.json`、`assets/`） | 公共 | ADR-0016 D1 | 生成的手册与静态资源，派生件不手改 |

## 六、维护

- 新增规范件：先在本页登记一行，再写文件；删除或搬家同步改本页与 `docs/canon.json`。
- 判据有争议：只回 ADR-0016 D1 与 `docs/canon.json`，不在本页论证，也不在本页补定义。
- 本页不登记接口字面（`verdict=pass`、`v2:*` 阶段标签等）：契约字段不属口径归属，登记在 `docs/canon.json` 的说明里排除。
*（内容由AI生成，仅供参考）*
