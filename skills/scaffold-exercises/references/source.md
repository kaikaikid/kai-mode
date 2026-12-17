# scaffold-exercises 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/misc/scaffold-exercises`
- 基线 commit: `61703f8f71d668e40369940cc95e0d758d02e67b`
- 基线 hash: `de28db7a0954db55c11ba1e3cc0fd4c037bf0f5cb8313cb292e319bcce47f424`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| `skills/misc/scaffold-exercises` frontmatter 只有 name/description | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游 description 原句保留，正文逐字保留 |
| `skills/misc/scaffold-exercises` 含 `agents/openai.yaml` 宿主配置 | 原样收录，与上游一致 |
| `skills/misc/scaffold-exercises` 上游正文为 CRLF 换行 | 本仓统一为 LF 换行，正文文字逐字保留（基线 hash 按上游原文计算） |

| `skills/scaffold-exercises/SKILL.md` frontmatter 无 allowed-tools，其 bash 块声明的命令不在工具面登记 | 补 `allowed-tools: Bash(git:*) Bash(mkdir:*) Read Write` 一行（命令面口径），其余 frontmatter 与正文不变 |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill scaffold-exercises --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库同名件（`scaffold-exercises`）：落盘时核中央库有同名件，已走 `magpie.exe library skill rm` 官方流程撤除；doctor `fork-drift` 同名并存检查持续覆盖。
