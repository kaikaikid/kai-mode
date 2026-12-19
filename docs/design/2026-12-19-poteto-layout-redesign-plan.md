# 土豆姐式布局改造设计（定案版 v2，2026-12-19）

> 团长 2026-12-19 定：彻底改成土豆姐（pstack）那种布局，保证触发稳定；**Q1 已答：删壳扁平**——warrior／druid／hunter／paladin 退役归档，不建 `warlock`、不建 `bard`，域只做 `domain` 字段标签，`gold` 单入口路由到 playbook 或技能；**本体 58 件**（现名留件 57 ＋ 合并后继 `writing-materials` 1；Q6 定 implement＋implement-spec、to-spec＋writing-plans 两组合并，与 R3 同走）；**不分仓库**，应用层同仓 `apps/skills/` 分文件夹（规范见 `docs/design/2026-12-19-folder-layout-and-skill-intake-spec.md`）；子代理不新增类型，只补任务卡首行纪律。本件是设计稿，未执行。

## 一、pstack 的骨架（本地快照 `tools/pstack` 实读）

- `skills/poteto-mode/SKILL.md`（161 行，`disable-model-invocation: true`）：唯一手动入口路由。正文三块：Non-negotiables（触发规则）＋ Principles（原则索引）＋ Playbooks（剧本索引）。
- **路由有两个出口**：Non-negotiables 里一部分条目指向 playbook（如「PR 状态 → Babysit playbook」「要合并一串绿灯 PR → Shipping playbook」）；另一部分直接指向某件技能（如「非平凡改动 → the how skill」「跨函数边界 → the architect skill」「并行扇出 → swarm」「散文表面 → unslop」「技术文档 → technical-writing」「基准测量 → benchmark-checklist」）。任务没匹配上任何固定剧本，就由第二条出口直接触发技能。
- `skills/poteto-mode/playbooks/*.md`（23 份）：步骤剧本，不是技能、不计数；步骤里再按名调技能。
- `skills/` 下 56 件平铺技能：32 件方法技能 ＋ 24 件 `principle-*` 原则条目；另有 `agents/`、`docs/`、`automations/`、`scripts/`，都不算技能。她没有职业壳、没有领域层。

## 二、我们的目标布局（定案：单入口 ＋ playbooks ＋ 平铺技能）

```mermaid
flowchart TB
  U["团长一句话 / 点名某技能"] --> G["gold 唯一入口路由技能<br/>正文只留：触发规则 + 原则索引 + playbook 索引"]
  G -->|"出口① 匹配到固定流程"| PB["skills/gold/playbooks/*.md<br/>步骤剧本，不是技能，不进 registry，不计数"]
  PB -->|"步骤里写路径 skills/name/SKILL.md"| SK
  G -->|"出口② 没匹配到剧本 → 直接指向某件技能（按路径读）"| SK["skills/ 本体方法技能 58 件（平铺）<br/>每件只带一个 domain 标签"]
  G -.->|"出口③ 都不匹配：不硬套流程，直接回答或做普通任务"| O
  U -.->|"点名或模型自选（自动发现档）不经 gold"| SK
  SK --> O["产出：代码 / ADR / 判词 / 文档"]
  R["principles 单件（不拆 principle-*）"] -. 被引用 .-> SK
  APP["apps/skills/ 本部署专属 12 件：人格·看板·界面·记忆运行时"] -. 配置/脚本/钩子装载，不算本体 .-> SYS["本机运行"]
```

与现状的差别：

