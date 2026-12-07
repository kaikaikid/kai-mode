---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_1f1e4a1cedf311f1961f525400f8a581
    ReservedCode1: bEuMSTh2kk0plgqlrBUruV1rywcbyvLzXmrqLs6kNH5iyIimWukDze9ahMWuSvBLejDuraNhVOp7pDzXWbVgccwAUDmr7WQbSWT56Bj1ssX/n9E24Pm+IOk0vVkcuDaa4U1jFyBNnMbfArqUvQDUzHsE3op/6VA1QSqaCBrvuie9Tmhuk1+v9mQk+J0=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_1f1e4a1cedf311f1961f525400f8a581
    ReservedCode2: bEuMSTh2kk0plgqlrBUruV1rywcbyvLzXmrqLs6kNH5iyIimWukDze9ahMWuSvBLejDuraNhVOp7pDzXWbVgccwAUDmr7WQbSWT56Bj1ssX/n9E24Pm+IOk0vVkcuDaa4U1jFyBNnMbfArqUvQDUzHsE3op/6VA1QSqaCBrvuie9Tmhuk1+v9mQk+J0=
---

# 记忆 bank 划分口径（唯一家）

> 本文件是 Hindsight bank 归属与写入判据的唯一正本。
> 绑定表 `roles/memory-bindings.json` 只记「谁绑哪个库」，判据以本文件为准；
> 二者冲突时改绑定表，不改本文件的口径除非会长裁定。
> **人物身份与状态**在 `adapters/role-person-ids.json`（唯一写点，ADR-0053 D3）：绑定表不再自持 status。
> 关联：角色指令 `roles/role-instructions/<person_id>.md` 的「身份」段（记忆内核与边界）、`adapters/role-person-ids.json`（人物身份键）、ADR-0042、ADR-0053。
> （v7 的 `roles/persona/<role_id>.json` memory 段已随 v8 退役；接口声明改由 `roles/memory-bindings.json` 承接。）

## 一、四层结构

| 层 | bank_id | 收什么 | 不收什么 |
| --- | --- | --- | --- |
| 冒险公会层 | `agent-30bc9422` | 跨项目、全员共享：公会宪章、流程规范、协作约定、角色定义、通用技术口径 | 单个项目的施工细节、某人的私事 |
| 项目层 | `kai-mode`、`kai-studio`（项目 id 即 bank_id） | 项目上下文：架构决策、施工单进展、代码位置、项目内约定、踩坑与修复 | 跨项目通用规范（升 公会层）、对某人的关系与性格 |
| 人物仓库层 | `assistant:<person_role_id>` | 只放"关于这个人"：关系、性格、沟通习惯、对某人的约定 | **任何项目事实**（这是项目库被掏空的主因） |
| 用户层 | `personal` | 会长本人的偏好、口径、表达要求、身份背景 | 具体项目事实、其他成员私事 |

`person_role_id` 取 `adapters/role-person-ids.json` 正本键（小写、下划线），不从名字音译，不从皮肤名推。

## 二、写入判据（按序判定，命中即止）

1. **有明确项目归属** → 写该项目库（`kai-mode` / `kai-studio`）。项目库是默认写入目标。
2. **跨项目仍成立，且与具体活无关**（规范、共识、口径、流程）→ 写 冒险公会层。
3. **内容主体是某一人物本身**（关系、性格、约定、沟通偏好）→ 写该人物仓库。判定标准：换一个项目后这句话是否仍然成立且只与该人有关。
4. **主体是会长本人** → 写 `personal`。
5. **无法判定归属** → 不写。留 `bank_id=null` + `status=pending` + `reason`，禁止臆造 bank_id。

## 三、硬约束

- **唯一归属**：一条记忆只进一个库，不做多库复制。需要跨库可见时用检索规则，不用复制。
- **人物仓库红线**：项目事实一律不得进 `assistant:*`。同一事件若同时含项目事实与人物反应，拆两条：项目事实进项目库，人物反应进人物仓库。
- **私人记录不进 Hindsight**：纯私人叙述走 BOOK（`persona.primary.memory.note`：「私人记录走 BOOK，不自动晋升长期记忆」）。
- **写入权**：写库由**后台 job `dream-nightly`**（`scripts/dream.py`，走 Hindsight MCP）承担；
  其余情形各角色只提候选（`write_policy=candidate_only`）。**唯一的立即写入窄口子**见 §七：
  会长亲口讲的纠正、明确偏好、明确约定，以及本人人物库里关于她／他自己的互动，允许直接写；
  项目库与公会库仍只提候选。`shaman` 是历史兼容的写者标识
  （`engine/memory/archive/` 下的旧账本仍保留该写者契约，仅作历史兼容），
  不再代表某个在编角色。
