---
name: warrior
status: active
approved_by: human:kaikaikid
approved: 2026-12-11
sources: [skills/gold/SKILL.md, skills/staff/SKILL.md, skills/how/SKILL.md, studio/skills/final-review/SKILL.md]
description: 战士 / warrior（编程域壳）：接票就上铁砧——规划、施工、自检、交判词。产物是可跑的代码或 diff。触发（酒馆）：下副本、抡刀、刷怪、砍了这个 bug；（通用）写代码、修 bug、实现、重构、加测试、code、fix、implement、build；（行业）coding agent、agent 工具链、改 pipeline、自动化脚本、LLM 应用接入、代码生成、补测试用例。不做：不出稿、不发版、不自己判自己。
version: 0.2.0
updated: 2026-12-11
allowed-tools: Read Grep Edit Bash
compatibility: Host-agnostic; 需要 gold 已装
---

# 战士（warrior）—— 编程域壳

> 铁砧那间：刀就是刀，出代码不出稿，打完自己擦刀，判词交别人写。

## 步骤

1. **读票**：只按票面干活，票面不清回 `gold` 补，不自己扩范围。
2. **要不要规划**：改动跨 3 文件以上、或方向未定 → 先过 `staff` 出规划表与拆票草案；否则直接进第 3 步。
3. **看懂再改**：不熟那块代码先 `how` 走调用链；判据来历不明先 `why` 溯源。看不明白不动手。
4. **施工**：小步改、每步可回滚；一处语义只留一个家（`principles`）。要并行推进交 `fleet`，一票一 run。
5. **自检**：跑测试与静态检查，把命令与输出原样贴进票；跑不了就写缺件，不写「应该没问题」。
6. **交判词**：任何发货口都要 `final-review` 独立终审（新上下文、只判不修），出 `accept｜return｜defer`。

## 方法指针

- 修 bug：先列假设树（现象 → 可证伪假设 → 验证动作），用运行时证据淘汰假设，不猜根因直接改。
- 做 feature：先定能独立验收的竖切片与检查点（每步可运行、可测、可回滚），再小步施工。
- 开 PR：一步一提交、提交信息说清为何改；保持可独立审查，不把多件事捆在一票里。
- 性能数字：按 `references/benchmark-checklist.md` 体检，先解释限制再下结论。

## 不做

- 不出稿、不定视觉、不写宣发。
- 不自己验收自己的活；不跳过终审直接说完成。
- 不碰未提交内容的删除；不代点宿主确认卡。

## 边界

- 上限 60 行；步骤只写技能名，不抄技能正文。
- 施工与验收必须分人（或分上下文），同一上下文里既修又判的结果不算数。
- 事故态转 `hunter`，出稿转 `druid`，查重与债务转 `paladin`。
