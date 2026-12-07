# v7 补充方案：状态收敛 · 工服技能映射 · 创作域记忆 · 角色卡限制归位

> 2026-12-07 · 配套 `2026-12-07-role-architecture-v7-redesign.md` · draft，供 ADR 引用，未改任何配置  
> 本稿只写"怎么定"，不写"已经改了"。开哥本轮拍板五条：露伴库占位 / 默认入口唯一＝鲨鱼妹 / 两套状态收敛 / kai-studio 空壳等迁移 / 创作域记忆从简。

## 一、状态收敛：一个实体、一个状态、一个正本

### 诊断

两套状态说的根本不是一件事：

| 现在的表                                  | 字段                                  | 其实在说              |
| ------------------------------------- | ----------------------------------- | ----------------- |
| `adapters/role-person-ids.json`       | `approved` / `draft`                | 人物卡批没批（身份层）       |
| `roles/memory-bindings.json` agents 段 | `confirmed` / `pending` / `retired` | agent＋库部署齐没齐（运行层） |

一个人两个字段、两个写点，必然漂移。活证据：鲨鱼妹在身份表是 `draft`、在绑定表是 `confirmed`，而她实际已经是顶层默认入口——`draft` 是过期残留。

### 收敛决定

- **唯一写点**：`adapters/role-person-ids.json` 升格为身份＋状态的唯一正本，统一字段 `status`。
- **绑定表降级**：`roles/memory-bindings.json` 的 agents 段**删掉 `status`**，只保留 `bank_id` 和 `reason`——它是"这个人的库绑到哪"的事实表，不是身份状态表。
- **不再有第二处状态**，漂移从结构上消失，不靠门禁罚人记。

### 统一五态（按"能不能干活"排，不按手续排）

| 状态            | 大白话        | 机械判据                                         |
| ------------- | ---------- | -------------------------------------------- |
| `active`      | 在岗，全齐      | 有卡＋有 `openbot_agent_id`＋有 `bank_id`          |
| `placeholder` | 身份在册，库占位没建 | 有卡＋有 agent_id＋`bank_id: null`，reason 标"未建占位" |
| `pending`     | 批了但缺件      | 有卡但无 agent_id／本机无 agent 目录                   |
| `draft`       | 卡还没批       | `status: draft`                              |
| `retired`     | 退役，库冻结保留   | 显式 `retired`，库不删                             |

### 逐人落位（9 人，含两个补登记）

| 人                 | 现身份表     | 现绑定表      | 收敛后           | 理由                     |
| ----------------- | -------- | --------- | ------------- | ---------------------- |
| 康娜 kona           | approved | confirmed | `active`      | 卡＋agent＋库全齐            |
| 莱恩 reinhardt      | approved | confirmed | `active`      | 全齐，兼记忆治理归口             |
| 鲨鱼妹 ellen_joe     | draft    | confirmed | `active`      | 顶层默认入口已实跑，`draft` 过期作废 |
| 琼恩 snow           | approved | confirmed | `retired`     | **2026-12-07 下线待岗**：席位 vacant、库冻结保留；巡检改临时工穿工服 |
| 岸边露伴 koichi_araki | approved | confirmed | `active`      | 2026-12-07 裁定：主责工服 coordinator（创作域团长） |
| 拉希奥 wrathion      | approved | pending   | `retired`     | **2026-12-07 下线待岗**：席位 vacant、库冻结保留；架构改临时工穿工服 |
| 提里奥 tirion        | draft    | （无）       | `retired`     | **2026-12-07 下线待岗**：从未部署、无库 |
| 诺兹多姆 nordrassil   | 正本里没有    | retired   | `retired`     | 补进正本，库冻结保留             |
| 可莉                | 正本里没有    | retired   | `retired`     | 补进正本，库冻结保留             |

> 补登记这两人是修一个真 bug：现在绑定表说"退役"，正本却查无此人。收敛后正本覆盖全部在册／退役实体。

### 顶层默认入口的裁决（单独记死）

**默认入口＝鲨鱼妹，全局唯一，其他都是过期口径。** 实测散落面不止两处：`AGENTS.md:69`、`GLOSSARY.md`、`README.md:30/98`、`core/skills/gold/SKILL.md:12`、`core/skills/set-kai-mode/`（SKILL.md 第 3 步＋`references/default-entry.md`／`gap-scan.md`／`setup-qa.md`）。**set-kai-mode 是安装器**——不改它，新装机器仍写"默认入口＝康娜"，等于白改；验收须实测装后写入内容。ADR（0028/0033/0035/0038）里"唯一对话面＝康娜"是历史决策叙述，保持原样不改。本稿不动文件。

### doctor 怎么验

不再验"两表状态一致"（只有一个状态了），改验**状态与字段自洽**：

- `active` 必须有 agent_id＋bank_id；
- `placeholder` 必须 `bank_id: null` 且 reason 含"占位"；
- `pending` 必须缺 agent_id 或标未部署；
- `retired` 必须带库冻结标记。  
  违反即红。这是确定性校验，不是手续检查。

