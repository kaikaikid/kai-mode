---
seq: 7
name: review
display: 审查
default: false
call: gold + skills/gold/playbooks/audit.md
when: 要出判词、要审 diff／提交／产物、要核对报告与出处时
prefer: [open-code-review, final-review, security-review-desk]
task: 只读审，给 accept｜return｜defer 判词 ＋ 证据定位；不改被审对象
after: 判词交侍从长；return 项回 work 场景返工
absorbs: scholar（文档、报告、知识整理与对外表达）
---

# review —— 审查场景

`scholar` 的文档与证据整理职责并入本场景，用于核对报告是否自洽、出处是否落地。

- 代码审查一律调专用 MCP `open-code-review`：`ocr_status` 探活，`review_workspace`／
  `review_range`／`review_commit` 出判词，`scan_files` 查面。不出即视同未审。
- 判词独立于产出者：施工的人不进本场景。
