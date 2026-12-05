---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_ae3dc9bdefbe11f1a20652540072b1e8
    ReservedCode1: pWkROX5L+nG5qzhvCMU8fa76cm+CDajrjmE1sI2vMbR8NOYZYSBcApD32jFTcKfS1We6gRpJZfD8GpEMSznrHfq81gmFyrBo4EC3kStCc+y/bFB/4Vxoh/vHwSt0QnuwcqL34Wt6f1S3SQClaKQwGuuNqSuccdY0gXxNXE1jo5RFWq0cSnNkKUiCnlE=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_ae3dc9bdefbe11f1a20652540072b1e8
    ReservedCode2: pWkROX5L+nG5qzhvCMU8fa76cm+CDajrjmE1sI2vMbR8NOYZYSBcApD32jFTcKfS1We6gRpJZfD8GpEMSznrHfq81gmFyrBo4EC3kStCc+y/bFB/4Vxoh/vHwSt0QnuwcqL34Wt6f1S3SQClaKQwGuuNqSuccdY0gXxNXE1jo5RFWq0cSnNkKUiCnlE=
---

# 0049 结构解耦落地：术语归位、preset 升 /2、装备准入与记忆窄口

## Status

**accepted（已定稿）** —— 2026-12-04 起草，2026-12-05 复核转 accepted。经两份独立审查（事实核查 + 对抗审查）后由 v3 收敛版改写。

复核结论（2026-12-05，会长授权裁决，取代起草期表述）：

- 起草期 Status 标注的「与 ADR-0034 D1 有一处显式部分修订」，在 v3 收敛版中**已不存在**。D7 明写「与 ADR-0034 D1 冲突的 v3 提议，本条不执行」：`access_need` / `model_tier` / `effect` 继续留在 `roles/canon/*.md` frontmatter 作结构化判据，8 份 canon 与 `rolelib` 6 处本轮零改动。
- 该「部分修订」由此被 D7 撤销，降级为 P3 备选（判据下沉到动作面），启动前提是先证明 `ACCESS` 可无损映射到动作面粒度，且须另立 ADR。不满足前提不启动。
- 故本 ADR 对 ADR-0034 D1 **不构成修订**，只作补充：preset 侧新增 `permissions` 动作面，与 `access_need` 粒度不同、彼此**不得互相翻译**（D2）。
- 批复：转 accepted，按 W0–W8 施工。W0 改名仍受 Hindsight 库迁移阻塞（D9、进度表），维持旧名不归零；W9 第九身份留空不启动，须会长另行拍板独立契约。

取代前置：`docs/design/` 无。本 ADR 是 `output/kai-mode-结构解耦-v3收敛版-2026-12-04.md` 的规范载体，v3 文字稿自此仅作讨论记录。

## Context

仓库 `D:\kaikaikid\tools\kai-mode`（main），本轮实机读数：

| 面 | 读数 |
|---|---|
| 角色正本 | `roles/canon/` 8 份（含 `primary`），frontmatter 键全为 `role_id / canon_version / kind / access_need / model_tier / effort` |
| 角色人格 | `roles/persona/` 8 份；`roles/skins/` 两皮 |
| 装配 | `roles/presets/` 3 份：`content-small` / `deep-build` / `review-only`，**全部 `kai-dispatch-preset/1`、11 键** |
| preset 校验 | `scripts/rolelib.py:306 validate_preset` 严格模式：未知字段拒绝、缺字段拒绝、`PRESET_TOP_KEYS` 11 键、`PRESET_SCHEMA` 硬等值 |
| preset 消费方 | `.coding/dispatch.py` 77 行，**`preset` 命中 0 处** |
| 判据面 | `scripts/doctorlib/` 7 域 **45 项** `chk_*`；仅 `decoupling-gate` 一项名中带「门」 |
| 解耦扫描面 | `DECOUPLE_DIRS = ("core","board","intake","ops","templates")`，**不含 `roles` / `skills`**；`DECOUPLE_PATTERNS` 含 `kai-vass` |
| 记忆正本 | `roles/memory-bank-policy.md` 139 行，四层 bank（公会 / 项目 / 人物仓库 / 用户）+ 按序写入判据 + §七 窄口子，已在位 |
| 团队层 | `~/Shared/kai-team/TEAM.md` **不存在** |
| ADR | 48 份，本号 0049 |

v3 方案与仓内正本有六处口径冲突（两份审查独立重合），若不先裁定就施工，首日即红：