---

## 二、工服与技能映射：工服管技能，人管穿哪件

### 第一原则

**映射是"工服 → 技能"，不是"人 → 技能"。** 人是运行时决定穿哪件工服，不写死在契约里。下表的"当前谁在穿"只是事实快照，不是绑定关系——换人穿不改工服，这正是 v7 要的可组合。

### 三层分法（按 Anthropic 渐进披露）

**底座技能（常驻，不属于任何工服，谁穿都带着）**  
`card-output`（输出格式）、`principles`（沟通原则）、`kai-handoff`（交接）、`BOOK`（私人记录）、`harness-audit`（判据体检）。

**工服技能（命中这件工服才加载）**

| 工服               | 核心技能                                                                                                   | 控制面                              | 当前谁在穿                   | 备注                  |
| ---------------- | ------------------------------------------------------------------------------------------------------ | -------------------------------- | ----------------------- | ------------------- |
| `coordinator` 调度 | gold, staff, elite-team-intake, sharpen, kai-boom-idea-log                                             | fleet, set/upgrade/kai-mode-sync | 康娜、莱恩、鲨鱼妹               | fleet 是控制面命令，不是对话技能 |
| `researcher` 调研  | how, why, pk, 检索类                                                                                      | —                                | （错挂露伴名下）                | 见下方缺口               |
| `architect` 架构   | codebase-design, domain-modeling, diagnosing-bugs                                                      | —                                | 拉希奥（class_id=architect） | 恢复常驻后待部署            |
| `engineer` 工程    | tdd, code-review, implementing-plans, diagnosing-bugs, pr, prototype                                   | fleet                            | 莱恩（class_id=engineer）   | 施工交子会话，不在此对话面       |
| `designer` 设计    | lead-artist, design-critique, design-handoff, alt-text, accessibility-audit, prototype-demo, astryx-ui | —                                | 岸边露伴（造境艺术家）             | 创作域主力工服             |
| `writer` 写作      | lead-writer, writing-*, to-spec, writing-for-agents                                                    | —                                | 无人在穿                    | 缺口见下                |
| `reviewer` 审查    | final-review, security-review-desk, code-review                                                        | —                                | 琼恩、提里奥(draft)           | 必须 fresh context 只读 |

**按需工具（L3，用到才翻）**：CLI 四个（fleet/kai 等）＋ MCP 两个（hindsight、magpie-artifacts）＋ 38 项技能里的只读分析件（pk/how/why）。工具跟着工服启用，用完归还。

### 域专属叠加包（工服可组合，不必加新工服）

一个团长穿"基础工服＋域专属包"，而不是给每个域造一件新工服：

- **创作域包（露伴团长）**：`director`、`producer`、`marketing`、`dna-flywheel` ＋ designer ＋ writer
- **巡检域包（琼恩）**：`incident-response`、`runbook` ＋ reviewer（只读）

### 三个缺口（收敛时处理，本稿只记不改）

1. `writer` 工服无人在穿——写作技能有，但正本里没有对应 approved agent。
2. `researcher` 错挂在露伴名下——露伴实际是**创作域管理者兼团长**，2026-12-07 会长裁定主责工服改 `coordinator`（designer／writer／reviewer 是他按情况穿的其他工服）；researcher 归还调研域。
3. `reviewer` 两人且状态不一——2026-12-07 二人均下线待岗（retired），终审改由临时工穿 reviewer 工服承接，fresh context 只读。

### 门禁加一条

工服声明的每个技能／工具必须在允许清单里，否则报红——防止"能上手但用不了工具"。归属人字段不进门禁（它只是快照，不该被锁死）。

---

## 三、创作域记忆分层：复用现有四层，不新增第五层

### 诊断

露伴库占位未建，创作事实没有明确落点；人物库明确"拒收任何项目／作品事实"，而项目库目前只有空的 `kai-studio`。与其加一层，不如把现成空壳用起来。

### 方案（四层，各归各的）

| 内容                    | 写到哪                                | 判据            |
| --------------------- | ---------------------------------- | ------------- |
| 作品事实、委托进度、风格决策、DNA 结论 | `kai-studio`（作品库，空壳正好等迁移）          | 关于"这次创作／这个作品" |
| 会长审美偏好、创作主权决策         | `personal`                         | 主体是会长         |
| 通用创作规范（跨作品成立）         | `agent-30bc9422`（公会库）              | 跨作品、与具体活无关    |
| 露伴本人（性格、沟通、习惯）        | `assistant:koichi_araki`（占位，未建暂不写） | 主体是露伴本人       |

### 占位期怎么处理（关键）

- 库未建期间，露伴的**个人记忆不建替代库、不写 Guild 凑合**——宁可暂时不写，等占位库落地再写。这样"一人一库"不破，也不会出现"一个人两个库"。
- 作品事实照常写 `kai-studio`——它已存在，只是空，正是等迁移的落点。
- 三条判据判不了 → 不写，留 null，禁止臆造。

