---
id: frontend-tokens-002
kind: rule
title: 组件样式只用设计令牌（禁裸色值、裸字号、裸圆角）
level: L1
domain: frontend
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: doctor ui-dangling-tokens + doctor ui-scale + doctor ui-legacy-palette
---

# 组件样式只用设计令牌

组件与页面只通过 `var(--*)` 引用令牌，不写裸 `#hex`、`rgba(`、裸 `font-size`、裸圆角与间距。

- 令牌唯一源是 `ui/tokens.css`；派生副本由脚本同步，不手改。
- 引用的每个 `var(--x)` 必须有定义，否则 `ui-dangling-tokens` 判红。
- 新增视觉取值先加令牌，再在组件里引用。
