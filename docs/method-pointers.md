# 方法收编清单 —— 收编件以本仓为权威，未收编件按名调用

> 裁决（2026-11-04 立，2026-12-05 按 ADR-0050 重写，2026-12-17 按 ADR-0068 改口径，2026-12-18 按 ADR-0074 增补）：四档 37 项＋not_adopted 中 handoff 1 项＝38 项中，35 项收编为本仓自有件，`teach` 与 `grill-me` 不引入（`grill-me` 纯转发壳，2026-12-17 团长裁定不要）；`grill-with-docs` 于 2026-12-18 按 ADR-0074 改造收编为手动入口件（其上游档位 engineering 已补进 `method-upstream.json` categories 快照），收编总数 36。收编件以本仓为唯一权威位置，上游只作来源记录；doctor 的 `fork-drift` 项对账。
> 本表既是收编件清单，也是「本仓追加约束」的登记处：改过正文的件逐条写约束，未改过的写明与上游一致。
> 收编件的施工状态（正文落盘、中央库撤件、四处登记）由 ADR-0068 跟踪（`grill-with-docs` 由 ADR-0074 跟踪）；2026-12-17 起 35 件已全部落盘施工完成（首批 3 件 + 第二批 32 件），加 ADR-0074 的 `grill-with-docs` 共 36 件，各件状态以 `manifests/method-upstream.json` 的 `landed` 为准。

## 一、使用口径（四条）

1. **收编优先，按名调用为辅**：ADR-0068 清单里的件以 `skills/<名字>/SKILL.md` 为唯一正文；清单外的通用方法才按名从中央库取。收编件不得再从中央库同名上游条目取正文；ADR-0073 起中央库同名条目只许是本仓版投影。
2. **本表只写判断，不写步骤**：表里的追加约束不是上游方法摘要；想知道基础做法，读本仓正文或其 `skills/<名字>/references/source.md` 指向的上游基线。
3. **两档维护**：未改过与改过两档的判据与动作，正本在 `docs/governance/charter.md` §7.4 与 ADR-0068 D2，本表不复述。
5. **票务/派工适配（#111）**：收编件正文不再指向跑上游 setup，改为本仓初始化 （`skills/set-kai-mode/SKILL.md` 写入目标仓 `docs/agents/issue-tracker.md` 与 `docs/agents/triage-labels.md`）与本仓派工（`skills/fleet/SKILL.md`／`skills/cast-route/SKILL.md`）；各件正文只留一句指针，口径以本条为准。
4. **fork 即脱钩**：收编件用 `fork-skills fork` 走流程；Magpie 中央库同名上游条目必须撤除，版本由本仓自管（`registry.json`、`manifests/capability-registry.json`、`docs/governance/registry/skills.json`）。撤除后中央库只注册本仓版，由 `magpie-sync` 按 `install:auto` 同步（ADR-0073，2026-12-18）。

## 二、收编件清单（35 项，含追加约束）

下方两节保留为历史清单：它记录 ADR-0068 前的上游档位与本仓追加约束，不再表示这些件仍从中央库调用。正文落盘状态以 `skills/` 目录和 `manifests/method-upstream.json` 的 `forked` 为准。

### 工程档（engineering 21，原上游档案）

