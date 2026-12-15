---
name: project-lead-capability
status: retired
approved_by: human:kaikaikid
approved: 2026-12-03
retired: 2026-12-03
sources: []
description: >
  已退役。项目团长能力合并进 `gold`（主入口与验收清单）与 `fleet`（执行内核），本目录只保留历史验证用例，不再作为可用技能加载。
  触发：无；命中「项目团长能力／项目 lead」时改读 `gold` 与 `fleet`。
version: 1.0.1
updated: 2026-12-03
allowed-tools: Read
compatibility: Host-agnostic
metadata:
  alias: 项目团长必备能力
  retired_to:
    - gold
    - fleet
---

# project-lead-capability — 已退役

本技能已合并退役。沿用旧入口时只做一次转接，不再从本文件加载规则：

- 团长主入口、规划/预检、机械验收、独立 Review、收口回写、AFK 规则 → `core/skills/gold/SKILL.md`。
- 执行内核、run/task/gate/claim/report/verdict/ship 流程 → `engine/skills/fleet/SKILL.md`。
- 历史真机用例保留在 `references/verification-cases.md`，仅作审计，不作为现行判据。
