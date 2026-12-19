# 技能分类方案 v2（经独立核查修订，待团长审查）

> 2026-12-19。v1 由两路独立子代理核查：事实与计数核查、逐件判断审查。本稿采纳核查结论，替代 v1（`docs/design/2026-12-18-skill-classification-proposal.md`）。本轮只出方案，未执行任何摘除、合并或移动。
>
> **v2.1 修订（2026-12-19，团长追问后）**：① 推荐档改为**留四域壳、新增术士**，五域五入口，本体 65 件（收壳 61 件作备选）；② 退指针 5 件经查无人在用，改为**直接清退**；③ 新增 §七 大白话说明（域与壳、入库原则、应用层、为什么要限量、pstack 对照）。

## 一、v1 被核查改了什么

### 事实与计数（已改）

| # | v1 写法 | 实际 | 本稿处理 |
|---|---|---|---|
| 1 | 合并 13 件「净减 11」 | 13 件吸收换回 1 件后继，净减 12；且 13 件里有 6 件经审查不该合并 | 合并收窄为 6 件吸收，净减 5 |
| 2 | 交接件写「doctor 绿 71、plugin-check 0 红」 | 2026-12-19 当前读数：doctor 72｜绿 69｜红 1｜跳过 2；plugin-check 7 插件／87 技能／1 红，`engine` 内容摘要漂移（来源 `engine/memory/hindsight/memory_console.py` 12-19 01:51 被别的会话改动，插件锁 12-18 21:27 生成） | 读数改标时点，红项单独列出，不替别的会话 bump 锁 |
| 3 | 合并交接件说「隔壁交接件把 grill-with-docs 列为自动发现」 | 写「自动发现」的是细化稿 `handoff/20-plan/2026-12/2026-12-18-skill-domain-routing-spec.md`，且 12-18 已修 | 该条撤销 |
| 4 | 合并交接件说两组分工计划件路径失效 | 文件在 `handoff/20-plan/2026-12/`，是引用时少写一级 | 该条撤销 |
| 5 | 隔壁稿写显式档 20 件 | 收编 grill-with-docs 后实测带 `disable-model-invocation: true` 的 21 件，自动发现 66 件不变 | 以 21 为准 |
| 6 | 上游 Matt 件数 39（事实核查代理一度报 40） | 我方复核：`mattpocock/skills` 带 SKILL.md 的技能目录 39 个，`deprecated/` 只有 README 不计 | 39 保留 |

### 逐件判断（必须改 12 条，全部采纳）

1. `priest` 不并入 `paladin`：paladin 只读（`Read Grep`）且明写不删正文不签字，priest 带 `Edit Bash` 与自带脚本；合并会打破「出处方」与「执行处方」分离的本仓铁律。
2. `pk` 不并入 `fleet`：pk 是只读多对象对比分析器，与 fleet 的 run／门点／判词零重叠。
3. `why` 不并入 `how`：how 明写只读、不提改法清单；why 产八段与约束集，两者 `owner_role` 不同、触发词零交集。
4. `codebase-design` 不并入 `domain-modeling`：带 `DEEPENING.md` 与 `DESIGN-IT-TWICE.md` 两个独立产物，且被 tdd 与 improve-codebase-architecture 按名称为架构词汇来源。
5. `implement-spec` 不并入 `implement`：核心是任务图前沿并发、integration branch、merger、worktree 清理，implement 里没有；且是 fleet 的分流选项。
6. `claude-handoff` 不并入 `handoff`：handoff 的第一处本仓差异正是改掉「存 OS 临时目录」，claude-handoff 正是那个形态。
7. `board` 移出前先解耦 6 处硬编码（三个 git 钩子、doctor 令牌门禁、治理关系表、皮肤源）。
8. `smith`、`ui-workbench-astryx` 在 `install-profiles.json` 的 core 最小闭环档里，直接移出 plugin-check 即红。
9. `board`／`intake`／`dna` 三个插件各只有一件技能，移出后插件变空，plugin-check 报「一个技能都没有」。
10. `design-handoff` 声明 `/handoff`，与 `handoff` 撞同一命令。
11. `harness-audit` 的 `alias: 体检` 与 `paladin` 通用触发词「体检」撞车。
12. 退指针与移出必须连带改四份清单（registry、capability-registry、install-profiles、method-upstream），v1 一条都没列。

### 建议改（采纳 9 条，其余列为待拍）

