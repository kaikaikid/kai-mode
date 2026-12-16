---
id: testing-regression-001
kind: rule
title: 每次改动跑相关 pytest，新失败模式补一条可机检用例
level: L1
domain: testing
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: python -m pytest scripts/tests -q + doctor skill-tests --with-tests
---

# 每次改动跑相关 pytest

改代码或门禁后必须跑相关测试；每遇到一个新失败模式，就补一条可机检的回归用例。

- 交付前至少跑 `python -m pytest scripts/tests -q` 与改动点对应的技能测试。
- 失败模式用例要能复现原 bug，修前红、修后绿。
- 不为了绿去删用例或放宽断言。
