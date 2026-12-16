---
id: common-generated-002
kind: rule
title: 能用脚本管理的数据不手填（生成物禁手改）
level: L0
domain: common
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: doctor governance-registry + doctor capability-registry
---

# 能用脚本管理的数据不手填

能由脚本或钩子生成、汇总、对账的数据，一律由脚本产出；手改生成物视为违规。

- 生成物头部注明「生成物，禁手改」，源在正本文件或清单里。
- 改生成物先改源，再重跑生成脚本；`governance-registry` 与 `capability-registry` 会重跑对账。
- 一次性数据也要留生成命令，不靠人记。
