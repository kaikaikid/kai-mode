# playbook 升格候选 ＋ skill 可整合项审查（2026-12-19）

> 团长指示：先看有没有 playbook 值得升格高频使用，没有就定下，有再提出来；skill 看有没有值得整合的也出方案。本件是审查结论，尚未执行任何升格或整合。
> 升格判据：一个 playbook 值得升格为技能，当且仅当同时满足——① 团长或模型需要**不经 gold 路由、直接按名字触发**它；② 它有独立产物和验收口径，而不是只串别人的步骤；③ 触发词能做到唯一不撞车。不满足就是普通文档，留在 `skills/gold/playbooks/` 靠路由表和工作流按路径激活。
> 整合判据：两件技能触发词／产物高度重叠、或一件是另一件的一段步骤、合并后不丢判定逻辑，才整合；判定逻辑不同（只读 vs 写入、审查 vs 执行）不强行合。

## 一、playbook 升格审查（一本一本看）

首批 10 本 playbook 都还没建。本审查的对象是「这 10 本里有没有哪本应该直接做成技能，而不是先做成 playbook 文件」。结论：**没有需要首批就升格的**。

| playbook（拟建） | 升格吗 | 理由 |
|---|---|---|
| bug-fix | 不升格 | 本质是编排 diagnosing-bugs／tdd／code-review／final-review 的串联脚本（来源 warrior 假设树）；它自己不产终品，产物在叶件上。独立点名直达的需求由 gold 出口②＋叶件直接触发满足 |
| feature | 不升格 | 同上，串 staff→implement→tdd→code-review→final-review 的施工编排；无独立判定 |
| plan-first | 不升格 | 串 grilling／sharpen／staff／to-spec／to-tickets／wayfinder 的编排；它需要的判定（三级校准、拆票粒度）正本在 staff，不在剧本里 |
| write-adr | 不升格（已升格的就是它本身） | 这本剧本的第一步就是「按 `skills/grill-with-docs/SKILL.md` 跑完三步」；需要直达的那部分已经是登记技能 `grill-with-docs`，剧本只补前后衔接（立项与落盘登记），不必再造一件 |
| ship | 不升格 | 串 kai-mode-sync／upgrade-kai-mode／set-kai-mode 的发布编排；发布动作低频、红线多，手动经 gold 命中反而是对的，不宜让模型自动直达 |
| investigation | 不升格 | 串 research／why／how 的分工脚本；三件叶件本身都在自动发现档，可直达 |
| design | 不升格 | 串 producer 路由表与六件创作技能的编排（来源 druid）；创作类活的具体方法仍在叶件里，剧本只是分派表 |
| ops | 不升格 | 串 incident-response／runbook 的编排；两件叶件触发词已覆盖 |
| audit | 不升格 | 搬运 paladin 的 text-debt 四步＋prescription 格式；它是治理流程剧本，不需要技能名直达，harness-audit 与 priest 是叶件 |
| refactor | 不升格 | 串 codebase-design／improve-codebase-architecture／tdd 的编排，无独立产物 |

唯一已经升格的先例就是 `grill-with-docs`：它满足升格三条件（团长高频点名直达、自带三门槛判定与 ADR 起草产物、触发词唯一），所以它是技能不是 playbook。后续若某本 playbook 出现「团长每次都绕开 gold 直接喊它」的情况，那就是升格信号，届时单独立项、按入库规范七问走。

**定案：首批 10 本全部做普通 playbook 文档，不升格。**

## 二、skill 可整合项审查（在 60 件留本体里再筛）

审查范围是 v2 定案后留本体的 59 件现名 ＋ `writing-materials` 后继；应用层 12 件与已定清退 10 件、已定合并 6 件不再重开。结论分三类：

### A. 可以整合的（2 组，建议一并做）

| 组 | 件 | 整合方式 | 为什么能合 |
|---|---|---|---|
| A1 | `implement` ＋ `implement-spec` | 合并为一件两段（逐件施工／整份规格一把跑完），保留 implement-spec 的任务图 frontier 与合并拓扑为第二段 | 同属「按 spec 施工」一个动作域，只是批量形态不同；fleet 已按名点 implement-spec，合并后 fleet 指针改指新件＋段名。注：独立审查曾反对简单并入 implement，理由是 implement-spec 的并发拓扑正文 implement 里没有——所以是「合为一件两段、今保留拓扑原文」，不是二选一删字面 |
| A2 | `to-spec` ＋ `writing-plans` | 合并为一件两段（讨论收敛成 spec → 写成分步计划），保留两段各自产物格式 | 前后两环同一条规划链，触发词高度重叠（都是「把想法写成可执行文档」），单开两件的区分只剩产物名；合并后产物名不变为两段输出 |

预计收益：本体 60 → 58（A1 减 1、A2 减 1）。不急于本轮执行时强求，可与 R3 合并批同走。

### B. 看着像、整合了会伤的（不建议合，审查结论）

| 件对 | 为什么不合 |
|---|---|
| `priest` ＋ `paladin`（paladin 已定退役） | paladin 只读（`Read Grep`）只出候选，priest 带 Edit／脚本实际动手，是审查过的「三者不许合体」；Q1 后 paladin 壳退役，它的叶件实质（text-debt 四步＋prescription）迁进 audit playbook，不跟 priest 合并 |
| `why` ＋ `how` | how 只读导航、不提改法清单；why 产八段＋约束集、是能动手的分析；产物和边界互斥，审查已否决合并。这也是 investigation.md 里两个步骤分别调两件的原因 |
| `pk` ＋ `fleet` | pk 是只读多对象对比器，fleet 是 run／claim／门禁的执行内核，零重叠，审查已否决 |
| `codebase-design` ＋ `domain-modeling` | 前者带两个独立产物（DESIGN-IT-TWICE 等），是架构词汇正本；后者是领域术语与 ADR 格式。合了语言会混家 |
| `claude-handoff` ＋ `handoff` | claude-handoff 存 OS 临时目录并起后台 agent，正是 handoff 本仓差异要改掉的形态；合并会把被否形态带回来 |
| `grilling` ＋ `grill-with-docs` | 前者只负责盘问到前沿清空，后者多了收口判定与落盘；合了会让普通盘问被迫走落盘流程 |

### C. 已定合并的 6 件外，无其他整合项

`writing-beats`／`writing-fragments`／`writing-shape` 合一为 `writing-materials` 已定（含 Grounding 段去重前置）；`in-your-own-words` 并 gold、`wait-what` 并 principles（须补重讲段）、`alt-text` 并 accessibility-audit（须补段并改 5 处指针）均已在定案内。除此之外的留件逐件核过，触发词与产物不重叠，不建议再合。

## 三、对数目的影响

- playbook 升格：0 件新增（首批 10 本全留文档形态；`grill-with-docs` 已在 60 内）。
- skill 整合（若采纳 A 组两组）：本体 60 → 58。
- 应用层 12 件、清退 10 件、已定合并 6 件不变。

## 四、待团长拍

1. A1（implement 两段合一）、A2（to-spec＋writing-plans 两段合一）做不做；不做就维持 60 件。
2. 若做，是否与 R3 已定合并批同走，还是后置到下一轮。
