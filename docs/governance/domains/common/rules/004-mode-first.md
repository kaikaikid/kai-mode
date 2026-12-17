---
id: common-interaction-004
kind: rule
title: 先判模式，再判域（agents-mode 总称，对话／自动两模式）
level: L0
domain: common
type: invariant
class: invariant
status: draft
version: 1.0.0
owner: kai-mode
scope: global
verification: 待验证：自动模式运行记录含 mode 字段；晋升 active 须真实运行记录（doctor governance-assets 复核）
---

# 先判模式，再判域

本组六条同属 **agents-mode**（agent 的分发与交互）：它管运行交互，与 `rolelib.py` 的 bot / 非 bot 产品形态轴正交，互不替代。

每次交互开始时先判模式，再判域：

- 对话模式：人发起、同步、原则上无副作用。
- 自动模式（auto-loop）：由目标、routine、事件或他人委派发起，可异步，可有副作用。

- 对话模式 MUST NOT 套任务包、证据或审批门。
- 自动模式 MUST 适用 `common-interaction-006` 至 `009`。
- 判不清时 SHOULD 按自动模式处理。
- 不适用：单纯阅读规范、查询文档。

依据：模式决定流程重量，避免闲聊装流程、代理漏门（Anthropic《Building effective agents》按复杂度取最低档）。
例外：无。
