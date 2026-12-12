# Claude Code 适配器

> 本文只讲**怎么在 Claude Code 上装插件与起角色**。总则见 [README.md](README.md)。
> 适用：本机原生 Windows / WSL 的 Claude Code CLI。
> **付费档**：需要 Claude 订阅或 Anthropic Console 认证；未登录 ⇒ 记 `paid-not-authorized`，不偷偷换模型或借别的账号。

## 探测

```bash
Get-Command claude        # Windows 常见 claude.cmd / claude.exe
claude --version          # 本机实测 2.1.310
claude doctor             # 安装/配置/认证健康检查
claude --help             # 现场核对 plugin / agents / settings 相关 flag
```

没有入口 ⇒ 本档不可用，缺件登记 `no-launcher`。`claude doctor` 报未登录 ⇒ 登记 `paid-not-authorized`，
交人工登录；不要尝试自动登录或写入他人凭据。

## 全局数据根

- CLI 的全局配置、认证、会话、日志、插件都跟 `CLAUDE_CONFIG_DIR` 走：`<本机数据根>/claude/`
  （含 `settings.json` 与 `.claude.json`）。
- 项目级配置仍住项目仓 `.claude/`（`skills/`、`agents/`、`settings.json`、`CLAUDE.md` 等），
  **不把项目数据搬进全局根**。
- 不设 `CLAUDE_CONFIG_DIR` 时才会落回 `~/.claude`；装机时应统一设置，见
  [agent-data-layout.md](../docs/agent-data-layout.md)。

## 装什么、放哪、叫什么

| 装什么 | 源 | 放哪 | 叫什么 |
|---|---|---|---|
| 插件清单 | `.claude-plugin/marketplace.json` ＋ `<plugin>/.claude-plugin/plugin.json` | 仓库根；作为本地 marketplace 交给宿主（`/plugin marketplace add <本仓路径>`，先按本机版本核对） | 插件名 `core`／`board`／`intake`／`ops`／`studio`／`engine` |
| 技能 | `<plugin>/skills/<名>/SKILL.md` ＋ `scripts/`、`templates/`、`references/` | 项目 `.claude/skills/<名>/`；或中央库 `<...>/magpie/data/library/skills/<名>/`，宿主目录指向它 | 技能名；插件安装后按插件命名空间寻址 |
| 默认入口 | 项目 `CLAUDE.md` / `AGENTS.md` 一段 ＋ `core/skills/gold/SKILL.md` | 项目根 | `/gold`；未点名其它技能时默认 |
| 子代理 | 宿主原生 `.claude/agents/<名>.md`（可选，宿主自有格式） | 项目 `.claude/agents/` | 宿主 agent 名 |

- **不装全局**：`.claude/agents/` 与 `.claude/skills/` 只在项目级装，避免和用户其它框架的同名项打架。
- 角色模板由框架定义（ADR-0033 D1），装机时渲染成宿主 agent 文件、正文内联、头部记正本指纹；
  需要新上下文时用 Claude Code 原生子代理，或另起一次 `claude -p`。旧「框架不再定义人格文件」口径已废止。
- 只读靠工具白名单（`tools` 只给 Read/Grep/Glob），不是靠 prompt 自觉。

## 起侍从长（鲨鱼妹，默认入口）

> 侍从长（鲨鱼妹，主代理）是唯一对话面，`gold` 是它的方法正文；不再有按岗位分的常驻会话，也不装任何唤醒定时器。
> 专业角色按需实例化为子代理，不长期常驻、不互相唤醒（ADR-0033 D2；唤醒围栏 ADR-0010 不变）。

```bash
cd <项目仓根>
claude
# 会话内：未点名其它技能时，读取并执行 core/skills/gold/SKILL.md 全文；
# 你的会话名是 cc-gold-<时间戳>；只做该文件写的动作。
```

非交互执行（脚本/回执）：

```bash
claude -p "读取并执行 <项目仓根>/.claude/skills/gold/SKILL.md 全文；只做该文件写的动作。" --output-format text > <回执文件>
```

- **默认入口**：在项目 `CLAUDE.md` / `AGENTS.md` 末尾写一段「默认入口＝侍从长（鲨鱼妹）」；这是让用户「忘了触发也进侍从长」的机械落点。
- 不装定时器：没有定时轮巡，也没有 60 分钟唤醒。用户按需起会话。
- 施工由开团／速推（工程别名 `fleet warp`／`fleet rush`）用宿主原生子代理执行；本会话不替子代理写代码。

## 开票归属钩子（PreToolUse）

