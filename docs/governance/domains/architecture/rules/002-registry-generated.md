---
id: architecture-registry-002
kind: rule
title: 架构元数据由 Registry 四份生成物承载（rules/skills/projects/relations）
level: L1
domain: architecture
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: doctor governance-registry（四份生成物一致、引用无悬空）
---

# 架构元数据由 Registry 承载

规范、技能、项目与关系的机器可读视图统一落在 `docs/governance/registry/` 四份生成物里，由 `scripts/gen-governance-registry.py` 生成。

- `rules.json` 由规则正本 frontmatter 聚合；`skills.json` 跟根 `registry.json` 条数一致。
- 生成物之间以 id 互相引用，悬空引用判红。
- 视图（图、页面）从 Registry 渲染，是视图不是正本。
