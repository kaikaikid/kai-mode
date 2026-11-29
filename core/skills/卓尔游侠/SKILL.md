---
name: 卓尔游侠
status: retired
approved_by: human:kaikaikid
approved: 2026-11-09
sources:
  - resource: "../../../core/skills/gold/SKILL.md"
    note: "子代理纪律（默认零、先报数量）的正本在 gold"
description: >
  唤醒 崔希丝（卓尔游侠 · researcher）子代理的薄入口。中文默认：`/卓尔游侠`（本技能名，命令面上可用）；
  「崔希丝」与「researcher」作自然语言唤醒词也认。
  外部调查、资料与证据搜集。不自动派发；定好任务包后按宿主已配的方式起。
  触发：`/卓尔游侠`（命令）；自然语言「叫崔希丝」「叫卓尔游侠」也认；`researcher` 是工程标识（subagent_type）。
version: 0.3.0
updated: 2026-11-09
allowed-tools: Read Grep
---

# 卓尔游侠（崔希丝）—— 直接唤醒

> 角色身份、职责与边界住角色正本（装机时由 `set-kai-mode` 渲染成宿主 agent 文件）；本技能只管唤醒与任务包。
> 纪律正本在 `gold/SKILL.md`「子代理纪律」，本文件不复述。

## 唤醒

用宿主已配的方式起一个 `researcher` 子代理：有原生子代理的宿主用 `subagent_type=researcher`（或 agent 文件名）；
无原生子代理、本身是命令行 agent 工具的宿主，走本宿主自己的 CLI 进程，带角色提示词与 `只读` 档位。
具体命令样例住 `adapters/<宿主>.md` 与装机回执；本技能不复述。禁止跨宿主借兵。

## 任务包（缺一项不派）

目标一句话 · 范围（含/不含）· AC 可机检 · 权限（只读/可写范围）· 交付格式与路径 · 预算（迭代/超时）。
- 审查类强制**新上下文、只读、不继承执行者完整历史**；不得修改被审物。

## 纪律（摘自 gold）

默认 0；派之前报「几个、为什么、上限几」；机械/单一活 ≤1，标准施工 ≤3；深度固定 1 层。

**终点**：子代理拿到任务包并已起，或判定不派（记原因）。
