---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_5f745220f8ac11f1b4df52540072b1e8
    ReservedCode1: RDx+Rmi4dyQL7/nkeFU+Ns45wdkj3MRqfrRNtABPFB5Bunhx5E6x7/jIx8EXIco1JuzINzZtwFr20/zX1rTD7k7r88Yfsaykm8oZ46VzmTSPi5KzcxjU4giZIX5nBnEk/4a901BfS6xBekitObWvOpoXzpKTg+6yoGe5UDz7HEtA/iXft/20fXG3i0o=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_5f745220f8ac11f1b4df52540072b1e8
    ReservedCode2: RDx+Rmi4dyQL7/nkeFU+Ns45wdkj3MRqfrRNtABPFB5Bunhx5E6x7/jIx8EXIco1JuzINzZtwFr20/zX1rTD7k7r88Yfsaykm8oZ46VzmTSPi5KzcxjU4giZIX5nBnEk/4a901BfS6xBekitObWvOpoXzpKTg+6yoGe5UDz7HEtA/iXft/20fXG3i0o=
name: goals
status: active
approved_by: human:kaikaikid
approved: 2026-12-18
sources: []
description: 委托榜（长期目标本）：方向与优先级唯一正本。
version: 1.0.0
updated: 2026-12-18
---
# 委托榜（长期目标本）
> 定位：方向与优先级的正本，不是规范也不是路线图。**委托榜**＝本文件；**委托板**＝`gold` 的入口接委托定域，两者不是一件事。
> 分界：`route.md` 收已冻结阶段；ADR 记单个不可逆取舍；`charter.md` 记原则底线；Hindsight 只作线索，冲突以本文件为准。 更新方式：手改本文件 → 跑 `python scripts/check-goals.py` → 7 项全绿再提交；格式细则见 `skills/goals/references/format.md`。
## 纲领

1. **唯一正本**：目标与优先级只写这里；做法、判据、步骤一律给指针（冻结路线 → `route.md`；不可逆取舍 → `docs/adr/`；门禁 → `scripts/check-goals.py`）。
2. **委托方守干净**：一条一行、六列齐、单条目标 60 字内，不写背景与证据。
3. **与 ADR 强关联、不确定即记账**：产生不可逆取舍就新开 ADR 并回填编号；看不清的落 `later` 行，台账写「为什么缓」与「重启条件」。

## 状态词（封闭四值）
`now` 本阶段焦点（同时最多 2 条，验收与下一步必填）｜`next` 已排期（两项必填）｜`later` 没排期（验收必填）｜`dropped` 主动砍掉（理由记在文末）。
## 目标表

| ID | 目标 | 状态 | 验收 | 下一步 | ADR |
|---|---|---|---|---|---|
| G-01 | kai-mode 作为唯一 home repo，其他项目一律按 kai-mode 规范开发 | `now` | 新项目经 `init-project.py` 落地率 100%；存量项目 `check-instance.py` 全绿 | 下一个新开项目走十二问＋双仓五题，不跳步 | 0051 |
| G-02 | 中央仓瘦身：砍掉冗余束缚，常驻 token 与仓体持续下降 | `now` | 常驻 skill description 总量 ≤ 12KB；`boards/`、`manual/` 生成物不入 git | 先清零引用脚本与生成物入 git 两处，再复测 token 基线 | 0016 |
| G-03 | 治理臂从靠自觉改为脚本判据 | `dropped` | 圣骑士、牧师各 ≥2 项能力有可机检门禁；doctor 全绿 | 按台账 P0 两项先上：处方 JSON、病历 JSONL（`skills/goals/references/arm-roadmap.md`） | 0044 |
| G-04 | 目标本自身接入 doctor 门禁 | `dropped` | `check-goals.py` 注册进 doctor，7 项常驻为门 | 待 G-01/G-02 状态稳定后再挂 | — |
| G-05 | 委托榜以 Skill 入库，委托方按统一格式书写 | `dropped` | `skills/goals` 过 `check-skill.py` 与 doctor；`check-entry.py` 正例全绿、反例判红 | 先立格式，再迁存量目标行 | — |
| G-06 | 治理臂缓办能力登记在册，缓而不丢 | `later` | 台账每条带「为什么缓」与「重启条件」，无一漏记 | 待治理臂缓办能力重新排期后再议 | — |
| G-07 | 白皮书六份正本立基：单 H1、统一元数据块、版本口径归一 | `dropped` | 六份 H1 各为 1；元数据块齐全；版本映射表成文 | 已完成（2026-12-18）：元数据块 #132、单 H1 #133、版本映射表 #134 均已落盘，理由见砍掉理由段 G-07 | — |
| G-08 | 规则收口：registry 与正文一一对应，ID 错名清零 | `next` | 按 kind×domain 分类计数对账，不硬凑条数等于正文份数（rules 41＝rule 36＋agent 5，含 agents-mode 草稿 6 条、security 观察档 4 条）；ID 错名 0 处 | 分类口径已施工（G08-A）；5 份 agents-mode 草稿因 BOM 漏登记已修复并登记，草稿定稿后复核计数再关 | 0044 |
| G-09 | 域层扩张为十一域加 shared，四件套全部有实体文件 | `later` | 十一域四件套齐全；examples 与 verify 空目录 0 | 待域扩张时点拍板后按编号索引施工 | — |
| G-10 | 载体补齐：DESIGN.md 九章、SECURITY、CONTRIBUTING、CLAUDE | `dropped` | 根目录四件在位；DESIGN.md 九章齐 | — | 0064 |
| G-11 | 门禁加固：doctor 按新增规则扩项，红项清零 | `later` | doctor 退出码 0；handoff-slots 转绿；新增判据逐条登记 | 待域层就位后按域写判据函数 | 0044 |
| G-12 | 委托榜挂接：每阶段目标按六列格式登记并随进度推进 | `next` | check-entry 正例全绿；ADR 索引与目录一致 | 每段收口即登记，不等阶段末尾补齐 | — |
| G-13 | 指路牌清算：grill-with-docs 转发壳与旧引用清零 | `dropped` | 活引用 0 行（method-pointers／upstream 清单／domain 三处同批清，单改一侧必红）；历史档案（design、ADR-0068）与 boards 生成物含该名按留档另账，不计入 | 已完成，证据见文末砍掉理由 G-13 段 | — |
| G-14 | 实例试跑：取一个真实项目仓走完整流程反向验证 | `later` | config-instance 与 decoupling-gate 绿；载体五件在位 | 待门禁加固完成后再试跑 | — |
| G-15 | 归档交接：handoff 六字段齐备，版本与变更记录同步 | `later` | handoff-slots 绿；VERSION 与 README 口径一致 | 待实例试跑收口后归档 | — |
## 备注