### 写权（沿用现状，不新增执笔人）

露伴提候选 → 莱恩统一写（记忆治理归口）。多团长并发写必撞车（Letta 的 last-writer-wins 坑），单一执笔人继续守。

### 为什么这样最简单

不加第五层、不新建库、不改双引擎；只是给已有的 `kai-studio` 空壳一个明确用途，再给创作内容三条写入判据。等 kai-studio 迁移完成，作品事实自然有家，无需二次搬家。

---

## 四、角色卡限制归位表（2026-12-07 已落地）

### 归位判据

| 判据                             | 归属                                                                                           |
| ------------------------------ | -------------------------------------------------------------------------------------------- |
| 谁穿都一样（红线、权限、记忆写权、私人记录分工）       | 工服底座：`roles/input-contract.md` 的「红线与权限边界」段，渲染器逐字前置，canon 不许再抄（doctor `spec-shared` 门 + 测例双钉） |
| 只有某件工服才有的干法（只判不修、只出方案、不代替工程实现） | 该工服 canon 的 boundaries——已在，不重写                                                               |
| 只对某个人成立（域归属、职权范围、专属库、谁拍板）      | 人物层：OpenBot 角色卡                                                                              |
| 跨域分工（这个域归谁）                    | 人物层：角色卡写「我的域」＋ 指向别人                                                                          |

### 逐条落点

| 原限制（写在角色卡上）                 | 旧归属                             | 现落点                                                       |
| --------------------------- | ------------------------------- | --------------------------------------------------------- |
| 「不越红线：花钱／对外发布／不可逆／删未提交」     | 逐张角色卡各写一遍                       | 底座 `roles/input-contract.md`；角色卡只留「先报会长」                  |
| 「不写团队正本、不改权限与预算」            | 逐张角色卡各写一遍                       | 底座；角色卡只留「治理归莱恩」这类具体归属                                     |
| 「不写长期记忆，只提候选」               | coordinator／primary／writer 各写一遍 | 底座；`writer.md` 的 `shaman` 悬空值改「记忆治理归口」                    |
| 「不自动记录闲聊、不建私人日记」            | 露伴／琼恩各写一遍                       | 底座；`primary`（文秘工服）的署名与代笔要求留在自己 canon                      |
| 「只判不修」「只出方案」「不代替工程实现」       | 提里奥／拉希奥／露伴重述工服正文                | 指回 `roles/canon/reviewer.md`／`architect.md`／`designer.md` |
| 「再小的修也派 worker、只验收收口」       | 康娜这个人的身份限制                      | 改工服语义：穿调度工服才派工，穿工程工服直接施工（ADR-0053 D2）                     |
| 「不碰项目代码、项目票、fleet run、施工收口」 | 露伴的身份限制                         | 拆两半：实现部分指回 `designer.md`，域归属留人物层                          |
| 琼恩的巡检口径、莱恩的单仓管辖范围           | 人物层                             | 保留（人物特有）                                                  |

### 露伴的工服组合（不新建创作工服）

按开哥裁定：**不造新工服**，创作流程靠工服串联。2026-12-07 进一步定案：露伴是**团长**（专属领域＝创作域，在 bot 内管理该单项目），主责工服 `coordinator`，并按情况穿 `designer`／`writer`／`reviewer`；**所有 coordinator 都能按情况穿其他工服调用能力**，不是「只能派活」的固定人设；  
`producer`／`lead-writer`／`lead-artist`／`director`／`marketing`／`design-critique`／`design-handoff`／`prototype-demo`／`alt-text` 是工服技能，按需加载。  
绑定表 `role_id` 记主责工服 `coordinator`；完整组合属人物层事实快照，记在 `adapters/openbot/agents/koichi_araki.md`，不进契约（ADR-0053 D4 第一原则）。

### 已知未收口

`adapters/openbot/agents/kona.md` 内嵌的 canon 四块是**人格化副本**（`康娜` 替 `本角色`），本轮已逐处同步新语义，但仍是手抄——自动注入待 ADR-0053 D6 第 6 步组装点收敛。

---

## 五、本稿未决／下一步

1. 三块都需进 ADR 才能动配置：状态字段合并与正本升格、工服技能映射（含三个缺口）、创作域四层判据。
2. 默认入口散落 6 处文件（含 set-kai-mode 安装器及其 3 个 references），随 ADR-0053 一并改，本稿未碰；ADR 历史叙述保持原样。；
3. 待定延续：库命名 `agent-30bc9422` 不合规、`assistant:nordrassil` 退役状态落地、rescue/explore 两姿态无模板——与本稿无冲突，可并行。
4. 本稿三个缺口已随 ADR-0053 全部落地（看板卡 T03，2026-12-07）：露伴 `role_id` 由 `researcher` 改 `coordinator`（第四节）；`writer` 工服已有人穿（露伴文学线）；`reviewer` 两人均下线待岗，终审改临时工承接。

