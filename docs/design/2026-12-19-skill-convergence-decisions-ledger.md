# 技能仓库收敛 · 会话决议台账（2026-12-19）

> 用途：把 2026-12-18 至 12-19 本会话与隔壁会话聊过、定过、未定的事项钉在一处，防上下文压缩丢失。本件是台账不是正本；正本指针见 §7。所有收敛动作（合并、清退、移出、收壳）**尚未执行**，等布局拍板后按批推进。

## 1. 已落地（有读数，未提交未推送）

- `grill-with-docs` 按本仓改造版入库：`skills/grill-with-docs/SKILL.md`（56 行，`disable-model-invocation: true`，三步：盘问／术语与场景／收口三门槛判定命中直接起草 ADR）＋ `references/source.md`（上游基线 `447ca70`，hash `7DE372C1…3FE`）。
- `docs/adr/0074-grill-with-docs-manual-entry-fork.md` 取代 ADR-0068 对该件的不引入例外；0068 正文补取代声明；`docs/governance/domains/documentation/rules/001-adr-three-gates.md:53` 改为只承认这一个手动复合入口；`skills/domain-modeling/SKILL.md:76` 仍是 Only offer，未改。
- 登记：`registry.json`、`manifests/capability-registry.json`、`manifests/install-profiles.json` full 档、`manifests/method-upstream.json` forked（36）、`docs/method-pointers.md` 主表与第五节、`docs/governance/registry/skills.json`（87）、`manifests/plugins.lock.json`、`CHANGELOG.md` 未发布节。VERSION 仍 0.60.0。
- OpenBot 面：中央库 agents 名单 17 家；`openbot-sync.json` include 与五个 agent 白名单加 `grill-with-docs`；本席位 `.claude/skills` 与 `.agents/skills` 两面已铺新件；`magpie-sync check` drifted=false。
- 手册：`ui/artifacts/index.spec.json`、`ui/artifacts/skills.spec.json` 改源后重建，计数 87；速查表仍是精选子集，新件未进表。
- 12-18 夜门禁：doctor 72｜绿 71｜红 0｜跳过 1；plugin-check 7 插件／87 技能／0 红；check-registry 6/6；fork 注册检查 11/11。
- 12-19 复核：plugin-check 1 红 `engine` 内容摘要漂移（`engine/memory/hindsight/memory_console.py` 01:51 被别的会话改动，插件锁 21:27 旧）；doctor 72｜绿 69｜红 1｜跳过 2；`handoff-slots` 绿。未替它 bump 锁。
- 文档：v1 分类方案已标「被取代」并修算术；交接件读数补 12-19 复核行；合并交接稿、执行交接稿、分类方案 v1/v2 均在 `docs/design/` 与 `handoff/`。

## 2. 团长已定（亲口）

