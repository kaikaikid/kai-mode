# implement 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/engineering/implement`
- 基线 commit: `61703f8f71d668e40369940cc95e0d758d02e67b`
- 基线 hash: `8985000d99a4634448f5c82000ef67e65aee9502355a9b90d0b4bc45207b3edb`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| frontmatter 只有 name/description 与少量扩展字段 | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游一句话 description 与 disable-model-invocation: true 原样保留，正文逐字保留 |
| 含 `agents/openai.yaml` 宿主配置 | 原样收录，与上游一致 |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill implement --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库口径（2026-12-18）：上游原版已撤，中央库只注册本仓版，由 magpie-sync 按 install:auto 同步；doctor `fork-drift` 核中央库条目来源须为本仓。
