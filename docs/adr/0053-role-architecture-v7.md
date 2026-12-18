# 0053 角色架构 v7：注册角色 × 工服 × 顶层调度

## Status

**accepted** —— 2026-12-07 开哥复核方案后明确「确认了，转成 accepted」。此前草稿 proposed，经一轮复核补入 D8 取代关系表后转正；配套设计稿 `docs/design/2026-12-07-role-architecture-v7-redesign.md`、`docs/design/2026-12-07-v7-supplement.md` 随本条生效。

本 ADR 一次性定死 v7 的八件事：三维模型（D1）、顶层调度与默认入口（D2）、状态收敛（D3）、工服技能映射（D4）、记忆拓扑（D5）、组装与指纹（D6）、术语收口（D7）、与在役 ADR 的取代关系（D8）。

验收读数（2026-12-07 转正时）：`python scripts/gen-adr-index.py --check` 索引与目录一致：53 份 ADR；`python scripts/doctor.py` 49 项｜绿 46｜红 0｜跳过 3｜rc=0。

**批准不等于已落地**：本条只定判据。文末「落地顺序（批准后）」六步尚未执行——配置、门禁、旧 ADR 演变注均未改；执行时须按该顺序同批改完，不得半改。

## Context

现行角色模型是 v6《公会本部终稿》的**人事制度**形态，四个结构性问题已在多轮核对中坐实：

| 问题 | 证据 |
|---|---|
| 职业与人焊死，靠双皮拆 | 8 职业 × generic/guild 双皮 = 16 条 registry，六个 sha256 靠人同批改 |
| 顶层入口说法打架 | `AGENTS.md` 写「默认入口是 primary agent（康娜/coordinator）」，`GLOSSARY.md` 写 primary＝鲨鱼妹，鲨鱼妹卡写自己是默认入口；而 `role-person-ids.json` 里她仍是 `draft` |
| 两套状态各说各话 | 人物表用 `approved/draft`，绑定表用 `confirmed/pending/retired`；鲨鱼妹一表 draft 一表 confirmed，拉希奥一表 approved 一表 pending |
| 库归属与域对不上 | 露伴是创作域负责人、有独占库和 5 件 studio 技能，却在 `v2-organisation-mapping.md` 写「待建卡、不建 Bot」，绑定表里 `role_id` 又错挂 researcher |

行业对照（Anthropic Agent Skills、Hermes Profile/Toolset）给出的共同答案：**稳定的本体＝人，临时的能力包＝工服，隔离执行体＝subagent**；工具跟能力包走，不跟人走；确定性交给生成器，不靠人记忆同步。

v7 不是推倒重来——`memory-bindings.json` 已是唯一可编辑源、`export-role-registry` 已是生成方向、`output-override` 按条替换——是把这些已在走的方向收口到底。

## Decision

### D1 三个正交维度，取代「职业＝人」

| 维度 | 是什么 | 持有什么 | 不持有 |
|---|---|---|---|
| **注册角色（人）** | 鲨鱼妹／康娜／莱恩／露伴等稳定本体 | 名字、语气、`default_entry`/`top_router`/`project_lead` 标记、Hindsight 库 | 职责正文、工具清单 |
| **工服（能力包）** | 调度／调研／架构／工程／设计／写作／审查 | canon 职责四块、`tools[]`、工作模板、`model_tier` | 名字、人格、记忆 |
| **临时工 subagent** | 穿工服的隔离执行体 | 本回合上下文，只回摘要 | 库、工牌、席位、长期身份 |

**正交规则**：一人可穿多件工服；一件工服可被多人穿、也可被临时工穿；临时工不入库、不占册。
**判断口诀**：会变的是工服，不变的是人；要连续性的挂人，不要的派临时工。两条路都不产生「新人」。

### D2 薄路由 × 工服承载流程 × 默认人格鲨鱼妹