- **职业模板不绑库**：`canon` 的 7 个 `role_id` 是职业模板不是人物，`registry` 中 `memory.bank_id` 恒为 `null`（`status=unbound`），不得把某人私库挂到公共职业模板上。
- **皮肤不另开库**：同一角色在不同皮肤下的名字共用一个人物仓库。`primary` 在 `guild` 皮肤叫艾莲·乔、在 `generic` 皮肤叫私人书记官，**共用一个库 `assistant:ellen_joe`**，不为皮肤新建 bank。
- **一个角色两个面**：`generic` 面的「私人书记官」不是第二个角色，是同一个 `primary` 的产品发布面。同一 persona、同一记忆连续体、同一 bank；随皮肤变的只有**名字与语气**，不变的是**职能、边界、对会长的称呼（会长）、记录口径（用本人话、不装公文体）**。记忆连续性不按皮肤切分——在 guild 面记下的约定，在 generic 面同样有效，反之亦然。对外交付文本一律用当前皮肤的名字，两个名字不得在同一份交付里混用。

## 四、检索规则

开工按层取，不全库扫：

1. 当前项目库（有项目归属时）
2. 冒险公会层（常读）
3. 本人人物仓库
4. 用户层（涉及会长偏好时）

`shared_read` 只表达"默认可读范围"，不表达"写入目的地"。读得到不等于该往那里写。

## 五、命名与退役

- 人物库命名：`assistant:<person_role_id>`，与 `role-person-ids.json` 一一对应，一人一库。
- 项目库命名：直接用项目 id，不写 `project:` 前缀（历史兼容）。
- **退役不删库**：人物退役（下线待岗）时在 `adapters/role-person-ids.json` 把 `status` 改为 `retired`，
  绑定表 `bank_id` 置 `null` 并记 reason，**库冻结保留不删**；删除或迁移历史记忆属高危动作，须单独确认。
- 席位空置标 `vacant`，不沿用退役人物身份。
- **退役者的库仍在 person 层**：`layers.person.bank_ids` 保留冻结库；人在不在册看正本 `status`，不看本表。

## 六、当前已裁定事项（2026-12-02）

- 康娜统一为 `kona`：依 `role-person-ids.json`（`person_role_id=kona`, `status=active`），绑 `assistant:kona`，原 `assistant:koichi_araki` 系笔误，岸边露伴独占该库。
- 艾莲·乔身份为 `primary`（非 `designer`，`designer` 在 guild 皮肤下是泰兰德·语风），与私人书记官共用 `assistant:ellen_joe`。
- 可莉已退役并补登记进正本（`status=retired`），`engineer` 席位 `vacant`。
- 2026-12-07 会长裁定：拉希奥、琼恩、提里奥**下线待岗**（`status=retired`），席位 `vacant`，
  人物库冻结保留不删；其活改由临时工穿对应工服承接（临时工不入库、不占册、只回摘要）。

## 七、写入时机分级与分层写权（2026-12-04）

划分线只有一条：**会长亲口明确讲的，还是系统后面推断的。**

| 类别 | 判定 | 写入方式 |
|---|---|---|
| 纠正 | 「以后叫我老板」「不是这样，是那样」 | **立即写入**，绕过候选，下一次行为即生效 |
| 明确偏好 | 「我不吃香菜」「我喜欢短一点」 | **立即写入** |
| 明确约定／时间约束 | 「周五之前别找我」「下周三要交稿」 | **立即写入** |
| 重要时刻判定 | 系统认为「这可能是个重要节点」 | 先候选 |
| 未完成话题 | 系统认为「这事好像还没完」 | 先候选 |
| 状态／情绪推测 | 系统认为「最近老提加班，大概压力大」 | 先候选，且默认不写 |
| 重复模式 | 系统统计出「他每次都要求 X」 | 先候选 |

