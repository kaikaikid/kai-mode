# kai-mode 后台 job 体系

> 立牌日期：2026-12-02　最后修订：2026-12-10　状态：三层已落地，四个 job 均已验证：前三项手工 `--force` 通过（exit=0），第四项 `keep-fit-weekly` 于 2026-12-10 09:00 定点实跑成功（rc=0）
> 决策背景：诺兹多姆与拉希奥从「接待型人格角色」改为「后台 job + 脚本」，对齐大厂（Anthropic / OpenAI / Google）无专职记忆角色的做法。角色下线清单见本文件 §7。

## 1. 三层结构

| 层 | 在哪 | 干什么 |
| --- | --- | --- |
| 定义层 | `jobs/*.json` | 一个 job 一份声明：调度时间、命令、超时、重试、是否只报告 |
| 执行层 | `scripts/job_runner.py` | 读定义、加锁、跑命令、按重试表退避、写状态与日志 |
| 实现层 | `scripts/dream.py`、`scripts/memory-audit.py`、magpie 仓的 `kai-mode-skill-governance.py` | 真正的业务动作 |
| 调度层 | `scripts/kai-jobs-manual.ps1`（默认手动）；`scripts/kai-jobs-schedule.ps1` + Windows 计划任务 `\kai-mode\`（scheduled 模式） | 决定什么时候叫 job_runner |

关键点：**job 不依赖任何角色**。原「诺兹多姆的技能」这类身份绑定已去掉，脚本由手动入口或计划任务直接驱动，角色在不在编都不影响跑。

**2026-12-03 起默认手动**：`state/jobs/scheduler-mode.json` 的 `mode=manual` 时，计划任务即使被系统唤起，`kai-jobs-schedule.ps1` 也直接跳过、不跑 job；手动激活走 `kai-jobs-manual.ps1`，跑完渲染 `state/jobs/dashboard.html`（单文件状态页）。`-Install` 恢复 scheduled 模式。鲨鱼妹名下另有 `active=false` 的「kai-mode job 手动激活」routine，只做触发与一行播报。

## 2. job 清单

> 下表「调度」是 job 定义里的排期，供 scheduled 模式使用；默认手动模式下由 `kai-jobs-manual.ps1` 按需触发。

| job | 调度 | 命令 | 判成败 | 是否自动写入 |
| --- | --- | --- | --- | --- |
| `dream-nightly` | 每日 09:00 | `python scripts/dream.py run --window 24h --cluster-window 7d --json` | 体检通过即成功 | 否（只出候选池） |
| `memory-audit-weekly` | 每周一 09:00 | `python scripts/memory-audit.py --json` | 扫描跑完即成功 | 否 |
| `skill-drift` | 每日 09:00 | `python D:\kaikaikid\tools\magpie\scripts\kai-mode-skill-governance.py weekly` | 跑完即成功（`ignore_exit_code`） | 否 |
| ~~keep-fit-weekly~~（已退役） | — | 原 `core/skills/.retired/keepfit-20261211-插件退役/skills/keep-fit/scripts/keep_fit_audit.py`，keepfit 插件 2026-12-11 退役，脚本归档于 `core/skills/.retired/keepfit-20261211-插件退役/` | — | — |

### 2.1 dream-nightly 做的事

1. 体检（`check`）：越界域 / 无标签 / 自述当证据 / evidence 占位。
2. 增量盘存（`delta`）：窗口内新增条目、从未整理条目、已失效条目。
3. 近重复聚类（`cluster`）：difflib 相似度 ≥ 0.82 的条目对，双向去重。
4. 冲突并列（`conflicts`）：同主题不同结论（较新条目首句出现「更正/改为/取代…」或 `metadata.supersedes` 显式指向），带 `conflict_mark` 与双方证据，与近重复分开报。
5. 收口判断清单：`handoff/`、`ops/` 里近期的「结论/裁决/决定/收口/定案」行。
6. 落报告：`state/dream/` 下当日的 `run-<日期>.json`，同一轮顺带刷新候选池 `candidates-<日期>.json`（`candidates` 子命令也能单独生成）。`state/` 是运行期目录，不入库。

**它不写库**。脚本只负责机械纪律（盘点、聚类、证据校验、幂等写入），「哪条值不值得记、两条矛盾信谁」属于语义判断，交人或会话里的 LLM。真要写，走 `dream.py write --input <候选.json>`（默认 dry-run，加 `--auto-write` 才落库），缺证据直接拒。

### 2.2 memory-audit-weekly 做的事

扫全库：越界域标签、缺证据、悬空 evidence_ref（路径不存在/行号越界）。

分级口径（重要）：只有本 job 体系写入的条目（`metadata.writer=dream-job` 或 tag `source:job`）缺证据才算失败项；迁移前存量只计 `legacy_no_evidence`，不判红。否则周检永远红，报告失去意义。

默认退出 0（跑完即成功），加 `--strict` 才「有发现项即 1」。

### 2.3 skill-drift 做的事

每天跑一次既有 `kai-mode-skill-governance.py weekly`，输出到 `D:\kaikaikid\data\kai-mode\skill-governance\weekly-<时间戳>.md` 与同秒的 `.json`，`status=green/red` 表示有无漂移。只报告，不改技能。仓内无该脚本拷贝，magpie 若搬迁需同步改 `jobs/skill-drift.json` 的 command。

该脚本在检测到漂移时返回非零，故 job 声明 `ignore_exit_code: true`：成败看「跑没跑完」，漂移结论看报告里的 status。

### keep-fit-weekly 做的事
每周跑一次 keep-fit 的 report 子命令：扫安装面 61 件 md（`*/skills/*/SKILL.md` 与 `*/skills/*/references/**/*.md`，与 payload-budget 第 3、4 层同一集合）出底账，按 A/B/C 三箱归类，汇总 `$KAI_AGENT_DATA_ROOT/kai-mode/keep-fit.log` 的收口行数，落 `state/keep-fit/report-<日期>.md`。
**只报告不改正文**：report 不写账本、不动任何 SKILL.md。正文写入口只有人工 `apply --write --signoff <who>`，缺签字 rc=4；白名单（frontmatter／围栏代码块／密钥类）命中即拦并记 `!` 行。
防新增重复的硬约束不靠本 job，靠门禁 `keep-fit-ratchet`（doctor 第 52 项，插在 adr-index 与 host-root-links 之间）：基线外的同指纹重复 ≥2 处即红；基线内已冻结的指纹处数上涨（扩散）同样红；基线 allow 条目缺处数上限（count／occurrences 双缺、null、0、非正整数）也判红，不许当作「不限制」放过。`frontmatter` 里的 `version`／`approved`／`approved_by` 属 W6 结构行：每个技能必有一份，技能数涨它就涨，不是散文抄写扩散，**不计入棘轮**（计入只会逼人每加一个技能就刷一次基线）；这类行的删除归白名单管，棘轮只管散文扩散。修法是把新增处改成指针，或改 rulebook 后重新冻结基线。

## 3. 调度语义：「09:00 或 09:00 之后首次打开应用」

三个计划任务都调同一个壳脚本 `scripts/kai-jobs-schedule.ps1`，由 `job_runner.py catch-up` 判「本周期是否已成功」：

| 计划任务 | 触发 | 作用 |
| --- | --- | --- |
| `kai-mode\jobs-daily-0900` | 每日 09:00 | 准点跑 |
| `kai-mode\jobs-catchup-logon` | 用户登录 | 关机/休眠错过 09:00 时，打开电脑就补 |
| `kai-mode\jobs-catchup-3h` | 每 3 小时 | 长时间挂机的第二道保险 |

去重靠 `state/jobs/<job>.status.json` 的 `last_success_date`：

- daily：`last_success_date` 等于今天即跳过；
- weekly：`last_success_date` 与本日落在同一 ISO 年周即跳过；且**不要求当天正好是排期日**——只要本周排期时刻已过且本周未成功，下一次触发就补（关机错过也能补上）。

所以三个触发器叠加不会重复跑。

注册与核对：

```powershell
# 注册（幂等，可重复执行）
powershell -NoProfile -ExecutionPolicy Bypass -File D:\kaikaikid\tools\kai-mode\scripts\kai-jobs-schedule.ps1 -Install

