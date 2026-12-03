---
name: kai-mode-sync
status: active
approved_by: human:kaikaikid
approved: 2026-12-03
sources:
  - resource: "scripts/release.ps1"
    note: "单分支发布脚本：tag 校验、main 与 tag 推送、pre-apply-check 守卫、中央库回写、OpenBot 投影同步"
  - resource: "scripts/render-openbot.py"
    note: "OpenBot AGENTS 投影：正本 → 各 agent 工作区实体文件，带指纹，--check 报状态、--apply 同步"
  - resource: "core/skills/set-kai-mode/scripts/magpie-sync.py"
    note: "中央技能库同步：apply／check，--include-manual 覆盖手动件"
description: >
  全面同步（别名「全面同步_kai-mode」，kai-mode／OpenBot 正本负责人专属）：门禁测试全绿→提交推送→
  实装从远端拉起→技能库与宿主副本同步→OpenBot 指令投影与技能副本同步→手册与 wiki 同步→回执。
  只服务 kai-mode 正本、中央库、宿主落点与 OpenBot agent 投影这四面对齐；其他宿主与项目走各自流程，
  不要套用本技能的顺序。触发：全面同步、全局同步、全量同步、把 kai-mode 与 OpenBot 一起对齐。
version: 1.0.0
updated: 2026-12-03
allowed-tools: Read Grep Bash
compatibility: Host-agnostic
metadata:
  alias: 全面同步_kai-mode
---

# kai-mode-sync —— 改完落地的固定流程

目标：开发仓、远端、实装、技能库、宿主副本、文档六处同点，读数全绿，留回执。不跳步、不事后补。

岗位边界：这是 kai-mode／OpenBot 正本负责人的**专属**技能，只有该负责人跑整套流程。别的角色要这套落地，
把任务交给该负责人；多套落地顺序会互相覆盖派生面。

## 0. 先看现场（不汇报这一步）

- `git status -sb`、`git log --oneline -1`，确认分支与远端位置。
- 列出本轮改动文件，有 pre-existing 脏件先分类：相关改动留下，无关改动用可逆方式收起并留回执。

## 1. 门禁与测试先行

- 跑 `python scripts/doctor.py --with-tests`；红了就地修，不带病往下走。
- 注册表／投影／插件摘要／库副本落后这类红，按第 4 节重出生成物再跑——那是派生面落后，不是代码错。

## 2. 提交与推送

- `git add -A` 后先 `git status --short` 看改动面，确认无误带文件；commit 写清做了什么、为什么。
- `git push` 后核对本地与远端同点（`git rev-parse --short HEAD` vs `git rev-parse origin/main`）。
- 推送只解「远端有数」，不解「实装已更新」——两处是不同 checkout。

## 3. 本地实装从远端拉起

- 切到实装目录跑 `git pull --ff-only`，只接受快进；分叉停下来问，不强行合。
- 核对实装与源码仓同 commit，不一致不算落地完。

## 4. kai-mode 派生面同步（固定顺序）

按顺序跑，前一步没绿不进下一步：

1. `python scripts/plugin-check.py --bump` 刷新插件锁。安装面内容变了，锁不刷新 doctor 必红。
2. `python core/skills/set-kai-mode/scripts/magpie-sync.py apply --include-manual --root <仓库根> --library <库根>/skills`。显式 `--root` 锚定正本；漏 `--include-manual` 会让手动件各库漂一份。
3. `python scripts/doctor.py --with-tests`。这是正本级总门；不带 `--with-tests` 会漏测试红。
4. `python <magpie>/scripts/build-skills-zh.py --target codex --target cursor --only <技能名> --apply --no-manual`。生成器只刷新目标副本根文件，references 可能仍缺，第 5 步补。
5. 按库逐字补齐宿主副本里的 references：只复制缺失或内容不符的文件，不删额外文件。
6. `python <magpie>/scripts/scan-skill-meta.py` 再 `build-skill-manual.py --rescan`，然后 `<magpie>/magpie.exe library sync`。手册新鲜度靠重扫；界面读索引，不同步看不到新技能。
7. `build-skills-zh.py --check` 与 `magpie-sync.py check --root ... --library ...` 同时复核——两者量的是不同面。

