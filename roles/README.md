# roles —— 角色层正本（v8）

v8 是**三层 + 零同步**：核心协议 核心协议一份全员逐字共用，角色指令 角色指令一人一份，
Profile 声明「人 × 运行空间」。层与层之间没有拷贝、没有派生比对——改一处即全局生效。

本文只写**目录契约与渲染口径**。宿主字段与落点的唯一家是 [`adapters/`](../adapters/README.md)；
派活规则的唯一家是 `engine/skills/fleet/SKILL.md`，本目录一句都不复述。
v8 之前的分层（canon × 皮肤 × persona depth）与其对账登记见
[`docs/adr/0036-role-layer-reconcile.md`](../docs/adr/0036-role-layer-reconcile.md)，
那一套的实体文件已于 2026-12-07 移出工作区（归档 `C:/tmp/kai-mode-v7-archive/2026-12-07/`）。

## 一、三层

| 层 | 装什么 | 落点 | 怎么进上下文 |
|---|---|---|---|
| **核心协议** | 输入／信封／输出／总结／真实性／权限／失败处理／无 Skill 回退，八段全 | `core/protocol/agent-core-protocol.md` | 渲染时逐字前置，全员同一份字节 |
| **角色指令** | 这个人的职责四块、边界、工作流、总结措辞 | `roles/role-instructions/<person_role_id>.md` | 按 Profile 的 `role` 取对应一份，逐字前置 |
| **Profile** | 人 × 运行空间：入口、状态目录、沙箱档位、技能授权、记忆读写范围 | `adapters/profiles.json` | 运行期现读，不落拷贝 |

三条硬纪律：

1. **人是唯一运行实体。** 角色不再是「职业模板 + 皮肤」拼出来的合成物，而是一个具体的人 <!-- canon:allow-retired -->
   带一份指令、一份 Profile。`person_role_id` 是唯一稳定标识。
2. **失败关闭。** v8 的唯一入口是 `rolelib.render_v8_prompt(root, profile_id)`；读不到核心协议／
   角色指令／Profile 正本一律抛 `RoleError`，不静默返回空数据。旧入口 `load_canon()` / `load_skin()` /
   `render_depth()` 已随 canon／皮肤／persona 退役整体删除（2026-12-07），调用即 `AttributeError`。
3. **零同步。** 没有「正本与派生物对账」这道工序：核心协议／角色指令改了就是改完了，
   Profile 不复制角色正文，落点只记指纹做校验，不做版本搬运。

## 二、目录

```text
roles/
  README.md                 本文
  role-instructions/<人>.md  五份角色指令：ellen_joe / kona / reinhardt / koichi_araki / snow
  input-contract.md         输入契约唯一家（渲染器逐字前置）
  envelope-header.md        信封规格唯一家（渲染器逐字前置）
  output-contract.md        人读输出唯一家（渲染器逐字前置）
  summary-convention.md     总结体例唯一家（渲染器逐字前置）
  summary-slots.json        按人分装的总结措辞（数据面，v8 收敛为 5 键 / version 5）
  memory-bank-policy.md     记忆写权与窄口子（写者唯一）
  memory-bindings.json      各人 memory.adapter 绑定
  output-routing.md         输出路由
  output-override/          简版输出覆盖层（存在 ENABLED 才生效）
  relationship-card.md      人物关系卡
  presets/<name>.json       框架默认 dispatch preset（项目可用 .ai/presets/ 同名覆盖）
  registry/profile-registry/v1.json  Profile × 核心协议指纹 × 角色指令指纹（生成物，手改即红）
```

已退役、**不要再新建**：`roles/canon/`、`roles/skins/`、`roles/persona/`、`roles/classes/`。
尺子（`scripts/doctor.py`）相关门禁已随之删除或改口径，见 `docs/design/2026-12-07-v8-execution-plan.md` C1。

## 三、角色指令 frontmatter

```yaml
---
person_role_id: ellen_joe
role_instruction_version: 1.0.0
tier: T0
role_type: top_router          # top_router | project_lead | specialist
status: active                 # active | retired
model_tier: strong
effort: high
project_lead: null             # 队长职责绑定的项目 id；无则 null
default_entry: true
top_router: true
summary_emoji: 🦈
---
```

- `status: retired` 是**保留模板**，不是删除：snow 现在就是下线待岗，文件完整保留，
  将来建记忆治理／基础设施维护这类专项角色照它改，把 status 转 active 即启用。
- `role_type: top_router` 全局唯一（ellen_joe）。其余 `project_lead` 按项目域切分职责，
  `specialist` 为专项。
- `tier` / `model_tier` / `effort` 是宿主中立档位，由 Profile 与 `adapters/` 翻译成宿主认的值。
- `summary_emoji` 是总结体例的标记词来源：`emoji-derived` 门按它逐个角色比对
  `roles/summary-slots.json`，改一处必须两处同改。

正文四块标题逐字固定：`## mission`、`## boundaries`、`## workflow`、`## output_contract`，
是渲染器与尺子的解析锚点，不许改名、不许增删、不许换序。
正文里**不许出现宿主专有词**（工具名、配置目录、模型别名）——那些住 `adapters/`；
也**不许复述共享底座**（输入契约／信封／输出／总结体例），那四份由渲染器逐字前置，
抄一份就判红（`spec-shared` 门）。

