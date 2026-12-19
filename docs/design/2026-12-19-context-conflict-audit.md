# 上下文对账：已定、冲突与丢失项统一梳理（2026-12-19）

> 本件把 2026-12-18 至 12-19 两场讨论的全部口径对齐：已定清单、冲突登记、丢失／未闭环清单、与已有方案的冲突点、建议定案顺序。依据文档见 §8；本件不替代任何正本，冲突项的裁决以团长拍板为准。关联台账：`docs/design/2026-12-19-skill-convergence-decisions-ledger.md`。

## 1. 已定清单（全部有出处，不再重开）

| # | 事项 | 定案 | 出处 |
|---|---|---|---|
| 1 | `grill-with-docs` | 本仓改造版入库，手动点名，自包含三步，收口三门槛全真直接起草 ADR；显式档 | ADR-0074；问答定案（12-18） |
| 2 | ADR 三门槛 | 难逆转／无上下文会困惑／真实权衡，全真才写；规则唯一家 `001-adr-three-gates.md` | 12-18 定案，判据未改 |
| 3 | `domain-modeling` 与直接起草 | 正文仍是「只提议」；直接起草只写在 `grill-with-docs` 第三步 | 12-19 校正版交接 |
| 4 | 收敛顺序 | 先拆应用面（分类先分本体／应用） | 收敛顺序 Q1（12-18） |
| 5 | 触发三档 | 自动发现／显式命令（`disable-model-invocation`，模型不自动发现、别技能不能调、只能人点名或按路径读）／工作流按路径激活（与前两档正交）；不批量翻开关 | 隔壁逐条确认＋记忆 |
| 6 | 命名收束 | 只留「领域」＋「技能」两层；域壳／执行臂／职业／流程链／席位作废 | 隔壁逐条确认＋记忆 |
| 7 | `ask-matt` | 退役；骨架（主线一条＋旁路汇入＋用前先读原文）迁入本仓规范，内容换本仓口径 | 隔壁逐条确认 |
| 8 | `gold` 触发档 | 留自动可发现 ＋ AGENTS.md 常驻入口约定（双通道），不照土豆姐做手动档 | Q4（12-19） |
| 9 | 触发稳定性 | 系统弹窗（选项卡）逐题问、带推荐与自由输入；不是正文列问题 | 团长明示要求 |
| 10 | 布局方向 | 改土豆姐式：单入口路由 ＋ playbooks ＋ 平铺技能 | 团长（12-19） |
| 11 | 职业层去留 | **删壳扁平**：战士／德鲁伊／猎人／圣骑士退役归档；不建 `warlock`、不建 `bard`；域只做 `domain` 标签 | 职业层 Q1（12-19） |
| 12 | 武器集 | 旧口径取消：`studio` 13 件当普通技能，剥 `weapon_of` 等席位字段，按 `domain` 归类 | Q2（12-19） |
| 13 | 创作六件 | 留本体剥席位字段（director、lead-artist、lead-writer、producer、marketing、prototype-demo） | Q3（12-19） |
| 14 | 本体数 | **60 件**（现名留件 59 ＋ `writing-materials` 1）；先按 60，后续再看整合 | Q3 口径（12-19） |
| 15 | 应用层 | 同仓不分仓，迁 `apps/skills/`（`layer: app`）；新技能入库规范定死（七问→放文件夹→登记 `layer`/`domain`→四道门禁） | 12-19 定＋规范稿 |
| 16 | 子代理 | 不新增专用类型；`fleet` 保留，只给施工任务卡补固定首行「先读 `skills/fleet/SKILL.md` 与本卡」，审查只读双轴 | 12-19 定 |
| 17 | 首批 playbook | 照来源映射 10 本（bug-fix、feature、plan-first、write-adr、ship、investigation、design、ops、audit、refactor） | Q5（12-19） |
| 18 | `make-agent` | 加「剧本载体」形态：模板＋route-integrity 校验，不进 registry；不改造 agent 主路 | Q5 附带（12-19） |
| 19 | 退役手法 | 只 move 进 `.retired/` 不硬删；每批过 plugin-check／doctor／check-registry／magpie-sync check；计数必跑集合核对 | 全链共识 |
| 20 | 退指针五件 | 查无人在用（不在 include／白名单／workflow／roles／templates），已有引用两处（to-tickets:68、domain.md:10、hermes.md:25）须先改；处置改为清退 | 12-19 查证（正文执行待批） |

## 2. 冲突登记（发现打架的，逐条给裁决）

