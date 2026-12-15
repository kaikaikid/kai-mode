---
id: code-quality-frontmatter-002
kind: rule
title: frontmatter 八字段顺序固定
level: L1
domain: code-quality
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: doctor skill-frontmatter/frontmatter-yaml
---

# frontmatter 顺序

- 顺序固定：name → status → approved_by → approved → sources → description → version → updated。
- name ＝ 目录名 ＝ 注册表名，三处一致；version 必须是 semver。
- 顺序错或名不一致 doctor 直接红，不靠自觉。
