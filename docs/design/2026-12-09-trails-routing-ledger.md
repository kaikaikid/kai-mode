---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_f8c16762f38a11f1829952540072b1e8
    ReservedCode1: V5UUrG/OFKGVVSdgPOjjeUNHnc8Upn6le7cyUeo1TsLGCXcsWn5SZ6Kq6yjAlB60AgncmXgCUP9aHVzH5gxxuwWtFG9Whn5A+cg/aSR8v5qsQAWfUDjVedIIZRe9A/ND/+QLjg8drHV6hasrUzt1oS3K2hHdZNWkIWIW1ROO3ozyhDmwk3hyRfG3sEQ=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_f8c16762f38a11f1829952540072b1e8
    ReservedCode2: V5UUrG/OFKGVVSdgPOjjeUNHnc8Upn6le7cyUeo1TsLGCXcsWn5SZ6Kq6yjAlB60AgncmXgCUP9aHVzH5gxxuwWtFG9Whn5A+cg/aSR8v5qsQAWfUDjVedIIZRe9A/ND/+QLjg8drHV6hasrUzt1oS3K2hHdZNWkIWIW1ROO3ozyhDmwk3hyRfG3sEQ=
---

# trails 机制落地实施方案

日期：2026-12-09
依据：SOP.md v0.3.9 源码原文核实（`sop_md/core/trails.py`、`constants.py`、`mcp.py`）＋ `trails_prototype.py` 27 项自测通过

---

## 一、核对原项目的两个结论

### 结论 1：它的"注入"是能实现的最软形态

MCP 层 `MCP_SERVER_INSTRUCTIONS` 的实际措辞是：

> Before scanning project folders for multi-step workflows, releases, or external channels:
> 1) Call `sop_activate(workspace=, query=)` ...
> 2) 在计划外部通道/目标选择时调用 `sop_smell(workspace=)`。
> 3) 记录 1 行通道结果 via `sop_trail` ...

`routing guardrails` 只是 `sop_activate` 返回 JSON 里的一个字段。**agent 不调 `sop_smell` 就什么都不知道**，没有任何机制阻止它绕过。这是"协议层说服"，不是拦截。

### 结论 2：`x` 的人工签核只在文档里，代码没强制

`sop_trail` 工具描述写"永久 `x` 否决需人工签名确认"，但 `cmd_trail` 实际校验只有四项：symbol 合法、target 是 slug、date 合法、until/req 格式合法。**`signoff` 完全没有校验。**

`VALID_GATES = {"auto", "checkpoint", "human_signoff"}` 是给 SOP 单元用的，跟 trails 无关。

**含义**：原项目把安全底线放在一句说明文字上。我们落地时必须补上代码级强制，否则等于引入一个可被外部内容伪造否决的路由状态。

---

## 二、kai-mode 的独特优势：有原项目没有的硬挂载点

| 挂载点 | 原项目 | kai-mode | 硬度 |
|---|---|---|---|
| 上下文注入 | `sop_activate` 返回字段 | 角色指令渲染时附摘要 | 软（同等） |
| 格式校验 | `sop_validate_graph` 含 lint | **doctor 第 48 项** | 硬（同等） |
| 调用前拦截 | 无 | **`pre-apply-check.ps1` 必经检查** | **硬（原项目没有）** |
| 写侧准入 | 无 signoff 校验 | **CLI 拒绝无签核 `x`** | **硬（原项目没有）** |

原项目只能在 MCP 层说服 agent 来查；kai-mode 可以让"变更前必须过的脚本"自己来查。**这是本次落地唯一真正的技术增量。**

---

## 三、落地方案：五层，按硬度排序

### 第 1 层｜纯函数（已验证，可直接用）

文件：`scripts/trails.py`
来源：`output/trails_prototype.py`，20 KB，纯 stdlib，零依赖，27 项自测全通过

对外接口：

