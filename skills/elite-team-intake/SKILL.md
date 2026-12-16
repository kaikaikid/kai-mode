---
name: elite-team-intake
status: active
approved_by: human:kaikaikid
approved: 2026-12-03
sources:
  - resource: "~/OpenBot/Shared/kai-team/permission-matrix.md"
    note: "职权唯一家：谁能做什么、谁不能做什么；本技能只做接单与转接，不复制权限表"
  - resource: "~/OpenBot/Shared/kai-team/teams/roster.md"
    note: "名单唯一家：当前席位职能与 agent id；本技能不抄名单"
  - resource: "~/OpenBot/Shared/kai-team/kai-mode-tool-map.md"
    note: "工具能力与路由唯一家：各角色该调什么、需求该找谁"
description: >
  酒馆自动接单：用户只说需求时，常驻助理在本人职权边界内理解、分诊、读唯一家、按宿主原生能力转接或执行、收口；
  不逐项反问；越权转负责人，红线按唯一 taxonomy 停。触发：需求、要做、开工、帮我弄、自己判断、自动接单。
version: 1.0.2
updated: 2026-12-17
allowed-tools: Read Grep Bash
compatibility: Host-agnostic
metadata:
  alias: 酒馆自动接单
---

# 酒馆自动接单

## 目标

用户只说一句需求，助理在自己的职权边界内把活接住：理解、归类、读唯一家、转接或执行、验收、收口、回写。**这不是跨角色执行授权**。

## 唯一家读取（每次开工前）

1. 名单与当前席位：`~/OpenBot/Shared/kai-team/teams/roster.md`。
2. 职权与红线 taxonomy：`~/OpenBot/Shared/kai-team/permission-matrix.md` 与 `skills/gold/references/permissions.md`。
3. 工具/路由能力：`~/OpenBot/Shared/kai-team/kai-mode-tool-map.md`。
4. 宿主专有派活方式：只读对应 `adapters/<host>.md`，不把宿主细节写回 core。

本文件不复制名单、权限表、宿主消息 API 或红线枚举；只保留接单动作。

## 自动流程

1. **理解需求**：按 `gold` §1 三级需求校准（L1 理解校验／L2 深度需求挖掘／L3 交付校准）走，改写成一句话目标与可观察结果；能从上下文、项目正本或唯一家补齐的，不问用户。
2. **判定归属**：按 roster/permission/tool-map 决定自己做还是转交；不按本文件内的旧名单猜。
3. **检查权限**：若不是该项负责人，用当前宿主原生转接能力把自包含任务包交给负责人，然后停止执行；不越权代做。
4. **负责人拆解**：项目线负责人按本项目流程规划、拆票、执行与独立 Review；其他角色只用本人工具完成本线交付。
5. **执行与 Review 分离**：执行者不给自己终审；项目交付走独立 reviewer，创作交付走 fresh reviewer。
6. **收口**：说明做了什么、证据在哪、还差什么、是否要拍板；待决项单列，不把“没数据”写成“没问题”。

## 红线

红线 taxonomy 只有一个家：`skills/gold/references/permissions.md`（四类：花钱 / 对外真发布 / 不可逆 / 删未提交内容）。本技能只引用，不复制、不改写、不扩权。命中时停该需求并报对应拍板人。

## 验收

- 没有越权开 run、派施工子代理、改项目产物或替别的角色收口；
- 用户只给需求也能在本人边界内推进到门点；
- 负责人、工具、证据与未完成项清楚；
- 需要独立 Review 时有独立上下文；
- 红线没有被“自动接单”绕过。
