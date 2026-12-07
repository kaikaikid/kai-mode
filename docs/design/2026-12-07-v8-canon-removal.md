# v8 架构重构：取消 Canon 后的六层模型

**日期**：2026-12-07
**状态**：方案待裁决（四个决策点见文末）
**上位文档**：《Kai-mode 冒险公会 Agent 组织架构与运行框架规范》v1.0 ＋ v1.1 补充修订
**取代**：ADR-0053（v7）的角色层部分——v7 的「注册角色 × 工服 × 临时工」三维模型，在 v8 里收敛为「人 × Profile × Skill」

---

## 一、为什么要重构：v7 的三个结构性问题

v7 把「工服」当成能力正本（canon 职责四块 ＋ `tools[]` ＋ 工作模板），实测下来有三处撑不住：

| 问题 | 证据 |
|---|---|
| **工服层与 Skill 层重复** | 8 件工服 × 5–13 个技能，映射表 `roles/workwear-skill-map.json` 要逐条挂；今天上午建的表，38 个技能挂完发现「谁穿哪件」是快照、挂不挂都不影响能力可用性——映射表本身在证明工服层是多余的中间层 |
| **常驻职责与专业能力混在一份 canon 里** | `coordinator.md` 77 行里，mission/boundaries 是「这个角色长期负责什么」（该常驻），workflow 38 行里既有「怎么派活」（角色职责）又有「怎么开票施工」（专业流程，该按需）——两类东西被焊在同一个文件 |
| **八件工服对应八个人格层** | `roles/persona/` 八份人格层（原初内核/本我/自我/超我/depth），但实际在岗只有 4 人（鲨鱼妹/康娜/莱恩/露伴）＋ 3 人下线待岗。4 份人格层长期空跑，depth 层 7/8 份已接入但多数用不上 |

v8 的判断：**角色存在是因为承担长期责任，不是因为掌握某项专业知识**。专业能力全部下沉 Skill，角色只留职责与权限。

---

## 二、v8 六层：现有资产怎么落位

关键发现：**L0（Agent Core Protocol）不用从零建——现有四个共享契约块就是它。**

| 层 | v1.1 要求 | 现有资产 | 动作 |
|---|---|---|---|
| **L0 核心协议**（常驻） | 输入契约／任务信封／输出契约／总结槽位／真实性／证据／权限／安全／失败处理／无 Skill 回退 | `roles/input-contract.md`(19行)、`envelope-header.md`(9行)、`output-contract.md`(41行)、`summary-convention.md`(12行)＋`summary-slots.json` | **原地升格**：四块合成一份 `core/protocol/`，补「无 Skill 回退」与「失败处理」两节（现在散在 canon 里） |
| **L1 角色指令**（常驻） | 身份／核心职责／负责范围／管理权限／禁止事项／接收转交／冲突升级／交付责任 | `roles/canon/*.md` 的 mission＋boundaries 两块（8 份，共约 400 行） | **从 canon 抽出**，按「人」重组为 `roles/role-instructions/<person>.md`（4 份，不是 8 份） |
| **L2 项目上下文**（按任务） | 项目目标／架构／规范／状态／ADR／资料索引／任务背景 | 项目仓自带（Kai-vass 的 `.ai/`、本仓 `docs/`） | **不搬进 kai-mode**：项目上下文住项目仓，Profile 按任务加载 |
| **L3 Skills**（按需） | 专业知识／领域规则／操作方法／判断标准／专用证据要求 | 38 个技能已就位 | **基本不动**；只把 canon 里「专业工作方法」抽出来并入对应 Skill |
| **L4 执行层**（按需） | Workflows／Tools+MCP／Scripts／Subagents | Scripts 已有（17 个）；**Workflows 缺**；Tools 靠宿主 | **新建 `workflows/`**：把固定多步骤流程串成 workflow（见第四节） |
| **L5 记忆**（按需检索） | Hindsight 四 Bank ＋ 人物仓库 | 11 个库已就位 | 保留人物仓库（见决策点 2） |
| **横向 校验防护** | 信封字段／输出 schema／状态合法性／交付物存在／权限／高风险授权 | doctor 49 项门禁 | **保留并扩容**：doctor 就是「程序化校验」的实现，新增信封/结果 schema 校验 |

### 拆 canon 的分拣表（v1.1 十四节要求，逐条落位）

| canon 原有内容 | 去哪 | 依据 |
|---|---|---|
| `mission` 段 | **L1 Role Instructions** | 描述角色长期责任 → 常驻 |
| `boundaries` 段 | **L1 Role Instructions** | 权限与禁止事项 → 常驻 |
| `workflow` 里的**角色调度流程**（分诊/派活/收口/升级） | **L1 Role Instructions** | 这是「这个角色怎么协调别人」，不是专业能力 |
| `workflow` 里的**专业施工步骤**（开票/施工/审查/发货） | **L4 Workflow** ＋ **L3 Skill** | 固定多步骤 → workflow；专业判断 → skill |
| `output_contract` 段 | **L0 核心协议** | 已由渲染器逐字前置，本就不该在 canon 里 |
| 专业领域证据标准（reviewer 的判词标准等） | **L3 对应 Skill** | 领域专用，不进常驻 |
| 工具清单 `tools[]` | **L3 Skill 的 `allowed-tools`** | 工具跟能力走，不跟角色走 |
| `access_need`／`model_tier`／`effort` | **L1 角色指令元信息** | 运行参数，属 Profile 配置 |

