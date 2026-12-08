# 控制台空闲休眠与按需唤醒收编计划

> 日期：2026-12-08 ｜ 状态：计划，待施工 ｜ 看板：0056 ｜ 基线：`v0.53.0`（HEAD `a4dbcd1`，engine 0.7.0）
> 本文给下一棒直接照做；只定义范围、契约、任务与验收，不代替施工。

## 0. 一句话

把本地记忆栈从「嵌入模型常驻」改成「空闲休眠、首个请求按需唤醒」，控制台只做策略与观测；不做模型替换，不改 512 维向量契约，不动 Hindsight API 数据。

## 1. 背景与 WIP 资产

当前控制台是 `engine/memory/hindsight/memory_console.py`，代理是 `engine/memory/hindsight/llama_embed_proxy.py`。已有一版未收编 WIP，来自 0.53.0 发布前的工作区：

| 资产 | 位置 | 说明 |
|---|---|---|
| 控制台 WIP | stash 对象 `5fba5145f4c79c1a6ea408d2786fe7fc107c2d08` | `memory_console.py`，327 insertions／128 deletions |
| 代理 WIP | stash 对象 `730a305705c67d742c08e65807d455bf12e81a9f` | `llama_embed_proxy.py`，63 insertions |
| 更早控制台 WIP | stash 对象 `2a07e8ee86fffe574df6c53c0f7a5535a0c6fb4c` | 已被 `5fba514` 覆盖，不要用 |
| 旧控制台备份 | `D:\kaikaikid\data\kai-mode\archive\2026-12-08\memory_console.py.bak-20261208` | 只作对照 |
| stash 引用记录 | 同目录 `engine-wip-stash-ref.txt`、`console-idle-wip-stash-ref.txt`、`llama-wip-stash-ref.txt` | 含上面三个哈希 |

恢复方式（在新 worktree 里做，不要直接在 main 上 pop）：

```powershell
cd D:\kaikaikid\tools\kai-mode
git worktree add .worktrees/console-idle-wake v0.53.0
cd .worktrees/console-idle-wake
git stash apply 5fba514
git stash apply 730a305
```

应用前先停掉正在跑的 memory console／proxy（它们会持续回写文件，发布前就因此产生过 `.bak-idle` 与运行期脏件）；确认端口 8890／8891／8899 没有旧进程，再应用。冲突时用 `git show 5fba514:engine/memory/hindsight/memory_console.py` 对照，不硬覆盖当前版本。

## 2. 目标

1. 空闲休眠：无真实嵌入请求超过 `idle_minutes` 后，只停 8899 嵌入后端，保留 8890 代理与控制台。
2. 按需唤醒：休眠后的首个 `POST /v1/embeddings` 由代理请求控制台拉起后端，等待上限内返回 200；失败返回明确 503。
3. 控制台可控：可调 `idle_minutes`（0–1440，0＝不休眠）、`auto_wake`、`load_mmproj`；显示空闲秒数、请求数、唤醒数、后端状态。
4. 安全可集成：Magpie artifact 页面能调用本地控制台，但 CORS 不能是 `*`；只绑 `127.0.0.1`。
5. 可观测：状态接口给出 `asleep`／`waking`／`backend_up`／`idle_sec`／`limit_sec`，日志能追到一次唤醒的前因后果。

## 3. 非目标

- 不替换 embeddinggemma-2，不改 768→512 MRL 截断与 L2 归一化契约。
- 不改 Hindsight API 的库、表、向量维度或写入语义。
- 不做多模型并行、GPU 分片、模型热切换调度器。
- 不把控制台做成公网服务；不引入前端构建链。
- 不把空闲休眠放进 `start-memory.ps1` 的启动路径；先由控制台 watchdog 负责。

## 4. 运行拓扑与状态机

| 端口 | 服务 | 休眠时 |
|---|---|---|
| 8891 | 控制台 | 保持 |
| 8890 | 嵌入代理（OpenAI 兼容） | 保持 |
| 8899 | llama.cpp 嵌入后端 | 可被卸载 |
| 8888 | Hindsight API | 不受影响 |
| 8889 | 记忆审阅 UI | 不受影响 |

状态：`awake`（后端在）、`idle`（后端在且空闲计时中）、`asleep`（后端不在、代理在）、`waking`（代理已请求控制台拉起）、`error`（拉起失败／超时）。

不变量：

- 只有代理上报的**真实 embedding 请求**重置 idle；`/health`、`/_activity`、控制台轮询都不算。
- 同一时刻只允许一次 wake；并发首请求共享同一个唤醒结果，不能重复拉起 8899。
- watchdog 只在没有 in-flight embedding 请求时卸载；卸载与请求进入之间要有锁。
- `idle_minutes=0` 永不自动卸载；`auto_wake=false` 时休眠后首个请求直接 503，不自动拉起，但控制台手动唤醒仍可用。
- `load_mmproj` 只影响下一次后端启动，不热改当前进程；UI 必须写明「重启后生效」。

## 5. 文件级改动