| 面 | 现在 | 改后 |
|---|---|---|
| 入口 | `gold`（281 行，流程步骤全写正文）＋四域壳 | `gold` 一件入口路由，正文瘦成路由表；流程步骤搬进 playbooks；**两个出口都保留**：剧本匹配 ＋ 直接触发技能，外加都不匹配时的兜底 |
| 域壳／职业 | 战士／德鲁伊／猎人／圣骑士四件域壳 | **删壳扁平（Q1 定）**：四件退役归档，不建 `warlock`、不建 `bard`；域只做 `domain` 字段标签（planning／coding／design／ops／governance／general），不设门牌、不做路由层 |
| 剧本层 | 无 | `skills/gold/playbooks/`，首批 10 本，不是技能、不计数 |
| 原则件 | `principles` 单件（七条＋references） | 保持单件，不拆 24 件 `principle-*` |
| 触发档 | 自动 66／显式 21 混在 87 里 | 常用件留自动发现（模型可自选，不经 gold 直接触发）；窄场景降显式；gold 路由表与 playbook 用路径激活 |
| 应用层 | 12 件混在 `skills/` | 同仓迁到 `apps/skills/`，`layer: app`，不算本体 58 |

数量账：现名留件 57 ＋ 合并后继 `writing-materials` 1 ＝ **本体 58 件**；合并吸收 8（已定 6＋Q6 两组各减 1）；清退 10（`ask-matt`＋5 件无人用 fork＋四件域壳 warrior／druid／hunter／paladin）；移应用层 12（进 `apps/skills/`）。57＋8＋10＋12＝87，与现登记册对得上。

## 三、`gold` 路由技能怎么改（两个出口都要写）

像 `poteto-mode` 那样，`skills/gold/SKILL.md` 只留四块，控制在 100 行以内：

1. **何时进场（触发规则）**：按任务类型一行一条，**每条目标只有两种：读某本 playbook，或直接读某件技能路径**。
   - 出口① 剧本类示例：「修 bug／线上异常 → 读 `playbooks/bug-fix.md`」「新功能、小改动施工 → `playbooks/feature.md`」「大活、方向未定、跨域、先出方案 → `playbooks/plan-first.md`」「盘问并落 ADR／术语 → `playbooks/write-adr.md`」「发布与全面同步 → `playbooks/ship.md`」。
   - 出口② 直接触发类示例（没匹配上剧本时用）：「只想把一件事问清楚 → 读 `skills/grilling/SKILL.md`」「要审一段 diff → `skills/code-review/SKILL.md`」「只要术语与 ADR 格式 → `skills/domain-modeling/SKILL.md`」「要给旧代码补回归测试 → `skills/tdd/SKILL.md`」「要拆票 → `skills/to-tickets/SKILL.md`」「只想追这段设计为什么这样 → `skills/why/SKILL.md`」。直接触发条目与剧本类条目一样写唯一触发词，指向真实存在的 `skills/<名>/SKILL.md` 路径。
   - 出口③ 都不匹配：明写「不硬套流程：简单问答、闲聊、一次性小活直接做或直接答，不读任何剧本」。
2. **原则索引**：指向 `skills/principles/SKILL.md` 与 gold 的 `references/`，不复述判据。
3. **playbook 索引**：一张表列全 playbooks 文件名＋一句话用途。
4. **收口**：每本 playbook 自带回报格式；路由本身不施工。

除 gold 路由表之外，**第二条直接触发通道不经过 gold**：自动发现档技能（常用件）模型可自选，用户点名任何技能（含显式档）时直接按路径读 `skills/<名>/SKILL.md`。显式档技能模型不自动发现，但 gold 出口②、playbook 步骤与用户点名三条路径都能按路径调到它。

首批 playbook 建议（名字可调）：

