# diagnosing-bugs 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/engineering/diagnosing-bugs`
- 基线 commit: `61703f8f71d668e40369940cc95e0d758d02e67b`
- 基线 hash: `aa87b0ac245c6d1b203c4678eb34dc101af02291448780c55c5e58ccc1619bd7`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| `skills/engineering/diagnosing-bugs` frontmatter 只有 name/description | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游 description 原句保留，正文逐字保留 |
| `skills/engineering/diagnosing-bugs` 含 `agents/openai.yaml` 宿主配置 | 原样收录，与上游一致 |
| `skills/engineering/diagnosing-bugs` 含 `scripts\hitl-loop.template.sh` 等文件（SKILL.md 引用的组成部分） | 原样收录，与上游一致 |
| `skills/engineering/diagnosing-bugs` 上游正文为 CRLF 换行 | 本仓统一为 LF 换行，正文文字逐字保留（基线 hash 按上游原文计算） |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill diagnosing-bugs --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库同名件（`diagnosing-bugs`）：落盘时核 `data/library/skills/diagnosing-bugs` 不存在，无需撤库；doctor `fork-drift` 同名并存检查持续覆盖。
