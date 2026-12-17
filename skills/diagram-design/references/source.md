# diagram-design 上游记录与差异

## 上游

- repo: `cathrynlavery/diagram-design`
- path: `skills/diagram-design`
- 基线 commit: `1b8ff2d6461326b3631ee0aae9398c64b15185a2`
- 基线 hash: `ab5698979c453304977c6082f354f4396d74b3c1a84625a5acdbc4b8fcb74470`

## 差异表

| 上游 | 本仓 fork | 批准 |
|---|---|---|
| frontmatter 只有 name/description/license/metadata；description 单行约 1318 字符 | 补 status/approved_by/approved/sources/version/updated 八字段；description 改多行 `>` 压缩包长，正文首段保留完整能力清单 | 2026-12-17 团长确认（改过档，手动维护） |
| 首次出图若风格未定制会问默认皮肤 | 仓根 `.diagram-design` 标记 `profile: kai-mode`，profile 文件在 `~/.diagram-design/profiles/kai-mode.md`；语义角色与上游 11 个一致，只覆盖值 | 2026-12-17 团长确认 |
| style-guide 默认 `soft` 用 ink 的 0.55 透明度（对白 4.11:1，不过正文 4.5:1）；dark accent `#f08a59`  | profile 中 light soft 改 `#6E6A5E`（5.40:1）；dark accent 改本仓 `--ochre #BE9344`（对暗 paper 7.01:1），light accent 用工作台 `#96702A`（4.52:1） | 2026-12-17 团长确认 |
| `references/primitive-icons.md` 105,941 字节，超过本仓「技能内其它 md」65,536 字节上限 | 原文不拆、全局上限不放宽；逐文件豁免登记在 `skills/diagram-design/references/budget-exempt.json`（路径＋hash＋理由） | 2026-12-17 团长确认 |
| 77 份 md 中 63 个反引号路径指向上游 repo 根的 verify-*/lint-*/commands/prompts 机器面 | 只收技能目录，不收 repo 根；逐路径豁免登记在 `skills/diagram-design/references/pointer-exempt.json`（路径＋来源文件＋理由），上游对账时可复核 | 2026-12-17 团长确认 |
| 上游 MIT LICENSE 未随技能目录分发 | 保留本仓 `THIRD-PARTY-NOTICES.md` 索引式登记；不搬运、不改写上游文件 | 2026-12-17 团长确认 |
| `scripts/verify-contrast.py` 在上游 repo 根、原走指针豁免，对比度只能手算 | 按团长 2026-12-17 拍板补入库 `skills/diagram-design/scripts/verify-contrast.py`（上游基线 commit `1b8ff2d` 原文，sha256 `8b2905c4…a0e81`），`pointer-exempt.json` 对应条目消项（63→62），并由 doctor 项 `diagram-contrast` 机检本仓 style-guide 与 kai-mode profile 双面取值 | 2026-12-17 团长拍板（缺口二案 A） |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill diagram-design --report-only
```

脚本只读出报告：上游当前 commit 与基线是否相同、差异条目数、建议选项卡；不自动合并。Magpie 同名上游条目按流程撤除（撤前/撤后读数见本 ADR 实测读数节），本仓不再跟中央库同步。