| playbook | 接什么活 | 步骤里点名的方法技能（按路径） |
|---|---|---|
| bug-fix.md | 修 bug、线上异常 | diagnosing-bugs、tdd、code-review、final-review |
| feature.md | 新功能、小改动施工 | staff（拆解）、implement／implement-spec、tdd、code-review、final-review |
| plan-first.md | 大活、方向未定、跨域、先出方案 | grilling、sharpen、staff、to-spec、to-tickets、writing-plans、wayfinder |
| write-adr.md | 盘问并落 ADR／术语 | grill-with-docs、domain-modeling、principles（三门槛） |
| investigation.md | 查事实、追动机、调研 | research、why、how、improve-codebase-architecture |
| refactor.md | 重构、架构深化 | codebase-design、improve-codebase-architecture、tdd、code-review |
| design.md | 界面、图解、无障碍审查 | design-critique、diagram-design、accessibility-audit、design-handoff |
| ops.md | 事故止损、运维手册 | incident-response、runbook |
| ship.md | 发布、全面同步 | kai-mode-sync、upgrade-kai-mode、set-kai-mode |
| audit.md | 治理体检、语义审计 | harness-audit、paladin、priest、security-review-desk |

playbook 写法：一句话立场 → 编号步骤（每步写清读哪个 `skills/<名>/SKILL.md`、产出什么）→ 回报格式。playbooks 是文档，归 gold 目录维护，不进 registry、不占技能数。删壳后没有域门牌可调，域只是技能登记里的 `domain` 标签（供索引、统计、挑技能用）；任务分派只走 gold 路由表的两类出口。

## 四、触发稳定性怎么保证（五层，含直接触发）

土豆姐靠 `/poteto-mode` 斜杠命令手动点火；OpenBot 聊天里没有给技能注册斜杠命令的入口（12-18 实测：`grill-with-docs` 是显式手动件，团长点名时模型没进盘问分支）。所以稳定性不能照抄「靠人敲命令」，要分五层钉：

| 层 | 机制 | 防的是什么 |
|---|---|---|
| L1 常驻入口约定 | 在 `adapters/openbot/agents/*.md` 角色正本加一条并投影到每个 agent 的 `AGENTS.md`：**「默认入口：用户提出要做的任务，先读 `skills/gold/SKILL.md`，按路由表选 playbook 或技能；没匹配上剧本就直接按出口②或直接答；用户点名某技能时，直接按路径读 `skills/<名>/SKILL.md`。」** AGENTS.md 每次会话必注入 | 入口不被触发、点名手动件不加载、直接触发通道被忘掉 |
| L2 路由表短而唯一，两个出口都在 | gold 正文只留路由表；每条触发词唯一；每条目标只能是存在的 playbook 路径或 `skills/<名>/SKILL.md` 路径；剧本类条目和直接触发类条目分区写；明写「都不匹配 → 不硬套流程」 | 模型挑错、撞词、把没匹配的任务硬塞进剧本或干脆不动 |
| L3 按路径激活 | playbook 每步与 gold 出口②都写相对路径 `skills/<名>/SKILL.md`；按路径读不受 `disable-model-invocation` 限制（`SKILL-MECHANICS.md:9-10`） | 显式档技能在剧本或出口②里调不到 |
| L4 档位纪律：直接触发不能死 | 常用件留自动发现档（gold、principles、diagnosing-bugs、code-review、tdd、grilling、domain-modeling 等），模型可自选、用户可点名，不经 gold 也能直接触发；只有窄、低频、一次性件降显式档（`disable-model-invocation: true`），它们由 gold 出口②、playbook 路径或用户点名触发；不批量翻开关 | 把全部技能都降成显式导致「没匹配上剧本就什么都触发不了」 |
| L5 机器门禁 | doctor 新增 `route-integrity`：gold 路由表（含出口②直接条目）与每本 playbook 引用的技能路径都存在；playbooks 目录每份 md 都被 gold 索引、无孤儿；自动档技能触发词／命令不重复（撞词检测）；workflow 节点点名的技能路径存在。配测试 | 路由表腐烂、路径断链、撞词复发、直接触发条目写空 |

L5 把「触发稳不稳」从口头约定变成每次 doctor 都量的读数；L1 解决入口，L2 解决两条出口与兜底，L3 解决步骤与出口②的调用，L4 解决常驻清单长度又不掐死直接触发。

