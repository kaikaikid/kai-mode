---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_053ff6c5f07511f1a20652540072b1e8
    ReservedCode1: mUl2WCVLg7LUOl1bLVDTxaaLF8wxWaYu5pU1ipRMOcP0YDRNC9RYeV0EhJEDVz+ci11yWWBe4G6/taRTk8v3svlVEgRm2ULOFa3ZhWaXsomIFPXELgTr4zAHU1m16dJ+MNNCK2rP2L9yEzTPZ2mYUUXiuEj1/tSBqVkpDx/E/hwH2xhsLrxBmhdUseo=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_053ff6c5f07511f1a20652540072b1e8
    ReservedCode2: mUl2WCVLg7LUOl1bLVDTxaaLF8wxWaYu5pU1ipRMOcP0YDRNC9RYeV0EhJEDVz+ci11yWWBe4G6/taRTk8v3svlVEgRm2ULOFa3ZhWaXsomIFPXELgTr4zAHU1m16dJ+MNNCK2rP2L9yEzTPZ2mYUUXiuEj1/tSBqVkpDx/E/hwH2xhsLrxBmhdUseo=
---



# 登记件：ADR-0040 决策与实现现状对账

> **本文件是登记件，不是定义件。** 规则正本仍是 `docs/adr/0040-local-first-release-gate.md`（proposed）。
> 这里只逐条登记「0040 决策怎么说」与「仓内实现怎么做」的对照结果，不改 ADR 正文、不改票状态、
> 不构成第二份定义。若后续 0040 需要改口径，应在 ADR 内改，本文件随之作废。

- 登记日：2026-12-05
- 对账对象：ADR-0040 D1–D4
- 证据：静态读码 + 一次实测（fixture 项目，见 §四）

## 一、实现清单（仓内实际存在的东西）

| 件 | 路径 | 规模/事实 |
|---|---|---|
| 门禁脚本 | `scripts/local-release-gate.py` | 205 行，`GATE_VERSION = "1.0.0"`，单文件无外部依赖 |
| G2 侧适配层 | `engine/coding/release_verification.py` | 57 行，`verify(repo)` 返回 `pass` / `block` / `not_applicable` 回执并绑定 `HEAD` |
| 发货接入点 | `engine/coding/shipping.py` | `execute_ship()` 的**第 0 步 preflight** 调 `release_verification.verify`，`decision == "block"` 即返回失败、不进 git 副作用 |
| 流程指针脚本 | `scripts/local-release-gate-pointer.py` | 往 gold/fleet skill 文档幂等写入「本地发布门禁」指针段 |
| 测试 | `engine/tests/test_release_verification.py`、`engine/tests/test_shipping_effects.py` | 覆盖 not_applicable / script missing / 绑定 HEAD / 红则拒发货 |
| 项目配置实例 | `.coding/local-deploy.json` | **全盘 `D:\kaikaikid` 递归 0 个** |
| 门禁判据 | `scripts/doctorlib/` | **无**任何 release 相关判据（`doctor.py` 中 `release` 命中 0 次） |

## 二、逐条对账

### D1 默认本地，不引入云服务 —— 一致

| 决策要求 | 实现 | 结论 |
|---|---|---|
| 只做跑本地验证命令、检查工具/端口、写回执 | 三件事一一对应：`run_cmd` / `tool_available` + `port_open` / 写 JSON | 一致 |
| 不调用云部署、不调用 LLM、不自动升级、不自动扣费 | 模块 docstring 明写四条；代码内无 HTTP 客户端、无 LLM SDK、无包管理器调用 | 一致 |
| 对外真发布/花钱/不可逆仍先问 | 脚本自身不执行 `start_cmd`/`rollback_cmd`，只在 `deploy` 段登记命令原文 | 一致 |

**边界备注（非冲突）**：`--target` 只接受 `local`；但 `healthcheck.host` 允许配置成任意主机名，脚本不做「必须是本机」的校验（报错文案写「不访问外网」，代码未强制）。当前无配置实例，属潜在逃逸面而非现实违例。

### D2 两个落点，不改原有三道门 —— 部分一致（落点一机器化但位置漂移；落点二未落）

