---
name: set-auto-loop
status: active
approved_by: human:kaikaikid
approved: 2026-12-17
sources: []
description: >
  初始化本机自动模式面：飞书取任务 routine、kai.task 直调入口、看板源登记与自检。
  触发：自动模式初始化、auto-loop 初始化、开启自动模式、注册飞书取任务、region 直调。
  不做：不装机不升级框架（归 set-kai-mode）、不注册执行会话（归 fleet/OpenBot routine）、不写 autoloop 规则文件。
version: 0.1.0
updated: 2026-12-17
metadata:
  alias: 自动模式初始化
---

# set-auto-loop —— 自动模式初始化

> 一句话：按方案 `../../../docs/design/2026-12-17-autoloop瘦身迁移与set-auto-loop方案.md` 初始化本机自动模式面，之后全部配置只经本技能。

## 角色定位

- 是：自动模式面的初始化入口（飞书取任务、region 直调、看板源登记）。
- 不是：框架装机/升级（`set-kai-mode`）、执行会话注册（fleet / OpenBot routine）、TS 中台（已砍，不重装）。

## 硬规则

| # | 规则 | 怎么判 |
|---|---|---|
| 1 | 只管自动模式面，不碰装机与升级 | 产物不含框架版本/升级包字样，`set-kai-mode` 触发词（装机、升级、投影）不在本技能 |
| 2 | 不写、不生成 autoloop 规则文件 | `~/.agent-autoloop/rules.json` 不被本技能写入；`gen-rules.py` 只校验 |
| 3 | 收件人不动 | 飞书脚本的收件 routine（agent/routine id）注册前后逐字一致 |
| 4 | 密钥与令牌不进仓 | 初始化记录与仓内文件不含 token；状态位落在 `.coding/`（不入库） |
| 5 | 先干跑后启用 | `dispatch_region.py --dry-run` 命中正确 region 才算过第 4 步；飞书 routine 先建暂停、验收后才启用 |
| 6 | 没装 OpenBot 就如实报缺件 | routine 注册失败写明缺什么，不假装已具备 |

## 怎么走

1. **检查前置** —— 跑 `python ../../../.coding/gen-rules.py` 校验 regions.json（仓根、区域 id/path 全在）。**终点**：输出 regions 清单且 rc=0。
2. **初始化运行目录** —— 建 `.coding/feishu-poller/`，把水位线 `state-openbot.json` 放进去（从旧位复制，不重置 seen_ids）；脚本本体在 `../../../scripts/poll_feishu_openbot.py`。**终点**：状态文件存在且 last_time/seen_ids 与旧位一致。
3. **注册飞书取任务 routine** —— 在本机 OpenBot 上建每 3 分钟 routine 跑该脚本（OpenBot 间隔下限 3 分钟）；先建为暂停，与旧链并行验证（dry-run 比对）通过后才启用。**终点**：routine 存在、收件人未变、状态（暂停/启用）与验收结论一致。
4. **干跑一条直调** —— `python ../../../scripts/dispatch_region.py --text "region:kai-mode <任务>" --dry-run`。**终点**：输出 `type=kai.task.kai-mode` 且 rc=0。
5. **登记看板源并验生成** —— 按 `references/board-source.md` 核对每个 region 的看板源（board.config.json 与活数据端口），并验 board_live 能生成。**终点**：登记表与实测一致。
6. **留初始化记录** —— 写 `.coding/auto-loop-init.json`：版本、时间、region 清单、routine id 与状态。**终点**：文件存在且不含密钥。
7. **自检** —— 相关 doctor 项（`check-registry`、`method-pointers`、`governance-assets`）绿才报完成。**终点**：逐项读数齐。

## 路由

| 场景 | 打开 |
|---|---|
| 看板源登记细则 | `references/board-source.md` |
| 迁移来历与取舍 | `../../../docs/design/2026-12-17-autoloop瘦身迁移与set-auto-loop方案.md` |
| 模式判据 | `../../../docs/governance/domains/common/rules/004-mode-first.md` 至 `../../../docs/governance/domains/common/rules/009-auto-loop-run.md` |

## 派子 agent

启动子 agent，kickoff 第一行固定为：

```text
Read <本技能目录>/worker.md before anything else.
```

## 交差格式（固定三行）

1. **做了什么**：路径 ＋ 文件数 ＋ 行数。
2. **证据**：校验脚本的真实输出（逐项 ＋ rc）。转述不算证据。
3. **还欠什么**：没验证的假设、要人拍板的分歧。

## 验证

```text
python apps/skills/set-auto-loop/scripts/check-skill.py apps/skills/set-auto-loop
python scripts/check-registry.py
```
