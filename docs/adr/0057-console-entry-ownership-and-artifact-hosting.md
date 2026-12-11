# 0057 控制台页面入口归属：只许 magpie artifacts 托管或 kai-studio 前端承载，禁第三种裸端口自建页

## Status

**accepted** —— 2026-12-11（团长拍板「控制台要么由 magpie artifacts 统管，要么统一走 kai-studio 前端」，起草当日收口）。

本 ADR 把「控制台页面从哪个地址打开」从口头约定升格为机械判据：**一个页面，两条合法路径，没有第三条**。
它不改 8891 的服务端逻辑，也不动 `memory_console.py` 的 API；钉的是「以后新写的控制台页面往哪儿放、旧的那份算什么身份」。

**与既有 ADR 的关系（影响分析，2026-12-11）**

| 既有条目 | 关系 | 处理 |
|---|---|---|
| ADR-0056 `D5 控制台与唤醒不改归属` | **并存，不取代** | D5 只定「8891 属本仓资产、启停走 `.vbs`／`start-memory.ps1`」，未定入口形态；本 ADR 在其上只叠加「入口归属」一层，D5 原文与 Status 一字不改 |
| ADR-0029 `D5`（Windows 子进程隐藏窗口） | **同名不同义，须区分** | 0029 的「控制台」＝ **console window（黑窗）**，管的是 `CREATE_NO_WINDOW`／`wscript //B`；本 ADR 的「控制台」＝ **页面入口（网页）**，管的是 URL 归属。两者互不覆盖，也不得互相援引当依据 |
| ADR-0016 `D1`（目录与文档单一真相） | 沿用 | 「入口归属」的正本只此一份，端口与进程事实仍在 `engine/memory/hindsight/README-静默启动与控制台.md` |

本 ADR **不取代任何已 accepted 条文**，按 `workflows/adr-lifecycle.md` ② 无冲突清单需补演变注的条目。

## Context

**问题起点**：团长问「记忆控制台为何不是 3425 的 artifact 地址」。查下来不是「地址坏了」，而是**同一份页面在两个地址上同时活着，且没有一个字说清哪个才算正主**：

- 3425 侧：`http://127.0.0.1:3425/a/rd5u47nokqchzmnfj2xgxbw7v4/` 正常返回 `kai-mode 记忆控制台` 页面（200，`text/html`，156,461 B），无需登录态；
- 8891 侧：`http://127.0.0.1:8891` 由 `memory_console.py` 实时渲染同一套面板，是真正在跑的服务本体。

两条地址都能开、都能用，文档里却没有一条说「哪个是入口、另一个算什么」。于是在仓里就出现了事实上的第三种形态——**裸端口自建 HTML 页**——既不受 artifact 版本托管，也不受前端构建管束，改一版就漂一版。这才是要定的事：**入口不能有两套默认，更不能有第三套。**

**事实基准（2026-12-11 只读实测，全部为本机原始输出）**