| 想干什么 | 收编件（原上游名） | 本仓追加约束 |
|---|---|---|
| 不知道该用哪个方法 | `ask-matt` | 已收编为本仓自有件（ADR-0068 首批，2026-12-17；上游记录见 `skills/ask-matt/references/source.md`）；先查本表；本表无解再让它路由，路由结果不许覆盖本表已定的口径 |
| 审查 diff | `code-review` | 已收编为本仓自有件（ADR-0068 首批，2026-12-17；上游记录见 `skills/code-review/references/source.md`）；本仓追加约束不变：双轴只作输出层，Standards 与 Spec 分开报，执行统一走 open-code-review 的 MCP 服务（工具名以宿主实际暴露的为准），不再手工起两轴子代理，也不直接调 `ocr` 命令行；不代替机器门，不越出票面 AC |
| 想清楚模块边界 | `codebase-design` | 深模块词汇只用于讨论；仓内分层口径以 GLOSSARY 为准，不另造契约 |
| 连续失败、原因不明 | `diagnosing-bugs` | 先造红得起来的反馈环；常规施工不走它 |
| 术语 / ADR / GLOSSARY | `domain-modeling` | 只记本仓已裁定的词；不替项目做业务决策 |
| 有文档在手要盘问计划 | `grilling` | 本仓自有件（fork 自上游 productivity/grilling），行为判据正本在 `skills/principles/SKILL.md` §拷问一次一问；落 ADR 与术语两件走 `domain-modeling` |
| 盘问并顺带落文档 | `grill-with-docs` | 本仓改造件（ADR-0074，2026-12-18；上游记录见 `skills/grill-with-docs/references/source.md`）；只在用户点名时进场；收口逐条判 ADR 三门槛（正本 `docs/governance/domains/documentation/rules/001-adr-three-gates.md`），命中直接起草 ADR，不止提议；纯 GPT 无 Skill 工具时正文自包含 |
| 有 spec 要落码 | `implement` | 已收编为本仓自有件（ADR-0068 首批，2026-12-17；上游记录见 `skills/implement/references/source.md`）；验收以 spec 的 AC 为界；改门禁或角色正本另走 ADR |
| 已有 spec 和票、一把跑完 | `implement-spec` | 与 run 制的分工见 `skills/fleet/SKILL.md` 方法表，本表不复述 |
| 想找架构该深化的地方 | `improve-codebase-architecture` | 只出深化候选清单，不动手；排期归对应角色 |
| 写 PR 正文 | `pr` | 正文按本仓提交口径（门禁读数＋变更面），不贴内部绝对路径 |
| 先做一次性验证 | `prototype` | 原型不进正本、不进 registry；验完即弃 |
| 查外部事实 / 技术判断 | `research` | 只认一手来源；结论落 `handoff/30-research` |
| 一轮活干完复盘 | `retro` | 复盘落 `handoff/40-review`；可执行的改法必须落成票，不口头散场 |
| 给新宿主接通票源 / 分诊 / 领域文档 | `setup-matt-pocock-skills` | 宿主落点走 adapters；已成型的适配层不重跑这套初始化 |
| 写代码、先红后绿 | `tdd` | 测试只落在**预先确认的接缝**；非代码 / 纯配置 / 纯文案票不硬写测试 |
| 把讨论收敛成 spec | `to-spec` | spec 落 `handoff/20-plan`；开票归对应角色 |
| 拆票 | `to-tickets` | 只出草案，开票归对应角色 |
| 外部 issue / PR 要过筛 | `triage` | 分诊结论落 `handoff/40-review`；红线项直报团长，不自行处置 |
| 一块活大过一个会话 | `wayfinder` | 决策票挂本仓 board；地图正文不抄进仓 |
| 只有人能干的步骤（凭证 / CI / 三方面板） | `wizard` | 只生成一次性向导；不得写入任何凭据明文 |
| spec 或任务书已定，要落成分步实施计划 | `writing-plans` | 计划先落票再进施工（`gold` §2）；不替代 `to-tickets` 的拆票草案，也不替票面 AC 做取舍 |

### 效率档（productivity 8，原上游档案）

| 想干什么 | 收编件（原上游名） | 本仓追加约束 |
|---|---|---|
| 计划 / 设计要被打穿 | `grill-me`（上游） | 本仓不引入（团长 2026-12-17 裁定：正文仅一句转发 `grilling`，纯转发壳）；盘问判据在 `skills/principles/SKILL.md` §拷问一次一问，正文走本仓自有件 `grilling` |
| 想压力测试自己的思路 | `grilling`（本仓自有件） | 盘问走第五节自有件 `grilling`；「怎么问」的判据住 `skills/principles/SKILL.md` §拷问一次一问，本表不复述；不连用两轮盘问（`gold` §1 三级校准·第二级） |
| 会话要交给下一个 agent | 本仓交接件 | 现在指本仓自有件 `skills/handoff`（见第五节）：交接件落**任务所在仓**的 `handoff/`，不在框架仓另存第二份；槽位与命名走该技能 |
| 确认「我听到的是不是你要的」 | `in-your-own-words` | 复述 2–3 行：目标＋实际问题／预期结果／我看到的理解偏差；默认开，简单任务过了第一级直接进 §2 不访谈（`gold` §1 三级校准·第一级） |
| 讲个新技能 / 新概念 | `teach` | 本仓不引入（见第五节缺件登记）；要学写技能的用 `writing-for-agents` |
| 有个决定自己答不了 | `to-questionnaire` | 问卷落 `handoff/50-comms`；问卷不代替裁决 |
| 上一条没落地，要重讲 | `wait-what` | 重讲只换说法，不改事实与数字 |
| 写 SKILL / AGENTS 文档 | `writing-for-agents` | 不替代 `docs/skill-layout.md` 的八字段契约 |

