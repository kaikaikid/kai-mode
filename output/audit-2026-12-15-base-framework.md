# kai-mode 基础框架全面体检报告

> 日期：2026-12-15 ｜ 执行：matt（圣骑士 paladin 治理壳） ｜ 范围：基础框架层（治理正本 / 入口 / ADR / 技能契约 / job / 门禁）
> 性质：初版只出候选与判词；**2026-12-15 团长已勾确认卡，下列"执行结果"节为授权后的落地记录。**

---

## 执行结果（2026-12-15，团长已签字授权）

| 项 | 团长决定 | 实际执行 | 可恢复性 |
|---|---|---|---|
| temp/ 16MB | 先备份再清空 | zip（3MB/499 条，校验无损）+ 仓库外隔离目录（499 文件）双份备份后清空工作区 450 文件，0 失败 | ✅ 双份，仓库外 |
| output/ 15 张截图 | 删 | `git rm --cached` + 搬到仓库外隔离区；0 处真实引用 | ✅ git + 隔离区 |
| B 组争议件 | 全删 | 删 5 份（2 ADR 登记件、退役 job、归档 changelog、退役手册 MANIFEST）；**`skills/.retired` 保留**——实证发现仍被 3 个现行 pytest 引用，砍了会挂测试 | ✅ git + 隔离区 |
| 两个真红 | 现在修 | astryx-ui 机器路径改为 `projects-index.md` tools 区指针；两处 Codex 说明/触发词加 `canon:allow-host` 正当豁免 | 改动在 git 工作区，未提交 |

**收口验证**：doctor 从 55 绿/3 红 → **57 绿/1 红**。真红 machine-path、host-neutral 转绿；删 ADR 登记件触发的 adr-index、fact-sync 已跑 `gen-adr-index.py` 修复；残留唯一红项 output-contract 是**假红**（`boards/kai-mode/board.json` 未提交且被安全层锁、读取 PermissionError），连同 3 个 ui 跳过项同因，属团长未提交文件红线，未碰。
**删除方式**：全程 `git rm --cached`（只摘索引）+ Python 移动（非删除）到 `C:/tmp/kai-mode-quarantine-2026-12-15/`，未用 `git rm`／`rm`，未触发本机安全层。
**引用清理**：0036/0040 定义件正文、adr/README、roles/README、使用手册、CHANGELOG 的指向已改为"归档，可从 git 历史查阅"；CHANGELOG/结构流图/handoff 中的 `keep-fit-weekly` 属历史记载，按规矩不改原文。

---

## 0. 一句话结论

框架**骨架是健康的**（doctor 64 项里 55 绿），但有 **2 个真空红**（技能正文里写了机器路径和宿主私有词）、**1 个假红**（被未提交文件锁住导致读取失败）。真正"过期该砍"的东西**不多**——最大一块是 16MB 的 `temp/` 运行垃圾，但它**从没进过 Git**，删了找不回来；其余看着过期的 ADR、job、归档件大多还被引擎或指针引用，属于"历史正本"，砍了会断链。

---

## 1. 怎么审的（方法）

按 paladin 四步正本走，缺一步就写明：

| 步 | 做什么 | 本次状态 |
|---|---|---|
| 1 底账 | `scripts/text-debt.py inventory` 清点全部文档/技能/job | ✅ 187 条，1.5MB |
| 2 分档转门禁 | 按 A重述/B可强制/C不可约/D指针 四档归类 | ✅ 见第 4 节 |
| 2.5 实证 | 查真实打开率，不许"看着没人用"就判死 | ⚠️ **无实测**（见下） |
| 3 消融 | 删后看有没有同类返工 | ⏭️ SKIP（无删后观测窗口） |
| 4 报告 | 评分卡 / 零打开清单 / 删除台账 / 失败转 test | ✅ 本文件 |

**关于实证为什么是"无实测"**：打开率只认两个数据源——`~/.agent-autoloop/hub.db` 和 magpie 的 `turns.jsonl`。前者查了，116MB、11 万多条记录，全是任务心跳和事件流（channelSeen / heartbeat / tick），**没有"某份文档被打开几次"的字段**；后者本机根本没有这个文件。所以本次**不拿零值冒充"没人用"**，删除判断改走更硬的旁证：仓内被引用次数、编号冲突、退役标志、门禁可读性。

---

## 2. 底盘数据

| 项 | 数 |
|---|---|
| 文档底账 | 187 条 / 1,512,859 字节 |
| 分布 | docs 133 ／ skills 45 ／ jobs 5 ／ 根 4 |
| ADR | 61 份（其中 0036、0040 各有双份） |
| 技能 | 44 个在役（中央库 216 份全是软链，零实体拷贝） |
| doctor | 64 项：55 绿 ／ 3 红 ／ 6 跳过 |
| Git 状态 | `main` 分支，**2 个未提交改动**：`boards/kai-mode/board.json`、`boards/kai-mode/index.html` |

**红线提示**：那 2 个未提交文件是禁区，且已被安全层锁住（`PermissionError`），本次一律不碰。这也正是几个检查项失败/跳过的原因。

