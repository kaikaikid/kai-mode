# handoff/ — 交接文档目录

> 本仓交接类文档唯一落点。**AI 归档只需读下面两张表**（§2 槽位表 + §3 字段表）。

## 1. 落盘路径（硬性两级）

```
handoff/<槽>/<YYYY-MM>/YYYY-MM-DD-<票号|slug>-<类型>.md
```

例：`handoff/20-plan/2026-10/2026-10-23-<主题>-plan.md`

## 2. 槽位表：类型词 → 槽

| 槽 | 类型词 |
|---|---|
| `00-inbox` | 任意（判不了类暂放，**7 天内必须归位**） |
| `10-session` | `handoff` `carry` |
| `20-plan` | `plan` `fixplan` `design` `spec` `roadmap` |
| `30-research` | `research` `analysis` `comparison` `census` `survey` |
| `40-review` | `review` `audit` `triage` `postmortem` `acceptance` |
| `50-comms` | `msg` `ask` `answer` `notice`（角色之间传话，见 §2.1） |
| `60-board` | `task` `hotfix` `dispatch` `claim` `blocked`（看板**数据层**，见 [60-board/README.md](60-board/README.md)；人读展示由看板技能提供） |
| `90-archive` | 归档区，按 `YYYY-MM/` 分月 |

判定顺序：文件名尾类型词 → 命中即落对应槽；看不出来进 `00-inbox/`，7 天内补齐类型词归位。
`60-board` 不按月分，按状态分（`open/claimed/done/archive`）。

### 2.1 `50-comms/` —— 角色的沟通面

**谁跟谁说话，就落这里**，按月分目录，一件一条，不建目录树。

| 类型词 | 什么时候用 |
|---|---|
| `msg` | 角色之间通知一件事（「你的票我退了」「任务表已改」） |
| `ask` | 要另一个角色回答一个具体问题（一个文件只问一件事） |
| `answer` | 回答某个 `ask`，文件名带被回答的件名 |
| `notice` | 对下一轮生效的约定（「这几张票先别碰」） |

- 字段：§3 六字段 ＋ **`to_role`**（收件角色），`owner_role` 写发件角色
- 一个件**只谈一件事**；同一个话题的往返追加在同一个文件里，不新开
- **不是聊天记录**：结论与下一步写清楚，过程不记
- 与 `60-board` 分工：**要有人干活 → 看板（`task`/`hotfix`）；只是要让对方知道 → 这里**
- 状态正本仍是票源（Issue）；这里传的是**话**，不是票状态

## 3. frontmatter（必填 —— AI 认用途读字段，不读正文猜）

| 字段 | 值 |
|---|---|
| `slot` | 槽名，**必须等于实际所在槽** |
| `type` | 类型词，**必须等于文件名尾类型词** |
| `ticket` | 票号（`#12`）；**没开票写 `-`** |
| `date` | `YYYY-MM-DD` |
| `owner_role` | **负责角色**，取八个 role_id 之一：`coordinator`（康娜）／`researcher`／`architect`／`engineer`／`designer`／`writer`／`archivist`／`reviewer` |
| `persona` | **角色模板 id**：这次的会话按哪份模板跑（如 `engineer`／`reviewer`）。字段名是既有契约，不改名 |
| `target_model_tier` | **下一棒该用什么档位的脑子**：`light`／`medium`／`careful`／`heavy`／`fable`（ADR-0049 D10）。换模型交接必填 |

三个词别混：**默认入口**＝侍从长（鲨鱼妹），唯一对话面，不填进这两个字段；**角色模板**＝稳定的身份、职责与方法
（版本化正本，住 `roles/canon/`）；**角色实例**＝按某份模板起的一次任务会话，同模板可多实例、各自上下文隔离。
`owner_role` 记「这张活归谁」，`persona` 记「按哪份模板跑」。取值域同一套 role_id，不再有岗位／人格两套说法。

**六字段缺一即判红**（`slot`／`type`／`date`／`owner_role`／`persona`／`target_model_tier`）：首行写了 `---`、
块里却只有导出工具塞的 AIGC 元信息，也算缺——机器正本要真读得到字段，不能靠一个空壳块糊过去。

适用范围：交接文档层（`00-inbox`／`10-session`／`20-plan`／`30-research`／`40-review`／`50-comms`）。
不适用：`60-board` 卡片是看板数据层另一套 schema（`id`／`state`／`role`／`created_at`，由 `scripts/handoff-board.py` 管），
`90-archive` 按 §5 保留原件不再改。

模板：`templates/HANDOFF-template.md`

## 4. 路径纪律

- 一律**相对仓根**（`core/skills/gold/SKILL.md`）；**禁写 `D:\` `C:\`** 机器绝对路径
- 只放 `.md`；仓根 `.md` 只放项目级说明（如 `README`/`AGENTS`/`CHANGELOG`/`GLOSSARY`），业务正文别散落

## 5. 寿命（14 天生命周期，硬约束）

- **一件交接文档的生命周期是 14 天**，从文件名日期起算。满 14 天仍在工作槽（`10-session`/`20-plan`/`30-research`/`40-review`/`50-comms`/`60-board` 的 open·claimed）就是沉淀失败，必须做二选一：
  1. **归档**：移到 `90-archive/YYYY-MM/`（保留原件，不再改）；
  2. **提炼**：把结论写进 `docs/`（ADR / spec）后归档原件。
- 到期前 2 天 doctor 给黄提示（`剩 N 天到期`）；满期后给黄提示（`已存 N 天`）。判黄不判红——超期天数随日期自己变，判红会把「停机前必须绿」变成跨天时间弹（体检 L8）。硬约束靠这条规则 + 每批收工时集中归档兑现，不靠红灯。
- 豁免计龄：`60-board/done/`、`60-board/archive/`、`90-archive/`；`00-inbox` 另有 7 天口径（`INBOX_TTL_DAYS`）。
- 常量正本：`scripts/doctorlib/common.py` 的 `HANDOFF_TTL_DAYS = 14` / `HANDOFF_TTL_WARN_DAYS = 2`。改口径只改这两处，README 与门禁同步。
- 三个月后还有人要看的内容 → 提炼进 `docs/`（ADR / spec）
- handoff 与 docs **并列不合并**（短命纸条 vs 长期正本）

## 6. 命令（框架仓自用，不随项目安装）

框架仓里跑的是 `doctor` 的 `handoff-slots` 项与 `scripts/handoff-board.py`；用户项目没有 `doctor`，
看板脚本用 `kai-handoff` 技能目录下的 `scripts/handoff-board.py`，或按 §2／§3 手写卡片。

## 7. 门禁覆盖（框架仓 doctor 的 `handoff-slots` 项）

八槽齐全 / 两级路径 / 命名与年月一致 / frontmatter **六字段齐全**（缺一判红）/ `slot`·`type` 与落位一致 / 类型词对槽 /
inbox 7 天 / 仓根不散落 / 无机器绝对路径。

**加新类型词须同步改两处**：本文件 §2 与门禁脚本的类型表（框架仓为 `scripts/doctor.py` 的 `HANDOFF_TYPE2SLOT`）。