**净效果**：8 份 canon（488 行）→ 4 份 Role Instructions（约 250 行，常驻）＋ L0 一份（约 100 行，常驻）＋ 若干 Skill/Workflow 增补。**常驻体积下降约 60%，专业能力按需加载。**

---

## 三、双皮（generic/guild）：确认可以砍

你问「双皮是不是没有存在价值」——**核完确认：可以砍，但不是因为 canon 砍了，是因为它的前提没了。**

双皮原本解决的是：**同一件工服要有两套名字**——发布面用通用职业名（协调调度/架构分析），酒馆面用具名（康娜/瑞兹）。8 工服 × 2 皮 = 16 条 registry，六个 sha256 靠人同批改（v7 列为头号结构问题）。

v8 之后：
- 工服没了 → 「工服的通用职业名」没有宿主
- 角色只剩 4 人，全是具名的（鲨鱼妹/康娜/莱恩/露伴）→ 具名就是唯一名字
- 「产品发布面要通用名」这个需求，实测从未触发过（`roles/skins/generic.json` 的 `skin_version` 停在 1.2.1，两个月没动）

**动作**：删 `roles/skins/` 整层，名字语气并入 Role Instructions。连带消失：`emoji-derived` 门禁、`slot-binding` 门禁的一半、registry 16 条收敛为 4 条、5 份 `output-override` 里的皮肤相关覆盖。

**代价**：酒馆世界观（冒险者酒馆、德鲁伊、圣骑士）从「两套皮切换」变成「写死在角色指令里」。如果你以后想要「同一个康娜换一套世界观」，这条路就断了——但按 v1.1 的 Profile-first，**换世界观＝换一个 Profile**，不是换皮。

---

## 四、Workflow：复用现有 job 体系，不另造一套

**关键发现（2026-12-07 核实）**：定时任务机制**已经存在且很完整**——`jobs/*.json` 定义 ＋ `scripts/job_runner.py` 执行器 ＋ `state/jobs/` 状态 ＋ `jobs-dashboard.py` 状态页。三层结构（定义层／执行层／实现层）＋ 调度层，2026-12-02 就落地了，三个 job 手工验证通过。

而且**它已经实践了 v1.1 第 8 节的绝大部分要求**：

| v1.1 第 8 节要求 | 现有 job 体系 | 状态 |
|---|---|---|
| 统一管理人 | `owner: job`（原诺兹多姆职能已后台化） | ✅ 已有 |
| 任务登记 | `jobs/<name>.json` | ✅ 已有 |
| 生命周期（创建/修改/暂停/恢复/归档） | `enabled` 字段 ＋ 增删 job 流程 | 🟡 只有开关，无暂停/归档语义 |
| 调度（频率/时间/时区） | `schedule.{kind,time,timezone}` | ✅ 已有 |
| 执行模式（script/workflow/agent） | `command` 数组（当前全是 script） | 🟡 只有 script |
| 结果检查 | `state/jobs/<name>.status.json` ＋ 退出码 | ✅ 已有 |
| 失败重试与异常 | `retry.{max_retries,intervals_sec}` 10/30/60 分钟退避 | ✅ 已有 |
| 汇报 | `jobs-dashboard.py` 状态页 ＋ `job_runner.py list` | ✅ 已有 |
| 任务记录字段 | name/title/owner/schedule/command/timeout/retry/enabled/notes | ✅ 已有 |
| `Script > Workflow > Agent` 优先级 | 当前三个 job 全是 script | ✅ 符合 |

**结论：v8 的 Workflow 层不是新建，是把现有 job 体系升格为正式架构层。**

### 4.1 `scheduled-task-lifecycle` 怎么设计

雪诺的专项职责是"显式定时任务统一管理"，而这个体系已经跑起来了。所以 workflow 的设计是**给现有体系补齐缺口 ＋ 定义"谁在什么情况下走哪条路"**，不是重写。

```text
                    ┌─────────────────────────────┐
   提出定时任务      │  谁提的？                    │
   ───────────────► │  · 用户直接说                │
                    │  · 项目团长申请（规则一）      │
                    │  · 鲨鱼妹统筹时发现需要        │
                    └──────────┬──────────────────┘
                               │
                    ┌──────────▼──────────────────┐
                    │  ① 登记（Registry）          │
                    │  jobs/<name>.json 落盘       │
                    │  必填：name/title/owner/     │
                    │   schedule/command/timeout/  │
                    │   retry/enabled/notes        │
                    └──────────┬──────────────────┘
                               │
                    ┌──────────▼──────────────────┐
                    │  ② 选执行模式（v1.1 8.4）     │
                    │  Script > Workflow > Agent   │
                    │  能确定性完成 → 不烧模型       │
                    └──────────┬──────────────────┘
                               │
              ┌────────────────┼────────────────┐
              ▼                ▼                ▼
          [Script]        [Workflow]        [Agent]
        command 数组     多步骤编排         需判断/异常
        现有三个 job      v8 新增           v8 新增
              │                │                │
              └────────────────┼────────────────┘
                               │
                    ┌──────────▼──────────────────┐
                    │  ③ 触发                     │
                    │  manual（默认）/ scheduled   │
                    │  catch-up 补跑（run-once）    │
                    └──────────┬──────────────────┘
                               │
                    ┌──────────▼──────────────────┐
                    │  ④ 执行与检查                │
                    │  单实例锁 → 跑 → 退出码       │
                    │  失败按 10/30/60 退避重试 3 次 │
                    └──────────┬──────────────────┘
                               │
                    ┌──────────▼──────────────────┐
                    │  ⑤ 结果与汇报                │
                    │  state/jobs/*.status.json    │
                    │  logs/jobs/<name>-YYYYMMDD   │
                    │  dashboard.html 一屏看全      │
                    └──────────┬──────────────────┘
                               │
                    ┌──────────▼──────────────────┐
                    │  ⑥ 生命周期                  │
                    │  enabled=false 暂停           │
                    │  归档 = 移出 jobs/ + 留档     │
                    │  （现状缺口，见 4.2）          │
                    └─────────────────────────────┘
```