- G-01/G-02 来自团长既有明确要求；G-03/G-04 由本轮规划推得（否掉即改 `dropped`）；G-05/G-06 由 2026-12-16 定调推得：委托方只交干净条目，正文与台账另住指针件。
- G-07 与 G-01/G-02 语义相邻但互不覆盖：G-01 管项目按规范落地与唯一 home repo，G-02 管中央仓瘦身与 token/仓体下降，G-07 只管六份白皮书正本的元数据、单 H1 与版本口径归一（边界原文见 `docs/design/2026-12-16-框架重设计与端到端重构流程.md:282`）。
- G-10 的仓根四件（DESIGN.md / SECURITY.md / CONTRIBUTING.md / CLAUDE.md）2026-12-17 全部落盘，`package-layout` 与 `handoff-slots` 已登记四件为允许载体并转绿；清单不含 LICENSE，按 ADR-0064 D1 不建 LICENSE，依赖许可由仓根 `THIRD-PARTY-NOTICES.md` 承接。G-16 本轮白皮书查缺补漏（规则 005/006 改版、工作台令牌源定案、Phase 5 六项门禁映射、diagram-design 收编评估）已随 #73/#75 交付，按 60 行上限不再新占一行，留此备注作条目索引。
## 砍掉的理由

- G-03/G-04/G-05 已落地改 `dropped`（2026-12-17）；G-07 已落地改 `dropped`（2026-12-18）：六份元数据块（#132）、单 H1（#133）、版本映射表（#134）均已落盘，六份首行 frontmatter 八键齐、H1 各 1、check-goals 7/7。G-03 P0 四项证据：`skills/paladin/scripts/check-prescription.py`＋`skills/paladin/tests/test_prescription.py`（处方 JSON 校验）；`skills/priest/scripts/preflight.py --prescription`＋`skills/priest/tests/test_preflight.py`（缺处方 rc=1）；`skills/priest/scripts/record.py`＋`skills/priest/tests/test_record.py`（病历 JSONL）；`scripts/text-debt.py summary`＋doctor `goals-ledger`（底账同源）。改前 doctor `goals-ledger` ok「底账 goals 计数与 goals.md 一致：15 条（later 6／next 7／now 2），59 行」，现行 ok「15 条（dropped 5／later 5／next 3／now 2），59 行」（G-13 同日收口后读数）。证据清单见 `skills/goals/references/arm-roadmap.md` P0 表下 2026-12-17 落地段。
- G-04 已落地改 `dropped`（2026-12-17）——`check-goals.py` 注册进 doctor（`scripts/doctorlib/checks_governance.py:251` 的 `chk_goals`）。doctor 读数：`goals` ok「check-goals 7/7 项通过」；`python scripts/check-goals.py` 7/7、rc=0。
- G-05 已落地改 `dropped`（2026-12-17）——`skills/goals` 按 Skill 入库（doctor `install-set-match` 在册、frontmatter/skill-spec 49 份全绿），`check-entry.py` 正例与 canonical rc=0；doctor 读数：`governance-assets` ok「agent 资产 5 条；例外 0 条（到期 0）；金样例 10 条（normal 4／permission-denied 3／tool-failure 3）」。
- G-13 已落地改 `dropped`（2026-12-17）——方案 A′ 四步：判据落点在 `skills/principles/SKILL.md` §拷问一次一问（选项卡形态＋自由输入口两条已在位，本轮补收口串联句）；两处无源指认已修（`docs/skill-sources/sources.json` reason 统一指向 principles，`docs/method-pointers.md` 主表行改指本仓自有件 `grilling`）；宿主面 `.workbuddy/skills/grill-with-docs` 整目录已删（转发壳 SKILL.md＋已断链的 agents 符号链接，指向目标实测不存在）；活引用同批清零：`docs/method-pointers.md`（裁决句、主表行、缺件登记行）、`manifests/method-upstream.json`（categories 与 not_adopted）、`docs/agents/domain.md`，三文件 `git grep` 0 行、doctor `method-pointers` 不回退。
*（内容由AI生成，仅供参考）*