| # | 冲突 | 两边各写什么 | 裁决／建议 |
|---|---|---|---|
| C1 | **领域枚举四套并存** | ①能力登记册：null（通用）＋warrior／druid／hunter／paladin（`capability-registry.json:4`，ADR-0059 D2）；②隔壁细化稿：规划／编程／设计／运维／治理／通用六域；③本会话 spec：planning／coding／design／ops／governance／general；④`roles/scenes`：ask／plan／work／design／ops／govern／review 七场景 | 以 ③ 为准（`domain` 字段新建英文枚举六值，`null` 只给脚本／命令等非技能条目）；① 的 warrior 等四值随删壳一并退役（登记册已注明只给四域壳及其命令填）；④ 场景是另一层（选路），不在本轮改，但 `work` 场景 `call: warrior` 必须改指（见丢失项 L2） |
| C2 | **`gold` 定域与删壳的关系** | 细化稿 §入口行为：gold「按工作内容落域 → 小单票直进该域施工」；删壳后无域入口可进 | 调和：`gold` 按任务类型路由到 playbook 或出口②技能，`domain` 只在登记表和路由表分组里当标签用，`gold` 不再「交棒进域」；细化稿那条改写成路由表口径（团长确认即可） |
| C3 | **两组分工的施工场景与删壳** | 两组计划＋工作台交接：`roles/scenes/work.md` 的 `call: warrior`、`plan.md` 的 `call: staff`；链条「参谋旁会话→队长旁会话施工→独立审查」 | 不冲突只换锚点：两组是人与会话的分工（fleet 一票一 run 的组织形态），与技能层删壳无关；`work` 场景的 call 从已退役的 warrior 改指 playbook 或叶件（建议：`call: fleet` 管线＋`playbooks/feature.md`）；`plan` 场景 call staff 保留 |
| C4 | **先拆应用面（已定）vs 迁移步序 R5 把它排最后** | 收敛顺序 Q1 定「先拆应用面」；定案版 R1 先改 gold／建 playbooks，R5 才移应用层 | 解释为：先拆是**分类顺序**（先把应用层 12 件分出去），不是物理搬箱顺序；物理迁移仍后置，因为 gold 路由与 playbook 步骤要先有稳定的叶件面。台账已按此调和，执行时在 ADR 里写明 |
| C5 | **本体数三套口径** | 65（v2.1 留壳）／61（收壳备选）／60（现定）；隔壁稿还写 87 含退役 1 | 以 60 为准（Q1＋Q3 后口径）；v2／v2.1 的 65／61 只作历史版本，ledger §4 已标取代，建议在文件头加一行「以土豆姐布局定案版为准」 |
| C6 | **`how`／`why` 的去留** | v1 曾想把 why 并入 how；独立审查反对（why 自产八段＋约束集，how 明写「只读、不提改法」）；隔壁细化稿两件分列；v2 留本体表两件都留 | 已统一：两件都留，分工为「how＝系统如何运作（先查），why＝为什么这样设计（后问）」；investigation playbook 同时调两件，互补不重叠 |
| C7 | **显式档件数 20 vs 21** | 隔壁稿写 20 件显式、66 自动；实测 21 显式、66 自动 | 以实测 21 为准（grill-with-docs 收编后）；66 未变（新件原不在 87 旧账内） |
| C8 | **`grill-with-docs` 的档位记录** | 细化稿原写「自动发现」已改「显式」；合并稿曾经把它写成隔壁稿错误归因（已纠正） | 已统一：显式手动档，Q1／Q2 已由弹窗问过；`grilling` 与它择一关系保留在 grilling 正文 |
| C9 | **staff 的归属** | 隔壁稿写「术士调 staff，入口在规划域」；删壳后术士不存在 | 调和：staff 留本体作规划方法正本，入口改由 gold 路由表 `plan-first.md` 出口调它；`roles/scenes/plan.md` 的 `call: staff` 不动 |
| C10 | **paladin 的只读不变量** | 独立审查指出 priest 并入 paladin 会破只读；Q1 删壳后 paladin 壳也退役 | 两条一起定：paladin 壳退役，但它目录里的 `text-debt.md`、`prescription.md`、脚本与测试不是壳，必须先迁进 audit playbook／附带文件再摘壳；priest 独立留（消费签字处方），链不断 |
| C11 | **turbo 旧口径：上游 39 件出处** | 事实核查代理一度报 40（我方复核 39，deprecated 只有 README）；细化稿出处标 `manual.md` §2.5 实际只载了 pstack 22 | 以「39（带 SKILL.md 的技能目录）」为准；pstack 口径统一为「56 件技能（24 principle-*＋32 方法）＋23 份 playbook」，废弃 22 旧说法 |

## 3. 丢失／未闭环项（聊过但还没有归宿的）

