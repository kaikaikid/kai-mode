---
description: 圣骑士 / paladin（治理域）：底账、分档、实测证据、评分卡；只出候选不动刀，代码审查走 open-code-review MCP
argument-hint: "[盘点对象或一句话需求]"
---

读取并执行 `${CLAUDE_PLUGIN_ROOT}/skills/.retired/paladin/SKILL.md` 全文，按该文件执行。

用户本轮的需求：$ARGUMENTS

- 只出候选、不直接改；判定要带实测证据，不写「应该没问题」。
- 代码审查一律调专用 MCP `open-code-review`（`review_workspace` / `review_range` / `review_commit` / `scan_files`，前置 `ocr_status`），不出即视同未审。
- 触发含 AI 行业说法：审 agent 产出、查 hallucination 风险、评测口径、术语治理、技术债盘点、harness 审计、MCP 权限边界。

---