- `cast-route` 改归应用层：绑本机 `members.json` 成员表与中央库 `agent-cast`，条件②不成立。
- `chief-of-staff` 改退指针：零增量 fork，派工面与 fleet 重叠、记忆面与 dream 重叠。
- `git-guardrails-claude-code` 归门禁／装机组：绑单一宿主钩子面，是装机动作不是方法。
- `sharpen` 剥掉 `owner_role`／`allowed_roles` 席位绑定。
- 条件⑤改写：原「收编件须有本仓增量」与事实不符（15 件零增量件被留、4 件零增量件退指针）；改为「通用可复用或被别件按名依赖则留；极窄一次性搬运件退指针」。
- `setup-pre-commit` 不并入 `set-kai-mode`（会扩工具面并稀释装机入口）；上游已删无指针可退，留本体独立件、显式档。
- 创作五件与 `prototype-demo` 正文均为 Host-agnostic，只被 `weapon_of` 席位字段标记，不是真绑死：推荐留本体剥席位，见 §五 待拍。
- `dream` 移出时方法面五条写入纪律留指针，落 `roles/memory-bank-policy.md`。
- 四域壳触发词与各自叶件系统性撞车（warrior 含 implement／build，hunter 含 incident／runbook，druid 含原型／设计，paladin 含体检），是条件③的必然结论，列为推荐收壳。

## 二、修订后的六条留存判据

1. **真实复用证据**：有真实调用或被工作流／白名单引用；无遥测的件以引用痕迹补证。
2. **脱离本机仍成立**：离开冒险团人格、本机 OpenBot、具体项目后还能用。
3. **唯一触发**：触发词、斜杠命令、产物不与别件重叠。
4. **可执行产物**：跑完留下可核验的东西。
5. **收编件去留**：通用可复用或被别件按名依赖则留；极窄的一次性搬运件退指针。
6. **触发成本对账**：自动发现件占用常驻上下文，留自动档的件数要有上限概念。

## 三、修订后的去向总表

### 留本体（推荐档 65 件 ＝ 现名留件 63 ＋ 后继 `writing-materials` 1 ＋ 新增 `warlock` 1）

**判据与记录、执行回路（核心，不动）**：principles、grilling、grill-with-docs、domain-modeling、gold、fleet、staff、handoff、goals、how、why、codebase-design、sharpen、implement、implement-spec、pk、priest、claude-handoff、to-spec、to-tickets、writing-plans、wayfinder、improve-codebase-architecture、prototype、prototype-demo、final-review、code-review、diagnosing-bugs、tdd、research、retro、pr、triage、to-questionnaire、loop-me、wizard、make-agent、writing-for-agents、security-review-desk、runbook、incident-response、harness-audit、card-output、design-critique、design-handoff、accessibility-audit、diagram-design、live-diagram-evidence。

**创作方法五件（推荐留本体、剥席位字段）**：director、lead-artist、lead-writer、producer、marketing。

**门禁与装机组**：git-guardrails-claude-code、setup-pre-commit、fork-skills、set-kai-mode、upgrade-kai-mode、kai-mode-sync。

**域入口壳五件（推荐留，五域五入口）**：warrior（编程）、druid（设计）、hunter（运维）、paladin（治理）、`warlock`（规划，新增，未创建）。留壳前提：把壳的触发词收窄到领域级意图、叶件的具体词让给叶件或降显式档，修掉撞词；叶件仍可被直接点名。

**后继**：`writing-materials`（合并后继，未创建）。

说明：`sharpen` 留本体但须剥掉 `owner_role`／`allowed_roles`；`design-handoff` 留本体但须改掉 `/handoff` 命令撞车；`harness-audit` 留本体但须改掉 `alias: 体检` 撞车；`git-guardrails-claude-code` 归门禁／装机组不算纯方法件。备选档（收四域壳，改 `domain` 字段路由）见 §五第 1 条。

### 合并入相邻件（6 件吸收，净减 5）

| 被吸收件 | 并入 | 前置条件 |
|---|---|---|
| in-your-own-words | gold | gold 已登记为第一级，直接并 |
| wait-what | principles | 须在 principles 补一段「重讲只换说法、不改事实与数字」 |
| alt-text | accessibility-audit | 须补段，并改 5 处按名指针（accessibility-audit 三处、druid、gold） |
| writing-beats、writing-fragments、writing-shape | writing-materials（后继） | 须先删 beats 与 shape 逐字重复的 Grounding 段；保留三个入口名 |

### 直接清退（5 件，均为收编 fork；v2 原写「退指针」，经查无人在用改为清退）

