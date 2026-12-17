# setup-pre-commit 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/misc/setup-pre-commit`
- 基线 commit: `dc4eb4d7e5e8c7a6720fb10d7823984ad11b49bf`
- 基线 hash: `e069e6a23069ebdba946d4dea11e5d663c10640c6b14b55c4585c81b1a256ac9`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| `skills/misc/setup-pre-commit` frontmatter 只有 name/description | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游 description 原句保留，正文逐字保留 |
| `skills/misc/setup-pre-commit` 含 `agents/openai.yaml` 宿主配置 | 原样收录，与上游一致 |
| `skills/misc/setup-pre-commit` 上游正文为 CRLF 换行 | 本仓统一为 LF 换行，正文文字逐字保留（基线 hash 按上游原文计算） |
| `skills/misc/setup-pre-commit` 上游已在 1320975 把本件移除 | 本仓取移除前最后一个 commit 为基线收编；上游后续变化仅作漂移报告 |

| `skills/setup-pre-commit/SKILL.md` frontmatter 无 allowed-tools，其 bash 块声明的命令不在工具面登记 | 补 `allowed-tools: Bash(npx:*) Bash(husky:*) Read Write Edit` 一行（命令面口径），其余 frontmatter 与正文不变 |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill setup-pre-commit --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库同名件（`setup-pre-commit`）：落盘时核 `data/library/skills/setup-pre-commit` 不存在，无需撤库；doctor `fork-drift` 同名并存检查持续覆盖。