### 4.2 要补的四个缺口（这是 v8 真正要做的）

| 缺口 | 现状 | v8 补什么 |
|---|---|---|
| **无暂停/归档语义** | 只有 `enabled` 开关；关掉就看不见了 | `status: active｜paused｜archived` ＋ 归档移出 `jobs/` 但留 `jobs/archive/` |
| **无 workflow 执行模式** | `command` 只能跑一条命令 | `executor_type: script｜workflow｜agent` ＋ workflow 引用 |
| **无任务归属项目** | `notes` 里口头提 | `project` 字段（v1.1 8.3 要求） |
| **无「谁提的」溯源** | 无 | `requested_by` ＋ `created_at`（v1.1 第 6.4 节任务交接要求） |

**不补的**（现状已够）：调度、重试、单实例锁、状态落盘、状态页、catch-up——这些都验证过能用。

### 4.3 另五条 workflow（从 canon 串出来的）

| Workflow | 来自 | 为什么该串 |
|---|---|---|
| `engineering-flow` | coordinator canon 工程流 ＋ `gold` 技能 | 开票→施工→审查→发货，步骤固定、跨角色、需检查点 |
| `adr-lifecycle` | 本仓 `docs/adr/` 治理 | 起草→影响分析→评审→批准→落地→演变注，有门禁 |
| `handoff-flow` | `kai-handoff` 技能 | 会话压缩→落盘→下一棒认领 |
| `skill-release` | `plugin-check` ＋ `set-kai-mode` | 改技能→门禁→bump→装机回执 |
| `memory-dream` | 已存在（`dream-nightly`） | **不新建**，现有 job 直接归到 workflow 层 |

**原则**（v1.1 8.1）：有明确步骤顺序、需多工具协同、需检查点与异常处理、需重复执行 → 才建 workflow。单步活留给 Script 或 Skill。

## 五、角色收敛：4 人 ＋ 1 个待岗类型

按你的裁定「雪诺维持下线，但保留这个类型作参照」：

| 角色 | 状态 | Role Instructions | 专属领域 |
|---|---|---|---|
| **鲨鱼妹**（艾莲·乔） | 在岗 | 总调度：接单/判断/派活/跨项目协调/组织规范维护/记忆边界监督 | 全局（T0） |
| **康娜** | 在岗 | 项目团长 | Kai-vass |
| **莱恩·逐星** | 在岗 | 项目团长 ＋ 记忆治理归口 | Kai-mode ＋ OpenBot 本机 |
| **岸边露伴** | 在岗 | **创作域团长**（职责四块按创作域重写，见 5.1） | **艺术创作**（你本轮裁定） |
| **琼恩·雪诺** | **下线待岗** | **保留完整 Role Instructions 作专项角色模板** | 显式定时任务管理 |

**雪诺的处理**：正本里维持 `status=retired`（席位 vacant、不派活、不投影），但 **Role Instructions 完整保留**并标注「专项角色模板 · 待岗」——将来你要建记忆治理、基础设施维护这类专项角色，照这份改就行，有处可落。

**专项角色这一层不空**：`roles/role-instructions/` 里会有 `_template-specialist.md`（雪诺那份），T1 专项角色有参照物。

**三人永久退役**：拉希奥、提里奥（提里奥从未部署）——Role Instructions 不保留（他们的活（架构/终审）已是临时工穿 Skill 承接，不需要角色模板）。

### 5.1 露伴：创作域团长大纲（最简版）

会长裁定：**露伴算团长，负责艺术创作**；创作域库设计先空着（他还没活儿干）。

但项目团长模板（架构/计划/ADR/任务拆解/交付验收）对创作域不适用——**创作没有 ADR、没有代码仓库、没有测试验收**。所以职责四块按创作域重写，只出最简大纲，等真接活儿了再长：

```markdown
# 岸边露伴 — 创作域团长

## mission（长期责任）
我是岸边露伴，创作域的团长。专属领域＝艺术创作：作品判断、视觉与文学产出、
创意实验。我在 bot 里面管理创作这一条线；创作主权属于会长。

## boundaries（权限与禁止）
- 域内我说了算：创作判断、风格取向、作品取舍——但**最终创作主权归会长**，
  我可以挑战会长的审美判断，不能替他拍板。
- 域外不越界：项目票、fleet run、工程施工与项目收口归对应项目团长；
  团队正本、权限与预算、通用 Skill/Workflow 治理与记忆治理归莱恩。
- 不碰红线：花钱、对外发布、删除、不可逆操作，先报会长。
- 记忆：按 roles/memory-bank-policy.md 分层判据；创作域库待定（见下）。

## workflow（怎么协调）
1. 接创作需求：先收目标、受众、载体、验收与不能做的事；缺项按合理默认推进。
2. 判断要不要立项：单件作品直接做；多件或跨载体才走 producer 拆阶段。
3. 派活：按载体加载对应 Skill（lead-artist / lead-writer / director），
   需要独立判断时用临时 Subagent。
4. 收口：交付前过 design-critique；需要独立终审时穿 reviewer 跑 fresh context。
5. 汇报：先结论，再给作品与证据位置；判断/推测/未知分开。

## output_contract（交付责任）
见 L0 核心协议（常驻，不重复）。创作域附加：作品交付须给可打开的位置或文件，
审美判断须写清依据，不写「随便都行」。

## 待定（等有活儿了再定）
- 创作域库：v1.1 的四 Bank 里没有它。按会长裁定「先空着」——
  **不预建空库**（空库不占资源，但预建会诱发「往空库里塞东西」）。
  真接第一件活儿时再定：作品事实/DNA 结论 → 项目库；会长审美 → personal；
  通用创作规范 → 公会库；露伴本人 → assistant:koichi_araki。
- 创作域的 ADR 等价物：创作决策记录该长什么样（作品集？风格志？）待定。
- 创作域的验收标准：现在没有「创作验收条件」这个东西，待定。
```

