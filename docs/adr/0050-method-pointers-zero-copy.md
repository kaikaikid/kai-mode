# 0050 方法指针式接入：零副本、清单可校验、死指针对账

## Status

**retired** —— 2026-12-17 按 ADR-0068 退役；本 ADR 结论仅作历史记录，不再作为施工依据。接任正本：[0068 全量收编外部技能](0068-full-fork-external-skills.md)。原状态：**accepted** —— 2026-12-05 用户拍板「同意，继续推进」后转正；起草于 2026-12-05。取代 ADR-0026（fork 通用方法）的口径，并把 2026-11-04 的「方法指针」临时裁决升成受门禁约束的正本。

审查证据（2026-12-05，转 accepted 之前实测）：`doctor --with-tests` 46 项｜绿 45｜红 0｜跳过 1｜rc=0；
仓级 `scripts/tests` 609 passed、2 skipped；`method-pointers` 项读数＝上游 38 项（27 项逐条给约束／11 项只登记名字）、
1 项登记不引入、无死指针、本仓 38 件零副本。已知边界：清单缺件时按旧仓 skip（见 D6 适用面边界）。

取代前置：ADR-0026（保留原文作历史记录，不再作为施工依据）。

## Context

上游方法仓 `mattpocock/skills` 提供一批通用工程与效率方法（当前 `main` = `59db609`，实机盘点 38 项）。
本仓历史上有两种接法，都失败过：

| 接法 | 表现 | 后果 |
|---|---|---|
| 抄正文（ADR-0026） | 本仓维护上游方法的副本，到期对账 | 副本漂移＋对账成本，收益为负 |
| 只写指针、无校验（2026-11-04 临时裁决） | `docs/method-pointers.md` 43 行、登记 8 条 | 覆盖率不足，且出现**死指针**：`security-review` 在上游与中央库都不存在 |

实机读数（本轮）：

| 面 | 读数 |
|---|---|
| 上游分类 | engineering 20 / productivity 7 / in-progress 7 / misc 4 |
| 上游件数 | 38（无 `deprecated` 内容） |
| 本仓登记项 | 8 条，其中 1 条死指针（`security-review`） |
| 本仓自持技能 | registry 38 项（core 18 / studio 13 / engine 2 / ops 2 / dna 1 / intake 1 / board 1） |
| 与上游同名件 | 0（零副本现状成立） |
| 校验 | doctor 45 项，无一项检验过指针表覆盖率与指针对账 |

缺口是三件事：**覆盖率**（38 项只登记 8 项）、**正确性**（死指针无人抓）、**可重复**（清单只活在人的记忆里）。

## Decision

### D1 零副本为准，不 fork 上游任何件

本仓不存上游方法正文，任何「为了离线可用」而复制正文的提案都按本条驳回。
判断标准是机器可判的：**本仓技能目录名 ∩ 上游清单 = ∅**。

### D2 上游清单进仓，成为可校验的数据源

新增 `manifests/method-upstream.json`（schema `kai-mode-method-upstream/1`），记录：

- `source`：repo / ref / commit / 核对日期——**commit 是快照锚，不是追踪目标**；
- `categories`：四档全量件名（engineering / productivity / in-progress / misc）；
- `constraint_required`：必须逐条给约束的档（engineering、productivity）；
- `name_only`：只登记名字与用途的档（in-progress、misc）；
- `not_adopted`：上游有、本仓决定不引入的件及其理由（当前 1 项：`teach`）。

清单只增删「件名」，不存正文、不存 description。上游改名/删件时改这一个文件，指针表随门禁报红。

### D3 指针表分四档写，约束只对稳定档下

`docs/method-pointers.md` 结构固定为：口径三条 → 主表（engineering 20 ＋ productivity 7，逐条「何时用＋本仓约束」）
→ in-progress 7（只列名与用途）→ misc 4（只列名与用途）→ 本仓自有件逐条理由 → 缺件三格 → 入口双轨 → 退役说明 → 为什么。

约束句只对稳定档写：`in-progress` 与 `misc` 变化快，**给它们写约束等于给自己制造对账债**。

### D4 本仓自有件逐条给「为什么不引上游」

registry 38 项里的全部自有件（含退役件）在本表逐条一行理由。理由要落在「本仓绑了什么」
（职权模型、席位、输出契约、宿主接线），而不是空话「本仓独有」。
退役件标 ⚠ 并写明不得作为现行入口。

### D5 死指针一律改指本仓件或降级为缺件登记

`security-review` 改指本仓 `studio/skills/security-review-desk`，并在缺件三格写明
「本仓自有，上游无对应件」。规则：**表里出现的上游名必须在 `manifests/method-upstream.json` 里存在**，
否则门禁判红；确实需要指本仓件时，写成「本仓件＋一句无上游对应」。

### D6 门禁新增一项 `method-pointers`（并入现有 doctor，不新开脚本）

在 `scripts/doctorlib/checks_skills.py` 写 `chk_method_pointers`，在 `CHECKS` 登记一行
（ADR-0044 D2：加项的唯一动作是写函数＋登记一行）。判据四条：

1. `manifests/method-upstream.json` 与 `docs/method-pointers.md` 都在且可解析；
2. `constraint_required` 档的每个件名在指针表出现；`name_only` 档的每个件名也在表里出现；
3. `not_adopted` 的每个件名在表里出现（作为「不引入」登记，不得静默消失）；
4. 主表第二列出现的上游名必须属于清单（抓死指针）；本仓技能目录名不得与上游清单相交（抓零副本）。

适用面边界（与 `package-layout` 同例，2026-12-05 补）：`manifests/method-upstream.json` 不存在时判 `skip`
（旧仓／不含本契约的仓不适用），清单在而 `docs/method-pointers.md` 缺失仍判红——契约一旦宣告就必须兑现。
故此新增项不改变「处处合规的假仓全绿」这一测试基底（`scripts/tests/test_doctor.py`）。

### D7 宿主入口双轨本轮不动，只登记

宿主根 `.claude/skills` 现为「符号链接为主＋多个实体目录残留」的混合态，两种入口都能解析到同一份正文，
零副本不受影响。**收口属删除动作，须单独裁决**；本轮只在指针表写明调用口径（按名从中央库或投影层取），
并把双轨登记为已知偏差。

## Consequences

- 好的一面：上游清单、覆盖率、死指针、零副本四件事从「人的记忆」变成「门禁读数」；上游改名只需改一个 JSON。
- 代价：多一个 manifests 文件要跟；上游 commit 前进时不自动报红（`source.commit` 是快照锚，不是追踪器）——
  这是有意的：**不追账**是本 ADR 的立场，不是遗漏。
- 遗留：宿主根双轨未收口；上游 in-progress 档随时可能改名，届时门禁会红，需改 JSON 而非改指针表正文。
- 事实修正：本轮实机核对上游时确认 `software-factory`、`perfect-docs`、`argument-hint` **并不存在于上游**，
  此前讨论中「in-progress 9 项含这两件」「上游 40 项」的读数作废；`teach` 确实存在且本仓决定不引入。
