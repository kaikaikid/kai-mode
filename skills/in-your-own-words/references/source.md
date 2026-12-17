# in-your-own-words 上游记录与差异

## 上游

- repo: `cursor/plugins`
- path: `pstack/skills/in-your-own-words`
- 基线 commit: `21fd23b108e61ccfbc99f48a07a3168dbec8e052`
- 基线 hash: `5b7c7e430de4d165d019033db44cd9e4e5522e35dbb50ed5c04ac46c04711bb0`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| `pstack/skills/in-your-own-words` frontmatter 只有 name/description与少量扩展字段 | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游 description 原句与 disable-model-invocation 扩展行原样留尾，正文逐字保留 |
| `pstack/skills/in-your-own-words` 上游正文为 CRLF 换行 | 本仓统一为 LF 换行，正文文字逐字保留（基线 hash 按上游原文计算） |
| `pstack/skills/in-your-own-words` 本件非 mattpocock 套件 | 来源为 cursor/plugins 的 pstack/skills，repo 字段按实际来源写（fork 裁决 D3） |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill in-your-own-words --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库同名件（`in-your-own-words`）：落盘时核 `data/library/skills/in-your-own-words` 不存在，无需撤库；doctor `fork-drift` 同名并存检查持续覆盖。
