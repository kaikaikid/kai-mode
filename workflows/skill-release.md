# Workflow：技能发布（skill-release）

> **L4 执行层**。改技能→门禁→版本锁→装机回执。
> 判据：步骤固定、有门禁可机检、需重复执行、跨多个脚本协同 → 建 workflow。
> 格式规范唯一家：`docs/skill-layout.md`；本文件只定义步骤与门点。

## 适用

| 走这条 | 不走这条 |
|---|---|
| 改动了某个 `SKILL.md` 的内容 | 只读技能（不发布） |
| 新增或删除技能 | 改文档不改技能（走普通提交流程） |
| 改了插件清单或版本锁 | 改宿主适配层（本轮按团长要求不动） |

## 步骤

```text
① 改技能 ──► ② 自检格式 ──► ③ 跑门禁 ──► ④ 版本锁 bump ──► ⑤ 重导派生件 ──► ⑥ 装机回执 ──► ⑦ 提交
```

### ① 改技能

- **门点**：改动落在 `SKILL.md` 或其 references。
- **铁律**：不改安装面不该带的东西——ADR 编号、开发史引用不进安装面（门禁 `payload-refs` 会红）。

### ② 自检格式

按 `docs/skill-layout.md`：frontmatter 必填键、name 用 kebab-case、description 带触发词、allowed-tools 与正文 ```bash 块一致。

- **门点**：格式自检过。
- **异常**：中文名技能是有意偏离（门禁只报不判红），但要在 description 写清触发词。

### ③ 跑门禁

`python scripts/doctor.py`——重点看 `skill-spec`／`command-surface`／`payload-refs`／`plugin-manifest`。

- **门点**：这四项绿。
- **异常**：`command-surface` 红 → 正文声明要跑的命令必须在本技能 `allowed-tools` 里。

### ④ 版本锁 bump

改了技能内容 → `python scripts/plugin-check.py --bump`。

- **门点**：`plugin-check` 报 0 项红。
- **异常**：不 bump 就提交 → 下次门禁会报「内容摘要漂移」。
- **铁律**：bump 是确认改动，不是掩盖——先看清单再 bump。

### ⑤ 重导派生件

`python scripts/export-role-registry.py`（若改了角色层或绑定表）。

- **门点**：派生件与正本一致（门禁 `role-registry` 绿）。
- **异常**：手改 registry → 会被重新导出覆盖且 doctor 红；一律改正本。

### ⑥ 装机回执

装完交一张回执：装了哪几件技能、默认入口落在哪、三项环境读数、doctor 结果、缺件清单。

- **门点**：回执出齐。
- **异常**：装机失败 → 报失败阶段与原文，不摘要成「基本可用」。

### ⑦ 提交

- **门点**：按议题分组提交（不用 `git add -A`）；提交前真实跑过验证。
- **异常**：有未提交脏件与本次无关 → 可逆 park 或问团长，不混进本次提交。

## 交付物

| 步骤 | 交付物 |
|---|---|
| ① | 技能改动 |
| ③ | doctor 读数（四项绿） |
| ④ | 版本锁 bump 回执 |
| ⑤ | 派生件一致 |
| ⑥ | 装机回执 |
| ⑦ | commit（按议题分组） |

## 与其他层的关系

- **格式规范唯一家**：`docs/skill-layout.md`
- **门禁**：`scripts/doctor.py`（`skill-spec`／`command-surface`／`payload-refs`／`plugin-manifest`／`role-registry`）
- **执行体**：`core/skills/set-kai-mode/SKILL.md`、`core/skills/kai-mode-sync/SKILL.md`
- **工作契约**：`core/protocol/agent-core-protocol.md`（L0）
