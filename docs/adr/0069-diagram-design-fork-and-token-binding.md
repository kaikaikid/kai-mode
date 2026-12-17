# 0069 diagram-design 收编与令牌绑定：先绑令牌，收编待三处冲突裁决

## Status

**accepted** — 2026-12-17。团长拍板收编口径（沿用原名、assets 全量入库、令牌值以工作台为准、语义角色名沿用上游），并对三处冲突逐项裁决（见下「裁决记录」）；本 ADR 转 accepted 后施工。

## 事实基准（2026-12-17 实测）

| 项 | 实测值 |
|---|---|
| 上游 | `cathrynlavery/diagram-design`，path `skills/diagram-design`，commit `1b8ff2d6461326b3631ee0aae9398c64b15185a2`，hash `ab5698979c453304977c6082f354f4396d74b3c1a84625a5acdbc4b8fcb74470`，MIT，metadata.version 2.6 |
| 体量 | 中央库目录 342 文件、6,387,297 字节；SKILL.md 39,913 字节、references 73 个 md（整个技能 77 个 md）、scripts 12 个 py、assets 253 个 html、presets 3 个 md |
| 中央库引用 | 7 个 agents：claude、codex、opencode、hermes、kimi、openbot、claude-desktop |
| 本仓消费者 | `skills/live-diagram-evidence` 声明依赖 diagram-design 做渲染与几何校验，`trace_to_svg.py` 按 `<diagram-design>/scripts/verify-requirement-traceability.py` 路径调用 |

## Decision

### D1 收编口径（团长已拍板）

沿用原名 `diagram-design` 不加前缀；assets/ 示例全部入库不裁剪；保留上游 MIT 原件随件，并在仓根 `THIRD-PARTY-NOTICES.md` 登记一条。走 `fork-skills fork` 七步：落正文、写 `references/source.md` 四件、四处登记、撤中央库同名件、门禁全绿才交付。

### D2 令牌绑定（本轮已落的部分）

- 语义角色名沿用上游 11 个：paper、paper-2、ink、ink-strong、muted、soft、rule、rule-solid、accent、accent-tint、link；语义结构不改，只通过 profile 覆盖值。
- 值以本仓工作台为准，映射表登记在仓根 `DESIGN.md`「令牌唯一源」一节；暗色值取 `ui/tokens.css` 的 `html[data-theme="dark"]` 覆盖（工作台 css 本身无暗色节）。
- 已落 profile：仓根 `.diagram-design` 标记只有一行 `profile: kai-mode`；profile 文件在 `~/.diagram-design/profiles/kai-mode.md`（上游规定 profile 不住安装目录内）。标记生效后首次风格门禁直接用本仓皮肤，不再问默认皮肤；profile 头已注明「2026-12-17 团长确认」。
- 对比度自算（WCAG 2.x，脚本 `verify-contrast.py` 在上游 repo-only 面内，未随技能分发）：light accent `#96702A` 对白 4.52:1、muted 7.45:1、ink-strong 对 accent 0.85 填充 5.46:1 过线；light soft 若直用工作台 `--wb-ink-3` 的 0.55 透明度只有 4.11:1，不过 4.5:1 正文线，profile 里改用 `#6E6A5E`（5.40:1）并已在 profile 头注记差异；dark accent 改用 ui 的 `--ochre #BE9344`（对暗 paper 7.01:1），工作台 accent 直用时只有 4.38:1。

### D3 live-diagram-evidence 分工（不变）

diagram-design 管渲染、风格与几何校验；live-diagram-evidence 只管证据采集、漂移四态与 54 图型映射，不做渲染。收编落盘后须复核 `trace_to_svg.py` 对 `verify-requirement-traceability.py` 的调用路径在 `skills/diagram-design/scripts/` 下仍成立（该脚本当前不在技能 12 件内，见冲突 2）。

## 裁决记录（2026-12-17 团长拍板）

1. 图标大文件：`primitive-icons.md` 保留原文不拆；全局 65,536 字节上限不放宽。单文件豁免登记表 `skills/diagram-design/references/budget-exempt.json` 逐文件写明路径、字节、sha256 与理由，1 条。
2. repo-only 面：不收上游 repo 根，只收 `skills/diagram-design` 子目录。裁决 63 条／落盘后 62 条（`verify-contrast.py` 消项 1 条），逐条登记在 `skills/diagram-design/references/pointer-exempt.json`（路径＋来源文件＋理由），差异见 `skills/diagram-design/references/source.md`；不整目录放行、不静默忽略。
3. 调色：soft `#6E6A5E`、暗色 accent `#BE9344`、light accent `#96702A` 经团长确认，profile 头与差异表注明「2026-12-17 团长确认」，作为经批准的本仓有意改动。

