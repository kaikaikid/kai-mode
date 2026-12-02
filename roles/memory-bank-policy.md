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
> 关联：`roles/persona/<role_id>.json` 的 memory 段（谁能写）、`adapters/role-person-ids.json`（人物身份键）、ADR-0042。

## 一、四层结构

| 层 | bank_id | 收什么 | 不收什么 |
| --- | --- | --- | --- |
| 冒险公会层 | `agent-30bc9422` | 跨项目、全员共享：公会宪章、流程规范、协作约定、角色定义、通用技术口径 | 单个项目的施工细节、某人的私事 |
| 项目层 | `kai-mode`、`kai-vass`（项目 id 即 bank_id） | 项目上下文：架构决策、施工单进展、代码位置、项目内约定、踩坑与修复 | 跨项目通用规范（升 公会层）、对某人的关系与性格 |
| 人物仓库层 | `assistant:<person_role_id>` | 只放"关于这个人"：关系、性格、沟通习惯、对某人的约定 | **任何项目事实**（这是项目库被掏空的主因） |
| 用户层 | `personal` | 会长本人的偏好、口径、表达要求、身份背景 | 具体项目事实、其他成员私事 |

`person_role_id` 取 `adapters/role-person-ids.json` 正本键（小写、下划线），不从名字音译，不从皮肤名推。

## 二、写入判据（按序判定，命中即止）

1. **有明确项目归属** → 写该项目库（`kai-mode` / `kai-vass`）。项目库是默认写入目标。
2. **跨项目仍成立，且与具体活无关**（规范、共识、口径、流程）→ 写 冒险公会层。
3. **内容主体是某一人物本身**（关系、性格、约定、沟通偏好）→ 写该人物仓库。判定标准：换一个项目后这句话是否仍然成立且只与该人有关。
4. **主体是会长本人** → 写 `personal`。
5. **无法判定归属** → 不写。留 `bank_id=null` + `status=pending` + `reason`，禁止臆造 bank_id。

## 三、硬约束

- **唯一归属**：一条记忆只进一个库，不做多库复制。需要跨库可见时用检索规则，不用复制。
- **人物仓库红线**：项目事实一律不得进 `assistant:*`。同一事件若同时含项目事实与人物反应，拆两条：项目事实进项目库，人物反应进人物仓库。
- **私人记录不进 Hindsight**：纯私人叙述走 BOOK（`persona.primary.memory.note`：「私人记录走 BOOK，不自动晋升长期记忆」）。
- **写入权**：写库由**后台 job `dream-nightly`**（`scripts/dream.py`，走 Hindsight MCP）承担；
  各角色只提候选（`write_policy=candidate_only`）。`shaman` 是历史兼容的写者标识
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
- **退役不删库**：人物退役时把绑定表 `status` 改为 `retired`，库冻结保留；删除或迁移历史记忆属高危动作，须单独确认。
- 席位空置标 `vacant`，不沿用退役人物身份。

## 六、当前已裁定事项（2026-12-02）

- 康娜统一为 `kona`：依 `role-person-ids.json`（`person_role_id=kona`, `status=approved`），绑 `assistant:kona`，原 `assistant:koichi_araki` 系笔误，岸边露伴独占该库。
- 艾莲·乔身份为 `primary`（非 `designer`，`designer` 在 guild 皮肤下是泰兰德·语风），与私人书记官共用 `assistant:ellen_joe`。
- 可莉已退役：不在 `role-person-ids.json` 正本条目内，绑定表置 `retired`，`engineer` 席位 `vacant`。
- **人格内核文案对齐（会长「都改」裁定）**：`roles/persona/primary.json` 的 `identity_core.identity` 已与 `roles/skins/guild.json` 的 `primary.identity` 逐字统一，`identity_core.version` 与 `persona_version` 同递增至 `1.0.1`。内核基线取酒馆皮措辞是既有判据（`doctor` 的 `persona-layer` 门以 guild 皮为只读基线）；`generic` 皮渲染时取本皮 `identity`（私人书记官），不内联内核正文，故通用皮文案不受影响。
- **表情归属为皮肤（会长「都改」裁定）**：`summary_emoji` 与 `summary_emoji_situational` 的唯一家是皮肤，两皮各留各的主题表情（`guild` 🦈／`generic` 📔），不要求两皮逐角色一致。`doctor` 的 `emoji-derived` 门判据随之改为「同皮内部自洽」：同一张皮内该角色出现的表情必须落在本皮 `summary_emoji` ＋分档表情允许集内；`roles/canon/*.md` 正本不得出现表情字面量，只许引用皮肤给的表情。
