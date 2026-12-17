# setup-matt-pocock-skills 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/engineering/setup-matt-pocock-skills`
- 基线 commit: `61703f8f71d668e40369940cc95e0d758d02e67b`
- 基线 hash: `50041ff7029c7deafe3b8edc72d6473653085a405db0b90a19bb3624d60dcc23`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| `skills/engineering/setup-matt-pocock-skills` frontmatter 只有 name/description与少量扩展字段 | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游 description 原句与 disable-model-invocation 扩展行原样留尾，正文逐字保留 |
| `skills/engineering/setup-matt-pocock-skills` 含 `agents/openai.yaml` 宿主配置 | 原样收录，与上游一致 |
| `skills/engineering/setup-matt-pocock-skills` 含 `domain.md` 等文件（SKILL.md 引用的组成部分） | 原样收录，与上游一致 |
| `skills/engineering/setup-matt-pocock-skills` 含 `issue-tracker-github.md` 等文件（SKILL.md 引用的组成部分） | 原样收录，与上游一致 |
| `skills/engineering/setup-matt-pocock-skills` 含 `issue-tracker-gitlab.md` 等文件（SKILL.md 引用的组成部分） | 原样收录，与上游一致 |
| `skills/engineering/setup-matt-pocock-skills` 含 `issue-tracker-local.md` 等文件（SKILL.md 引用的组成部分） | 原样收录，与上游一致 |
| `skills/engineering/setup-matt-pocock-skills` 含 `triage-labels.md` 等文件（SKILL.md 引用的组成部分） | 原样收录，与上游一致 |
| `skills/engineering/setup-matt-pocock-skills` 上游正文为 CRLF 换行 | 本仓统一为 LF 换行，正文文字逐字保留（基线 hash 按上游原文计算） |

| `skills/setup-matt-pocock-skills/domain.md` 示例目录树与示例文案里的示例编号是编号示例 | 改为 `NNNN-` 与泛称 `an existing ADR`（安装面零开发史口径），示例语义不变 |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill setup-matt-pocock-skills --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库同名件（`setup-matt-pocock-skills`）：落盘时核 `data/library/skills/setup-matt-pocock-skills` 不存在，无需撤库；doctor `fork-drift` 同名并存检查持续覆盖。