2026-12-19 查证：5 件均不在 `openbot-sync.json` 的 include 与五个 agent 白名单里，不在 `workflows/`、`roles/`、`templates/` 里；全仓唯一活引用两处：`skills/to-tickets/SKILL.md:68` 按名提到 `/setup-matt-pocock-skills`，`adapters/hermes.md:25` 拿 `chief-of-staff` 当目录布局举例。

| 件 | 干嘛 | 为什么清退 |
|---|---|---|
| setup-ts-deep-modules | 给 TypeScript 仓接 dependency-cruiser 守深模块边界 | 零方法增量、极窄一次性接线，本仓无人在用 |
| migrate-to-shoehorn | 把测试里的 `as` 断言迁到 shoehorn 类型守卫 | 一次性迁移，无人在用 |
| scaffold-exercises | 生成练习目录脚手架 | 练习场景与单人方法库定位无关，无人在用 |
| setup-matt-pocock-skills | 给仓配置 Matt 工作流的票源、分诊标签、领域文档布局 | 本仓装机走 `set-kai-mode`；清退前把 `to-tickets/SKILL.md:68` 与 `docs/agents/domain.md:10` 两处改指本仓口径 |
| chief-of-staff | 单会话内派新子代理干活并把教训写进 wiki | 零增量 fork，派工面与 fleet 重叠、记忆面与 dream 重叠；清退时顺手改 `adapters/hermes.md:25` 的举例 |

清退动作：目录 move 进 `skills/.retired/`，从 registry／capability-registry／install-profiles 摘除，从 `method-upstream.json` 的 `forked` 摘除（否则 doctor `fork-drift` 判红），中央库走 `magpie library skill rm` 撤件。不走退指针，所以 ADR-0073「中央库只存本仓版」的机制缺口对这批不再存在。

### 移出本体到应用层（12 件）

| 件 | 绑定面（为什么移出） | 移出前置 |
|---|---|---|
| BOOK | 私人记录，绑鲨鱼妹／团长与 KCard 三出口 | 无 |
| elite-team-intake | 唯一家全是本机绝对路径 | 先把「不越权代做／转接后停止执行」「执行者不给自己终审」两条判据补进 gold |
| dream | 绑 Hindsight 运行时 | 五条写入纪律留指针落 `roles/memory-bank-policy.md`；`jobs/dream-nightly.json` 迁出或退役 |
| kai-persona-deep | 绑五个在册人与角色渲染 | 无 |
| kai-boom-idea-log | 绑本机 `paths.ideas_dir` 与票号 | 改 gold 等 4 处路由；`intake` 插件唯一技能，须同步处理 |
| astryx-ui | 绑本机 Astryx 版本与本地项目索引 | 无 |
| ui-workbench-astryx | 绑 astryx CLI、ochre 定案、`publish_artifact` | 在 core 档，先改档位否则 plugin-check 红 |
| board | 绑本仓执行状态与令牌门禁 | 先解耦三个 git 钩子、doctor 令牌门禁、治理关系表、皮肤源硬编码；`board` 插件唯一技能 |
| smith | 绑本仓 Viewer 与 WSL ext4，脚本在仓根 `scripts/archify_*` | 是结构页门禁 owner 且在 core 档，先解耦 |
| dna-flywheel | 契约在仓外团队共享目录 | `dna` 插件唯一技能；hunter 路由指向它 |
| set-auto-loop | 绑本机飞书 routine 与 `.coding/feishu-poller/` | 无 |
| cast-route | 绑本机成员表 `members.json` 与中央库 `agent-cast` | 无 |

### 退役（推荐档 6 件：ask-matt ＋ 上述 5 件清退 fork）

| 件 | 为什么 |
|---|---|
| ask-matt | 已定退役，骨架迁入领域规范，正文多处指向不存在的命令 |

四域壳（warrior、druid、hunter、paladin）v2.1 改为推荐留在本体，见 §三 留本体「域入口壳五件」。

### 对账

推荐档（五域五入口，留四域壳）：现名留件 63 ＋ 合并吸收 6 ＋ 清退 6（ask-matt＋5 件 fork）＋ 移应用层 12 ＝ 87。本体 ＝ 63 ＋ 后继 1 ＋ 新增术士 1 ＝ 65 件。
备选档（收四域壳，改 `domain` 字段路由）：现名留件 59 ＋ 合并 6 ＋ 清退 6 ＋ 移应用层 12 ＝ 83，加 4 件壳退役 ＝ 87。本体 ＝ 59 ＋ 2 ＝ 61 件。

## 四、执行前必须先做的连带解耦（v1 漏列，逐条已核）

