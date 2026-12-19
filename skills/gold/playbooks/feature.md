# Feature —— 新功能与小改动施工

你拥有设计与验收：计划、审查、验证。实现派子代理，主会话握住方向；先看懂再改，一处语义只留一个家。

## 步骤

1. **看懂**：不熟的代码先按 `skills/how/SKILL.md` 走调用链；判据来历不明用 `skills/why/SKILL.md` 溯源。看不明白不动手。
2. **定竖切片**：把目标拆成能独立验收的竖切片与检查点（每步可运行、可测、可回滚）；跨 3 个以上文件或方向未定，先按 `playbooks/plan-first.md` 出规划表。
3. **拆任务**：按 `skills/to-tickets/SKILL.md` 拆票；已有整份 spec 的用 `skills/implement-spec/SKILL.md` 一把跑完，逐件施工用 `skills/implement/SKILL.md`。并行推进走 `skills/fleet/SKILL.md`，一票一 run。
4. **施工**：小步改、每步可回滚；纪律按 `skills/tdd/SKILL.md`。子代理任务卡固定首行「先读 `skills/fleet/SKILL.md` 与本卡」。
5. **自检**：跑测试与静态检查，命令与输出原样贴票；跑不了写缺件，不写「应该没问题」。
6. **交判词**：按 `skills/final-review/SKILL.md` 独立终审（只判不修）；再按 `playbooks/ship.md` 发货。

## 回报

做了什么、验收标准逐条结果、验证命令与读数原文、判词结论。未验证的写未验证，不许口头带过。
