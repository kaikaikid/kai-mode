---
id: common-interaction-006
kind: rule
title: 自动模式任务包（双面字段，权限预算停条件只引不抄）
level: L0
domain: common
type: default
class: default
status: draft
version: 1.0.0
owner: kai-mode
scope: global
verification: 待验证：任务图字段检查；票内无权限预算停条件重复定义；brief 指代检查
---

# 自动模式任务包

自动模式的委派必须自包含，字段按承载面取，不在本规则内重定义权限、预算、停条件：

| 语义 | fleet 面 | OpenBot 面（send_message） |
|---|---|---|
| 目标与范围 | `brief` | 任务包正文首段（目标、范围） |
| 文件范围 | `touchset` | 交付位写明路径或工作区 |
| 验收 | `ac` | 任务包「验收」字段 |
| 交付位与证据形态 | `expected_output`，回执按信封契约（`claims[]`、`artifacts[]`、判词） | 回执四件（见 `common-interaction-007`） |

- 权限 MUST 引用 `permission-matrix.md` 与 agent 资产的 read/write，不在任务包内改写。
- 预算 MUST 引用 run 级配置（`timeout_minutes`、重试预算，见 fleet `skills/fleet/references/concurrency.md`）；spend 口径按完成时间计、重试相加、未报明说。
- 停条件 MUST 引用门点 G0/G1/G2 与失败策略（3 次 return 转 blocked、超时转 failed）；任务级额外停条件 MAY 写进 `brief`，但必须给理由。
- 需要回话时 MUST 给返回条件与回执格式（OpenBot 面用 `expectsReply: true` 与 `replyToMessageId`）。
- `brief` MUST 自包含，MUST NOT 写「见上文」「同上」类依赖会话的指代。

依据：fleet 任务卡与信封契约是代码派活正本；charter 4.2 第 8 条不重复其他文件的权威定义。
例外：紧急只读调查可先给目标、范围、停条件三项，事后补全并留记录。
