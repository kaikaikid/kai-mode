# 0074 grill-with-docs 改造收编：手动入口件，取代 ADR-0068 的不引入例外

## Status

**proposed** — 2026-12-18。团长在三选一确认卡中选定「本仓改造版（推荐）」。本 ADR 取代 ADR-0068 D1 中仅关于 `grill-with-docs` 的例外条款；ADR-0068 其余裁决（`teach`、`grill-me` 维持不引入，35 件收编口径）不变。施工与门禁全绿后转 accepted。

## 事实基准（2026-12-18 实测）

| 项 | 实测值 |
| --- | --- |
| 上游正文 | `mattpocock/skills` `skills/engineering/grill-with-docs/SKILL.md` @ `447ca70872026d5b79d6073a546dac082117fed7`，sha256 `7DE372C1…3FE`；正文仅一句转发（Call the Skill tool twice），带 `disable-model-invocation: true` |
| 本仓既有裁决 | ADR-0068 D1 例外维持不引入（纯转发壳）；`docs/governance/domains/documentation/rules/001-adr-three-gates.md` 末行「不设专门的提问+写文档复合技能」 |
| 本仓既有能力 | `skills/grilling`（盘问流程）＋`skills/principles/SKILL.md` §拷问一次一问（行为判据）＋`skills/domain-modeling`（术语与 ADR 格式）；ADR 三门槛口径两处一致，不需更换 |
| 触发不稳点 | `domain-modeling` 为「Only offer to create an ADR」（只提议不落盘）；串联只在 `principles` 验证段与 `grilling` 收工句；`grill-with-docs` 不在本仓触发词内，只调 `grilling` 或纯 GPT（无 Skill 工具）时经常触发不到落盘 |
| 查重读数 | 技能治理 `precheck` 对改造版草稿：对 kai-mode 与 Magpie 中央库 `PASS`；对 OpenBot 本地库 `BLOCK`（同名上游原壳 bundle 一件，`local-skill-20ed6133-…`，正文与基线一致），以本仓版替换之 |
| 存量计数 | kai-mode 活动技能 86 件、Magpie 中央库 168 条（2026-12-18 周检 `weekly`，三道门禁 rc=0） |

## 问题

当时的不引入裁决只覆盖「本仓 Skill 工具齐全」场景。实际高频用法有二，裁决未覆盖：团长手动点名单独触发、以及纯 GPT 场景下没有 Skill 工具时转发壳直接失效且无一对一盘问与落盘动作。缺的不是 ADR 判据（判据准确），缺的是手动入口与收口硬动作：命中三门槛时直接起草，而不是只提议。

## Decision

### D1 改造收编为本仓手动入口件

`skills/grill-with-docs/` 沿用原名收编，登记 `forked` 并走 fork 齐套（`references/source.md` 四件、四处登记、中央库注册本仓版）。不按上游原文直拷：上游一句转发在无 Skill 工具时不可执行，故正文改为自包含三步编排——盘问（决策树前沿、一次一问、选项卡）、术语与场景（当场澄清并同步 `GLOSSARY.md`）、收口落盘（逐条判三门槛）。保留 `disable-model-invocation: true`，只在用户点名时进场。

### D2 判据正本不变，只改入口口径

ADR 三门槛与「怎么问」判据仍各守唯一正本（`001-adr-three-gates.md`、`principles` §拷问一次一问、`domain-modeling` 格式件），本件只内嵌操作摘要且明示冲突以正本为准。`001-adr-three-gates.md` 末行改为：复合入口只有手动件 `grill-with-docs` 一件，判决与格式仍归原正本。

### D3 不进自动流程强制挂接

开发流程（ADR-0058 四段）不因本件加段；`grilling` 收工转入本件第三步做三门槛判定即可。自动触发面不变，避免每次盘问都默认产出文档噪音。

### D4 收口动作由「提议」改为「判定后起草」

点名进场且前沿清空后，三条全真直接起草 ADR（`proposed`，写完给团长看）；任一为假明说哪条不满足、不写「记录一下」。此动作只在本件收口生效，不回写 `domain-modeling` 的通用口径。

## 备选与放弃理由

| 备选 | 放弃理由 |
| --- | --- |
| 原样收编上游转发壳 | 本仓 Skill 工具面可用，但纯 GPT 无 Skill 工具直接失效，不解团长的实际痛点 |
| 不新增件，只补触发词与收口强判定 | 能修自动链，却仍无单一可粘贴件供纯 GPT 一对一盘问＋落盘；团长明示高频手动触发 |
| 给 ADR 三门槛放宽或加自动挂接 | 判据本身无问题，放宽只会增 ADR 噪音；自动挂接违背 D3 的轻量定位 |

## 影响面

| 面 | 变化 |
| --- | --- |
| 技能 | 86 → 87 件；`skills/grill-with-docs/`（SKILL.md＋references/source.md） |
| 登记 | `manifests/method-upstream.json` 的 `forked`、`registry.json`、`manifests/capability-registry.json`、`manifests/install-profiles.json` 的 full 档、`docs/method-pointers.md` 第五节、`docs/governance/registry/skills.json` 重生成、插件锁刷新 |
| 规则 | `001-adr-three-gates.md` 末行改口径；ADR-0068 D1 补取代声明 |
| 中央库与宿主 | `magpie-sync apply` 注册本仓版；OpenBot 本地同名上游原壳以本仓版替换，不并存 |

## 风险与回滚

- 本件内嵌摘要与三正本可能漂移：正文已明示冲突以正本为准，对账时优先核摘要与正本的一致性。
- 回滚：本件目录移入 `skills/.retired/`，摘四处登记并由 magpie 流程撤中央库条目，`001` 末行恢复原句，ADR-0068 例外声明恢复；历史 ADR 正文不动。
