---
id: design-ui-page-spec-002
kind: rule
title: 页面规格 page-spec v0（信封 + 通用区块 + 四原型白名单）
level: L1
domain: design-ui
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: scripts/render_page_spec.py --check
references: [ui/artifacts/tickets.spec.json]
---

# 页面规格

- 信封：`specVersion`、`kind`（doc/data/ops/figure）、`id`（全局唯一）、`title`（≤40 字）、`summary`、`nav`、`meta{source,owner}`、`blocks`（≥1）。
- 通用区块：heading、prose、list、table、code、callout、details、figure、chart。原型白名单之外的组合判红；`figure` 原型恰一个 figure。
- 规格只写「有什么」，不写裸色值/裸字号；渲染走 `render_page_spec.py`。
- 试点：`manual/tickets.html`（doc 原型）已用本规格重建，正文与旧页逐字一致。
