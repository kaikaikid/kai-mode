# 装到新项目：十一问 ＋ 双仓五题

装进一个新项目不是拷文件，是**把项目差异问清楚**。顺序固定，缺一不装。

## 十二问

| # | 问什么 | 默认 | 落到哪 |
|---|---|---|---|
| 1 | 项目名 | 目录名 | `project` |
| 2 | 票源（github / none） | `github` | `issue.platform` |
| 3 | 仓库 slug（owner/name） | 从 `git remote` 猜 | `issue.repo` |
| 4 | 交接目录 | `handoff` | `paths.handoff_dir` |
| 5 | 想法目录 | `ideas` | `paths.ideas_dir` |
| 6 | ADR 目录 | `docs/adr` | `registry.adrs.dir` |
| 7 | 规则目录 | `.ai/rules` | `registry.rules.dir` |
| 8 | 宿主 | **空**（脚本不探测本机宿主；留空＝不写该键，角色层腿一随之跳过） | `host.adapter`（角色层腿一的前置） |
| 9 | 收尾门命令（本项目没有就留空＝null） | 空 | `gates.finish_cmd` |
| 10 | 想法池汇总票号 | 空 | `issue.boom_summary_ticket` |
| 11 | 推送边界 | 工作区留本地；发布／项目仓才推送且由用户推 | `<项目>/.ai/push-policy.md` |
## 双仓库五题（紧随其后）

**回车一律落「待定」**——用户没拍板的不许替选默认值；下表的「推荐」只写在提问提示里，
**不作默认值用**。答案渲染成项目侧的 `<项目>/.ai/dual-repo.md`（已存在则不覆盖）。

| # | 问什么 | 推荐（仅提示） | 落到哪 |
|---|---|---|---|
| Q1 | 双仓还是单仓 | 双仓（纯内部工具可单仓） | `release.topology` |
| Q2 | 发布库公开还是私有 | 私有（私有期） | `release.visibility` |
| Q3 | 开发仓推送权 | 只有用户推 | `release.dev_push` |
| Q4 | 发布库 issue 入口 | 私有期关闭 | `release.issues` |
| Q5 | 发布历史 | 不可变 tag | `release.history` |
| — | 发布库 slug（owner/name，没有就回车） | 无 | `release.repo` |

缺件（如票源选 github 但没 slug）脚本直接拒绝，不生成半成品实例。

## 脚本顺手铺什么

- `handoff/` 八槽 ＋ 规范与模板
- `docs/adr/` ＋ `GLOSSARY.md` 骨架
- `docs/agents/` 项目规范三件：`issue-tracker.md`（票源与 `gh` 命令，仓名取自第 3 问）、
  `triage-labels.md`（五标签映射）、`domain.md`（词表／ADR／规则落点）。三件都是配置实例的派生视图，
  已有不覆盖；要改先改实例再重跑
- 两份边界件：`push-policy` 与 `dual-repo`
- 角色层腿一（**第 8 问宿主拍了板才有**，留空就跳过并点名）：调 `render-roles.py validate`
  校验「核心协议＋角色指令＋Profile」三层，再调 `profiles` 打出 Profile 清单（件数与落点
  只由渲染器 stdout 出，不手抄）。v8 的提示词**现拼不落盘**，没有「装角色件」这一步；
  渲染一律走那条唯一口，`init-project.py` 里不写第二份渲染逻辑（测例逐条钉着）。

**登记完整**：实例、骨架、规范三件都在，才算这个副本登记进酒馆。缺一件按缺件登记，不谎报已装。

**覆盖口径只有一档，别一句「都不覆盖」糊过去**：上面那几类骨架件（handoff／ADR／GLOSSARY／两份边界件）
已存在**不覆盖**。v8 的提示词现拼不落盘，**不再有「角色件被下次安装盖掉」这回事**——改人要改框架仓的角色指令正本。

## 装完的下一步

在目标仓跑一次侍从长自证：不打斜杠命令，直接说「现在到哪了」，应能读到 `fleet status` 并按侍从长回报。
项目仓 `AGENTS.md` 里写「默认人格＝鲨鱼妹，流程＝gold」，别写旧称呼。
角色层另量一把：新会话应能报出它读的是哪个 Profile 与哪份角色指令（`roles/role-instructions/<person_id>.md`），
只复述脾气文字不算过——判据见本技能 `default-entry.md`「角色层激活」的验收三条（本件是通用面唯一家，中央场景也读这一份）。
第 8 问留空的仓，这里应老实报「腿一未装」，不许拿默认人设冒充拍板。
