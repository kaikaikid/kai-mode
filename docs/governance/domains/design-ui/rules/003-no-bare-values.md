---
id: design-ui-no-bare-003
kind: rule
title: 规格与页面禁裸值（色值与字号只用令牌）
level: L1
domain: design-ui
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: scripts/render_page_spec.py 校验 + doctor machine-path/ui-dangling-tokens
---

# 禁裸值

- 颜色：只许 `var(--*)`；规格里出现 `#hex` / `rgba(` 即红。
- 字号与间距：只许令牌档（`--fs-*`、`--sp-*`、`--r-*`）；规格里写裸 `px` 即红。
- 图区块例外：archify IR 自有校验管，不在本条范围。
