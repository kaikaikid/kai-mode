---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_1da7de77f06e11f1a20652540072b1e8
    ReservedCode1: opbtQoipSW/mIafGh4pxM2K/wvQl+Z4M8nWZvsrej2wKa+WBEUvj/MoccJUu/cyaKj5SkoI00CEuIAkDTUEk6wbTv7ocSBHtR2n8SW8/TivgzbbIcE0uBx8YaZjV6vxWIFCCevTonOnpbd/0RrbGsI5Q6ib+l+oTehnn6z7dp4PaglPpoephBl3CM5E=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_1da7de77f06e11f1a20652540072b1e8
    ReservedCode2: opbtQoipSW/mIafGh4pxM2K/wvQl+Z4M8nWZvsrej2wKa+WBEUvj/MoccJUu/cyaKj5SkoI00CEuIAkDTUEk6wbTv7ocSBHtR2n8SW8/TivgzbbIcE0uBx8YaZjV6vxWIFCCevTonOnpbd/0RrbGsI5Q6ib+l+oTehnn6z7dp4PaglPpoephBl3CM5E=
---

# 登记件：ADR-0036 落地现状对账

> **本文件是登记件，不是定义件。** 规则正本仍是 `docs/adr/0036-role-core-specialist-and-preset.md`（2026-12-05 已转 accepted）。
> 这里只登记「0036 各条在仓内的落地程度」，不改 0036 正文、不改票状态、不另立定义。
> 已被后续 ADR 改写的部分，事实依据写在其后（0042 / 0049 / 0038），同样只引用不重述。

- 登记日：2026-12-05
- 对账对象：ADR-0036 D1–D8 + Verification
- 方式：静态盘点（文件清单、`rolelib` 符号、doctor 判据注册表、preset 实文件）+ 全量 `doctor.py` 读数

## 一、三条硬事实（本次指定必核）

| 项 | 现状 | 落点 |
|---|---|---|
| `roles/canon/` 正本 | **8 份**：`primary`、`coordinator`、`engineer`、`reviewer`、`researcher`、`architect`、`designer`、`writer` | `roles/canon/*.md` |
| `roles/classes/` 目录 | **未建**（`Test-Path roles\classes` = False） | 目标态见 `roles/README.md` 与 ADR-0038 D10：职业模板正本将迁到 `roles/classes/<class_id>.md`，迁移前保留 `roles/canon/<role_id>.md` 兼容正本 |
| preset schema | **已升 `/2`**：`PRESET_SCHEMA = "kai-dispatch-preset/2"`，`roles/presets/` 三份全部 `schema=kai-dispatch-preset/2` | `scripts/rolelib.py`；0036 D4 正文原写 `/1`，升版依据为 ADR-0049 D4 |

## 二、逐条对账

### D1 kind 三值 —— **已被 ADR-0042 改写，现态两档**

| 0036 D1 原文 | 现状 | 结论 |
|---|---|---|
| `primary`=coordinator 唯一主 AI；`core`=engineer/reviewer/archivist；`specialist`=researcher/architect/designer/writer；8 份 canon 全保留 | `KIND_BY_ROLE` 实际取值只有两档：`primary` 仅 `primary`，其余 7 份（含 coordinator、engineer、reviewer）全为 `specialist`；**无 `core`**，**无 archivist**。`CORE_IDS` 由该表派生，现恒为空元组 | **不一致（有据改写）**：ADR-0042 D1 明写「`roles/canon/` 七份职能正本全部降为 `kind: specialist`，`KIND_BY_ROLE` 里不再有 `core`」，并新增 `roles/canon/primary.md`（`kind: primary`）、`PRIMARY_ID` 改为 `"primary"` |

canon 实况（逐份 `kind:` 首行）：`architect / coordinator / designer / engineer / researcher / reviewer / writer` 均 `specialist`，`primary` 为 `primary`。

### D2 加载三层与 15k 预算 —— 三层投影已取消，预算度量留存