| 决策要求 | 实现 | 结论 |
|---|---|---|
| 不新设 G3，不动 fleet 状态机 | 未新增 gate 级；`shipping.py` 只把回执放进 `steps["release_verification"]`，G0/G1/G2 状态机代码未改 | 一致 |
| 落点一：在 `gate g2 approve` **之前**由康娜/主会话执行 `--repo <项目> --target local`，红则不放行 | 已机器化为 `release_verification.verify()` 并在 `execute_ship()` 的 preflight 第 0 步执行，红则拒发货 | **位置漂移**：实际卡在「发货前（g2 为 pending/approved 时都会走到）」，不是「g2 批准前」。批准那一刻没有强制门禁 |
| 落点二：push 之后按 `start_cmd`/`rollback_cmd` 执行 Deploy Gate，回执作发布记录 | 脚本只把命令写进回执 `deploy` 段，**不执行**；也没有任何项目侧配置实例 | **未落**（设计上本就留给人，但连一个配置样本都没有，等于该落点从未实跑） |
| 配置字段：`verify_cmds`、`required_tools`、`healthcheck.host/port/url`、`start_cmd`、`rollback_cmd`、`verify_timeout_seconds` | 全部被读；额外强制 `name` 必填、`healthcheck` 必须含 `url`、`healthcheck.port` 必须正整数（`<=0` 直接 rc=2） | **实现更严**：ADR 未声明 `name` 必填，也未声明 port 必填 |

### D3 复用，不重复建设 —— 一致（有一处口径需校准）

| 决策要求 | 实现 | 结论 |
|---|---|---|
| 已有 CI 的项目把等价命令写进 `verify_cmds` | `verify_cmds` 逐条 `subprocess` 执行，超时取 `verify_timeout_seconds`（默认 900），非 0 即红 | 一致 |
| 缺工具就如实登记缺口，不假装已装 | `required_tools` 用 `shutil.which` 逐个探测，缺则出一条 `tool:<cmd>` 红项 | 一致 |
| 配置项缺失或验证命令红，门禁直接 block | CLI 侧：缺配置文件 rc=2、缺必填字段 rc=2、命令红 rc=1 | 一致 |
| 健康检查默认只记录，`--strict-health` 才判红 | `ok = reachable or not strict_health`；实测默认端口关闭仍 `pass`，加 `--strict-health` 变 `block` rc=1 | 一致（实测见 §四） |

**口径需校准点**：`engine/coding/release_verification.py` 把「项目无 `.coding/local-deploy.json`」判为 `not_applicable` 且**不阻塞发货**（为了让既有项目与 speed-run 车道行为不变）。这与 D3「配置项缺失…门禁直接 block」字面相反——是同一条规则在 CLI 层（rc=2 硬拒）与发货层（降级放行）的两种执行口径，ADR 未记录这个分层。当前全盘 0 个配置实例，意味着该分层正实际生效：**所有项目目前都以 not_applicable 通过**。

### D4 回执可追溯 —— 基本一致

| 决策要求 | 实现 | 结论 |
|---|---|---|
| 落 `.coding/release-gate/<timestamp>.json` | 落 `<repo>/.coding/release-gate/YYYYMMDD-HHMMSS.json`，目录自动建 | 一致 |
| 记录配置路径、检查项、失败项、决定、启动/回滚命令 | 字段：`config`、`checks[]`、`failed`（计数）、`decision`、`deploy{start_cmd, healthcheck, rollback_cmd, note}` | 一致（失败项为计数 + `checks` 内逐项 `ok`，非独立数组） |
| 只写项目仓，不上传、不写共享数据库 | 默认只写仓内；无网络、无数据库调用 | 一致 |
| —（ADR 未提） | 额外写 `gate_version`、`checked_at`、`repo`、`target` | 实现更全，无冲突 |
| —（ADR 未提） | `--json <path>` 可另写一份到任意路径（可出仓）；`verify_cmd` 的 `stdout_tail`/`stderr_tail` 各保留末 4000 字进回执，未脱敏 | **两个未登记面**：出仓拷贝、回执可能含命令输出里的敏感串 |

## 三、差异汇总

**已一致（可视为 0040 该条已被实现覆盖）**：D1 全部、D3 四项、D4 三项、D2 的「不新设 G3」。