1. 升 `preset /2` 会被 `validate_preset` 当场判红（白名单 11 键、schema 硬等值、`.coding/dispatch.py` 无消费方）。
2. `persona.memory.bank` 与 `roles/memory-bank-policy.md` 是第二份分域判据（该文件自述「唯一家」）。
3. 新增两个检查脚本与既有 `chk_*` 重叠，且仓内没有「4 门」这种东西——`GLOSSARY.md:95` 的「四个门」专指 ADR-0034 D5 的派生登记验收四件。
4. `external-skills.lock.json` 与 `manifests/plugins.lock.json` 平行，违反 `install_equivalence` R4「消费者无二次实现」。
5. 改名迁移放在第 7 步：`DECOUPLE_PATTERNS` 自身含 `kai-vass`、`banks` 存量与归位互锁，两处不先拆，改名与扫描互锁成死结。
6. 抽 `access_need / model_tier / effort` 与 **ADR-0034 D1** 正面冲突（该条明定三判据结构留在正本、不得降级），且牵连 `rolelib` 6 处与 8 份 canon。

=> 本 ADR 的骨架只有一句：**不动分层结构，只补三个真缺口（preset 权限与时限、装备准入来源、preset 扫描面），并把改名提到最前。**

## Decision

### D1 术语归位（唯一口径）

- 分层沿用 `GLOSSARY.md`：**公会层（L0）/ 职业层 / 角色层 / 团队层**，加**装配层**（dispatch preset）与**装备层**（skills / MCP / scripts / manifests）。不再使用 v3 的 `L1..L5` 编号——该编号与 ADR-0034 的「职业 / 角色 / 团队」三层撞车，且 v3 的 L1–L4 实际漏掉团队层。
- 「**工作证**」一词废弃，正式名 `dispatch preset`（`GLOSSARY.md:38,117`）。正文、字段注释、检查项标题一律用 preset。
- 「**门**」是专有词，仅指 ADR-0034 D5 的四门合取。本轮新增判据一律写成 `chk_*` 项并入现有域，**不新开脚本、不占「门」字**（ADR-0044 D2：加项的唯一动作是写函数 + 在 `CHECKS` 登记一行）。
- 记忆不是一层，是横切：正本 `roles/memory-bank-policy.md`，绑定表 `roles/memory-bindings.json` 只记「谁绑哪个库」。

### D2 词表先行（硬前置）

任何要进 preset schema 的字段，**其取值词表必须先在 `rolelib.py` 落成常量并能枚举**；证不出来源的字段不许进 schema。本轮涉及的三个新词表：

| 词表 | 常量 | 首版取值 | 状态 |
|---|---|---|---|
| posture | `PRESET_POSTURES` | `build` / `review` / `rescue` / `explore` | 首版，须会长核准 |
| permissions | `PRESET_PERMISSIONS` | 沿用技能 `allowed-tools` 既有词汇（读 / 写 / 执行 / 网络四档），不新造动词 | **待落常量**（仓内当前无权限词表） |
| target.kind | `PRESET_TARGET_KINDS` | `project` / `owner_home` | 定 |

`access_need` 的语义是「能否写文件」，与 `permissions` 的动作粒度不同，**不得互相翻译**（见 D7）。

### D3 preset 升 `kai-dispatch-preset/2`：只加 6 键

保留 `schema / name / description / mode / roles / lead / tier / budget / isolation / memory / output` 11 键原义；`memory` 段**只许写 bank_id 引用**，不许写分域语法。

新增 6 键与其唯一含义：

| 键 | 含义 | 必填 | 校验 |
|---|---|---|---|
| `holder` | 持有人，取 `adapters/role-person-ids.json` 正本键（如 `ellen_joe`） | 是 | 必须是该文件里存在的键，不许音译 |
| `posture` | 姿态，正交组合，不与 `mode` 重复 | 是 | ∈ `PRESET_POSTURES` |
| `permissions` | 本单允许的动作面 | 是 | 非空且 ⊆ `PRESET_PERMISSIONS`；与技能 `allowed-tools` 取交集时**只许加严** |
| `target` | 执行面 | 是 | `kind=project`：须带 `project_id` + `canonical_repo` + `workspace` + `runtime_root`；`kind=owner_home`：须带 `project_id` + `runtime_root`，且 `isolation=none`、风险上限 ≤ exec |
| `equipment` | 装备引用 | 是 | 只写逻辑名（技能名 / MCP 名）+ 可选 `profiles ∈ {core,full}`；**禁止路径** |
| `expires_at` | 失效时刻 | 是 | ISO8601；首版上限 30 天，超限判红 |

`canonical_repo` 的基准是工作区根 `D:\kaikaikid`（形如 `tools/kai-mode`），**不是仓根相对**。

施工顺序不可拆：`PRESET_SCHEMA` 升 `/2` 与 `PRESET_TOP_KEYS` 加 6 键必须与三份 preset 改字段**同一提交**，否则 `chk_dispatch-preset` 立即红。

### D4 preset 必须有消费方，才有资格校验

`.coding/dispatch.py` 现 0 处引用 preset。在它按 preset 择人、取 `permissions`、读 `equipment` 之前，`/2` 只是自娱的 schema。

- `resolve_preset()` 注入的 `_source` / `_path` 私有键必须在 `validate_preset` 里显式豁免，否则会被「未知字段」判红。
- 读侧加 fail-closed 会锁死自己的 `pending[0]` 存量归位（需跨库读 `assistant:*`），两者必须同批放行。