### 5.1 `engine/memory/hindsight/memory_console.py`

- 设置持久化：`D:\kaikaikid\data\kai-mode\memory\console-settings.json`（WIP 已用 `dirname(LOG_DIR)`，保留）；写入用临时文件＋`os.replace` 原子替换；schema 版本字段 `schema: kai-console-settings/1`。
- 字段：`idle_minutes`（int 0–1440，默认 30）、`auto_wake`（bool，默认 true）、`load_mmproj`（bool，默认 true）、`active_model`（str/null，记住用户最后选择的嵌入模型）。
- `wake-embed`：使用 `active_model`，没有则用 `_default_embed_model()`；不能每次挑「models 目录第一个」，否则用户换模型后唤醒会换错。
- watchdog：启动后延迟 20s，每 15s 检查；读取代理 `/_activity`；`idle >= limit` 且 `active_requests == 0` 才停 8899；异常只记日志，不杀控制台。
- 控制台 API：`GET /api/status` 增加 `idle` 状态；`POST /api/action` 支持 `wake-embed`、`settings`、`start-backend`、`stop-backend`、`start-proxy`、`stop-proxy`、`start-api`、`stop-api`、`start-ui`、`stop-ui`、`restart-embed`、`set-model`、`memory-start`、`memory-stop`。
- CORS：删除 `Access-Control-Allow-Origin: *`；改为 `KAI_CONSOLE_ALLOWED_ORIGINS` 环境变量（逗号分隔），默认空；只对匹配的 `Origin` 回写该 origin，并加 `Vary: Origin`；`OPTIONS` 只对允许的 origin 返回 204。
- 可选鉴权：`KAI_CONSOLE_TOKEN` 存在时，`POST /api/action` 要求 `X-Kai-Token`；GET 状态可只读放行。没有 token 时仍只绑 127.0.0.1。
- UI：空闲策略下拉（0/10/15/30/60/120/240）、自动唤醒开关、mmproj 开关、空闲进度条、请求/唤醒计数、手动「唤醒」按钮；停止/重启按钮加确认，避免误停正在跑的请求。
- 删除或收敛 WIP 中「全栈重启」的隐式行为：重启前检查是否有 in-flight 请求；有则拒绝并提示。

### 5.2 `engine/memory/hindsight/llama_embed_proxy.py`

- `_STATE`：`last`、`count`、`waked`、`wake_last`、`active`（in-flight 计数）、`asleep`。
- `_touch()` 在请求开始时 `active += 1`、`last = now`、`count += 1`；请求结束（成功/失败）`active -= 1`；`/_activity` 返回 `idle`、`count`、`waked`、`wake_last`、`active`、`backend`。
- `wake_backend()`：只在 `backend_up()` 为假时触发；调用控制台 `POST /api/action {"action":"wake-embed"}`；等待 `WAKE_WAIT`（默认 45s）；失败返回 False。
- 并发：FastAPI 的 `async def embeddings` 里不要直接调用阻塞的 `urllib`＋`time.sleep`；改成同步 `def embeddings`（FastAPI 会放线程池）或在 `run_in_threadpool` 里调用 `wake_backend`；用 `threading.Lock` 做 single-flight，其他请求等待同一个 wake 结果。
- 失败：`wake_backend()` 失败返回 503，错误信息包含「backend asleep and could not be woken」；不要静默重试多次。
- `auto_wake=false`：代理在 `wake_backend()` 前先查控制台状态或本地设置；关闭时直接 503，不发起唤醒。实现上可由控制台在 `/_activity` 返回 `auto_wake`，代理读取；或代理请求控制台 `GET /api/status`，二选一，写入计划即可。
- 保持 `/v1/models`、`/health` 与 512 维返回形状不变；`/health` 不重置 idle。

### 5.3 测试

新增 `engine/tests/test_memory_console_idle.py`（或仓库现有 engine 测试目录约定）：

- settings：默认值、clamp 0–1440、非法值回落、原子写入。
- `idle_state`：asleep 判定（后端 down、代理 up）、`idle_minutes=0` 不睡、`auto_wake=false` 状态。
- `do_action("wake-embed")`：使用 `active_model`，不选错模型；后端已在时直接返回 ready。
- watchdog：idle 达标且 `active_requests=0` 才停；有 in-flight 不停。
- CORS：允许 origin 回写、拒绝未知 origin、`OPTIONS` 204、不再出现 `*`。

新增 `engine/tests/test_llama_embed_proxy_activity.py`：

- `_touch` 计数与 idle 重置；`/health` 不重置。
- `wake_backend` 成功/超时/控制台 500；single-flight 只发一次。
- `auto_wake=false` 返回 503；`active` 计数在成功/失败后归零。

## 6. API 契约

