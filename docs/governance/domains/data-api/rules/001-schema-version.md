---
id: data-api-schema-001
kind: rule
title: 跨进程 JSON 契约必须带 schema 版本字段
level: L1
domain: data-api
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: scripts/check-registry.py + 人工检查清单：新增 JSON 契约须带 schema 字段
---

# 跨进程 JSON 契约必须带 schema 版本字段

脚本、服务与清单之间交换的 JSON 契约必须带显式版本字段（如 `schema`），字段变更按版本走。

- 新契约先定 schema，再写读写双方。
- 不兼容改动升版本号，不静默改字段含义。
- 能机检的字段交给对应脚本校验，语义部分进人工检查清单。