### D5 装备准入：扩 `manifests/plugins.lock.json`，不新开锁

外部技能（非本仓来源）准入信息落既有 lock，每条增加 `source_url / commit或tag / sha256 / audited_on` 四字段。**不新建 `external-skills.lock.json`**——平行清单是第二份真相，`install_equivalence` R4 已在原处否过同类做法。

- preset 的 `equipment` 只写逻辑名；解析时按逻辑名查 lock，查不到判红。
- 安装档位（core/full）继续读 `manifests/install-profiles.json`，不复制一份。

### D6 判据面：扩目录面，不加脚本

- `DECOUPLE_DIRS` 加 `roles`（把「职业/角色正文不许出现项目专名、工具名、盘符路径」接进既有 `chk_decoupling`）。**不加** `check-persona-purity.py`：按字面实现一开即全红（现存 8 处 canon 正文含 `roles/README.md#公共约束P1` 一类仓内指针，属合法指针，需先分类再决定是否豁免）。
- preset 的形状校验留在 `chk_dispatch_preset`，并补传 `project` 参数——现状是 `.ai/presets` 这一层优先级最高却唯一不校验（门禁倒挂）。**不加** `check-work-pass.py`。

### D7 职业三判据保留（显式不采纳「三刀全砍」中的第三刀）

`access_need` / `model_tier` / `effort` 继续留在 `roles/canon/*.md` frontmatter，作为结构化判据。

- 与 **ADR-0034 D1**（「三判据在正本为结构化判据，不得降级为自由文本塞进后端 extra 类字段」）冲突的 v3 提议，**本条不执行**。
- 下沉到「技能 allowed-tools + preset equipment」的前提是：证明 `ACCESS`（能否写文件）可无损映射到动作面粒度。当前证据不支持，暂列 P3。
- 因此 8 份 canon 与 `rolelib` 6 处（`:22 / :1343 / :1349 / :1362 / :1364`、渲染 `:608 / :626`）本轮零改动。

### D8 记忆：补窄口子，不新增字段

- 分域口径只认 `roles/memory-bank-policy.md`。preset 的 `memory` 段与 persona 的 memory 段都**不新增设 `bank` 结构**：前者只写 bank_id 引用，后者不动。
- 「写时分域 + 做梦晋升」的实质落点是两处：`memory-bank-policy.md` §七窄口子的枚举细化，与 `scripts/dream.py` 的候选晋升阈值。后者当前无阈值机制，属新增行为，须单独验收。
- `roles/memory-bindings.json` 保持「只记绑定」，不加判据。

### D9 改名迁移提前到第 0 步

`kai-vass → kai-studio` 从第 7 步提到最前（`tools\kai-studio` 已是空目录占位，仓内 `kai-vass` 140 次 / `kai-studio` 0 次）。必须先解两条自锁：

1. `DECOUPLE_PATTERNS` 自身含 `kai-vass` —— 扫描器把自己的模式表判红。
2. `roles/memory-bindings.json` 的 `banks` 与存量归位互锁 —— 改名后旧 bank 名找不到归属，须先做映射表。

改名前后的 `chk_decoupling` 与 `chk_role_registry` 读数须逐项对齐，不许「改完再说」。

## Alternatives rejected

| 备选 | 否掉的理由 |
|---|---|
| 保留 v3 的 `L1..L5` 编号 | 与 ADR-0034 三层撞车；且 L1–L4 漏掉团队层，`TEAM.md` 不存在不等于该层可删 |
| 新开 `check-work-pass.py` / `check-persona-purity.py` | 与 `chk_dispatch_preset` / `chk_decoupling` 重叠；ADR-0044 D2 已把「加项」固定为写函数 + 登记一行 |
| 新建 `external-skills.lock.json` | 平行清单＝第二份真相，`install_equivalence` R4 已否 |
| 抽 `access_need/model_tier/effort` 下沉 | 需显式推翻 ADR-0034 D1，且 `ACCESS` 语义无法无损映射到动作面；证据不足 |
| 记忆侧新增 `memory.bank:{role,bank;project}` | `memory-bank-policy.md` 自述唯一家；`memory_bindings.py:validate` 强制 bank↔layer 双射，加字段即破坏 |
| 先升 schema 后接消费方 | preset 在 `.coding/dispatch.py` 里 0 引用，升完仍是死数据，白担一次全红的窗口 |
| 一次性重写 `roles/` 结构 | 8 份 canon + 8 份 persona + 两皮 + 3 份 preset 同时动，读数无法归因，回滚面过大 |

## Consequences