**实现比 ADR 更严/更全（建议回写 ADR，不阻塞）**：`name` 必填、`healthcheck.url` 与 `port` 必填、回执多四个元字段、G2 适配层多 `not_applicable` 与 `HEAD` 绑定语义。

**需要拍板的口径差（0040 若转 accepted 建议先补写）**：

1. **门禁卡点位置**：D2 写「`gate g2 approve` 之前」，实际卡在「发货 preflight」。二者安全效果接近（都拦在 git 副作用前），但「批准时一定有门禁回执」这句话在现状下不成立。
2. **缺配置的处理**：D3 字面 block，发货层实际 `not_applicable` 放行。要么改 ADR 记下分层，要么关掉降级。
3. **Deploy Gate 从未实跑**：全盘无 `.coding/local-deploy.json`，落点二只有代码与文案，没有使用证据。

## 三·五、成因溯源（2026-12-05 追加，只读取证）

取证手段：`git log` / `git blame` / `git show` 追三个文件的引入时点，对照 ADR-0040 原文、`scripts/local-release-gate.py` 的实现演进（自首版起 `git diff d9ef028 HEAD -- scripts/local-release-gate.py` **为空**，即脚本一字未改），以及引用 0040 的其它文档。

时间线（已核实）：

| 时点 | 提交/文件 | 发生了什么 |
|---|---|---|
| 2026-11-26 | `d9ef028` feat(ops): add local-first release gate | ADR-0040、`scripts/local-release-gate.py`、`scripts/local-release-gate-pointer.py` **同批诞生**。脚本此后未改 |
| 2026-12-03 | `d8c0006` feat(gate): wire local release verification into G2 | 新增 `engine/coding/release_verification.py`，并在 `cli.py` 的 `cmd_gate` 里 approve 之前调用：block 则 `_err` + `_save`，拒绝批准 G2。**此时实现与 D2 文字逐字一致** |
| 2026-12-03 | `handoff/20-plan/2026-12/2026-12-03-architecture-rereview-r1-r12-design.md` | R11 边界（康娜点名）：「**不得改变 G2 发货语义；必须保留速推自动过 G2 通道**」；同文记录 R11 因此延后 |
| 2026-12-04 | `be4e12e` feat: R1-R14 architecture repair run | 删掉 `cmd_gate` 里的门禁段，原位留注释「release preflight 只住 shipping.execute_ship，人工与 autopilot 共用」；改在 `shipping.execute_ship` 第 0 步 preflight 接入（`git blame` 显示 `shipping.py` 第 195、236–240 行全部属 `be4e12e`） |

### 差异一：门禁卡点从「g2 approve 之前」变成「发货 preflight」

**判定：本意已变，但未立新 ADR。**

- 不是实现偏离：`d8c0006` 一度与 D2 逐字对齐，说明当时的实现者按 ADR 写。
- 改变的理由有书面出处：12-03 复审定的 R11 边界要求「不得改变 G2 发货语义、保留速推自动过 G2 通道」。若按 D2 字面在 approve 前拦，红项会直接挡住 G2 批准 —— 既改了 G2 语义，也掐掉速推车道。修复 run 的解法是把门禁挪到发货前，覆盖人工与 autopilot 两条路径且不动 G2 批准。
- **体系当前认可的是 shipping 侧**，依据四条：① `cli.py` 现注释明写单点「只住 shipping.execute_ship，人工与 autopilot 共用」；② `engine/tests/test_shipping_effects.py` 断言红则拒发货；③ R11 边界晚于 ADR 且用词更硬；④ 门禁单点住家符合 `canon-dup` 的判据单点口径。

### 差异二：缺配置在接入层判 `not_applicable` 放行

**判定：决策缺口未补写（既非偏离，也非本意变更）。**