# 手动跑一次（未到点或本周期已成功都跳过，exit=2）
powershell -NoProfile -ExecutionPolicy Bypass -File D:\kaikaikid\tools\kai-mode\scripts\kai-jobs-schedule.ps1

# 强制全跑
powershell -NoProfile -ExecutionPolicy Bypass -File D:\kaikaikid\tools\kai-mode\scripts\kai-jobs-schedule.ps1 -Force

# 注销
powershell -NoProfile -ExecutionPolicy Bypass -File D:\kaikaikid\tools\kai-mode\scripts\kai-jobs-schedule.ps1 -Uninstall
```

## 4. 重试与兜底

| 参数 | 值 | 说明 |
| --- | --- | --- |
| `max_retries` | 3 | 首次失败 + 重试 3 次，共 4 次尝试 |
| `intervals_sec` | `[600, 1800, 3600]` | 失败后 10 分钟、30 分钟、60 分钟各重试一次 |
| `timeout_sec` | 1800 | 单次超时按 124 计，参与重试（原三个 job 均为 1800；`keep-fit-weekly` 为 900） |
| 启动失败 | — | 命令起不来（`OSError`）按 127 计，同样参与重试 |
| 退出码 | 0/1/2/3 | 0=成功、1=失败、2=跳过（未到点/本周期已成功/已有实例在跑）、3=未知 job |
| 单实例锁 | `state/jobs/<job>.lock` | 同一 job 已在跑就不重入，直接 exit=2 |
| 日终兜底 | 见下 | 当天全部重试失败则留 `status=failed`，次日 09:00 的 catch-up 再补 |

为什么间隔是 10/30/60 分钟而不是固定值：09:00 开机瞬间常见「Hindsight 还没起来」「网络栈没就绪」，10 分钟足够等到服务可连；30 分钟覆盖一次失败重启；60 分钟覆盖中午前的人工介入窗口。1 小时后仍失败，当天不再重试，等次日 09:00 的 catch-up，并在状态里留 `status=failed` 待人工看。

## 5. 看结果（这就是「直观看到是否成功」）

```powershell
# 一张表看全部 job 状态
python D:\kaikaikid\tools\kai-mode\scripts\job_runner.py list

