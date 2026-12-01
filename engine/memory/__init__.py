"""记忆层（2026-12-01 起：本体是 Hindsight，旧账本已退役）。

现行形态：
- 服务本体：`engine/memory/hindsight/`（EG2 embedding + Hindsight API + review UI + FTS 层）
- 启动/停止/查状态：`engine/memory/hindsight/start-memory.ps1`（无参启动，`-Status` 只查，`-Stop` 停）
- 路径：`engine/memory/memory.paths`（唯一事实来源），读端 `memory_paths.py`；运行数据全在仓外
- 旧账本引擎（ledger/engine/cli/daemon/mcp/tokens）：`engine/memory/archive/`，只读存档，不再启用

口径见 handoff/2026-12/plan-hindsight-into-kaimode.md；docs/memory-service.md 与
docs/memory-ledger.md 带 Superseded 声明，ADR-0037 已置 retired 状态头。
"""

__all__ = ["memory_paths"]
