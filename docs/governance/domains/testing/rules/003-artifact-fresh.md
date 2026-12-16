---
id: testing-fresh-003
kind: rule
title: 提交产物必须与源码一致（构建物新鲜度有测试钉住）
level: L1
domain: testing
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: python -m pytest scripts/tests/test_console_build.py -q（test_committed_artifact_is_fresh）
---

# 提交产物必须与源码一致

入库的生成物（中控台、锁文件、治理 Registry）必须由当前源码重新构建得到；源码改了要同批重建并提交。

- 构建脚本是唯一出口；不手改生成物。
- 产物新鲜度由对应测试与 `governance-registry` 重跑对账钉住。
- 提交前发现产物落后，先重建再提交，不把旧产物带进下一批。