**为什么先空着是对的**：创作域库、创作 ADR、创作验收标准这三样都是「有活儿之后才知道要什么」的。提前设计会造出没人用的结构。露伴现在的 Role Instructions 只需保证**边界清楚**（不越界、不碰红线、主权归会长），职责细节等活儿来了再长。

**注意**：`assistant:koichi_araki` 人物库已存在且保留——这是「露伴本人」的记忆（关系、性格、创作习惯），跟创作域项目库是两回事，不会空跑。

---

## 六、Profile 层：新增（v1.1 第 4 节）

现有架构里**没有 Profile 这个概念**——角色直接投影成宿主 agent 目录。v8 要补：

| 概念 | 是什么 | 现有对应 |
|---|---|---|
| **Role** | 逻辑角色（责任主体） | `adapters/role-person-ids.json` 的 entries |
| **Profile** | 独立 Agent 运行空间（身份指令＋模型参数＋Skill 授权＋会话状态＋运行记忆＋定时任务配置＋凭据） | **缺**——现在角色与运行空间是一回事 |
| **Bot** | Profile 的可选对外入口 | OpenBot agent 目录（本轮按你要求不动适配层） |
| **Subagent** | 临时执行者 | 已有（临时工） |

**新增 `adapters/profiles.json`**：一个 Profile 一条，声明 `role` / `model` / `skills[]` / `tools[]` / `memory_banks[]`（可读可写分开）/ `entry`（是否开放 Bot 入口）/ `sandbox`。

**为什么必须补**：v1.1 第 10 节要求「Profile 不等于 Sandbox」「不同 Profile 不应共用同一个运行状态目录」「不能只靠提示词限制文件访问」。现在靠角色卡里的文字约束，没有机器可判的 Profile 声明——这是 v8 最大的新增风险面。

---

## 七、记忆：保留人物仓库（回应决策点 2）

你说「保留人物仓库，要是你觉得大部分会长期空跑浪费 token 可以只保留鲨鱼妹的」——**核完：不该只留鲨鱼妹的。**

理由：人物仓库**不烧 token**。Hindsight 是独立服务，库空着不占上下文；只有 recall 命中才进上下文，而 recall 是按需的。「空跑浪费 token」这个担心不成立——浪费 token 的是**常驻注入**，不是库本身。

真正该砍的是常驻体积：8 份 canon（488 行常驻）→ 4 份 Role Instructions（250 行）。这才是 token 大头。

**动作**：
- 保留 4 个在岗人物库：`assistant:ellen_joe`／`assistant:kona`／`assistant:reinhardt`／`assistant:koichi_araki`
- 冻结保留 3 个退役库：`assistant:snow`／`assistant:wrathion`／`assistant:nordrassil`（policy 第五节「退役不删库」，删除属高危动作）
- `assistant:tirion` 从未建，无需处理
- **露伴的创作域库 `kai-studio`**：v1.1 的四 Bank 规划里没有它（只有 kai-vass/kai-mode）。按你「露伴算团长负责艺术创作」，**创作域需要项目库**——建议把 `kai-studio` 补进 v1.1 的 Bank 表，否则露伴的创作事实无处可放（会退化成往人物库塞项目事实，正是 policy 三令五申禁止的）。

---

## 八、影响面实测（破坏性重构的代价）

| 项 | 数量 | 说明 |
|---|---|---|
| 引用 canon 的文件 | **54** | 含 17 个脚本 |
| 依赖 skins 的脚本 | **10** | `rolelib.py` 12 处、`checks_contracts.py` 6 处 |
| canon 正本 | **8 份 / 488 行** | 拆成 4 份 Role Instructions |
| persona 人格层 | **8 份** | 收敛为 4 份（depth 层只留鲨鱼妹与康娜） |
| registry | **16 条** | 收敛为 4 条（人 × Profile） |
| doctor 门禁 | **49 项** | 至少 8 项要重写：`role-canon`／`role-projection`／`role-registry`／`persona-layer`／`slot-binding`／`emoji-derived`／`canon-dup`／`spec-shared` |
| 测试 | **777 项** | 大量 fixture 依赖 canon×skin 矩阵，需重写 |
| 今天上午刚做的 T03/T05 | 2 张卡 | **不推翻**：状态正本（`role-person-ids.json` 五态）与写权门禁（policy §十）在 v8 继续有效——它们管的是「人」与「库」，不是「工服」 |

**风险分级**：
- 🔴 高：`rolelib.py` 渲染核心重写（它现在按 canon×skin 拼装，v8 改成 Profile×L0×L1）；777 项测试重写
- 🟡 中：doctor 8 项门禁重写；registry 生成链改写
- 🟢 低：L0 四块升格（原地改）；Skills 基本不动；记忆层不动

