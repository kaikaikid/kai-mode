---
id: ui-tokens-001
kind: rule
title: 令牌唯一源 ui/tokens.css
level: L1
domain: design-ui
type: invariant
class: invariant
status: active
version: 1.0.0
owner: kai-mode
scope: global
verification: doctor board-tokens-sync + scripts/sync_board_tokens.py --check
---

# 令牌唯一源

- 唯一源：`ui/tokens.css`。页面只引用变量（`var(--*)`），不自建色值、不写裸 `#hex`/`rgba(`。
- 看板派生副本 `apps/skills/board/boarddata/assets/tokens.css` 由 `scripts/sync_board_tokens.py` 生成，doctor 与测试钉住零漂移。
- 改令牌改一处，副本靠脚本同步；手改副本视为违规。
