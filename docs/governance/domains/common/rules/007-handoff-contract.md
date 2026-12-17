---
id: common-interaction-007
kind: rule
title: 交接契约（声明控制权，回执只给路径与四件索引）
level: L0
domain: common
type: invariant
class: invariant
status: draft
version: 1.0.0
owner: kai-mode
scope: global
verification: 待验证：回执消息含路径与四件索引；handoff 文件存在；失败事件有返回记录
---

# 交接契约

- 交接 MUST 声明控制权是否交还。
- 未声明时 MUST 按 handoff 处理，由专家直接对用户收口。
- 需要交还时，MUST 按 `team-gates.md` §1 将交接正文落 `handoff/`；回执消息只给路径与四件索引：产物位置、tip、命令与关键读数、断言原文，不复述正文。
- 交接失败（超时、拒绝、证据不全）MUST 回到派出方；MUST NOT 静默重试。

依据：OpenAI Agents SDK 明确 handoff 不会自动交还，需要返回 handoff。
例外：无。
