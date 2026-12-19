# grill-with-docs 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/engineering/grill-with-docs`
- 基线 commit: `447ca70872026d5b79d6073a546dac082117fed7`
- 基线 hash (SKILL.md, sha256): `7DE372C13488F1EE96CC11CD8907B56B6809CC93EEF776EEDDD37DE6B6CBE3FE`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| 正文仅一句「Call the Skill tool twice, for grilling and domain-modeling」，依赖宿主 Skill 工具二次调用 | 改为自包含编排件：内嵌盘问摘要、术语与场景摘要、收口落盘判定三步；仓内仍指判据正本（`skills/principles/SKILL.md` §拷问一次一问、`skills/grilling/SKILL.md`、`skills/domain-modeling/SKILL.md` 与 `docs/governance/domains/documentation/rules/001-adr-three-gates.md`），冲突以正本为准。本仓改动只做「团长 2026-12-18 选定改造版时明说的几处」：手动点名进场、收口命中三门槛直接起草 ADR（上游经 domain-modeling 仅提议）、纯 GPT 无 Skill 工具时可独立执行 |
| `description` 为英文一句，无本仓触发词 | 改为中文触发口径：点名 `grill-with-docs`、`盘问并写 ADR`、`边问边落文档`；保留 `disable-model-invocation: true`，只在用户点名时进场 |
| 无随附文件 | 新增本 `references/source.md`；无脚本、无资源文件 |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill grill-with-docs --report-only
```

脚本只读出报告：上游当前 commit 与基线是否相同、差异条目数、建议选项卡；不自动合并。

中央库无同名上游件（落盘时核：`library.json` 无 `grill-with-docs` 条目），无可撤上游条目；本仓版由 `magpie-sync.py apply` 注册。OpenBot 本地库有一件同名上游原壳 bundle（`local-skills/local-skill-20ed6133-…/1/bundle.zip`，正文与基线一致），查重 `BLOCK` 即为此件；入库以本仓版替换之，不并存两套。
