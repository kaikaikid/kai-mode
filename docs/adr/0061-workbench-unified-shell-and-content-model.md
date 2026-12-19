# 0061 工作台统一框架：单一外壳、原生内容、现场页分级

> 路径约定：本文路径相对本仓根；工作台工程根为 `src/workbench-astryx/`。

## Status

**accepted** — 2026-12-16。框架与样例页同批落地，非提案。

## 事实基准（2026-12-15/16 实测）

| 项 | 实测值 |
| --- | --- |
| 旧工作台线上版本 | `i5fidc6ilfpvj4ril6q6ogd4wm` v5（1,863,439 B，`dist-final` 与 v5 同哈希 `18B0123E…`） |
| 线上原文 | 2,003,280 B（magpie 注入运行时脚本，比本体多约 140 KB） |
| 旧工程 | `D:\kaikaikid\tools\kai-workbench-astryx`，无 `.git`，三套外壳并存（`final`/`final-shell`/`final-dual`） |
| 旧页面 | 13 页，6 页是独立 artifact 或进程挂载，3 个整页 iframe |
| 真源 | `registry.json`（技能 44 / 插件 7，core 23）＋ `ui/pages.json`（13 导航项 / 7 挂载入口） |
| 页面是否消费真源 | 否：`registry.json` 在 v5 中 0 命中 |
| magpie 沙箱 | 线上页在无 `allow-same-origin` 的 iframe 中运行；`localStorage` 抛 SecurityError（实测） |
| 记忆控制台 | 有 `/api/status`、`/api/models`（GET）与 `/api/action`（POST，需 `X-Kai-Token`，沙箱页拿不到） |
| 中控台 | 由 `console/sections/*.py` 生成单文件，非移植即完成 |
| 看板 | `boards/kai-mode/board.json` 当前被占用读不了（Access denied），`board.db` 可读 |

## 问题

1. **页面套页面**：整页 iframe 把自带导航、顶栏、主题切换的完整应用塞进内容区，外层只能再套一层壳。
2. **导航三处重复**：左导航、内嵌页导航、右监视器各有一份跳转。
3. **风格无统一**：手册体、结构体、控制台深色体混排，没有共同的设计语言。
4. **无内容模型**：每页源码各写各的数字和布局，改一处漏多处。
5. **无发布纪律**：人工复制发布，无溯源、无门禁、无回滚点。

## Decision

### D1 单一外壳

全站只有一个外壳 `src/workbench-astryx/src/shell.tsx`：astryx `AppShell` ＋ 左 `SideNav` ＋ 顶 `TopNav` ＋ 中 `LayoutContent` ＋ 右信息栏。页面组件不自带导航、顶栏或主题切换。

### D2 内容用 TSX ＋ 共享区块，不另立 JSON 规格

页面是用共享区块组件（`src/workbench-astryx/src/ui/blocks.tsx`：页头、区块、提示条、键值表、步骤、代码、折叠、入口卡）写成的 TSX。理由：单人维护、单一渲染器，JSON 规格只会多一层转换。旧的 page-spec 继续服务旧链，不并行第二套。

### D3 导航唯一，两层，4 组

分组为「上手 / 日常 / 能力 / 现场」。「遇到问题」不进导航，由顶栏帮助入口进入。页面数超过 25 个再考虑第三层。

### D4 现场页分级，不做整页内嵌

| 现场页 | 首期做法 | 后续 |
| --- | --- | --- |
| 结构快照 | 原生四层图 ＋ 完整快照外链（2026-12-16 已做） | 需要逐节点细节时再取图区 |
| 记忆控制台 | 原生完整迁移（2026-12-18，已落地，见 D4b） | — |
| 中控台 | 入口卡新标签打开 | 按需把区块重写为原生内容 |
| 看板 | 入口卡新标签打开 | 读 `board.db` 或修复 `board.json` 权限后原生渲染 |

### D4a 页面去重为 10 页（2026-12-17 追加）

按团长过目的线框 v2 与「一壳多页」口径，旧 14 个视图去重为 **10 页 = 9 个导航页 ＋ 1 个顶栏帮助页**：

