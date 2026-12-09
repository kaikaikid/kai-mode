# 单分支形态：main 唯一，发布以 tag 为准

一句话：**本仓只留 `main` 一条分支，日常提交直接落 `main`；对外可见的版本只由 tag 表达，手工 apply 只在 tag 之后跑；提交后的自动同步见第 4 节末。**
红线仍以 `AGENTS.md` 为准，本文件只讲"单分支下发布怎么走"，不重复那里的条款。

## 1. 形态

| 项 | 形态 | 说明 |
|---|---|---|
| 分支 | 只有 `main` | 特性分支不长期存在，合完即删；不设 `develop`／`release` 长期分支 |
| 开发仓＝装机仓 | 同一个仓 | 本仓既是装机正本也是开发仓，外部仓不再承担开发 |
| 发布判据 | tag `v<X.Y.Z>` | `VERSION` 是运行期读数，tag 是历史事实；两者必须同名同值 |
| 推送目标 | `origin` | 公开仓。`dev` remote 指向已归档目录，属历史遗留，不参与发布 |
| 历史 | 只前进 | 不回退 `main`、不 force push、不改写已发布的 tag |

## 2. 发布：`scripts/release.ps1`

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/release.ps1 -Tag v0.44.0
```

脚本按顺序过九步，四道校验全过才落 tag：

| 步骤 | 动作 | 不满足时 |
|---|---|---|
| 1 | tag 形态 `v<X.Y.Z>` | 中止，提示合规写法 |
| 2 | 仓库根一致、当前分支是 `main` | 中止，提示先切回 `main` |
| 3 | 工作树干净（`git status --porcelain` 为空） | 中止，列出前 10 条改动 |
| 4 | `VERSION` 与 tag 一致（`v0.44.0` ↔ `0.44.0`） | 中止，提示改 `VERSION` 或换 tag |
| 5 | tag 在本地与远端都不存在 | 中止，拒绝重复发布 |
| 6 | `git tag -a <tag> -m "release <tag>"` | 中止 |
| 7 | `git push origin main --follow-tags` | 中止，打印回滚命令 |
| 8 | 核对远端确实有该 tag | 中止，给出补推命令 |
| 9 | 仅 `-Apply` 时：先过守卫，再 `magpie-sync apply` | 中止，tag 保留不回滚 |

三条要点：

- **必须是附注 tag**：脚本用 `-a -m` 生成。`git push --follow-tags` 只推附注 tag，轻量 tag 不会被带走，远端就会缺版本。
- **幂等**：同一 tag 重跑在步骤 5 被拒，不会产生第二个 tag，也不会重复推送。
- **失败不回滚**：任何一步失败都只打印原因与回滚命令（`git tag -d <tag>`、`git push origin :refs/tags/<tag>`），不自动删 tag、不 force push。

## 3. WIP 提交纪律

单分支把"合并时才发现冲突"的成本推平了，代价是 `main` 随时可能被人当发布源取走。四条纪律：

- **提交前体检**：`python scripts/doctor.py` 绿再提交；红着提交等于把红带进所有人下一次拉取。
- **一条提交一件事**：WIP 可以进 `main`，但当天收口；跨天半成品用 draft PR 或本地 stash，不留隔夜的半截改动。
- **提交信息**：`type(scope): 结论先行的一句话`，body 写"为什么"，大改动不写空 body。
- **不提交运行数据**：会话、日志、数据库、验证报告、`handoff/` 日期目录一律不进索引（判据见 `docs/agent-data-layout.md` §7）。

## 4. apply 只在发布后执行：`scripts/pre-apply-check.ps1`

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/pre-apply-check.ps1
python core/skills/set-kai-mode/scripts/magpie-sync.py apply --root <仓库根>
```

顺序固定：**体检绿 → 发布 → 守卫过 → apply**。原因：apply 会把仓内技能写进宿主中央库，若基于未打 tag 的 `HEAD` 执行，宿主侧那份载荷没有任何版本号能追回来。