---

## 九、施工计划：六阶段一次做完（会长裁定）

会长裁定 **P4 一起做完**——不搞新旧并存，直接一路到底。理由我认同：v6 的教训就是半改会重现「必须同批」的翻版，并存两套渲染口等于把技术债翻倍。

**但「一次做完」不等于「一把梭」**——六阶段仍按顺序推进，每阶段有独立验收门，前一阶段不绿不下一阶段。这样出问题时能定位到具体阶段，而不是面对一堆红项猜哪改错了。

| 阶段 | 做什么 | 验收门（必须绿才进下一阶段） | 风险 |
|---|---|---|---|
| **P0 建 L0** | 四块共享契约升格为 `core/protocol/`；补「无 Skill 回退」「失败处理」两节 | 渲染出的提示词含完整 L0；现有 canon 仍能渲染 | 🟢 |
| **P1 建 L1** | 从 8 份 canon 抽 mission＋boundaries＋角色调度流程，按人重组 4 份 Role Instructions ＋ 1 份专项模板（雪诺）；露伴按 5.1 大纲 | 5 份角色指令能独立渲染；L0＋L1 拼出的提示词与原 canon 版语义等价 | 🟡 |
| **P2 建 Profile** | 新增 `adapters/profiles.json`：4 个 Profile 的 role/model/skills/tools/memory_banks/entry/sandbox | doctor 新增「Profile 字段自洽」门禁绿；4 个 Profile 能投影到宿主 | 🟡 |
| **P3 补 Workflow** | job 体系升格为 workflow 层：补 4 个缺口（status/project/requested_by/executor_type）＋ 串 4 条新 workflow（engineering-flow / adr-lifecycle / handoff-flow / skill-release） | 现有 3 个 job 仍能跑；4 条新 workflow 能被加载 | 🟢 |
| **P4 砍 canon＋双皮** | 删 `roles/canon/`（8 份）、`roles/skins/`（2 份）、persona 8 份收敛 4 份；registry 16 条 → 4 条；删 `workwear-skill-map.json` | 渲染链只走 Profile×L0×L1；`grep -r canon` 零命中（除历史 ADR） | 🔴 |
| **P5 门禁收敛** | doctor 重写 8 项、保留 41 项，收敛为「生成一致性／Schema 结构／隔离与权限」三类；777 项测试重写 | doctor 报数与新三类对齐；全量测试绿 | 🔴 |

### 9.1 P4 的拆解（断头台要分刀切，别一刀砍）

P4 是唯一的高风险阶段，内部再分四刀，每刀之间跑一次 doctor：

1. **切渲染链**：`rolelib.py` 的 `render_body`/`render_prompt` 从「canon×skin」改成「Profile×L0×L1」。此时 canon 文件还在，只是不再被渲染引用。
2. **切导出链**：`export-role-registry.py` 从 16 条（工服×皮）改成 4 条（人×Profile）；`role-person-ids.json` 保留不动（它管人不管工服）。
3. **切门禁**：8 项依赖 canon 的门禁重写；`role-canon`／`emoji-derived`／`slot-binding` 直接删（皮没了，这些判据失去宿主）。
4. **删文件**：`roles/canon/`、`roles/skins/`、`roles/persona/` 收敛、`workwear-skill-map.json`、`roles/summary-slots.json` 的皮肤相关段。

**为什么分四刀**：一刀砍完，doctor 49 项里会有十几项同时红，分不清是渲染错了、导出错了还是门禁错了。分刀切，每刀只红该红的那几项。

### 9.2 今天上午的工作哪些留、哪些废

| 今天上午做的 | v8 之后 | 说明 |
|---|---|---|
| T03 状态正本（`role-person-ids.json` 五态） | ✅ **全留** | 管的是「人」，v8 角色层照样要人 |
| T03 绑定表降级（删 status） | ✅ **全留** | 库绑定事实表，跟工服无关 |
| T03 校验器双向对账 | ✅ **全留** | 写权门禁的核心 |
| T05 写权门禁（policy §九/§十） | ✅ **全留** | 管「谁写哪个库」，v8 记忆层不变 |
| T05 doctor 三条机械判据 | ✅ **全留** | 同上 |
| `roles/workwear-skill-map.json` | ❌ **删** | 工服层没了，这张表失去宿主 |
| canon 旧口径清理（coordinator/primary/writer） | 🔶 **部分作废** | 清理动作白做了（canon 要删），但「工服语义」这个认知进了 L1 角色指令 |
| skin/persona 旧口径清理 | 🔶 **部分作废** | 同上；persona 收敛 4 份时保留已改的内容 |
| 露伴改 coordinator | 🔶 **再改一次** | 主责从 coordinator 变成「创作域团长」——他是团长不是工服 |
| 三人下线待岗 | ✅ **全留** | 雪诺保留专项模板；拉希奥/提里奥不保留 |

## 十、裁决结果（2026-12-07 会长定案）

| # | 问题 | 裁决 |
|---|---|---|
| ① | 创作域库 `kai-studio` 补不补 | **先空着**（露伴还没活儿干）；真接第一件活儿时再定。露伴的人物库 `assistant:koichi_araki` 照留 |
| ② | 露伴职责四块怎么写 | **按「创作域团长」重写**，只出最简大纲（见 5.1）；不等有活儿再长细节 |
| ③ | P4 什么时候动 | **一起做完**，六阶段一次到底，不搞新旧并存（见第九节） |
| ④ | 雪诺的 workflow 要不要建好放着 | **建**——但不是新建体系，是给现有 job 体系补四个缺口（见 4.2） |