| 日期 | 决定 |
|---|---|
| 12-18 | `grill-with-docs` 入库方式选「本仓改造版」：手动点名、自包含三步、收口命中三门槛直接起草 ADR |
| 12-18 | 收敛顺序 Q1：**先拆应用面** |
| 12-18 | Q2 目标规模：不先定数；先讲清留存条件，再逐件给出「干嘛／去向／为什么」，统一过目后再收敛 |
| 12-19 | 方案要先找子代理核对（已做：事实核查＋逐件审查两路，产出 v2） |
| 12-19 | 退指针五件：查了用不上就直接清退（方案已改直接清退，未执行） |
| 12-19 | **新方向：彻底改成土豆姐（pstack）那种布局，并要求保证触发稳定**（设计见 `docs/design/2026-12-19-poteto-layout-redesign-plan.md`） |
| 12-19 | 追问修订：土豆姐子代理只借派工纪律，不抄专用子代理类型；五域壳由「收壳」改推荐保留，触发词收窄（见重设计 §七） |
| 12-19 | **定案三条**：①本体先按 **65 件**（留五域五入口），后面再看要不要整合某些 skill；②**不分仓库**，应用层同仓分文件夹管理（`apps/skills/`），新技能入库规范见 `docs/design/2026-12-19-folder-layout-and-skill-intake-spec.md`；③子代理按建议：不新增类型，只给施工任务卡补固定首行纪律 |
| 12-19 | **Q1 已答：删壳扁平**——warrior／druid／hunter／paladin 退役归档，不建 `warlock`、不建 `bard`；域只做 `domain` 标签，不再当路由层；`gold` 单入口路由（出口① playbook、出口②直接指向技能、出口③兜底）；**本体改为 60 件**（现名留件 59＋`writing-materials` 1）。此前 65 件口径作废 |
| 12-19 | **Q2 已答：取消武器集旧口径**——`studio` 13 件当普通技能处理，剥掉 `weapon_of` 等席位字段，归入各自 `domain` 标签，不再有「武器集」这一层 |
| 12-19 | **Q3 已答：创作六件留本体**——director、lead-artist、lead-writer、producer、marketing、prototype-demo 留 `skills/` 平铺，剥 `weapon_of` 等席位字段，归 design／general 标签；本体维持 60 件 |
| 12-19 | **多会话流程已定案（方案 C）**：薄总控账本（落盘台账，只管登记／编号／冻结／锁／串行收口）＋规划组长、执行组长双枢纽并行干活，跨组靠冻结票面文件在账本交接，冲突按登记表与 decision-defaults 裁决、红线归团长；依据 Anthropic 多智能体经验（lead 落盘计划、子代理并行、代码活串行门）与 poteto 主会话纪律。流程正本：`docs/design/2026-12-19-multi-session-coordination-flow.md`；本轮只定案未落地 |
| 12-19 | **规划 agent 拓扑定案**：分项目规划组长（各项目一个，熟本项目）＋一个跨项目薄账本（只管登记／编号／冻结／锁／收口状态，不是常驻 agent）；不设统一跨项目规划 agent（项目口径与记忆不跨项目、单点瓶颈）。跨项目任务按普通任务登记，组长靠冻结票面在账本交接，冲突回账本裁、红线归团长。落地拆票 #164–#168，排期交主会话。流程正本：`docs/design/2026-12-19-multi-session-coordination-flow.md` 统一口径定案节 |
| 12-19 | **Q6 已答：两组整合都做**——`implement`＋`implement-spec` 合一件两段（保留任务图 frontier 与合并拓扑原文，fleet 指针改指）；`to-spec`＋`writing-plans` 合一件两段（保留两段产物）。与 R3 合并批同走，本体 **60→58**。playbook 升格审查结论：首批 10 本全留文档，不升格（唯一升格先例是 `grill-with-docs`），见 `docs/design/2026-12-19-playbook-promotion-and-skill-consolidation-review.md` |
| 12-19 | **playbook 激活定案**：playbook 是普通步骤文档（无 frontmatter、不是技能），由 gold 路由表出口①、工作流步骤按路径、团长点名路径三种方式主动激活；不升格为技能（会增 registry 与触发词维护）。`grill-with-docs` 形态是技能、功能像三步剧本，保留技能身份，`write-adr.md` 第一步引用它不复制正文。团长授权「你看着来」三项：`work` 场景改指 `fleet`＋`feature.md`；四个域命令入口随壳退役；顺序保持 R0→R6 |
| 12-19 | **Q5 已答：首批 playbook 照来源映射 10 本**——bug-fix、feature、plan-first、write-adr、ship、investigation、design（含创作路由＋producer 阶段表）、ops、audit、refactor；来源是四件职业壳步骤与 references 搬运（warrior 假设树／benchmark、druid 路由表、hunter perf-playbooks、paladin text-debt 四步＋prescription），不是新写；不单拆 greenfield。`make-agent` 加「剧本载体」形态（模板＋route-integrity 校验，不进 registry），不改其造 agent 主路 |
| 12-19 | **Q4 已答：gold 留自动可发现＋AGENTS.md 常驻入口约定**——不照土豆姐做手动档；压缩时 AGENTS.md 每会话重新注入，比聊天记录抗压缩；todolist 落盘习惯随 playbook 步骤一起留 |

## 3. 隔壁会话已定口径（交接件所载，团长逐条确认、写入记忆）