- preset 成为「任务侧权限与时限」的唯一载体，`/2` 之后每单必须有 `holder` 与 `expires_at`，无期限派活不再合法。
- `roles/` 进入解耦扫描面后，8 份 canon 里既有的仓内指针会被逐条分类：合法指针（`roles/README.md#...`）进豁免表，项目专名（`秘典工坊（Kai-vass 项目冒险团）` 等 7 处）下沉 `project_context`。
- 改名在 W0 做，短期读数会经历一次大跳；换来的是后续所有检查不必背 `kai-vass` 这个历史名。
- 负面代价：`PRESET_TOP_KEYS` 从 11 涨到 17，`validate_preset` 的分支数翻倍，`test_roles.py::test_preset_validator_catches_bad_shapes` 需补 6 类反例。
- 团队层（`TEAM.md`）本轮只保留接口位，不建。任何依赖「团队共享记忆根」的设计不得开工。
- `reports/`、`docs/adr/` 以外不动：本 ADR 只改 `roles/presets/*`、`scripts/rolelib.py`、`scripts/doctorlib/{common,checks_roles,checks_contracts}.py`、`manifests/plugins.lock.json`、`roles/memory-bank-policy.md`、`scripts/dream.py`、`handoff/templates/HANDOFF-template.md`、`roles/skins/{generic,guild}.json`（仅 architect 段名字与语气），加一处改名。D10/D11 增补不新增 role_id、不新增 preset 字段、不新增记忆 schema 字段。

## 增补 D10 · 调度面：模型 × 上下文（2026-12-04 v4.1）

**问题**：前九条只讲「谁上台（holder）」「能摸什么（permissions）」「拿什么家伙（equipment）」，没讲**用哪个档位的脑子**和**在哪个上下文里干**。实测后果：强模型被拿去干提取活；review 在施工上下文里做，等于自己审自己；换模型靠口头，交接件里没有目标档位。

- **D10.1 三要素**：一次派活 = 谁（`holder` + role_id）× 什么模型（canon `model_tier` / `EFFORTS`，preset 不新增字段）× 什么上下文（续接 / 新开）。
- **D10.2 上下文模式复用 `posture`，不新增字段**：
  - `posture=review` ⇒ **必须新上下文** + `permissions` 只读 + 只判不修 + 不持有施工侧写权限。把既有 `final-review`「必须新上下文」从技能约定升为 preset 语义。
  - `posture=build` ⇒ 可续接同一上下文。
  - **跨模型必新开**：模型档位一旦变化，上下文必须重置，禁止在同一上下文里换更贵的模型接着聊。
- **D10.3 换模型交接走既有槽位**：`handoff/10-session/<YYYY-MM>/<date>-<slug>-handoff.md`（类型词 `handoff` / `carry` 已存在），只扩 `handoff/templates/HANDOFF-template.md` 四个字段：`target_model_tier`、`decided[]`（已成定局、不许重开）、`open[]`（未决）、`readings[]`（关键读数，如 doctor 输出）。**不改类型词表**——改类型词要同步 `handoff/README.md §2` 与 `doctor.py HANDOFF_TYPE2SLOT` 两处，属新机制，不做。
- **D10.4 「黑龙王子」的落法：作为 skin 别名，不作为第九个 role_id。**
  依据：`adapters/openbot/agents/ellen_joe.md:11` 已记「参谋长黑龙（战略军师）已退役，不再对应 agent」；ADR-0042 实测「`bootstrap --target bot` 落 8 份、`--target nonbot` 落 5 份」，`rolelib.ROLE_IDS` 与 `chk_role_registry` 用同一合法集。新增 role_id 要同步 `ROLE_IDS` / `roles/canon` / `roles/persona` / `skins` 两段 / 渲染 / 门禁六处，属**扩编**而非**补缺口**，与 §一 骨架冲突。
  落法：bot 轨道的军师／设计身份由既有 `architect` 承担，「黑龙王子」作为 `roles/skins/{generic,guild}.json` 中 architect 段的名字与语气（ADR-0042 D4：皮肤只换名字与语气，不换职能与记忆）。若会长坚持要独立契约，走 W9 正式扩编，不与本线混。
- **D10.5 判据**：`chk_dispatch_preset` 增一条软告警——`posture=review` 且 `permissions` 含 `write` 时报语义矛盾。

## 增补 D11 · 记忆质量验收（承接 AI 记忆方法论）

方法论六条中仓内已有三条（按需检索＋append-only 可追溯、`dream` 查冲突去重、事实与推测分记），缺三条，按「不新增记忆字段」补齐：

