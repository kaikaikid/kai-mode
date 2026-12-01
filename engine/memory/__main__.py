"""`python -m engine.memory` — 旧账本入口已退役（2026-12-01）。

记忆服务改用 Hindsight，入口是 `engine/memory/hindsight/start-memory.ps1`。
旧引擎代码只读存档在 `engine/memory/archive/`，不再提供命令行。
"""
import sys

_MESSAGE = (
    "旧记忆账本（8788 kai-memory）已于 2026-12-01 退役，本入口不再可用。\n"
    "记忆服务改用 Hindsight：engine/memory/hindsight/start-memory.ps1\n"
    "  start-memory.ps1            启动（EG2 8890 + API 8888 + UI 8889）\n"
    "  start-memory.ps1 -Status    查端口与 /health\n"
    "  start-memory.ps1 -Stop      停止三项服务\n"
    "旧引擎代码存档：engine/memory/archive/（只读，不提供命令行）\n"
    "迁移单：handoff/2026-12/plan-hindsight-into-kaimode.md\n"
)

print(_MESSAGE, file=sys.stderr)
raise SystemExit(2)