删壳后壳与叶件的撞词（warrior 对 implement、hunter 对 incident-response／runbook、druid 对原型／设计、paladin 的「体检」对 harness-audit）随四件退役自然消失；仍要修的撞词只剩 `design-handoff` 声明 `/handoff` 与 `handoff` 撞、`harness-audit` 的 `alias: 体检`（paladin 退役后不再撞它，但别名本身可留）。

## 五、迁移步骤（分批，每批过门禁）

| 步 | 做什么 | 验收 | 依赖 |
|---|---|---|---|
| R0 | 写定位 ADR：单人方法库＝单入口 `gold` 路由（两个出口）＋ playbooks ＋ 平铺技能（域只做标签，无职业壳）＋ 同仓 `apps/skills/`；修订 ADR-0068 全量口径与领域规范 | ADR 落盘，`gen-adr-index --check` 绿 | — |
| R1 | 建 playbooks 骨架：`skills/gold/playbooks/` 首批 10 本；`gold/SKILL.md` 瘦成路由表（出口①剧本、出口②直接触发、出口③兜底）；旧流程步骤搬进 playbook | gold 行数下降；每本 playbook 与每条直接触发条目引用的技能路径存在；gold 路由表覆盖全部 playbook | R0 |
| R2 | 删壳：warrior／druid／hunter／paladin 移 `skills/.retired/`，摘 registry／profiles／governance；不建 `warlock`、不建 `bard`；登记册回填 `domain` 与 `layer` 字段 | `plugin-check` 绿；撞词检测 0 命中；`domain`、`layer` 字段齐全 | R1 |
| R3 | 清退 5 件无人用 fork＋`ask-matt`；合并 6 件（含补段、改指针）；新建 `writing-materials` | 集合核对 87→账平；`check-registry`、`fork-drift`、`plugin-check` 绿 | R2 |
| R4 | 触发稳定性落地：AGENTS.md 入口约定投影、撞词修复、档位调整（常用留自动、窄降显式）、doctor `route-integrity`＋测试 | doctor 新项绿；撞词检测 0 命中；`render-openbot.py --check` 同步 | R1 |
| R5 | 移应用层 12 件到 `apps/skills/`：先做前置解耦（core 档、单技能插件、board／smith 硬编码、full 档、清退件引用改写），再改 registry `path` 与 `layer: app`；门禁脚本同步改（check-registry 增扫 `apps/skills/`、plugin-check 按 layer 分组、doctor `unregistered-skill` 同步扫） | `plugin-check`、doctor 全绿；本体 58 件、应用层 12 件 | R3 |
| R6 | 发布收口：`plugin-check --bump`、registry 重生成、手册与索引同步、`magpie-sync check` 全绿、tag 发布并 apply | 三道门禁绿，回执落 CHANGELOG | R4、R5 |

## 六、子代理（2026-12-19 团长定）

不抄 `poteto-agent` 这个注册类型；`fleet` 当执行内核保留，只给施工任务卡补固定首行「先读 `skills/fleet/SKILL.md` 与本卡」，审查保持只读双轴；写在 playbook 步骤里，不新增技能。

## 七、与 Matt Home Repo 的关系

Matt 的 Home Repo 分「跨仓共享（skills、AGENTS.md、共享文档、工具）」与「各仓专属」；我们的 `skills/` 本体 58 对应 shared skills，`docs/`、`scripts/` 对应共享文档与工具，外部项目仓靠 AGENTS.md 指针指过去；`apps/skills/` 12 件是本部署专属，留家仓但不计入共享方法。对应表见 `docs/design/2026-12-19-folder-layout-and-skill-intake-spec.md` 第六节。

## 八、仍待定