判据：`magpie-sync check` 的 `drifted` 必须为 false 且无落点内容漂；`doctor --with-tests` 必须 0 红。
先红后单独复测全绿，按 doctor 的最终读数验收，不把一次抖动当通过。

## 5. OpenBot 投影与宿主副本

OpenBot 有两面派生：**指令面**（每个 agent 工作区的 `AGENTS.md`）与**技能面**（工作区里的技能副本），
一个绿不代表另一个绿。

### 5.1 指令面：AGENTS.md 是投影，不是手写件

- 正本在 `adapters/openbot/agents/<person_role_id>.md`，落点是 `~/OpenBot/Agents/<agent_id>/AGENTS.md`。改角色职能、边界、交接方式先改正本，不要手改落点。
- 同步：`python scripts/render-openbot.py --apply`；`--check` 只报 `synced／drift／missing／symlink`。落点必须是**工作区内的实体文件**——OpenBot 的「助手设置 → 指令」拒绝打开工作区之外的路径，软链不可用。
- 漂移由 doctor 的 `openbot-projection` 拦（落后／缺失／软链即红）。红了先 `--apply` 再复跑；手改落点会被下次同步覆盖。
- 同步时机已内建：`scripts/release.ps1` 发布后自动同步，`scripts/kai-jobs-manual.ps1` 手动激活 job 时也同步一次兜底。

### 5.2 技能面：agent 工作区里的技能副本

- `python <magpie>/scripts/openbot-always-sync.py` 把中央库技能铺到各 agent 工作区；先 `--dry-run` 看漂移面再落盘。
- 退役技能从各工作区移走（移进各自 `.retired`，不硬删），副本还在就会被当成可用能力读到。
- 改「哪个 agent 装哪些技能」改中央库同步配置，不手改各工作区清单。

### 5.3 MCP 面

- 注册表是全局一张表，按 agent 分配。不要为省 token 拆多条注册——工具名按需加载，拆注册只让硬门与工具名更乱。
- 改完用 `openbot.test_mcp_server` 验收连通与工具数；改 server 名或地址要让用户确认 agent 分配没被带偏。

## 6. 消费端边界

- 命令行宿主与库锚点家目录是全量消费端（逐宿主差异见 `adapters/`），按第 4 节铺齐并复核。
- `.workbuddy`、`.claude` 不作为全量消费端铺满；生成器报「副本＋软链≠正本技能数」时记为预期差异，不为消红铺满无关技能。
- 清理旧软链前先备份链接清单，移动而不是删除——只看「有链接」不能判废弃。

## 7. 文档与 wiki 同步（只改现行，不管历史）

- 只更新现行规范页的模板、读数、版本对应；历史版本页与版本记录行不动。
- 能归档就不删，想删页先问；标题去版本号，同步节只记结论与读数。

## 8. 回执与验收

- 报：commit、门禁读数、测试数、各面同点确认（开发仓／远端／实装／技能库／宿主副本／文档）。
- 没做的单列「未做完」，要拍板的单列「待你拍板」；改动与派生面分开报。
- 不写「已生效」除非对方确认收到；不把「已推送」说成「对方已收到」。
- 验收：各面同一 commit 或逐字一致，门禁全绿，回执可追溯。

## 相邻技能

- 新增或移植技能、设计挂载归属：用「技能挂载设计」。
- 版本号／CHANGELOG／发版 tag 的判定：用「项目版本发版」；仓内已有发布脚本的走脚本不手搓。
- 角色提示词正本与落点一致性：用「kai-role-prompt」；OpenBot 落点同步动作走本技能第 5.1 节。
- 技能清单、查重、退役与同步门禁：用「Kai-mode Skill 治理」；本技能只跑同步顺序，不做技能治理。