**候选的处理规则：**

- 不在对话中打断。候选先落库，不改行为、不进关系卡。
- 会话结束一次性列出，不超过 3 条，口头一句确认即可，不逐条问。
- 未确认的候选默认 7 天后自动丢弃，不反复打扰、不累积。
- **敏感信息优先级最高**（隐私、健康、财务、他人信息）：无论亲口还是推断，一律先问会长，不得因属「亲口说的」就直接写。
- 立即写也必须保留旧版本与回滚点；试点期新写入统一打标 `source=persona-pilot`，便于回滚时按标记收敛。

**分层写权（窄口子，不是全面放开）：**

| 范围 | 权限 |
|---|---|
| `personal` 层：会长亲口说的纠正与偏好 | 允许直接写 |
| 本人人物库 `assistant:<person_role_id>`：关于她／他自己的互动 | 允许直接写 |
| 项目库 `kai-mode` / `kai-studio` | 仍只提候选 |
| 公会库 `agent-30bc9422` | 仍只提候选 |

理由一句话：私人侧求快，慢半拍纠正就不生效；项目与公会侧求稳，错一条会影响全团。
「忘掉这个」是唯一的高优先级立即动作：立即从可用记忆与关系卡移除，后台只留不可召回的审计记录。

## 八、偏好时效三字段（2026-12-04）

每条偏好／约定除正文外带三个字段：

| 字段 | 取值 | 说明 |
|---|---|---|
| `scope` | `global` / `context` / `temporary` | 生效范围 |
| `context` | `work` / `home` / `health` | 场景限定，可空 |
| `expires_at` | 时间戳或空 | `temporary` 必填 |

**scope 判定从会长措辞取，不靠模型猜：**

| 措辞 | scope | 附加 |
|---|---|---|
| 时间窗（今天／这周／这阵子／这几天／最近在） | `temporary` | `expires_at` 必填：「今天」取当日 23:59，「这周」取当周周日 |
| 场景限定（上班时／在家／健身时／冬天） | `context` | 记 `context` |
| 无限定 | `global` | — |
| 时间窗与场景同时出现 | `temporary` 优先 | `context` 一并记录，到期自动降级为 `context` 条 |

判断不了就不猜：按 `global` 写入并标「未限定时效」。

**优先级与冲突：** 生效中的 `temporary` > 当前场景 `context` > `global`；同范围最近明确表达优先；过期项退出关系卡与召回，只留历史。冲突时新旧两条都留，`superseded_by` 指向新条目；过期读取时按 `expires_at` 过滤，不跑定时清理任务。

**召回联动：** `global` 参与常规召回；`context` 仅场景命中时召回；`temporary` 不写入长期召回索引。

**关系卡接入：** 只注入「当前生效＋当前场景」的条目，字段结构与裁剪规则见 `roles/relationship-card.md`。
- **人格内核并入角色指令（v8）**：人物是谁、什么脾气、什么能做什么不许做，统一写在角色指令 `roles/role-instructions/<person_id>.md` 的「身份」与「禁止事项」段；v7 的皮肤层（`roles/skins`）与人格正本（`roles/persona`）已退役归档，不再作为只读基线，换皮不换底座的旧口径随之作废。
- **表情跟随角色指令（v8）**：`summary_emoji` 与 `summary_emoji_situational` 的唯一家是角色指令的 frontmatter／正文，一人一套，不要求全员一致；角色指令正文不得出现表情字面量，只许引用 frontmatter 给的键。`doctor` 的 `emoji-derived` 门按此判据校验。

## 九、创作域写入判据（2026-12-07，ADR-0053 D5）

创作域**不新增第五层**——复用上面四层。判据跟通用四层一致，只是把创作特有的东西点名：

| 内容 | 写哪 | 判据 |
|---|---|---|
| 作品事实、风格决策、DNA 结论 | 项目库 `kai-studio` | 换个人做这个项目，这句话仍成立 → 项目层 |
| 会长的审美偏好（「我更喜欢冷色」这类） | 用户库 `personal` | 主体是会长本人 → 用户层 |
| 通用创作规范（跨项目都成立的口径） | 冒险公会层 `agent-30bc9422` | 与具体作品无关 → 公会层 |
| 露伴本人的关系、性格、创作习惯 | 人物仓库 `assistant:koichi_araki` | 只与该人有关 → 人物层 |