- 首版 `release_verification.py` 的模块 docstring 原话：「Missing deployment config is a non-blocking 'not_applicable' so existing projects and the speed-run G2 lane do not change behavior.」—— 降级是**显式设计意图**，不是疏漏；同批 `test_release_verification.py` 就带 `missing_config_is_not_applicable` 用例。
- ADR-0040 D3「配置项缺失或验证命令红，门禁直接 block」说的是**门禁脚本自身**，这一侧自 `d9ef028` 起就是缺配置/缺必填字段 `return 2`，**从未偏离**。
- 真正的缺口是：ADR 全文没有「接入层如何对待缺配置」这一层条款，而接入层是为「既有项目与速推车道行为不变」（与 R11 同一条约束）新加的一层。
- **体系当前认的是两层并存**：CLI 直跑 rc=2 硬拒 + 接入层 `not_applicable` 不阻塞发货。依据：① 首版 docstring 与用例是显式意图；② R11 边界要求保留速推通道；③ 全盘 0 个 `.coding/local-deploy.json`，若接入层按 D3 字面 block，所有项目发货会全断，与「不改既有行为」直接冲突。

### 差异三：Deploy Gate 从未实跑

**判定：本意如此，未偏离；只是尚无实证。**

- ADR D2 自己就写「当前脚本不自动启动/回滚服务，只检查与记录；真启动/回滚由人按配置执行」，脚本从 `d9ef028` 起只把 `start_cmd`/`rollback_cmd` 写进回执，从不执行 —— 与原文一致。
- 全盘递归 0 个 `.coding/local-deploy.json`，说明没有任何项目走到这一步。这是**使用证据空白**，不是 0040 失真。

### 共性根因

差异一与差异二**同源**：都产生于 2026-12-03 定下的 R11 边界（不得改 G2 发货语义、保留速推自动过 G2）。ADR-0040 写于 11-26，比这条边界早 7 天，而边界更硬且点名；实现按后订约束走，ADR 没回写。所以结论不是「实现跑偏」，而是**约束先后 + ADR 未回写**。

### 取向建议（只记录，不改 0040 正文）

| 差异 | 认可侧 | 若要回写 ADR，改哪句 |
|---|---|---|
| 一 | shipping 发货侧 | D2 落点一改为「在 `execute_ship` 发货前执行（人工与 autopilot 共用），红则不发货」 |
| 二 | 两层并存 | D3 补一句分层：「缺配置在接入层判 `not_applicable` 不阻塞发货以保留速推车道；CLI 直跑仍 rc=2」 |
| 三 | 原文即现状 | 不需改文字，只需在票面或 Consequences 登记「尚无实例」 |

## 四、实测读数（2026-12-05）

fixture 项目（临时目录，非仓内）：`healthcheck` 指向未监听端口 13579，`required_tools=["python"]`，一条 `verify_cmds`。

- 默认：`[本地发布门禁] pass：3/3 通过`，rc=0；`checks` = `healthcheck_tcp(True, ok=不严格) / tool:python / verify_cmd`
- 加 `--strict-health`：`block：2/3 通过`，rc=1，stderr 报 `healthcheck_tcp -> 127.0.0.1:13579 closed`
- 回执键：`gate_version / checked_at / repo / target / config / checks / failed / decision / deploy`
- 两次运行各落一份 `<stamp>.json`，同秒内不重名由 `%Y%m%d-%H%M%S` 保证（秒级同秒连跑会撞名覆盖，未加随机后缀）

## 五、给拍板的建议（不含动作）

1. 0040 的技术实现已覆盖 D1/D3/D4，D2 落点一已自动化且实测能拦；转 accepted 的主要缺口不在代码，而在**三处口径差需要 ADR 自己补一句话**。
2. 若要把 D2 字面变成事实，两条路：把 `release_verification.verify` 也挂到 `cmd_gate approve` 上（批准前即拦），或把 D2 措辞改成「发货前」。
3. 落点二（Deploy Gate）建议至少落一个 `.coding/local-deploy.json` 样本到真实项目，让回执有第一份真实发布记录，否则该落点始终只有设计没有证据。

## 六、复跑命令

```
python D:\kaikaikid\tools\kai-mode\scripts\local-release-gate.py --repo <项目> --target local
python D:\kaikaikid\tools\kai-mode\scripts\local-release-gate.py --repo <项目> --target local --strict-health
python -m pytest engine/tests/test_release_verification.py engine/tests/test_shipping_effects.py -q
```
*（内容由AI生成，仅供参考）*
*（内容由AI生成，仅供参考）*
