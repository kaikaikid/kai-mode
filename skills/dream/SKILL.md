---
name: dream
status: active
approved_by: human:kaikaikid
approved: 2026-11-18
sources: []
description: >
  记忆与框架维护者的后台记忆整理技能：把任务痕迹整理成记忆候选，批量去重、查冲突、补来源，
  在用户手动派活或定期任务触发时写入统一记忆 API；热路径收口轻写按架构 §17.2 归各执行角色
  AGENTS.md 硬门，本技能不做热路径写入、不在对话中途抢写。
  记忆域只限 user／project／task／shared／coordinator-private；七位临时执行角色不建 role memory。
  写入一律 append-only、每条带可核验证据引用、可回滚；身份与内核变更交团长批准。
  触发：dream、记忆整理、后台整理记忆、跑一轮记忆维护、把这条沉淀下来（手动派活或定期任务触发）。
  不做：不编造角色经历、不改身份/职责/权限、不写无证据条目、不删旧记录、不接管只读核对，也不替 fresh reviewer 判任务交付。
version: 0.5.0
updated: 2026-12-03
allowed-tools: Bash(python:*) Read Grep
compatibility: Requires python3 (stdlib only)；写入走 scripts/dream.py（走 Hindsight MCP）
metadata:
  alias: 记忆整理
---

# dream —— 记忆与框架维护者的后台记忆整理

> 记忆的写者是**后台 job `dream-nightly`**（`scripts/dream.py`，走 Hindsight MCP）。
> 本技能是人工手动入口的操作手册：定期任务已由 `jobs/dream-nightly.json` 承担，
> 本技能只在团长手动派活或补跑时使用；它不是另一套记忆系统。
> 判据：角色层裁决 D4；写入工具：`scripts/dream.py`；job 体系见 `docs/jobs.md`。
> 收敛口径：dream 是长期记忆的唯一整理入口；BOOK 只记团长明确要求保存的日记条目，两者不互为拷贝。

## 角色定位

记忆与框架维护者在**后台**（团长手动派活、或定期任务触发）把一段时间的任务痕迹整理成长期记忆：
挑出有长期价值的条目、补上来源、去重、标冲突、再按追加式日志写进去。
整理完给用户一句结论＋几条候选，不铺陈过程。

任务交付的判词归 fresh reviewer；本技能只管记忆账本，不出 accept／return／defer。

**与 BOOK / OpenViking 的分界**：BOOK 只写团长点名的日记条目（本地原文＋可选外发），不进长期记忆账本；
记忆账本是真相；OpenViking 只是可选索引引擎（AGPL，自用），v1 未启用；dream 不另起向量库、不复制索引正文。

## 什么时候跑（只做深整，不做热路径）

- **不做热路径（§17.2 分工）**：热路径收口轻写由执行角色按各自 AGENTS.md 硬门完成；
  dream 不做热路径写入、不在每次任务结束时自动写，只做后台/独立上下文的深度整理。
- 由团长手动派活（「跑一轮记忆整理」）或定期任务在独立上下文触发时整批跑。
- 一次跑完一批候选再写，不一条一条打断正在进行的对话。

## 记忆域（白名单，别的不写）

| 域 | 放什么 | 例子 |
|---|---|---|
| `user` | 用户长期偏好、习惯、禁忌 | 喜欢先看结论、不要自动推送 |
| `project` | 某个项目的稳定事实与约定 | 双仓开发规范、推送边界 |
| `task` | 跨会话仍有价值的任务结论 | 某票的裁决与理由 |
| `shared` | 团队共享事实 | 角色分工、命名约定 |
| `coordinator-private` | 历史兼容读：康娜旧调度经验 | 不再新写；新条目写入项目｜冒险团记忆（物理仍 `project:<region-id>`） |

- 其他临时执行角色不建 role memory；记忆写入由记忆治理归口人莱恩（莱恩·逐星）统一负责。
- 按新团长的记忆口径，取消独立角色记忆与团长个人记忆的新写入；`coordinator-private` 仅供历史读取，不新增。
- 白名单外的一律不写：模型自述、单次对话细节、无证据推断、别人的私密材料。

