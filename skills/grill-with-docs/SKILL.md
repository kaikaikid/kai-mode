---
name: grill-with-docs
status: active
approved_by: human:kaikaikid
approved: 2026-12-18
sources:
  - resource: "mattpocock/skills · skills/engineering/grill-with-docs（fork 基线 447ca70，改造版）"
    note: "上游记录与差异表见 references/source.md"
description: 手动触发的盘问加落文档：按决策树一对一盘问计划或设计，术语当场澄清，收口时逐条判 ADR 三门槛，命中直接起草 ADR 并同步 GLOSSARY。触发：grill-with-docs、盘问并写 ADR、边问边落文档。只在用户点名时进场。
version: 1.0.0
updated: 2026-12-18
disable-model-invocation: true
allowed-tools: Read Grep Glob Write Edit
compatibility: Host-agnostic；无 Skill 工具时正文自包含，可独立粘贴使用
metadata:
  alias: 盘问落文档
---

# Grill With Docs —— 盘问并随手落文档

> 手动入口件：盘问（`../grilling/SKILL.md`）与落盘判定（`../domain-modeling/SKILL.md`）的串联进场点。
> 判据正本不在本件：怎么问归 `../principles/SKILL.md` §拷问一次一问，ADR 三门槛归 `../../docs/governance/domains/documentation/rules/001-adr-three-gates.md`，格式归 `../domain-modeling/ADR-FORMAT.md`。仓内冲突以正本为准；无 Skill 工具的纯 GPT 场景直接执行本件内嵌摘要。

## 何时进场

- 用户点名 `grill-with-docs`，或明说「盘问完顺带写 ADR / 边问边落文档」。
- 本件 `disable-model-invocation: true`：不靠模型自判自动触发，点名才进场；开发流程不强制挂接，只在盘问收工时转入第三步。

## 第一步：盘问（内嵌摘要，正本见 principles）

1. 把题目画成决策树，标已定、待定、尚未解锁的分支；只取前沿上杠杆最高的一题。
2. 一次只问一个问题，逐个确认；每题给 2–4 个互斥选项、恰好一个推荐排首位并写一句理由，必留自由输入口；宿主无选项卡时退化为正文单问，不批量提问。
3. 能从文件、代码、工具查到的事实先自己查，只把真取舍留给用户；线以下且不可见的细节自决并记代决清单。
4. 收到答案重算前沿再问下一题；前沿清空才算收工。

## 第二步：术语与场景（内嵌摘要，正本见 domain-modeling）

- 用户用词与 `GLOSSARY.md` 冲突时当场点出「词表定义是 X，你这里像是 Y，哪一个？」；含糊词先给精确 canonical 词。
- 用具体场景压边界（谁在什么情况下做什么、边界在哪）；用户陈述与代码矛盾时当场指出并问以哪个为准。
- 术语一经定案当场写入 `GLOSSARY.md`（格式见 `../domain-modeling/GLOSSARY-FORMAT.md`），不攒到最后；术语表只装词义，不装实现细节与决策。

## 第三步：收口落盘（本件核心动作，不止提议）

收工复述决策清单给你确认后，逐条判三门槛（正本见 `001-adr-three-gates.md`，三条必须同时为真）：

1. **难逆转**：推翻它要改 ≥2 个文件，或动 ≥1 条门禁规则，或影响 ≥1 个安装件；
2. **无上下文会困惑**：半年后的读者只看代码文档，会问「当初为什么这么做」；
3. **真实权衡**：存在 ≥2 个被认真比较过的备选，且取舍理由可陈述。

- 三条全真 → **直接起草 ADR**，不再只「提议」：扫 `docs/adr/` 最大编号加一，文件名 `NNNN-slug.md`，带 `## Status`（新件先 `proposed`），正文 1–3 句说清背景、决定与为什么；备选与后果只在真有价值时加节。写完把全文给你看。
- 任一条为假 → 明说哪条不满足，本轮不写 ADR、不写「记录一下」；纯执行细节与临时方案进票面或对应域规则。
- 决策被后续推翻时写新 ADR，旧 ADR 在备选里交代并转 `retired`，不就地改结论。

## 收工

复述：已定决策清单、术语改动、ADR 三门槛逐条判定与落盘结果（或不写的原因）。用户确认前不动手施工。