# 单 job 详情
python D:\kaikaikid\tools\kai-mode\scripts\job_runner.py status dream-nightly

# 某天日志（attempt、exit、输出尾部）
Get-Content D:\kaikaikid\tools\kai-mode\logs\jobs\dream-nightly-20261203.log

# 调度触发记录（谁在什么时候叫了 catch-up、跳过还是补跑）
Get-Content D:\kaikaikid\tools\kai-mode\logs\jobs\scheduler.log

# 计划任务层面
Get-ScheduledTask -TaskPath "\kai-mode\" | Format-Table TaskName,State
Get-ScheduledTaskInfo -TaskPath "\kai-mode\" -TaskName "jobs-daily-0900"
```

状态文件 `state/jobs/<job>.status.json` 实际字段：`job`、`title`、`status`（success/failed/never）、`exit_code`、`attempts`、`max_attempts`、`started_at`、`finished_at`、`last_run_at`、`last_success_at`、`last_success_date`、`message`（末次输出摘要）、`log`（日志路径）、`schedule`。运行态不写进 status，看 `state/jobs/<job>.lock` 是否存在。

## 6. 为什么不挂到 agent 框架的定时任务上

| 方案 | 优点 | 代价 | 结论 |
| --- | --- | --- | --- |
| Windows 计划任务（现方案） | 不耗会话、不占模型、失败重试自己管、结果落文件 | 要在日志/状态里看，不在聊天窗 | 采用 |
| OpenBot routine 直接跑 job | 界面里能看见 run 记录 | 每次触发起一个 agent 会话：慢、烧额度、还会被 agent 自由发挥改写结果 | 不采用 |
| OpenBot routine 只做播报 | 聊天窗能收到「昨日 job 绿/红」 | 每天一次会话成本 | 可选，未启用 |

需要「聊天里能直观看到」时，正确做法是加一条播报 routine 读 `state/jobs/*.status.json` 和 `logs/jobs/*.log` 摘要，**而不是**让 routine 去执行 job。播报不做，本体系也完整可用。

## 7. 与角色下线的关系

- `dream` 技能（`core/skills/dream/SKILL.md`）保留为**人类手动入口**，不再是某角色的专属能力，也不再是唯一执行路径。
- 诺兹多姆 bank `assistant:nordrassil` 不再作为默认写入目标；`dream.py` 默认 bank 改为 `agent-30bc9422`（冒险团），可用 `DREAM_BANK` 覆盖。
- `scripts/role-memory.py` 已标 DEPRECATED（2026-12-01），逻辑已并入 `dream.py`，可安全退役；其写者契约（`WRITER_ROLE='shaman'`、shaman token）随已退役的 8788 记忆服务一并作废，`engine/memory/archive/` 下保留的实现仅作历史兼容，勿在新代码引用。
- 记忆接口契约已切换：`roles/persona/` 下 8 个角色（coordinator / architect / engineer / designer / primary / researcher / reviewer / writer）的 `memory.adapter` 统一为 `hindsight`；旧 persona 校验器按白名单 `MEMORY_ADAPTERS = {"hindsight"}` 校验（该层与其单测已于 v8 退役，归档见 C:/tmp/kai-mode-v7-archive/2026-12-07/）。persona 层只声明接口、只提候选（`write_policy=candidate_only`），**不直接写库**。（2026-12-04 补：运行期写入分级与窄口子见 `roles/memory-bank-policy.md` §七、§八。）
- 真正写库由 job 承担：`dream-nightly` 只出候选池，落库走 `dream.py write --input <候选.json>`（默认 dry-run，加 `--auto-write` 才写，缺证据直接拒）；`memory-audit-weekly` 只做全库体检与分级报告。两者都打 Hindsight API（`HINDSIGHT_API`，默认 `http://127.0.0.1:8888`），不依赖已退役的 8788 daemon。

## 8. 新增一个 job 的步骤

1. 在 `jobs/` 加一个 json，runner 认识的键：`name`、`title`、`schedule`（`kind`=daily/weekly、`time`、`weekday`（**1=周一 … 7=周日**）、`timezone`、`missed_policy`）、`command`（数组，`python` 自动换成当前解释器）、`timeout_sec`、`retry`（`max_retries`、`intervals_sec`）、`enabled`、`ignore_exit_code`、`owner`、`notes`。
2. 只报告类 job 加 `"ignore_exit_code": true`。
3. `python scripts/job_runner.py run --job <name> --force` 手跑一次确认。
4. 若是新时间段，改 `kai-jobs-schedule.ps1` 的 `-Install` 分支加触发器，重跑 `-Install`（幂等）。
5. 本文件登记一行。