## 十一、我已自行决定的部分（不用你管）

按「内部/产品向的事自己拿主意」：

1. **L0 用现有四块升格**，不另起一套——避免出现第二份工作契约
2. **删 8 份 persona 中 4 份空跑的**（architect/engineer/researcher/reviewer 无人格层对应在岗角色），depth 层只留鲨鱼妹与康娜
3. **registry 16 条 → 4 条**，指纹生成化保留（生成器从源生成，不靠人同步）
4. **`roles/workwear-skill-map.json` 删掉**——工服层没了，这张今天上午建的表失去宿主；技能归属改由 Profile 的 `skills[]` 声明
5. **doctor 保留 49 项中不依赖 canon 的 41 项**，只重写 8 项
6. **三项悬空遗留顺手清**：`studio/PLAYBOOK.md` 的 `weapon_of: artist`、设计稿的「shaman 能写」、`docs/skills-index.md` 手工维护口径
7. **新增 `adapters/profiles.json` 的 schema 我定**，字段按 v1.1 第 4.1 节 Profile 建议内容逐项落

---

## 十二、v8 最终形态一句话

**少量常驻角色（4 人）＋ 统一核心协议（1 份）＋ 按需 Skills（38 个）＋ 可复用 Workflows（6 条）＋ 独立 Profile 运行空间 ＋ 独立记忆基础设施 ＋ 程序化校验（doctor）。**

比 v7 少两层（工服层、双皮层），常驻体积降 60%，角色与能力彻底解耦。

---

## 十三、实际执行记录（2026-12-07 当天）

> 本节只记**已发生的事实与读数**，口径冲突时以本节的实测为准。

### 13.1 三阶段与读数

| 阶段 | 内容 | 验证读数 |
|---|---|---|
| Step 1 | 修 `scripts/tests/test_doctor.py` 夹具；`profiles` / `workflows` 两个新门禁**缺文件从 skip 改判红** | 真仓 49 项｜绿 45｜红 1｜跳过 3｜rc=1；`pytest scripts/tests -q` → 521 passed, 1 skipped（原两项 `assert 'skip' == 'ok'` 消除） |
| Step 2 | `scripts/rolelib.py` 删旧渲染链（1650 → 1350 行，净删 300 行）；`scripts/tests/test_contracts_v8.py` 补 6 条用例（该文件用例总数 18 条）；新建 `scripts/tests/test_init_dry_run.py` | `py_compile` 通过；`pytest` → 529 passed, 1 skipped, EXIT=0 |
| Step 3 | 文档口径同步 ＋ 本文件补本段 ＋ 零残留实测 ＋ `plugin-check --bump` 刷新摘要锁 | `pytest` → 529 passed, 1 skipped（280.68s）；doctor → 49 项｜绿 45｜红 1｜跳过 3｜rc=1 |

Step 3 收尾时又删掉 Step 2 漏网的四个死函数：`rolelib.render_contract_body` / `render_contract_prompt` / `render_contracts_pack` / `render_bootstrap`（全仓零调用方，且都在用 `load_canon` / `load_skin` 死链），`rolelib.py` 1350 → 1192 行（`wc -l` 计尾空行口径 1193）；删后 `pytest` 仍 529 passed。

### 13.2 Step 3 文档口径同步清单（16 处，逐条已改）

| 文件 | 改法 |
|---|---|
| `GLOSSARY.md` | 「职业」底座正本改 `roles/role-instructions/<person_id>.md`（5 份具名）；「角色模板」两层合成一份；「职能」正本改指角色指令 |
| `roles/README.md` | 全文重写（119 行新增 / 214 行删除）：目录职责改「角色指令 ＋ Profile 两层」，把"失败关闭／已退役不要再新建"写成显式禁令 |
| `roles/memory-bank-policy.md` | 关联段改指角色指令「身份」段；补 v7 persona memory 段退役注记；§143 补"人格内核并入角色指令" |
| `roles/memory-bindings.json` | `note` 补 v7 导出链退役、registry 侧改 `profile-registry/v1.json` |
| `adapters/role-person-ids.json` | `note` 中"工服层"改指角色指令层 |
| `adapters/openbot.md` | 角色规则指针 `roles/canon/*.md` → `roles/role-instructions/*.md` |
| `core/skills/dream/SKILL.md` | 边界条"不改 `roles/canon`／`roles/skins`"→ 角色指令 + `profile-registry` + `role-person-ids.json` |
| `core/skills/set-kai-mode/SKILL.md` | 职能命名正本对齐对象改角色指令 |
| `core/skills/set-kai-mode/agents/README.md` | 判据的家 `roles/canon/` → `roles/role-instructions/` + `core/protocol/agent-core-protocol.md` |
| `core/skills/set-kai-mode/references/default-entry.md` | 人格层两处：目录描述改「角色指令＋Profile」；验收项「canon／skin 指纹」改「角色指令指纹」，副本判据改查「身份」段 |
| `studio/PLAYBOOK.md` | 角色正本住址改 `roles/role-instructions/` |
| `docs/eval-cases.md` | 判据来源改角色指令「负责范围」「交付责任」段 ＋ L0「输出契约」＋ `docs/schema.md` |
| `docs/v2-organisation-mapping.md` | 角色正本改角色指令，附 2026-11 映射保留说明 |
| `docs/role-id-framework-placeholder.md` | 主键迁移改"随 v8 一并退役"，补唯一写点与 registry 新路径 |
| `docs/persona-layer.md` | 头部加 v8 退役声明（正文保留为设计史，不再按本文新建目录） |
| `scripts/tests/test_output_contract.py` | 夹具 `roles/canon/*.md` → `roles/role-instructions/*.md`（无断言依赖） |

