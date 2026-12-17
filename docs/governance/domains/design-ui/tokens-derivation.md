# 令牌派生评估：astryx 主题从 ui/tokens.css 派生？

日期：2026-12-15｜状态：**可行走 derive，不走手抄；冲突点见下，建议规则修订**

## 两套令牌的事实

- kai-mode `ui/tokens.css`：63 条（:root）+ 10 条暗色覆盖。语义：paper/card/soft、ink 系、olive/wine/ochre/lilac、layer-1..5、font-sans/mono、fs/sp/r/shadow/gutter/container、spring/ease。
- astryx neutral 主题（内置）：198 条（--color-*、--font-size-*、--space-* 等）+ 组件级派生（--astryx-card-padding 等）。主题是**生成物**（`astryx theme build` 产物），源在 `neutralTheme.ts` 的 `defineTheme`。

## 可派生点（同一语义一对一映射）

| kai-mode 令牌 | astryx 令牌 | 派生方式 |
|---|---|---|
| --paper | --color-background-body | 直接引用 kai-mode 值 |
| --card | --color-background-card / --color-background-surface | 直接引用 |
| --soft | --color-background-muted | 直接引用 |
| --ink / --ink-72/55 | --color-text-primary / secondary / disabled | 直接引用（透明度阶梯对齐） |
| --line | --color-border | 直接引用 |
| --olive | --color-success | 直接引用（olive #6C8544 → success 语义） |
| --wine | --color-error | 直接引用 |
| --ochre | --color-warning | 直接引用（#BE9344） |
| --lilac | --color-accent 的中性候选 | 不直接等同（见冲突点） |
| --font-sans / --font-mono | --font-family-* | 直接引用（栈文本） |
| --fs-* | --font-size-*（14px 基准几何缩放） | 按比例映射，不逐条等值 |
| --sp-* | --space-* | 按 4px 基准对齐（sp-1=space-1 等） |
| --r-* | --radius-* | 按值对齐（pill/round 固定值除外） |
| --shadow-* | --shadow-* | 直接引用 |
| --ease / --spring-* | --ease-* / --duration-* | 直接引用（tempo 不另动） |
| 暗色（10 条） | 主题 dark 侧（light-dark()） | 暗色值进 derive 的 dark 入口 |

## 冲突点（必须写明的）

1. **lilac 与 accent**：kai-mode 的 `--lilac #C9B8FF` 是结构层色（layer-4），astryx 的 `--color-accent` 是交互主色（蓝 #0064E0 系）。两者语义不同，**不互映**；派生时 lilac 只进 layer 映射，accent 保留 astryx 自己的蓝（或经 derive 统一——需主人拍板取哪一色）。
2. **透明度阶梯**：kai-mode ink 用 rgba 透明度做层级（72/55/42/28），astryx 用 text-primary/secondary/disabled 三档 + icon 同三档。数值可对齐，命名不互通——derive 时产出映射表，不改名。
3. **字号基准**：kai-mode 基准 14px（--fs-body），astryx 几何缩放也是 14px 基准（--font-size-base），可对齐；但 doc 长文的 --fs-read 16px / --fs-doc-title clamp 在 astryx 无对应档，走 derive 的自定义 token。
4. **暗色模式机制**：kai-mode 用 `html[data-theme="dark"]` 覆盖，astryx 用 `light-dark()`。派生时以 astryx 的 light-dark 结构为准，kai-mode 暗色值填 dark 槽，不保留双机制。

## 建议规则（修订 ui-tokens-001）

> 令牌唯一源仍是 `ui/tokens.css`。astryx 主题由它派生：derive 脚本读 kai-mode 令牌、按映射表生成 astryx `defineTheme` 源文件，再跑 `astryx theme build`；生成物禁手改，doctor 新增 `astryx-tokens-derived` 门（重跑 derive 比对）。lilac 不映射到 accent，accent 蓝保留 astryx 原生（待主人拍板）。

## 结论

**可行走 derive，不需要两套并行。** 冲突只有 lilac/accent 一处语义错位，其余皆可映射。下一步（第 1 批迁移前）先落 derive 脚本与映射表，主人拍板 accent 取色后执行。

## 2026-12-17 定案（覆盖上文待拍板项）

现状实测：工作台已经锁定自己的 `--wb-*` 一套，住在 `src/workbench-astryx/src/global.css`，与 `ui/tokens.css` 并存。本节定案如下，不再留两套无口径并行：

1. `ui/tokens.css` 仍是手册、看板与文档面的唯一语义令牌源（规则 `ui-tokens-001` 不变）。
2. 工作台的 `--wb-*` 登记为**受控派生副本**，只许在 `src/workbench-astryx` 内使用，不向外扩散。派生口径：同语义值必须与 `ui/tokens.css` 逐值一致（实测 paper/card/soft/ink/ink-72/ink-55/ink-42/line/olive/wine/lilac 及字号与间距档均一致）；唯一登记例外是 accent：ui 侧 `--ochre #BE9344` 对比度不足，工作台用加深后的 `#96702A`（`--wb-accent`），`--wb-accent-soft` 由其派生。
3. 语义角色名对 diagram-design 的 11 个角色（paper/paper-2/ink/ink-strong/muted/soft/rule/rule-solid/accent/accent-tint/link）的映射与暗色值来源，登记在仓根 `DESIGN.md` 的「令牌唯一源」一节；本文件不复制该表。
4. 机检口径：doctor 的 `ui-single-source`、`ui-dangling-tokens`、`ui-scale`、`board-tokens-sync` 继续守各自面；`--wb-*` 与 `ui/tokens.css` 的逐值比对脚本未落之前，本定案只算登记口径，不宣称已有机检。
5. 已知不一致（本轮只登记、不改工作台）：`src/workbench-astryx/DESIGN.md` 的令牌表仍写 `#F1F1F1`、薄荷主卡等旧值，与 `src/workbench-astryx/src/global.css` 实测值（`--wb-paper #ffffff`、`--wb-card #f2f2f0`、`--wb-accent #96702a`）不一致，待工作台会话同步该表。
