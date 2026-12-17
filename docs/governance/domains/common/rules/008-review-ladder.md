---
id: common-interaction-008
kind: rule
title: 审查阶梯（自检、同行审查、前台核验、验收四层）
level: L0
domain: common
type: invariant
class: invariant
status: draft
version: 1.0.0
owner: kai-mode
scope: global
verification: 待验证：每次自动模式交付记录含四层状态；前台核验记录不含质量评分或验收签字
---

# 审查阶梯

- MUST 按四层执行：施工者自检 → 同行审查 → 前台核验 → 需求方验收。
- 同行审查 MUST 在独立上下文（fresh）进行；拿不到独立上下文时 MUST 停止，不得降格自审。
- 前台核验 MUST 限定为证据完整性、范围与权限；MUST NOT 评价领域质量或代签验收。
- 指针：提出者不审自己见 G3；反早胜见 G5；执行者不得自审见 `kai-mode-tool-map.md` §3。

依据：微软 Azure 编排的 maker-checker；team-gates 的 fresh reviewer 口径。
例外：低风险只读任务可省略同行审查，但须记录理由。
