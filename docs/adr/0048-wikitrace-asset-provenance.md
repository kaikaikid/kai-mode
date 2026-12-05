---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_896fa6b9ee4511f1961f525400f8a581
    ReservedCode1: UWPEDBhhzfufO00uHezQN87uYs6Wl3V1J5LqizsqLiZNhGQ+piWbeQXMRMywgL+nZBOiDH617UNr3yjrsmSTjbnmmDZxl1OA1cpcjjgqO6hehESsTwNtN0FTvoiDuNfGMSjffx/2XMCev5gjqV/ganvCx8v+tuBKrGafqoGcoyn0eL9dfn5uX64LXqw=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_896fa6b9ee4511f1961f525400f8a581
    ReservedCode2: UWPEDBhhzfufO00uHezQN87uYs6Wl3V1J5LqizsqLiZNhGQ+piWbeQXMRMywgL+nZBOiDH617UNr3yjrsmSTjbnmmDZxl1OA1cpcjjgqO6hehESsTwNtN0FTvoiDuNfGMSjffx/2XMCev5gjqV/ganvCx8v+tuBKrGafqoGcoyn0eL9dfn5uX64LXqw=
---

## Status

**accepted** —— 2026-12-05 补登本段；实现已落 `engine/memory/hindsight/adapt/adapters/wikitrace.py`（294 行，按适配层插件约定 `register(registry)` 自动发现，两个工具名 `memory_wikitrace_link` / `memory_wikitrace_trace` 已定）。

- 本条决策要点、备选否决与后果三节保留不改，本段只补记状态。
- 落地核对（2026-12-05）：`TOOL_LINK` / `TOOL_TRACE` 与 D3 定的工具名一致；`PERSON_BANK_PREFIX = "assistant:"` 落在写入路径上，对应 D4 硬拒绝；`WIKITRACE_DB` 可覆盖默认库路径，对应 D1 与测试位。

## 核心目标
给"资源"（图稿、素材、外部链接）一个独立的溯源索引：一条资源能回答它出自哪个项目、依据哪几条记忆。不改 Hindsight 本体、不动原生工具、不写入任何人物仓库。

## 背景与痛点
- 全仓 grep `wikitrace|WikiTrace` 仅 1 处命中（`engine/memory/hindsight/fts/fts_acceptance.py:72` 的查询用例字符串），无任何实现；`engine/memory/` 下只有 `archive/` 与 `hindsight/`。
- Hindsight 的 memory unit 只记文字事实。资源出处（这张图来自哪份需求、哪次设计评审）无处安放。
- 塞进人物仓库会违 `roles/memory-bank-policy.md` 的项目事实红线：人物仓库只收"关于这个人"的事，不收文件级出处。
- 素材跨项目复用前无法查"它原本属于谁"，复用即污染。

## 决策要点
1. **独立 sqlite 索引，不碰 Hindsight 数据库**：默认落 `%APPDATA%\OpenBot\hindsight-wikitrace\wikitrace.sqlite3`（与 FTS 索引同父目录，沿用既有位置约定），`WIKITRACE_DB` 可覆盖（测试用）。表 `trace` 十二列：`trace_id / asset_key / asset_kind / bank_id / project_id / memory_ids / evidence / title / note / tags / created_at / updated_at`，索引 `asset_key`、`bank_id`、`project_id`。
2. **按适配层插件约定落地，不改 `server.py`**：新增 `adapt/adapters/wikitrace.py`，实现 `register(registry)`，由 `adapters/__init__.py` 的 pkgutil 自动发现，与 `fts.py` 同构。
3. **工具名即外部契约**：`memory_wikitrace_link`（写）、`memory_wikitrace_trace`（读）。一经发布不得改名。
4. **人物仓库硬拒绝**：`bank_id` 以 `assistant:` 开头直接 `isError` 返回，并提示改用项目库/公会库。判据写在写入路径上，不靠调用方自觉。
5. **路径类资源键规范化**：`asset_kind=file` 一律 `normcase(abspath(...))`，相对路径与不同大小写视为同一资源；`url`/`other` 原样去空白。
6. **同资源同 bank 幂等**：重复登记更新原条目（`trace_id` 不变、`action=updated`），且**只更新传入字段**，未传的 `tags/evidence/title/note/project_id` 保留原值——否则二次补记会把标签与证据抹掉。
7. **读路径拒绝全表扫**：`trace` 至少给 `asset` 或 `memory_id` 之一，否则 `isError`。
8. **`memory_id` 反查用 JSON 数组元素匹配**：`LIKE '%"<id>"%'`，避免 `mu-01` 命中 `mu-010`。

## 备选否决
- A. 存进 Hindsight memory unit 的 metadata：需改原生 schema，且与"记忆本体不进仓"的既有边界冲突。
- B. 存进 `roles/memory-bindings.json`：那是正本绑定文件，不是运行期数据。
- C. 复用 FTS 索引表：FTS 是记忆文本索引、按 bank 全量重建，塞资源会随重建丢失。
- D. 走 HTTP 调原生 `retain`：多一跳、多一份失败面，且拿不到文件级字段。

## 后果
- 旧入口 `fts/fts_mcp_server.py` 是 shim，`import server.main` 后同样自动发现新插件——**magpie 库条目与客户端既有配置无需改动**，下次 stdio 启动即带出三个工具。
- 溯源只在本地 sqlite，不进 Hindsight、不进 git；换机需另行迁移该文件。
- `project_id` 与 Hindsight 的 bank 分层是两套口径：bank 是库，`project_id` 是业务项目标识，允许一个 bank 下多项目。
- 标签（`tags`）先按数组试跑，用于后续资源逻辑组子 bank 归类（P3 待建），未引入独立的标签体系。

## 验收读数
- 单元：`temp/test_wikitrace.py` 12 项全通过（新建、键规范化、重复登记转 update 且 id 不变、人物仓库拒绝、空 asset 拒绝、按 asset 反查、tags 回读、按 memory_id 反查、无参拒绝、相对路径等价、未命中提示、keyword 命中 tags）。
- 协议：真实 stdio 起 `fts_mcp_server.py`，`initialize` 返回 `hindsight-adapt 2.0.0`，`tools/list` = `['memory_fts_search', 'memory_wikitrace_link', 'memory_wikitrace_trace']`，`tools/call` 未命中资源返回 `0 hits` 且 `isError=true`，stderr 空。
- 工作区改动面：仅新增 `engine/memory/hindsight/adapt/adapters/wikitrace.py`，既有文件零改动。

## 遗留
- 未做批量导入：既有 398 份 documents / 19091 条 links 中的资源出处尚未回填。
- 未做审核流：写入无条件生效，`memory-bindings.json` 的 `write_rules` 硬约束在此路径上暂未强制。
- 未接入 `doctor` 检查项：索引文件缺失或损坏不产生红灯。
*（内容由AI生成，仅供参考）*
