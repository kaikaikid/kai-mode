# 0075 单人方法库布局：单入口 gold 路由＋playbooks＋平铺技能，删四域壳

## Status

**accepted** — 2026-12-19（R6 发布收口转正，VERSION 0.61.0）。团长在 grill-with-docs 式逐题确认中定案：彻底改土豆姐（pstack）式布局；Q1 删壳扁平（域只做 `domain` 标签，不建 warlock／bard）；Q2 取消武器集旧口径，`studio` 13 件当普通技能并剥席位字段；Q3 创作六件留本体剥席位字段；Q4 `gold` 留自动可发现＋AGENTS.md 常驻入口约定；Q5 首批 10 本 playbook 照来源映射；Q6 两组合并做（implement 两段、to-spec 两段）。本 ADR 修订 ADR-0068 全量收编口径中与本布局冲突的部分，并取代 `docs/design/2026-12-19-skill-classification-proposal-v2.md` 的 65／61 件两档口径。

## 事实基准（2026-12-19 实测）

| 项 | 实测值 |
| --- | --- |
| 本体 | registry 87 件（收编 36／本地 51）；显式档 21 件、自动发现档 66 件；VERSION 0.60.0 |
| `gold` 现状 | 281 行单件流程正文（接单→判断→开票→清场→施工→审查→发货→收尾→回报）＋ 6 份 references |
| 四域壳现状 | warrior／druid／hunter／paladin 各 39–44 行步骤正文，是迷你 playbook；paladin 真正流程在 `references/text-debt.md`，另有 `prescription.md` 与 scripts/tests；触发词与叶件系统性撞车 |
| 上游参照 | Matt `mattpocock/skills` 带 SKILL.md 的技能目录 39 件；pstack 本地快照 `skills/` 56 件（24 件 principle-* ＋ 32 件方法技能），`poteto-mode/playbooks/` 23 份普通文档（零 frontmatter）；其入口 `poteto-mode` 是手动路由技能，两出口（playbook／直接技能） |
| 触发实测 | `grill-with-docs`（显式手动件）12-18 点名未进盘问分支：不在会话启动清单、OpenBot 无斜杠注册；弹窗通道（AskUserQuestion）已验通 |
| 门禁读数（12-19） | doctor 72｜绿 68｜红 2（plugin-manifest：engine 锁漂移；install-receipt：research 哈希不符，均别的会话改动），跳过 2；plugin-check 7 插件／87 技能／1 红 |

## 问题

仓库对外看着臃肿的根源不是方法件多，是四层混在一本技能账里：方法卡、入口路由、团队应用与界面、装机门禁。继续往里加技能只会让每次会话的自动发现清单更长、触发词更容易撞、维护面更大；逐个删技能则会误伤承重墙（执行回路、治理执行链、门禁 owner）。土豆姐的布局给出的答案是分层：一个手动入口当路由，路由指向不算技能的步骤剧本或平铺技能，应用面不进技能库。

## Decision

### D1 单入口路由：`gold` 是唯一的顶层路由

`skills/gold/SKILL.md` 瘦身为路由技能，正文只留四块（触发规则、原则索引、playbook 索引、收口），控制在 100 行以内。路由两个出口：出口①命中任务类型 → 读 `skills/gold/playbooks/<名>.md`；出口②没命中剧本 → 直接指向某件技能的 `skills/<名>/SKILL.md` 路径；出口③都不匹配 → 不硬套流程。`gold` 留自动可发现档，并由每个 agent 的 AGENTS.md 常驻入口约定兜底（见 D5）。

### D2 playbooks 是步骤文档，不是技能

`skills/gold/playbooks/` 放任务剧本（普通 markdown，无 frontmatter、不进 registry、不计数、不注册）。首批 10 本照来源映射搬运（四域壳步骤、staff 正文、gold 流程段、paladin 的 text-debt 与 prescription、hunter 的 perf-playbooks），不是新写。playbook 之间靠路由表触发，靠 doctor `route-integrity` 保证路径不烂。

### D3 删壳扁平，域只做标签

warrior／druid／hunter／paladin 退役进 `skills/.retired/`（连带 `core/commands/` 四件命令入口），不建 `warlock`、不建 `bard`。`domain` 只是登记册字段（planning／coding／design／ops／governance／general），回答「这件方法属于什么活」；它不做路由层。`roles/scenes/work.md` 的 `call: warrior` 改指 `fleet`＋`playbooks/feature.md`。

### D4 技能平铺，本体 87 → 58

