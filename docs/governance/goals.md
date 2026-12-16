---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_5f745220f8ac11f1b4df52540072b1e8
    ReservedCode1: RDx+Rmi4dyQL7/nkeFU+Ns45wdkj3MRqfrRNtABPFB5Bunhx5E6x7/jIx8EXIco1JuzINzZtwFr20/zX1rTD7k7r88Yfsaykm8oZ46VzmTSPi5KzcxjU4giZIX5nBnEk/4a901BfS6xBekitObWvOpoXzpKTg+6yoGe5UDz7HEtA/iXft/20fXG3i0o=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_5f745220f8ac11f1b4df52540072b1e8
    ReservedCode2: RDx+Rmi4dyQL7/nkeFU+Ns45wdkj3MRqfrRNtABPFB5Bunhx5E6x7/jIx8EXIco1JuzINzZtwFr20/zX1rTD7k7r88Yfsaykm8oZ46VzmTSPi5KzcxjU4giZIX5nBnEk/4a901BfS6xBekitObWvOpoXzpKTg+6yoGe5UDz7HEtA/iXft/20fXG3i0o=
---

# 委托榜（长期目标本）

> 定位：方向与优先级的正本。不是规范，不是路线图。术语两分：**委托榜**＝本文件（目标清单）；
> **委托板**＝`gold` 的入口接委托定域，两者不是一件事。
> 与 `route.md` 的分界：`route.md` 收已冻结的实施阶段（Phase 1–5）；本文件收尚未冻结、会不定期改的目标与优先级。两者不互相复制条文。
> 与 ADR 的分界：ADR 记单个不可逆决策的取舍，定后不改，改写走新 ADR；本文件记目标与状态。目标推进中一旦产生不可逆取舍，才在 `docs/adr/` 落一条 ADR，编号回填到本表 ADR 列。
> 与 Hindsight 的分界：Hindsight 只存检索索引与变更痕迹，不作正本；两者冲突以本文件为准（同 G5：Hindsight 只作线索）。
> 更新方式：手改本文件 → 跑 `python scripts/check-goals.py` → 7 项全绿再提交。

## 纲领

1. **唯一正本**：目标与优先级只写这里；做法、判据、步骤一律给指针（冻结路线 → `route.md`；不可逆取舍 → `docs/adr/`；原则与底线 → `charter.md`；门禁 → `scripts/check-goals.py`）。
2. **委托方守干净**：一条一行、六列齐、单条目标 60 字内；不写背景、不贴证据、不写小作文。书写格式由 `skills/goals` 规约，细则在 `skills/goals/references/format.md`。
3. **与 ADR 强关联**：改一条目标前先查它牵着的 ADR 还成不成立；产生不可逆取舍就新开 ADR 并把编号回填；ADR 被新 ADR 取代时，回查引用它的目标行，该改状态就改。回链单向：目标 → ADR，ADR 正文不写回目标。
4. **不确定即记账**：看不清的落 `later` 行，不悬在对话里，也不硬上；每条缓办项在台账里写「为什么缓」与「重启条件」。

## 状态词（封闭四值）

| 值 | 含义 | 硬约束 |
|---|---|---|
| `now` | 本阶段唯一焦点 | 同时最多 2 条；验收与下一步必填 |
| `next` | 已排期，未开工 | 验收与下一步必填 |
| `later` | 想做，没排期 | 验收必填，下一步可空 |
| `dropped` | 主动砍掉 | 验收与下一步可空，但必须在「砍掉的理由」里留一行 |

## 目标表

| ID | 目标 | 状态 | 验收 | 下一步 | ADR |
|---|---|---|---|---|---|
| G-01 | kai-mode 作为唯一 home repo，其他项目一律按 kai-mode 规范开发 | `now` | 新项目经 `init-project.py` 落地率 100%；存量项目 `check-instance.py` 全绿 | 下一个新开项目走十二问＋双仓五题，不跳步 | 0051 |
| G-02 | 中央仓瘦身：砍掉冗余束缚，常驻 token 与仓体持续下降 | `now` | 常驻 skill description 总量 ≤ 12KB；`boards/`、`manual/` 生成物不入 git | 先清零引用脚本与生成物入 git 两处，再复测 token 基线 | 0016 |
| G-03 | 治理臂从靠自觉改为脚本判据 | `next` | 圣骑士、牧师各 ≥2 项能力有可机检门禁；doctor 全绿 | 按台账 P0 两项先上：处方 JSON、病历 JSONL（`skills/goals/references/arm-roadmap.md`） | 0044 |
| G-04 | 目标本自身接入 doctor 门禁 | `later` | `check-goals.py` 注册进 doctor，7 项常驻为门 | 待 G-01/G-02 状态稳定后再挂 | — |
| G-05 | 委托榜以 Skill 入库，委托方按统一格式书写 | `next` | `skills/goals` 过 `check-skill.py` 与 doctor；`check-entry.py` 正例全绿、反例判红 | 先立格式，再迁存量目标行 | — |
| G-06 | 治理臂缓办能力登记在册，缓而不丢 | `later` | 台账每条带「为什么缓」与「重启条件」，无一漏记 | 待 G-03 首批上线后再议 | — |

## 备注

- G-01、G-02 来自团长既有明确要求（2026-12-09 偏好人设记忆、2026-12-16 仓体精简任务）。
- G-03、G-04 由本轮规划推得，未逐条核准；团长否掉即改 `dropped` 并写理由。
- 单条目标篇幅上限 1 行 60 字以内，讲不清就拆成两条，不写小作文。
- G-05、G-06 由 2026-12-16 定调推得：委托方只交干净条目，正文与台账另住指针件。
- G-04 已于 2026-12-17 落地：`check-goals.py` 接入 doctor（`goals` 项，7/7 绿）。

## 砍掉的理由

（暂无。`dropped` 目标在此逐条记一行：ID＋为什么砍＋什么时候砍的。）
*（内容由AI生成，仅供参考）*
