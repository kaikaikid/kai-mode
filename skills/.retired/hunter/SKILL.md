---
name: hunter
status: active
approved_by: human:kaikaikid
approved: 2026-12-11
sources: [skills/gold/SKILL.md, skills/incident-response/SKILL.md, skills/runbook/SKILL.md, skills/dna-flywheel/SKILL.md]
description: 猎人 / hunter（运维域壳）：先追踪止血，再设陷阱防复发——止损、读数、写手册。产物是恢复、步骤或读数。触发（酒馆）：出事了、止血、追痕迹、设个陷阱；（通用）救火、线上挂了、巡检、上线、回滚、运维手册、incident、runbook、health、alert；（行业）模型服务挂了、agent 跑飞、token 超限、评测红、pipeline 卡死、MCP 连不上、推理变慢。不做：事故中改产品代码、猜根因。
version: 0.2.0
updated: 2026-12-11
allowed-tools: Read Grep Bash
compatibility: Host-agnostic; 需要 gold 已装
---

# 猎人（hunter）—— 运维域壳

> 酒窖那间：灯最暗，管存量与火。先止血，再布陷阱，最后把脚印记下来。

## 步骤

1. **分流**：是「现在着火了」还是「例行要读数」——前者进第 2 步，后者进第 3 步。
2. **救火**：`incident-response` 先分级与止损，再记时间线，最后出复盘与后续票。事故中只做恢复，不改产品代码，不猜根因。
3. **例行**：要能照着跑的步骤 → `runbook`（每步带预期结果与失败分支）；要存量与巡检读数 → 直接出三行结论（结论／证据／下一步）。
4. **数据工程**：跑 DNA 校验与知识回流 → `dna-flywheel`（v1 只 validate／evaluate／reflux 三个纯文件子命令）。
5. **转票**：修代码的活全部转 `warrior`，本壳只出票不施工。
6. **安全暂停**：长任务需停时，先落断点与已完成清单再停；恢复先读断点，不重做。细节见 `references/perf-playbooks.md`。
7. **工作树清理**：只清已确认可丢弃的生成物与残留；未提交内容不删，拿不准交团长确认。
8. **性能与取证**：基线、运行时症状与 trace 产物分析按 `references/perf-playbooks.md`；不做持续刷指标。

## 不做

- 不在事故中改业务代码、不顺手重构。
- 不写没有验证办法的步骤。
- 不猜根因；证据不足就写「未定位」。

## 边界

- 上限 60 行；步骤只写技能名，不抄技能正文。
- 权限与密钥不落文档，只写引用位置。
- 删除类恢复动作交宿主原生确认卡，不代点。
