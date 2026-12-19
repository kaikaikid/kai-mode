# 0066 布局迁移收口：正本住 skills/，core/ 只留协议与命令

## Status

**proposed** — 2026-12-16。待人工校验后改 accepted。

## 事实基准（2026-12-16 实测）

| 项 | 实测值 |
| --- | --- |
| `core/` 实际内容 | 仅 `CONNECTORS.md`、`PLAYBOOK.md`、`commands/`、`protocol/`；**无 `core/skills/` 目录** |
| `core/protocol` 仍为正本 | `core/protocol/agent-core-protocol.md` 存在；`scripts/rolelib.py:995` 定义 `CORE_PROTOCOL_REL = "core/protocol/agent-core-protocol.md"` |
| 迁后的真实路径（均存在） | `skills/gold/SKILL.md`、`skills/kai-handoff/scripts/handoff-board.py`、`skills/set-kai-mode-home/scripts/magpie-sync.py`、`skills/.retired/keepfit-20261211-插件退役/skills/keep-fit/scripts/keep_fit_audit.py` |
| 生产代码里的 `core/skills` 残留 | 6 处：`scripts/archify_build.py:110`、`scripts/doctorlib/checks_roles.py:318`、`scripts/doctorlib/checks_skills.py:662`、`scripts/handoff-board.py:10`、`scripts/release.ps1:34`、`scripts/release.ps1:246` |
| 其中造成功能失效的三处 | `checks_roles.py:318` 的 gold 守卫恒假（文件不在该路径）；`checks_skills.py:662` 候选路径不存在使导入链断；`release.ps1:246` 必然触发「找不到 magpie-sync」 |
| `docs/skill-layout.md` | 已存在 180 行，标题「技能与插件目录契约」，含仓定位、目录契约、frontmatter 契约等 10 节；全文检索 `core/skills`、`.retired`、`迁移` 均无命中 |
| 交接件的错误陈述 | `handoff/10-session/2026-12/2026-12-16-structure-optimization-p4-handoff.md:119`、`:219` 称 `docs/skill-layout.md`「未建」，与实测不符 |
| 已注明理由的测试夹具残留 | `scripts/tests/test_decoupling_gate.py:31-32`、`scripts/tests/test_text_debt.py:71-72` 各两行注释，说明 `core/skills` 是临时仓旧布局夹具，不是本仓真实目录 |

## 问题

`core/skills/` 已迁到 `skills/`，但迁移只落在测试文件的一部分路径常量上，留下三类不一致：

1. **生产代码没跟**：判据、看板兼容入口、发布脚本里仍有 6 处指向不存在的 `core/skills`，其中 3 处是静默失效——门禁看着在册，实际读不到文件。
2. **口径没落正本**：`docs/skill-layout.md` 存在却没写迁移口径，判定只能依赖会过期的 handoff。交接件还把它误报为「未建」。
3. **测试内写法没有约定**：`test_decoupling_gate.py`、`test_text_debt.py` 为验证「旧布局也在盘点面」而保留的 `core/skills` 夹具路径已加注释，但 `test_roles.py:288/297` 的同类路径未加注释、也未跟随迁移，交接件的行号清单还把真实的 `core/protocol`（第 49 行）误列进「应改」。

三类不一致的根源相同：**没有一份正本说清「正本住哪、退役件怎么命名、测试里怎么写路径」**。

## Decision

### D1 正本住 skills/，core/ 只留协议与命令

技能正本一律住 `skills/<插件>/<技能>/SKILL.md`（与 `docs/skill-layout.md` §2 既有目录契约一致）。`core/` 只保留协议与命令：`core/protocol/`、`core/commands/`、`core/CONNECTORS.md`、`core/PLAYBOOK.md`。**不得在 `core/` 下新建 `skills/` 目录**，也不得把脚本、判据、发布入口指回 `core/skills/`。

### D2 退役件命名规则

