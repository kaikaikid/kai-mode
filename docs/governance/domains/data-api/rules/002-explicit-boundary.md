---
id: data-api-boundary-002
kind: rule
title: 数据层只经显式接口读写（不跨层直连内部存储）
level: L1
domain: data-api
type: default
class: default
status: trial
version: 0.1.0
owner: kai-mode
scope: global
verification: 待补：跨层调用点盘点清单（人工评审）
---

# 数据层只经显式接口读写

调用方通过显式接口读写数据，不跨层直连内部存储或私有文件。

- 接口契约写明输入、输出与错误形状。
- 直连内部存储的旧路径登记为债务，新增调用不再放行。
- 本规则暂为 `trial`，待补跨层调用点盘点脚本后再评估晋升。
