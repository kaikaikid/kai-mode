# triage 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/engineering/triage`
- 基线 commit: `61703f8f71d668e40369940cc95e0d758d02e67b`
- 基线 hash: `797f4371a4cea1b564ecfdc7a603089acf3c023454e47ccb0b3307c62de279f8`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| `skills/engineering/triage` frontmatter 只有 name/description与少量扩展字段 | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游 description 原句与 disable-model-invocation 扩展行原样留尾，正文逐字保留 |
| `skills/engineering/triage` 含 `agents/openai.yaml` 宿主配置 | 原样收录，与上游一致 |
| `skills/engineering/triage` 含 `AGENT-BRIEF.md` 等文件（SKILL.md 引用的组成部分） | 原样收录，与上游一致 |
| `skills/engineering/triage` 含 `OUT-OF-SCOPE.md` 等文件（SKILL.md 引用的组成部分） | 原样收录，与上游一致 |
| `skills/engineering/triage` 上游正文为 CRLF 换行 | 本仓统一为 LF 换行，正文文字逐字保留（基线 hash 按上游原文计算） |

| `skills/triage/OUT-OF-SCOPE.md` 示例文件名带具体主题名会被当真路径 | 改为尖括号主题占位写法，示例语义不变 |

| 本仓适配（#111，2026-12-18） | 标签映射指针改指 set-kai-mode 初始化产物的 tracker doc（#111）；上游流程判据原文不变 |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill triage --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库口径（2026-12-18）：上游原版已撤，中央库只注册本仓版，由 magpie-sync 按 install:auto 同步；doctor `fork-drift` 核中央库条目来源须为本仓。
