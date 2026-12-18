# code-review 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/engineering/code-review`
- 基线 commit: `61703f8f71d668e40369940cc95e0d758d02e67b`
- 基线 hash: `a3f74e069e9f8fc81fd11471dd16f4002f81bd7abb84c4879a4461b5f17bba81`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| frontmatter 只有 name/description 与少量扩展字段 | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游那句很长的双轴 description 原样保留不改写，正文逐字保留（本件上游无扩展字段行） |
| 含 `agents/openai.yaml` 宿主配置 | 原样收录，与上游一致 |

| 本仓适配（#111，2026-12-18） | 票务指针改指 set-kai-mode 初始化产物；双轴并行子代理映射到 cast-route 借兵/主会话隔离两趟口径（#111）；上游流程判据原文不变 |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill code-review --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库口径（2026-12-18）：上游原版已撤，中央库只注册本仓版，由 magpie-sync 按 install:auto 同步；doctor `fork-drift` 核中央库条目来源须为本仓。