- （已定 Q5）首批 playbook 照来源映射 10 本（见 §十一.2），不单拆 greenfield；`make-agent` 加剧本载体形态（模板＋route-integrity 校验，不进 registry）。
- （已定 Q3）创作六件 director、lead-artist、lead-writer、producer、marketing、prototype-demo 留本体剥席位字段，Q3 时维持 60；Q6 两组整合后本体 58。
- （已定 Q4）`gold` 留自动可发现＋AGENTS.md 常驻入口约定（双保险）；不照土豆姐做手动档。压缩口径：手动触发靠人每次敲命令，已加载正文进压缩摘要会丢细节，她靠 todolist 把剧本步骤钉在会话外；AGENTS.md 每新会话重新注入，不依赖聊天记录存活。
- `engine` 插件锁漂移与 `research` 哈希不符两处门禁红来自别的会话，bump／修复时机待定。
- 清退、合并、移出、删壳是否同批执行还是分批。
- （已定）武器集旧口径清理：Q2 定取消「武器集」，`studio` 13 件当普通技能，剥掉 `weapon_of` 等席位字段，按 domain 标签归类。

## 九、职业、能力、武器与 playbook 的关系（2026-12-19 梳理，Q1 后定稿）

### 1. 三个东西别混

| 名字 | 是什么 | 对应土豆姐的什么 | 举例 |
|---|---|---|---|
| 能力／武器 | 方法卡，一件一件怎么做 | 她的 **skills**（32 件方法技能），不是 playbook | `tdd`、`implement`、`design-critique`、`diagram-design`、`alt-text` |
| playbook | 任务类型剧本，一串步骤里按路径调技能 | 她的 **playbooks**（23 份，不是技能） | `bug-fix`、`feature`、`plan-first`、`write-adr`、`ship` |
| 职业壳 | 曾经的领域门牌；**Q1 已定删掉** | 她没有这一层 | warrior／druid／hunter／paladin 退役归档，不建 warlock／bard |

### 2. 「职业的能力或神器 = playbook」不成立

- 能力／武器是「一件方法」，被 playbook 调；playbook 是「一串步骤」。把能力当 playbook 会把方法卡和剧本混成一层，数量账和触发词都会乱。
- 原四域壳正文里写的步骤（warrior 六步：读票→规划→施工→自检→交判词）是 playbook 的原料，已吸收进 `gold/playbooks/` 的剧本（如 `feature.md`／`bug-fix.md`）；壳本身退役。
- 一本 playbook 可以跨域（`feature` 同时调编程域的 implement／tdd 和审查件），所以 playbook 归 `gold/playbooks/` 所有，不归任何领域独占；`domain` 只是技能标签。

### 3. 武器集旧口径（Q2 已定：取消）

「武器集」（`studio` 13 件、`weapon_of` 席位字段）是旧口径漂移，武器＝技能不是一层概念。Q2 定：取消「武器集」这个概念，13 件按普通技能处理，留在本体的归入对应 `domain` 标签（design／governance／general），`weapon_of` 等席位字段剥离；移应用层的进 `apps/skills/`。

## 十、技能只分领域，playbook 归哪（2026-12-19 团长追问，Q1 后即定案）

- 领域（domain）是**技能的标签**：每件方法技能登记一个 `domain`（planning／coding／design／ops／governance／general），用来分类、索引、统计、给路由表挑技能；不是文件夹强制、不是路由层，没有职业壳。
- playbook 是**任务类型的剧本**：住 `skills/gold/playbooks/`，不是技能、不进 registry、不计数、不按领域分文件夹。它由 `gold` 路由表按「任务类型」触发；一本剧本可以调多个领域的技能（`feature` 调编程域的 `implement`／`tdd` 与审查件）。
- 两根轴正交：领域回答「这件方法属于什么活」，playbook 回答「这类任务按什么步骤干、步骤里调哪些技能」。playbook 可选打一个主域提示标签（如 `primary_domain: coding`）供浏览，但不是路由、不是必填。
- 路由：`gold` 单入口 → 任务类型命中 → 读 playbook → 步骤按路径 `skills/<名>/SKILL.md` 调技能；没命中剧本 → 出口②直接指向某件技能；自动发现档技能与用户点名可不经 gold 直接触发。

