---
name: goals
status: active
approved_by: human:kaikaikid
approved: 2026-12-16
sources: [docs/governance/goals.md, docs/governance/charter.md, skills/gold/SKILL.md, skills/.retired/paladin/SKILL.md]
description: >
  委托榜：长期目标的唯一正本入口。收委托、判格式、落一行、改状态、查 ADR 牵连；
  做法与证据一律给指针，不铺正文。不做：不替团长排序、不写方案正文、不改 ADR 正文。
version: 0.1.0
updated: 2026-12-16
allowed-tools: Read Grep Edit Bash(python:*)
compatibility: Host-agnostic; 需要 gold 已装；正本在 docs/governance/goals.md
---

# goals（委托榜）

一句话：团长要办的长期目标只住 `docs/governance/goals.md`（委托榜）。本技能只管四件——怎么收、怎么写、怎么改、改完查什么。委托板是 `gold` 的入口接委托段，不是本文件。

## 不做

- 不替团长排优先级：只把取舍摆到台面上，排序由团长拍。
- 不写做法：目标行只到「验收」与「下一步」，方案正文归对应臂与 `references/`。
- 不改 ADR 正文：要改就新开一条 ADR，编号回填本表 ADR 列。
- 不把聊到的话直接当目标：没有验收、没有归属的，先落 `later` 行占位。

## 五步

1. **收委托**：只问清两件——目标一句话、怎么算做完（可机检的验收）。其余用默认值，不追问。
2. **判格式**：提交行先过 `check-entry.py`，红了打回委托方重写，不带病落盘。
3. **落一行**：Edit 正本目标表，一次只加一行；状态词用封闭四值。
4. **查牵连**：这条目标牵着哪份 ADR、还成不成立；要动决策就新开 ADR 再回填编号。
5. **收口**：三件门禁全绿才算交差（见「门禁」）。

## 六列格式

| ID | 目标 | 状态 | 验收 | 下一步 | ADR |
|---|---|---|---|---|---|

细则（字数、禁项、判红口径）住 `references/format.md`。状态四值：`now` / `next` / `later` / `dropped`，`now` 最多 2 条。

## 门禁

```bash
python skills/goals/scripts/check-entry.py --text "<提交行>"
python skills/goals/scripts/check-entry.py --canonical --file docs/governance/goals.md
python scripts/check-goals.py
python scripts/gen-adr-index.py --check
```

三条全绿才算收口；仓级门禁另跑。

## 指针

- 目标正本：`docs/governance/goals.md`
- 治理臂能力台账（先上什么、缓什么）：`references/arm-roadmap.md`
- 底线与原则：`docs/governance/charter.md`；冻结路线：`docs/governance/route.md`
