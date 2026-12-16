---
id: architecture-host-neutral-003
kind: rule
title: 内核不依赖宿主专有 token（宿主差异留在适配层）
level: L1
domain: architecture
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: doctor host-neutral + doctor openbot-projection
---

# 内核不依赖宿主专有 token

内核、技能正本与角色正文保持宿主中立；某个宿主专有的路径、环境变量或工具名只允许出现在对应适配层。

- 换宿主不改内核正文，只改适配器与投影。
- 投影与正本不一致由 `openbot-projection` 判红。
- 新增宿主能力先问「能否放适配层」，不能才讨论改内核。
