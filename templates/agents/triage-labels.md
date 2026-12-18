# 分诊标签

五个规范角色 → 本项目票仓实际使用的标签字符串。技能说「打 ready-for-agent」时，按右列落地。

| 规范角色 | 本项目标签 | 含义 |
| --- | --- | --- |
| `needs-triage` | `needs-triage` | 维护者待评估 |
| `needs-info` | `needs-info` | 等报告人补信息 |
| `ready-for-agent` | `ready-for-agent` | 规格齐全，可交给 agent |
| `ready-for-human` | `ready-for-human` | 需人工实现 |
| `wontfix` | `wontfix` | 不处理 |

- 票仓：{{REPO}}；标签先存在再打：`gh label create <name> --repo {{REPO}}`。
- 平台为 `none` 时本表只作记录口径，不落远端标签。
- V1 的四条队列标签（main-queue 等）已随岗位体系退役，不再被任何技能读取；历史 Issue 上残留可保留也可清理。
