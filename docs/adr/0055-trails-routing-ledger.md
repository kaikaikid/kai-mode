---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_eed50d63f3ae11f1b65e52540072b1e8
    ReservedCode1: q456SwI0Enod0H5KgmRUDmhPlq9phPs0iJlOa8CE6BdztGdAAcitQ7dVpV1hu44Q2tpusT/mktUw8+0IH1pmU9Eh4TMSMCfxz6P0UO0OIpm4WGg67NS00uNIN0007kNdOnK1UkUXLoqQiuvh0OmMoNvOHDucm7umTFhN5MAjm8NdKb/RBFY6TQ7fY/c=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_eed50d63f3ae11f1b65e52540072b1e8
    ReservedCode2: q456SwI0Enod0H5KgmRUDmhPlq9phPs0iJlOa8CE6BdztGdAAcitQ7dVpV1hu44Q2tpusT/mktUw8+0IH1pmU9Eh4TMSMCfxz6P0UO0OIpm4WGg67NS00uNIN0007kNdOnK1UkUXLoqQiuvh0OmMoNvOHDucm7umTFhN5MAjm8NdKb/RBFY6TQ7fY/c=
---

# 0055 trails 路由账本接线：五层落地与 rejected[] 不回填

## Status

**accepted** —— 2026-12-09（起草当日收口）。

原计划「等 Level 0 观察数据到手再转 accepted」，实际改为「决定固化 + 发布后观察」。理由：本 ADR 的争议都在
**决定层面**（账本形态、五层接线、`rejected[]` 不回填、gate 退出码语义），P0／P1 修完已由门禁与实测钉住；
剩下的 Level 0／I1 是**运行事实的积累**，不是待定决定。压在 proposed 上只会让已落地的接线长期悬在
「随时可推翻」的状态，反而让下游不敢依赖 `gate` 的返回码。观察项原样保留在「观察项」节，不达标仍按回滚条款撤接线。

**accepted 依据（2026-12-09 落地项 + 复跑门禁）**

| 项 | 落地内容 | 钉住的东西 |
|---|---|---|
| P0-1 读端不许静默降级 | 新增 `TrailReadError(RuntimeError)`；`_read_one()`／`load_events` 遇目录、独占锁、读端 import 失败一律抛错；`gate` 由三态改四态（放行 `rc=0`／拒绝 `rc=3`／账本读不出 `rc=1`） | 「读不出来」不再被当成「没账本＝放行」 |
| P0-2 重复行按内容键去重 | `EVENT_KEY_FIELDS=("date","sym","target","note")`，保留先出现的那份（仓内优先），丢弃数走 `log.warning` | 同一事实在仓内与中央各写一遍时，gate 结论不因重复而漂移 |
| P1-1 注入层不再裸 `except` | `rolelib.render_trails_block` 三处 `except Exception` 收窄为 `(ImportError, SyntaxError, AttributeError)`／`(TrailReadError, OSError, ValueError, AttributeError)`／`(KeyError, TypeError, ValueError, AttributeError)`，命中即 `log.warning` 后再降级或跳过 | 真异常不再被当成「没账本」，上下文拼装失败能留痕 |
| P1-2 退出码不许复用 | `pre-apply-check.ps1` 每次调 `git`／`python` 前 `$LASTEXITCODE = $null`，调用后**立即**取到变量并显式判空（`$null` → `-1` 并 `$problems++`）；命令找不到（语句级终止错误）就地 `catch` 住，脚本继续把四项查完 | 「闸门根本没跑起来」不会再读成上一次残留的 `0` |
| P1-3 note 长度上限 | `NOTE_MAX_CHARS=96`，`cap_note()` 超限截断并 `log.warning`（原 N 字符 → 96），截断**先保住** `until:`／`req:`／`signoff:` 标签；注入侧另有 `TRAILS_NOTE_INJECT_MAX=80` 兜存量长行 | 单条命中成本回到 300 字符预算内，标签语义不因截断而丢 |
| P1-4 不再改 `sys.path` | 读端 `engine/memory/memory_paths.py` 改用 `importlib.util.spec_from_file_location` 按文件路径加载，失败 `raise TrailReadError`；不再 `sys.path.insert` | 读端导入不再污染整进程的模块搜索路径 |

**复跑读数（2026-12-09）**：`doctor` 52 项｜绿 50｜红 0｜跳过 2｜`rc=0`；trails 四文件（`cli` 20／`merge` 5／`inject` 10／`doctor` 8）
＋`pre-apply-check.ps1` 守卫 2 条，共 **45 passed**；`ruff check --select E9,F821,F541` 改动文件零告警。

