---
name: long-running-setup
status: active
approved_by: human:kaikaikid
approved: 2026-12-19
sources:
  - resource: "scripts/scan_long_running.py"
    note: "十项清单的只读机械盘点住脚本：settings 解析、CI 与钩子检出"
description: >
  长会话装机自检：按十项清单只读盘点拒绝规则、沙箱、验收钩子与 CI，列缺口不自动装。
  任意仓可用，不限 kai-mode 仓；装机本体归 set-kai-mode-home，本技能只管长会话就绪面。
  触发：`/long-running-setup`、「把这个仓搭好跑长会话」「长会话自检」、装机后体检。
version: 0.1.0
updated: 2026-12-19
allowed-tools: Read Grep Bash
compatibility: Requires python3
metadata:
  alias: 长会话自检
---

# long-running-setup —— 长会话就绪自检

> 把「让模型自己跑长任务」的责任从人盯步骤，搬到确定性环境上：能用规则拦的别靠提示词，
> 能用钩子验的别靠收尾自觉。本技能是通用版（任意仓可用），十项清单译自公开最佳实践的长会话搭法，
> 落点全部译成 kai 口径，不抄任何宿主的私有词。
> 与 `set-kai-mode-home` 分工：装 kai-mode 本体归它；本技能只查长会话就绪面，
> 可在 kai 仓上叠加跑，也可单独在别的仓跑。

## 十项清单（状态只出自盘点读数）

| 项 | 查什么 | 算已就位 |
|---|---|---|
| 1 项目说明 | `CLAUDE.md`／`AGENTS.md` 根入口在位且只留指针与隐性知识 | 文件在位（内容审计归 `harness-audit` 指令面审计节） |
| 2 自动模式 | 宿主权限模式已设为自动档并留痕 | settings 里读得到模式值，或人工确认已设 |
| 3 拒绝规则 | 不可逆操作写进 `permissions.deny`（确定性拦截，不靠模型记警告） | deny 非空；命令守卫钩子（PreToolUse）可叠加 |
| 4 沙箱 | OS 层限制文件与网络触及面（权限管能不能做，沙箱管做完能碰到什么） | 宿主沙箱配置检出或人工确认档位 |
| 5 云端环境 | 云会话隔离（密钥不落执行机） | 本地部署记「不适用」即可，不强求 |
| 6 验收检查 | 有可机检的完成判据（测试／门禁脚本／真跑命令） | 入口存在且真跑过一次有读数 |
| 7 Stop 钩子 | 收尾检查进生命周期钩子，失败 `exit 2` 拦住结束并回传修复要求 | `hooks.Stop` 已挂且自测过拦截 |
| 8 CI | 远端自动复跑同一组检查 | workflow 在位 |
| 9 审查 | 编排会话评审工作会话；reviewer 独立于施工者 | reviewer 定义在位且不与施工者同会话 |
| 10 Projects | 项目级配置面（实例／项目级宿主配置） | 配置文件在位 |

## 怎么走

1. **只读盘点** —— 先跑机械腿，逐项标「已检出／未检出／需人工确认／不适用」并附证据：

   ```bash
   python <本技能目录>/scripts/scan_long_running.py --root <仓根>
   ```

   **终点**：十项状态表落手；脚本够不着的面（宿主全局 settings 等）标「需人工确认」，不猜。
2. **念缺口清单** —— 只列未检出与需人工项，附每项的补法与代价；已就位逐项说「跳过」。
   用户点头才进入第 3 步；不闷头全装。
   **终点**：用户对要装的项逐项拍过板。
3. **逐项装、逐项验** —— deny 规则与钩子写入宿主 settings 前先备份原文件；
   钩子脚本必须先自测（造一条该拦的命令，确认真被拦）才算挂上；
   Stop 钩子验「检查失败时任务被拦下」而非只看配置存在。
   每装一项重跑第 1 步盘点，只认状态变化的读数。
   **终点**：每项以盘点读数或自测输出为凭；缺件按三格登记（缺什么／卡在哪一步／要谁拍）。

## 硬规则

- 不可逆操作（丢弃未提交改动、泄密路径、强推、`reset --hard` 一类）必须用 deny 或守卫钩子
  确定性拦截，不许只写一句提示词警告当门禁。
- 改全局／用户级 settings 前必须备份且先问；项目级优先，不顺手扩大拦截面。
- 宿主没有对应钩子口或沙箱口 ⇒ 登记 `no-hook-surface`／`no-sandbox-surface`，不许谎报已拦截。
- 装机写操作不静默吞错：读数只出自盘点与自测命令，「全绿」二字不算证据。

## 验证

```text
维护侧体检（不随技能安装）：plugin-check ＋ 仓级 doctor
技能自测：python -m pytest skills/long-running-setup/tests -q
```

## 正本

- `scripts/scan_long_running.py` —— 十项清单的只读盘点
- `../set-kai-mode-home/SKILL.md` —— kai-mode 本体装机（本技能只管就绪面，转介不复述）
- `../harness-audit/SKILL.md` —— 第 1 项的内容审计（指令面审计节，入口文件只留隐性知识）
