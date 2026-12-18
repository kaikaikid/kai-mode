# 60-board — 跨 agent 看板

> 跨 agent 框架（任何宿主：有 shell 就能读写）传活。纯 markdown + frontmatter，无平台依赖。
> **结构化、AI 读写、人不读。**
> **状态正本分两档**：挂了 GitHub 的仓（`issue.platform=github`），票状态正本是 GitHub Issue，本地卡片是一一对应的镜像；没挂 GitHub 的仓（`issue.platform=none`）按 ADR-0052 只用本地看板，卡片 id 就是正本。同步契约见 §8。

## 1. 目录 = 状态流转

```
open/  →  claimed/  →  done/  →  archive/YYYY-MM/
                                  + archive/<YYYY-MM>.md（月度生命周期索引，脚本生成）
```

## 2. 卡片 = frontmatter 全字段（正文可选，≤3 行）

| 字段 | 说明 |
|---|---|
| `id` | `YYYYMMDD-NN`，脚本生成，全局唯一——**无票任务靠它追踪** |
| `slot` | 恒为 `60-board` |
| `type` | `task` / `hotfix` / `dispatch` / `claim` / `blocked` |
| `ticket` | 票号（`#12`）。挂了 GitHub 的仓必须是真实票号（`new` 自动开票并回写；已有 issue 用 `--ticket "#N"` 建镜像卡）；未挂 GitHub 的仓写 `-`，靠 `id` 追踪 |
| `title` | 一句话 |
| `state` | `open` / `claimed` / `done` |
| `role` | 负责角色：八个 role_id 之一（`coordinator`／`researcher`／`architect`／`engineer`／`designer`／`writer`／`archivist`／`reviewer`） |
| `persona` | 角色模板 id：这次按哪份模板跑（如 `engineer`／`reviewer`） |
| `created_at` `claimed_by` `claimed_at` `closed_at` `outcome` | 生命周期时间戳，脚本写 |

## 3. 命令（全部走脚本，别手搬文件）

脚本随 `handoff` 技能安装：`python <本技能目录>/scripts/handoff-board.py …`
（框架仓内可走兼容入口 `python scripts/handoff-board.py`）。没有脚本时按 §2 的格式手写卡片。

```bash
# 有票（已有 issue，建镜像卡）
python <本技能目录>/scripts/handoff-board.py new --title "修文档引用断链" --ticket "#12" --role engineer --persona engineer
# 无票热修（仅未挂 GitHub 的仓；GitHub 仓由脚本自动开票）
python <本技能目录>/scripts/handoff-board.py new --title "热修门禁假红" --type hotfix

python <本技能目录>/scripts/handoff-board.py list                 # 结构化列出
python <本技能目录>/scripts/handoff-board.py show 20261024-01     # 单张全字段
python <本技能目录>/scripts/handoff-board.py claim 20261024-01 --by engineer
python <本技能目录>/scripts/handoff-board.py close  20261024-01 --outcome "断链已修"
python <本技能目录>/scripts/handoff-board.py reconcile            # 只读对账 GitHub 与本地卡
python <本技能目录>/scripts/handoff-board.py archive              # 归月 + 生成月度索引
```

- **GitHub 仓**：`new` 不带 `--ticket` 会自动 `gh issue create --repo <repo>` 并把 `#N` 写进卡片；`claim` 同步 `--add-assignee @me`；`close` 同步评论并关 issue。任一步 `gh` 失败命令非零退出，本地卡片不新建/不移动。
- **未挂 GitHub（`issue.platform=none`）**：不调 `gh`，`new`/`claim`/`close` 只动本地卡片。

## 4. 规则

- **认领＝移动文件**（原子动作，天然防两个 agent 抢同一张活）
- 只有 `open/` 能认领，只有 `claimed/` 能完成
- 卡住 >24h → 退回 `open/`，卡点写正文，**别删别人的认领记录**

## 5. 默认入口 / 角色模板 / 角色实例

**默认入口**＝侍从长（鲨鱼妹）：唯一对话面，不派活给自己，也不进卡片上的 `role`。
**角色模板**＝稳定的身份、职责、专业方法与输出契约（版本化正本，住 `roles/canon/`）；
**角色实例**＝按某份模板起的一次任务会话，同模板可多实例、各自上下文隔离。

`role` 记「这张活归哪个角色」，`persona` 记「按哪份模板跑」——**两个字段，一套 role_id 取值域，不是两套目录**。

## 6. 归档与生命周期

`done/` 的件按 `closed_at` 月份落 `archive/YYYY-MM/`；**卡片本身就是完整生命周期记录**
（创建 / 认领 / 完成 / 结果全在 frontmatter），归档不另建文件。
月度索引 `archive/<YYYY-MM>.md` 由 `handoff-board.py archive` 自动生成，**人不写**。

## 7. 展示形态（人看的那个）

卡片是给 AI 的，人看要另一层。**本目录不许加 HTML**，展示走看板技能：

| 层 | 落点 | 谁读 | 写法 |
|---|---|---|---|
| 数据层（本文） | `handoff/60-board/**` | AI / 脚本 | 卡片，脚本写 |
| 展示层 | 板库 `<output.root>/<板名>/` | 人读 `index.html`；AI 只读 `board.json` | 渲染脚本生成 |

- 展示层技能：`board`（按宿主技能目录解析；造板 / 刷新 / 归档用同目录的 `scripts/`）。
- **关联靠触发层，不靠共享文件**：git 钩子（`post-commit` / `post-merge`）只打脏标记，刷新由「有脏才刷」执行 ——
  装配命令见该技能说明（`scripts/install_hook.py --repo-root <仓根> --apply`）。零 token、跨 agent。
- **展示层单向**：只读各源、只写板目录，不写回卡片或 issue；卡片与 issue 的正本/镜像关系见 §8（`board` 只做镜子）。

## 8. GitHub 同步契约（2026-12-18 团长补充规范）

**判定**：项目配置实例 `.ai/kai-mode.project.json` 的 `issue.platform=github` 且 `issue.repo` 有值 → 启用同步；`issue.platform=none` → 只用本地看板管理。框架仓自身没有 `.ai` 实例，取 `boards/*/board.config.json` 的 `repo`。

**操作映射（全部由 `handoff-board.py` 执行，agent 不手抄）**：

| 动作 | GitHub（正本） | 本地卡（镜像） |
|---|---|---|
| 开票 | `new` 自动 `gh issue create --repo <repo> --title <title> --body ...`；已有 issue 用 `new --ticket "#N"` 建镜像 | `open/` 卡片写 `ticket: "#N"` |
| 认领/更新 | `claim` → `gh issue edit <N> --repo <repo> --add-assignee @me` | `open/ → claimed/`，写 `claimed_by` / `claimed_at` |
| 关票 | `close --outcome` → `gh issue comment` 写 outcome，再 `gh issue close` | `claimed/ → done/`，写 `closed_at` / `outcome` |

- **失败即停**：任一步 `gh` 非零退出，命令返回非零且不新建/不移动本地卡片，不出现「一边有一边无」的假同步。
- **只读对账**：`handoff-board.py reconcile [--limit N]` 列出「issue 有卡无」「卡有 issue 无」「状态不一致」，另列未开票的本地卡；不改文件、不自动建卡。暂不接 doctor：历史遗留（旧 closed issue 无卡、旧 `ticket: -` 卡）未清前接门会持续红。
- **无 GitHub**：不调用 `gh`，不要求 `ticket`，本地看板即全部。