- **D11.1 常驻预算（摘要优先）**：`roles/memory-bank-policy.md` 增「常驻上限」一节，按层给摘要行数预算；`dream.py` 生成候选时按预算收敛，不新增 schema 字段。
- **D11.2 数据分治写进正文**：policy 明写四类归属——语义记忆 → bank；精确数字与状态 → `handoff/60-board` + 票源；任务恢复 → `handoff/10-session`；权威规范 → `docs/adr`、`docs/spec`。附红线：**handoff 不进 bank、不参与记忆检索**，防止交接件退化成第二份记忆库。
- **D11.3 过期不删除**：事实变更用 `superseded_by` 标记旧条目，保留变化过程，禁止覆盖。
- **D11.4 分层用模型**：`dream` 候选生成属轻活走 `light` 档；冲突判断、关系推理走 `strong` 档（承接 D10.1）。`model_tier` 的实际映射在 W3 消费方读取时生效，不在 canon 里写死模型名。
- **D11.5 持续验收**：新增 `chk_memory_quality` 一项（ADR-0044 D2 加项规则），只做**可判定**项：bank↔layer 双射、7 个 canon role_id 的 `memory.bank_id` 恒 `null`、无跨层污染、过期条目标记率。不做语义评分（不可判定，不进硬门）。

## 验证

每一步都以读数收口，不靠人眼：

```
python scripts/doctor.py --json          # 目标：problems 为空；新增 chk 项逐条列出
python scripts/tests/test_roles.py -q    # 目标：preset 反例 6 类全过
python scripts/tests/test_doctorlib.py -q# 目标：CHECKS 注册表与域文件集合仍一致
plugin-check --bump                      # 目标：0 红
```

| 步 | 验收读数 |
|---|---|
| W0 改名 | `git grep -c kai-vass` → 0（除 ADR 历史引用）；`chk_decoupling` 绿；banks 映射表逐条对得上旧名 |
| W1 白名单 | `PRESET_SCHEMA == "kai-dispatch-preset/2"`；`PRESET_TOP_KEYS` 17 键；改前读数（三份 preset 全红）与改后（全绿）同批出现 |
| W2 三份 preset | `chk_dispatch_preset` 绿；`holder` 均取 `adapters/role-person-ids.json` 实有键 |
| W3 消费方 | `.coding/dispatch.py` 按 preset 取人取权限的路径可跑通一单；`_source` / `_path` 不再触发未知字段 |
| W4 扫描面 | `chk_dispatch_preset` 收 `project` 参数；`.ai/presets` 落一份故意错的 preset 能被判红 |
| W5 违例清零 | `roles/` 进 `DECOUPLE_DIRS` 后，7 处项目专名归零；豁免表条目有逐条理由 |
| W6 记忆窄口 | §七 枚举与 `dream.py` 阈值各有一条正反用例 |
| W7 审查装备 | `ocr delegate preview` 可跑；`ocr review --format json` 产出的 json 能被 `final-review` 当证据读；装备登记在 `plugins.lock.json`，不进 CI 门禁 |
| W8 交接模板 | `HANDOFF-template.md` 含 `target_model_tier` / `decided[]` / `open[]` / `readings[]`；`handoff-slots` 门禁仍绿（未改类型词表） |
| W9 第九身份（可选） | 仅当会长拍板独立契约时开：`ROLE_IDS` 9、canon/persona 各 9、skins 两段、`chk_role_registry` 合法集 9、ADR-0050 落档；W9 不启动则本条留空 |

### 落地进度（2026-12-04 第一批）

读数：`python scripts/doctor.py` → 44 项 ｜ 绿 41 ｜ 红 1 ｜ 跳过 2。唯一红项 `openbot-projection` 是落点投影落后于正本（`kona`/`reinhardt`/`ellen_joe`/`snow`/`koichi_araki` 正文不一致、`wrathion` 缺 `AGENTS.md`），属投影同步待办，不是本 ADR 判据问题。