| # | 丢失项 | 内容 | 建议归口 |
|---|---|---|---|
| L1 | `grill-with-docs` 首次点名未进 QA 分支 | 手动件不在会话启动清单，OpenBot 无斜杠注册；已由 L1 AGENTS.md 约定＋出口②路径激活兜底，弹窗通道已验通（Q1 已答删壳扁平、Q2 已答取消武器集、Q3 创作六件留本体、Q4 gold 双通道、Q5 首批 10 本剧本照来源映射） | R4 落点；本会话这一轮就是实证 |
| L2 | `roles/scenes/work.md` 的 `call: warrior` 悬空风险 | warrior 退役后场景卡指向已删技能，`route.py` 运行时读取 | R2 同步改：`work` 改指 `fleet`＋`playbooks/feature.md`；并跑场景门禁 |
| L3 | 旧「四域」在登记册与命令面的四值枚举 | `capability-registry.json` 的 domain 只给四域壳和 cmd.warrior 等填 warrior 等值；`core/commands/` 有 warrior 命令入口 | 随删壳一并退役改：domain 枚举换六值英文；命令入口 warrior.md 退役或改名（需团长确认命令面是否保留） |
| L4 | 工作流接线 | 5 条 workflow 只有 4 条点到 7 件技能（gold、fleet、principles、handoff、kai-mode-sync、set-kai-mode），`adr-lifecycle` 一条未点名任何技能，与「工作流按路径激活」已定口径未接线 | R4 的 route-integrity 把 workflow 节点点名件存在性纳入检查后，补 `adr-lifecycle` 的路径点名（domain-modeling／grill-with-docs） |
| L5 | 手册速查表 | `manual/skills.html` 是精选子集，`grill-with-docs` 未进表；计数 87 已同步 | R6 发布时重建手册（counts 已对，收敛后本体数 60 再同步一次） |
| L6 | OpenBot 本地库旧壳 | `local-skill-20ed6133…` 里还是上游原壳（工作区两面公开目录已是新版），未验 OpenBot 实际加载哪份 | 需打开 OpenBot 侧确认：实际跑的是本地库 bundle 还是工作区拷贝；是前者要走界面更新或授权删本地 bundle |
| L7 | 周检残留 | `weekly` 的 residue_scan 历史候选未清，收编后未重跑 weekly | R6 前重跑 weekly，候选逐个判：合法本地件登记、第三方件留置、真残留 move 归档 |
| L8 | 门禁现行两红 | `engine` 插件锁漂移（`engine/memory/hindsight/memory_console.py` 12-19 01:51 被别的会话改动）、`research` 安装回执哈希不符 | 都是别的会话改动；bump 与修复时机待团长定，本方案不替它们 bump |

## 4. 一句话总览

已定的六件套（删壳扁平、本体 60、应用层同仓 `apps/skills/`、gold 双出口、触发五层、子代理不加类型）彼此自洽，没有需要推翻的决定；剩下两类问题要一次定清：一类是旧口径的残留物（领域枚举四套、`work` 场景 call、无单飞行器 warrior 命令），另一类是别的会话留下的两处红和本地库旧壳。这些不动摇收敛方向，只影响执行顺序。

## 5. 建议定案顺序（接下来怎么走）

1. **R0 写定位 ADR**（单人方法库＝单入口 ＋ playbooks ＋ 平铺技能，域只做标签，本体 60），顺手在 ADR 里把 C1 领域枚举、L3 命令入口退役一并写清，关掉「四域」复活后门。
2. **R1 建 playbooks ＋ gold 瘦身**（含出口②直接触发与出口③兜底），先把「能直接触发」这条路钉死，再动目录。
3. **R2 删壳＋回填字段**，同步改 `work` 场景 call 与四域命令入口（L2、L3），撞词检测随 R4 一起验收。
4. **R3 清退＋合并**（含 paladin 资产迁移、to-tickets 两处引用改写、既有悬空指针清零）。
5. **R4 触发门禁**（AGENTS.md 投影 ＋ route-integrity ＋ workflow 路径点名，含 L4）。
6. **R5 移应用层**（12 条前置解耦全做完再搬，含 L7 周检、L1 旧壳确认）。
7. **R6 发布收口**（手册重建、weekly 重跑、L6 旧壳结论入回执）。

## 6. 出处索引

- 台账：`docs/design/2026-12-19-skill-convergence-decisions-ledger.md`
- 定案设计：`docs/design/2026-12-19-poteto-layout-redesign-plan.md`
- 分文件夹与入库规范：`docs/design/2026-12-19-folder-layout-and-skill-intake-spec.md`
- 分类方案 v2（现行，65／61 口径见 C5）：`docs/design/2026-12-19-skill-classification-proposal-v2.md`
- 隔壁细化稿：`handoff/20-plan/2026-12/2026-12-18-skill-domain-routing-spec.md`
- 两组分工计划：`handoff/20-plan/2026-12/2026-12-18-two-group-workflow-plan.md`
- 合并与校正交接：`handoff/10-session/2026-12/2026-12-18-skill-convergence-merged-handoff.md`、`...-execution-handoff.md`
- 场景卡：`roles/scenes/plan.md`、`roles/scenes/work.md`
- 登记册正本：`manifests/capability-registry.json`（`_note`，ADR-0059 D2）
