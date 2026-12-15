# 0060 round-exchange 契约归属与版本约定：正本随插件分发，两侧测试各守一半

## Status

**accepted** — 2026-12-15。契约正本、机器可读 schema、两侧守卫测试与版本约定同批落地，非提案。

## 事实基准（2026-12-15 实测）

| 项 | 实测值 |
| --- | --- |
| `references/run-contract.md` 第 69 行原文 | 「`--round-file` 读外置中间格式（`Shared/kai-team/dna-audit/round-exchange-contract.md`，**外置依赖，未随仓分发**，仓内无此目录）」 |
| 该外部路径实际存在性 | 三个候选路径与 `D:\kaikaikid` 顶层均不存在；顶层无 `Shared` 目录 |
| 契约真实产出方 | `kai-studio/backend/services/media/asset_category_tag_service.py::export_exchange`，形状 `{round_id, locus_key, records[], flywheel_connected}` |
| 契约真实消费方 | `dna/skills/dna-flywheel/scripts/dna_flywheel.py::cmd_evaluate --round-file` |
| 消费方硬校验 | 仅 `raise ValueError("round-file 必须是 {round_id,locus_key,records[]} 形状")`（第 314 行），无字段级校验 |
| 飞轮真实读取的 record 键 | `asset_id` / `subfield_key` / `human_allele_id` / `ai_allele_id` / `verdict` / `replaced_by_allele_id`（六键，无死字段） |
| 既有测试 | 本侧仅 `tests/test_round_bridge.py`（测形状与指标，不测契约）；kai-studio 侧零契约测试 |

## 问题

1. **契约悬空**：唯一权威声明指向一个不存在的仓外路径，任何人按文档去核都会落空。飞轮的 `--round-file` 实际靠工作台源码的形状惯性运行，契约文本不承担任何约束力。
2. **字段级无守卫**：飞轮只拦顶层四键。`asset_id` 为空会经 `str()` 变成字面量 `"None"` 静默进样本键；`subfield_key` 为空会落进 `"-"` 桶。两者都不报错，只让 `by_subfield` 分账失真——这是最难查的一类缺陷。
3. **变更无版本锚**：两侧无共同版本号，改字段语义时无法判断谁该先动、谁必须迁移。
4. **测试错位**：能发现字段漂移的只有产出方，而产出方此前零测试；消费方测试再密也测不出产出方多写/少写字段。

## Decision

### D1 契约正本随插件分发，落在 references/ 同目录

正本 = `dna/skills/dna-flywheel/references/round-exchange-contract.md`，与 `run-contract.md` 并列。**废除** `Shared/kai-team/dna-audit/` 这一外部路径表述，`run-contract.md` 第 69 行同步改写为「随插件分发，正本在同目录」。

理由：契约是飞轮 `--round-file` 的输入前提，不是第三方依赖。插件装到哪，契约就跟到哪，安装件自洽。方向相反的 `run-contract.md`（飞轮 → 工作台）已是同目录先例，两者对称。

### D2 机器可读定义与正本同目录

`references/round-exchange.schema.json`（JSON Schema 2020-12），`$id` 与正本版本号同步。人读正本管语义，schema 管机器判定，两者同目录同版本，不允许分离存放。

schema 对 `replaced_by_allele_id` 加条件约束：该键出现 ⇒ `verdict` 必须为 `rejected`。这是产出方实现里的隐含约定，此前只活在代码分支里。

### D3 两侧测试各守一半，不重复不越界

| 守卫 | 位置 | 守什么 |
| --- | --- | --- |
| 契约自洽 | kai-mode `dna/skills/dna-flywheel/tests/test_round_exchange_contract.py` | schema 必填/可选集 **逐字等于** 飞轮真实消费键集；按必填集构造的最小记录必须能跑通 evaluate；null 语义与 `samples` 口径成立；两文互指；禁止回退到「外置依赖」表述 |
| 产出合规 | kai-studio `backend/test/test_round_exchange_export_contract.py` | `export_exchange` 信封四键与 `round_id` 补零；`(asset_id, subfield_key)` 聚合唯一；产出字段集 ⊆ 契约允许集且覆盖必填集；真跑产出交 schema 判定；人工留空样本不被吞 |

