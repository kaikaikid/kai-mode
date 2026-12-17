# kai-mode 设计总纲（仓根载体）

> 本文件是仓根设计指针，不复制正本判据。每章只给摘要与正本路径；规则正文以所指文件为准。
> 依赖许可不在本文件：按 ADR-0064 只做索引，见 `THIRD-PARTY-NOTICES.md`。

## 第一章｜定位与范围

kai-mode 是唯一代码与装机正本，管框架代码、执行内核、门禁、技能与跨项目共享规范；项目代码与项目专属事实仍留在项目仓。正本：`docs/governance/charter.md`、`docs/skill-layout.md`。

## 第二章｜分层模型（L0–L3）

L0 全局底线、L1 共享专业规范、L2 项目规范、L3 任务契约；适用性先于加载，冲突按层级与性质处理。正本：`docs/governance/charter.md`、`docs/governance/manual.md`。

## 第三章｜目录与单一事实源

仓根 `skills/` 是技能正本，`core/commands/` 只留协议与命令入口，`docs/governance/` 是规范正本，生成物由脚本产出、禁手改。正本：`docs/governance/charter.md`、`docs/skill-layout.md`、`docs/adr/0066-layout-migration-core-skills-to-skills.md`。

## 第四章｜规则与元模型（id/class/status/version）

规则在 `docs/governance/domains/<域>/rules/`，frontmatter 十一字段齐全，ID 生效后不改、退役号不复用；Registry 由生成器产出。正本：`docs/governance/rule.schema.json`、`docs/governance/domains/design-ui/README.md`、`docs/governance/registry/rules.json`。

## 第五章｜技能与能力登记

技能登记在 `registry.json`，能力登记在 `manifests/capability-registry.json`，治理视角登记在 `docs/governance/registry/skills.json`。布局与退役件规则正本：`docs/skill-layout.md`、`docs/adr/0059-four-layer-architecture-and-capability-registry.md`。

## 第六章｜流程与门点（gold 三级校准 / 工程流）

需求先过三级校准，再开票、施工、审查、发货；细则唯一家在 `skills/gold/SKILL.md`，本章不复述步骤。

## 第七章｜门禁与验证

doctor 是聚合门禁，Phase 5 六项的现有判据映射见 `docs/governance/index-tooling.md` 的 Phase5 门禁映射表；语义冲突交人工审查，不冒充机器判据。

## 第八章｜知识回流与生命周期

失败先转可验证约束，规则有状态与版本、能退役；交接件落任务所在仓的 `handoff/`。正本：`docs/governance/charter.md`、`skills/handoff/SKILL.md`、`docs/governance/goals.md`。

## 第九章｜例外与变更

例外必须留痕并带复审条件；不可逆取舍记 ADR。正本：`docs/governance/charter.md` §7.3、`docs/adr/README.md`。

## 令牌唯一源

语义角色名沿用 diagram-design 的 11 个角色，值以本仓工作台为准。工作台取值正本是 `src/workbench-astryx/src/global.css` 的 `:root`（变量名 `--wb-*` 本轮不改），设计说明指针在 `src/workbench-astryx/DESIGN.md`；手册与看板的令牌源仍是 `ui/tokens.css`，两源按面分工、不得再新增第三套。规则：`docs/governance/domains/design-ui/rules/001-tokens-single-source.md`、`docs/governance/domains/design-ui/rules/005-astryx-default-flow.md`、`docs/governance/domains/design-ui/rules/006-workbench-three-column-layout.md`。

| diagram-design 角色 | 本仓工作台变量（light 实测值） | 暗色值来源 |
|---|---|---|
| paper | `--wb-paper` `#ffffff` | `ui/tokens.css` 暗色 `--paper` `#0B0A09` |
| paper-2 | `--wb-card` `#f2f2f0` | `ui/tokens.css` 暗色 `--card` `#141310` |
| ink | `--wb-ink` `#141310` | `ui/tokens.css` 暗色 `--ink` `#F2F0EC` |
| ink-strong | `#111111`（工作台无对应变量，沿用上游角色值） | `#111111` |
| muted | `--wb-ink-2` `rgba(20,19,16,0.72)` | `ui/tokens.css` 暗色 `--ink-72` |
| soft | `--wb-ink-3` `rgba(20,19,16,0.55)` | `ui/tokens.css` 暗色 `--ink-55` |
| rule | `--wb-rule` `rgba(20,19,16,0.10)` | `ui/tokens.css` 暗色 `--line` |
| rule-solid | 无独立变量，取 `--wb-ink-4` `rgba(20,19,16,0.42)` | 同左暗色下限形态 |
| accent | `--wb-accent` `#96702a` | 不随主题变（`ui/tokens.css` 暗色节明示） |
| accent-tint | `--wb-accent-soft` `rgba(150,112,42,0.14)` | 同上 |
| link | 无独立变量，当前用 `--wb-accent` | 同 accent |

对比度门禁沿用 diagram-design 的契约：正文文本 4.5:1、大字与非文字要素 3:1。已机检：doctor 项 `diagram-contrast` 跑收编入库的 `skills/diagram-design/scripts/verify-contrast.py`，对仓内 style-guide 与本仓 kai-mode profile 双面核验；profile 不在本机的机器只检 style-guide 并在读数里明说子项跳过。
