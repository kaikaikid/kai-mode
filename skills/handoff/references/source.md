# 源技能指针 —— mattpocock/skills 的 `handoff`

> 本件**只放指针**。详细摘要与对账步骤住 **`docs/skill-sources/handoff-mattpocock.md`**
> （素材库正本，见 `docs/skill-sources/README.md`）——一个语义一个家，不养第二份。
> 源件全文不复制进本仓、不登记 registry、不进中央库。**入库的只有特化版本件所在的技能。**

## 指针

| 项 | 值 |
|---|---|
| 上游 | mattpocock/skills（社区技能集，workbuddy 已装） |
| 仓库 | https://github.com/mattpocock/skills |
| 路径 | 上游 productivity 目录下的 handoff 正文（仅作溯源，不在本仓解析路径） |
| 基线 commit | `1fffdf0c54d934d4cde43044cdf7477ec5284dfd`（上游快照取数基线；上游路径当前 head `4536c43243015826ff5a107fa6379f3f2419ae6c`，已新增日期/状态复核提示） |
| 基线 hash | `e8c69f8522660ae11f125d9a92c4ad9dbd6140bf096852c2f50357efd22c1a27`（原中央库 `kai-handoff` 快照 sha256；本仓 fork 已改动，不能与当前正文逐字比对） |
| 本机用户级 | `~/.workbuddy/skills/handoff/SKILL.md` |
| 中央库 | `<magpie>/data/library/skills/handoff/SKILL.md` |
| 素材库摘要 | `docs/skill-sources/handoff-mattpocock.md` |
| 结构化索引 | `docs/skill-sources/sources.json`（`id: handoff-mattpocock`） |
| 本仓特化版 | `skills/handoff/SKILL.md` |

## 三处差异（相对源件）

| 源件 | 本仓（2026-12-17 改名 handoff 后） |
|---|---|
| 存 OS 临时目录 | 存 `handoff/<槽>/<YYYY-MM>/` |
| 格式自由 | 强制 frontmatter |
| 维护侧门禁 | 框架仓门禁的 `handoff-slots` 项校验 |

上游记录：源件是 `mattpocock/skills` 的 `handoff`（社区技能集）。源件把交接件存 OS 临时目录；本仓特化后改为存**任务所在仓库的 `handoff/`**，不在框架仓另存第二份，便于随项目 git 追踪、跨机可读。本件 2026-12-17 由 `kai-handoff` 改名为自有件 `handoff`，`source` 指向 `kaikaikid/kai-mode` 的 `skills/handoff`，中央库同步按此口径登记。

继承项（其余约定照源件）：`suggested skills` 段、不复制其他产物的正文（只给路径或 URL）、脱敏（密钥／用户名／内部 URL 不进文档）、按项目参数定制槽位与命名。

边界：框架仓 `doctor` 的 `handoff-slots` 只管框架仓自身交接件；项目仓走各自 `gates.*`，不把框架槽位硬铺到没有槽位表的仓。

## 对账

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill handoff --report-only
```

对账办法：`python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill handoff --report-only` 只读出差异报告，不自动合并；上游变了按报告给出的四选一选项卡决定是否并入，选并入才改正文、升 `version`、更新本页基线并重跑门禁。中央库本仓件由 set-kai-mode 插件的 magpie-sync 装机回执维护，不用手改 `library.json`。
