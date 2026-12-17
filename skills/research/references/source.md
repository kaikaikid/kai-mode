# research 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/engineering/research`
- 基线 commit: `61703f8f71d668e40369940cc95e0d758d02e67b`
- 基线 hash: `4422d07f1375712f0ecfadc05e6210bad2880f1d36eab32f62760eed344f935a`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| `skills/engineering/research` frontmatter 只有 name/description | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游 description 原句保留，正文逐字保留 |
| `skills/engineering/research` 含 `agents/openai.yaml` 宿主配置 | 原样收录，与上游一致 |
| `skills/engineering/research` 上游正文为 CRLF 换行 | 本仓统一为 LF 换行，正文文字逐字保留（基线 hash 按上游原文计算） |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill research --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库同名件（`research`）：落盘时核 `data/library/skills/research` 不存在，无需撤库；doctor `fork-drift` 同名并存检查持续覆盖。