| # | 连带面 | 证据 | 不做会怎样 |
|---|---|---|---|
| 1 | `manifests/install-profiles.json` core 档含 smith、ui-workbench-astryx、why、priest | `install-profiles.json:26-27` | 移出 smith／ui-workbench-astryx 前不摘档，plugin-check 报 core 引用不存在技能 |
| 2 | 单技能插件 board／intake／dna | `registry.json` 插件成员 | 技能移出后插件变空，plugin-check 报错 |
| 3 | board 路径硬编码：`scripts/hooks/post-commit`、`post-merge`、`post-checkout`、`scripts/sync_board_tokens.py`、`scripts/doctorlib/checks_ui.py`、`scripts/gen-governance-registry.py`、`scripts/purge_legacy_palette.py` | 审查代理逐处核 | 移出 board 即断钩子与 doctor 门禁 |
| 4 | smith 门禁 owner：`scripts/doctorlib/checks_page.py`、仓根 `scripts/archify_*` | 审查代理逐处核 | 移出 smith 即结构页门禁失主 |
| 5 | `check-registry` 第⑥项双向无遗漏 | `scripts/check-registry.py:138-160` | 只摘登记不搬目录即红 |
| 6 | `method-upstream.json` forked 36 件含待清退的 5 件 fork；doctor `fork-drift` 要求已落盘件留 `source.md` 且注册中央库 | `scripts/doctorlib/checks_skills.py:625-680` | 清退时不从 `forked` 摘除、不撤中央库条目即红 |
| 7 | `install-profiles.json` full 档含全部自动件 | `manifests/install-profiles.json:37-113` | 不摘档则档位引用不存在件 |
| 8 | 合并件指针改写：to-tickets:68、accessibility-audit 三处、druid 与 gold 指向 alt-text、hunter 指向 dna-flywheel | 审查代理逐处核 | 按名指针悬空 |
| 9 | 触发词撞车：design-handoff `/handoff`、harness-audit `体检` | 两件正文 | 留本体内部违反条件③ |
| 10 | `sharpen` 的 `owner_role`／`allowed_roles` 席位绑定 | `skills/sharpen/SKILL.md:19-20` | 条件②在留件里被违反 |
| 11 | 既有悬空指针（非本方案造成但同批修）：`writing-plans` 三处 `REQUIRED SUB-SKILL: superpowers:*` 指向仓内不存在件；`code-review` 正文写并行子代理与 `docs/method-pointers.md:24` 说走 open-code-review 不一致；`prototype-demo` 两处指向不存在的 `engineering`／`engineer` | 审查代理逐处核 | 收编件正文质量欠账 |
| 12 | 清退 5 件的前置改写：`to-tickets/SKILL.md:68` 与 `docs/agents/domain.md:10` 提到 `/setup-matt-pocock-skills`；`adapters/hermes.md:25` 拿 `chief-of-staff` 当举例 | 2026-12-19 全仓 grep | 不改则正文出现已退役命令名 |

## 五、要团长拍的

1. **五域五入口（推荐档，v2.1 改）**：留四域壳 warrior／druid／hunter／paladin 并新增 `warlock`（术士）作规划域入口，本体 65 件；前提是把壳的触发词收窄到领域级意图，修掉与叶件的撞词。备选是收四域壳改走 `domain` 字段路由（本体 61 件），调用靠点名叶件或 gold 按标签路由。
2. **创作五件与 prototype-demo 的归属**：推荐留本体剥席位字段（已计入 65）；若团长认为创作线属应用层，则移出并把 druid、gold、fleet、araki profile 的路由一并改写，本体降到 59 件。
3. **清退 5 件 fork 是否本轮一起执行**：已查无人在用，方案改为直接清退（不走退指针），清退前先改两处命令名引用；是否与合并、移出同批动，由团长定。
4. **应用层 12 件去向**：仍待定 Control 薄仓扩位或新个人仓；board／smith／ui-workbench-astryx 三件要先解耦再搬。
5. **engine 插件锁漂移**：`engine/memory/hindsight/memory_console.py` 的改动来自别的会话，等它落定再 bump 还是现在 bump。

## 六、相对 v1 的变更一句话版

v1 把 13 件合并、17 件移应用层、定目标 54；v2 按独立审查收回 7 件合并（6 件不合并＋setup-pre-commit 不并入），补回创作六件到本体，把 cast-route 挪去应用层，chief-of-staff 改退指针，推荐收四域壳，结果本体 61 件（留壳备选 65）；v2.1 按团长追问改为推荐留壳五入口（65 件）、5 件退指针经查无人用改直接清退；同时新增 12 条前置解耦清单，全部执行前必须先做。

## 七、大白话说明（给团长看的白话版）

