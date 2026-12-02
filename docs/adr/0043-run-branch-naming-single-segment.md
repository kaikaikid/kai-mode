---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_2e7f6eb0ee1e11f1a20652540072b1e8
    ReservedCode1: fSE9Vg0MU1liP1a6JOwcbmDYBfVMAkN8EFO8Jc/goXbE/QFFHdiNkAfmyVxT4MSBrDbKW55WkvpCETbhXPpVmSNoKag7OAJra4XmDsg8HWbmQV8Dv5pnMFvlomJ/Bvk6dfCeTPmVWK2ppoR14Xr3r0xWzOK0hwLOx1c1Cku2xp22Y2/i0GgmfZRBwwE=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_2e7f6eb0ee1e11f1a20652540072b1e8
    ReservedCode2: fSE9Vg0MU1liP1a6JOwcbmDYBfVMAkN8EFO8Jc/goXbE/QFFHdiNkAfmyVxT4MSBrDbKW55WkvpCETbhXPpVmSNoKag7OAJra4XmDsg8HWbmQV8Dv5pnMFvlomJ/Bvk6dfCeTPmVWK2ppoR14Xr3r0xWzOK0hwLOx1c1Cku2xp22Y2/i0GgmfZRBwwE=
---

# 0043 run 分支命名：单级前缀与唯一正本

## Status

**Accepted** —— 2026-12-02，由架构评审 A 候选切入，经 grilling 决策树自主裁定：分支前缀只留一处正本，分支名一律单级、不带 `/`。

## Context

架构评审报告（`D:\Temp\architecture-review-20261202-142853.html`）的 A 候选定性为 **Strong**：「分支命名没有正本」。改前的实际状况是同一个前缀语义被抄在四处，且互相已经漂移：

| 位置 | 改前内容 |
|---|---|
| `engine/coding/worktree.py:30` | `return f"travel/{run_id}"`（唯一事实上的生产者） |
| `engine/coding/cli.py:170` | `chore(travel/{run_id})` 提交标题前缀（手拼字符串，未复用生产者） |
| `board/skills/board/SKILL.md:97` | `branch_prefixes=["travel/","exec/","land/"]`（手抄表） |
| `board/skills/board/boarddata/sources/worktrees.py:19` | `DEFAULT_BRANCH_PREFIXES = ("travel/","exec/","land/")`（第二份实现） |

三处硬后果：

1. **消费端整条丢弃**：看板 `worktrees.py` 的票号正则 `^(?P<prefix>.+?)/(?P<num>\d+)(?:[-_].*)?$` 要求分支名含 `/`。一旦内核产出 `run-<run_id>`（无 `/`），该分支的证据会被 `continue` 整条跳过，看板上这批 run 静默消失——不是少一行注释，是数据丢失。
2. **改一处必然漏两处**：本轮先改内核，SKILL.md 与模板的手抄表需要人工追平；追不平就是长期漂移。
3. **命名背着一层已退役的比喻**：`travel/` 属航空口径，术语已统一到冒险公会体系（run=委托），前缀仍留着旧壳。

同时暴露了一个环境约束：本机 Git `2.53.0.windows.1` 在特定条件下无法创建含 `/` 的 ref。最小复现（全新空仓，无任何历史包袱）：

```
git init -b main && git commit --allow-empty -m base
git update-ref refs/heads/aa/bb HEAD   -> rc=0        # 返回成功
git show-ref --verify refs/heads/aa/bb -> rc=128      # fatal: not a valid ref
git fetch origin                       -> rc=0，输出 * [new branch] main -> origin/main
git rev-parse --verify origin/main     -> rc=128      # tracking ref 同样没落地
```

`update-ref` 与 `fetch` 都返回成功但 ref 文件未写入磁盘，**失败是静默的**——这正是此前门禁 `rc=128`、`fatal: invalid reference` 一类怪象的底层来源。需要如实标注的边界：主仓 `.git/refs/remotes/origin/main`、`.git/refs/heads/claude/...` 这些多级 ref 文件是存在的，说明该版本并非绝对写不了多级 ref；触发条件未定位（与路径、父目录是否存在都无关，实测预建父目录后仍失败）。因此本 ADR 不把「多级 ref 不可用」写成结论，只把它当成**规避理由**：没有理由让产品分支去依赖一个本机已经出现静默丢失的形态。

## Decision

### D1 前缀只有一个正本

`engine/coding/worktree.py` 新增模块级常量与唯一生产者：

- `BRANCH_PREFIX = "run-"`
- `branch_name(run_id)` 返回 `f"{BRANCH_PREFIX}{run_id}"`——单级、无 `/`。
- `merge_subject(run_id)` 统一产出 `merge run-<run_id>`，三处 merge 提交标题改为调用它，不再手拼。

`engine/coding/cli.py` 的 no-commit 票面提交标题改用 `worktree.branch_name(s["run_id"])`，从「第二个手拼点」退回「消费正本」。