退役的技能/插件移入 `skills/.retired/<插件slug>-<YYYYMMDD>-<原因>/`，插件内的 `skills/<名>/` 层级保持原样。现存实例 `skills/.retired/keepfit-20261211-插件退役/skills/keep-fit/` 是该规则的样板。判定要点：插件 slug 那一段不可省——只把 `core/skills` 改成 `skills` 会得到不存在的 `skills/.retired/skills/keep-fit`。

### D3 测试内路径常量的写法

- 正向断言（指向本仓真实文件）：必须走路径段拼接 `REPO / "skills" / ...`，**禁止写 `core/skills` 字面量做正向断言**。
- 反向断言/扫描面覆盖测试：允许保留旧布局字面量，但**必须注明它是临时仓夹具路径、不是本仓真实目录**，写法参照 `test_decoupling_gate.py:31-32` 与 `test_text_debt.py:71-72`。
- 这些保留不是迁移欠账：解耦门的扫描面 `DECOUPLE_DIRS`（`scripts/doctorlib/common.py:63`）只含 `core` 不含 `skills`，必须在 `core/` 下铺夹具才能测到点名格式；text-debt 同时收录 `skills/**/SKILL.md` 与 `*/skills/**/SKILL.md`，旧布局夹具是「两种布局都在盘点面」的必要条件。

### D4 生产代码必须与测试同步迁移

判据、兼容入口、发布脚本中的 `core/skills` 引用属同类迁移欠账，不能只改测试。六处逐条处置见票「修 6 处 core/skills 生产死链」。其中 `checks_roles.py:318` 与 `checks_skills.py:662` 两处会改变 doctor 读数，修复后须重跑取证、如实记录前后差异，不得为了让读数好看而再删判据。

### D5 口径落点唯一

本 ADR 是决策正本。操作细节（目录树、命名示例、测试写法样例）沉淀到 `docs/skill-layout.md`，不另建第二份目录口径文档。handoff 只记执行状态与读数，不承载口径。

## Alternatives

| 备选 | 放弃理由 |
| --- | --- |
| 只改测试、不改生产代码（本轮实际做法） | 留下 3 处静默失效的门禁与必然报错的发布脚本，等于把欠账藏起来；doctor 绿不代表链路可用 |
| 把 `core/skills` 目录恢复出来，让旧引用继续有效 | 会让同一技能有两处正本，违反一条规则一个家；且与已完成的迁移成果冲突 |
| 靠 handoff 承载口径，不落 `docs/` | handoff 有 14 天生命周期，过期即失传；本轮交接件已把 `docs/skill-layout.md` 误报为「未建」，正说明不可依赖 |
| 为布局口径单独建第二份文档 | 与 `docs/skill-layout.md` 形成两处口径，将来必然漂移；本条 D5 已指定唯一落点 |

## 后果

- 正面：正本位置、退役命名、测试写法各有可判真假的约定；生产代码的静默失效被登记为可执行票。
- 代价：六处生产代码须逐处修，其中两处改变 doctor 读数；已生成的交接件与方案文档中的旧行号、旧清单需同步勘误。
- 复审触发：①`core/skills/` 被重新创建；②出现第七处 `core/skills` 生产引用；③退役目录命名出现不带插件 slug 或日期的变体；④`docs/skill-layout.md` 补入口径后与本 ADR D1–D3 表述不一致。

## 关联

- 口径落地票：#56（`docs/skill-layout.md` 补三节）。
- 生产代码修复票：#55（修 6 处 `core/skills` 生产死链）。
- 测试路径补改票：#57（`test_roles.py` 288/297 与交接件行号清单）。
- 相关文件：`docs/skill-layout.md` §2 目录契约、§3 frontmatter 契约；`handoff/10-session/2026-12/2026-12-16-structure-optimization-p4-handoff.md` 第四节三处口径不符。

---
*（内容由AI生成，仅供参考）*