```python
parse_line(line, seq)                 -> dict | None
load_events(paths)                    -> list[dict]        # 跨文件按 (date, seq) 排序
evaluate(events, today)               -> dict[target, state]
classify(info, today)                 -> (category, tag)
summarize(state, today, active_limit) -> dict[str, list]
gate(state, target, today)            -> (allowed: bool, reason: str)   # 关键
append_line(path, sym, target, note, *, date_str, until, reqs)
lint(path)                            -> list[str]
```

相对原项目的三处加固：

1. `validate_write()` 拒绝无 `signoff:` 的 `x`
2. `gate()` 返回布尔值，可被门禁直接调用（原项目只有 `print_trails_summary`）
3. `REQ_RE` 不带 `$` 锚定，支持多个前置条件（原项目 `TRAIL_REQ_PATTERN = r"\breq:([^\s;,|]+)$"` 带 `$`，多条件会被静默丢弃）

保留的语义（含三处原项目文档未写的隐藏逻辑）：

- 新 `+` 晚于旧 `x` 且分数为负 → 先归零再加分（实测 +1.0，非 +0.375）
- `~` 早于最后一次 `+` → 整条跳过
- `faded` 判据 = `|score| < 0.15` 且距最后活动 ≥ 90 天

### 第 2 层｜doctor 第 48 项（硬门，结构校验）

文件：`scripts/doctorlib/checks_trails.py`

检查项 `trails-integrity`，只做结构不做业务判断：

| 校验 | 判据 |
|---|---|
| 列数 | 恰好 4 列（多于 4 列说明 note 里有裸 `\|`） |
| 日期 | `YYYY-MM-DD` 且为合法日历日 |
| 符号 | ∈ `{+ - x ~ !}` |
| target | 非空、无空格、无 `target:` 前缀 |
| 无签核 x | **`x` 行缺 `signoff:` 直接判红** |
| until | `until:YYYY-MM-DD` 日期合法 |
| 容量 | 超 150 行仅提示，不自动改文件 |
| 空行 | 判红（追加写入必须原子，空行说明有人手改） |

注册为第 48 项，与现役 47 项并列。

### 第 3 层｜调用前拦截（硬门，本次核心增量）

位置：`pre-apply-check.ps1` 内，在现有检查之后追加一段：

```powershell
$gateOut = & python scripts/trails.py gate --target $Target
if ($LASTEXITCODE -ne 0) {
    Write-Host $gateOut
    Write-Host "BLOCKED: trail gate denied routing to '$Target'."
    Write-Host "Override: pass -ForceTrailOverride only after human review."
    exit 3
}
```

`trails.py` 需补一个 CLI 薄壳（约 30 行）：

```
python scripts/trails.py gate   --target <slug> [--today YYYY-MM-DD]   # 退出码 0 放行 / 3 拒绝
python scripts/trails.py smell  [--limit 10] [--today YYYY-MM-DD]      # 人读摘要
python scripts/trails.py trail  <sym> <target> <note> [--until D] [--req R]
python scripts/trails.py lint
```

**只拦两类，不拦 friction**：

- `inhibited`（`x` 或分数 ≤ -0.15）→ 拒绝
- `cooling` / `check_req` → 拒绝，除非目标不在本次变更范围

`active` 与 `faded` 一律放行，避免误伤。

### 第 4 层｜上下文注入（软层，与原件同等）

位置：角色指令渲染（`render-roles.py`）时，附 `smell` 摘要，格式照原项目五块：

```
[INHIBITED — DO NOT ROUTE]
  - <target> | strength=-2.500 | HARD INHIBITED (3d ago) | <latest note>
[COOLDOWN]
[PRECONDITION GATE — VERIFY BEFORE ROUTING]
[ACTIVE]                      (截断至 10 条)
[FADED — INACTIVE >= 90D]
```

约束：
- 只出 `INHIBITED` 与 `PRECONDITION GATE` 两块即可满足多数场景，`ACTIVE` 按 10 条截断
- **条件触发**：一次性问答不读，只有多步任务/外部发布/中断续跑才注入，否则每次对话都白付 token
- 文档里只写"实际根值在 `memory.paths` 的 `trails_log` 键"，不写绝对路径（避 `machine-path` 门）