**例外（团长决定 2026-12-08）**：本仓的提交钩子会在**每次提交后**自动跑一遍下游同步，其中包含写中央库，不论该提交是否已打 tag。
守卫和上面这条「先发布再 apply」的顺序只管手工 apply 与 `release.ps1 -Apply`，不拦钩子同步。
代价要说清：钩子同步写入的可能是还没发布的版本，出问题时按提交号（日志里的 `head=`）回溯，而不是按 tag。
钩子的安装方式、下游清单与失败处理见 `README.md`「提交后自动同步下游」。

守卫三项，只读，全过退出码 0，任一不过退出码 1：

| 检查 | 判据 | 失败含义 |
|---|---|---|
| 工作树干净 | `git status --porcelain` 为空 | apply 的对象不是任何人的提交快照 |
| `HEAD` 已有 tag | `git describe --exact-match --tags HEAD` 成功 | 当前提交还没发布，先跑发布脚本 |
| `VERSION` 与最近 tag 一致 | `v<VERSION>` 等于 `HEAD` 的 tag | 读数与版本号脱钩，宿主侧说不清装的是哪版 |

`release.ps1 -Apply` 会自动先跑这道守卫；单独 apply 时自己跑一次。

## 5. 回滚：worktree 检出旧 tag，不动主线

发现某版装坏了，不靠回退 `main` 修，用 worktree 在旧 tag 上起一个平行目录做定位与验证：

```bash
git worktree add ../kai-mode-at-v0.43.0 v0.43.0
cd ../kai-mode-at-v0.43.0
python scripts/doctor.py
# 定位完回主线，修好再发新 tag
cd -
git worktree remove ../kai-mode-at-v0.43.0
```

- worktree 放仓库**外**的兄弟目录：放仓内会被当成嵌套仓，`.gitignore` 里的 `.worktrees/` 是给执行内核用的，不是给人工回滚用的。
- 撤远端 tag 只在"刚推错且无人消费"时做：`git push origin :refs/tags/v0.44.0`，并在 `CHANGELOG.md` 记一笔；已被宿主取走的版本改推新 tag，不原地改。
- 需要长期并行旧版时，`git worktree add` 的目录别忘删，否则 `git worktree list` 会一直有条死链。

## 6. doctor 第 12 面（`tracked-cache`）的预期口径

`python scripts/doctor.py` 当前输出 52 项，**第 12 项**的 id 是 `tracked-cache`（标题"git 跟踪文件无缓存/运行数据/开发流水"）。

- **预期：绿**。单分支下运行数据全部住在仓外（`KAI_AGENT_DATA_ROOT`）或被忽略，这一面不该有红。
- **红了怎么读**：说明有缓存、日志、`*.db` 或 `handoff/` 日期目录进了索引。处置按 `docs/agent-data-layout.md` §7：先 `git rm --cached <path>` 移出索引，再补忽略规则；**不删盘上的证据**。
- **序号会漂**：检查项增删会让"第 12 面"移位，认 id `tracked-cache`，不认序号。发布前这一面必须是绿；`release.ps1` 只校工作树与版本号，不替你跑体检，doctor 得自己先跑。

## 7. 旧双仓已归档

原开发仓目录已归档为 `<workspaces>/kai-mode-Control/kai-mode.archived-20261130`：只读保存，不再作为开发仓，也不再接收提交。`kai-mode-Control` 只留工作资料，并自成薄仓（独立 `.git`，不带上游历史）。

本仓 `.git/config` 里的 `dev` remote 仍指向那个归档路径，不参与任何推送。要清理时删这一条即可，不影响 `origin`。

## 8. 相关

| 主题 | 去哪看 |
|---|---|
| 红线与入口约束 | `AGENTS.md` |
| 开发数据边界 | `docs/agent-data-layout.md` §7 |
| 打包三层边界 | `docs/package-layout.md` |
| 项目侧双仓问答 | `templates/dual-repo.md` |
