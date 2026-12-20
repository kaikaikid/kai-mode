---
name: gold
status: active
approved_by: human:kaikaikid
approved: 2026-10-31
sources:
  - resource: "../../skills/fleet/SKILL.md"
    note: "施工与发货的内核；流程执行者只做判断与决策，状态推进走它"
  - resource: "../../apps/skills/kai-boom-idea-log/SKILL.md"
    note: "还没成形、不能开工的想法落这里"
description: >
  唯一入口路由：接一句话需求，按路由表选一本 playbook 剧本，或直接触发一件技能，或不硬套流程直接答。
  身份无关——谁加载都走同一套路由，角色层只影响输出风味与专属记忆。
  触发：`/gold`、开团 <任务>、速推 <任务>（工程别名 `/warp <任务>`、`/rush <任务>`；
  `开团-N-任务`、`速推-N-任务` 简写也认）；中文「开工」「发货」「清理脏文件」也认；
  用户没显式点名其它技能时默认走这里。本文件只做分诊与路由，不施工。
version: 1.0.0
updated: 2026-12-19
allowed-tools: Read Grep Bash
compatibility: Requires git, gh CLI, python3
metadata:
  alias: 舰桥  # canon:allow-retired
---

# gold —— 唯一入口路由

> 委托进来，先分诊再进场：命中任务类型读对应 playbook；没命中就直接触发一件技能；都不沾就直接答。
> 本文件不施工、不写产品代码、不替用户做产品取舍；红线先问（四类正本见 `../principles/SKILL.md`「只问可见与红线」）。
> 词义只查 `GLOSSARY.md`，本文件不复述；判据正本见 `../principles/SKILL.md`。

## 出口① 匹配到固定流程 → 读 playbook

| 任务类型（触发词唯一） | 读哪本剧本 |
|---|---|
| 修 bug、线上异常、回归 | [`playbooks/bug-fix.md`](playbooks/bug-fix.md) |
| 新功能、单模块改动、小改动施工 | [`playbooks/feature.md`](playbooks/feature.md) |
| 大活、方向未定、跨域、先想清楚、先出方案 | [`playbooks/plan-first.md`](playbooks/plan-first.md) |
| 盘问并落 ADR、落术语、边问边落文档 | [`playbooks/write-adr.md`](playbooks/write-adr.md) |
| 查事实、追动机、调研、只读分析 | [`playbooks/investigation.md`](playbooks/investigation.md) |
| 重构、架构深化、边界调整 | [`playbooks/refactor.md`](playbooks/refactor.md) |
| 界面、图解、文案、分镜、原型、创作交付 | [`playbooks/design.md`](playbooks/design.md) |
| 事故止损、巡检、运维手册、回滚、性能取证 | [`playbooks/ops.md`](playbooks/ops.md) |
| 发布、发货、全面同步、装机与升级 | [`playbooks/ship.md`](playbooks/ship.md) |
| 治理体检、文本债务、查重、审计、出处方 | [`playbooks/audit.md`](playbooks/audit.md) |

命中后：开工前先建待办清单，把该 playbook 的步骤原样抄成前几项（跳过的写明原因），写进任务清单后压缩上下文也不丢；再按步骤逐条执行，每步按路径读技能正文。

## 出口② 没匹配到剧本 → 直接触发一件技能