```text
GET  /api/status
  { ts, services[], health{}, gpu{}, active_embed_model, proxy_dim,
    idle: { minutes, auto_wake, load_mmproj, idle_sec, requests, waked,
            limit_sec, backend_up, asleep, waking, settings_file } }

GET  /api/models
  { models: [{file,path,size_gb,kind,mmproj}], active }

POST /api/action
  {"action":"settings","options":{"idle_minutes":30,"auto_wake":true,"load_mmproj":true}}
  {"action":"wake-embed"}
  {"action":"start-backend"|"stop-backend"|"start-proxy"|"stop-proxy"|
            "start-api"|"stop-api"|"start-ui"|"stop-ui"|"restart-embed"|"set-model"}
  -> {ok: bool, messages: [str]}

GET  /_activity   (proxy, 8890)
  {last, idle, count, waked, wake_last, active, backend}
```

`POST /v1/embeddings` 契约不变：200 返回 512 维；后端休眠且 `auto_wake=true` 时先唤醒再返回；唤醒失败返回 503，不返回半截向量。

## 7. 任务拆解

| 任务 | 做什么 | 验收 |
|---|---|---|
| T0 恢复 | 建 worktree，停旧进程，应用 `5fba514`＋`730a305`，记录冲突 | `git status` 只含预期改动；当前 0.53.0 基线可回退 |
| T1 设置层 | `console-settings.json`、schema、原子写、`active_model` | 单测覆盖 clamp／非法值／原子写；手改文件不崩 |
| T2 代理活动 | `_STATE`、`_touch`、`/_activity`、in-flight 计数 | 单测：真实请求重置、health 不重置、计数归零 |
| T3 唤醒链 | `wake-embed`、single-flight、超时、`auto_wake=false` | 并发 10 个首请求只拉起一次 8899；失败 503 |
| T4 控制台 | watchdog、`wake-embed`、设置 UI、空闲条、手动唤醒 | 1 分钟策略实测：8899 停、8890 在；首请求恢复 |
| T5 安全 | CORS allowlist、可选 token、localhost、动作白名单 | 未知 Origin 无 CORS；`*` 不再出现；OPTIONS 正确 |
| T6 测试 | 新增两组测试，跑 `doctor --tests repo`／`skills` | 全绿；新增测试在 CI 可跑 |
| T7 文档与版本 | 更新 README／runbook；engine 0.8.0、VERSION 0.54.0、CHANGELOG | `plugin-check --bump`、doctor、magpie check 全绿 |
| T8 发布 | `pre-apply-check` → tag → apply → 投影 | tag 远端回读；中央库/AGENTS 同步 |

## 8. 实测矩阵

1. 正常：idle=1 分钟，空闲 70s，8899 停、8890 在；发一条 embedding，2–5s 内 200，512 维。
2. 并发：空闲后同时发 10 条，全部 200，日志只有一次 wake。
3. 关闭自动唤醒：`auto_wake=false`，空闲后首请求 503，控制台手动「唤醒」后恢复。
4. mmproj：关掉 `load_mmproj` 重启，`nvidia-smi` 显存下降；纯文本检索仍 512 维。
5. 代理挂掉：控制台显示 proxy down；watchdog 不误停 8899；恢复代理后状态正常。
6. 控制台挂掉：代理首请求无法唤醒，返回 503；重启控制台后恢复。
7. 安全：未知 Origin 的 `OPTIONS` 不返回 CORS；`Access-Control-Allow-Origin` 不是 `*`。

## 9. 发布与回滚

- 版本：engine 0.8.0，kai-mode 0.54.0（由发布人确认；0.53.0 tag 不动）。
- 顺序：全量测试 → `plugin-check --bump` → `doctor` → `naming-audit` → `magpie-sync check` → `pre-apply-check` → tag → `magpie-sync apply` → `render-openbot --apply`。
- 回滚：代码回滚到 0.53.0；设置文件保留但可删（默认值会重建）；停 8899 后代理会 503，手动启动后端即恢复。不要删 Hindsight 数据。

## 10. 风险与待定

- **CORS 是最大风险**：WIP 的 `*` 必须删除；先实测 Magpie artifact 页面的真实 Origin，再定 allowlist。
- **冷启动延迟**：2–5 秒是正常；如果模型更大，45s 上限可能不够，需要按实测调整。
- **并发竞态**：WIP 的 watchdog 只看 idle，没有 in-flight 锁；收编必须补。
- **模型记忆**：WIP 的 `wake-embed` 不传 model，会落到默认模型；必须持久化 `active_model`。
- **进程所有权**：控制台、代理、后端可能由 `start-memory.ps1` 或手工启动；计划只改控制台 watchdog，不接管启动脚本。
- 待定：`auto_wake=false` 时是 503 还是排队等人工唤醒；建议 503＋明确文案，避免请求悬挂。

## 11. 交接读取顺序

1. 本文。
2. `git show 5fba514 -- engine/memory/hindsight/memory_console.py`。
3. `git show 730a305 -- engine/memory/hindsight/llama_embed_proxy.py`。
4. `D:\kaikaikid\data\kai-mode\archive\2026-12-08\memory_console.py.bak-20261208`（旧版对照）。
5. 看板 0056 卡与 `docs/design/2026-12-08-console-idle-wake-plan.md` 的回执。
