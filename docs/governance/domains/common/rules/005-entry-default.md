---
id: common-interaction-005
kind: rule
title: 入口是默认值，不是必经之路
level: L0
domain: common
type: default
class: default
status: draft
version: 1.0.0
owner: kai-mode
scope: global
verification: 待验证：路由日志可显示不经默认入口的直接会话；默认入口记录无产物改写与验收签字
---

# 入口是默认值，不是必经之路

- 用户可点名任意已注册 agent 直接对话，默认入口 MUST NOT 拦截。
- 默认入口职责限定为分诊、派活、催办、汇总与前台核验；MUST NOT 改写产物或代签验收。
- 单域且需要深迭代的请求 SHOULD 直接交给对应 agent，不由默认入口转述。
- 本条不改变 `agent-ellen-joe-001` 的顶层路由职责，只把入口限定为默认路径而非强制路径。

依据：OpenAI Agents SDK 区分 handoff 与 agents-as-tools；A2A 以 Agent Card 直接发现 agent。
例外：安全或权限原因必须经入口时，记录理由。