### 第 5 层｜写侧收口

- AI 只经 `trails.py trail` 子命令写，不直接碰文件
- `x` 必须带 `signoff:<who> YYYY-MM-DD`，否则命令拒绝
- `+`/`-`/`!` 免签核，但过 lint
- 并发：`O_EXCL` 初始化 header + 末字节换行检测，Windows 下追加写本身原子

---

## 四、数据落点（守 §十一.2 红线）

| 数据 | 路径 | 是否入库 |
|---|---|---|
| 跨项目端点信号 | `D:\kaikaikid\data\kai-mode\memory\trails.log`（`memory.paths` 新键 `trails_log`） | 否 |
| 单项目/单次发布信号 | `<repo>/state/trails/trails.log`（`/state/` 已被 `.gitignore` 排除） | 否 |
| 教训语义版本 | Hindsight bank，仅 `dream-nightly` 写 | 是 |

单向引用：bank 条目引用死路只写 `trail_ref: <target>`，**禁止复制 trails 正文进 bank，也禁止 trails 存 bank 内容**。

---

## 五、明确不做

| 不做 | 理由 |
|---|---|
| 打包成 Python 包/目录 | 单文件够用；加目录会触发 `machine-path`/`canon-dup` 等门，管护成本反超收益 |
| 注册进 `registry.json` | 它不是 skill/plugin，会无谓触发四项注册门 |
| 改 `dream.py` | 调度与 LLM 归纳是它的职责，trails 只做纯文本求值 |
| 引入 master/sub + gate 三态 | 与 run schema 9 态重叠，撞 `canon-dup` |
| 引入 `sop-workspace.yaml` / `extends:` / `@mounts` | kai-mode 用 `memory.paths` + `KAI_AGENT_DATA_ROOT` 已解决同一问题 |
| 引入 `run.yaml` 检查点 | `.coding/runs/<run>/state.json` 更完整 |
| 引入 `Field Notes` ≤12 条 | 与 `RESIDENT_MAX_PER_BANK=12` 重叠 |
| 自动归档超 150 行 | 原项目也不自动改，只提示；自动归档可能误删活跃 `x` |

---

## 六、实施顺序与验收

```
1. trails.py 纯函数              ✓ 已完成（27/27 自测通过）
2. CLI 薄壳 gate/smell/trail/lint  ✓ 已完成（test_trails_cli 15 条，含 P0 修复后新增 6 条不可读路径用例）
3. checks_trails.py 登记第 52 项  ✓ 已完成（坏行红／未启用绿／无机制跳）
4. memory.paths 加 trails_log 键  ✓ 已完成（读端 trails_log() + 默认落点合读）
5. pre-apply-check.ps1 接入 gate  ✓ 已完成（默认只报不拦，-EnforceTrailGate 才 rc=3）
6. render-roles 注入摘要（条件触发）  ✓ 已完成（--with-trails 开闸，只出两块）
7. 一次性回填 state/dream/run-*.json 的 rejected[]  ✗ 不做（dream.py L861 非空即 rc=1，回填占位会把无拒绝判成有拒绝）
8. ADR + Level 0 观察   ← ADR 草案已起（docs/adr/0055-trails-routing-ledger.md，原记 0057，按目录顺位更正为 0055）；4 周基线观察未开始
```

**验收标准**（唯一硬指标）：

> 实施前后各 4 周，统计同一 target 被重复尝试的次数。降幅成立才算有效；无降幅即删除文件回滚，append-only 不留残渣。

**回滚**：删 `trails.log` 即回到现状；注入可在渲染层用开关位关闭；`pre-apply-check` 的 gate 段可注释掉。

---

## 七、残余风险

