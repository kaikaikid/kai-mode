---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_b8a8cf61f5f411f195f5525400f8a581
    ReservedCode1: ch32egX2nfBrCu0qt2VDsMQqtoW1NaS5xXLhxSl8L32rA1T+h8bsaZ22sbWRN2qrx4Zq4T/fCqsH3Pj3jKjiq+zKPQS8dvDHEHxxMKPzNNs1wQ15f/53M+hN2TfRv1yViYRVhoJZdBLwP8xVZWUVt5AiBhScIE3FoFkXzFRgi1mBSET7V9JiBDcJnpM=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_b8a8cf61f5f411f195f5525400f8a581
    ReservedCode2: ch32egX2nfBrCu0qt2VDsMQqtoW1NaS5xXLhxSl8L32rA1T+h8bsaZ22sbWRN2qrx4Zq4T/fCqsH3Pj3jKjiq+zKPQS8dvDHEHxxMKPzNNs1wQ15f/53M+hN2TfRv1yViYRVhoJZdBLwP8xVZWUVt5AiBhScIE3FoFkXzFRgi1mBSET7V9JiBDcJnpM=
---

# 0059 四层架构定案与工具层标签登记册

## Status
**proposed** — 2026-12-12。承接 ADR-0058 D1「ADR 先行」流程：本轮先做全仓文本体检取证（五批，374 件），取证结论推翻三条存量口径，故先立本案为决策正本，再施工。T0–T9 全绿后转 accepted。

## 事实基准（2026-12-12 实测，仓 HEAD 13c60b3，五批只读体检）

| 项 | 实测值 |
| --- | --- |
| 文本总量 | 359 份 md/mdx/txt / 2,023,162 B；五批覆盖 374 件 / 1,709,347 B（84%） |
| 常驻上下文面 | **23,424 B**（AGENTS.md 12,255 + 22 个技能 description 11,169） |
| 按需读取单件成本 | `gold` 22,111 B / 269 行；`upgrade-kai-mode` 256 行；`principles` 254 行；`set-kai-mode` 221 行 |
| 可物理瘦身 | 325,430 B（16.3%），其中 CHANGELOG 单件占 130,161 B |
| 职责正文跨层重复 | 6 组 / 22 处（`role-instructions` ↔ 四域壳 SKILL.md） |
| 跨文件重复句 | 批1 20 组 / 批2 82 组；重复段落批1 2 组 / 批2 16 组 |
| 共享正文被复制进渲染产物 | `adapters/{openbot,marvis}/agents/*.md` 8 处同句 861 B + 7 处同句 774 B |
| `adapters/profiles.json` | **干净**：只存 `role_instruction` 路径与 `skills` 名数组，零正文复制 |
| ADR-0058 与正本对照 | 19 条：一致 6 / 冲突 7 / 正本缺失 5 / 未覆盖 1 |
| ADR 互斥对 | 8 对（双正本并存）；真死链 12 条；近似重复 0 对 |
| `roles/scenes/` | 7 文件 / 4,699 B / **全仓零读取者**；首键 `no` 被 YAML 1.1 解析为 `False` |
| 同名不同内容场景卡 | `engine/skills/cast-route/references/scenes/` 另存 5 张（review 833 B vs 1,207 B） |
| 声明了但不存在（本批新发现） | 6 条硬缺，含 `ready.py`/`env-doctor.py`/`framework-gate.py`、`C-flywheel-skill-design.md`、`Shared/kai-team/...`、`roles/persona/<role>.json` |
| manifest 现状 | `install-profiles.json` 只有 core/full 粗分组；**无任何 tags/kind/load 字段**；`docs/canon.json` 无 tags |

## 问题

- **P1 职业层无据存在**：`ADR-0038:40` 建 `class_id=leader` 职业模板、落 `roles/classes/`——该目录从未创建。`ADR-0058:58` 已把落点改到 `roles/scenes/`、`leader` 改判 `project_lead` 字段。但 `ADR-0053:114` D8 写「0038 保留并对齐」，自相矛盾且裁决未传播：`GLOSSARY.md:46` 至今仍写「职业：角色层的底座……一个能力域」。**没有任何一条 ADR 支持职业层存在**。
- **P2 职责正文跨层重复**：同一批句子在角色指令与四域壳各写一遍（「一次只问一个」4 份逐字重复；「改正本/扩权限红线」3 份 + `paladin/SKILL.md:29`）。不是四层方案会造成重复，是现状已在重复，两侧正好是角色层与领域层。
- **P3 工具层无册可查**：技能/命令/脚本没有任何带标签的登记册，只能靠目录名猜归属；`install-profiles.json` 的 core/full 两档是唯一分组，无法回答「这件是通用还是某域专有」「该常驻还是按需」。
- **P4 声明与实体脱钩**：6 条硬缺（见上表），其中 `env-and-gates.md:25-27` 要求跑三个全仓不存在的脚本，属「文档骗 AI」的最坏形态。
- **P5 一个语义两个家**：`roles/scenes/` 与 `cast-route/references/scenes/` 同名不同内容；`docs/prompt-spec.md:8` 与 `docs/output-renderers.md:3` 输出契约双正本。
- **P6 死数据**：`roles/scenes/` 7 卡零读取者；`no:` → `False: 1` 使字符串键读不到，即便有读取者也是错的。
- **P7「降 80% token」目标口径错位**：常驻面仅 23,424 B，最激进压缩不过一半；真实浪费在按需读取的全文（单次 30–60 KB）。尺子必须换成**单任务上下文开销**。