| 合并后（导航项） | 合并自 | 落点 |
| --- | --- | --- |
| 总览 | 这是什么 | `what` → `DashboardPage` |
| 上手 | 装好它 | `install` → `InstallPage` |
| 使用 | 开票与施工 ＋ 看进度 | `tickets` → `UsagePage` |
| 创作与其它 | 创作体系 ＋ 其他能力 | `studio` → `CreationPage` |
| 技能与插件 | 技能速查 ＋ 插件与装配 | `skills` → `SkillsPluginsPage` |
| 造 agent | 造 agent 输入卡 | `make-agent-input` → `MakeAgentPage` |
| 结构 | 结构快照 | `structure` → `StructurePage` |
| 记忆 | 记忆控制台 | `console` → `MemoryConsolePage` |
| 看板与中控 | 看板 ＋ 中控台 | `board` → `BoardControlPage` |
| 遇到问题（顶栏） | 排障 | `troubleshoot` → `TroubleshootPage` |

合并页首段给 H1（合并后的页名），旧页正文作为同页的二级段落（`PageTitle embedded`），不丢内容。旧 id（`progress`、`others`、`plugins`、`console-center`）在 `pages/index.tsx` 里保留别名指向合并页，深链接不死。工作台导航标签在 `src/workbench-astryx/src/nav.ts` 覆盖为短名；`ui/pages.json` 仍是手册导航真源，本轮未改其条目结构。

### D4b 记忆控制台完整迁移到工作台（2026-12-18 追加，团长令：赶紧完整迁移）

D4 原定「写操作留在原页」作废。原 8891 控制台页的全部区块与写操作原生进 `MemoryConsolePage`：一键操作（全栈启停/重启、唤醒、打开目录、开机自启）、服务开关（逐服务启停）、模型开关与休眠（嵌入模型选择/加载/重启/停止、休眠时长、自动唤醒、多模态投影开关）、对话后端 8080（模型选择、上下文、启停/重启、投影开关）、「为什么有两个嵌入模型？」、任务进度盒、GPU 与记忆库计数；内嵌 iframe 区删除，只留新标签打开原页的兜底链接。

关键裁决是令牌：写动作仍须 `X-Kai-Token`，令牌不进仓、不再只靠同源页注入。8891 新增 `GET /api/action-token`，只对既有 CORS 白名单 Origin（沙箱 `null` / 8891 自身 / magpie 3425）下发，无 Origin 的本机进程可取（本来就能读令牌文件），白名单外站点 403 且响应不含令牌；`/api/action` 本身的令牌校验不变。危险动作沿用原页两段式确认与「再点一次强制」语义。

### D4c 结构页彻底收口：只保留工作台一个活入口（2026-12-19 追加，团长令：彻底收口迁移只保留一个统一的）

D4 原定「原生四层图 ＋ 完整快照外链」作废。结构页的完整内容（场景／角色／装配／工具／打包／fleet／记忆／数字与正本）已原生在工作台 `StructurePage` 内，构建期由 `gen-data`／`gen-structure` 从真源生成；唯一活入口为工作台 artifact `i5fidc6ilfpvj4ril6q6ogd4wm` 的 `#page-structure`。旧结构快照 artifact `dz7lr27xqsanj2vpmwoje7g6fi` 退役为跳转页（指向工作台结构页）；`ui/pages.json` 的 structure 条目 artifact 改指工作台，`ui/dist/structure-entry.html` 壳页同步改指。本地生成器 `scripts/build_kai_mode_map.py` 保留为离线导出工具，不再发布独立活页。手册页内嵌的 `KAI_PAGES` 注册表副本须随手册链重建刷新，doctor 复验（fact-sync／page 项）。

### D5 信息栏只在有可操作信息时出现

右栏不再重复正文的标题与 artifact 信息；只放来源、注意事项、打开原页、刷新状态这类正文没有的内容，没有就折叠。

### D6 数据来自真源