去向：本体现名留件 57 ＋合并后继 `writing-materials` 1 ＝ **本体 58 件**；合并吸收 8 件（已定 6：in-your-own-words→gold、wait-what→principles、alt-text→accessibility-audit、writing-beats／fragments／shape→writing-materials；Q6 新增 2：implement-spec→implement 两段保留任务图拓扑原文、writing-plans→to-spec 两段保留两段产物格式）；清退 10 件（ask-matt＋5 件无人用 fork＋四件域壳）；移应用层 12 件进 `apps/skills/`（`layer: app`，同仓不分仓）。集合核对：57＋8＋10＋12＝87。paladin 的 `references/`、`scripts/`、`tests/` 先迁进 audit playbook 附带目录再摘壳，priest 独立留本体消费签字处方，执行链不断。

### D5 触发稳定性五层

L1 AGENTS.md 常驻入口约定（投影到每个 agent）；L2 路由表短而唯一、两出口分区、出口③兜底；L3 全部按相对路径激活（不受 `disable-model-invocation` 限制）；L4 档位纪律（常用留自动发现、窄件降显式、用路径调）；L5 doctor 新增 `route-integrity`＋测试（路由表与 playbook 引用的技能路径都存在、playbook 无孤儿、触发词不撞、workflow 点名件存在）。`make-agent` 加「剧本载体」形态（模板＋route-integrity 校验，不进 registry）。

### D6 子代理不新增类型

不抄 `poteto-agent` 注册类型；`fleet` 当执行内核保留，只给施工任务卡补固定首行「先读 `skills/fleet/SKILL.md` 与本卡」，审查保持只读双轴，写在 playbook 步骤里。

### D7 修订 ADR-0068 全量收编口径

停「四档全量收编」扩张：以后按需收编，上游同名件优先指针调用，极窄一次性搬运件不收（本次 5 件无人用 fork 清退即按此）。已收编 36 件不追溯吐回分发面，只在本体计数里如实列明；ADR-0068 其余裁决（teach、grill-me 维持不引入）不变。

## 备选与放弃理由

| 备选 | 放弃理由 |
|---|---|
| 留五域五入口（65 件） | 壳与叶件触发词系统性撞车，独立审查已逐条核实；门牌手感可用 gold 路由与 domain 标签替代 |
| 收壳但建 warlock／bard（61 件档） | 仍保留一层路由噪音；规划场景用 plan-first playbook 承接即可 |
| 只做文件夹分层、不改 gold | 入口不变胖，触发不稳的老问题（手动件点名不进分支）原样留下 |
| 把 playbook 升格成技能 | 每本要登记、写触发词、计本体数，10 本直接把 58 顶回 68，与土豆姐「剧本不算技能」背离；需要直达的入口已有 grill-with-docs 先例，单独立项即可 |

## 影响面

| 面 | 变化 |
|---|---|
| 技能 | 87 → 本体 58＋应用层 12（registry 合计 70）；四域壳与 5 件无人用 fork、ask-matt 清退进 `.retired/` |
| 入口 | `skills/gold/SKILL.md` 281 行流程正文瘦身为路由表；新增 `skills/gold/playbooks/` 10 本步骤文档 |
| 登记 | `registry.json` 全册加 `layer`、`domain` 字段；`manifests/capability-registry.json` 的 domain 枚举换六值英文；`install-profiles.json`、`method-upstream.json`、治理登记册同步 |
| 门禁 | check-registry 增扫 `apps/skills/`；plugin-check 按 layer 分组；doctor 新增 `route-integrity` 与撞词检测；`unregistered-skill` 同步扫 `apps/skills/` |
| 场景与命令 | `roles/scenes/work.md` call 改指 fleet＋feature.md；`core/commands/` 四个域命令随壳退役 |
| 中央库与宿主 | magpie-sync apply 重铺；OpenBot 工作区两面与 AGENTS.md 投影在 R6 同步 |

## 风险与回滚

- `gold` 瘦身若漏搬步骤会丢流程细节：R1 验收要求路由表每条出口的目标路径存在且能打开，旧流程段落逐段有着落（搬进对应 playbook 或保留在 gold 的 references）。
- 四件壳的 references 与脚本若不先迁就摘壳会断链：R2 前置条件已列明（paladin 三件套、hunter perf-playbooks、warrior benchmark-checklist）。
- 回滚：全部变更在 git 工作树内分批（R1–R5），每批过门禁；退役走 move 不硬删，摘登记可逆；ADR 正文不动，布局回滚时另写继任 ADR 说明。