## 三、只登记名字：in-progress（7 项，已收编）

上游标注为在制；已按 ADR-0068 在第二批（2026-12-17）收编，上游记录见 `skills/<名字>/references/source.md`。

| 名字 | 上游自述的用途 |
|---|---|
| `chief-of-staff` | 单会话内协调子代理追一个长期目标 |
| `claude-handoff` | 把当前会话交给新的后台 agent 立即接手 |
| `loop-me` | 盘问要建的流程，直到规格清楚 |
| `setup-ts-deep-modules` | 给 TypeScript 接依赖巡航守深模块 |
| `writing-beats` | 把原始素材编排成节拍 |
| `writing-fragments` | 从原始碎料里挖可用片段 |
| `writing-shape` | 把原始素材塑成成稿 |

## 四、只登记名字：misc（4 项，已收编）

多为单一宿主或单一技术栈的接线件；已按 ADR-0068 在第二批（2026-12-17）收编，上游记录见 `skills/<名字>/references/source.md`。

| 名字 | 上游自述的用途 |
|---|---|
| `git-guardrails-claude-code` | 拦危险 git 命令 |
| `migrate-to-shoehorn` | 把 `as` 断言迁到 shoehorn |
| `scaffold-exercises` | 生成练习结构 |
| `setup-pre-commit` | 接 lint-staged 的提交钩子 |

## 五、本仓自有件（不引上游，逐条给理由）

这些技能是本仓原创或按本仓剧本重写，**上游没有对应件**，因此不适用「按名用原版」。
标记 ⚠ 者为退役件，仅留历史验证用例，不得作为现行入口。

### core（55）