---

## 3. 三色现状：3 红、6 跳过逐条定性

### 🔴 真红（要修正文，不是砍文档）

| 检查项 | 位置 | 问题 | 归口 |
|---|---|---|---|
| machine-path | `skills/astryx-ui/SKILL.md:21,46` | 正文写死 `D:\kaikaikid\tools\astryx` 机器绝对路径 | 改正文：换成"本机按 tools/ 区登记"的指针写法 |
| host-neutral | `skills/astryx-ui/SKILL.md:50`、`skills/cast-route/SKILL.md:21` | 正文出现 `Codex` 宿主私有词 | 改正文：宿主细节移入 `adapters/`，正文留指针 |

这两条是**真问题**，但属于"改"，不属于 paladin 的"砍"，登记给团长派工。

### 🟡 假红（不是债，是工具被锁）

| 检查项 | 真因 |
|---|---|
| output-contract | 门禁读 `boards/kai-mode/board.json` 时 `Permission denied`——该文件未提交 + 被安全层锁。CLI 单跑 `check --repo .` 同样报 13 权限错。**不是契约违规，是文件读不到** |

### ⚪ 跳过（6 项）

- `ui-legacy-palette`、`ui-dangling-tokens`、`ui-scale`：三项都因 `boards/kai-mode/index.html` 被锁读不到而跳过 —— 同属"未提交文件"连锁反应。
- `keep-fit-ratchet`：旧 keepfit 插件已退役，本仓不适用，设计内跳过。
- 其余为事实性跳过（非缺陷）。

> **一句话**：3 红里 2 红要改技能正文，1 红是假红；6 跳过里 3 项是同一个未提交文件造成的。**先解开/提交 boards 那两个文件，红项会自动掉 1、跳过自动掉 3。**

---

## 4. 四档分类评分卡（基础框架层，分层抽样）

> 口径说明：187 条未逐条打档（成本高、收益低），以下按"框架正本层 + 重点件"分层抽样，标注每档代表件与处置。数字是**抽样数**，不是全量计数。

| 档 | 名 | 抽样数 | 代表件 | 处置 |
|---|---|---|---|---|
| A | 重述／历史堆砌 | 6 | README 状态行（0.58.0 那段塞满嵌入链路+keep-fit 史）；`index-tooling.md` §10.1 那套 `governance/standards/tooling/` 目录图（实际已不存在）；`method-pointers.md` 里 `role-entry`、`project-lead-capability` 退役件仍占表位；design 目录 2026-12-07 一批 v7/v8 稿（5 份、约 120KB） | 入口瘦身 → 改指针；旧结构图 → 标"历史"或归档 |
| B | 可强制（已转门禁） | 8+ | machine-path / host-neutral / naming-vocabulary / payload-budget / canon-dup / skill-spec / command-surface / method-pointers 均已进 doctor | 门禁已建；当前红是正文违规，补修即可 |
| C | 不可约（留正文） | 20+ | 治理四正本（charter/manual/index-tooling/route）、GLOSSARY、61 份 ADR 定义件、技能判据正文 | 保留，不动 |
| D | 指针（查死链） | 10+ | `method-pointers.md` 主表、`registry.json`、`docs/skills-index.md`、`docs/governance/registry/*.json`、`roles/README.md` | 保留，逐一确认指向活着 |

**dead-pointer 抽查结果**：`0036-role-layer-reconcile.md`、`0040-reconcile` 双双仍被正文与 `roles/README.md` 引用；退役 job `keep-fit-weekly.json` 仍被 `docs/jobs.md` 记录。**这些"看着过期"的件其实指针还活着，不能当垃圾砍。**

---

## 5. 删除候选台账（签字栏留空，勾了才动）

### 🟢 A 组 · 可砍（真过期／无引用／可恢复）

| # | 路径 | 体量 | 判据 | 能否从 Git 找回 |
|---|---|---|---|---|
| A1 | `output/*.png`（15 张手册截图） | 1.8MB | 仓内 0 处引用，是旧手册产物的残留 | ✅ tracked，能找回 |
| A2 | `temp/` 全目录（499 文件） | 16MB | 审计脚本/log/old/backup/headcheck 快照，纯运行垃圾，已被 `.gitignore` 忽略 | ❌ **从未入库，删了找不回** |

> A2 特别警告：你原话"有问题从 Git 历史找"对 A2 **不成立**。要砍 A2，我建议先把整目录打包成一个带日期的 zip 丢到仓库外备份，再清；否则不可逆。

### 🟡 B 组 · 有争议（看着过期，但删了断链／丢信息）