关键取舍：**飞轮不加字段级运行时校验**。理由是飞轮面向多来源轮次文件，硬拦字段会把上游缺陷变成飞轮崩溃，掩盖真正该修的地方；字段质量由产出方测试在合并前拦住，成本更低、定位更准。

### D4 版本二分，破坏性变更不原地改

- 兼容变更（新增可选字段、新增 verdict 枚举值）→ 契约次号 +1，飞轮可继续忽略新字段。
- 破坏性变更（改必填、改字段语义、改 null 语义）→ **不得原地改**，新建 `round-exchange-contract-v2.md` 并让飞轮按版本分流，旧文件保留至消费方全部迁移完成。
- 契约变更必须同步 bump `dna/.claude-plugin/plugin.json` 的 `version`。仓根 `CHANGELOG.md` 按**仓版本节**留痕，不随插件小改单独开节——仓版本正本＝`VERSION`，插件补文档不足以触发一次仓发布。
- 本轮：插件 `0.1.0 → 0.1.1`（纯契约与测试，未动运行时逻辑）；契约版本 `v1.0`；仓版本维持 `0.58.0` 不动，待下次仓发布并入 CHANGELOG。

### D5 变更顺序固定为契约 → 测试 → 实现

先改正本与 schema，再改两侧测试（此时必红），最后改实现转绿。禁止先改代码再补文档——那正是本案悬空的成因。

## 任务表

| # | 任务 | 落点 | 状态 |
| --- | --- | --- | --- |
| T1 | 契约正本 | `references/round-exchange-contract.md` | done |
| T2 | 机器可读 schema | `references/round-exchange.schema.json` | done |
| T3 | 改写 `run-contract.md:69` 外部路径表述 | `references/run-contract.md` | done |
| T4 | 飞轮侧契约自洽测试 | `tests/test_round_exchange_contract.py`（8 passed） | done |
| T5 | 工作台侧产出自校验测试 | `backend/test/test_round_exchange_export_contract.py`（7 passed） | done |
| T6 | 插件版本 | `dna/.claude-plugin/plugin.json` 0.1.0 → 0.1.1（仓 `VERSION` 0.58.0 不动） | done |

## 已决（2026-12-15，#52 定）

结论：两项均以契约正本现状为准，**不改数据结构、不改飞轮、不 bump 版本**。核实后确认本节此前属于文档滞后——`round-exchange-contract.md` §1 已把两字段分别定性为「飞轮是否消费：否（仅审计）」与「否（仅溯源）」，所谓未决实为 ADR 未跟正本同步，不是真开口。

1. **`locus_key` 双轨——判「结构性已保证，不加运行时校验」**。原候选 A（飞轮加 warn）、B（顶层必等于 records 唯一 `locus_key`）均**技术不可行**：产出方 `export_round` 写入的 records 元素**不含** `locus_key` 字段，顶层该值在 records 内没有可比对对象；若要实现对，必须给每条 record 补 `locus_key`，属形状变更且与顶层信息冗余。顶层正确性由产出路径结构性保证——`export_round` 查询条件为 `AssetCategoryTag.locus_key == locus`，他座记录不会混入；该不变量由产出方测试封口（#54）。飞轮维持「不做字段级校验」的既有取舍，不新增运行时分支。
2. **`flywheel_connected`——判「保留必填、定性为溯源标注」，三候选均否决**。否决 A（参与分账筛选）：产出方恒传 `True`，筛选恒真、零信息量，新增无人验证的分支等于把「写了没人读」升级为「没人读还要维护」；否决 B（降级为可选）：唯一产出方恒传该值，放宽必填没有真实需求支撑，只会让各消费方自兜默认值、契约松散化；否决 C（直接删）：破坏性变更须走 v2 新文件 + 飞轮版本分流（D4），成本不对等、收益为零。重评触发条件：出现第二个产出方，或飞轮真正引入接入态判定时，随 v2 窗口一并处置。**现记为已知技术债，非悬项。**

版本口径：两项均无形状变更 → 契约维持 v1.0，`dna/.claude-plugin/plugin.json` 不 bump（依 D4）。承接实现票 #54（仅产出方测试加固，不动契约正本）。