| 件 | 为什么不引上游 |
|---|---|
| `elite-team-intake` | 精英团接单与越权转接是本仓的职权模型，上游无同类 |
| `gold` | 协调调度的默认入口，绑本仓金币口径与角色分工 |
| `kai-mode-sync` | 本仓专属的全面同步流程（门禁→装库→投影） |
| `role-entry` ⚠ | 角色按需加载入口，已退役；角色改由正本与 projection 提供 |
| `how` | 只读代码导航，按本仓目录与判据形态重写，非上游正文拷贝 |
| `why` | 只读溯源，同上 |
| `sharpen` | 开工前锐化，同上 |
| `harness-audit` | 语义审计，量的是本仓门禁与剧本一致性 |
| `handoff` | 上游 `handoff` 已 fork 为本仓自有件，沿用原名不加前缀；交接件的槽位 / 命名 / frontmatter 契约与「存任务所在仓」规范本仓独有 |
| `grilling` | 上游 `grilling` 已 fork 为本仓自有件，沿用原名不加前缀；盘问方法微调为宿主默认选项卡口径，行为判据指 `principles`；Magpie 同名上游条目已撤，版本由本仓自管 |
| `grill-with-docs` | 上游 `mattpocock/skills` skills/engineering/grill-with-docs 已收编（ADR-0074，2026-12-18），沿用原名；上游正文仅一句转发，本仓改为自包含手动入口件（点名进场、收口三门槛判定后直接起草），判据正本不变；上游记录见 `skills/grill-with-docs/references/source.md` |
| `diagram-design` | 上游 `cathrynlavery/diagram-design` 已收编为本仓自有件，沿用原名；渲染/风格/几何校验归它，证据层归 `live-diagram-evidence`；令牌角色沿用上游 11 个、值由仓根 `DESIGN.md` 与 `.diagram-design` profile 绑定；上游判定与差异见 `skills/diagram-design/references/source.md` |
| `ask-matt` | 上游 `mattpocock/skills` engineering/ask-matt 已收编（ADR-0068 首批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/ask-matt/references/source.md` |
| `code-review` | 上游 `mattpocock/skills` engineering/code-review 已收编（ADR-0068 首批，2026-12-17），沿用原名；双轴输出与 open-code-review 执行面分工是本仓追加约束，见上表口径行；上游记录见 `skills/code-review/references/source.md` |
| `implement` | 上游 `mattpocock/skills` engineering/implement 已收编（ADR-0068 首批，2026-12-17），沿用原名；验收以 spec 的 AC 为界是本仓追加约束，见上表口径行；上游记录见 `skills/implement/references/source.md` |
| `codebase-design` | 上游 `mattpocock/skills` skills/engineering/codebase-design 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/codebase-design/references/source.md` |
| `diagnosing-bugs` | 上游 `mattpocock/skills` skills/engineering/diagnosing-bugs 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/diagnosing-bugs/references/source.md` |
| `domain-modeling` | 上游 `mattpocock/skills` skills/engineering/domain-modeling 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/domain-modeling/references/source.md` |
| `implement-spec` | 上游 `mattpocock/skills` skills/engineering/implement-spec 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/implement-spec/references/source.md` |
| `improve-codebase-architecture` | 上游 `mattpocock/skills` skills/engineering/improve-codebase-architecture 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/improve-codebase-architecture/references/source.md` |
| `pr` | 上游 `mattpocock/skills` skills/engineering/pr 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/pr/references/source.md` |
| `prototype` | 上游 `mattpocock/skills` skills/engineering/prototype 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/prototype/references/source.md` |
| `research` | 上游 `mattpocock/skills` skills/engineering/research 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/research/references/source.md` |
| `retro` | 上游 `mattpocock/skills` skills/engineering/retro 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/retro/references/source.md` |
| `setup-matt-pocock-skills` | 上游 `mattpocock/skills` skills/engineering/setup-matt-pocock-skills 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/setup-matt-pocock-skills/references/source.md` |
| `tdd` | 上游 `mattpocock/skills` skills/engineering/tdd 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/tdd/references/source.md` |
| `to-spec` | 上游 `mattpocock/skills` skills/engineering/to-spec 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/to-spec/references/source.md` |
| `to-tickets` | 上游 `mattpocock/skills` skills/engineering/to-tickets 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/to-tickets/references/source.md` |
| `triage` | 上游 `mattpocock/skills` skills/engineering/triage 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/triage/references/source.md` |
| `wayfinder` | 上游 `mattpocock/skills` skills/engineering/wayfinder 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/wayfinder/references/source.md` |
| `wizard` | 上游 `mattpocock/skills` skills/engineering/wizard 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/wizard/references/source.md` |
| `writing-plans` | 上游 `obra/superpowers` skills/writing-plans 已收编（ADR-0068 第二批，2026-12-17），实际来源非 mattpocock 套件，见上游记录；本仓追加约束见上表口径行；上游记录见 `skills/writing-plans/references/source.md` |
| `in-your-own-words` | 上游 `cursor/plugins` pstack/skills/in-your-own-words 已收编（ADR-0068 第二批，2026-12-17），实际来源为 cursor pstack，见上游记录；本仓追加约束见上表口径行；上游记录见 `skills/in-your-own-words/references/source.md` |
| `to-questionnaire` | 上游 `mattpocock/skills` skills/productivity/to-questionnaire 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/to-questionnaire/references/source.md` |
| `wait-what` | 上游 `mattpocock/skills` skills/productivity/wait-what 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/wait-what/references/source.md` |
| `writing-for-agents` | 上游 `mattpocock/skills` skills/productivity/writing-for-agents 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/writing-for-agents/references/source.md` |
| `chief-of-staff` | 上游 `mattpocock/skills` skills/in-progress/chief-of-staff 已收编（ADR-0068 第二批，2026-12-17），上游已改名 `ea`，本仓保留原名取改名前基线；本仓追加约束见上表口径行；上游记录见 `skills/chief-of-staff/references/source.md` |
| `claude-handoff` | 上游 `mattpocock/skills` skills/in-progress/claude-handoff 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/claude-handoff/references/source.md` |
| `loop-me` | 上游 `mattpocock/skills` skills/in-progress/loop-me 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/loop-me/references/source.md` |
| `setup-ts-deep-modules` | 上游 `mattpocock/skills` skills/in-progress/setup-ts-deep-modules 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/setup-ts-deep-modules/references/source.md` |
| `writing-beats` | 上游 `mattpocock/skills` skills/in-progress/writing-beats 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/writing-beats/references/source.md` |
| `writing-fragments` | 上游 `mattpocock/skills` skills/in-progress/writing-fragments 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/writing-fragments/references/source.md` |
| `writing-shape` | 上游 `mattpocock/skills` skills/in-progress/writing-shape 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/writing-shape/references/source.md` |
| `git-guardrails-claude-code` | 上游 `mattpocock/skills` skills/misc/git-guardrails-claude-code 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/git-guardrails-claude-code/references/source.md` |
| `migrate-to-shoehorn` | 上游 `mattpocock/skills` skills/misc/migrate-to-shoehorn 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/migrate-to-shoehorn/references/source.md` |
| `scaffold-exercises` | 上游 `mattpocock/skills` skills/misc/scaffold-exercises 已收编（ADR-0068 第二批，2026-12-17），沿用原名；本仓追加约束见上表口径行；上游记录见 `skills/scaffold-exercises/references/source.md` |
| `setup-pre-commit` | 上游 `mattpocock/skills` skills/misc/setup-pre-commit 已收编（ADR-0068 第二批，2026-12-17），上游已移除本件，本仓取移除前基线收编；本仓追加约束见上表口径行；上游记录见 `skills/setup-pre-commit/references/source.md` |
| `kai-persona-deep` | 深度人设，绑本仓角色与指令分层 |
| `principles` | 沟通与决策原则，是本仓的行为口径 |
| `set-kai-mode` | 初始化与装机入口（含 magpie-sync 正本） |
| `staff` | 参谋部编排，绑本仓角色席次 |
| `upgrade-kai-mode` | 本仓升级流程 |
| `BOOK` | 私人记录与卡片回话格式，绑 KCard 输出 |
| `dream` | 后台记忆整理，绑统一记忆 API 与追加式写入 |
| `card-output` | 卡片渲染契约，宿主 UI 层独有 |
| `project-lead-capability` ⚠ | 队长能力已合并进 `gold` 与 `fleet`，仅留验证用例 |