| 风险 | 缓解 |
|---|---|
| `pre-apply-check` 硬拦误伤 | 只拦 `inhibited`/`cooling`，提供 `-ForceTrailOverride` 逃生口 |
| 外部内容伪造 `x` 锁死合法端点 | `signoff` 代码级强制，**这是本方案与原项目最大的安全差异** |
| 注入内容被更长上下文淹没 | 只出两块、≤10 条；关键判定走第 3 层脚本而非提示词 |
| 机制退化（AI 从不写 trail） | doctor 报告 trails 增长量；连续 2 周零增长即判定机制未激活 |
| 与 `cooldown_days` 技能冷却重叠 | 划界：trails 只管端点/通道/工具，技能推荐冷却仍归 `skill_demand_match.py` |

---

## 八、未核实事项

- `pre-apply-check.ps1` 的实际参数接口与退出码约定未读原文，第 3 层的调用片段需按实况调整
- `render-roles.py`（3801 B）的渲染时机与注入点未读原文
- `memory.paths` 解析实现（`memory_paths.py`）未读，第 4 步需确认新键的读取方式
- kai-mode 现有测试目录结构与断言风格未核实，第 3 步测试需按仓内既有位置放
- 本机未运行过 `sop-md` 任何命令（`pip download` 与 zip 均超时），全部"实测"为按源码公式的本地复算
*（内容由AI生成，仅供参考）*

> **落地注记（2026-12-09）**：第 3 层实际落地与上文有两点差异，以本注记为准。
> ① 默认档位从「硬拦 + `-ForceTrailOverride` 逃生口」改为「只报不拦 + `-EnforceTrailGate` 显式开闸」：
> 逃生口写法要求每次误伤都得记得带开关，开关型写法只要求试点期带上开关，误伤面天然更小，
> 且不改变前三项的退出码口径。② 第 4 项按端点判定，未传 `-TrailTarget` 时跳过而非全量扫账本：
> `gate` 是 per-target 语义，泛 apply 没有单一端点可判。退出码 3 分支需在「工作树干净且 HEAD 已有 tag」
> 的发布态才能触发，本轮只验证到分支选择正确，未在真实发布态走通。

> **落地注记（2026-12-09）· 第 4、5 层**：与上文的两点差异，以本注记为准。
> ① 第 4 层的 `trails_log` 键走 `engine/memory/memory_paths.py` 的读端（新增 `trails_log()`），
> `scripts/trails.py` 的 `_central_logs()` 现导现用；**账本路径存在但读不出来（权限拒绝、被建成目录、
> 中央库 import 失败）不再静默跳过，而是抛 `TrailReadError` 并以 `gate` rc=1 暴露**（原写"取不到就退化成只读仓内账本、不报错"，
> 2026-12-09 P0 修复后作废：静默退化会把"账本读不到"混成"没有否决"）；
> 顺序是「仓内 `state/trails/trails.log` 在前，中央库在后」，两处合读后**按内容键 `(date, sym, target, note)` 幂等去重**，
> 重复项保留仓内那份并在日志里计数（未去重时同一行会双倍计分，把 `faded` 翻成 `inhibited`）。
> ② 第 5 层默认**不注入**，`render-roles.py prompt --with-trails` 才开：静态渲染器无法判断任务类型，
> 而"条件触发"本来就要求调用方按任务判定，把决定权交给显式开关比猜更诚实；同时默认零变化，不波及既有渲染基线。
> 注入只出 `[INHIBITED — DO NOT ROUTE]` 与 `[PRECONDITION GATE — VERIFY BEFORE ROUTING]` 两块，
> `COOLDOWN`（第 3 层硬门已拦，重复付 token）与 `ACTIVE`（"能做什么"不该从账本学）一律不进上下文。
> 无命中返回空串，连标题都不出。

> **不做的决定（2026-12-09）· 第 7 项 rejected[] 回填**：原计划把 `state/dream/run-*.json` 的
> `rejected: []` 一次性回填成 `-` 行，读代码后否决——`scripts/dream.py` L861 是
> `return 0 if not res["rejected"] else 1`，即 `rejected` 非空直接判 rc=1。回填占位行会把历史上
> "无拒绝"的五次运行变成"有拒绝"，门禁凭空变红，属改数据造错。保守处理：不动运行数据，
> 保持 `[]` 语义（空数组＝判过且无拒绝），本项终止。