## 十一、职业壳现状与 playbook 来源、make-agent 调整（2026-12-19 查实）

### 1. 以前的职业下确实预设了 playbook（雏形）

| 壳 | 正文步骤（迷你剧本） |  references／脚本资产 |
|---|---|---|
| warrior（44 行） | 六步：读票→要不要规划→看懂再改→施工→自检→交判词；方法指针含 bug 假设树、feature 竖切片、PR 规则、性能数字 | `references/benchmark-checklist.md` |
| druid（44 行） | 五步：定阶段（producer 阶段表）→按产物点形态（文字／视觉／成片／可点原型／审界面／合规／安全／宣发路由表）→收口→转施工→终审 | 无（纯路由表） |
| hunter（39 行） | 八步：分流救火／例行→止损→runbook→DNA→转票→安全暂停→工作区清理→性能取证 | `references/perf-playbooks.md` |
| paladin（39 行） | 八步只给入口，真正的四步治理流程在 references 里 | `references/text-debt.md`（四步正文）、`references/prescription.md`（处方格式）、`scripts/check-prescription.py`、`tests/` |
| priest（48 行） | 照签字处方执行清理（留样→上手→病历→复查） | `scripts/preflight.py`、`record.py`、`tests/` |
| staff（71 行，非壳，保留） | 规划方法正本：模糊需求→规划表→拆票草案 | `references/decision-trail.md` |

结论：删壳不是丢步骤，是把步骤搬家。壳的 SKILL.md 退役进 `.retired/`，但步骤正文、references、scripts、tests 迁进对应 playbook（或 gold 的 references／scripts），不能跟着删。

### 2. 首批 playbook 的来源映射（不是新写，是搬运＋补路径）

| playbook | 来源原位 | 步骤里调的叶件 |
|---|---|---|
| bug-fix.md | warrior 方法指针（bug 假设树）＋ `benchmark-checklist.md` | diagnosing-bugs、tdd、code-review、final-review |
| feature.md | warrior 六步 | staff、implement、implement-spec、fleet、final-review |
| plan-first.md | staff 正文压缩 | grilling、sharpen、staff、to-spec、to-tickets、writing-plans、wayfinder |
| write-adr.md | grill-with-docs 三步 | grill-with-docs、domain-modeling、principles |
| ship.md | gold 发货段 | kai-mode-sync、upgrade-kai-mode、set-kai-mode、final-review |
| investigation.md | 新编（how／why 两件分工调用） | how（现状走查）、why（动机溯源）、research、improve-codebase-architecture |
| design.md | druid 五步＋producer 阶段表 | producer、lead-writer、lead-artist、director、prototype-demo、design-critique、design-handoff、accessibility-audit、alt-text、marketing |
| ops.md | hunter 八步＋`perf-playbooks.md` | incident-response、runbook |
| audit.md | paladin 四步（text-debt）＋prescription 格式 | harness-audit、priest、security-review-desk；脚本 check-prescription.py 随迁 |
| refactor.md | 新编（codebase-design＋扫描） | codebase-design、improve-codebase-architecture、tdd、code-review |

迁移时注意：`paladin` 的 `references/` 与 `scripts/`、`tests/`，`hunter` 的 `references/perf-playbooks.md`，`warrior` 的 `references/benchmark-checklist.md` 必须先搬到 gold 的 `playbooks/` 附带或 `references/` 再摘壳，否则门禁与脚本断链。这与 v2 的 12 条前置解耦清单一并做。

### 3. make-agent 要不要改

要改，但只加一种载体形态，不动它造 agent 的主路。现状 `make-agent`（119 行）造的是 agent 载体：骨（SKILL.md＋references）＋面（表单页）＋手（scripts），用 `scripts/new-carrier.py` 起骨架，含 interview 定 job、载体三选、起草、配手、验收五步。