### studio / engine / ops / dna / intake / board（21）

| 件 | 为什么不引上游 |
|---|---|
| `accessibility-audit` | 无障碍审计按本仓交付面定义 |
| `alt-text` | 替代文本产出绑本仓文案与素材口径 |
| `astryx-ui` | 本仓前端栈（React 19+）约定，上游无对应 |
| `design-critique` | 设计评审的席位与打分口径是本仓的 |
| `design-handoff` | 交付规格格式绑本仓 studio 链路 |
| `director` | 分镜成片编排，绑本仓调用关系 |
| `final-review` | 交付终审，绑本仓验收四件 |
| `lead-artist` | 视觉成稿流水，本仓独有 |
| `lead-writer` | 剧本文案流水，本仓独有 |
| `marketing` | 物料投放口径，本仓独有 |
| `producer` | 立项排期，绑本仓流程 |
| `prototype-demo` | 可点原型的交付形态，与上游 `prototype`（一次性验证）不是一件事 |
| `security-review-desk` | 本仓安全审查席；上游无对应件（原表误指针 `security-review` 已改指此处） |
| `fleet` | 执行内核与并发上限，上游无对应 |
| `pk` | 通用对比分析（`/pk`、`/对比`），本仓原创 |
| `incident-response` | 事故处置流程，绑本仓上报链 |
| `runbook` | 运维手册形态，本仓独有 |
| `dna-flywheel` | 数据工程入口（validate / evaluate / reflux），本仓独有 |
| `kai-boom-idea-log` | 想法收件口，只贴简述，本仓独有 |
| `board` | 看板三件套（库＋配置＋产物），本仓独有 |
| `keep-fit`（已退役，并入 `skills/paladin/references/text-debt.md`） | 散文治理体检（清点／分三箱／对账门禁／收口留指针）四步编排为本仓独有；判据词表按名调用上游件，正文不复制 |

## 六、缺件三格登记

宿主或中央库找不到对应原版时，按三格如实登记：**缺什么 / 用哪个替代 / 何时补**。
不假装已具备，也不把正文抄回本仓。

| 缺什么 | 用哪个替代 | 何时补 |
|---|---|---|
| `security-review`（原表指针） | 上游与中央库都没有此名；改指本仓 `security-review-desk`（自有，无上游对应件） | 上游若新增同名件，按 ADR-0068 判断是否收编并更新本条 |
| `teach`（上游有、本仓决定不引入） | 讲解类需求走本仓 `how` / `why` / `sharpen`；写技能走 `writing-for-agents` | 不再补；ADR-0068 已裁决维持不引入 |
| `grill-me`（上游有、本仓决定不引入） | 盘问判据在 `skills/principles/SKILL.md` §拷问一次一问，正文走本仓自有件 `skills/grilling`；盘问并落文档走手动件 `skills/grill-with-docs` | 不再补；纯转发壳，2026-12-17 团长裁定不要（`grill-with-docs` 已于 2026-12-18 按 ADR-0074 改造收编，不再作此先例） |

