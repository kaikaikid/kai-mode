---
id: code-quality-generated-004
kind: rule
title: 生成物禁手改（Registry 与锁文件）
level: L1
domain: code-quality
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: doctor governance-registry + plugin-check 锁比对
---

# 生成物禁手改

- `docs/governance/registry/*.json`、`manifests/plugins.lock.json`、`marketplace.json` 都是生成物：改源、跑生成器。
- doctor 重跑生成器比对，逐字节不一致即红，疑似手改输出直接点名。
- 手改一次就双源漂移，后续对账成本远高于重跑成本。