- **顶层路由做薄**：默认 bot／人格＝鲨鱼妹（`ellen_joe`，`default_entry: true` + `top_router: true`，对齐 Hermes 默认 Profile，全局默认不分产品形态）。她只做**判断**：听懂 → 任务类型/域归属 → 派给谁/穿哪件工服 → 收口。**不承载任何具体施工流程，不写"我干/我不干"的白名单**——那是工服的事。
- **流程跟工服走，不跟人走**（本条的核心原则）：每个专项流程是一件工服的能力——工程流（`gold`：开票→施工→审查→发货）属工程工服；创作流（`producer`/`lead-artist`/`director`…）属创作工服；文秘流（`BOOK`）属文秘工服；调度流（`staff`/`fleet`）属调度工服。**谁穿哪件工服就走哪套流程**，与是谁、什么人格无关。
- **人格层只管风味与记忆**：名字、语气、输出风味 ＋ 有无专属 Hindsight 库；不影响任务过程、不决定能干什么活。
- **推翻旧叙事**：v6 里的「鲨鱼妹不施工、工程/调研/评审一律转接、文秘白名单」，以及「康娜不自己动手、再小也派 worker」——这些把"干不干、干什么"焊在人身上的写法**一律改为工服语义**：穿上工程工服就可以施工，不穿才转给穿的人；白名单是工服能力表，不是人物性格。
- **默认人格不妨碍其他角色 bot**：默认只是没点名时的兜底；点名任一注册角色即切到该角色 bot（其人格＋其库）；各角色可穿任意工服，注册角色平权。
- `AGENTS.md`／GLOSSARY／README／各角色卡（OpenBot）里"默认入口＝康娜/coordinator"、primary 档位、以及"某角色不干某活"的白名单表述，随本 ADR 改为薄路由＋工服承载流程的口径。
- **调度权是人身上的属性，不是一种角色类型**：`top_router`（鲨鱼妹）、`project_lead`（康娜＝Kai-vass、莱恩＝Kai-mode、露伴＝创作域）都是字段；`coordinator` 回归为一件工服，谁穿谁会调度。
- **团长＝字段不是档位**（2026-12-07 会长裁定）：康娜、莱恩、岸边露伴三人是团长，头衔只给他们一个**专属领域**，在 bot 里面管理单项目；三人主责工服都是 `coordinator`，且**所有 coordinator 都能按情况穿其他工服调用能力**——不是「只能派活」的固定人设。
- **调度规则**：活有明确域归属 → 递给该域团长；无归属 → 鲨鱼妹自己穿工服上手。不是「能派就派」，先看归谁。
- **记忆隔离**：鲨鱼妹调得动团长但不进团长的库，团长只回摘要。多团长后最大新风险是串库，写权门禁必须先于工服复用上线。
- **`primary` 档位退场**：它既不是人也不是工服，唯一真身「默认入口」已由 `default_entry` 标记承载。

### D3 状态收敛：一个实体、一个状态、一个正本

- **唯一写点**：`adapters/role-person-ids.json` 升格为身份＋状态唯一正本，统一字段 `status`。
- **绑定表降级**：`roles/memory-bindings.json` agents 段删 `status`，只留 `bank_id` + `reason`——它是库绑定事实表，不是身份状态表。不再有第二处状态。
- **统一五态**（按能不能干活排，不按手续排）：

| 状态 | 机械判据 |
|---|---|
| `active` | 有卡＋有 `openbot_agent_id`＋有 `bank_id` |
| `placeholder` | 有卡＋有 agent_id＋`bank_id: null`，reason 标「未建占位」 |
| `pending` | 有卡但无 agent_id／本机无 agent 目录 |
| `draft` | `status: draft` |
| `retired` | 显式 retired，库冻结保留 |

- **逐人落位**（2026-12-07 会长裁定后修正）：康娜/莱恩/鲨鱼妹/露伴＝`active`（鲨鱼妹原 draft 过期作废）；**拉希奥/琼恩/提里奥＝`retired`**（2026-12-07 会长令三人下线待岗：人从在册名单移出、席位 vacant、人物库冻结保留不删；巡检与终审改由临时工穿对应工服承接）；诺兹多姆/可莉＝`retired` 且**补登记进正本**（原正本查无此人，是真 bug）。
- **doctor 改验**「状态与字段自洽」（active 必须有 agent_id＋bank_id 等），不验「两表一致」——确定性校验，不罚人记手续。

### D4 工服与技能映射：工服管技能，人管穿哪件

- **第一原则**：映射是「工服 → 技能」，不是「人 → 技能」。「当前谁在穿」只是事实快照，不写进契约。
- **三层分法**（Anthropic 渐进披露）：底座技能（card-output/principles/kai-handoff/BOOK/harness-audit，常驻）／工服技能（命中才加载）／按需工具（L3，用到才翻）。
- **域专属用叠加包，不造新工服**：创作包＝director+producer+marketing+dna-flywheel＋designer＋writer（露伴团长穿）；巡检包＝incident-response+runbook＋reviewer（琼恩穿）。
- **三个缺口随本 ADR 处理**：`writer` 工服无人在穿；露伴 `role_id=researcher` 与实际职能错配（2026-12-07 会长裁定：**主责工服改 coordinator**——他是创作域的管理者与统筹者，designer／writer／reviewer 是他按情况穿的其他工服，不是他的固定属性）；`reviewer` 两人状态不一（2026-12-07 二人均已下线待岗，终审改由临时工穿 reviewer 工服承接，fresh context 只读）。
- **新门禁**：工服声明的每个 tool 必须在允许清单里，否则报红——防止「能上手但用不了工具」。

