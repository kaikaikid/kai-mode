# docs/design 引用清查名单（#138，2026-12-18）

扫描面：仓内已跟踪文件（不含 boards/、manual/、console/dist/ 生成物与 docs/design/ 同目录互引）。
方法：以文件名 stem 在扫描面全文检索，命中 0 即零引用候选。处置只处理命中 0 的件（标注待清、保留待删除拍板）；有引用的保留在册。

| 文件 | 外部引用数 | 处置 |
|---|---|---|
| `2026-10-27-studio-playbook-design.md` | 0 | 标注待清（保留，删除待拍板） |
| `2026-10-30-v2-execution-kernel.md` | 3 | 保留（在册引用） |
| `2026-11-08-guild-role-layer-conflicts.md` | 4 | 保留（在册引用） |
| `2026-11-13-role-layer-three-homes.md` | 1 | 保留（在册引用） |
| `2026-11-18-channel-contract.md` | 2 | 保留（在册引用） |
| `2026-12-07-role-architecture-v7-redesign.md` | 1 | 保留（在册引用） |
| `2026-12-07-v7-supplement.md` | 1 | 保留（在册引用） |
| `2026-12-07-v8-canon-removal.md` | 1 | 保留（在册引用） |
| `2026-12-07-v8-deadcode-cleanup-handoff.md` | 0 | 标注待清（保留，删除待拍板） |
| `2026-12-07-v8-execution-plan.md` | 1 | 保留（在册引用） |
| `2026-12-07-v8-handoff.md` | 0 | 标注待清（保留；同目录 cleanup 单有内部引用，对外 0 引用） |
| `2026-12-08-adventure-party-terminology-migration.md` | 1 | 保留（在册引用） |
| `2026-12-08-console-idle-wake-integration.md` | 2 | 保留（在册引用） |
| `2026-12-08-shared-terminology-cleanup.md` | 2 | 保留（在册引用） |
| `2026-12-09-trails-routing-ledger.md` | 3 | 保留（在册引用） |
| `2026-12-16-个人仓落地版-轻量重构方案.md` | 3 | 保留（在册引用） |
| `2026-12-16-框架重设计与端到端重构流程.md` | 2 | 保留（在册引用） |
| `2026-12-17-autoloop瘦身迁移与set-auto-loop方案.md` | 2 | 保留（在册引用） |
