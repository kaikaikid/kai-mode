# git-guardrails-claude-code 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/misc/git-guardrails-claude-code`
- 基线 commit: `61703f8f71d668e40369940cc95e0d758d02e67b`
- 基线 hash: `12d335b84bcf984b213b527014262233f27ffa1eb807db466832ff711b96f41f`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| `skills/misc/git-guardrails-claude-code` frontmatter 只有 name/description | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游 description 原句保留，正文逐字保留 |
| `skills/misc/git-guardrails-claude-code` 含 `agents/openai.yaml` 宿主配置 | 原样收录，与上游一致 |
| `skills/misc/git-guardrails-claude-code` 含 `scripts\block-dangerous-git.sh` 等文件（SKILL.md 引用的组成部分） | 原样收录，与上游一致 |
| `skills/misc/git-guardrails-claude-code` 上游正文为 CRLF 换行 | 本仓统一为 LF 换行，正文文字逐字保留（基线 hash 按上游原文计算） |

| `skills/git-guardrails-claude-code/SKILL.md` 全件主题即该宿主的钩子，路径与专名无法泛称化 | 含宿主 token 的行逐行加 `canon:allow-host` 标记（现行门禁认可的逐行豁免机制），正文其余逐字保留 |
| `skills/git-guardrails-claude-code/SKILL.md` 项目内钩子脚本的相对路径写法 | 改为带 `<project-root>` 前缀的占位写法（目标仓相对路径，不是本仓路径） |
| `skills/git-guardrails-claude-code/SKILL.md` frontmatter 无 allowed-tools，其 bash 块声明的命令不在工具面登记 | 补 `allowed-tools: Bash(git:*) Bash(echo:*) Read Write Edit` 一行（命令面口径），其余 frontmatter 与正文不变 |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill git-guardrails-claude-code --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库同名件（`git-guardrails-claude-code`）：落盘时核中央库有同名件，已走 `magpie.exe library skill rm` 官方流程撤除；doctor `fork-drift` 同名并存检查持续覆盖。
