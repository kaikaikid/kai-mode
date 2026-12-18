# 0072 大脑升级：pstack 方法吸收与提示词收缩

## Status

**accepted** — 2026-12-18。按 ADR-0058 D1 四段流程转正：本 ADR 已于 `6d6c7e6` 推送并完成本案各批落地（#79–#95 已关票），现转 accepted 起约束作用；禁止「先 accepted 再施工」的旧写法仍作废。本 ADR 只裁决吸收范围、边界与顺序，不改正文。

## Context / 事实基准

- 方案正本：`handoff/20-plan/2026-12/2026-12-18-tavern-brain-pstack-plan.md` v2（2026-12-18）。
- 上游参考：`cursor/plugins` 的 `pstack`（@ `21fd23b`，MIT）；本 ADR 只吸收框架无关方法，宿主专属件、默认赛马与完整 eval 流水线不入核心仓（方案 §5.3）。
- 现状读数（2026-12-18 落盘时实测，作为当时快照不改写）：HEAD `f95e520`；`registry.json` 7 插件、86 技能；ADR 71 份（accepted 54 ｜ proposed 5 ｜ retired 12，含 ADR-0071）。后续读数以 `doctor --json` 的 fact-sync 为准。
- 独立复核结论（2026-12-18）：原 `correct` 新技能与 `skills/gold/references/change-completeness.md:21-33` 重复，撤销改并入唯一家（#95）；零新增技能、零默认赛马写入本案边界。
- 票务同步：#78–#95 与本地看板卡片一一对应，GitHub 为正本、本地为镜像（同步契约见 `handoff/60-board/README.md` §8，#81 落地）。

## Decision

### D1 只吸收框架无关的方法，宿主差异只走 adapters

核心仓技能正文只使用「独立上下文、任务卡、只读上下文、定时口」等通用词；Cursor/OpenBot/Codex 等宿主专名、装机落点、模型档位只住 `adapters/`。`host-neutral` 门禁必须保持绿。

### D2 一个语义一个家：新增 0 个技能

- 纠错闭环唯一家是 `skills/gold/references/change-completeness.md` §「退回一次，就把这一类拦住」；#95 只在该处补关键判据并留指针，不建 `skills/correct/`。
- `engineering-principles.md` 等参考件是所属技能下的按需文件，不新增技能条目；技能总数保持 86。
- `priest` 保持治理执行臂，不是 `gold` 的第五路由入口；如需扩路由另案。

### D3 Token 闸门：默认轻量，重验证点名才开

- 默认零新增模型调用，不做默认多模型赛马、同题反复盲跑、三臂三重复盲测、跨模型裁判常驻。
- 允许：一次性性能数字体检、长任务关键决策留痕、团长点名的大改动轻量评测（最多一次）。
- 完成判据用三个基线指标：团长提问数、返工轮数、单任务输入 token（#80 取基线）。2026-12-18 只读核实：仅返工轮数可机采（`.coding/runs/*/state.json` 的 review spans，2026-12-03 起），另两项当前不可得、不估算；token 超 20% 的判定在任务级 token 不可得期间挂起。

### D4 分批与依赖（任务表）

| 批 | 票 | 内容 | 阻塞 |
| --- | --- | --- | --- |
| 第 0 批 | #79 | 本 ADR 落盘与状态门槛 | — |
| 第 0 批 | #80 | 基线三指标 | #79 |
| 第 0 批 | #81 | 票务同步契约（已部分落地，本票核验收口） | #79 |
| 第一批 | #82 | principles：正文加 3 条新判据＋`engineering-principles.md` | #79 |
| 第一批 | #83 | harness-audit：轻量评测门 | #79 |
| 第一批 | #84 | gold/fleet：数字先解释限制条件 | #79 |
| 第一批 | #85 | cast-route：按需借兵，不默认赛马 | #79 |
| 第一批 | #86 | staff：多阶段清单＋续跑不重做＋指针 | #79、#92（指针目标须存在） |
| 第一批 | #87 | verification 模板：功能图、实跑证据、维护环 | #79 |
| 第一批 | #88 | hunter：安全暂停与清理指针 | #79、#93（指针目标须存在） |
| 第一批 | #89 | druid：真实界面/产物对照 | #79 |
| 第一批 | #90 | sharpen：借邻近领域术语 | #79 |
| 第一批 | #95 | correct 去重：并入 gold 唯一家 | #79 |
| 第二批 | #91 | warrior `benchmark-checklist` 参考件 | #79 |
| 第二批 | #92 | staff `decision-trail` 参考件 | #79 |
| 第二批 | #93 | hunter `perf-playbooks` 参考件 | #79 |
| 第三批 | #94 | 五域剧本接线（不新增主控） | #79、#95、第一批、第二批 |

每批验收口径：`doctor --json`（必要时 `--with-tests`）rc=0、`gen-adr-index.py --check` rc=0（涉及 ADR 时）、`plugin-check` 不新增红项、`git diff --check` 通过；改技能正文后重跑 `gen-governance-registry.py`。验收附真实命令与关键读数，只写「全绿」视为未完成。

### D5 不引入第二套大脑

不整包吞 pstack 的 22 个 playbook 与 `poteto-mode` 主控；只按本表逐项吸收方法。已有 `gold`/`staff`/`fleet` 分工不变；`arena`/`interrogate` 默认形态不入。

## 备选（为何不选）

| 备选 | 取舍 |
| --- | --- |
| 整包搬 pstack | 第二套大脑＋宿主特化，违反 D1/D5，且会把赛马与盲测当默认习惯。 |
| 新建 `correct`/`skill-eval` 技能 | 与现有 `change-completeness`/`harness-audit` 重复，违反 ADR-0071 D2 的一个语义一个家。 |
| 先改技能后补 ADR | 违反 ADR-0058 D1，漏活不可追；本案先立 ADR 再施工。 |

## Consequences

- 大脑在不涨常驻条框的前提下补齐工程原则、轻量评测、纠错闭环、决策留痕与性能取证；默认 Token 不涨，重活才点名开。
- 技能数保持 86，新增面是 4 份按需参考件，维护成本低、可回滚（删参考件与指针即可）。
- 风险：`host-neutral` 与 `doctor` 必须每批复跑；基线 #80 若无记录，不编造，后续指标只作趋势参照。

## Verification

- `python scripts/gen-adr-index.py --check` rc=0（见任务表验收）。
- `python scripts/doctor.py --json` rc=0；`git diff --check` 通过。
- 每张子票收口时 GitHub 与本地看板同步（认领/评论/关票走 `handoff-board.py`）。

## 补注（2026-12-18，#109/#110 复核，不改上文判据）

- `host-neutral` 的证明范围以 `scripts/doctorlib/checks_paths.py` 的扫描面声明为准：只覆盖 HOST_NEUTRAL_DIRS 内 TEXT_EXT 文件对 HOST_TOKENS 的零命中（含 canon:allow-host 行内豁免与 host-exempt.json 登记豁免）；README、模型名等不在扫描面。D1 后续引用此门时不得放大为全仓宿主中立证明。
- `fact-sync` 为何没拦下 README 旧技能数：其 FACT_PATTERNS 只核对手册两页（manual/index.html、manual/skills.html）的三条正则，从不读 README，README 的 43 技能旧数因此不在它的比较对象里。修法（#109）：README 不再写死技能数、改指 registry.json 与 plugin-check 计数，盲区以「不写死数字」消除；是否把 README 纳入 fact-sync 扫描另案，不在本补注范围。