## Decision

### D1 四层定案：职业层废除，角色层与领域层平级
| 层 | 独占内容 | 禁止持有 |
| --- | --- | --- |
| 装配层 | Profile：`role_id × domain_id × scene_id × capability_ids[]`，纯引用 | 任何正文 |
| 角色层 | 是谁：名字、脾气、记忆库、权限边界；只持 `domain_ids` | 职责正文（搬迁至领域层） |
| 领域层 | 这个领域怎么干：流程、判据、门禁、禁止项 | 谁在干、域外细则 |
| 场景层 | 这一趟走哪条路：调哪个域、preferred 能力、absorbs 谁 | 域内细则 |
| 工具层 | 技能/命令/脚本正本 | 复用任何上层文案 |

角色层与领域层**平级**，同挂装配层下；层级关系为**装配层 ⊃ 场景层 ⊃（角色层 ∥ 领域层）**，场景层选择用哪个角色与哪个领域的组合。**职业层不作独立层，`roles/classes/` 永不创建**。`GLOSSARY.md:46` 该条整条删除；`ADR-0038` 的 leader 职业模板部分由本案作废，`ADR-0053` D8 关于 0038 的保留声明同步失效。

### D2 工具层用标签登记，不做目录物理隔离
新建 `manifests/capability-registry.json` 为正本，每件能力一条，字段固定：

| 字段 | 取值 | 作用 |
| --- | --- | --- |
| `id` | 技能/命令/脚本名 | 唯一键 |
| `kind` | `skill` / `command` / `script` / `playbook` / `hook` | 决定加载方式 |
| `path` | 仓内相对路径 | 与实体核对 |
| `job` | 一句话职责（可判真假） | 冲突检测依据 |
| `domain` | `warrior` / `druid` / `hunter` / `paladin` / `null` | **`null`=通用件** |
| `scene` | 七场景子集或 `[]` | 路由可查 |
| `load` | `resident` / `on-demand` / `reference` | 渐进式披露三级 |
| `owns` | 独占的语义（数组） | 一个语义一个家的判据 |
| `not_owns` | 明确不碰的语义 | 防越界 |

**硬约束**：`owns` 内任一条目在全册只允许出现一次，重复即门禁失败——用一个字段把「一个语义两个家」变成机器可检。`load` 三级语义：`resident` 只进 description（≤200 B）、`on-demand` 正文按需读（≤120 行）、`reference` 判据表最后才读。不建新目录，分类靠 tag 查询。

### D3 make-agent 升为四能力载体，一条 playbook 对一层
现有 `playbook-interview` / `playbook-mine-history` / `playbook-draft` / `playbook-verify` 保留为方法论；新增四条产出型 playbook，各自只写一层该产出什么：

| 能力 | 产出 | playbook | 落点 | 验收 |
| --- | --- | --- | --- | --- |
| 设计角色 | 谁+脾气+记忆+权限，只持 `domain_ids` | `playbook-role.md` | `roles/role-instructions/` | 无职责正文 |
| 设计领域 | 流程+判据+门禁+禁止项 | `playbook-domain.md` | `core/skills/<domain>/` | SKILL.md ≤60 行 |
| 设计场景 | call/prefer/absorbs 路由 | `playbook-scene.md` | `roles/scenes/` | 十键齐且首键为 `seq`；正文卡 `<scene>.task.md` 按读取者需不需要再建 |
| 设计工具 | 技能/命令/脚本，可跑可检 | `playbook-tool.md` | `core/skills/<tool>/` | `check-skill.py` 通过 |

四能力共用一道门：`check-skill.py` + 新增 `scripts/check-registry.py`。**无脚本不算交付**。