## 七、入口双轨（2026-12-05 已收口）

宿主根技能目录（`~/.claude/skills`）与中央库并存，按名从中央库解析：宿主根只放指向
`<magpie>/data/library/skills` 的符号链接，**不再落实体拷贝**。新装技能一律中央库 + 软链；
若再次出现实体件，按本节口径改回软链。

收口前实测（2026-12-05）：共 159 项＝符号链接 152（全部指向 `<magpie>/data/library/skills`）、
实体目录 7、断链 0。7 个实体件的分布如下：

| 实体件 | 宿主侧 | 中央库侧 | 性质 |
|---|---|---|---|
| `Hindsight-605f9c2b` / `Kai-mode-8e9929e1` / `Kai-mode-Skill` / `skill-a5cc88f6` / `skill-c72d4ba1` / `skill-f43ed270` | 各 1 份 `SKILL.md`，比库侧多一行 `build-skills-zh.py` 生成注释 | 各 1 份 `SKILL.md`；`library.json` 里只有 `name`，无 `source` / `hash` / `agents` | 早期一次性任务技能，无正本来源的空壳登记 |
| `_disabled-2026-11-26-final` | 壳目录，唯一子项 `ask-matt` 是指向库的软链 | 9 文件（`ask-matt` 实名件 + 书记官等） | 禁用改名壳；`ask-matt` 在宿主根已另有软链指向库 |

收口动作（2026-12-05 用户拍板「按推荐」）：6 个一次性任务技能的宿主实体件改为指向库的软链
（能力保留、调用路径不变）；`_disabled-2026-11-26-final` 禁用改名壳删除——其唯一子项 `ask-matt`
是指向库的软链，宿主根已另有同名软链、正文在库，删壳不丢内容。
收口后实测：共 158 项＝符号链接 158、实体目录 0、断链 0。

形态由 doctor 第 48 项 `host-root-links` 守着：实体项或断链出现即红，不靠人记得回来检查。
判据只卡形态不卡数量——技能增减是正常变化，某一项从软链变回实体才是事故。

## 八、旧机制已退役

- `docs/skill-sources/sources.json` 的 `adopted` / `deltas` / `next_diff_due` 已退役，仅作历史索引；
  `scripts/source-check.py` 不再进 doctor 门。
- ADR-0026（fork 通用方法）与 ADR-0050（零副本指针式接入）已被 ADR-0068 取代，保留原文作历史记录。

## 九、为什么

零副本指针式接入打包不完整、离线不可用、版本不由本仓钉住；全量收编把版本和离线可用性收回本仓。
代价是维护面扩大，用两档维护与 `fork-drift` 对账控制漂移，不靠人记。

## 十、中央库其它上游件（非 matt 套件）

这些件同样住在宿主中央库（`<magpie>/data/library/skills`），同样按名调用、不复制正文；
只是不属 matt 套件，故不进 `manifests/method-upstream.json` 的四分类，也不参与 doctor 的覆盖对账。
本仓只写「接到哪一步、补哪条约束」，步骤看原版。

| 想干什么 | 按名用哪个上游原版 | 本仓要补的一句约束 |
|---|---|---|
| 一句话想法要变成能独立跑完的任务书 | `leader` | 只做「调研基线 → 最多 5 问 → 任务书」；任务书六节与「我替领导拍的板」由 `gold` §1.6 定，暗卷留会话侧不进任务书 |
| 发货之后把知识对齐、不留脏摊子 | `neat-freak` | 收尾门五条判据见 `gold` §6.5；先报告不动手，发现问题先报团长 |
| 要另一个模型独立出方案／看方案／审改动 | `agent-cast`（本体） | 本体留库；本仓只在 `cast-route` 里放形状（成员映射、场景卡、薄封装），不把上游正文抄进仓 |

「已在别处承接」的两项不再单挂指针：土豆姐的 Text Debt 骨架由
`skills/paladin/references/text-debt.md` 承接；`ask-matt` 处于
`_disabled-2026-11-26-final` 禁用壳内，本仓只作主表登记，不启用、不引作入口。