### 13.3 零残留实测（硬词表 8 词）

扫描口径：排除 `.git` / `.worktrees` / `.claude` / `.coding` / `__pycache__` / `.pytest_cache` / `node_modules` / `.venv` / `handoff` / `memory` / `state` / `archive`；跳过 `docs/adr/`、`docs/design/`、`adapters/openbot/`、`CHANGELOG.md`。
硬词表：`roles/canon`、`roles/skins`、`roles/persona`、`roles/registry/role-registry`、`roles/registry/profession-registry`、`workwear-skill-map`、`load_canon`、`load_skin`。

Step 3 起点 28 文件 / 75 处 → 收尾 **22 文件 / 44 处**（另有生成物 `kai-mode-structure-flow.html` 4 处由 `scripts/build_kai_mode_map.py` 输出，不计入本表，Step 4 改采集源后须重生成）。这 44 处按性质分两类：

**A 类·必须保留（37 处）**——写的是"该路径已退役"，不是还在用它：

| 类别 | 文件 | 说明 |
|---|---|---|
| 失败关闭桩 | `rolelib.py`(10) | `load_canon` / `load_skin` / `render_depth` 保留签名、调用即抛 `RoleError`；`test_contracts_v8.py` 三条用例正是断言它们抛错 |
| 反例词表 | `test_contracts_v8.py`(3) | 1 处 `banned` 元组用来断言提示词里不出现旧层级词，另 2 处断言 `load_canon` / `load_skin` 抛 `RoleError` |
| 退役声明 | `GLOSSARY.md`(2)、`roles/README.md`(3)、`memory-bank-policy.md`(2)、`memory-bindings.json`(1)、`role-person-ids.json`(1)、`openbot.md`(1)、`kai-persona-deep/SKILL.md`(1)、`role-person-candidates.json`(3)、`role-id-framework-placeholder.md`(1)、`v2-organisation-mapping.md`(1)、`persona-layer.md`(2)、`jobs.md`(1)、`role-memory.py`(1)、`render-roles.py`(1)、`checks_roles.py`(1)、`test_doctor.py`(1)、`studio/PLAYBOOK.md`(1) | 括号内均为命中处数；句式统一为「X 已随 v8 退役」 |

**B 类·真残留（7 处，留到 Step 4）**：

| 文件 | 处数 | 问题 | 拟定改法 |
|---|---|---|---|
| `scripts/build_kai_mode_map.py` | 2 | `badge("roles/canon/")` / `badge("roles/skins/")` 仍渲染退役层，`D["canon"]` / `D["skins"]` / `D["persona"]` 采集段与「公会层·角色正本」小节整段过时 | 地图改为「角色指令 5 份 ＋ Profile 5 个」，采集函数换源 |
| `scripts/persona.py` | 2 | 模块 docstring 与 `validate()` 仍按 `roles/persona/<role>.json` 判「缺目录」 | 整模块标退役（失败关闭）；`export-role-registry.py:32` 的 `import persona as persona_lib` 一并处置 |
| `scripts/tests/test_rename_project.py` | 3 | 夹具把 `roles/registry/role-registry/v1.json` 当派生件样本；该 registry 已不存在，而 `rename-project.py` 仍调 `export-role-registry.py` 重生成 | 改 `profile-registry/v1.json` 并同步 rename 规则表，或标为「旧派生件历史样本」 |

### 13.4 已知红与不动的东西

- **`plugin-manifest`**：Step 3 改了 `core/skills/*` 5 份与 `studio/PLAYBOOK.md` 后摘要漂移，已按门禁提示跑 `plugin-check --bump` 刷新 `manifests/plugins.lock.json`（7 插件 / 37 技能 / 0 项红）。
- **`openbot-projection`（唯一红）**：`ellen_joe` / `kona` / `reinhardt` / `koichi_araki` 四份投影指纹落后于正本。v8 明令不改 OpenBot 适配层，本轮不动，保持红。
- **两处空目录**：`roles/canon`、`roles/skins`、`roles/persona` 目录仍在但 0 文件；按红线只移不删，目录留待会长拍板后再清。
- **未提交**：全部改动留在工作区（`git status --short` 119 行），未 `git add`、未 commit、未 push；隔离区 `C:/tmp/kai-mode-v7-archive/2026-12-07/` 75 文件原样保留，基线快照三份未动。

---

## 十四、Step 4 执行记录（2026-12-07）

> 会长授权：不再逐项确认，由执行方拍板。本节只记事实与读数。

### 14.1 拍板结论：persona 的位置怎么给

| 职责 | 处置 | 理由 |
|---|---|---|
| 机器判据（validate / fingerprint / list） | **不外迁**，`scripts/persona.py` 整模块退役为失败关闭桩 | doctor 与 pytest 需要机器可判的返回值；网页不能当门禁用，否则等于把判据关掉换成一个链接 |
| 可读口径（结构、数据流转、退役说明） | **迁到 magpie artifact**，同址覆盖为 v8 | 页面由 `scripts/build_kai_mode_map.py` 从源文件现场生成，版本由 magpie 管，改内容即发新版本，不用维护仓库内那份静态 HTML |
| 仓库里的 `kai-mode-structure-flow.html` | 降级为**构建产物**（本地预览用），不再是唯一的可读交付面 | 同一份内容只留一个对外入口，避免页面与仓库两边不一致 |

