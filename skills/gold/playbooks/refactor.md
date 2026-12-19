# Refactor —— 重构与架构深化

先对齐结构再动手：改结构之前把边界和数据形状说清，改完用测试证明行为没变。

## 步骤

1. **看现状**：按 `skills/how/SKILL.md` 走调用链与所有权；涉及跨模块边界先按 `skills/codebase-design/SKILL.md` 对齐深模块词汇与深化方向。
2. **找深化点**：按 `skills/improve-codebase-architecture/SKILL.md` 出候选清单（每个候选带依据与风险），只报不改，等拍板。
3. **定切片**：按 `skills/to-tickets/SKILL.md` 把选中的深化拆成可独立验收的票；跨多文件或方向未定先走 `playbooks/plan-first.md`。
4. **施工**：逐票按 `skills/implement/SKILL.md` 小步改，行为不变的用 `skills/tdd/SKILL.md` 先红后绿守住；一处语义只留一个家。
5. **验收**：按 `skills/code-review/SKILL.md` 双轴审查（规范轴＋票面轴）交独立判词，再按 `playbooks/ship.md` 发货。

## 回报

深化点清单与取舍、每票的验证命令与读数、行为不变的证据（测试结果原文）。
