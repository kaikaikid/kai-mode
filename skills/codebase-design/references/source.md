# codebase-design 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/engineering/codebase-design`
- 基线 commit: `61703f8f71d668e40369940cc95e0d758d02e67b`
- 基线 hash: `362b0bec828219d9f4b08ca7c466164e67253bdd817359258e60d2e9c5692a8f`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| `skills/engineering/codebase-design` frontmatter 只有 name/description | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游 description 原句保留，正文逐字保留 |
| `skills/engineering/codebase-design` 含 `agents/openai.yaml` 宿主配置 | 原样收录，与上游一致 |
| `skills/engineering/codebase-design` 含 `DEEPENING.md` 等文件（SKILL.md 引用的组成部分） | 原样收录，与上游一致 |
| `skills/engineering/codebase-design` 含 `DESIGN-IT-TWICE.md` 等文件（SKILL.md 引用的组成部分） | 原样收录，与上游一致 |
| `skills/engineering/codebase-design` 上游正文为 CRLF 换行 | 本仓统一为 LF 换行，正文文字逐字保留（基线 hash 按上游原文计算） |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill codebase-design --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库同名件（`codebase-design`）：落盘时核 `data/library/skills/codebase-design` 不存在，无需撤库；doctor `fork-drift` 同名并存检查持续覆盖。