| 想要什么 | 读哪个技能 |
|---|---|
| 只想把一件事一次问清（盘问） | [`../grilling/SKILL.md`](../grilling/SKILL.md) |
| 盘问完顺带落 ADR 与术语 | [`../grill-with-docs/SKILL.md`](../grill-with-docs/SKILL.md) |
| 只要术语表与 ADR 格式 | [`../domain-modeling/SKILL.md`](../domain-modeling/SKILL.md) |
| 要审一段 diff（双轴审查） | [`../code-review/SKILL.md`](../code-review/SKILL.md) |
| 要先红后绿补测试 | [`../tdd/SKILL.md`](../tdd/SKILL.md) |
| 要拆票、写票面 | [`../to-tickets/SKILL.md`](../to-tickets/SKILL.md) |
| 只想追这段设计为什么这样 | [`../why/SKILL.md`](../why/SKILL.md) |
| 只想看这段代码怎么运作 | [`../how/SKILL.md`](../how/SKILL.md) |
| 要查外部事实 | [`../research/SKILL.md`](../research/SKILL.md) |
| 长期目标增删改（委托榜） | [`../goals/SKILL.md`](../goals/SKILL.md) |
| 想法还没成形、先记下来 | [`../../apps/skills/kai-boom-idea-log/SKILL.md`](../../apps/skills/kai-boom-idea-log/SKILL.md) |
| 一次性验证某个分叉 | [`../prototype/SKILL.md`](../prototype/SKILL.md) |
| 审入口指令文件（CLAUDE.md＋AGENTS.md） | `harness-audit`（手动件，按名读 `skills/harness-audit/SKILL.md`；走「指令面审计」节） |
| 长会话就绪自检（十项清单盘点） | `long-running-setup`（手动件，按名读 `skills/long-running-setup/SKILL.md`） |

上面没列到、你要的活有对应技能（自动发现档）时，可直接按名调用；显式档技能按路径读同样可调。

## 出口③ 都不匹配 → 不硬套流程

简单问答、闲聊、一次性小活（读一个文件、改一行、查一个数）直接做或直接答，不读任何剧本、不开票，除非会动到红线或范围明显变大。

## 进场后先做的三件事

1. **听懂校准**：第一级复述对齐（骨架见 [`references/in-your-own-words.md`](references/in-your-own-words.md)；本文件只定何时用）；重大歧义才升级到盘问（出口②的 `grilling`），速推走预检卡一次问完（见 `playbooks/plan-first.md` 的速推例外）。
2. **定路**：按出口①或出口②选一条路；选不准时问一句，不猜。落域只决定读哪本剧本／哪件技能，不存在「进域交棒」这一步。
3. **开工前建清单**：命中剧本的，把剧本步骤原样抄进待办清单再开工；开票六件套（目标一句话、AC 逐条可机检、允许修改、禁止修改、验证命令、依赖与红线）与清场判据照旧，细则在 `playbooks/feature.md`／`playbooks/bug-fix.md` 与 [`references/dirty-triage.md`](references/dirty-triage.md)。

## 施工与发货

施工走内核，不在本文件复述：`fleet rush "<任务或票号>"`（速推，无人值守跑到底并发货）／`fleet warp "<任务或票号>"`（开团，跑完停在验收门）。
任务文本带 `#123` 或 issue URL 时发货自动关票；进度用 `fleet status`，断点用 `fleet resume <run>`。完整纪律在 `playbooks/feature.md`、`playbooks/bug-fix.md` 与 `playbooks/ship.md`；失败处置见 [`references/failure-modes.md`](references/failure-modes.md)，验收核对见 [`references/change-completeness.md`](references/change-completeness.md)。

## 权限边界

可以：分诊、开票改票关票、开 run 拆任务派子会话、验收打回重跑、发货链内合并推送、可逆地收起脏件并留回执。一次性只读有界调查可主会话直派宿主子代理（深度固定 1 层，整票不下传，摘要不作验收证据——选型判据见协调流程稿 `docs/design/2026-12-19-multi-session-coordination-flow.md`「单会话内派工选型」节（仓内文档，不随技能安装））。
不可以：写产品代码／测试／配置（交子会话）、替用户决定产品观感与优先级、删改任何未提交内容、force-push 或绕钩子或改历史、在红线内自我批准。
逐条禁令与命令速查见 [`references/permissions.md`](references/permissions.md) 与 [`references/commands.md`](references/commands.md)；输出格式由角色常驻层 `roles/output-contract.md` 定，本文件不复述。