1. 带 `disable-model-invocation: true` 的技能模型不自动发现、别的技能也不能调，只能人显式点名；按路径读 `SKILL.md` 不受限（`skills/writing-for-agents/SKILL-MECHANICS.md:9-10`）。
2. 工作流节点不是技能调用器，只派任务文本；步骤写明技能路径即可按需激活。
3. 常用技能让模型可发现；不常用走显式命令或统一路由入口；工作流需要的按路径激活。
4. `ask-matt` 退役，路由自己做，借「主线一条＋旁路汇入、用前先读原文」骨架。
5. 路由按工作领域粗筛，不按人名。
6. 术士（warlock）为规划领域技能，触发词用通用口语与场景句。
7. 归属讨论统一用两个词：**领域**（按活的内容粗筛）＋**技能**（具体怎么干）；域壳／执行臂／职业／流程链／席位叫法作废，战士、德鲁伊、猎人、术士只是技能皮肤名。

## 4. 方案版本演进

| 版本 | 结论 | 状态 |
|---|---|---|
| v1（12-18） | 87→本体 54；合并 13；退指针 4；移应用 17；退役 1 | 被取代；两处硬错（净减应为 12、读数过期） |
| v2（12-19 独立核查后） | 收回 6 件合并、`setup-pre-commit` 不并；创作六件留本体；`cast-route` 移应用；`chief-of-staff` 退指针；推荐收四域壳 61；新增 12 条前置解耦 | 被 v2.1 修订 |
| v2.1（12-19 追问后） | 推荐留四域壳＋新增术士＝五域五入口，本体 65；五件退指针改直接清退；新增 §七 大白话 | 现行方案稿；团长又提出改土豆姐布局，本台账 §5 记新方向 |
| 土豆姐布局重设计（12-19） | 单入口路由 `gold`（出口①剧本＋出口②直接触发技能＋出口③兜底）＋ playbooks 步骤剧本 ＋ 平铺技能；删四域壳、不建 warlock／bard；域只做 `domain` 标签；应用层同仓 `apps/skills/`；本体 60 | 现行定案（Q1 后） |

## 5. 事实底账（核查后读数）

- 现本体 87 件：收编 36／本地 51；插件 core 64、studio 13、engine 5、ops 2、board 1、dna 1、intake 1；install auto 81／manual 6；显式档（带 `disable-model-invocation: true`）21 件、自动发现档 66 件。
- 上游对照：Matt `mattpocock/skills` 带 SKILL.md 的技能目录 39 个（`deprecated/` 只有 README 不计）；土豆姐 pstack 本地快照 `tools/pstack`：`skills/` 56 件（24 件 `principle-*` ＋ 32 件方法技能）、`poteto-mode/playbooks/` 23 份 md、`agents/` 2 份、`docs/`、`automations/benny`、`scripts/`。此前文档写「22 个 playbook」是把剧本数当成了技能数。
- 六条留存判据（v2 修订）：①真实复用证据 ②脱离本机／人格／项目仍成立 ③唯一触发 ④可执行产物 ⑤收编件：通用可复用或被别件按名依赖则留，极窄一次性搬运件退指针／清退 ⑥触发成本对账。
- v2.1 去向（留壳档）：留本体 63 现名＋后继 `writing-materials`＋新增 `warlock`＝65；合并吸收 6（`in-your-own-words`→gold、`wait-what`→principles、`alt-text`→accessibility-audit、`writing-beats/fragments/shape`→writing-materials）；清退 6（`ask-matt`＋5 件无人用 fork：setup-ts-deep-modules、migrate-to-shoehorn、scaffold-exercises、setup-matt-pocock-skills、chief-of-staff）；移应用层 12（BOOK、elite-team-intake、dream、kai-persona-deep、kai-boom-idea-log、astryx-ui、ui-workbench-astryx、board、smith、dna-flywheel、set-auto-loop、cast-route）。集合核对 63＋6＋6＋12＝87。
- 五件 fork 无人在用证据：不在 `openbot-sync.json` include 与五个 agent 白名单，不在 `workflows/`、`roles/`、`templates/`；仅 `skills/to-tickets/SKILL.md:68`、`docs/agents/domain.md:10` 提到 `/setup-matt-pocock-skills`，`adapters/hermes.md:25` 拿 `chief-of-staff` 当布局举例。
- 12 条前置解耦（v2 §四）：core 档含 smith／ui-workbench-astryx／why／priest；board／intake／dna 单技能插件；board 路径硬编码于三个 git 钩子与 doctor 等 7 处；smith 门禁 owner；check-registry 双向无遗漏；forked 清单与 fork-drift；install-profiles full 档；合并件指针改写；撞词（design-handoff `/handoff`、harness-audit `体检`）；sharpen 席位绑定；既有悬空指针（writing-plans superpowers、code-review 口径、prototype-demo engineering）；清退 5 件的前置改写。
- 触发机制事实：`grill-with-docs` 是 `disable-model-invocation: true` 手动件，12-18 会话启动清单里没有它（工作区拷贝 23:12 才铺到），团长点名时模型没进盘问分支；团长指出后 Q1/Q2 经 `AskUserQuestion` 弹窗逐题问出，通道是通的。OpenBot 聊天没有给技能注册斜杠命令的入口。

