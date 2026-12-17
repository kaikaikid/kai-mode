# writing-fragments 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/in-progress/writing-fragments`
- 基线 commit: `61703f8f71d668e40369940cc95e0d758d02e67b`
- 基线 hash: `3be6ffe9386ddd6de8b320c331295953995792fd65d0972aa2a28524ead73e90`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| `skills/in-progress/writing-fragments` frontmatter 只有 name/description与少量扩展字段 | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游 description 原句与 disable-model-invocation 扩展行原样留尾，正文逐字保留 |
| `skills/in-progress/writing-fragments` 含 `agents/openai.yaml` 宿主配置 | 原样收录，与上游一致 |
| `skills/in-progress/writing-fragments` 上游正文为 CRLF 换行 | 本仓统一为 LF 换行，正文文字逐字保留（基线 hash 按上游原文计算） |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill writing-fragments --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库同名件（`writing-fragments`）：落盘时核中央库有同名件，已走 `magpie.exe library skill rm` 官方流程撤除；doctor `fork-drift` 同名并存检查持续覆盖。