| 0036 D2 原文 | 现状 | 结论 |
|---|---|---|
| 三层：已安装 / 可发现（合计 < 15k token）/ 已加载；无 tokenizer 时用 `rolelib` 估算（字符数/4）并标「估算」 | `rolelib.discoverable_estimate()` 在；doctor 判据 `role-projection` 用它算 `tokens_est / limit` 并在读数里标「（估算）」，超限判红 | **度量留存、分层改写**：ADR-0042 D2 已把落点简化为两处（职能子代理 → 宿主 `dest_dir`；主 AI → 会话级 `_primary.md`），原「核心 → dest_dir／专家 → profiles_dir」三层取消 |

### D3 投影 —— 已被 ADR-0042 D2 取代

- 0036 写法：核心 3 进宿主 agent 目录；专家 4 进 `profiles_dir` + 入口 skill，不进 agent 目录。
- 现状：`adapters/role-hosts.json` 六家宿主（`claude`/`qoder`/`copilot`/`cursor`/`codex`/`opencode`）`profiles_dir` 全为 `.ai/roles/profiles`；`rolelib.dispatchable_for_target("bot")` 供 doctor 报「职能子代理 → 宿主 agent 目录」；判据 `role-projection` 的读数文案即「职能子代理 → 宿主 agent 目录；主 AI 走会话 prompt 不进 agent 目录」。
- 结论：**专家/核心两轨合并为「职能子代理」一轨**，与 0036 原文不同，依据 ADR-0042 D2。`openbot` / `kai-vass` 仍不在 `hosts` 内，与 0036「待接入」一致（doctor 另有 `openbot-projection` 判据单管）。

### D4 dispatch preset —— 已落且升版，规则全部生效

| 0036 D4 要求 | 现状 | 结论 |
|---|---|---|
| 框架默认 `roles/presets/*.json`；项目覆盖 `<repo>/.ai/presets/*.json`；解析顺序项目→框架→缺件 | `rolelib.preset_sources()` / `resolve_preset()` 在 | 一致 |
| schema `kai-dispatch-preset/1` | `PRESET_SCHEMA = kai-dispatch-preset/2` | **已升版**（ADR-0049 D4） |
| `roles` 不含 coordinator；reviewer 只能单独 preset 且 `review=none`；有施工时 `review=separate` | `validate_preset()` 硬校验：`coordinator` 出现在 roles 即报错；`reviewer` 与其它角色同列即报错；实测三份 preset 全部合规：`deep-build`（architect+engineer，`isolation.review=separate`）、`content-small`（designer+writer，`separate`）、`review-only`（仅 reviewer，`none`） | 一致 |
| preset 只回答「这次谁一起上」 | 三份 preset 均 `mode=one-session`，另带 `tier`/`budget`/`holder`/`target`/`equipment`/`expires_at` 形状校验 | 一致 |
| doctor 判据 `dispatch-preset` | 已注册（`scripts/doctorlib/__init__.py`） | 一致 |

### D5 决策权 / 产物 / 记忆读矩阵 —— 落点存在

- 记忆读矩阵在 `docs/persona-layer.md`；preset 侧以 `memory.read/write`、`output.final_owner`、`permissions` 落形状校验；doctor 判据 `persona-layer`、`slot-binding`、`output-contract` 已注册。
- 结论：**有落点、有判据**，未逐条核语义（本对账只登记存在性与一致性）。

### D6 热修例外去掉（四项整改）—— 四项均已落

| 整改项 | 现状 |
|---|---|
| `core/skills/gold/SKILL.md` §2 免票热修改为「派 worker，康娜验收」 | 已改：L45「**施工与调查一律派 worker**：再小的修也不在当前会话直接做；康娜只分诊、调度与验收」 |
| `roles/canon/coordinator.md` 删「小修补／小调查当前会话直接做」 | 已改：文中「小修补」0 命中，「再小的修」在 |
| `docs/adr/0020-*.md` D5 热修四件套标 retired | 已改：`0020-ace-pilot-expedited-lane.md` 含 `retired` |
| `doctor` 加边界对账（coordinator 产物含 diff／代码改动即红） | 已加：判据 `role-boundary`（「角色边界对账（coordinator 只调度，产物无 diff）」） |