**占位期规则**（露伴本人库尚未建）：占位期内**不建替代库、不往公会层凑合**——
宁可判不了留 `bank_id=null` + reason，也不为了「有地方写」而违反一人一库。
「一人两库」比「暂时没地方写」更糟：串库从这里开始。

## 十、写权门禁（2026-12-07，ADR-0053 D2 红线）

**只写自己的库。** 这条先于工服复用上线——多团长＋工服可串用之后，
最大风险不再是「谁干不了活」，而是**写到别人的库里去了**。

- 每个注册角色只有**一个可写目标**：他自己的人物仓库 `assistant:<person_role_id>`，
  外加按 §二 判据落到的项目库／公会库／用户库——但**人物仓库只写关于他自己的事**。
- 工服**不持写权**：`bank_id` 恒 null。穿哪件工服都不改变写权归属——
  露伴穿 `designer` 工服写进 `assistant:koichi_araki`，穿 `coordinator` 工服也一样。
- **临时工不写库**：临时工穿工服干活，本回合上下文即用即毁，只回摘要。
  它没有人物仓库，也没有写入权——这是「临时工不入库」在写权上的含义。
- **单一执笔人保留**：创作域由露伴提候选、莱恩统一写（记忆治理归口）。
  露伴不直接 commit 长期记忆。
- 判不了归属 → 不写，留 `bank_id=null` + reason，禁止臆造 bank_id。
- 退役待岗者的库冻结保留，但**谁都不再往里写**——冻结是只读的。

## 十一、记忆质量验收（2026-12-04，ADR-0049 D11）

### 十一.1 常驻预算：摘要优先

进系统提示的只放摘要（一条一句 + 指针），正文按需召回。单库常驻上限 12 条，
超出按 `updated_at` 最旧的转冷存——不是删（见九.3）。

脚本落点：`scripts/dream.py` 的 `RESIDENT_MAX_PER_BANK = 12` 与 `apply_resident_budget()`；
`candidates` 子命令把它写进产出的 `resident_budget{max_per_bank,kept,dropped}`——
超出条数必须报出来，不许静默丢弃。

### 十一.2 数据分治：写之前先问「这是什么」

| 内容 | 落哪 |
|---|---|
| 语义记忆（口径、关系、偏好、项目事实） | Hindsight 对应 bank |
| 精确数字与状态（读数、版本、进度、票号） | `handoff/60-board/` |
| 任务恢复（做到哪、下一步、卡点） | `handoff/10-session/` |
| 权威规范（不许凭记忆改的） | `docs/adr/`、`docs/`、`roles/*.md` |

**红线：handoff 里的东西不进 bank；bank 里的东西不复制进 handoff（只引用）。**

执行面：`dream.py` 的 `validate_item()` 对 `origin=handoff-conclusion` 默认判拒，
只有人看过加 `write --allow-handoff` 才放行；`run` 子命令不透传该开关，批量路径永远关着。

### 十一.3 过期不删除，只标

被新事实取代的条目写 `superseded_by=<新条目>`，正文保留、不再主动召回。
只有「忘掉这个」才真删（只留不可召回的审计记录）。默认不删——删了才发现要用，是这本账最常见的亏。

### 十一.4 分层用模型

候选生成、去重、摘要压缩走 light 档；冲突判断、关系推理、跨库归位走 strong 档。
理由：批量提取用强模型是浪费，冲突判断用弱模型必出错。

### 十一.5 验收口径

doctor 的 `memory-quality` 项只判可判定项（bank↔layer 双射、canon 的 bank_id 恒 null、
本节的四小节在），不做语义评分——语义好坏脚本判不了，硬判只会逼出一堆白名单。

另判（2026-12-04 补，W6）：§七 的六类枚举与「立即写入／先候选」两侧都在；
`dream.py` 的档位只认 `light`／`strong` 抽象名（不许写死模型）、`ESCALATE_SCORE` 在 (0,1)
开区间、`RESIDENT_MAX_PER_BANK` 在 1~50、`tier_for_conflict`／`write_channel`／
`apply_resident_budget` 三个函数在——都是「有人改一行就能悄悄取消窄口」的位置。

