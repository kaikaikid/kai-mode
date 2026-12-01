# engine/memory/archive — 旧记忆账本只读存档

2026-12-01 起，kai-mode 的记忆本体改为 Hindsight（`engine/memory/hindsight/`）。
本目录是旧账本引擎（ADR-0037 时代）的**只读存档**，不再被任何代码 import，也不再启动。

## 这里为什么还留着

- 历史可追溯：旧账本 `ledger.db` 的 schema、写入规则与失败教训还在，供复盘与迁移核对。
- 审计对齐：`handoff/` 里 2026-11 之前的记忆相关单据引用了这些文件名。
- 回滚参考：万一 Hindsight 侧要回看旧实现，不用去翻 stash 或回收站。

## 不要做的事

- 不要 `import engine.memory.archive.*`——仓内无调用方，新代码一律走 Hindsight。
- 不要在 archive 里改逻辑再"临时启用"，那是第二套记忆系统；要改就改 `hindsight/`。
- 不要把运行数据（账本、索引、pg0）放回本目录；见 `engine/memory/memory.paths`。

## 内容

| 文件 | 原职责 |
|---|---|
| `ledger.py` | SQLite WAL 追加式账本；`memory_events` 是真相，`memory_current` 是派生视图 |
| `engine.py` | 检索/索引适配器；FTS5 默认，Qdrant/OpenViking 是接口桩（调用即 NotImplementedError） |
| `cli.py` | `kai memory ...` 命令面（含 KAI_MEMORY_DB 与账本默认路径） |
| `daemon.py` | 8788 回环服务与每 agent token |
| `mcp.py` | stdio MCP 适配器 |
| `tokens.py` | 每 agent token 签发与校验 |
| `_entry.py` | 账本条目的构造与校验 |
| `test_memory_daemon.py` / `test_memory_ledger.py` | 原 `scripts/tests/` 下对应测试，随实现一并存档 |

## 现行口径

- 服务：`engine/memory/hindsight/start-memory.ps1`
- 路径：`engine/memory/memory.paths`
- 迁移单：OpenBot agent 交接目录下的 plan-hindsight-into-kaimode.md（2026-12，仓外交接件，不随仓分发）