### D5 记忆拓扑：库跟人走，工服不留痕

- **一人一库**：库跟注册角色走；工服 `bank_id` 恒 null（设计，不是缺陷）；工服用完即脱不留痕。
- **团长库＝项目记忆**，四层归属重排：康娜库＝Kai-vass；莱恩库＝Kai-mode；公会层并入鲨鱼妹库；用户层 `personal` 不变。人物层并入注册角色库（团长本人就是那个人，库既是项目记忆也是连续体）——四层双射表压成「顶层＋各团长」两层拓扑。
- **创作域从简，复用四层不新增第五层**：作品事实／风格决策／DNA 结论 → `kai-studio`（空壳等迁移）；会长审美偏好 → `personal`；通用创作规范 → 公会库；露伴本人 → `assistant:koichi_araki`（未建占位，暂不写）。占位期不建替代库、不往 Guild 凑合，避免「一人两库」。
- **写权**：单一执笔人保留（露伴提候选 → 莱恩统一写）；判不了 → 不写、留 null，禁止臆造 bank_id。
- **保留不动**：Hindsight 一人一库与可换后端、四层写入判据内核（唯一归属／项目事实不进人物库／退役不删库／候选 7 天／时效三字段）、archive＋hindsight 双引擎、输出覆盖机制。

### D6 组装与指纹：交给生成器

- **11 层 → 三层加载**：L1 目录卡（name+description，常驻）／L2 正文（canon+skin，命中才读）／L3 资源（persona/depth/memory/脚本，用到才翻）。删职能索引层、depth 待补层、双皮重复正文。
- **指纹生成化**：六个 sha256 由 `export-role-registry` 从源生成；doctor 只验「重新生成与仓库一致」（确定性构建），不再验「人有没有记得同批改六处」。
- **编制整套撤销**：删 `occupies_seat`／编制缺口／`on_call→commissioned→dropped` 三态池。临时工＝穿工服的 subagent。
- **门禁收敛为三类**：生成一致性／Schema 结构／隔离与权限。人事手续类检查随模型消失。

### D7 术语收口

`skin` 只指注册角色的名字语气层；工服统一叫 `role key`／能力包；「换皮／双皮一一对应」从规范退掉。一词一义，避免靠 glossary 打通两个同名概念。

### D8 与在役 ADR 的取代关系（逐份点名，避免批准后打架）

本 ADR 不是在空白处落笔。经核对，以下在役 ADR 与 v7 有直接冲突，批准后须按本节处理；未点名的条款继续有效。

| ADR | 现状状态 | 与 v7 的冲突 | 本 ADR 的处理 |
|---|---|---|---|
| **0042** 角色架构 v2.4 双轨 | accepted | 职能命名正本＝`set-kai-mode/agents/` 七份；bot／非 bot 两类形态 | **整体取代**。工服（role key）成为能力正本，bot 类形态由「注册角色＝bot」承载 |
| **0036** 角色层 4+4 | accepted | D1 定 `primary`／`core`／`specialist` 三档 kind；D3 三层投影；D6「再小的修也派 worker、康娜只验收」把人焊在调度上 | **D1、D3 与 D6 取代**（primary 退场、kind 三档改「人／工服／临时工」；D6 的热修例外改工服语义——穿调度工服才派工，穿工程工服直接施工）。D2 的 15k 度量面、D4 preset 形状、D5、D7 与 D8 的其余内容**继续有效**（D8 对 0036 的取代声明仍有效） |
| **0034** 职业/角色/团队三层 | accepted | profession＝canon、role_id↔profession 一一对应 | **D1／D2 取代**：profession 降为工服，role_id 表示注册角色（人），不再一一对应 |
| **0038** 团长模板/class_id | accepted | `class_id`＝职业模板、`role_id`＝人物卡 | **保留并对齐**：本 ADR 沿用其「人物卡 vs 职业模板」分离，class_id 归工服侧、role_id 归人侧 |
| **0035** 普适角色投影 | accepted(草案) | 投影分层（核心进 agent 目录／专家按需） | **保留**：L1/L2/L3 三层加载是加载时机的重述，投影落点规则不变 |
| **0049** 结构解耦/preset v2 | accepted | preset `permissions` 动作面、`access_need` 留在 canon | **保留不动**：与工服 `tools[]` 粒度不同、不得互相翻译（沿用其 D2） |
| **0033** 角色层重建 | accepted | 酒馆冒险团体系、角色子代理 | **保留**：冒险团命名与角色层框架不变，本 ADR 只改内部三维结构 |
| **0039** 跨宿主施工引擎 | accepted | 宿主边界 | **保留不动** |