### D4 文本债务处置：分档 + 双交付 + 挂门禁
1. 五批分档结论作为处置依据：A（重述上层，删）/ B（可机检，转 lint 或 test）/ C（不可约，留）/ D（纯指针，合并）。
2. 每个改造批次必须**双交付**：证据表 + 可复跑脚本。脚本未挂进 `doctor` 前，该批结论只算候选。
3. `CHANGELOG.md` 按「最近 20 条 + 指针」瘦身（省 130,161 B，脚本零读取，安全）。
4. 明确不追「仓体积砍 80%」：物理下界为 16.3%。降 token 的判据改为**单任务上下文开销**，目标从 30–60 KB 压到 ≤8 KB，靠 `load` 三级 + 超长技能拆 references 实现。

### D5 死数据与幽灵声明清理
1. `roles/scenes/` 首键 `no` 改 `seq`（避开 YAML 1.1 布尔解析），并接上真实读取者；未接上读取者之前，该目录不算生效。
2. 场景卡拆两件，一个语义一个家：`roles/scenes/<scene>.md` 只存十键元数据（这一趟走哪条路），`roles/scenes/<scene>.task.md` 存正文（怎么干，进提示词）。前者的读取者是注册表 `scene` 字段与路由的 `call` 交叉校验；后者只给真会拼进提示词的场景建，没有读取者的正文卡不建。
3. `engine/skills/cast-route/references/scenes/` 5 张同名卡**删除**，正文逐字迁入 `roles/scenes/<scene>.task.md`，`route.py` 改读正文卡；正本唯一归 `roles/scenes/`。
4. 6 条硬缺逐条处置：三个幽灵脚本（`ready.py`/`env-doctor.py`/`framework-gate.py`）二选一——要么补实现，要么从 `env-and-gates.md` 删除引用；其余 3 条悬空指针改指真实落点或删除。
5. `docs/prompt-spec.md` 与 `docs/output-renderers.md` 的输出契约双正本合一，正本归 `roles/output-contract.md`。

## 任务表

| 编号 | 动作 | 验收口径 | 依赖 |
| --- | --- | --- | --- |
| T0 | 五批证据合总账 | 一张总表：件数/字节/分档/可删/硬伤，数字与五份批次报告一致 | — |
| T1 | 建 `manifests/capability-registry.json` | 覆盖 `core/skills/*` 全部技能 + `core/commands/*` + `scripts/*.py`；每件七字段齐；`owns` 全册无重复 | — |
| T2 | 写 `scripts/check-registry.py` | 六项校验：path 存在、id 唯一、owns 唯一、domain 合法、load 合法、registry 与实体双向无遗漏；rc=0 | T1 |
| T3 | 职责正文搬空 | 6 组 22 处职责正文从 `role-instructions` 移出或改为指针；`doctor` 全绿 | T1 |
| T4 | 场景卡修正 | 首键改 `seq`；`cast-route/references/scenes/` 5 卡删除，正文逐字迁入 `roles/scenes/<scene>.task.md`（一卡两件，无读取者的正文卡不建）；`route.py` 改读正文卡；7 张元数据卡有真实读取者（注册表 `scene` 字段与路由 `call` 校验） | T1 |
| T5 | ADR 口径统一 | `GLOSSARY.md:46` 职业条删除；0058 加「取代 0038 leader 部分」声明；无残留「职业层」表述 | — |
| T6 | 四 playbook 落地 | 4 文件存在且各 ≤120 行；`playbook-*.md` 均被 SKILL.md 路由表引用 | — |
| T7 | 幽灵声明清理 | 6 条硬缺逐条给出「补实现/删引用」结论；`env-and-gates.md` 不再引用不存在脚本 | — |
| T8 | CHANGELOG 瘦身 | 留最近 20 条 + 指针；`doctor` 全绿；引用它的 6 处强引用仍可达 | — |
| T9 | 索引与收口 | `gen-adr-index.py --check` rc=0；本案转 accepted；推送 | T0–T8 |

## 未决（等团长拍板）
1. **`registry` 覆盖面**：是否纳入 `dna/` 与 `engine/skills/`（两者都在从属位置）。默认**只收 `core/` + `scripts/`**，`dna/`/`engine/` 待其归属裁清后再入册。
2. **职责正文搬空方向**：A 只留指针 / B 正文整体归领域层、角色指令只剩 `domain_ids`。默认按 **B** 执行（符合 D1「角色层禁止持有职责正文」），团长未否决即照此办。
3. **三个幽灵脚本**：A 补实现 / B 删引用。默认按 **B** 执行（补实现等于新增三个未定义职责的脚本，超出本轮范围）。

---
*（内容由AI生成，仅供参考）*
