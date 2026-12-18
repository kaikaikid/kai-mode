# wizard 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/engineering/wizard`
- 基线 commit: `61703f8f71d668e40369940cc95e0d758d02e67b`
- 基线 hash: `dbefb750eae07d9f8b05ab1084f6acfdda2752df2a6b577c46a505e2bc790164`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| `skills/engineering/wizard` frontmatter 只有 name/description | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游 description 原句保留，正文逐字保留 |
| `skills/engineering/wizard` 含 `agents/openai.yaml` 宿主配置 | 原样收录，与上游一致 |
| `skills/engineering/wizard` 含 `template.sh` 等文件（SKILL.md 引用的组成部分） | 原样收录，与上游一致 |
| `skills/engineering/wizard` 上游正文为 CRLF 换行 | 本仓统一为 LF 换行，正文文字逐字保留（基线 hash 按上游原文计算） |

| `skills/wizard/template.sh` 注释里文件 mode 的四位数字会被裸编号模式误判 | 改为三位写法 `mode 600`，语义不变 |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill wizard --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库口径（2026-12-18）：上游原版已撤，中央库只注册本仓版，由 magpie-sync 按 install:auto 同步；doctor `fork-drift` 核中央库条目来源须为本仓。
