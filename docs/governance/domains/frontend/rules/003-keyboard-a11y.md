---
id: frontend-keyboard-003
kind: rule
title: 交互控件键盘可达（语义标签、focus 可见、Enter/Space 可触发）
level: L1
domain: frontend
type: default
class: default
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: 人工检查清单：Tab 走查全部可交互控件 + 对比度 AA 4.5:1 读数
---

# 交互控件键盘可达

所有可交互控件必须能用键盘走完：Tab 可达、focus 有可见样式、Enter 或 Space 可触发，语义角色与可访问名称齐备。

- 导航、页签、折叠面板与按钮不用纯 `div` 模拟；需要时补 `role`、`aria-*` 与键盘事件。
- 正文对比度按令牌值算，至少 AA 4.5:1；窄屏下导航可收起、不溢出。
- 验收时逐页 Tab 走查并记录读数，不只看截图。
