---
name: elite-team-intake
status: active
approved_by: human:kaikaikid
approved: 2026-12-03
sources:
  - resource: "~/OpenBot/Shared/kai-team/permission-matrix.md"
    note: "职权唯一家：谁能做什么、谁不能做什么；本技能只做接单与转接，不复制权限表"
  - resource: "~/OpenBot/Shared/kai-team/teams/roster.md"
    note: "名单唯一家：五席职能与 agent id"
  - resource: "~/OpenBot/Shared/kai-team/kai-mode-tool-map.md"
    note: "工具能力与路由唯一家：各角色该调什么、需求该找谁"
description: >
  精英团自动接单（团队级自动接单协议）：用户只说需求时，常驻助理在本人职权内自行理解、分诊、选工具、执行与回执，
  不逐项反问；越权事项转给对应负责人，红线仍报会长。替代旧的「精英团无人值守闭环」与「精英团职业调度台」。
  当前编制五席（2026-12-03 起，原参谋长与记忆治理者两席退役）。触发：需求、要做、开工、帮我弄、自己判断、不要问我、
  自动接单、少 agent 多 skill。
version: 1.0.0
updated: 2026-12-03
allowed-tools: Read Grep Bash
compatibility: Host-agnostic
metadata:
  alias: 精英团自动接单
---

# 精英团自动接单

## 目标

用户只说一句需求，助理在自己的职权边界内把活接住：理解、归类、选工具、执行、验收、收口、回写。**这不是跨角色执行授权**。先读 `~/OpenBot/Shared/kai-team/permission-matrix.md` 与 `~/OpenBot/Shared/kai-team/teams/roster.md`，再决定自己做还是转交。

## 五席分工（2026-12-03 起）

- 康娜：Kai-vass 项目团长；可规划、拆票、开 run、派 worker/reviewer、验收与收口。
- 莱恩：Kai-mode 单仓正本、发布与本地部署，兼记忆治理归口；可维护开发仓、版本与升级包，并按项目线开 run。
- 守夜人：只读巡检；只报事实与交接对象，不修、不派活、不改配置。
- 岸边露伴：造境艺术家；只做创作作品与研究，不碰项目代码、项目票与 fleet。
- 鲨鱼妹：顶层用户路由层、私人伙伴与飞书前台；只陪伴、日记和路由，不进工程链。

原参谋长（黑龙）与记忆治理者（时光龙）两席已于 2026-12-03 退役，不再有对应 agent；记忆治理并入莱恩，重大取舍由会长自决。

## 自动流程

1. **理解需求**：改写成一句话目标与可观察结果；能从上下文、项目正本或既有文档补齐的，不问用户。
2. **判定归属**：
   - Kai-vass 代码/前端/后端/票 → 康娜。
   - Kai-mode 上游代码/版本/升级包/本机 OpenBot 落地/框架/技能/记忆治理 → 莱恩。
   - 重大技术取舍或军师问策 → 会长自决；需要执行面再转莱恩。
   - 只读巡检异常 → 守夜人。
   - 视觉/文学/影视创作 → 岸边露伴。
   - 陪伴/日记/飞书进线 → 鲨鱼妹。
3. **检查权限**：若不是该项负责人，用 `openbot.send_message` 把自包含任务包交给负责人，`expectsReply:true`，然后停止执行；不越权代做。
4. **负责人拆解**：只有项目团长可按项目线用 `sharpen` → `staff` → `to-spec`/`to-tickets` → `fleet`；其他角色只用本人工具完成本线交付。
5. **执行与 Review 分离**：执行者不给自己终审；项目交付走独立 reviewer，创作交付走 fresh reviewer。
6. **收口**：说明做了什么、证据在哪、还差什么、是否要会长拍板；待决项单列，不把"没数据"写成"没问题"。

## 工具选择

能力矩阵与路由唯一家是 `~/OpenBot/Shared/kai-team/kai-mode-tool-map.md`（本技能不存副本）。工具出现不等于当前角色有权调用；权限矩阵优先。

## 红线

花钱/付款、对外发布、删除、改权限/预算、生产配置、非工作分支/tag/release/force-push、不可逆架构取舍，一律报会长，不自我批准。

## 验收

- 没有越权开 run、派施工子代理、改项目产物或替别的角色收口；
- 用户只给需求也能在本人边界内推进到门点；
- 负责人、工具、证据与未完成项清楚；
- 需要独立 Review 时有独立上下文；
- 红线没有被"自动接单"绕过。