| 项 | 读数 |
|---|---|
| 3425 身份 | magpie 网关端口：进程 `magpie.exe`，PID 7164，版本 `0.1.6059`；`D:\kaikaikid\tools\magpie\data\gateway.json` = `{"addr":"127.0.0.1:3425","pid":7164,"serves":"app","version":"0.1.6059","started":"2026-12-10T05:30:55Z","host":"KKK-PC"}` |
| artifact 路由在线 | `GET /a/rd5u47nokqchzmnfj2xgxbw7v4/` → `200 OK`、`text/html; charset=utf-8`、`Content-Length: 156461`、页面标题 `kai-mode 记忆控制台`；**未带任何 Cookie／登录态**即成功 |
| 根路径语义 | `GET /` → `200 OK`、`application/json`、916 B，正文是网关 API 索引（`{"apis":["/v1/chat/completions","/v1/responses",…`），**不是页面** |
| 目录列表不开放 | `GET /a/` → `404 NotFound`、`application/json`、387 B |
| 响应体构成 | `156461 = 16620（磁盘 v6/index.html）+ 139824（magpie 注入的 page runtime 字符）`；runtime 尾部为 `…"version":6,"home":"/a/rd5u47nokqchzmnfj2xgxbw7v4/","origin":"http://127.0.0.1:3425"});`，其后紧跟 v6 原文 |
| 版本目录 | `D:\kaikaikid\tools\magpie\data\artifacts\rd5u47nokqchzmnfj2xgxbw7v4\`，共 **v1–v6 六版**；v6 `index.html` 16,620 B，更新于 **2026-12-10 17:02:27**（`meta.json` 1,376 B，`updated` 2026-12-10T09:02:27Z） |
| 页面内 API 指向 | v6 内仅一处本机地址：`var API='http://127.0.0.1:8891';`，紧邻注释原文 `// This page also runs inside the magpie artifact iframe (origin null), so never use relative URLs.` |
| 3425 的角色 | **只做外壳与版本托管，不代理数据接口**；页面数据始终直打 8891 |
| 活的控制台本体 | `engine/memory/hindsight/memory_console.py`（另有在途件 `D:\kaikaikid\tools\kai-console\console_wip.py`），监听 **8891**，`pythonw.exe` 拉起，计划任务 `\KaiConsole`（`Status: Running`）托管，随 `.vbs`／`start-memory.ps1` 静默启停 |
| 3425↔8891 唯一既有耦合 | `memory_console.py` 的 `_ALLOWED` CORS 白名单：默认值含 `"null"`（sandboxed iframe 的 `Origin`）、`http://127.0.0.1:8891`、`http://localhost:8891`、`http://127.0.0.1:3425`、`http://localhost:3425`；注释写明「panel 由自己的 origin 与 magpie artifact 页两处驱动」 |

**三个此前没有契约的问题**

1. **入口有两套默认**：3425 artifact 页与 8891 自渲染页内容同源、功能等价，谁也没被定为正主，交接时说不清「给用户的地址是哪个」。
2. **第三套形态无门禁**：任何脚本都能 `http.server` 起个端口吐 HTML，既无版本记录也无归属，删了没人知道，改了没人复核。0056 之后本仓已有能力再长出一个。
3. **artifact 是快照，源码是活体**：v6 是 2026-12-10 17:02 的拷贝，`memory_console.py` 之后每次改动都不会自动回写 artifact——不写清「改了源码必须重新发布」，下一个接手的人会以为 artifact 页就是最新版。

## Decision

### D1 入口只有两条合法路径，二选一，禁第三种

控制台页面入口**只能**是下列之一：

| 路径 | 形态 | 适用 |
|---|---|---|
| **A. magpie artifacts 托管** | 页面发布为 artifact，通过 `http://127.0.0.1:3425/a/<id>/` 打开；服务端只提供 API | 单页、轻量、无构建链、需要版本留档与本机私有的面板 |
| **B. kai-studio 前端承载** | 页面作为 kai-studio 前端的路由页，由该前端统一构建与发布 | 需要与创作域产品共用外壳、导航与设计系统，或页面规模超出单文件 |

**禁止**：新建裸端口自建 HTML 页（`http.server`／各自 `OpenBrowser` 到新端口）作为**长期**入口。
判定口径：一个页面若需长期给人打开，就必须落在 A 或 B；临时排障页允许存在，但须在使用后关闭进程、不得写进文档当入口、不得进开机自启。

### D2 现状登记：8891 记忆控制台为存量豁免，不得作为先例

8891（`memory_console.py`）**认定为存量豁免**，理由三条：它先于本条存在；它是嵌入侵入式开关与模型切换的唯一承载面（ADR-0056 D5）；它的启停已与 `.vbs`／`start-memory.ps1` 绑死，改宿主等于改启动链。

豁免**不是空白**，须登记在册：

| 存量入口 | 归属 | 状态 | 约束 |
|---|---|---|---|
| `http://127.0.0.1:8891`（`memory_console.py`） | 本仓，ADR-0056 D5 | **存量豁免**，保留 | ① 不得据此新增第二个裸端口页；② 后续改动若涉及页面形态，按 D5 判定顺序重新选择 A 或 B；③ 与 A 路 artifact 页并存时，artifact 页为「对外给人的地址」、8891 为「服务本体与回退地址」，两者必须同源同一份页面源码 |

**豁免有效期**：直到该控制台下一次「页面形态级」重做（不只是加个按钮）。届时不得再沿用 8891 直开作为默认入口，须落到 A 或 B。

### D3 走 magpie artifacts（A 路）的硬约束

