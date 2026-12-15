# V2.0 组织落地映射｜Kai-mode 侧

> **历史件（2026-12-07 起，只作迁移留档）**：本页按旧 L0 九职业模板编排，该口径已废止（ADR-0059 D1，`roles/classes/` 永不创建）。现行词义以 [GLOSSARY](../GLOSSARY.md) 的「class_id」「L0 职业模板」两条为准，本页不作现行口径、不被门禁引用。 <!-- canon:allow-retired -->

> 依据：Notion《精英团组织规范与编制提案 V2.0》（2026-11-27，唯一有效版本）。
> 范围：仅 Kai-mode 项目线；只做正本/角色文档/技能映射与落点同步，不建 Bot、不改权限、不删角色。
> 原则：角色档案保留，职业优先沉淀为 Skill/Workflow/Script/临时 Worker；「提案确认」不等于 Bot 已部署。

## 1. 逐 agent 清单

| 席位 / 实例 | 职业 | 判定 | 承载与说明 |
|---|---|---|---|
| 莱恩·逐星 `agent-8a75b2f8…` | Kai-mode 队长 | **保留** | 七名常驻之一；项目内协调、任务组织、上下文维护，兼 V2.0 人读出口 |
| 维克斯 `agent-2db956e0…` | 工匠 | **留档不动 → 能力转 Skill + Workflow** | 角色档案保留；能力由 Coding Skill（tdd/code-review/diagnosing-bugs/prototype/pr/implement-spec）＋ Development Workflow 承载；执行 Worker 按需 |
| 杰洛 `agent-985b5317…` | 游侠 | **留档不动 → 能力转 Skill + Workflow** | 档案保留；Research Skill（research）＋ 检索 Workflow（来源核验、证据链）＋ 临时 Worker |
| 洛温·风栖 `agent-d70fdb6e…` | 大法师 | **留档不动 → 能力转 Skill + Workflow** | 档案保留；架构/根因 Skill（codebase-design、diagnosing-bugs、domain-modeling）＋ 技术决策 Workflow |
| 阿岚 `agent-52a5010c…` | 德鲁伊 | **留档不动 → 能力转 Skill + Workflow** | 档案保留；设计 Skill（lead-artist、design-critique、design-handoff、alt-text）＋ Design-handoff Workflow |
| 艾米 `agent-e2000332…` | 学者 | **留档不动 → 能力转 Skill + Workflow** | 档案保留；Documentation Skill（lead-writer、writing-for-agents、to-spec）＋ 文档 Workflow |
| 瑟琳·白誓 `agent-621788b5…` | 圣骑士 | **留档不动 → 能力转 Skill + Review Workflow** | 档案保留；QA Skill（security-review-desk、final-review、code-review）＋ Review Workflow ＋ 临时只读 Worker |
| 诺恩·星夜 `agent-0eac6c53…` | 奇想师 | **留档不动 → 能力转 Skill** | 档案保留；Ideation Skill（sharpen、grilling、prototype、pk）＋ 创意发散 Workflow |
| 塔雅·星垒 `agent-b3838eb4…` | 萨满·记忆治理 | **留档不动 → 能力转 Skill + 变更审批 Workflow** | 档案保留；记忆治理 Skill（dream）＋ 变更审批 Workflow；项目记忆仍归 project:kai-mode |
| 奥斯温·灰钟 `agent-20e849b3…` | 守夜人（Kai-mode 待合并） | **待合并** | V2.0 七名常驻只保留一名守夜人职业，姓名琼恩·雪诺；本席位保留档案待团长决定合并/停用，不自行删实例；巡检优先 Script |
| 可莉 `agent-8eb5fdea…` | 私人伙伴/飞书前台 | **留档不动** | V2.0 定位：私人小跟班，不承担项目调度；前台路由能力抽成 Workflow/Skill，由队长或路由器承接（OpenBot 侧由诺兹多姆负责） |
| 参谋长（拉希奥） | 全局战略参谋 | **待建卡** | V2.0 已入编，但只建角色卡/职业规范/准入评估；不新建 Bot、不改权限 |
| 创作伙伴（岸边露伴） | 造境艺术家 | **待建卡** | V2.0 七名常驻之一；只在团长个人创作域使用；不建 Bot、不并项目资料 |

> 共享专家池中的同职业常驻实例（瑞兹、布莱恩·铜须、泰兰德、游学者周卓、提里奥、卓尔游侠、琼恩·雪诺、萨尔、帕克等）属整体编制，其 Skill/Workflow 映射与本表同职业同口径；是否停用或合并由团长统一拍板，本批不动。

## 2. 能力映射（职业 → Skill / Workflow / Worker / Script）

| 职业 | Skill（已有技能面） | Workflow / Script | Worker |
|---|---|---|---|
| 萨满 | `dream` | 记忆变更审批 Workflow、来源核验 Script | 按需记忆审查 Worker |
| 圣骑士 | `security-review-desk`、`final-review`、`ponytail-review`、`code-review` | Review Workflow（只判不修） | 临时只读 Worker |
| 工匠 | `tdd`、`code-review`、`diagnosing-bugs`、`prototype`、`pr`、`implement-spec` | Development Workflow | 执行 Worker（按 touchset） |
| 游侠 | `research`、`how`、`why` | 检索 Workflow（证据与来源） | 临时调查 Worker |
| 学者 | `lead-writer`、`writing-for-agents`、`to-spec`、`writing-*` | 文档 Workflow | 无 |
| 德鲁伊 | `lead-artist`、`director`、`design-critique`、`design-handoff`、`alt-text` | Design-handoff Workflow | 无 |
| 大法师 | `codebase-design`、`domain-modeling`、`diagnosing-bugs` | 技术决策 Workflow | 无 |
| 奇想师 | `sharpen`、`grilling`、`prototype`、`pk` | 创意发散 Workflow | 无 |
| 守夜人 | `incident-response`、`runbook` | 巡检 Script（优先）＋ 异常升级 Workflow | 无 |

## 3. 落点同步

- 技能挂载：沿用团队共享目录的名单正本（teams/kai-mode.md）§技能面（2026-11-21 裁剪）与同目录备份 `trim-manifest.json`；本批不批量删技能、不改实例技能目录。
- 角色正本：v8 起正本为 `roles/role-instructions/<person_id>.md`（一人一份，`adapters/profiles.json` 组装）；
  `roles/canon/` 与 kai-role-prompt 渲染链已随 v8 退役。本批不重写人格正本、不升版本。
  （本文件是 2026-11 的映射记录，其余段落按当时口径保留。）
- OpenBot  agent 设置由诺兹多姆（职业：记忆与框架维护者）负责，本批只改 Kai-mode 侧文档与清单，不触宿主设置。

## 4. 需团长拍板项（单列，均未执行）

1. 守夜人两名实例（琼恩·雪诺 / 奥斯温·灰钟）合并为一名：停谁、保谁、routine/记忆如何迁移。
2. 参谋长拉希奥、创作伙伴岸边露伴：建卡之外是否新建 Bot、模型/权限/记忆范围配置。
3. 逐星系九位按需席位是否停用或转 Worker：涉及删除/停用 agent，须逐项批准。
4. 飞书前台路由从可莉抽成 Workflow 后的承接方与权限（跨 OpenBot 宿主侧，由诺兹多姆提案，团长拍板）。
5. Skill/Workflow 治理归口：诺兹多姆（时光龙族，职业：记忆与框架维护者）是否已授权接手 project:kai-mode 的 Skill 生命周期。
