# improve-codebase-architecture 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/engineering/improve-codebase-architecture`
- 基线 commit: `61703f8f71d668e40369940cc95e0d758d02e67b`
- 基线 hash: `26d0c1f9e2c932b2cadbce3ac51a9a70f0846327c766034326740af636843ffa`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| `skills/engineering/improve-codebase-architecture` frontmatter 只有 name/description与少量扩展字段 | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游 description 原句与 disable-model-invocation 扩展行原样留尾，正文逐字保留 |
| `skills/engineering/improve-codebase-architecture` 含 `agents/openai.yaml` 宿主配置 | 原样收录，与上游一致 |
| `skills/engineering/improve-codebase-architecture` 含 `HTML-REPORT.md` 等文件（SKILL.md 引用的组成部分） | 原样收录，与上游一致 |
| `skills/engineering/improve-codebase-architecture` 上游正文为 CRLF 换行 | 本仓统一为 LF 换行，正文文字逐字保留（基线 hash 按上游原文计算） |

| `skills/improve-codebase-architecture/SKILL.md` 示例文案里的示例编号是编号示例 | 改为泛称 `an existing ADR`，示例语义不变 |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill improve-codebase-architecture --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库同名件（`improve-codebase-architecture`）：落盘时核 `data/library/skills/improve-codebase-architecture` 不存在，无需撤库；doctor `fork-drift` 同名并存检查持续覆盖。