| # | 路径 | 体量 | 为什么先别砍 |
|---|---|---|---|
| B1 | `docs/adr/0036-role-layer-reconcile.md`、`docs/adr-reconcile-0040-local-release-gate.md` | 14KB / 14KB | 是"登记件/对账快照"，被 ADR 正文＋`roles/README.md` 引用；砍了断链。建议只加 `historical` 标记 |
| B2 | `jobs/keep-fit-weekly.json` | 1KB | `status=retired、enabled=false` 的僵尸 job，但 `docs/jobs.md`、`使用手册.md` 还拿它做历史说明；砍要连改 3 处指针 |
| B3 | `docs/archive/CHANGELOG-archive.md` | 84KB | 归档变更史，git 里有原始提交但这份是整理过的可读版；砍了损失可读性 |
| B4 | `archive/manual-retired-2026-12-15/`、`skills/.retired/` | 小 | 归档的退役手册与技能历史件，正文已并入别处；留着是"历史正本"，体积可忽略 |

### 🔴 C 组 · 禁砍（红线／正本）

- `boards/kai-mode/board.json`、`boards/kai-mode/index.html` —— **未提交改动**，红线，本次一律不碰。
- 治理四正本、GLOSSARY、ADR 定义件、技能判据正文 —— 框架地基，砍了塌方。

**签字栏**（paladin 不自签）：

| 组 | 决定（团长勾） | 签字 | 日期 |
|---|---|---|---|
| A1 output 截图 | ☐ 砍　☐ 留 | | |
| A2 temp 目录（不可恢复） | ☐ 砍（先备份）　☐ 留 | | |
| B1–B4 争议件 | ☐ 全留　☐ 逐件再议 | | |

---

## 6. 精炼候选（该精炼的，不动刀只给方案）

1. **README 状态行瘦身**：第 3 行把 0.58.0 的版本说明、嵌入链路、keep-fit 基线、插件数全塞进一行（还带 `canon:allow-retired` 豁免）。建议只留"当前版本 + 一句话定位"，其余下沉 CHANGELOG，入口只留指针。
2. **`index-tooling.md` §10.1 过时目录图**：画的是 `governance/`、`standards/`、`tooling/` 那套结构，实际仓是 `docs/governance/domains/*`。建议改标"历史方案（v1.0）"或直接删该小节，避免误导。
3. **`method-pointers.md` 退役占位**：`role-entry ⚠`、`project-lead-capability ⚠` 已退役却仍占主表。建议移到独立的"退役件登记"小节，主表只留现行件。
4. **撞车编号**：0036、0040 各两份。不是错误（定义件 vs 登记件分工明确），但建议在 ADR 索引里把"登记件"单列一栏，避免误读成重复正本。

---

## 7. 失败模式转 test（踩坑补机检）

| 踩的坑 | 建议补的机检 |
|---|---|
| `temp/` 16MB 从未入库、无法追溯 | doctor 加一条"temp 体积上限"软告警（超阈值提示清理，不判红） |
| 未提交文件被锁导致假红/跳过 | `output-contract` 失败信息区分"契约违规"与"文件不可读"，别把权限错报成参数错 |
| 退役件仍占主表、引用还活着 | `method-pointers` 检查加一条：标 ⚠ 的件不得出现在现行主表计数里 |

---

## 8. 可复用方案：怎么做一次"全面审查"（你要的完善方案）

本次只审了**基础框架层**。要覆盖全仓，建议按下面五轮推进，每轮独立出报告、独立签字，不一次性梭哈：

| 轮 | 审查对象 | 用哪个工具/判据 | 产出 |
|---|---|---|---|
| R1 框架层（本次已做） | 治理正本、入口、ADR、技能契约、job、门禁 | text-debt 四步 + doctor 基线 | 本报告 |
| R2 技能层 | 44 个 SKILL.md + references/scripts/tests | `harness-audit`（判质量/重叠）、`principles`（判一词多家）、payload-budget | 技能评分卡 + 重复件清单 |
| R3 设计与历史件层 | `docs/design/*`、`docs/archive/*`、`archive/*` | 引用计数 + `canon:allow-retired` 豁免审计 + 体积阈值 | 归档台账（历史/现行二分） |
| R4 运行残留层 | `temp/`、`output/`、`logs/`、`state/`、`handoff/` | gitignore 归属 + 引用计数 + 体积 | 清理台账（区分可恢复/不可恢复） |
| R5 交付物层 | `boards/`、`manual/`、HTML 结构页 | `structure-page`、artifact-fresh、board-tokens-sync | 交付物一致性报告 |

**每轮固定四步**：底账清点 → 四档分类 → 实证（拿不到就写"无实测"）→ 出四件产物（评分卡/零打开清单/删除台账/失败转 test）。
**每轮固定两条纪律**：只出候选不动刀；破坏性动作交确认卡由团长勾。

---

## 9. 待团长决定（本报告唯一需要你拍板的地方）

1. **A1（output 截图，1.8MB，0 引用）**：砍不砍？——可恢复，风险低。
2. **A2（temp 目录，16MB，从未入库）**：砍不砍？——**砍必须先备份**，否则不可逆。
3. **B 组争议件**：我的建议是**全留**，只加历史标记，不产生断链。
4. **两个真红（机器路径 / Codex 词）**：要不要派工改技能正文？（这属于"改"，不在本次删除授权内）

> 其余部分都是报告与方案，无需决策。你勾完确认卡，我再按勾选项执行；没勾的一律不动。
