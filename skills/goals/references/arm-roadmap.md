# 治理臂能力台账（圣骑士／牧师）

> 排序口径：先「容易落地」，再「重要」；两样都占的进 P0。数据拿不到、判据没定的进缓办，
> 但必须登记在册并写清「为什么缓」与「重启条件」——缓不等于丢，见委托榜 G-06。
> 本台账只记「谁、上什么、怎么算上线」，实现细节与判据正文住在各臂自己的 `references/`。

## P0（下一批上线，各臂各两项）

| 臂 | 能力 | 落地方式 | 算上线的证据 |
|---|---|---|---|
| 圣骑士 | 处方 JSON：诊断清单结构化 | 定字段（目标／动作／依据／回滚／禁改）＋校验脚本 | 校验脚本正例全绿、缺字段判红 |
| 牧师 | 处方消费校验 | 上手前读处方 JSON 与团长签字字段，缺一件原地停 | `preflight.py` 增一处：处方缺失 rc=1 |
| 牧师 | 病历 JSONL | 每手一行落 run 目录，字段＝目标／动作／依据／回滚／时间 | 复查脚本能整批读回，字段齐 |
| 圣骑士 | 底账口径对齐台账 | 底账输出与 `docs/governance/goals.md` 同源计数 | 两处计数一致，doctor 绿 |

> 2026-12-17 落地：处方字段与校验 `skills/paladin/scripts/check-prescription.py`（`skills/paladin/references/prescription.md`）；处方消费 `skills/priest/scripts/preflight.py --prescription`（缺失 rc=1）；病历 `skills/priest/scripts/record.py`（append／check，下手路径不在处方 `actions` 里 rc=1）；底账同源 `scripts/text-debt.py summary` ＋ doctor `goals-ledger` 项。测试：`skills/paladin/tests`、`skills/priest/tests`。

## P1（重要但可等）

- 圣骑士评分卡机读化：评分卡从散文改 JSON，能汇总、能比版本。
- 牧师复查串联：一条命令串起本仓四处门禁，红了直接给回滚提示。
- 牧师留样强制前置：留样缺失即停，不靠人记（`preflight.py` 已有 `--backup-root`，只缺强制调用）。
- 改目标前的 ADR 影响面清单：列出受影响 ADR 与目标行，交团长拍。

## 缓办（登记在册，不排期）

| 能力 | 为什么缓 | 重启条件 |
|---|---|---|
| 消融实验自动化 | 判据要两周同类返工率与候选件体积实测，现在拿不到样 | 实测样本 ≥10 例后再议 |
| 处方自动改正文 | 越界：圣骑士只出候选不动刀，判据也没定 | 团长明确授权，且先试点 3 例 |
| 批量净化（一处方多文件并发） | 回滚粒度不够，半失败会留脏工作区 | 病历可回滚演练连过三轮 |
| 自动回滚执行 | 依赖 git 状态判定，误回滚代价高于收益 | 留样与回滚演练在试点仓通过 |
| 跨仓治理执行 | 作用域与权限边界未定 | 先出一条 ADR 定作用域 |

## 另账（不属于两臂，但影响治理可信度）

- `scripts/check-registry.py` 的实体源仍指旧布局 `core/skills`（现布局是仓根 `skills/`），因此第 ⑥ 项双向对账恒红
  （实测 5/6）。与两臂能力无关，属单项工具修复：重指实体源、复跑、再把它并入门禁。修好之前，能力登记册的可信度按第 ⑥ 项留白读。
  - **2026-12-17 已修（提交 `59a850b`）**：实体源改指仓根 `skills/`；`manifests/capability-registry.json` 补齐至 169 条（skill 50／playbook 45／command 8／script 66）；`python scripts/check-registry.py` 6/6 PASS（rc=0）；doctor 新增 `capability-registry` 项并绿（64 项：ok 62／skip 2／fail 0）。

## 记账规矩

1. 上线的进 P0 或 P1 表，写清证据；证据不到位不算上线。
2. 缓办项一个字都不许删，只许改「重启条件」。
3. 每条能力的判据只留一个家（各臂 `references/` 或脚本），本台账只引用不复制。
