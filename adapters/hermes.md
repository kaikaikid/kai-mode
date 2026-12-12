# Hermes 适配器

> 顺序：CC → Codex → Hermes。本适配器按 CC（`claude.md`）的十章骨架对齐，差异处标 **HERMES 实测**，未验证处标 **待测**，不猜。

## 探测

| 项 | 实测值 | 取法 |
|---|---|---|
| 可执行 | `<HERMES_HOME>\bin\hermes.exe` | `where hermes`，或拼 `$env:HERMES_HOME\bin\hermes.exe` |
| 安装根 | `$env:HERMES_HOME`（本机实测指向非系统盘，具体盘位由环境给出） | `HERMES_HOME` |
| 用户级根 | `~/.hermes` | `~/.hermes` |
| 版本 | `hermes --version` | 装完自证时记录 |

判定：`HERMES_HOME` 指向安装根则按本适配器；`~/.hermes` 存在**但不是软链**、且 `skills` 为空 → 不要往里拷，一律以 `HERMES_HOME` 为准。

## 全局数据根

- 正本数据根：`$env:HERMES_HOME`（不在系统盘，具体盘位以环境变量为准，不写死）。
- 配置正本：`$env:HERMES_HOME\config.yaml`（约 775 行）。
- 人格正本：`$env:HERMES_HOME\SOUL.md`（3917 字节，2026-12-10）；`~/.hermes/SOUL.md` 是 513 字节旧件，不写。
- 会话/密钥/网关状态全在 `HERMES_HOME` 下，迁移时整根搬，不拆。

## 装什么、放哪、叫什么

- 技能落点：`$env:HERMES_HOME\skills\<skill-name>\SKILL.md`（现有 `board`、`BOOK`、`gold`、`kai-mode`、`chief-of-staff` 等即按此布局）。
- `config.yaml` 里 `skills.external_dirs: []` 为空 —— **HERMES 实测**。两种装法二选一：
  1. **拷贝法（默认）**：按 `registry.json` 把常驻 12 项拷进 `skills\`，每项整目录拷（含 `references/`、`scripts/`）。
  2. **指针法（家仓可达时）**：把家仓技能根加进 `external_dirs`，只留一项，升级即生效；家仓不可达时回退拷贝法。
- 命名：技能名与 `registry.json` 的 `name` 完全一致，不改大小写（`BOOK` 保持大写）。
- 安装档位随 registry：`auto` 才拷，`manual` 只登记不拷。

## 起侍从长（艾莲·乔／鲨鱼妹，默认入口）

- 非交互一次性：`hermes -z "<委托原文>"`。
- 交互：`hermes chat`；指定技能：`hermes chat --skills gold`（多技能逗号分隔）。
- 人格与入口口径由 `SOUL.md` 注入；未点名技能时第一步读 `core/skills/gold/SKILL.md`（委托板）全文，由委托板派到 `warrior`／`druid`／`hunter`／`paladin`。
- 会话命名：`hermes-gold-<时间戳>`，只做委托板该做的动作。

## 开票归属钩子

- **HERMES 实测**：`$env:HERMES_HOME\hooks` 目录存在但为空，目前没有 Claude 那种 `PreToolUse` 配置位。
- 过渡做法：把 `core/skills/set-kai-mode/scripts/issue-guard.py` 前置到命令腿——凡走 `gh issue`／`gh pr` 一律带 `--repo`；由 `SOUL.md` 与 `gold` 第 3 步双写这条硬门。
- **待测**：`hermes gateway`／`hermes codex-runtime` 是否暴露等价钩子位。验证前不承诺「已装钩子」，回执里写 `hook=absent`。

## 内置子代理

- **待测**：`hermes` 是否有原生子代理面。已知可用的是 `codex-runtime`（把 Codex 当运行腿）与 `worktree`（工作树隔离）。
- 执行内核 `fleet` 已登记的具名例外：**Hermes 可拉 CC CLI 作一次性施工引擎**。据此把施工腿接到 `claude -p`，一个 run 一次调用，不共享上下文。
- 不借兵时的兜底：`hunter`／`paladin` 这类只读或低风险的域壳可在主会话内完成。

## 执行三职（规划／施工／验收）

| 职 | 谁干 | 落地 |
|---|---|---|
| 规划 | 主会话（队长口径） | 读票、拆票、写 AC |
| 施工 | CC CLI（一次性） | `claude -p "<施工指令>" --repo` |
| 验收 | 主会话新上下文 | `final-review` 出 `accept｜return｜defer` |

纪律：施工方不验收，验收方不施工；三次同一失败即停并回票，不盲重试。

## 装完自证

逐条跑，逐条记回执：

1. `hermes --version` —— 记版本号。
2. `hermes chat --skills gold --help` —— 技能名可解析。
3. `$env:HERMES_HOME\skills\<name>\SKILL.md` 逐个 `Test-Path` —— 12 项全 True。
4. `$env:HERMES_HOME\config.yaml` 读 `skills.external_dirs` —— 与所选装法一致（拷贝法应为空）。
5. 跑一次 `hermes -z "我电脑 C 盘还剩多少"` —— 能走完委托板 → 领域层技能 → 回执，不空转。

缺一项即写进缺件登记，不写「基本可用」。

## 边界

- 不改 `command_allowlist` 之外的权限面；`security.redact_secrets=true` 不动。
- 不往 `~/.hermes` 写技能（非软链、空目录，写进去宿主不认）。
- 不覆盖 `SOUL.md` 全本，只追加 kai-mode 段落并以标记包起来，便于回滚。
- 破坏性动作（删技能目录、清 `skills\.hub`）交宿主原生确认卡，不代点。

## 原生子代理（本宿主缺这一层）

- 无原生子代理 → 走「CC CLI 一次性施工引擎」这条具名例外，不自己造轮子。
- 该例外只在 `fleet` 正文登记过一次；本适配器只引用，不复述并发与 claim 口径。
