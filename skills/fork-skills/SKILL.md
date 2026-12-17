---
name: fork-skills
status: active
approved_by: human:kaikaikid
approved: 2026-12-17
sources: []
description: >
  把上游 skill 按统一规范 fork 成 kai-mode 自有件，提供只读漂移对账；fork 沿用原名不加前缀，落登记与撤中央库同名件，check 只报告不自动合并。
  触发：「fork 技能」「收编上游技能」「按 fork-skills 收编」「对账 fork 漂移」「检查上游 skill 有没有更新」。
  不做：不 fork 通用方法当镜像、不手改中央库 JSON、不自动合并上游更新、不 commit/push、不删判据换绿。
version: 0.1.1
updated: 2026-12-17
allowed-tools: Read Write Edit Bash(python:*) Bash(gh:*)
compatibility: Requires python3
metadata:
  alias: 技能收编
---

# fork-skills —— 技能收编

> 一个语义一个家：fork 成正本后不再跟上游同步；`check` 只出差异报告，按用户选择才动手。
> 方法细节在 `references/`，本文件只给判断、硬规则与路由。

## 角色定位

- 是：把明确要收编的上游 skill 转成 kai-mode 自有正本，并留下可复算的上游记录与差异。
- 不是：通用方法镜像库。通用方法优先按名调用中央库原版，只有团长决定 fork 才走本技能。

## 硬规则（七条）

| # | 规则 | 怎么判 |
|---|---|---|
| 1 | fork 沿用上游原名，不加 `kai-` 前缀 | 目录名＝frontmatter name＝上游名 |
| 2 | 正文拷入本仓后逐条记差异，不重写成另一套 | 被 fork 件自己的 references/source.md 有差异表 |
| 3 | 上游记录四件齐全 | repo+路径、基线 commit/hash、差异表、对账命令 |
| 4 | 登记四处齐 | registry、capability-registry、method-pointers 第五节、治理 skills 重生成 |
| 5 | 撤中央库同名上游件走 magpie 自身流程 | 不手改 library.json；撤前记录条目数/hash/agents 引用数 |
| 6 | `check` 只报告不改文件 | 脚本执行前后工作树字节不变 |
| 7 | 不 commit/push、不删门禁、不放宽判据 | 全量门禁绿才叫交付 |

## 子命令

| 命令 | 终点 |
|---|---|
| `fork` | 目录、source.md、四处登记、中央库撤上游件、门禁读数齐 |
| `check` | 对某已 fork 件出上游差异报告＋四选一选项卡，不改文件 |

细则：`references/fork.md`、`references/check.md`。校验器：`scripts/fork_registry_check.py`、`scripts/check_upstream_drift.py`、`scripts/check-skill.py`。

## 对账选项卡（四选一）

`check` 出报告后给四个互斥选项：并入上游改动／只记不并／本仓版覆盖上游记录／暂缓。恰好一个推荐排首位并留自由输入口；行为判据住 `../principles/SKILL.md` §拷问一次一问，本技能不复述选项规则。选暂缓只写 source.md 待办行，不改正文。

## 验证

```bash
python skills/fork-skills/scripts/check-skill.py skills/fork-skills
python skills/fork-skills/scripts/fork_registry_check.py --repo . --skill grilling
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill grilling --report-only
python scripts/check-registry.py
```

## 交差格式（三行）

1. **做了什么**：路径＋文件数。
2. **证据**：脚本真实输出（逐项＋rc）。
3. **还欠什么**：没验证的假设、要人拍板的分歧。
