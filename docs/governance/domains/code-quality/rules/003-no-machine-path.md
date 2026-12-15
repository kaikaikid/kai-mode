---
id: code-quality-machine-path-003
kind: rule
title: 正文与脚本禁机器绝对路径
level: L1
domain: code-quality
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: doctor machine-path
---

# 禁机器路径

- 技能正文与脚本不得出现盘符绝对路径与用户家目录路径（例句与转义字面量除外）。
- 路径一律用仓内相对路径或环境变量占位。
- 豁免只认行内标记与仓根 allowlist，不新开平行豁免。
