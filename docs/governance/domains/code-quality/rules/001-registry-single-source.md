---
id: code-quality-registry-001
kind: rule
title: 注册表单一源（registry.json 只一份）
level: L1
domain: code-quality
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: doctor registry-file/registry-fields/plugin-manifest
---

# 注册表单一源

- 插件与技能清单只有仓根 `registry.json` 一份；marketplace 与 lock 由它派生，不手改。
- 治理 Registry（`docs/governance/registry/`）是生成视图，不是第二份注册表。
- 技能改名/搬家先改 `registry.json` 的 path，再跑生成器。
