---
id: architecture-single-home-001
kind: rule
title: 唯一代码正本单一仓（不设第二套开发正本）
level: L0
domain: architecture
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: doctor decoupling-gate + doctor project-aliases
---

# 唯一代码正本单一仓

框架代码、执行内核、doctor 与投影规则只有一个开发正本仓；其它仓只承载文档、归档或项目实例。

- 不建第二套并行开发仓；旧仓归档后不再接收功能改动。
- 项目仓对正本的引用走别名桥与配置，不写死机器路径。
- 改架构前先看 `docs/adr/`，不可逆取舍落新 ADR。
