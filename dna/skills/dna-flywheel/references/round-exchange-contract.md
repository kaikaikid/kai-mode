# round-exchange 契约（v1.0）

工作台 ↔ 飞轮之间的**交换格式**正本。本文件随 dna 插件分发。

- 产出方：kai-studio（工作台）`backend/services/media/asset_category_tag_service.py::export_exchange`
- 消费方：dna-flywheel（本插件）`scripts/dna_flywheel.py::cmd_evaluate --round-file`
- 机器可读定义：同目录 `round-exchange.schema.json`
- 对端契约：飞轮 → 工作台的运行输出见同目录 `run-contract.md`（方向相反，勿混）

本契约只约束**单向**形状：工作台喂给飞轮的素材标注轮次。飞轮回给工作台的运行输出不在本文件范围内。

## 1. 顶层形状

```json
{
  "round_id": "round-001",
  "locus_key": "texture",
  "records": [],
  "flywheel_connected": true
}
```

| 字段 | 类型 | 必填 | 飞轮是否消费 | 说明 |
|---|---|---|---|---|
| `round_id` | string | 是 | 是 | 轮次标识，格式 `round-<三位数字>`，由 `round_no` 补零生成。`cmd_evaluate` 在未显式传 `--round-id` 时回填该值到输出 envelope |
| `locus_key` | string | 是 | 否（仅审计） | 基因座键。产出方已用 `validate_locus_key` 校验，退役座（`RETIRED_LOCUS_KEYS`）直接抛错不导出。飞轮侧不重校验，**以 `records[].subfield_key` 为实际分账依据** |
| `records` | array | 是 | 是 | 逐条标注记录，见 §2。为唯一被索引的数组；缺该键即判形状不合法 |
| `flywheel_connected` | boolean | 是 | 否（仅溯源） | 本轮是否接入飞轮。用于区分「工作台自采轮次」与「飞轮联动轮次」，飞轮当前不参与判定，保留供后续分账 |

形状不合法时飞轮抛 `ValueError("round-file 必须是 {round_id,locus_key,records[]} 形状")`，进程退出码 2。

## 2. records[] 逐项

```json
{
  "asset_id": "asset_uuid",
  "subfield_key": "texture",
  "human_allele_id": "texture-002",
  "ai_allele_id": "texture-002",
  "verdict": "confirmed",
  "replaced_by_allele_id": "texture-003"
}
```

| 字段 | 类型 | 必填 | 飞轮消费路径 | 说明 |
|---|---|---|---|---|
| `asset_id` | string | 是 | `_round_records` 与 `by_subfield` 的样本键 | 素材 UUID。飞轮按 `str()` 归一，`None` 会变成字符串 `"None"`，**产出方必须保证非空** |
| `subfield_key` | string | 是 | `by_subfield` 的分账键 | 子字段键。缺失或空时飞轮落到 `"-"` 桶，不报错但会污染分账，产出方必须给值 |
| `human_allele_id` | string \| null | 是（可为 null） | 派生 `gold.alleles` | 人工标注的等位。非空 → `gold.alleles=[值]`；null → `gold.alleles=[]`，**仍产出 gold 记录** |
| `ai_allele_id` | string \| null | 是（可为 null） | 派生 `pred.alleles` | AI 标注的等位。非空 → `pred.alleles=[值]`；null → `pred.alleles=[]`，**仍产出 pred 记录** |
| `verdict` | string \| null | 是（可为 null） | `by_subfield` 的 confirmed/rejected 计数 | 取 `confirmed` / `rejected` / `pending` / null。仅 `confirmed`、`rejected` 进分账；`pending` 与 null 只计入 `samples` |
| `replaced_by_allele_id` | string | 否 | `by_subfield` 的 rejected_with_replacement 计数 | 仅在 `verdict=rejected` 时携带；有值即计入「驳回并给了替代」 |

### 2.1 null 语义（硬规则）

两侧 null **不等价于缺失**，是显式业务事实，飞轮不得改写任一侧：

| 情形 | 含义 | 飞轮产出 |
|---|---|---|
| `human_allele_id: null` | 人工显式留空（判定「无此特征」） | `gold.alleles=[]`，该样本仍参与计算并计入 `samples` |
| `ai_allele_id: null` | AI 无候选 | `pred.alleles=[]`，该样本仍参与计算；人工有值则计 `fn` |

因此 `records` 长度恒等于 `metrics.samples`。**不存在「空记录被丢弃」的路径**。

### 2.2 gold / pred 派生

```
gold[i] = {asset_id: records[i].asset_id, alleles: records[i].human_allele_id ? [值] : []}
pred[i] = {asset_id: records[i].asset_id, alleles: records[i].ai_allele_id ? [值] : []}
```

派生后走与旧 `--gold/--pred` 完全相同的集合级 micro/macro/tp/fp/fn 计算。`--round-file` 与 `--gold/--pred` **互斥**。

## 3. 产出口径（产出方义务）

1. **按 (asset_id, subfield_key) 聚合**：同一素材同一子字段只产出**一条** record，human/ai 两侧合并进同一条，禁止拆两行。
2. **human 侧取 `source=human` 行，ai 侧取其余行**；`source` 空值按 `human` 处理。
3. **旧七类与 `__deprecated__` 行排除**，不得进 records。
4. **退役基因座不导出**：`locus_key ∈ RETIRED_LOCUS_KEYS` 直接抛 `CategoryTagError`。
5. `verdict` 取 ai 侧行的值，缺省补 `"pending"`；`replaced_by_allele_id` 仅在该值非空时出现（不写 null 键）。

## 4. 校验归属

| 校验项 | 归属 | 失败表现 |
|---|---|---|
| 顶层四键存在、`records` 为数组 | 飞轮（运行时） | `ValueError`，退出码 2 |
| `asset_id` / `subfield_key` 非空 | **产出方**（见 §3） | 飞轮不拦，会静默归入 `"None"` / `"-"` 桶 |
| `locus_key` 合法且非退役 | **产出方** | `CategoryTagError` |
| record 字段集 ⊆ §2 允许集 | **产出方**（测试拦截） | 由 `backend/test/test_round_exchange_export_contract.py` 守住 |
| schema 与飞轮实际消费键一致 | **飞轮侧**（测试拦截） | 由 `tests/test_round_exchange_contract.py` 守住 |

飞轮**不做**字段级 schema 校验，这是有意的：飞轮面向多来源轮次文件，只硬拦形状；字段级质量由产出方自校验保证。

## 5. 版本与变更

- 本契约版本 **1.0**，与 `round-exchange.schema.json` 的 `$id` 同步。
- **向后兼容变更**（新增可选字段、新增 verdict 枚举值）：契约版本次号 +1，schema 加字段，飞轮可继续忽略新字段。
- **破坏性变更**（改必填、改字段语义、改 null 语义）：契约版本主号 +1，且**不得原地改**，须新建同目录 `round-exchange-contract-v2.md` 并让飞轮按版本分流；旧文件名保留至消费方全部迁移。
- 飞轮侧对应版本：`dna/.claude-plugin/plugin.json` 的 `version`；本契约变更必须同步 bump 并在 CHANGELOG 留痕。
- 变更前先改本文件与 schema，再改两侧测试，最后改实现——顺序不可颠倒。
