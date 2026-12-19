---
name: paladin
status: active
approved_by: human:kaikaikid
approved: 2026-12-11
sources: [skills/gold/SKILL.md, skills/harness-audit/SKILL.md, skills/principles/SKILL.md]
description: 圣骑士 / paladin（治理域壳）：守誓查律、清点行囊——账本、分档、门禁、评分卡，只出候选不动刀。触发（酒馆）：守誓、查律、清点行囊、验一验规矩；（通用）治理、体检、收敛、对账、文本债务、查重、audit、govern、cleanup、debt；（行业）agent 产出审查、hallucination 风险、评测口径、技术债盘点、harness 审计、MCP 权限边界；（散文治理，承 keep-fit 退役遗产）散文治理、去散文、文档瘦身、规则重复、文案太水、payload 承载率、散文体检、减肥、keep-fit。不做：删正文、改正本、自己签字放行。
version: 0.2.1
updated: 2026-12-17
allowed-tools: Read Grep
compatibility: Host-agnostic; 需要 gold 已装
---

# 圣骑士（paladin）—— 治理域壳

> 账房那间：记的是账，不是刀。只出候选与判词，动刀必须团长签字。

## 步骤

1. **底账**：跑 `references/text-debt.md` 第 1 步，把文档与技能登记成底账（缺件如实写 `missing`）。
2. **分档转门禁**：第 2 步四档分类（A 重述／B 可强制／C 不可约／D 指针）；B 档能机检的转成门禁，A 档改指针。
3. **实证**：第 2.5 步必走——判据只认 autoloop `hub.db` 与 magpie `turns.jsonl` 的实测打开率，拿不到写「无实测」，不许零值兜底。
4. **消融**：第 3 步默认 SKIP；只有三种情况升级（删后两周同类返工／候选件 > 20KB／团长点名）。
5. **出评分卡**：第 4 步四件产物（评分卡／零打开清单／删除台账／失败模式转 test）。
6. **审计与查重**：要判技能、插件、ADR、协议的质量与重叠 → `harness-audit`；要判「一个语义几个家」→ `principles`。
7. **出处方**：诊断清单结构化按 `references/prescription.md`（目标／动作／依据／回滚／禁改＋团长签字），`scripts/check-prescription.py` 校验；只出候选不动刀。
8. **只读调查与纠错指针**：调查先列证据面与未知，不动文件；同类纠错第二次转门禁的唯一家见 `../gold/references/change-completeness.md`，轻量评测走 `harness-audit`。

## 不做

- 不删正文、不改正本、不替团长签字。
- 不做硬门禁的终裁；不修代码不开票。
- 面板只落 db，不提供点按钮改仓。

## 边界

- 上限 60 行；治理四步正文在 `references/text-debt.md`，本壳只给入口。
- 破坏性动作交宿主原生确认卡，由团长自己勾。
- 周期任务挂 `jobs/text-debt-monthly.json`，每月跑第 1、2、4 步。