## 6. 待拍（未决）

1. 已定：土豆姐式布局按 `docs/design/2026-12-19-poteto-layout-redesign-plan.md` 执行（删壳扁平、域只做标签、单入口 `gold` 路由＋playbooks、不做专用子代理类型、应用层同仓 `apps/skills/`；本体 60）。
2. 仍待定：R2–R6 执行批次与时机（清退／合并／移出／删壳分批顺序）；`sync-alignment` 红待提交后消解（提交授权待团长，fork 硬规则第 7 条不 commit／push）；OpenBot 本地库旧壳 bundle 加载面未验；weekly 重跑与手册重建在 R6；`text-debt.md` 副本头部「归 paladin」字样待 R2 迁移时改题；R3 合并后须同步改 design.md 的 alt-text、feature.md 的 implement-spec 两处路径引用。
3. 应用层同仓 `apps/skills/` 的 12 件迁移前置：board／smith／ui-workbench-astryx 先解耦（钩子、core 档、单技能插件、doctor 令牌门禁）。
4. （已消）`engine` 插件锁漂移已随 R1 的 `plugin-check --bump` 吸收，plugin-manifest 转绿；`research` 哈希不符已由删除孤儿 `DESCRIPTION.md` 修复，install-receipt 转绿。现 doctor 仅剩 `sync-alignment` 一红（未提交指纹漂移）。
5. 清退、合并、移出、收壳是否同批执行还是分批。
6. OpenBot 本地库仍留上游原壳 bundle `local-skill-20ed6133…`，未验 OpenBot 实际加载哪份。
7. 周检 `residue_scan rc=1` 历史候选未清，收编后未重跑 weekly。
8. 手册速查表精选子集，`grill-with-docs` 未进表。

## 7. 正本与文件索引

- 已落地裁决：`docs/adr/0074-grill-with-docs-manual-entry-fork.md`；`docs/adr/0068-full-fork-external-skills.md`（补取代声明）；`docs/governance/domains/documentation/rules/001-adr-three-gates.md`；`skills/grill-with-docs/SKILL.md` 与 `references/source.md`。
- 方案与台账：`docs/design/2026-12-19-skill-classification-proposal-v2.md`（现行 v2.1，含 §七 大白话）；`docs/design/2026-12-18-skill-classification-proposal.md`（v1，已标被取代）；`docs/design/2026-12-18-仓库收敛校准方案-单人方法库定位.md`；`docs/design/2026-12-19-poteto-layout-redesign-plan.md`（新布局设计）；`docs/design/2026-12-19-folder-layout-and-skill-intake-spec.md`（同仓分文件夹与入库规范）；本件。
- 交接与合并稿：`handoff/10-session/2026-12/2026-12-18-skill-inventory-convergence-handoff.md`；`handoff/10-session/2026-12/2026-12-18-skill-convergence-merged-handoff.md`；`handoff/10-session/2026-12/2026-12-18-skill-convergence-execution-handoff.md`；`handoff/20-plan/2026-12/2026-12-18-skill-domain-routing-spec.md`；`handoff/20-plan/2026-12/2026-12-18-two-group-workflow-plan.md`。
- 备份：`data/kai-mode/backups/2026-12-18-grill-with-docs-intake/`（仓外运行数据）；中央库写前备份 `tools/magpie/data/library/.backups/20261218T132749747864`、`20261218T151249678424`。
- 上游对照快照：`tools/pstack`（`skills/poteto-mode/SKILL.md`、`playbooks/`）；`mattpocock/skills`（GitHub）。
