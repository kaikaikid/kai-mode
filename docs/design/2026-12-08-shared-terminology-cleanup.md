# 0055 共享层旧称呼统一清理（待施工，不随 0054 发布）

> 日期：2026-12-08 ｜ 开卡：莱恩·逐星 ｜ 决策依据：ADR-0054（仓内正本已落地）。
> 本票只登记范围与验收，不在本轮施工；0054 只管 `D:\kaikaikid\tools\kai-mode` 仓内活面与投影。

## 目标

把 `C:\Users\Administrator\OpenBot\Shared\kai-team\` 里的现行口径从「会长／项目团长／冒险公会／公会库／GUIDE.md／主 AI 人格＝康娜」切到 ADR-0054：团长（人）、队长（AI 项目线负责人，`project_lead` 保留）、酒馆冒险团（团部）、副本攻坚队（L1）、团队层／团队库、任务／票／issue、攻略 `.ai/README.md`、侍从长（鲨鱼妹，`default_entry`＋`top_router`）。历史回执、变更记录、明确标注 superseded/历史件保留原词并加退役标记，不硬删证据。

## 范围

- 优先活文档：`kai-mode-tool-map.md`、`output-contract.md`（本轮已单独改成薄指针＋OpenBot 差异，作为样板）、`memory-architecture-v1.1.md`、`teams/roster.md`、`permission-matrix.md`、`team-gates.md`、`关系卡`与`角色`/`技能`映射页。
- 次优先：其他 Shared/kai-team 顶层 `.md` 中作为现行口吻出现的旧称呼；历史回执/审计文档只加退役标记，不改事实。
- 不改：Kai-vass 项目业务与产品取舍（另票）；OpenBot 身份/权限/预算/删除（红线，按权限矩阵报团长）。
- 不建第二套正本：术语统一引用仓内 `GLOSSARY.md` 与 ADR-0054；Shared 只许追加 OpenBot 宿主差异。

## 验收

1. 活文档现行口吻中 `会长`、`项目团长`、`冒险公会`、`公会库`、`GUIDE.md`、`主 AI 人格` 零命中；历史件与退役说明带 `canon:allow-retired` 或 `superseded-by`。
2. `Shared/kai-team/output-contract.md` 与仓内 `roles/output-contract.md` 地位关系为「指针＋差异层」，不再复述结构条文。
3. 共享技能/角色映射中的 `sharpen`、`staff`、`how`、`why`、`fleet`、`board` 等归属说明与仓内 registry/role 正本一致。
4. 实测：OpenBot 各 agent 的 AGENTS.md 与 host 适配层读到的共享契约、术语表无冲突；跑一次 `doctor.py`、`naming-audit.py` 与 `output-contract check`，不因共享层旧词回潮。
5. 团长审批的事项（权限、身份、删除、付费、发布）保留为待决，不由本票自批。

## 停条件与权限

- 权限：改 Shared/kai-team 文档；碰身份、权限、删除、预算、生产配置或 Kai-vass 项目取舍即停止并报团长。
- 停条件：发现旧词所在文件是历史回执或外部服务快照，先标退役不重写事实；发现第二套正本，先收口到仓内再继续。
- 交付：按四件套回执（改了哪些文件、门禁读数、AC 逐条证据、未做/未验项）写在 done 卡 outcome，不写「全绿」空话。

## 看板卡

`handoff/60-board/open/2026-12-08-07-task.md`：0055 共享层旧称呼统一清理（依赖 0054 已发布；本轮不施工）。