编号说明：设计单 `docs/design/2026-12-09-trails-routing-ledger.md` 第 8 项原记「ADR-0057」，
是按当时预留位写的。实际 ADR 目录顺位到 0054，本轮取 **0055**，不留 0055/0056 空洞；
设计单第 8 项已同步更正。

## Context

跨项目「哪条路走死了」的经验此前只活在人的记忆和零散文档里，没有任何机械可查的落点：
换一个会话、换一个项目，同一端点会被反复重试。原项目 hindsight 只有 `print_trails_summary`
给人看，没有能把「读到的提示」变成「调用前必须通过的判定」的函数，所以账本读了等于没读。

本仓已有 `engine/memory` 路径正本（`memory.paths` + `memory_paths.py` 读端）与 `doctor.py`
门禁框架，缺的是：一份 append-only 账本、一个可被门禁直接调用的判定函数、以及把判定插到
apply 前的位置。

## Decision

### 1. 账本形态：append-only，5 个符号

格式 `YYYY-MM-DD | <sym> | <target> | <note>`，符号集 `+ - x ~ !`。
`x`（硬否决）必须带 `signoff:<who>`，无签字的 `x` 写不进去 —— 判死路要有人认账。

解析侧有意放宽 `REQ_RE = \breq:([^\s;,|]+)` 不带 `$` 锚定，支持一行多个前置条件
（原项目带 `$`，多条件会被静默丢弃）。

### 2. 五层接线，每层都能单独退

| 层 | 落点 | 行为 | 默认 |
|---|---|---|---|
| 1 纯函数 | `scripts/trails.py` | 解析／求值／`validate_write()` | — |
| 2 结构门 | `scripts/doctorlib/checks_trails.py` | doctor 第 52 项 `trails-integrity`：坏行红／未启用绿／无机制跳 | 开 |
| 3 CLI 薄壳 | `scripts/trails.py gate/smell/trail/lint` | 只调层 1，不含业务判定 | — |
| 4 读取口径 | `engine/memory/memory.paths` 增 `trails_log=` | 仓内账本在前、中央库在后合读，按内容键 `(date, sym, target, note)` 幂等去重；**读不出来抛 `TrailReadError` → `gate` rc=1** | 开 |
| 5 上下文注入 | `scripts/rolelib.render_trails_block()` | 只出 INHIBITED / PRECONDITION GATE 两块，无命中出空串 | `--with-trails` 关 |

第 4 层**不做静默退化**：只区分"文件不存在"与"文件存在但读不到"。前者是常态（还没写账本，
`gate` 正常回放行），后者是故障（权限拒绝、路径被建成目录、中央库 `import memory_paths` 失败、
`trails_log()` 抛异常），必须冒到调用方变成 `rc=1`。早期稿子写"取不到退化为只读仓内"，
实测下来等于把"账本读不到"混进"没有否决"，一次权限事故就能让闸门静默放行，故改为上抛。

合并读用内容键去重而不是 `(date, seq)`：`seq` 只在单文件内有意义，两处各存一份同一行时
`seq` 各自从 1 起，按 `seq` 重放会把同一行算两遍——score 翻倍，`faded` 被判成 `inhibited`，
凭空多出"不许路由"。去重保留先出现的那份（仓内优先），丢弃条数进日志。

apply 前守卫落在 `scripts/pre-apply-check.ps1` 第 4 项：`gate` 返回非 0 时，
**默认只报不拦**，加 `-EnforceTrailGate` 才真拦（rc=3）。试点期先看误伤率，这符合
§7「新增检查准入」的第三条：不能一上来就拦死。

### 3. `dream` 的 `rejected[]` 不回填（决定：不做）

第 7 项原计划一次性把 `state/dream/run-*.json` 的 `rejected[]` 回填成账本行。
不做。理由：`dream.py` L861 是「非空即 rc=1」，回填占位会把「没有拒绝」判成「有拒绝」，
等于用假数据把真门禁点红。宁可账本少一段历史，也不给门禁喂假阳性。

### 4. gate 四态语义

| 判定 | 含义 | 路由后果 |
|---|---|---|
| `inhibited` | `x` 硬否决，或分数跌破且带否决 | 不得路由 |
| `cooling` | `~` 生效中的冷却期 | 冷却期内不得路由 |
| `check_req` | 带 `req:` 前置条件 | 验完条件才可路由 |
| `OK` / `no trail` | 无足迹或正向 | 放行 |

