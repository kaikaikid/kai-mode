# 看板源登记细则（set-auto-loop 第 5 步）

> 看板只是展示层，数据正本不搬（迁移方案第七节）。本页只记「每个 region 的看板源在哪、从哪读、怎么验」，不复制看板正文。

## 登记口径

| region | 看板源（数据位） | 活数据 | 验生成 |
|---|---|---|---|
| kai-mode | `boards/kai-mode/board.json` + `board.db`（仓内 `.coding` 外的 boards/ 为准，本机实测以仓内存在为准） | board_live（8791）/ console（8892） | `python scripts/doctor.py --json` 的 `board-*` 项读数 |

## 规则

1. 登记以 region 的 `path` 为根逐个核：`board.config.json` 存在才登记该 region 的看板源；不存在就写「无看板源」，不编造。
2. 数据源唯一：展示层只读 board.json/board.db 与活数据端口，不另存第二份快照正本；快照类文件（如历史 artifact 内嵌副本）只算视图。
3. 验生成只读不写：跑生成/校验命令看 rc 与计数，不借验生成之名改看板内容。
4. 看板源变化（新增/下线 region）回本技能第 5 步重登记，不手改散件。