**取代的写法约定**：被取代的 ADR 保持 accepted 状态与历史文字不变，只在文首补一条演变注指向本 ADR（沿用本仓 ADR-0036／0034 的既有做法）——不重写历史决策、不删旧文件。（2026-12-18：本写法约定由 ADR-0071 D1 取代；完全被取代的 ADR 改 `retired`，正文仍不删。）

## Consequences

### 正面
- 双皮取消、primary 退场、编制撤销、16 条 registry 收敛为「人＋工服」两张表，指纹链与人事手续门禁自然蒸发。
- 默认入口只有一个事实源，AGENTS.md／GLOSSARY／角色卡三处打架消失。
- 状态一处写、确定性校验，漂移从结构上不再可能。
- 工服可组合：加能力加工服、加人注册人，都不用改对方；临时工穿工服即用即毁。

### 代价与风险
- **迁移是一次结构性改动**，不是打补丁：registry、绑定表、角色卡、门禁、术语正本需同一批改，不能分步半改（半改会重现 v6「必须同批」的翻版）。
- **串库**是多团长后的最大新风险：写权门禁必须先于工服复用上线。
- 露伴库、拉希奥 agent 部署、writer 归属三个缺口需在迁移批次内解决，不能留到下一轮。

### 落地顺序（批准后）
1. 给被取代的旧 ADR（0042／0036 D1,D3／0034 D1,D2）文首补演变注，指向本 ADR——不改历史文字、不删文件。
2. 默认入口口径统一为鲨鱼妹、删 primary 档位。**范围经实测全量，不止 AGENTS.md／GLOSSARY**：`AGENTS.md`、`GLOSSARY.md`、`README.md`、`core/skills/gold/SKILL.md`、`core/skills/set-kai-mode/`（SKILL.md 第 3 步＋`references/default-entry.md`／`gap-scan.md`／`setup-qa.md`）。**set-kai-mode 是安装器**——不改它，新装机器仍会写「默认入口＝康娜」，等于白改；验收须实测装后写入内容。ADR（0028/0033/0035/0038）里"唯一对话面＝康娜"是历史决策叙述，保持原样不改。
3. 改 `role-person-ids.json`（升正本、统一 status、补登记退役两人、下线待岗三人）与 `memory-bindings.json`（删 status、修露伴 role_id、占位标注）。
4. **写权门禁必须先到位**（D2 红线）：创作域四层判据入 `memory-bank-policy.md`，「只写自己的库」门禁上线——**先于第 5 步工服复用**。
5. 工服技能映射落表，补三个缺口，加 tool 白名单门禁；至此工服才允许复用。
6. 11 层改三层、指纹生成化、`export-role-registry` 覆盖生成，doctor 收敛为三类（收敛后项数以实测为准，不再是 49）。

> **顺序勘误（2026-12-07 同日，不改变 D1–D8 判据）**：初稿把写权门禁排在末步、又在 D2 写「必须先于工服复用」，自相矛盾；拆片时暴露后按上表重排——门禁（第 4 步）在复用（第 5 步）之前。对应看板卡 T04/T06 的阻塞边已同步加 T05。

### 未决（与本 ADR 无冲突，可并行）
库命名 `agent-30bc9422` 不合规、`assistant:nordrassil` 退役状态落地、`rescue`/`explore` 两姿态无模板。

## References
- `docs/design/2026-12-07-role-architecture-v7-redesign.md`（v6→v7 全量对照）
- `docs/design/2026-12-07-v7-supplement.md`（状态收敛／工服技能／创作域记忆三块方案）
- 被取代／对齐的在役 ADR 见 **D8 取代关系表**（0042 整体、0036 D1/D3、0034 D1/D2 取代；0038/0035/0049/0033/0039 保留）
- Anthropic Agent Skills（渐进披露／Skill vs Subagent）、Hermes Profile/Toolset（连续本体／确定性／工具归属）