playbook 不是 agent 载体：它没有 frontmatter 触发、不进 registry、没有 `version`，只是 `gold/playbooks/<name>.md` 的步骤文档。所以调整方式是给 `make-agent` 加第四种形态「剧本载体」：

- 骨 = 一份 playbook 文件，模板固定：frontmatter 只写 `name`／`primary_domain`／`trigger`（给路由表索引看，不注册）；正文三段：一句话立场、编号步骤（每步写清读哪个 `skills/<名>/SKILL.md` 路径、产出什么）、回报格式。
- 手 = 复用 `route-integrity` 检查脚本（路径存在、被 gold 索引），不新写校验器；验收终点：doctor 的 route-integrity 对这份文件绿。
- 面 = 无（playbook 不配表单页）。
- 生成器加 `--playbook` 模式：`python scripts/new-carrier.py skills/gold/playbooks/<name>.md --playbook --from <来源壳或任务类型>`，从职业壳步骤或空白模板起草；不碰 registry、不碰 `new-carrier` 现有的 agent 骨架逻辑。
- `make-agent` 正文加一节说明「造 agent 用骨＋面＋手，造剧本用 playbook 模板＋route-integrity」，并把现有 `references/playbook-interview.md` 改名或加注为 carrier-interview，避免与 gold 的 playbooks 混淆。


## 十二、playbook 能不能主动激活；grill-with-docs 算不算 playbook（2026-12-19 团长追问）

### 1. playbook 的激活通道（实查 pstack）

pstack 的 23 份 playbook 全部没有 frontmatter（name／description／trigger 都没有），不是技能，Skill 工具叫不到它们。它们被主动激活只有三条路：

| 通道 | 谁触发 | 怎么走 |
|---|---|---|
| gold 路由表出口① | `gold` 路由技能（`poteto-mode` 同款） | 任务类型命中 → 模型按路径读 playbook 文件 → 步骤里再按路径调技能 |
| 工作流步骤 | 工作流节点（只派任务文本，节点无 skillId） | 步骤写「读 `skills/gold/playbooks/bug-fix.md` 执行」→ 模型按路径读 |
| 用户点名路径 | 团长 | 「按 bug-fix.md 干」→ 模型按路径读 |

结论：playbook **可以被主动激活流程**（模型和工作流都能主动按路径读它），但**不能像技能一样被调用**（不在技能清单里、没有触发词元数据、Skill 工具点不到）。要不要做成技能一样，取决于它需不需要「点名直达」：需要直达的少数入口才升格为技能（如 `grill-with-docs`），其余留作文件，靠 gold 路由表与 AGENTS.md 常驻约定保证被找到，doctor 的 `route-integrity` 保证路径不烂。

### 2. grill-with-docs 是不是一个简单的 playbook

功能上像：它就是三步剧本（盘问 → 术语与场景 → 收口判三门槛起草 ADR）。形态上不是 playbook：它是登记在册的技能（`skills/grill-with-docs/SKILL.md`，带 name／description／`disable-model-invocation: true`，计入本体 60）。差别在三点：① 它要被用户点名直达（团长高频手动触发），playbook 不需要名字直达；② 它带判定逻辑（三门槛逐条判、命中直接起草），playbook 只有步骤；③ 它可被别的技能与 playbook 按路径引用而不必复制步骤正文。定案版 `write-adr.md` 的第一步直接写「先按 `skills/grill-with-docs/SKILL.md` 跑完三步」，不复制它的正文，避免双份真相。

### 3. 团长授权「你看着来」的三项决定（已记台账）

- `roles/scenes/work.md` 的 `call: warrior` 改指 `fleet` ＋ `playbooks/feature.md`（R2 与删壳同批）。
- `core/commands/` 里 warrior／druid／hunter／paladin 四个命令入口随壳退役（进 `.retired/` 的对应层），不改名保留。
- 执行顺序保持 R0→R6（先写定位 ADR，再动 gold 与 playbooks）。
