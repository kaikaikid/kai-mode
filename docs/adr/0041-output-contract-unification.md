# 0041 输出契约唯一化

## Status

**Accepted** —— 2026-11-26。

## Context

人读输出的结构、详略、载体与交付形态此前分散在 `roles/output-routing.md`、`core/skills/gold/references/output-contract.md`、`core/skills/principles/SKILL.md` 与团队 `output-ladder.md`。同一语义多处正本，导致渲染层、技能层与团队层各说一套，难以判断哪份现行。 <!-- canon:allow-retired -->

## Decision

- 人读输出的唯一正本收为 `roles/output-contract.md`，由渲染器逐字前置。
- 机读信封仍以 `roles/envelope-header.md` 为唯一家；总结体例与措辞仍以 `roles/summary-convention.md`＋`summary-slots.json` 为唯一家。
- `roles/output-routing.md` 与 `core/skills/gold/references/output-contract.md` 保留文件、降为指针，不再自称正本。 <!-- canon:allow-retired -->
- 团队 `output-ladder.md` 整份降为历史指针；`TEAM.md` 与 `decision-defaults.md` 改指框架仓唯一家。
- 共享契约仍为四块：input／envelope／output-contract／summary。

## Consequences

- 渲染器前置块需从载体路由切到输出契约；各角色常驻层与技能正文同步去重。
- 人读输出的首行结论、四段顺序、总结三槽、详略与载体枚举只有一个家，漂移面收敛。
- 机读面语义不变；信封、claims、状态词与总结措辞不受影响。
- 团队文件的引用改为框架仓指针，跨仓阅读需按指针取正本。

## Rollback

- 恢复 `roles/output-routing.md` 为唯一家，撤回各指针与常驻层引用。 <!-- canon:allow-retired -->
- 重新生成角色提示词与宿主落点，覆盖本轮渲染缓存。
- 无数据迁移；历史文档按原样保留，不做批量改写。