## 四、Profile（`adapters/profiles.json`）

`schema: kai-profiles/1`。Profile 是**运行空间**，不是角色、不是 Bot：
角色说「这个人负责什么」，Profile 说「这个人跑在哪、能看什么、能写什么」。

关键字段：`profile_id` / `role`（= `person_role_id`）/ `role_instruction` / `status` / `tier` /
`model` / `entry` / `state_dir` / `sandbox` / `skills[]` / `memory{read,write}`。

口径要点（正本在 `profiles.json` 的 `policy` 与 `invariants`，此处不复述判据细节）：

- 一个在岗角色一个 Profile，`state_dir` 互不相同——共用即串状态。
- `status: retired` 不开放入口、不派活、不投影（snow 现阶段如此）。
- `memory.write` 不得超过 `roles/memory-bank-policy.md` §十 写权门禁授予的范围。
- `skills[]` 是授权集合，不改变身份；加载与否都走核心协议的无 Skill 回退。

现役五条：

| profile_id | role | status | tier | 入口 |
|---|---|---|---|---|
| shark | ellen_joe | active | T0 | 全局唯一默认入口 |
| kona | kona | active | T1 | 主线工程项目入口 |
| reinhardt | reinhardt | active | T1 | 框架单仓与本机管理入口 |
| araki | koichi_araki | active | T1 | 创作域入口 |
| snow | snow | retired | T1 | 无（模板保留） |

## 五、共享底座（四块，只许一个家）

`input-contract.md` / `envelope-header.md` / `output-contract.md` / `summary-convention.md`
由渲染器按固定顺序逐字前置进每一份提示词。子代理没有读仓工具，
「规格在某文件里」这种指针在提示词里等于不存在——所以必须逐字带上，且**不许在角色指令里再抄一份**。

常驻层排列顺序（组装点 `rolelib.render_v8_prompt()`）：

`指纹注释 → 核心协议 → 本角色总结措辞 → 输入契约 → 信封规格 → 输出契约 → 角色指令`

改这个顺序要连四块共享底座里那句「渲染器在……逐字前置本块」一起改。

`summary-slots.json` 是**按人**分装的总结措辞（v8 五键，`version: 5`），不再按 v7 功能角色分装；
`former_functional_role` 字段保留旧来源只为追溯，不参与任何渲染。

## 六、渲染与校验（`scripts/render-roles.py`）

v8 不再有写盘渲染：没有 `render` / `bootstrap` / `--target` / `--host`，产物只现读现拼。

```bash
python scripts/render-roles.py validate              # 校验三层契约（rc=0 即通过）
python scripts/render-roles.py profiles              # 列出可用 Profile
python scripts/render-roles.py prompt --profile shark  # 现读拼装某人的完整提示词
```

- `validate` 的通过文案：`v8 角色层契约通过：核心协议 1 份 × 角色指令 5 份 × Profile 5 条`。
- `prompt` 首行是指纹注释：
  `<!-- kai-v8 profile=<pid> role=<role> core_protocol_sha256=<64hex> role_instruction_sha256=<64hex> source=<path> -->`，
  `landing-compare` 门按这行比对落点是否与正本一致。
- 装机写盘由宿主机命令腿承担（ADR-0035 / 0039），本仓不再产出 agent 定义文件。

## 七、契约登记（`roles/registry/profile-registry/v1.json`）

由 `scripts/export-role-registry.py` 现读核心协议 + `role-instructions/` + `adapters/profiles.json` 生成，
唯一导出入口，只读 JSON：Profile × 核心协议指纹 × 角色指令指纹。
手改即红（`role-registry` 门）。重导命令：

```bash
python scripts/export-role-registry.py --root . --out roles/registry
```

## 八、dispatch preset

任务侧组合（一对多）：框架默认 `roles/presets/*.json`，项目覆盖 `<项目>/.ai/presets/*.json`，
解析顺序 `项目 → 框架 → 缺件`，未知 preset 报缺件、不猜默认。
schema 为 `kai-dispatch-preset/2`；`roles` 必须是非空数组，`reviewer` 只能单独成 preset，
`coordinator` / v7 职业名一律拒绝（`validate_preset` 严格模式，未知字段拒绝）。

## 九、记忆

长期记忆与治理台账只有一个写者，见 [`roles/memory-bank-policy.md`](memory-bank-policy.md)。
角色指令与 Profile 只读：改它们需用户批准并升 `role_instruction_version`，禁止覆盖旧版。
`roles/persona/` 已退役，`memory.adapter` 由 `roles/memory-bindings.json` 承接；
`scripts/role-memory.py` 只留历史数据兼容读，不再有新读写入口。

## 十、公共约束

- **P1 表达边界**：角色保持专业直述，面向用户的白话翻译归 top_router（ellen_joe）。
- **P2 输出契约**：人读输出见 `output-contract.md`；简单优先文字，组合呈现时每种载体须有独立价值。
- **P3 信封与证据**：信封头三行与 claims 四类见 `envelope-header.md` 与 `docs/schema.md`；
  `fact` 必带 `evidence_refs`（URI 真实可访问）；执行状态不自写，只引用内核事件。
- **P4 红线与权限边界**：住 `input-contract.md`，渲染器逐字前置入每份提示词。
- **P5 项目上下文**：角色指令不写死项目专名，只留指针。
