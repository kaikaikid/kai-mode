---
id: common-verifiable-003
kind: rule
title: 每条强制规则可验证、可追溯、可撤回（active 必有 verification）
level: L0
domain: common
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: doctor governance-registry（active 无 verification 判红）
---

# 每条强制规则可验证

强制规则必须同时满足三点：可验证（有命令或二值人工清单）、可追溯（有 ID 与 owner）、可撤回（写明退役或复审条件）。

- 晋升 `active` 必须有验证证据；没有证据最多停在 `trial`。
- 规则 ID 生效后不改，退役号永不复用。
- 无法验证的提醒不写成强制规则，留在建议或技能正文里。
