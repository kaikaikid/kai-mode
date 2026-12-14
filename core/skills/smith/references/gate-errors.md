# 门禁错误码与对症修法

`schemaVersion:1` 的 `finalize.json` 里，`diagnostics[].code` 是唯一要盯的字段。
`supportedFixes` 通常已经给出该改哪个 JSON 指针，照着改，不要凭感觉重摆。

## 一、环境级（改候选无用，先改执行面）

| code / 现象 | 根因 | 修法 |
|---|---|---|
| `output/target-changed`，`relation.code = candidate-identity-changed`，subject 里输出在 `%TEMP%\archify-*` | archify 原子发布要对比候选与目标的 stat 身份，NTFS 拿不到稳定 inode | **不要在 Windows 跑 validate／finalize**。全部进 `wsl -u root -e`，候选与产物写 ext4。`archify_flow.py` 已内置 |
| `finalize-receipt-changed-during-inspection` | 收据是 sidecar，同目录已有上一次的收据，两次发布互相看见 | 换独立目录（`--run-id` 默认按时间戳） |
| `mkdir: cannot create directory '/root': Permission denied` | WSL 默认用户是 `kaikaikid`，`HOME` 映射到 Windows 路径，`/root` 不可写 | 用 `wsl -u root -e` 显式抬到 root；`/root/archify` 与 `/root/work` 都在 root 名下 |
| `NO_CHROME` / browser-check 起不来 | WSL 内缺 Chrome | `google-chrome --version` 确认；`ARCHIFY_CHROME_NO_SANDBOX=1` 已在渲染脚本里导出，不要去掉 |
| `wsl` 命令静默挂住，日志 0 字节 | 对 `wsl.exe` 用 `capture_output` 会等不到 EOF（wslhost 继承管道句柄）；WSL 冷启动首调也可能拖到几十秒 | 一律把 stdout 落文件（见 `run_wsl`）；首调先热一次 `echo` |

## 二、几何级（改 `archify_build.py`）

| code / 提示 | 含义 | 修法 |
|---|---|---|
| `has 3 relationships facing its left side, which fits 2 ports` | 某个侧面端口容量不足：每端口约 30px | 把该节点那一侧加长（本例记录层 54 → 84px），或把邻居挪到别的侧面 |
| 路径点出现负数（如 `[-3, 728]`） | 两个端点在同一列（都在 `x=70`），路由只能往画布左侧外扩 | 让两端 x 错开（记录层 70 → 290），路由改走内侧 L 形 |
| `set /meta/viewBox to [1320, 858]` | 画布高度不够，图例压到内容上 | 直接照建议值设，并留 20px 余量（本例设 880） |
| `needs 3 bends: move node ... so they share a row or column with matching centers` | 两端既不同行也不同列，走成斜角三拐 | 对齐中心或拉开成清晰对角。此条**不阻塞门禁**，归入可读性建议 |

## 三、非致命告警

- `以下节点在 pinned revision 中无对应源文件，已不挂 sources: exec_worktree` ——
  该节点是**派生状态**（工作区改动数），本来就没有源文件。属正常，不要为它造一个假源。
  `repositoryReferences.status` 仍为 `verified` 即不影响收据。

## 四、判负口径

`archify_flow.py` 的判定顺序，少一项都不算过：

1. `rc == 0` 且日志出现 `RENDER_DONE`
2. `finalize.json` 的 `status == "pass"` 且 `ok == true`
3. `gates` 四项（`validate` / `deliver` / `check` / `browser-check`）全 `"pass"`
4. 回取的 `structure.html` 的 `sha256` 等于收据 `artifact.sha256`

退出码：0 成功 / 2 环境不满足 / 3 取数失败 / 4 门禁失败 / 5 交付校验失败 / 6 产物漂移。
