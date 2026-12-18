# ask-matt 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/engineering/ask-matt`
- 基线 commit: `61703f8f71d668e40369940cc95e0d758d02e67b`
- 基线 hash: `e2256c5fe1e7a0e674eb7eb3fb5e0c70462d09cfd6ceb3dbe0afcaecc1cdbfbe`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| frontmatter 只有 name/description 与少量扩展字段 | 补 status/approved_by/approved/sources/version/updated 六字段并按本仓八字段顺序排列；上游 description 原句与 disable-model-invocation: true 扩展行原样留尾、正文逐字保留 |
| 根目录另有 PHASE-BOUNDARIES.md（SKILL.md 正文引用它） | 收录并仅改一处：一处宿主专名举例改为泛称（one harness → another），因本仓正本禁宿主专名；其余原样，它不是独立技能，仅是本件的组成部分 |
| 含 `agents/openai.yaml` 宿主配置 | 原样收录，与上游一致 |

| 本仓适配（#111，2026-12-18） | 前置条件由上游 setup 改指本仓 set-kai-mode 初始化（#111）；上游流程判据原文不变 |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill ask-matt --report-only
```

脚本只读出漂移报告：上游当前 commit 与基线是否相同、差异条目数；不自动合并。中央库口径（2026-12-18）：上游原版已撤，中央库只注册本仓版，由 magpie-sync 按 install:auto 同步；doctor `fork-drift` 核中央库条目来源须为本仓。