1. **页面内 API 一律绝对地址**。artifact 页运行在 sandboxed iframe 中，`Origin` 为 `null`、相对路径不可靠——v6 的 `var API='http://127.0.0.1:8891'` 与注释「never use relative URLs」是本条的既有正本，新页面照抄该写法：**API 基址写全 `http://127.0.0.1:<port>`，不得用 `location.origin` 或相对路径拼接**。
2. **改了源码必须重新发布最新版本**。artifact 是**快照**，不是软链：`memory_console.py` 或页面源改动后未重新发布，则 artifact 页停留在旧版（当前 v6 定格于 2026-12-10 17:02:27），构成**快照漂移**。发布口径：每次改动页面即发布新版本号，不覆盖旧版（保留 v1–vN 全线可回溯）；发布后必须打开 `/a/<id>/` 核对页面标题与一处新改动，读数回填本 ADR 验证节。
3. **CORS 白名单同步登记**。页面能跨源打 8891，靠的是 `memory_console.py` 的 `_ALLOWED` 显式列 `"null"` 与 `http://127.0.0.1:3425`。新增／变更 artifact 页时，须同步核对这两项仍在白名单内（或用 `KAI_CONSOLE_ALLOWED_ORIGINS` 显式覆盖），**不得为了让页面跑通改成 `*`**——`ALLOW_ANY` 在本机回环之外的场景等于开门。
4. **3425 只托管外壳，不得演变成反向代理**。数据接口始终由服务端（现为 8891）直供；若将来让 3425 代转 API，属于变更接口路径，须另开 ADR，不在本条授权范围内。

### D4 走 kai-studio 前端（B 路）的硬约束

1. **页面归 kai-studio 统一承载**：控制台页面作为 kai-studio 前端的路由页存在，构建、样式、导航、发布全走该前端一套链，不得在 kai-mode 仓内另存一份并行 HTML。
2. **服务端只暴露 API**：kai-mode 侧（及任何服务端）**不再各自出 HTML**，只提供 HTTP API 与静态资源接口；页面渲染责任全在 kai-studio 前端。ADR-0056 D2「8890 唯一入口」的同类思想在此处复用：**一个面只留一个入口，其余角色只出数据**。
3. **落地前提**：kai-studio 当前仍是空壳（`docs/projects-index.md`：`tools/kai-studio`／「仅完成版本仓初始化，工作树为空」／「未装」／「空壳」）。因此 B 路**现在是可选但不可用**——选它即意味着先完成 kai-studio 前端建设，控制台页面的迁移作为该建设的验收项之一，不得「先在前端占位、页面继续留在 8891」。

### D5 新增控制台前的判定顺序与登记要求

任何新控制台（含现役控制台的页面级重做）动工前，按此顺序判，**判到哪条就在哪条停**：

1. **能否并进现有入口**？能（只是加面板／加开关）→ 并进 8891 现有页面，不新建入口，不做新页面。
2. **是否单页轻量、无构建链**？是 → 走 **A 路**（magpie artifacts），按 D3 三条硬约束执行。
3. **是否需与创作域产品共用外壳／导航／设计系统，或超出单文件规模**？是 → 走 **B 路**（kai-studio 前端），按 D4 执行，并等 kai-studio 前端就绪。
4. **都不满足** → 说明这不该是页面，回到需求层重判；**不得**以「先起个端口凑合用」开路。

**登记要求**（新增入口当轮必须同时完成，缺一即视为未落地）：

- 入口地址、托管方（A 或 B）、监听端口、启动方式、CORS 白名单项，写进对应子系统 README（现役：`engine/memory/hindsight/README-静默启动与控制台.md`）的端口／入口表；
- 若涉及新端口或新托管面，按 ADR-0016 D1 在 `docs/projects-index.md` 登记归属，不另建清单；
- 本 ADR 的 D2 存量登记表同步增行（存量豁免只此一份，不扩散）。

## Consequences

- **入口只有一个默认答案**：给人看的地址是 artifact（A）或 kai-studio 页（B），8891 退回「服务本体＋回退地址」，不再出现「两个都是入口」的扯皮。
- **快照漂移变成可查的欠账**：artifact 是拷贝这一事实被写死在 D3-2，改源码不重新发布即为违规，交接时一句话就能核对（比对 v6 时间戳与源码 mtime）。
- **代价：多一道发布动作**。A 路每次改页面都要重新发布一版 artifact，比「改完文件刷新浏览器」多几步；这是用摩擦换可回溯，有意为之。
- **代价：B 路当前不可用**。kai-studio 是空壳，选 B 等于押一条尚未建成的前端链；因此近期实际只走 A，B 保持为已定但待建的方向。
- **风险：8891 的存量豁免可能变成惯性**。D2 已设「页面形态级重做即失效」的到期条款；若重做时仍以「先留着」了事，即为违反本条。