`scripts/gen-data.mjs` 在构建期读 `registry.json` 与 `ui/pages.json` 生成 `src/workbench-astryx/src/data/generated.ts`；页面不写死技能数、插件数、页数。生成物不含当前时间，同一真源两次构建字节一致（实测 `98913F0A…`）。

### D7 发布与刷新

- 发布：`node scripts/publish.mjs`＝构建 → 写 `contentHash/sourceCommit/builtAt` → 经 magpie MCP（`http://127.0.0.1:3425/mcp/magpie/hub`）发布 → 回读。
- 刷新：页面内被动刷新（HEAD 自身地址）＋ 顶栏手动刷新按钮；后台 30 分钟低频守护（启动项 VBS 拉起，单实例锁，哈希不变跳过，`refresh-watch.pause` 暂停）。
- 工程跟随 kai-mode，不单独建仓。

## 后果

- 正面：导航只有一处；每页只关心内容；数字只有真源；发布可重放。
- 代价：中区不再直接使用现场应用的完整交互，首期靠新标签打开；接深要逐页做。
- 待办：kai 主题从 `ui/tokens.css` 派生（当前用 astryx neutral）；发布脚本加干净树门禁；启动项改为 PATH 查找 node；剪贴板在沙箱内的兜底需实测。

### #172 执行记录（2026-12-20 追加，t1 验收后 t2 核验退役）

- t1（基线 `d6e94e4` 上 18 文件：手册 14 页＋`ui/artifacts` 4 份 spec，47 增／47 删）已终审 accept 并落判词，本票未回退、未改其内容。
- AC3：`grep -rn "BOARD_ARTIFACT\|LEGACY\|/a/\${" src/workbench-astryx/src/pages` 零命中（退出码 1）；在 `src/workbench-astryx` 跑 `node scripts/publish.mjs --dry` 退出码 0（`0264c17624d580e1… 1400840 B commit=d6e94e4`；工作树缺依赖时按 windows-worktree 规范以 junction 接主检出同包 `node_modules`，构建期回写的三份生成数据漂移已还原不入本票）；构建产物 `dist/index.html` 中完整旧快照 id 计数 0，省略写法 `dz7lr27…` 计数 1（出处：结构条目退役说明经生成数据带入，正文「旧结构快照 artifact dz7lr27… 已退役跳转」，不计完整 id）。
- AC4：回读旧结构快照 artifact 时为 v345 完整快照（标题无退役标记，已被他会话重发覆盖）；已用仅含退役说明＋普通工作台链接的页面重发为 v346，回读标题为「【已退役】kai-mode 结构快照已迁入工作台」，正文首段为旧地址已退役、不再更新、请从左栏进入工作台；正文不含「kai-mode 四层 + 运行面」，无自动跳转脚本与元刷新。
- AC5：`python scripts/plugin-check.py --bump` 退出码 0（7 插件／70 技能／0 红），仅 `manifests/plugins.lock.json` 变化（4 增／6 删）；`python scripts/doctor.py` 读数 73 项、绿 65、红 3、跳过 5、结论红（rc=1）：`ui-registry`／`fact-sync`／`plugin-manifest` 绿，`sync-alignment` 跳过（提交前无对齐状态，提交后由钩子生成，本票禁止提交）；红项三条——`openbot-projection`（四个角色投影指纹落后于正本）、`output-contract`（install drift：`skills/gold/SKILL.md`）、`board-reconcile`（issue 有卡无 173 张）——均不在 #172 范围，未顺手修。
- AC6：`git diff -U0` 新增行中页内锚点跳转串计数 0，自动跳转脚本与元刷新零命中。
- 终审返工记录（2026-12-20）：t2 终审判 return，唯一缺陷为 AC4——v346 退役页回读后被外部手工重发会话再次覆盖为 v347 完整快照（标题无退役标记、正文含四层主标题），上行 AC4 的 v346 读数自此刻起仅为历史时点读数，不再是当前断言。返工已重发退役说明页为 v348（标题「【已退役】kai-mode 结构快照已迁入工作台」，仅退役说明＋普通工作台链接，无自动跳转），并回读确认；外部重发会话仍活跃，再次覆盖则须按同法重发并以回读时点为准。