## 三处冲突（历史记录，已按上节裁决施工）

1. **体积预算**：`references/primitive-icons.md` 实测 105,941 字节，超过 doctor「技能内其它 md」上限 65,536 字节。拆分它会改上游结构；放宽预算属改判据。须团长在「拆分留差异表／给该件单文件豁免登记」之间拍板。
2. **repo-only 指针**：按上游 SKILL.md 自述，`verify-*`、`lint-*`、`build-*` 校验器与 `commands/`、`prompts/` 只在上游 repo checkout，技能目录只有 12 个脚本。实测该技能 77 个 md 中有 63 个反引号路径 token 无处可解析（`scripts/verify-*.py`、`scripts/lint-skin.py`、`commands/*.md`、`prompts/*.md`、`.claude-plugin/plugin.json`、`.github/workflows/ci.yml`、`.pi/settings.json` 等）。原样收编会让 `pointer-targets` 红；补齐 repo 根面则超出「skills/ 子目录」收编范围。须拍板收编面是否含 repo 根机器面。
3. **frontmatter 形状**：上游只有 name/description/license/metadata；本仓八字段顺序强制要求 status/approved_by/approved/sources/version/updated 齐全。补齐属于收编差异（须进差异表），且 description 单行约 800 字符需改写成多行 `>` 形态才合 YAML 判据。无原则障碍，但须记为改过档、手动维护。

## 影响面（裁决后施工时）

| 面 | 变化 |
|---|---|
| 安装件 | 新增 `skills/diagram-design` 入 `registry.json`、`manifests/capability-registry.json`（skill 1 条 + references 75 条：73 份上游参考 + 2 份豁免清单）、`docs/governance/registry/skills.json` 重生成 |
| 中央库 | `magpie.exe library skill rm diagram-design` 撤 1 件（7 个 agents 引用须先报备），不用手改 library.json |
| 门禁 | `fork-drift` 对账 source.md 四件；`check-skill.py`、doctor、check-registry、plugin-check 须全绿 |

## 实测读数（2026-12-17 收口）

| 项 | 读数 |
|---|---|
| 收编落盘 | `skills/diagram-design` 347 文件（上游 342 件 + source.md + 5 份豁免清单），SKILL.md 八字段齐 |
| 豁免清单 | `budget-exempt.json` 1 条（primitive-icons.md 105,941 字节，sha256 `ea768a2b…3c43`）；`pointer-exempt.json` 裁决 63 条／落盘后 62 条（`verify-contrast.py` 消项 1 条，见 `skills/diagram-design/references/source.md`）；另 `host-exempt.json` 76 条、`leaf-exempt.json` 42 条、`emoji-exempt.json` 21 条。均为逐文件/逐行登记，全局阈值（64KB/80 行/宿主 token 零命中）不变 |
| 中央库撤除 | 撤前 154 件、hash `ab569897…4470`、agents 7（claude/codex/opencode/hermes/kimi/openbot/claude-desktop）；经 `magpie.exe library skill rm diagram-design` 撤后 153 件、同名条目 0；Magpie 自动备份 `data/backups/2026-12-17_13-43-49.267` |
| 门禁 | doctor 67 项 ok 65 / skip 2 / fail 0；`check-registry` 6/6 PASS；`plugin-check` 7 插件 / 50 技能 / 0 红；`check-skill.py skills/diagram-design` 7/7；`fork_registry_check.py --repo . --skill diagram-design` 11/11；`check_upstream_drift.py ... --report-only` rc=0（未取到上游当前状态，如实报告，不自动合并）；`scripts/tests` 780 passed |
| keep-fit | 基线 allow 4 → 34 条，新增 30 条逐条冻结上游重复指纹及处数，全局判据未放宽；doctor `keep-fit-ratchet` 绿 |

## 风险与回滚

- 未裁决前不撤中央库：先撤会让 7 个 agents 的渲染与几何校验断供。
- 回滚：删 `skills/diagram-design`、恢复中央库条目、删仓根 `.diagram-design` 标记与本机 profile。
