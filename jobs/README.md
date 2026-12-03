# jobs —— 后台职能的承载层

成立时间：2026-12-02。背景：记忆整理等后台职能原先挂在「诺兹多姆」这个前台人格角色上，
角色一开口就是一个 agent 会话，成本高、结果看不见、还和「大厂没有专职记忆角色」的通行做法相悖。
本层把这些职能改成 **job 定义 + 脚本**：不唤醒任何 agent 会话，纯脚本执行，结果落状态文件与日志。

## 目录

| 路径 | 作用 |
|---|---|
| `jobs/<name>.json` | job 定义（调度、命令、超时、重试策略） |
| `scripts/job_runner.py` | 通用执行器：重试退避、单实例锁、状态落盘、登录补跑 |
| `scripts/dream.py` | `dream-nightly` 执行体：记忆整理（机械纪律 + 候选池） |
| `scripts/memory-audit.py` | `memory-audit-weekly` 执行体：账本只读周检 |
| `state/jobs/<name>.status.json` | 最近一次运行的状态（成功与否、尝试次数、退出码、日志尾） |
| `state/dream/*.json` | 候选池、查重结果、审计报告 |
| `logs/jobs/<name>-YYYYMMDD.log` | 逐次尝试的完整日志，保留 30 天 |

## 调度语义（scheduled 模式下）

- **每天 09:00 或 09:00 后首次打开电脑**：计划任务在 09:00 定点触发一次；
  登录触发与每 3 小时的兜底巡检再跑 `job_runner.py catch-up`，本周期尚未成功就补跑一次
  （等价 `missed_policy=run-once`）。daily 按「当日」判重，weekly 按「同一 ISO 年周」判重，
  且 weekly 不要求当天正好是排期日——本周排期时刻已过且未成功即补。

## 调度模式（2026-12-03 起默认手动）

- **默认 manual**：不再依赖 Windows 计划任务定点唤醒；由人或 OpenBot routine 手动触发
  `scripts/kai-jobs-manual.ps1`。纯脚本执行，不启动 agent 会话，跑完渲染自包含状态页
  `state/jobs/dashboard.html`。开关在 `state/jobs/scheduler-mode.json`（`manual`／`scheduled`）。
- **计划任务仍可能被系统唤起**：`kai-jobs-schedule.ps1` 在 manual 模式下会直接跳过、不跑任何 job
  （显式 `-Force` 仍可强制跑一次）。本机三个任务的删除被系统权限拒绝，故用闸门而非删除。
- **恢复定时**：`scripts/kai-jobs-schedule.ps1 -Install`（幂等，注册三个触发器并置 scheduled）。
- **失败兜底**：首次失败后按 10 / 30 / 60 分钟退避重试，**最多重试 3 次**
  （最坏共 4 次尝试）。三次都失败即当日收口为 `failed`，不再硬撑，次日重新开始。
- **单实例**：`state/jobs/<name>.lock` 记 pid，定点触发与登录补跑撞车时后者直接跳过。

## 常用命令

```bash
powershell -File scripts\kai-jobs-manual.ps1              # 手动跑全部 job + 出状态页
powershell -File scripts\kai-jobs-manual.ps1 -Job dream-nightly
powershell -File scripts\kai-jobs-manual.ps1 -NoRun -Open  # 只出页并打开
python scripts/job_runner.py list                  # 看所有 job 与最近状态
python scripts/job_runner.py status --json         # 机读
python scripts/jobs-dashboard.py                   # 只渲染状态页
python scripts/job_runner.py run --job dream-nightly --force
python scripts/dream.py check                      # 手动体检
python scripts/memory-audit.py --sample 50         # 小样本试审
```

## 看结果的两个口

1. **状态页**：`state/jobs/dashboard.html`（`jobs-dashboard.py` 生成，单文件、零外链），
   一屏看全每个 job 的绿/红、上次运行/成功、尝试次数、退出码、摘要与日志尾。
2. **状态文件 / 命令**：`python scripts/job_runner.py list` 直接出成功与否、尝试次数、退出码。
3. **OpenBot routine（手动激活，默认暂停）**：鲨鱼妹（agent-1232d150）名下已有
   「kai-mode job 手动激活」routine（`active=false`），手动点运行才跑脚本并回一行结论。
   routine 只做触发与播报，计算全在脚本层；不建定点 routine，避免每次唤醒 agent 会话烧额度。
   **禁止**让 routine 承担 job 的计算逻辑（慢、烧额度、结果会被改写）。

## 增删 job

1. 放一个 `jobs/<name>.json`，字段照抄 `dream-nightly.json`。
2. `command` 里 `python` 会被替换成当前解释器；跨仓脚本请写绝对路径。
3. 注册系统计划任务：跑 `scripts/kai-jobs-schedule.ps1 -Install`（幂等，建 09:00 / 登录 / 每 3 小时三个触发器）。
   不要再手工 `schtasks` 建任务，避免与本仓唯一入口分叉。

```powershell
# 注册 / 注销（幂等，唯一入口）
powershell -NoProfile -ExecutionPolicy Bypass -File D:\kaikaikid\tools\kai-mode\scripts\kai-jobs-schedule.ps1 -Install
powershell -NoProfile -ExecutionPolicy Bypass -File D:\kaikaikid\tools\kai-mode\scripts\kai-jobs-schedule.ps1 -Uninstall
```

体系总说明见 `docs/jobs.md`。