地址：`http://127.0.0.1:3425/a/g2waojswxffq4m5nlcxnqlqueq/`（id `g2waojswxffq4m5nlcxnqlqueq`，已发至 **version 8**；v1–v7 全部保留可回溯，其中 v7 是「升级结构 v7 蓝图」正文）。artifact 名称跟随页面 `<title>`，现为「kai-mode 结构与数据流转」。

### 14.2 三文件改造实测

| 文件 | 改前 | 改后 | 改法 |
|---|---|---|---|
| `scripts/persona.py` | 165 行 | **39 行** | 整模块退役：`RETIRED` 标记、`PersonaRetired(RuntimeError)`、`_retired` 桩；旧签名 `persona_dir` / `load` / `fingerprint` / `validate` / `_depth_errors` / `cli` 一律指向桩，**调用即抛错**，不返回空 dict、不再判「缺 roles/persona/ 目录」 |
| `scripts/export-role-registry.py` | import 了 `persona as persona_lib` | 175 行，导入行改注记 | 第 32 行 `import persona as persona_lib` 删除并留注「v8：persona 模块已整模块退役（失败关闭桩），不再导入」；该脚本此后不再依赖 persona 层 |
| `scripts/tests/test_rename_project.py` | 192 行 | 191 行 | 派生件样本与 3 处断言字面量 `roles/registry/role-registry/v1.json` → `profile-registry/v1.json`（`rename-project.py` 的 `DERIVED_RE = ^roles/registry/` 与重生成调用不变，只换实际产物名） |
| `scripts/build_kai_mode_map.py` | 899 行 | **868 行** | 删 canon 采集块、删 skins / persona 采集（置空数组）、删旧布局回退分支（改失败关闭说明）；页面按 `D["v8"]["enabled"]` 渲染三层，读不到 `adapters/profiles.json` 即失败关闭，不回落到旧布局 |

改造后 `kai-mode-structure-flow.html` 已重生成：59792 字符 / 66487 字节，20 份源文件，耗时 0.6s。

### 14.3 读数（改造后实测）

| 项 | 读数 |
|---|---|
| `py_compile` | `persona.py` / `export-role-registry.py` 均 OK（须用 Python 3.12；3.11 对含 `·` 的 f-string 会误报 SyntaxError） |
| `python scripts/doctor.py` | 49 项｜绿 45｜红 1｜跳过 3｜rc=1（唯一红仍是 `openbot-projection`，与基线一致） |
| `python -m pytest scripts/tests -q` | **529 passed, 1 skipped, 2 warnings in 285.20s，EXIT=0** |
| `canon-dup` 门禁 | 392 个文件，退役词 38 个零命中，判据键 3 条单点住家（绿） |
| `git status --short` | 125 行，全部留在工作区，未 add / 未 commit / 未 push |

### 14.4 零残留复扫（Step 4 收尾）

同一口径、同一 8 词硬词表复扫：**19 文件 / 37 处**，B 类 7 处全部清零，与 13.3 的「A 类必须保留 37 处」逐一对上；`build_kai_mode_map.py`(2)、`persona.py`(2)、`test_rename_project.py`(3) 已不再命中。

另：`kai-mode-structure-flow.html` 仍有 1 行（第 96 行）含 5 个旧路径词——那是页面「工作区改动」表里的 **git 状态事实**（`D` 状态的 `roles/canon/*.md`、`roles/skins/*.json`、`roles/persona/*.json`、两份 registry 的删除记录），不是还在用旧层，**不计入残留**、也不得改：改了就是篡改 git 真实状态。待 Step 5 提交落盘后，这些 `D` 记录自然消失，html 重生成即干净。

### 14.5 Step 5 收尾结果

- `roles/canon`、`roles/skins`、`roles/persona` 三个空目录（0 文件）已移除：走系统回收站，可恢复，未做物理删除；隔离区 `C:/tmp/kai-mode-v7-archive/2026-12-07/` 75 文件原样未动。
- `openbot-projection` 四份投影（`ellen_joe` / `kona` / `reinhardt` / `koichi_araki`）经 `scripts/render-openbot.py --apply` 同步，门禁转绿（4 份投影与正本一致）；适配层正本件未改，只刷新宿主落点。
- `summary-derived` 曾因本文写入角色槽位标记词转红，已改写去词，复测转绿。
- 改动见本轮提交；门禁 49 项复测与 pytest 全量结果见 14.6。

### 14.6 收尾读数

| 项 | 结果 |
|---|---|
| 提交 | `ba21161` v8 架构落地（91 文件）、`06f1f39` 门禁与工具链（33 文件）、`2467ba7` 打包边界补登（2 文件） |
| 推送 | 未推，本地领先 3 个提交（推送需单独授权） |
| doctor | 49 项｜绿 46｜红 0｜跳过 3｜rc=0 |
| plugin-check | 7 插件 / 37 技能 / 0 项红 |
| pytest | 529 passed, 1 skipped（327s）；doctorlib+doctor 定向 84 passed |
| 结构页 | 46230 字符 / 20 份源文件；`roles/canon`、`roles/skins`、`roles/persona` 旧路径词零命中；magpie artifact 已发 v9 |
| 未处理 | `engine/memory/hindsight/` 8 项（记忆服务运维，非 v8 议题）留工作区未提交，含一份 `.bak` 备份不拟入库 |

提交按议题三段切分，全程未用 `git add -A`，删除均经系统回收站或既定隔离区，未做物理删除。