## Alternatives

| 方案 | 否决理由 |
|---|---|
| 两个地址都保留，文档并列写「任选其一」 | 等于没有入口归属，正是本轮问题的成因；地址漂移与版本漂移都无从追责 |
| 把 3425 改成反向代理，统一在 3425 出页面与 API | 3425 是 magpie 网关，职责是模型 API 与 artifact 托管；代转业务 API 会把「谁的接口」搅浑，且需重定 CORS 与失败语义，属另开 ADR 的变更 |
| 由 kai-mode 自建一个「正式」前端来承载控制台 | 造第二个前端即第三套形态；控制台页面不需要独立构建链，A 路已覆盖单页场景 |
| 把 artifact 目录软链到仓内源码，改源码即生效 | 摧毁版本留档（v1–v6 的价值就是可回溯），且 magpie 的发布模型是快照不是软链，改目录结构等于改网关契约 |
| 直接废弃 8891，全面转 artifact | 嵌入侵入式开关与模型切换依赖 8891 的同源调用与进程内状态（ADR-0056 D5），且 artifact 页本身仍要打 8891；废弃等于先改嵌入链，超出本条范围 |

## 验证

2026-12-11 只读实测（判定本条时的读数，均为原始输出）：

- **artifact 页在线**：`GET http://127.0.0.1:3425/a/rd5u47nokqchzmnfj2xgxbw7v4/` → `200 OK`、`text/html; charset=utf-8`、`Content-Length: 156461`、标题 `kai-mode 记忆控制台`；无登录态。
- **根路径与目录**：`GET /` → `200 OK`、`application/json`、916 B（API 索引）；`GET /a/` → `404 NotFound`、`application/json`、387 B。
- **体积对账**：`156461 = 16620 + 139824`（磁盘 v6 正文 + magpie 注入 runtime），runtime 尾部 `"version":6,"home":"/a/rd5u47nokqchzmnfj2xgxbw7v4/","origin":"http://127.0.0.1:3425"` 可在响应体中逐字命中。
- **版本留档**：`data\artifacts\rd5u47nokqchzmnfj2xgxbw7v4\` 下 v1–v6 六版齐全，v6 `index.html` 16,620 B，mtime `2026-12-10 17:02:27`；`meta.json` `versions` 6 条一致。
- **页面 API 指向**：v6 内本机地址仅 `http://127.0.0.1:8891` 一处，注释 `// This page also runs inside the magpie artifact iframe (origin null), so never use relative URLs.` 在位。
- **网关身份**：`data\gateway.json` = `{"addr":"127.0.0.1:3425","pid":7164,"serves":"app","version":"0.1.6059",…}`；`magpie.exe` 版本 `0.1.6059`，119,681,024 B。
- **服务本体**：`memory_console.py` 监听 8891；计划任务 `\KaiConsole` 查询回 `Status: Running`；`_ALLOWED` 默认含 `"null"`／`8891`（127.0.0.1 与 localhost）／`3425`（127.0.0.1 与 localhost）。
- **索引与门禁**：`python scripts/gen-adr-index.py` 生成后 `--check` 通过（本 ADR 入册，编号连续至 0057）；`doctor` 的 `adr-index` 项绿（读数见当轮提交记录）。

## 待办（有条件触发，不是欠账）

| 触发条件 | 动作 |
|---|---|
| 8891 控制台发生「页面形态级」重做 | 按 D5 重判 A／B，D2 豁免即失效；重做前不得默认继续直开 8891 |
| 页面源改动 | 按 D3-2 重新发布 artifact 新版本，并回填验证节时间戳与字节数 |
| kai-studio 前端建设启动 | 把「控制台页面迁入 B 路」列为验收项，按 D4-3 要求先建成再迁，不占位 |
| 任何人想新增裸端口页 | 命中 D1 禁止条款，须先回 D5 判定顺序；不得以「临时」为名长期留存 |
