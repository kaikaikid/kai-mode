# writing-plans 上游记录与差异

## 上游

- repo: `obra/superpowers`
- path: skills/writing-plans（上游原路径；本仓归档件在 `skills/.retired/writing-plans`）
- 基线 commit: `522986dabe61efd8bee711a6ffe30df679cf6195`
- 基线 hash: `8b9dc99f47da6f61983203fe4dc0f47d4ca7bdb75bfe81964b2ccbf3b32e3b3b`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| 上游 `skills/writing-plans` frontmatter 只有 name/description | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游 description 原句保留，正文逐字保留 |
| manifest 快照把本件归在 mattpocock engineering 档，实测上游无此件 | 实测来源为 obra/superpowers 的 skills/writing-plans，按实际来源登记并取其当前 HEAD 为基线 |

| `skills/.retired/writing-plans/SKILL.md` 示例占位路径会被当真仓内路径 | 改为尖括号占位形态，仍是占位、不是真路径 |

| `skills/.retired/writing-plans/SKILL.md` frontmatter 无 allowed-tools，其 bash 块声明的 git 命令不在工具面登记 | 补 `allowed-tools: Bash(git:*) Read Write Edit` 一行（命令面口径），其余不变 |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill writing-plans --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库口径（2026-12-18）：上游原版已撤，中央库只注册本仓版，由 magpie-sync 按 install:auto 同步；doctor `fork-drift` 核中央库条目来源须为本仓。