退出码与判定分层：**0 放行／3 拒绝（`pre-apply-check` 开 `-EnforceTrailGate` 时转成拦截）／
1 账本不可读**（判定桩本身读不到账本，无法给出结论）。退出码 1 不等于"没有否决"，
`pre-apply-check.ps1` 第 4 项对 rc=1 判失败并 exit 1，不再打"四项全过"。

`x` 超 150 天仍拦，但提示人工复检（`OLD_INHIBIT_DAYS`）——账本不能靠时间自动赦免死路。

## Consequences

- 判死路有唯一落点，`gate` 可被门禁与守卫直接调用，不再靠人读摘要。
- 账本是 append-only：改判只能追加新行，不能用代码绕旧行；记错由人工改账本。
- 注入层默认关，产物逐字不变；开闸才注入，误伤面可控。
- 少了 `rejected[]` 这段历史，早期否决样本要等真实运行积累。
- 体系成本：多一份跨项目账本要维护，`trails-integrity` 与 lint 需要有人看。

## 观察基线（I1 / I4）

| 指标 | 定义 | 基线读数（2026-12-09 修复后实测） |
|---|---|---|
| I4 注入成本 | `render-roles prompt --profile <id>` 开 `--with-trails` 与关闸的字符差 | 无命中 **+0**（5 个 profile 产物逐字一致）；1 条 HARD INHIBITED 命中 **+228**；3 条 HARD INHIBITED **+396**；单条但 note 231 字符（写入侧截到 96）**+267**；存量超长 note（绕过写入侧、由注入侧兜到 80）**+269** |
| I1 重复尝试 | 同一 target 被判非放行后 30 天内再被写入 `+`/`~` 的次数 | **未取**：中央账本 0 行、无重试埋点，只能靠账本行数与 gate 命中人工计数 |

I4 测法：`roles/presets` 现役 5 个 profile（`araki`／`kona`／`reinhardt`／`shark`／`snow`），
逐个数 `len(render_v8_prompt(repo, id, with_trails=True)) - len(render_v8_prompt(repo, id))`，
五者读数**完全相同**（注入块与 profile 正文长度无关）。账本样本：`2026-12-09 | x | svc-z | dead signoff:kaige 2026-12-09`
（1 条）、该行换 `svc-0/1/2` 复制三份（3 条）、note 231 字符的超长行（分别验写入侧截断与注入侧兜底）。
被测账本一律落在隔离目录（`KAI_MEMORY_PATHS` + monkeypatch `REPO_ROOT`），未触碰仓内与 `D:\kaikaikid\data` 正本。
早期稿记的 +224 与 +392 用的是另一份样本（note 长度不同）的读数，与上表不可直接比对，以上表为准。
P1-3 修之前的 +429 已作废：同一样本现在是 +267（写入侧截到 96）／+269（存量行长、注入侧兜到 80）。

观察起点 **2026-12-09**，4 周后（**2027-01-06**）核算：I1 必须出现「被否决后不再重试」的样本，
I4 单条命中成本须 ≤ 300 字符；不达标按回滚条款删账本。上表口径：首条约 228，其后每条 +84（3 条 396），
超长 note 单条 267／269，已在 300 预算内。观察期内仍以账本实际行宽复核；
若真实账本条均把单次注入推回 300 以上，按回滚条款处理。

## 观察项（accepted 后跟踪，不阻塞决定固化）

> 这两项是**运行事实**的积累，不是待定决定，所以随 accepted 一并转成发布后跟踪；不达标照样走回滚条款。

1. **Level 0 观察**（原记「一周」，实际按 4 周基线）：观察期内记录 gate 命中次数、
   误伤率、注入块字符数增量；无降幅即回滚删文件。
2. **I1 前置仍空**：基线只有 I4，I1 需要真实运行积累，见上表。
3. ~~**rc=3 发布态实走**~~ —— **已完成（2026-12-09）**。本地 tag `v0.56.0`、工作树干净、VERSION 匹配下四态实测：
   否决端点 + `-EnforceTrailGate` → **rc=3**；否决端点不加开关 → rc=0（只报不拦，警告行）；
   未否决端点 + 开关 → rc=0；不传 `-TrailTarget` → rc=0（跳过）。账本用 `KAI_AGENT_DATA_ROOT` 指向临时库，
   未污染中央账本。
*（内容由AI生成，仅供参考）*
