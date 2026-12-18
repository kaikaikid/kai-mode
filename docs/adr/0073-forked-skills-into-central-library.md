# 0073 收编件进中央库：撤上游原版，只注册本仓版

## Status

**accepted** — 2026-12-18。团长拍板：「只要 fork 了就砍掉 magpie 的原 skill，然后注册我们的到 magpie」。本 ADR 取代 ADR-0068 的 D3 后半与 D6 中「收编件只住本仓、中央库不并存」口径；ADR-0068 的全量收编、两档维护与 source.md 四件不变。

## Context / 事实基准

- 2026-12-18 实测：kai-mode 正本 86 个技能中 51 个已在 Magpie 中央库，35 个 ADR-0068 收编件（`manifests/method-upstream.json` 的 `forked[].landed`，含 `improve-codebase-architecture`、`codebase-design`、`tdd` 等）只住本仓，是被 `magpie-sync.py` 的 `forked_landed()` 从装机清单中排除、并由 `release.ps1` 与 `scripts/downstream-sync.py` 以 `--skip/--retire` 再次拦截的。
- 中央库现状：`data/library.json` 127 条登记中，35 件同名上游原版 0 残留（ADR-0068 已走 `magpie.exe library skill rm` 撤除 29 件＋3 件回装副本）；`data/library/skills/` 目录下亦无同名件，只剩 `_disabled-*` 归档，不参与注册与调用。
- 35 件在 `registry.json` 中均为 `install:auto` 且已列入 full 档（`manifests/install-profiles.json`），唯一阻碍是上述 repo-only 排除逻辑。

## Decision

### D1 收编件照常进中央库，只许本仓版

收编件唯一家仍在本仓 `skills/`；中央库是注册面与分发投影，不是第二正本。同名件在中央库只许一条，且必须是本仓版（`library.json` 条目 `source.repo` ＝ `kaikaikid/kai-mode`、`source.path` ＝ `skills/<名>`）。上游原版条目与本仓版同名并存即判漂移。

### D2 施工顺序：先撤原版，再注册本仓版

- fork 新件或口径切换时，先核中央库同名条目：来源不是本仓的，记录条目数/hash/agents 引用数后走 `magpie.exe library skill rm <name>` 撤除，不手改 `library.json`。
- 撤除后由 `magpie-sync.py apply` 按 `install:auto` 注册本仓版（新条目自带本仓来源标签，并继承锚点技能的 agents 分配）。
- `source.md` 四件继续记录上游基线与差异表；「中央库同名件」一节改写为本 ADR 口径。

### D3 门禁与发布同步改口径

- `magpie-sync.py`：`install_plan()` 不再按 `forked_landed()` 排除收编件；`check` 覆盖面如实报告收编件在档位内的件数。
- doctor `fork-drift`：由「同名并存判红」改为「中央库条目须为本仓版、缺注册判红、非本仓来源判红」。
- doctor `install-set`：期望装机集合＝注册表 `install:auto` 全集，不再扣除收编件。
- `scripts/release.ps1` 与 `scripts/downstream-sync.py`：删去对收编件的 `--skip/--retire` 双保险，`magpie-sync apply` 直接全量同步。

## 任务表（施工已完成，读数见下节）

| 编号 | 动作 | 验收口径 | 依赖 |
| --- | --- | --- | --- |
| T1 | 核中央库同名上游原版残留，有则走 `magpie.exe library skill rm` 撤除 | 35 件同名上游原版 0 残留；原版撤除读数入 Context | — |
| T2 | 改 `magpie-sync.py`：装机清单不再排除收编件 | `install_plan()` 不再调用 `forked_landed()` 做 pop；check 覆盖面如实报 `forked_in_plan=35` | T1 |
| T3 | 改 doctor `fork-drift`／`install-set` 判据 | 收编件缺注册或来源非 `kaikaikid/kai-mode` 判红；期望装机集合＝注册表 auto 全集 | T2 |
| T4 | 改 `release.ps1`／`downstream-sync.py` | 不再对收编件传 `--skip/--retire` | T2 |
| T5 | 文档口径：本 ADR、索引、method-pointers、fork 流程、35 件 source.md | 索引生成器 `--check` rc=0；安装面文本 0 处框架 ADR 编号 | T1–T4 |
| T6 | `magpie-sync apply` 注册 35 件，同步中文副本落点 | 35/35 条目 `source.repo=kaikaikid/kai-mode` 且 agents 非空；check drifted=false/conflicts=0 | T2–T5 |
| T7 | 门禁与流程记录收口 | doctor `--with-tests` 全绿、plugin-check 0 红、看板卡 done、CHANGELOG 落条 | T1–T6 |

## 施工记录（2026-12-18 实测）

| 项 | 读数 |
| --- | --- |
| 卡 / 票 | 看板 `20261218-109`（GitHub #152），已认领 reinhardt → done |
| 中央库 | `library.json` 127 → 162 条；35/35 件 `source.repo=kaikaikid/kai-mode`、agents 非空 |
| 写前备份 | `D:\kaikaikid\tools\magpie\data\library\.backups\20261218T074211485285` |
| magpie-sync check | `drifted=false`、`conflicts=0`、`faces_covered=true`；内容面 86 枚、落点 8 家全绿 |
| doctor --with-tests | 72 项｜绿 71｜红 0｜跳过 1｜rc=0（`fork-drift`／`install-set`／`payload-refs` 均绿） |
| plugin-check | 7 插件 / 86 技能 / 0 项红 |
| 技能治理周检 | status=attention（孤儿/残留副本候选为历史存量）；magpie-sync/plugin-check/doctor 三道门禁 rc=0 |
| 安装面复绿 | `payload-refs` 曾因安装面文本带框架 ADR 编号报红（1 项），去掉后重同步转绿 |

## 影响面

| 面 | 变化 |
| --- | --- |
| 中央库 | 35 件收编件注册为本仓版（`library.json` 127 → 162 条量级，实测为准） |
| 装机面 | full 档 80 件全部进中央库，宿主落点由 `link_faces` 照常建链 |
| 门禁 | `fork-drift`、`install-set` 改判据；无判据放宽，旧「禁并存」红线翻转为「只认本仓版」 |
| 文档 | 新增本 ADR；`docs/method-pointers.md` 第 4 条、`skills/fork-skills/references/fork.md` 第 6 步、各收编件 `source.md` 口径句同步 |

## 备选与放弃理由

| 备选 | 放弃理由 |
| --- | --- |
| 只把 35 件 handover 进中央库、正本口径不动 | doctor `fork-drift` 立即红，下次发版又被 `--retire` 撤掉，状态不可维持 |
| 收编件继续只住本仓、靠 OpenBot 本地库调用 | 团长在 Magpie 里无法主动分配/调用这批技能，与本轮诉求相反 |
| 中央库保留上游原版、本仓版另起前缀名 | 一个语义两个家，按名解析歧义，违背 ADR-0068 沿用原名的决定 |

## 风险与回滚

- 注册时新条目继承锚点（`set-kai-mode`）的 agents 分配，即刻在各宿主可调用；某个宿主不该有某件时，在 Magpie 里单独摘分配即可，中央库条目本身保留。
- 回滚：恢复 `magpie-sync.py` 的排除逻辑与 doctor 旧判据，对 35 件走 `magpie.exe library skill rm` 撤条目；正文始终只在本仓 `skills/`，不受影响。
- 本 ADR 不动上游原版的撤除记录：2026-12-17 已撤的 29＋3 件继续有效，本轮仅核验 0 残留后注册本仓版。
