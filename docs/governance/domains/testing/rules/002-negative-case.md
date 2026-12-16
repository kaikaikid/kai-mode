---
id: testing-negative-002
kind: rule
title: 新门禁必须带正例全绿＋反例判红
level: L1
domain: testing
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: python -m pytest scripts/tests -q（含 negative 用例）+ doctor skill-tests --with-tests
---

# 新门禁必须带正例与反例

每新增一条门禁或校验脚本，都要同时有正例（合法输入全绿）与反例（缺字段、坏数据判红）。

- 反例至少覆盖「缺必填字段」与「取值非法」两类。
- 反例测试要断言返回码与关键报错词，不只断言非零。
- 门禁不删判据换绿；要改判据先写新 ADR 或 issue。
