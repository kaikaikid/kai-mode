# 0070 项目规范并入 set-kai-mode：docs/agents 三件由实例派生

## Status

**accepted** — 2026-12-17。团长令：把 `/setup-matt-pocock-skills` 的初始化职能迁进 `/set-kai-mode`，按本仓结构适配、不盲目搬迁；并定「所有录入酒馆的副本（项目）必须经 `/set-kai-mode` 初始化才算完整登记」。

## Context

`setup-matt-pocock-skills` 是一个独立技能，负责给项目仓初始化三样东西：票源配置（`docs/agents/issue-tracker.md`）、分诊标签映射（`triage-labels.md`）、领域文档落点（`domain.md`），另在 `AGENTS.md`／`CLAUDE.md` 写一个指针块。它的流程是「探查 → 逐段问 → 确认 → 写」。

搬到本仓有三个不能照抄的地方：

1. 本仓的票源、ADR、规则、交接落点已经是 `.ai/kai-mode.project.json` 的问答结果，matt 的版本却让技能现场再问一遍，会形成第二套输入。
2. matt 的 `AGENTS.md` 指针块与本仓第 3 步「设默认入口」重复，两处各写一遍会漂移。
3. 本仓的核心判据是「一个语义一个家」：规范内容若在实例与文档里各存一份，必然分叉。

## Decision

### D1 不新增独立技能，职能并入 `set-kai-mode` 的项目初始化腿

入口仍是 `init-project.py`（`set-kai-mode` 驱动）。matt 的「探查 → 问 → 写」由本仓既有的问答链承担，不另开一个技能、不在 `AGENTS.md` 写第二份指针。

### D2 路径沿用上游读取契约，内容由实例派生

落点仍是 `docs/agents/issue-tracker.md`、`triage-labels.md`、`domain.md`，因为 `to-spec`／`to-tickets`／`triage` 按这个路径读取。三件是配置实例的**派生视图**：仓名、平台、ADR 目录、规则目录、交接目录全部取自 `.ai/kai-mode.project.json` 的问答结果；文件头明写「改实例，不手改」。不抄 matt 的「PR 请求面」开关等本仓没有的机制。

### D3 登记完整性有机械判据

实例、骨架、规范三件都在，才算这个副本登记进酒馆。`check-instance.py` 第 ⑥ 条断言逐件 stat，缺件判红并提示重跑 `init-project`；`doctor` 的 `package-layout` 实跑对账把三件计入生成集合。

### D4 模板源与落点住 `package-layout.json`

`templates/agents/*.md` → `docs/agents/*.md` 登记在 `project_scaffold.norms.files`，与其它骨架件同一条规矩：源只许 `templates/`，落点不覆盖已有文件。

## 备选（为何不选）

| 备选 | 取舍 |
| --- | --- |
| 保留 `setup-matt-pocock-skills` 独立技能 | 两个入口各问一遍项目参数，实例与文档必然漂移；且它探查的是 `git remote`，不是本仓实例。 |
| 改用本仓自有目录（如 `.ai/norms/`）并改上游方法 | 要改 3 份收编技能的读取路径，改动面大、还会与上游维护分叉；收益只是目录名更好看。 |
| 原样复制 matt 的三份模板 | 会把「PR 请求面」「按 git remote 猜仓」等本仓不认的口径带进项目，正是团长点名要避免的形状。 |

## Consequences

- 项目初始化多写三件规范，已有文件不覆盖；老项目要补登记，重跑 `init-project.py --repo <项目仓>` 即可。
- `docs/agents/` 是项目内派生视图，不是项目事实源；改票源、改落点一律改 `.ai/kai-mode.project.json`。
- 上游方法若日后改动读取路径，需同步改 `package-layout.json` 的 `norms.files` 与本节说明。
