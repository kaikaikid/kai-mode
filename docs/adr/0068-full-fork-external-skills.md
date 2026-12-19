# 0068 全量收编外部技能：取代零副本指针口径

## Status

**accepted** — 2026-12-17。团长拍板「全 fork，版本改动统一维护也方便，我打包也方便」，并经确认卡选择「全 fork ＋ 撤中央库 21 件」（历史计划读数：36 件收编／21 件撤除）。本 ADR 取代 ADR-0050 的 D1（零副本）与 D2/D3（上游清单四档＋指针表逐条约束）；ADR-0050 同日转 retired。规范口径按本 ADR 落地；现行读数：35 件收编（`grill-me` 与 `teach` 不引入）、中央库同名件撤除 29 件＋本仓回装副本 3 件撤除（实测见 D3 补记与影响面）；36 件/21 件为施工前的历史计划读数。

## 事实基准（2026-12-17 实测）

| 项 | 实测值 |
| --- | --- |
| 上游清单现状 | `manifests/method-upstream.json`：`constraint_required`＝engineering、productivity；`name_only`＝in-progress、misc；`copy_forbidden: true`；源 `mattpocock/skills` main @ `59db609` |
| 四档件名总数 | 21 ＋ 6 ＋ 7 ＋ 4 ＝ 38 |
| 本仓指针表登记 | `docs/method-pointers.md` 主表 29 项（engineering 21 ＋ productivity 8） |
| 中央库同名件 | 21 件存在：`codebase-design`、`diagnosing-bugs`、`domain-modeling`、`implement-spec`、`improve-codebase-architecture`、`pr`、`prototype`、`research`、`retro`、`setup-matt-pocock-skills`、`tdd`、`to-spec`、`to-tickets`、`triage`、`wayfinder`、`wizard`、`writing-plans`、`in-your-own-words`、`to-questionnaire`、`wait-what`、`writing-for-agents` |
| 中央库无同名件 | 6 件：`ask-matt`、`code-review`、`grill-with-docs`、`implement`、`grill-me`、`teach` |
| 本仓已 fork 的同名件 | `handoff`、`grilling`（ADR-0050 的 `not_adopted` 已登记） |
| 守卫判据位置 | `scripts/doctorlib/checks_skills.py`：`method-pointers` 项按四档件名查指针表覆盖，缺项即红 |
| 收编流程 | `skills/fork-skills/references/fork.md` 七步：落正文→source.md 四件→四处登记→撤中央库同名件→门禁 |

## 问题

ADR-0050 的零副本口径在本仓实测为负收益（抄正文＝副本漂移＋对账成本），因此改为指针式接入。但它把两件不同的事捆在了一起：

1. **版本与打包**：指针式接入意味着本仓不含上游正文，整包分发时不完整，跨机离线不可用，版本也不由本仓钉住。
2. **维护责任**：零副本把上游更新与本仓对账的负担降到零，代价是本仓对上游无控制力。

团长本轮的实际诉求是打包完整与版本自管，这两条与零副本不可兼得，故需新裁决而非补丁。

## Decision

### D1 上游四档 38 项全部收编为本仓自有件

`skills/<原名>/` 落正文，目录名＝frontmatter name，沿用原名不加前缀（fork-skills 硬规则 1）。四档不再区分「逐条给约束」与「只登记名字」，一律收编。

例外：`teach`、`grill-with-docs` 维持 ADR-0050 的不引入裁决（前者增量仅「面向用户讲解」一场景，本仓 `how`／`why`／`sharpen` 已覆盖；后者是纯转发壳，无自有规范）。其余 36 项全部收编（历史计划读数，后修正为 35）。 2026-12-17 修正：团长裁定 `grill-me` 不要（纯转发壳，正文仅一句转发 `grilling`，比照 `grill-with-docs` 先例），移入 `not_adopted`，收编总数由 36 改为 35；余 32 件已在同日第二批落盘。2026-12-18 取代声明（ADR-0074）：`grill-with-docs` 的不引入例外作废，改为本仓改造版手动入口件收编；`teach`、`grill-me` 例外不变。

### D2 维护分两档，按「本仓是否改过」判

| 档 | 判据 | 维护动作 |
| --- | --- | --- |
| 未改过 | 正文与上游基线逐字节一致，`references/source.md` 差异表为空 | 与上游保持一致：上游更新时按 `check` 对账，无差异即同步 |
| 改过 | `references/source.md` 差异表逐条列本仓改动 | 手动维护：上游更新时逐条判断是否并入，不自动合并 |