| 步 | 状态 | 依据 |
|---|---|---|
| W1 白名单 | 已落 | `PRESET_SCHEMA="kai-dispatch-preset/2"`、`PRESET_TOP_KEYS` 17 键；`_source`/`_path` 走 `PRESET_PRIVATE_KEYS` 显式豁免 |
| W2 三份 preset | 已落 | `chk_dispatch_preset` 绿：`content-small`、`deep-build`、`review-only` 全合法 |
| W3 消费方 | 已落 | 新增 `scripts/dispatch_preset.py` 作唯一读取入口（`--list` / `--name` / `--json`，缺件、过期、装备未登记一律退 2）；`.coding/dispatch.py` 认 `preset:<name>` 并把 holder/posture/permissions/equipment 随 `kai.task.*` 下发，已实跑一单 |
| W4 扫描面 | 已落 | `chk_dispatch_preset` 收 `project`；副本仓落 `.ai/presets/proj-broken.json` 实测判红（`roles 不能含 coordinator`／`lead 必须 ∈ roles`／`posture 非法`），真仓未污染 |
| D11.5 记忆质量 | 已落 | 新判据 `chk_memory_quality` 进注册表（当时 44 项，第二批后 45 项），读数：11 个库 / 4 层双射、canon `bank_id` 恒 null、四节口径齐；`EXPECTED_IDS` 同步锁定 |
| W8 交接模板 | 已落 | `HANDOFF-template.md` 补 `target_model_tier`/`decided[]`/`open[]`/`readings[]`；`handoff-slots` 仍绿（未动类型词表） |
| W7 审查装备 | 已落（三段闭环，2026-12-04） | ① 登记面：锁内 `external` 段判登记质量——`installed` 须四字段（`source_url`/`source_ref`/`source_sha256`/`audited_on`）齐、`missing` 须写 `reason`、`surface` 必填、`status` 只认 `installed|missing`；`--bump` 原样带走 `external`，不让刷锁抹登记。正反 11 例：`scripts/tests/test_plugin_lock_external.py`。② 取证链：「json 能被 `final-review` 当证据读」改为可执行判据——`eval-check.py --resolve-evidence` 真去解析 `evidence_refs`（`path#/json-pointer` 按 RFC 6901 落到键、`path:行号` 判越界、`path?x` 等杂形判不可解析、外链放行），默认不开保持向后兼容；端到端实测：造 `ocr review --format json` 形态产出 + reviewer 信封，正例 rc=0、指针越界与行号越界各精确报红，9 例锁在 `scripts/tests/test_eval_check.py`。③ 装备本体（2026-12-04 补齐）：独立二进制装在 `%LOCALAPPDATA%\Programs\ocr\ocr.exe`，版本 open-code-review **v1.14.9 (90457245)**、built 2026-12-04T04:58:15Z，SHA256 `15B07D33FD036DDECA50A35B11C3D1CE8F6A8F5C11FD3C3B1B838841236B5727`，用户级 `PATH`（`HKCU:\Environment`）已含该目录。`ocr delegate preview` 实跑 **rc=0**：工作区口径 0 reviewable；range 口径 `--from HEAD~1 --to HEAD` 得 4 total / 2 reviewable，精确排除 `.md`（`unsupported_ext`）与测试文件（`default_path`），`engine/coding/worktree.py`、`manifests/plugins.lock.json` 正常入选。锁内 `external.ocr` 已由 `missing` 改 `installed` 并补全四字段（`source_url=https://github.com/alibaba/open-code-review`、`source_ref=v1.14.9 (90457245)`、`source_sha256` 同上、`audited_on=2026-12-04`），`blocked_item` 已清。**口径提醒**：已启动的进程 `PATH` 只是启动时快照，新装后须重启宿主进程才能直呼；重启 Marvis 后已实测——`ocr --version` 直呼得 v1.14.9，`ocr delegate preview --from HEAD~1 --to HEAD --format json` rc=0（2 total / 1 reviewable / 1 excluded，`.md` 记 `unsupported_ext`），不再需要绝对路径或 `OCR_BIN`。 |
| W5 违例清零 | 已落（第二批，登记制） | `roles/` 已进 `DECOUPLE_DIRS`：静态硬路径 0 命中；40 处项目 legacy 名落在 4 份文件，逐条登记在 `manifests/project-aliases.json` 的 data_face（各带 class 与理由），条数对账不符即红（多=未登记命中，少=僵尸豁免）；新增判据 `project-aliases`（注册表 45 项），别名桥正反 6 例测例锁死 |
| W6 记忆窄口 | 已落（第三批，2026-12-04） | 落点全在 `scripts/dream.py`：① §七 通道判定 `write_channel()` 与 `IMMEDIATE_WRITE_TAGS`（四类只认 `user:*` 痕迹，推断项永远 candidate），`write_items()` 回报 `channels{immediate,candidate}`；② D11.4 分层 `MODEL_TIER_LIGHT/STRONG`、`ESCALATE_SCORE=0.60`、`tier_for_conflict()`，冲突对与报告都带 `model_tier`／`conflict_tiers`（只标抽象档，不写模型名）；③ §九.1 常驻预算 `RESIDENT_MAX_PER_BANK=12` + `apply_resident_budget()`，`candidates` 产出 `resident_budget{max_per_bank,kept,dropped}`；④ §九.2 红线 `validate_item()` 默认拒 `origin=handoff-conclusion`，只有人工加 `write --allow-handoff` 放行、`run` 不透传。判据 `memory-quality` 扩四项：§七 六类枚举与「立即写入／先候选」两侧在、档位只认 light/strong、`ESCALATE_SCORE∈(0,1)`、`RESIDENT_MAX_PER_BANK∈1~50` 与三个函数在。正反用例：`scripts/tests/test_dream_narrow.py` 13 例、`scripts/tests/test_memory_quality.py` 6 例，全过 |
| W0 改名 | 已落（② 已解：2026-12-04 库已迁移，`banks` 标 `done`、`data_face` 清零；批次工具与演练已就绪） | `DECOUPLE_PATTERNS` 已移除旧名，legacy 模式改由 `manifests/project-aliases.json` 在运行时提供（别名表在扫描面外，不再自判红）；`banks.kai-vass` 现为 `done`（2026-12-04 迁移：199 条事实克隆至 `kai-studio`，回滚副本 `kai-vass-backup-20261204`，旧库保留未删），`data_face` 已清零（`manifests/project-aliases.json` 实况为空数组），仓内旧名改按五类路径口径豁免留存（见下），表外命中即判红。**批次工具** `scripts/rename-project.py`（dry-run 报账 / `--apply` 真写盘 + 重生成派生件 + 收尾别名表）已就位并加分类闸：五类由 `EXEMPT_RULES` 机械认定——`bank-binding`（库侧标识：`manifests/project-aliases.json`、`engine/memory/hindsight/**`、`roles/memory-bindings.json`、脚本自身）、`history-doc`（历史记录：`CHANGELOG*`、`handoff/**`、`state/**`、`logs/**`、`docs/adr/**`、`docs/design/**`、`docs/adr-reconcile-*.md`、`.coding/**`、`kai-mode-structure-flow.html`，改了就篡改历史读数）、`fixture`（`scripts/tests/test_decoupling_gate.py`、`scripts/tests/test_rename_project.py`、`**/fixtures/**`，必须留旧名做样例）、`external-project`（`adapters/openbot/**`、`studio/**`、`scripts/map-write.py`、`docs/projects-index.md`，对侧项目没改名，先改就是指错仓）、`ticket-prefix`（`旧名#数字` 结构自证）；表内一律豁免不参与改写，表外一律归 `doc-example` 可改。`apply` 收尾只清本批真改过的 `data_face` 条目、`banks` 不动 `state` 只追加 `source_state=done`（库本体没迁就不许标 done；本仓库 2026-12-04 已迁完，`state` 另行标 `done`）。**关键结论（本批实测推翻前一版判断）**：主仓 dry-run 后四份文件全落 hold，`plan` 为空——两类 registry 的 19/8 处旧名根本不是「项目侧绑定值」，而是 `memory.shared_read` / `pending` / `banks` 逐字投影自正本 `roles/memory-bindings.json`；试跑过 `export-role-registry.py` 重生成，旧名一处没少，证明这批**不是靠改仓内文本能推进的**，单独改派生件反倒让它与正本不一致。故 W0 源侧的真正前置是 Hindsight 库迁移本身（当时 `banks.kai-vass.state` 由误标的 `done` 改回 `pending`，2026-12-04 迁移完成后已标 `done`），仓内旧名在迁移同批前保持原样。**票号口径**：`旧名#数字` 由 `chk_decoupling` 结构自证豁免（票号不可重编、重编会让 seed 与旧票对不上账），不再靠 `data_face` 挂着——这条是演练时才暴露的判据缺口（改名后 `data_face` 清零，票号会立刻被误判成未登记命中）；`data_face.count` 同步改为「不含票号」口径（role-registry 22→19、profession 11→8），脚本命中行数按同口径统计。分类与收尾口径锁在 `scripts/tests/test_rename_project.py` 8 例（hold 两类 / 派生件投影仍须 hold / 全 hold 时给结论且不写盘 / 普通绑定可改写 / 票号不计入行数 / apply 后留 hold 且 banks 仍 pending / `history-doc` 与 `fixture` 按路径豁免且不进改动清单 / 大写写法同样算命中）。 |

