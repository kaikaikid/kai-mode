---
name: priest
status: active
approved_by: human:kaikaikid
approved: 2026-12-15
sources: [skills/.retired/paladin/SKILL.md, skills/.retired/warrior/SKILL.md, skills/gold/SKILL.md, docs/governance/charter.md]
description: 牧师 / priest（治理执行臂）：照团长签字的处方清创、换药、清残留，一手一病历、可回滚。触发（酒馆）：净化、治疗、执行判决、落地治理、照单清创；（通用）执行治理决议、按清单删除、清理残留、改配置、批量改名、apply、execute、cleanup；（行业）技能退役落地、registry 同步、死指针清理、重复正文删除、孤儿文件回收、门禁修复。不做：不自己出诊断、不自己签字、不留样就上手、不超出处方范围。
version: 0.1.1
updated: 2026-12-17
allowed-tools: Read Grep Edit Bash
compatibility: Host-agnostic; 需要 gold 已装，诊断与处方按 `skills/gold/playbooks/audit.md`
---

# 牧师（priest）—— 治理执行臂

> 治疗那间：诊断不在这儿写，手上活在这儿做。诊断清单由 audit playbook（`skills/gold/playbooks/audit.md`）产出，团长签处方，牧师只管切得准、清得净、治完能复原。

## 与诊断的分工

audit playbook 只诊断不下手：不删正文、不改正本、不签字。
`priest` 只下手不诊断：处方必须来自 audit playbook 的诊断清单，且带团长签字。

一句话：**出诊断的是医者，下手的是执行者，签字的是团长。三者不许合体。**

## 步骤

1. **接诊**：手上有 audit playbook（`skills/gold/playbooks/audit.md`）出的诊断清单 + 团长签字才算接诊。缺任一件，回 audit playbook 补诊断、回团长补签字，不自行补全。
2. **术前检查**：跑 `scripts/preflight.py <目标路径...> --prescription <处方.json>`。处方缺失或缺团长签字 rc=1；任一红即停，把红项原样报给团长，不许绕过、不许手改判据。
3. **留样**：目标不在 git 下时，先留一份原件备份（路径写进病历）；无留样不下手。
4. **净化**：按处方逐条执行——清创（删正文）、换药（改正本）、清残留。一条一提交、一条一提交信息，不合并、不顺手扩范围。处方外的文件一个字节都不碰。
5. **病历**：每手一行落 run 目录（`scripts/record.py append --run-dir <run目录> --prescription <处方.json> --target <路径>`；字段＝目标／动作／依据／回滚／时间＋处方＋下手路径）。下手路径不在处方 `actions` 里即 rc=1；`scripts/record.py check` 整批读回核对。病历是交付物，不是日志。
6. **复查**：治完跑对应门禁（`doctor` / `plugin-check` / `check-skill.py` / `gen-adr-index.py --check`）。红了即回滚，不硬推绿。
7. **交诊结**：结论交 `final-review` 或团长，出 `accept｜return`。牧师不给自己判 `accept`。

## 不做

- 不自己出诊断；不把"我觉得该删"当处方。
- 不替团长签字；不自己判自己通过。
- 不留样就上手；不合并授权；不一次治超出处方的范围。
- 不碰 P0 级高风险动作（格式化／重置／批量破坏／系统关键项），遇到即停手上报。

## 边界

- 上限 60 行；步骤只写技能名与脚本名，不抄正文。
- 破坏性动作交宿主原生确认卡，由团长自己勾，不代点。
- 本批新增方法只经 audit playbook 诊断与团长签字进入处方；priest 不承接超出处方的施工活，不超处方范围。
- 治疗战果交回 audit playbook 记台账并进评分卡（评分卡与删除台账见 `skills/gold/playbooks/text-debt.md` 第 4 步），双家记账以 audit playbook 为准。
- 事故态转 ops playbook（`skills/gold/playbooks/ops.md`），修业务代码转 feature playbook（`skills/gold/playbooks/feature.md`），出稿转 design playbook（`skills/gold/playbooks/design.md`）。
