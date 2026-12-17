# chief-of-staff 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/in-progress/chief-of-staff`
- 基线 commit: `295a2de07ad67c3a37665d2784377a030dcffac4`
- 基线 hash: `740d62356a4176ec7729493730538edc93bcac981231cdb07b95cd01dc6f3e01`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| `skills/in-progress/chief-of-staff` frontmatter 只有 name/description与少量扩展字段 | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游 description 原句与 disable-model-invocation 扩展行原样留尾，正文逐字保留 |
| `skills/in-progress/chief-of-staff` 含 `agents/openai.yaml` 宿主配置 | 原样收录，与上游一致 |
| `skills/in-progress/chief-of-staff` 上游正文为 CRLF 换行 | 本仓统一为 LF 换行，正文文字逐字保留（基线 hash 按上游原文计算） |
| `skills/in-progress/chief-of-staff` 上游已在 4cf254e 把本件改名为 `ea`（2026-12 本仓基线之后） | 本仓保留原名 `chief-of-staff`，取改名前最后一个 commit 为基线；上游改名仅作漂移报告，不自动改名 |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill chief-of-staff --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库同名件（`chief-of-staff`）：落盘时核 `data/library/skills/chief-of-staff` 不存在，无需撤库；doctor `fork-drift` 同名并存检查持续覆盖。