### 1. 四域还是五域？规划算不算一域？

仓里现在实际只有四件「域壳」：战士（编程）、德鲁伊（设计）、猎人（运维）、圣骑士（治理）。规划以前没有壳，只有 `staff`（参谋部）这件方法，靠 `gold` 或直接点名来调。隔壁会话定的是把规划单成一域，加一件 `warlock`（术士）当规划域入口，于是变成**五域五入口**：战士＝编程、德鲁伊＝设计、猎人＝运维、圣骑士＝治理、术士＝规划；`gold` 是总入口，`通用` 不算一域，放入口与工具件。

「域」是标签（登记册里的 `domain` 字段，取值规划／编程／设计／运维／治理／通用），「壳」是入口技能。域可以一直有五类，壳留不留是另一回事：留壳就是五个能叫得响的门牌；收壳就是没有门牌，直接点名具体技能，或对 `gold` 说人话让它按标签去派。

### 2. 壳收了我怎么调用？

三条路都不变：① 直接点名技能（「用 tdd」「用 grilling」）；② 对 `gold` 说一句人话，它按登记册的领域标签找到该域的入口或叶件来派；③ 工作流节点按路径激活。收壳丢的只是「喊一声战士就进编程域」这个门牌手感，不会让技能叫不到。v2.1 推荐留壳，就是照顾这个手感；代价是本体 65 件而不是 61 件，并且要先把壳的触发词收窄（例如战士只认「写代码、实现、修 bug」这类领域级说法，`implement`、`tdd` 这些叶件保留自己的词）。

### 3. 入库的原则是什么？

入库＝进入本体登记册（`registry.json`）成为一件正式技能。原则就一句：**能被拿到另一个项目、另一台机器、另一个人手里，照样解决同类问题的「方法卡」才入库**。具体六条：有真实复用证据、脱离本机与人格仍成立、触发唯一不撞词、有可验产物、收编件要通用或被别件按名依赖、值得占常驻上下文。只在你这台机器、这个冒险团、这个界面里成立的东西不入库，放应用层。

### 4. 本体与应用层的区别？移出还能调用吗？

本体是「怎么做事的菜谱」，应用层是「这间厨房怎么摆」。本体技能任何项目可带走，靠点名或路由自动触发，计入本体数量、占会话常驻上下文；应用层是人格配置、看板界面、记忆运行时、本机自动循环这些，靠配置文件、脚本、钩子装载，不计本体数量、不进技能自动发现清单。移出是改「户口」不是删能力：它们照常在你这台机器上干活（人格照常加载、看板照常出页、记忆照常整理），只是不再算方法库的成员；要用时由装机配置加载或手动点名路径。真正不再需要的能力才走清退归档（move 进 `.retired`，留回滚）。

### 5. 搬出的话放哪里？

候选两个：一是 Control 薄仓扩位（现成的文档薄仓，加一个应用层目录承接，发布链已有）；二是新建个人部署仓（干净，但要新起一套装机与同步）。我倾向先用 Control 薄仓扩位，等应用层长大再独立。不管放哪，`board`、`smith`、`ui-workbench-astryx` 三件被钩子和门禁硬编码，得先解耦再搬。

### 6. 为什么要限制数量？

限制的不是「你知道多少东西」，是**每次对话都摆在模型眼前的那张技能清单的长度**。自动发现的技能，名字加描述每次会话都要常驻，66 件自动件约 1100 token；件越多，上下文越贵，模型越容易挑错、撞词、职责重叠，维护也翻倍。所以限量的真实含义是：把只该在你这台机器干活的东西从常驻清单里请出去，让清单只剩真方法。显式档（手动点名）的件几乎不占常驻，不是限量的主要对象。

### 7. 土豆姐真的只有 22 个 skill 吗？

不是。本地快照 `tools/pstack` 实测：`skills/` 下 **56 件技能**（其中 24 件是 `principle-*` 原则条目，32 件是正经技能）；`poteto-mode/playbooks/` 下 **23 份 playbook**（给入口 `poteto-mode` 读的工作流剧本，其中一份 `authoring-a-skill` 讲怎么写技能）；另有 `agents/` 2 份、`docs/`、`automations/benny`、`scripts/`。此前文档写「22 个 playbook」是把 playbook 数当成了技能数。她的仓库之所以看着「大而不臃肿」，是因为：playbook 是剧本不算技能；56 件技能里近一半是原则参考件；没有角色、界面、看板、记忆运行时这些应用面。我们的 87 件里既有 36 件收编件也有 51 件本地件（含人格、界面、门禁、装机），这才是对不上的地方。
