---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_3eb40609f06911f1a20652540072b1e8
    ReservedCode1: 8Hup7PKun1erakcio0QanfRe+MFNNPEO1vOC1Chx/jrxC5QbZukQeWNIzEwVbTBlHmWRtU/VzdN0i+CujaHSgxiqGHf0Kj4DqgAEqm2eqTqXCc+etEy1FEKCUgLeP0p06Z26UHQ3R+ZxUwnaFglWoVpyC56dZ53l6a4zAYQeIEvzZoAu4W/qyGFUG5U=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_3eb40609f06911f1a20652540072b1e8
    ReservedCode2: 8Hup7PKun1erakcio0QanfRe+MFNNPEO1vOC1Chx/jrxC5QbZukQeWNIzEwVbTBlHmWRtU/VzdN0i+CujaHSgxiqGHf0Kj4DqgAEqm2eqTqXCc+etEy1FEKCUgLeP0p06Z26UHQ3R+ZxUwnaFglWoVpyC56dZ53l6a4zAYQeIEvzZoAu4W/qyGFUG5U=
---

# 0052 无外部票源：票状态正本归于看板卡片 id

## Status

**accepted** —— 2026-12-05 用户拍板「本项目无外部票源」后落地；适用范围是本条 D1 定义的 none 形态，即 `issue.platform=none` 的单仓项目（首个落点：`D:\kaikaikid\tools\kai-studio`）。

## Context

本条要解的是三处口径空位，均由「单仓＋单人＋不走 GitHub」这一形态暴露出来。

| 面 | 现状 |
|---|---|
| 规范允许票源取 none | `core/skills/set-kai-mode/references/setup-qa.md:10` 第 2 问票源给 `github`／`none` 两档，默认 `github`；`templates/kai-mode.project.json:61-65` 的 `issue.platform` 枚举含 `none` |
| 但正本被指给票源 Issue | `core/skills/kai-handoff/SKILL.md:55` 原文「**看板不是任务状态正本**（正本＝票源 Issue）」；`handoff/60-board/README.md:5` 原文「**不是任务状态正本**——票源（Issue）才是正本；要升格须走 ADR」 |
| 关单闸依赖远端 | `templates/dual-repo.md:33` 铁律 5「关单闸只认 `{{DEV_REPO}}` 的 origin 主分支」；单仓仍生效（同文件 `:48`），但无远端时这条闸没有可认的对象 |
| 实际早已按无票运行 | 本仓全部看板卡 `ticket` 字段实测为 `-`；卡片 id 承担唯一标识（`handoff/60-board/README.md:18`「`id` `YYYYMMDD-NN`，脚本生成，全局唯一——无票任务靠它追踪」） |

缺口的性质不是「能不能不用 GitHub」（规范明文允许），而是**选 `none` 之后正本落到哪、关单凭什么是证据**。按 `60-board/README.md:5` 的授权，给看板升格必须走 ADR——本条就是那条 ADR。

无人格字段入本条：skin／persona 的正本归属见 ADR-0034 D2 与 ADR-0042，与本条无关。

## Decision

### D1 无外部票源时，票状态正本＝`handoff/60-board` 卡片 id

配置实例写 `issue.platform = "none"`、`issue.repo = null`（键保留，值置 null）。此时：

- **正本**是 `handoff/60-board/{open,claimed,done,archive}/` 下的卡片文件，卡片 id（`YYYYMMDD-NN`）是票的唯一标识；
- 一张卡的 frontmatter 就是完整生命周期记录：`created_at` / `claimed_by` / `claimed_at` / `closed_at` / `outcome` 全在卡上（`handoff/60-board/README.md:62`），归档不另建文件；
- 卡片的 `ticket` 字段一律写 `-`。**不许为了「看起来有票」而编造票号**，也不许把 id 抄进 `ticket` 冒充票号——id 与票号是两个字段，`ticket: -` 是诚实读数。

### D2 既有「正本指向票源 Issue」的文字不作废，只收窄适用面

`SKILL.md:55`、`60-board/README.md:5`、`handoff/README.md:44` 的原文**一律保留不改**。本条对它们的关系是收窄解释，不是推翻：

- 有外部票源的仓（`issue.platform ≠ none`）：正本仍是票源 Issue，看板仍是镜子。原文字在这些仓逐字生效；
- 无外部票源的仓（`issue.platform = none`）：不存在「票源 Issue」这一实体，正本由本条落到卡片 id 上。

即：原文描述的是「票源存在时的分工」，本条补的是「票源被配置为 none 时那个位置填什么」。两段不并列成两份定义——票口径只在本文一处，`SKILL.md` 与看板 README 不再另写一条同义规定。

### D3 无远端时，关单闸以 `handoff-board close --outcome` 为唯一收口证据

单仓私有无远端时，铁律 5 的「origin 主分支」不存在，关单改为认卡片自己的闭环动作：

```
python <kai-handoff 技能目录>/scripts/handoff-board.py close <id> --outcome "<结果>"
```

`--outcome` 是必填参数（`scripts/handoff-board.py close --help`），执行后卡片的 `state` 落 `done`、`closed_at` 有值、`outcome` 非空。这三项齐全即视为关单完成。

反向约束（同样的效力）：

- 「文件已改完」「本地已提交」**都不是**关单证据——本地提交不进远端，也进不了任何一条现有闸；
- 未写 `--outcome` 就把卡从 `claimed/` 手搬到 `done/`，视为假关单，按 `README.md:62`「卡片本身是生命周期记录」判为记录残缺；
- 一旦该仓后来接入远端，铁律 5 自动恢复效力，本条关单证据与「用户推送」同时成立才算闭环。

### D4 接入外部票源是一条新 ADR，不在本条上追加

将来若改用 GitHub／GitLab 等票源：另立 ADR，同时改实例的 `issue.platform`／`issue.repo`，并把看板卡 `ticket` 字段补成真实票号。**本条不预留「先 none 后 github」的混合态**，避免出现「声称有票源、实际从不调用」的不一致（`issue-guard.py:40-56` 在 `platform=github` 时会强制 `gh issue create` 带 `--repo`，混合态下这条守卫会持续误报）。

## Consequences

- 好的一面：`none` 形态第一次有了可指认的正本与关单证据，不再是「规范允许但没写落到哪」的灰区；之后每个单仓私有项目照本条执行即可，不必各自重议。
- 代价：正本不再有远端副本，卡片只在本机磁盘上，丢失即丢失（与「单仓不推远端」的既有取舍同源，不是本条新增的风险）；`ticket: -` 的卡片无法与任何外部系统对账。
- 遗留：`SKILL.md:55` 与两处 README 的文字仍只描述「票源存在」那一侧，本轮按 D2 有意不改；若日后要改，须在框架仓统一改这三处，并把「`none` 形态见 ADR-0052」作为指针写进去，不得在那里复述本条正文。
- 边界：本条只管票状态正本与关单证据，不管票的分诊、里程碑闸门与角色判据——那些仍住技能正文与分诊标签规范。也不管发布形态与人格归属，各自由 `release` 段与 ADR-0034／ADR-0042 管。
*（内容由AI生成，仅供参考）*