结论：**D6 四项完成，0036 正文「四条完成前不得宣称热修例外已去掉」的条件已满足**。

### D7 修订 ADR-0035 D1/D7 —— 0035 正文已改

`docs/adr/0035-universal-role-projection.md` 已含「核心 3 有 agent 定义但无常驻进程」口径（检索命中「无驻留角色 agent」改写句）。结论：**已落**；0036 原文写「正文逐字改写待团长批准后执行」，该条件现已执行。

### D8 实现落点对照

| D8 声明落点 | 现状 |
|---|---|
| `roles/canon/*.md` frontmatter + `rolelib` 的 `KIND_BY_ROLE` / `CORE_IDS` / `SPECIALIST_IDS` | 均在；`CORE_IDS` 因无 `core` 档恒空（0042 结果），另有兼容别名 `DISPATCHABLE_IDS`（= 除 primary 外 7 份） |
| `rolelib.discoverable_estimate()` + doctor `role-projection` | 均在 |
| `adapters/role-hosts.json` 的 `profiles_dir` / `primary`；`render-roles.py render --kind` | `profiles_dir` 六家全在；`--kind core` 语义已被 0042 取消，`render` 走 `bot/nonbot` 两轨 + `_primary.md` |
| `roles/presets/*.json` + `preset_sources/validate_preset/resolve_preset` + doctor `dispatch-preset` | 均在，schema 已 `/2` |
| `docs/persona-layer.md` 记忆矩阵 + preset 校验 | 均在 |
| D6 四处 + doctor `role-boundary` | 均已完成（见上） |

## 三、结论与差异汇总

**已落（可视为 0036 该条已被实现覆盖）**：D4 全部、D5 落点、D6 四项、D7 改写、D8 各处。

**已被后续 ADR 正式改写（0036 原文不再描述现态，但不算"未落地"）**：
1. **D1 的 `core` 档取消、archivist 不存在** → ADR-0042 D1。
2. **D3 的三层投影合并为两轨** → ADR-0042 D2。
3. **D4 的 schema `/1` 升 `/2`** → ADR-0049 D4。

**未落（目标态，非缺陷）**：`roles/classes/` 目录未建，职业模板仍住 `roles/canon/<role_id>.md` 兼容正本 → ADR-0038 D10 的迁移尚未开始。

**尚未验证**：0036 Verification 要求的「四周数据：共现、每次派发 token、越界次数」——仓内未见该四项数据的采集落点与读数，属**待观察项**。

## 四、给拍板的建议（不含动作）

1. 0036 现在处于「实现大部分已落、三条被后续 ADR 改写、一条目标态未建」的状态。若转 accepted，建议在 ADR 内补一段「由 0042/0049 改写 D1/D3/D4-schema」的指针，否则读者按 0036 原文会对不上 `KIND_BY_ROLE`。
2. 若倾向直接 retired 而不是 accepted：D4（preset 形状）与 D6（热修边界）仍是**在用的规则**，retired 会让这些规则失去正本出处，不建议整份退役，建议按条处理。
3. `roles/classes/` 属 0038 的迁移工作，不属 0036 缺口，别在 0036 的收口清单里重开。

## 五、复跑命令

```
python D:\kaikaikid\tools\kai-mode\scripts\doctor.py            # 全量判据，含 role-canon / role-projection / dispatch-preset / role-boundary
python D:\kaikaikid\tools\kai-mode\scripts\doctor.py --json      # 取 role-projection 的 tokens_est/limit 估算读数
```
*（内容由AI生成，仅供参考）*