### 门禁读数（第四批收口，2026-12-04）

- `python scripts/doctor.py` → **45 项 ｜ 绿 43 ｜ 红 0 ｜ 跳过 2 ｜ 绿**。本次收口清掉的唯一红项是 `openbot-projection`（6 个落点 drift／missing），已跑 `render-openbot.py --apply` 同步，`--check` 六席全 `synced`；正本仍是唯一可编辑源，投影只是副本。
- `python scripts/plugin-check.py` → 7 插件 / 37 技能 / 0 项红。
- 全量回归：`python -m pytest scripts/tests` → **609 passed / 2 skipped，rc=0**（6 分 45 秒）。
- 仍跳过 2 项（环境依赖，非本 ADR 判据）：与 `ocr` 可执行文件缺失、外部服务未起有关。

### 门禁读数（skill-tests 补测与假红修复，2026-12-04）
- doctor 顶层 `--with-tests` 单次跑不完：三段串起来约 11 分 30 秒，超过单次 600 秒上限被中断。改为逐块实测，不靠顶层一次跑。
- 逐块读数：技能自带测试 4 个目录（core/skills/harness-audit、core/skills/kai-handoff、board/skills/board、dna/skills/dna-flywheel）→ **141 passed / rc=0**；`engine/tests` → **142 passed / rc=0**；`scripts/tests` → **609 passed / 2 skipped / rc=0**。合计 **892 passed / 2 skipped，0 红**。
- 补测扒出一个真缺陷（假红，非判据问题）：`engine/tests/test_kernel_ship_fixes.py` 两例在默认临时目录下必红。根因是 push 对账走 `fetch` + `rev-parse origin/<base>`，而临时根落在 `<仓同级>/.kai-mode-tmp` 时本地 remote-tracking ref 写不落盘——实测 `git update-ref refs/remotes/origin/main <sha>` 返回 0 但 ref 不存在，`push_matches_remote` 因此恒判假阴性；同一流程放到 `D:\Temp` 下则正常。属该路径下 git ref 写入被静默吞掉的环境故障，与代码逻辑无关。
- 修法（不迁就环境，改判据口径）：`engine/coding/worktree.py` 新增 `remote_head_sha()`，直接 `git ls-remote --heads origin <base>` 问远端 sha；`push_matches_remote()` 改为「本地 base == 远端 base」即真，不再依赖 fetch 写本地 ref。调用点 `engine/coding/shipping.py:153`、`worktree.py:206` 只用布尔值，语义兼容且更严（问的是远端是否真有这个提交）。测试断言同步改用 `wt.remote_head_sha()`。修后 `engine/tests` 在默认临时目录下 142 passed，`scripts/tests` 全量 609 passed / 2 skipped 无回归。
- 改 engine 后 `plugin-manifest` 报 engine 内容摘要漂移（预期内的锁跟随），跑 `python scripts/plugin-check.py --bump` 刷新 `manifests/plugins.lock.json`；复验 → **7 插件 / 37 技能 / 0 项红**，doctor 复跑回到 **45 项 ｜ 绿 43 ｜ 红 0 ｜ 跳过 2 ｜ 绿（rc=0）**。
- 已落地（0.50.0，2026-12-05）：`--with-tests` 单次跑不完的问题按拆段解决，未动门禁语义——`chk_skill_tests` 增 `TESTS_SCOPE`（all／skills／repo）按段采集目标目录，`run_checks(root, with_tests, tests_scope)` 透传，`scripts/doctor.py` 增 `--tests {none,all,skills,repo}`（`--with-tests` 等价 `all`）；实测 `--tests skills`＝4 个技能测试目录全绿（47 项｜绿 46｜红 0｜跳过 1），`--tests repo` 覆盖仓级 `scripts/tests`＋`engine/tests`。CI 按段串两次即可，不必提高超时上限。
- 同批落地（0.50.0）：ADR 索引 `docs/adr/README.md` 由 `scripts/gen-adr-index.py` 生成（50 份：accepted 45／proposed 3／unknown 2；unknown＝0001、0048 正文确无状态表述，不猜），doctor 新增第 47 项 `adr-index`（`--check` 对账，不一致即红）；`package-layout` 的「本仓 ADR 文件名」集合排除索引件 `README.md`（派生视图不是 ADR 本体，否则骨架里提到 README.md 的说明件会被误判夹带）。

