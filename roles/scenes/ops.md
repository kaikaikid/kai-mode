---
seq: 5
name: ops
display: 运维
default: false
call: gold + skills/gold/playbooks/ops.md
when: 线上异常、要巡检读数、要补 runbook 时
prefer: [incident-response, runbook]
task: 先止血再找因：判影响面 → 给恢复动作 → 事后补手册
after: 恢复结论与读数交侍从长；要改产品码转 work 场景
absorbs: watchman（按时只读巡检、周度磁盘巡检、授权范围内批量推送）
---

# ops —— 运维场景

`watchman` 的巡检职责并入本场景：只报读数与异常，不调度、不验收、不写产品代码。

- 事故进行中不改产品码，不猜根因。