`gh` 落在哪仓看 cwd：在项目仓里跑 `gh issue create` 就把票开到项目仓。治法是宿主钩子拒掉缺 `--repo` 的开票命令；
判据住 `core/skills/set-kai-mode/scripts/issue-guard.py`，**只在 `set-kai-mode` 第 6 步安装**，本文件只写接法与验收。

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "command": "python \"<宿主技能目录>/set-kai-mode/scripts/issue-guard.py\"",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

- 脚本从 stdin 读 `tool_input.command`，取不到就当放行（不拦空输入）；
  `gh issue create` / `gh pr create` 缺 `--repo` / `-R` ⇒ `exit 2`，提示里带实例 `issue.repo`。
- 验收两条：项目仓里 `gh issue create --title probe` 被拒；加 `--repo <owner/name>` 放行。
- 路径用**绝对路径**：钩子进程的 cwd 不保证是技能目录。
- 落点：用户级 `<本机数据根>/claude/settings.json`（全局拦）或项目级 `.claude/settings.json`（只拦本仓）；
  `set-kai-mode` 按缺口清单问过再写，写前备份。

## 内置子代理与同名覆盖

宿主自带这几类子代理，**装自定义 agent 不会替换它们**——除非用同名文件覆盖：

| 内置 | 干什么 | 默认模型 |
|---|---|---|
| `Explore` | 只读搜索（找文件、找符号） | 继承主会话 |
| `Plan` | 出实现计划 | 继承主会话（认 `CLAUDE_CODE_SUBAGENT_MODEL`） |
| `general-purpose` | 兜底通用，全工具 | `CLAUDE_CODE_SUBAGENT_MODEL`，没设就继承主会话 |
| `statusline-setup` / `claude-code-guide` | 状态栏配置 / 宿主用法问答 | 工具类，不覆盖 |

- **同名覆盖**：项目 `.claude/agents/` 下放一个与内置**同名**的定义（例如把内置 `Explore` 覆盖掉），会盖掉内置，并**保留文件自己的 `model` / `effort`**。
  优先级（高→低）：managed settings → `--agents` → 项目 `.claude/agents/` → `~/.claude/agents/` → 插件 `agents/`。
  **插件里的 agent 带命名空间**（`studio:Plan`），盖不掉内置——所以覆盖件必须由装机拷到**项目目录**。
- **只想禁用**：`permissions.deny: ["Agent(Explore)"]`；或 `CLAUDE_CODE_DISABLE_EXPLORE_PLAN_AGENTS=1`（Explore＋Plan 一起去掉）。
- **档位命名**：`sonnet` / `opus` / `haiku` / `fable`，或 `inherit`；`effort` 与 `maxTurns` 只对自定义定义生效。
- 别开 `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` 与 `CLAUDE_CODE_EFFORT_LEVEL`：会把每个 agent 的分档压平。

## 新上下文与执行三职

- **Researcher**：只读工具集，产出 `research-<票>.md`；不写实现。
- **Implementer**：独立工作树槽位与票分支；必带派工卡（票号/AC/允许禁止修改/验证命令/环境口径）；
  不 push、不合并。
- **Reviewer**：另起新会话或原生子代理，只拿 AC/diff/证据，输出 `verdict=pass|fail` ＋逐条证据；
  不得复用施工会话。缺 reviewer 或 `reviewer==implementer` ⇒ 不算独立验收。
- 子代理不再派子代理（派生固定一层）。

## 装完自证

1. 起一个只读子代理，让它写一个临时文件 → **必须被拒**；被写入＝权限没落住，按 `soft-permission-only` 登记。
2. 起可写子代理做一次最小可回滚写 → 通过即说明可写侧也通。
3. 角色命令能读到 `SKILL.md`，且命令文件里没有长规则。
4. 回执写实测读数；做不到的写「未测」，不算完成。

## 边界

- 不在未授权时消耗付费额度；未登录/未授权 ⇒ `paid-not-authorized`。
- 不建/删其他宿主的定时任务；不替角色施工。
- 版本、认证状态与探针读数写进项目本机配置，不回写插件清单与技能正文。

## 原生子代理（执行内核必需）

- 起新上下文：Claude Code 原生子代理（`.claude/agents/<名>.md`）或 `Agent` 工具；派活时在 prompt 里写清任务卡全部字段。
- 只读：`tools` 白名单只给 `Read/Grep/Glob`（或 `disallowedTools` 禁写）；起一个只读子代理让它写临时文件，**必须被拒**，被写入按 `soft-permission-only` 登记。
- 报告落盘：子代理不能直接写文件时，由主会话把它的 JSON 回复代写到任务卡的 `report_path` / `review_report_path`；能写时子代理自己写。
- 原生子代理不派子代理（派生固定一层）。
