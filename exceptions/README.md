# 例外登记（G1）

> 路径：`exceptions/<项目>/<规则ID>.md`。每条例外必须有批准人与到期日，到期即红。

## 文件格式

```markdown
---
rule: ui-tokens-001
project: kai-mode
approved_by: human:kaikaikid
approved: 2026-12-17
expires: 2027-01-31
---

# 例外说明

为什么需要例外、影响范围、到期后的处理。
```

## 判据

- 文件名与路径：`exceptions/<项目>/<规则ID>.md`，项目与规则 ID 必须与 frontmatter 一致。
- 必填：`rule`、`project`、`approved_by`（`human:<名>`）、`approved`（YYYY-MM-DD）、`expires`（YYYY-MM-DD）。
- 到期（`expires` 早于今天）即红，由 doctor `governance-assets` 项检查；无生效例外时本目录只留本说明。