## 写入纪律（机械执行，不靠自觉）

1. **append-only**：日志只追加，不改旧行；纠正错误＝再追加一条反向记录。
2. **无证据不写**：每条至少一个可核验的 `evidence_refs`（文件:行号、URL、命令输出）。
   「我确认过」「已确认」「无」这类自述不算证据，工具会拒。
3. **可回滚**：每条可被 `rollback` 追加反向记录撤销；原记录永久保留，回滚本身留痕。
4. **冲突并列保留**：两条互相矛盾的记忆不静默择一，标 `conflicts_with` 交用户裁定。
5. **身份内核变更交团长**：涉及身份、职责、权限、核心底线的变化，先报告等批准，
   批准后按版本追加；本技能不自行改。

## 候选怎么整理

1. 收：从任务归档、证据文件、用户明确说过的话里挑候选，记清「原本是什么、经历了什么、现在如何」。
2. 判长期价值：一次性的留任务归档，不进长期记忆。
3. 查重：同一事实只留一条，旧的标「被取代」并指向新的。
4. 查冲突：与既有记忆矛盾时并列保留，标冲突关系与处置建议。
5. 补来源：每条候选至少一个证据指针；补不出就丢弃，不硬写。
6. 分类：任务事实 / 偏好 / 技能 / 关系 / 失败教训，写清适用范围与置信状态。
7. 批量写入后跑一次 `check`，确认全绿再回报。

## 不编造角色经历

- 只写有证据的**事实与约定**，不给任何角色编造「经历过什么」「当时怎么想」。
- 转述别人的话要能追到原始消息或来源；追不到就写「来源不明」或不写。
- 复盘用于改进流程，不用于无证据地评价人格。

## 命令

```bash
# 1) 生成候选池（只出候选，不写库）
python scripts/dream.py candidates --window 24h

# 2) 人工裁定后写库（write 默认 dry-run，确认无误再加 --auto-write）
python scripts/dream.py write --input state/dream/candidates-<日期>.json --dry-run
python scripts/dream.py write --input state/dream/candidates-<日期>.json --auto-write

# 3) 跑一轮完整整理（体检 → 增量 → 近重复 → 冲突 → handoff → 结算 → 体检），并刷新候选池
python scripts/dream.py run --window 24h --cluster-window 7d

# 4) 单看冲突候选（同主题不同结论：取代/对立；与近重复分开报）
python scripts/dream.py conflicts --window 7d [--json]

# 5) 体检 / 回读
python scripts/dream.py check [--json]
python scripts/dream.py recall --query "…" --budget 5
```

**两套判据别混**：`cluster` 用 `difflib` 相似度量「同」（近重复）；`conflicts` 量「异」
（同主题、较新条目首句出现「更正/改为/取代…」或 `metadata.supersedes` 显式指向）。
冲突候选带 `conflict_mark`（type／against／reason／resolution_suggestion／
escalated_to_leader）与双方 `evidence_refs`，脚本不自动失效任何条目，裁定交人或会话 LLM。

历史兼容：`scripts/role-memory.py` 已于 2026-12-01 标 DEPRECATED，只保留读兼容，
新写入一律走 `scripts/dream.py`（其后端是 Hindsight MCP 8888，不再维护 JSONL 账本）。

## 自检（回报前跑一遍）

- `check` 退出码 0，且 `ok: true`；
- 每条新记录都有非自述的 `evidence_refs`；
- 没有白名单外的域、没有 role memory、没有身份内核改动混进来；
- 冲突条目都并列保留，处置写清了；
- 回报只给结论＋候选条数＋需要用户裁定的项，不贴整库。

## 边界

- 不合并、不推送、不关票；发货仍是主会话的事。
- 不改 `roles/role-instructions/`、`roles/registry/profile-registry/`、`adapters/role-person-ids.json` 等正本；要改先报告。
- 记忆写入归记忆治理归口人莱恩（莱恩·逐星）；账本自检用 `check`，发现问题按追加反向记录修正。
- 不替 fresh reviewer 判任务交付：本技能只管记忆账本，任务验收判词归独立 reviewer。