### 门禁读数（W7 装备到位与登记，2026-12-04）
- 装备到位：`ocr` v1.14.9 (90457245) 独立二进制，`ocr delegate preview --from HEAD~1 --to HEAD --format json` 实跑 **rc=0**，4 total / 2 reviewable，`.md` 与测试文件按 `unsupported_ext`／`default_path` 精确排除，无人工干预。
- 登记闭环：`manifests/plugins.lock.json` 的 `external.ocr` 由 `missing` 改 `installed`，四字段齐、`reason` 改为安装位置说明、`blocked_item` 清空。`--bump` 后复查 `external` 段仍原样保留（未被刷锁抹掉）。
- 回归：`python -m pytest scripts/tests/test_plugin_lock_external.py -q` → **11 passed / rc=0**；`python scripts/plugin-check.py --bump` 与复验均 **7 插件 / 37 技能 / 0 项红**；`python scripts/doctor.py` → **45 项 ｜ 绿 43 ｜ 红 0 ｜ 跳过 2 ｜ rc=0**，与 W7 之前读数一致，无回归。
- 跳过 2 项仍是 `skill-tests`（未加 `--with-tests`）与 `install-sync`（按团长拍板保留现状），与 `ocr` 无关；前一批读数里「与 ocr 缺失有关」的表述在本批已不成立。

## References

- `docs/adr/0034-role-layer-three-homes-and-four-gates.md`（D1 三判据、D5 四门；本 ADR D7 显式沿用）
- `docs/adr/0036-role-core-specialist-and-preset.md`（D4 preset 起源）
- `docs/adr/0042-role-architecture-v2-4-dual-track.md`（双轨与 `primary`）
- `docs/adr/0044-doctor-checks-by-domain.md`（D2 加项规则；本 ADR D6 遵循）
- `docs/adr/0033-guild-role-layer.md`、`GLOSSARY.md:19-25,38,95,112-135`
- `roles/memory-bank-policy.md`（唯一家）、`roles/memory-bindings.json`
- `scripts/rolelib.py:306 validate_preset`、`scripts/doctorlib/common.py:63 DECOUPLE_DIRS`、`scripts/doctorlib/__init__.py CHECKS`（45 项）
- 审查底稿：`output/kai-mode-结构解耦-v3-事实核查-2026-12-04.md`、`output/kai-mode-结构解耦-v3-对抗审查-2026-12-04.md`
*（内容由AI生成，仅供参考）*
