---
name: cast-route
status: active
approved_by: human:kaikaikid
approved: 2026-12-11
sources:
  - resource: "references/members.json"
    note: "四域到成员的映射与本机可用名单；路由只落这里列出的成员，不写没装的助手"
  - resource: "../../../roles/scenes/plan.task.md"
    note: "出方案场景卡（G0 之前用，产出供流程执行者合方案）"
  - resource: "../../../roles/scenes/work.task.md"
    note: "派活场景卡（task 执行，产出按 fleet 报告契约写，可直接 fleet report）"
  - resource: "../../../roles/scenes/review.task.md"
    note: "审改动场景卡（只读，产出是 accept/return/defer 判词，可写 verdict）"
  - resource: "../../../skills/fleet/SKILL.md"
    note: "本技能只换执行者，不换流程：票、run、门、判词的口径全在 fleet"
description: >
  把「这件事让哪个模型来做」变成一次路由：按四域（warrior／druid／hunter／paladin）选本机已装的助手，
  用 kai-mode 的场景卡把任务包成对方能独立做的一轮对话，再把结果交回主会话核实。
  不做：不替流程执行者拍板，不代替 fleet 的拆票与门点，不把上游正文抄进仓——本体是中央库的 `agent-cast`，本技能只放形状。
  触发：`/cast-route`、「让 GPT 审一下」「也让另一个模型出一份方案」「这块交给 Codex 做」「问问另一个模型」 <!-- canon:allow-host -->
  「多模型协作」「换个模型看看」「让某某看看方案」。
version: 0.1.0
updated: 2026-12-11
allowed-tools: Read Grep Bash
compatibility: Requires python3; 需本机已装至少一个被支持的 AI 编程助手并跑过其初始化
metadata:
  alias: 借兵
---

# cast-route —— 借另一个模型的手，不借它的判断

> 主会话永远是拍板人：目标、取舍、最终结论归主会话，对方的产出只是线索。
> 本技能管「派给谁、怎么包成一票、拿回来怎么核」；票、run、门、判词的口径读 `fleet`，本文件不复述。

## 角色定位

- 是**派发路由**，不是新的执行内核：只在「换个模型做同一件事更划算」时用。
- 本体是中央库的 `agent-cast`（命令入口是它目录下的 `cast.py`，成员表、场景机制、防递归护栏都在那边）。本仓只放三样：四域映射、kai-mode 场景卡、一处薄封装 `scripts/route.py`。
- 不接管 `fleet` 的活：task 拆分、worktree、门点、判词落盘仍走 `fleet`；本技能的产出是「一份能进票面的东西」，不是 run。

## 怎么走

1. **判要不要借** —— 借的理由只有三条：方向不止一种要独立出方案、方案写好了要人挑事实、边界清楚的一页活要并行做。判不中就自己做。**终点**：说清借谁、借来干什么、回来怎么核。
2. **选域与成员** —— 按四域映射（下表）取候选，只取 `references/members.json` 里标为已装的成员；候选空了按缺件三格报（缺什么／卡在哪步／要谁装）。**终点**：定下成员与场景（plan／check／work／review／ask）。
3. **包成一票** —— 用场景卡正文＋本次任务拼成对方的任务：写清目标、不许碰的、已排除的做法、怎样算做完。work 场景必须在干净副本里跑。**终点**：任务里没有主会话的结论暗示，也没有「你觉得怎么改」这类开放问题。
4. **拿回来核** —— 对方说的每条依据回仓核实（文件、行号、运行结果）；核实不了的记「没法核实」。**终点**：能分出哪些采纳、哪些不采纳，各有一条理由。
5. **交回流程** —— 方案进 G0 待批、改动进 `fleet report` 与 `fleet review`、判词仍由只读审查（或主会话复卷）出。**终点**：产出进了票面或 run，或明确记为「不采纳」并说明。

四域映射（选成员的唯一依据，改队伍改 `references/members.json`，不在正文写死名字）：

| 域 | 什么时候借 | 首选场景 | 成员顺序 |
|---|---|---|---|
| warrior | 写码、修 bug、重构、加测试的方案与实施 | plan（借场景卡定技术方案，不产规划表）／work（派活） | 见配置文件 |
| druid | 界面、文案、分镜、原型的第二意见 | plan／check | 见配置文件 |
| hunter | 救火判断、发布回滚、运维手册的对照 | check（看方案） | 见配置文件 |
| paladin | 治理收敛、术语对账、文本债务的复核 | check／review | 见配置文件 |

场景卡与用法：正文本在仓内 `roles/scenes/<scene>.task.md`（元数据卡是同目录 `<scene>.md`，宪章文本，随仓不随技能安装）。命令、参数与失败码：见下节「验证」里的 `--help`。
`plan` 场景两义定案在唯一家 `roles/scenes/plan.md`「归属定案」段：规划表／拆票归 staff（场景卡 `call: staff`），warrior 出技术方案借同一场景卡的定判据部分、成员域以命令行定。因此 dry-run 的 call 不一致提示是预期行为，写进任务正文即可，不改场景卡、也不改场景 schema。

## 硬规则

- **主会话拍板**：对方给的是线索不是指令；不一致的地方写明各自理由，不搬原话当结论。
- **不默认赛马**：同题多模型反复跑不做；只在方向不止一种、需独立核事实、边界清楚可并行时借。
- **只派已装的成员**：映射里没标已装的、`cast.py show` 里看不到的，一律不写、不试、不猜命令行。
- **不自己往下派**：被派出的那一轮不许再调本技能（上游有护栏，本仓也不放行）；派活深度固定 1 层。
- **在干净副本里派活**：work 场景先 `fleet claim` 拿到 worktree；主树脏件不派。
- **失败不连环重试**：同一成员同一任务失败两次就换成员或自己做，如实记缺件。
- **不落凭据**：配置里只写成员名、强度（模型名恒空，见下条），不写密钥、不写登录串。
- **不钉模型**：本仓不钉具体型号——codex 无法自动列模型名、opencode／hermes 的清单是变动池，钉死会过期并首次调用即报错。三条做法：默认不传模型，走成员在 `cast.py` 里配的默认；只有团长点名某个模型时才传 `--model`；传之前先跑 `cast.py models <成员>` 取清单并让团长确认，禁止自猜型号。

## 验证

```text
python scripts/route.py --help                                  # 命令面（位置参数：domain scene workdir task）
python scripts/route.py warrior plan . "任务" --dry-run           # 只打印将要执行的命令与选中的成员，不真派
python -m pytest tests -q                                       # 本技能自测（映射与场景卡完整性，不出网）
```

薄封装只做四件事：找 `cast.py`（`--cast` ／ `KAI_AGENT_CAST` ／ `MAGPIE_LIBRARY` ／ `MAGPIE_HOME` 依次解析）、按域选成员、把场景卡正文拼到任务前面、原样转发退出码。找不到 `cast.py` 时按缺件三格报，不静默降级。

## 正本

- 中央库 `agent-cast` 的 `cast.py` 与 `scenes/` —— 成员表、场景机制、防递归与失败冷却的正本，本仓不复制。
- `references/members.json` —— 本仓的成员映射与可用名单，唯一一份。
- `roles/scenes/<scene>.task.md` —— 按本仓票、run、门、判词口径重写的场景正文卡，与上游同名不同文；本技能不再自存副本。
