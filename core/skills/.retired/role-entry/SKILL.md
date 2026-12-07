---
name: role-entry
status: retired
approved_by: human:kaikaikid
approved: 2026-11-19
retired: 2026-12-02
sources: []
description: >
  已退役。专家角色不再按 profiles 逐个按需加载：装机只走 set-kai-mode 的安装步骤。
version: 0.2.0
updated: 2026-12-02
allowed-tools: Read
compatibility: Host-agnostic
metadata:
  alias: 专家入口（已退役）
---

# role-entry —— 已退役

> 本技能走过并失败：把角色入口做成一个「按需读 profiles」的技能。

## 为什么退役

现行装机口径把落点收成两处：职能子代理进宿主 agent 目录，主 AI 人格进会话级 `_primary.md`。
`.ai/roles/profiles/<role_id>.md` 不再是装机落点，本技能的取件路径随之失效。

## 现在走哪

- 装机：v8 没有装载器，`render-roles.py` 只有 `validate`／`profiles`／`prompt --profile <id>` 三个子命令
- 装几份：`bot` 七份具名子代理；`nonbot` 只装 `researcher`、`Plan`、`implementer`、`reviewer` 四份
- 症状判据与验收：`core/skills/set-kai-mode/SKILL.md`

本技能只留作历史指针，不再复制任何角色契约。