### D2 老分支只读兼容，不做迁移

- `LEGACY_BRANCH_PREFIXES = ("travel/",)`：`resolve_branch(run_id, root)` 先查 `run-<id>`，再逐个查 `travel/<id>` 等老形态，都不存在时回退当前分支。
- 老仓库里的 `travel/<id>` 分支继续可读、可 ship、可算变更文件；但**新 run 不再产生任何带 `/` 的分支**。
- 不写迁移脚本、不改名存量分支：老分支是历史证据，改名等于改写别人的提交历史。

### D3 看板是独立发布件，镜像靠测试钉死

看板装到用户仓库时现场没有 `engine/`，所以它不能 `import` 引擎常量，必须自带一份镜像。允许镜像，但镜像必须与正本同名同值：

- `board/skills/board/boarddata/sources/worktrees.py`：`KERNEL_BRANCH_PREFIX = "run-"`、`LEGACY_BRANCH_PREFIXES = ("travel/", "exec/", "land/")`、`DEFAULT_BRANCH_PREFIXES = (KERNEL_BRANCH_PREFIX, *LEGACY_BRANCH_PREFIXES)`。
- 配置读取顺序：`cfg["branch_prefixes"]` → `cfg["branch_prefix"]` → `DEFAULT_BRANCH_PREFIXES`。
- `scripts/tests/test_branch_naming.py` 断言两侧一致；正本一改，镜像没跟上就当场红。

### D4 前缀不再参与票号解析

- 修掉「`run-<run_id>` 被整条丢弃」的缺陷：前缀命中后不再强制要求 `EXEC` 正则匹配，未命中票号的分支改为产出 `uid="run:<run_id>"`、`ticket=""` 的证据条目，票号身份交由 `coding_runs` 源按 run_id 补齐，两条证据按 uid 合并成一行。
- `detail` 文案改为 `"{n} 条施工中证据（{m} 个分支）"`，不再假设「证据条数 = 票数」。

## Consequences

- 分支名从 `travel/abc123` 变为 `run-abc123`，是**对外可见的命名变更**：任何外部脚本按旧名硬匹配都要改。仓内 6 处测试断言与文档已同步，仓外无契约承诺。
- `git branch -D` 曾删除 `.git/refs/heads/travel` 目录并连带让后续含斜杠操作失败；单级命名后这条路径不再被产品触达。
- 老仓库首次跑看板时，`travel/` 老分支仍能进表（走兼容前缀），但显示为历史分支，不会产生新 run。
- 术语面同时干净了：`travel` 这层航空比喻从代码标识符退到兼容常量名里，正文与用户可见文案不再出现。

## 不做的事

- 不做分支自动迁移、不改写存量 `travel/*` 分支。
- 不为了让含 `/` 的分支能用而去预建 `.git/refs/...` 父目录或切 reftable——两者都是污染产品路径换取环境妥协，实测 reftable 方案本身也不稳（`update-ref` 7 条全 rc=0 但仅 1 条落地）。
- 不升级 Git 来「修好」这件事：升级是环境动作，不该成为产品分支命名的前置条件。
- 不把看板前缀抄回第二份配置默认值；配置只在用户显式覆盖时生效。

## 实施记录（2026-12-02 落地）

- `engine/coding/worktree.py`：新增 `BRANCH_PREFIX` / `LEGACY_BRANCH_PREFIXES` / `merge_subject()`；`branch_name()` 改产 `run-<run_id>`；`resolve_branch()` 支持新旧双向解析；3 处 merge 标题改调 `merge_subject()`。
- `engine/coding/cli.py`：no-commit 票面提交标题改走 `worktree.branch_name()`。
- `board/skills/board/boarddata/sources/worktrees.py`：前缀改为镜像常量组合；修复 run 分支被 `continue` 丢弃的缺陷。
- `scripts/tests/test_branch_naming.py`：新增 11 项守卫（正本与镜像一致、文档与模板同步、票号分支产出 issue 条目、run 分支不被丢弃、与 coding-runs 合并、detail 条数与卡片数一致）。
- 文档与模板：`board/skills/board/SKILL.md`、`board/skills/board/templates/board.config.example.json` 的默认前缀同步为 `run-` 起头；`CHANGELOG.md` 记一条。
- 测试：`scripts/tests` 421 passed / 2 skipped；`board/skills/board/tests` 113 passed；`engine/tests` 81 passed / 2 failed。两项红为 `test_push_matches_remote_reconciles`、`test_ship_missing_branch_accounts_as_shipped`，失败点均为 `git rev-parse origin/main` → `rc=128`，即上文 Context 里那条多级 tracking ref 落地失败的环境缺陷；在未含本 ADR 改动的 HEAD 基线（`fdc7e87`）上同样复现，判定与本次改动无关。
*（内容由AI生成，仅供参考）*
*（内容由AI生成，仅供参考）*