两档的共同义务是每件都留 `references/source.md` 四件（上游 repo＋路径、基线 commit/hash、差异表、对账命令），缺任一项判红。

### D3 撤中央库同名上游件（历史计划 21 件；实测 29 件＋3 件回装副本）

按 fork-skills 硬规则 5，走 `magpie.exe library skill rm <name>`，不手改 `library.json`；撤前记录条目数/hash/agents 引用数，撤后记录读数。收编后这些件由本仓自管，宿主按名解析到本仓件。历史计划撤中央库 21 件同名上游件；2026-12-17 实测撤除 29 件同名上游件＋3 件本仓回装副本（见下实测补记）。

`in-your-own-words` 的上游是 cursor/plugins（pstack），非 mattpocock 套件，收编时 source.md 的 repo 字段按实际来源写，不沿用清单里的 mattpocock 源。

2026-12-17 实测补记：中央库同名上游件实际撤除 **29 件**，不是上文清单的 21 件——多出的 8 件是 `loop-me`、`setup-ts-deep-modules`、`writing-beats`、`writing-fragments`、`writing-shape`、`git-guardrails-claude-code`、`migrate-to-shoehorn`、`scaffold-exercises`。另有装机同步回装的本仓 3 件副本（`ask-matt`/`code-review`/`implement`）一并撤除，库条目 157 → 125。撤前 `library.json` 备份在 `D:/kaikaikid/data/backups/2026-12-17_21-01-05-fork32-central` 等目录；`scripts/downstream-sync.py` 已改为装机步自动跳过并退役已收编件，防再次回装。

### D4 `method-upstream.json` 口径改造

`copy_forbidden` 由 `true` 改为 `false`；新增 `forked` 数组登记已收编件名与基线 commit，作为 `check` 对账的数据源。四档 `categories` 保留作上游清单快照，不再用于指针覆盖判据。

### D5 `docs/method-pointers.md` 降级为历史记录

指针表不再作为接入机制。全文改写为「收编件清单＋约束追加位」：每件一行，写本仓追加约束（改过件）或「与上游一致」（未改过件）。第五节自有件理由保留。

### D6 doctor 判据由覆盖对账改为漂移对账

`scripts/doctorlib/checks_skills.py` 的 `method-pointers` 项改为 `fork-drift`：逐件核对 `references/source.md` 四件齐全、收编件目录名在 `forked` 清单内、本仓技能目录名与中央库同名件不并存（零副本判据反转）。旧仓无清单时仍 skip。

## 影响面

| 面 | 变化 |
| --- | --- |
| 门禁 | `method-pointers` 项重写为 `fork-drift`；`copy_forbidden` 反转 |
| 文档 | `docs/method-pointers.md` 结构改写；ADR-0050 改 `retired` |
| 中央库 | 29 件同名上游件撤除＋3 件本仓回装副本撤除（历史计划读数 21 件） |
| 安装件 | 新增 35 件收编技能入 `registry.json`、`manifests/capability-registry.json`、`docs/governance/registry/skills.json`（历史计划读数 36 件） |
| 打包 | 整包含上游正文，可离线分发、版本由本仓钉死 |

## 备选与放弃理由

| 备选 | 放弃理由 |
| --- | --- |
| 维持零副本（ADR-0050 原口径） | 打包不完整、离线不可用、版本不由本仓钉住，不满足本轮诉求 |
| 只 fork 有本仓约束或需钉版本的五六件 | 团长本轮要的是打包完整与统一维护，部分收编仍留两套接入机制 |
| 全 fork 但保留中央库 21 件 | 一个语义两个家，fork-skills 硬规则 5 判红；团长已选撤除 |

## 风险与回滚

- 维护面从 2 件扩大到 35 件（历史计划读数 36 件）：上游 `main` 持续变动，未改过档需定期 `check` 对账。
- 撤中央库同名件（实测 29 件＋3 件回装副本；历史计划 21 件）会影响其他 agent 与其他项目：撤除前须记录引用数，有外部引用者先报团长。
- 回滚：把 `copy_forbidden` 改回 `true`、恢复指针表口径、重新登记中央库同名件；正文可留 `skills/.retired/`。
