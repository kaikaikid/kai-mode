# 技能总索引（人读）

> 本页只做导览和指针，不承载判据。目录/frontmatter/正文规范唯一家是 [`docs/skill-layout.md`](skill-layout.md)；分发清单唯一家是 [`.claude-plugin/marketplace.json`](../.claude-plugin/marketplace.json)；安装档位在 [`manifests/install-profiles.json`](../manifests/install-profiles.json)。

当前活动技能 38 项，分 7 个插件。每个插件是一个剧本；命令只负责加载，技能写可执行步骤。

## core · 酒馆冒险团与安装（18）

| 技能 | 干什么 | 触发 | 正本 |
|---|---|---|---|
| `BOOK` | BOOK（原书记官）：艾莲·乔（鲨鱼妹）的私人记录技能——整理会长明确要求保存的叙述，按固定四行回话格式 与 KCard 交互… | BOOK、/BOOK、书记官（兼容口令）、/书记官、记一下、写进日记、查日记、把这条推到 Gi… | `core/skills/BOOK/SKILL.md` |
| `card-output` | 对话卡片输出：把长文字回复按 7 张 active 卡组织，结构化出口（表/图/交互页）先按 本技能路由选型，。当回复会超过几… | 比较、确认、进度、追问、变更、交互页； | `core/skills/card-output/SKILL.md` |
| `dream`（已退役） | 旧后台记忆整理入口；能力并入 Hindsight 记忆桥的「深度整理」流程，触发词兼容 | dream、记忆整理、后台整理记忆、跑一轮记忆维护、把这条沉淀下来 | `Hindsight 记忆桥` |
| `elite-team-intake` | 精英团自动接单：用户只说需求时在本人职权内理解、分诊、选工具、执行与回执；越权转接，红线报会长。五席口径 | 需求、要做、开工、帮我弄、自己判断、不要问我、自动接单、少 agent 多 skill | `core/skills/elite-team-intake/SKILL.md` |
| `gold` | 康娜（主 AI 人格，通用职业名「协调调度」）的方法正文与默认入口——不是另一个角色。 金币（gold）是驱动康娜干活的代价（… | `/gold`（旧名 `/bridge`、曾用 `/guild` 兼容）、 开团 <任务>、速… | `core/skills/gold/SKILL.md` |
| `harness-audit` | 语义审计：盘技能、插件、ADR、协议的质量、重叠与过期引用，出 Keep/Improve/Update/Retire/Merg… | 发版前、月度体检、发现同一判据有两个家、或 doctor 全绿但怀疑正本已漂 | `core/skills/harness-audit/SKILL.md` |
| `how` | 只读代码导航：解释一段代码怎么运作、该放哪层、谁拥有这块，给可点证据建心智模型。 不写代码、不改设计、不开票、不自动写记忆 | /how、「这段怎么运作」「走一遍调用链」「这该放哪层」「谁拥有这块」 | `core/skills/how/SKILL.md` |
| `kai-handoff` | 把当前会话压缩成一份交接文档落 `handoff/`，供下一个 agent 续接；跨 agent 派活走项目自己的派活面（有 … | 「写交接」「handoff」「交接文档」「下一棒」。（「派活」是 loop 的子代理语义、「认… | `core/skills/kai-handoff/SKILL.md` |
| `kai-mode-sync` | 全面同步（kai-mode／OpenBot 专属，手动件）：门禁全绿→提交推送→实装拉起→技能库与宿主副本→OpenBot 投影与技能副本→文档→回执 | 全面同步、全量同步、全局同步、把 kai-mode 与 OpenBot 一起对齐 | `core/skills/kai-mode-sync/SKILL.md` |
| `kai-persona-deep` | 取深度人格层：角色扮演、或对方问个人向的问题（来历、关系、软肋、成长线）时，把角色的 depth 块读出来再接话， 别只靠常驻… | 「演一段」「你个人怎么样」「你怕什么」「我们认识多久了」，或需要角色进入某段具体关系/处境 | `core/skills/kai-persona-deep/SKILL.md` |
| `principles` | 沟通与决策原则合集：一次一问、只问可见与红线、能测就别问、一个语义一个家、缺件如实登记、 仪式随规模塌缩、输出按理解成本挑载体… | 要向用户提问、决定某事该不该问、能跑一下量出答案、写或改判据、发现缺件、 给小改动配流程、决定… | `core/skills/principles/SKILL.md` |
| `project-lead-capability` | 项目团长必备能力：自主规划、拆票、定并行串行、拉子代理、机械验收、fresh review、收口回写、AFK 推进 | 新团长、团长能力、项目 lead、自己规划拆票、拉起子代理、并行串行、速推、AFK 开工 | `core/skills/project-lead-capability/SKILL.md` |
| `role-entry` | 按需加载专家角色 profile：只做触发与指针，不复制契约 | 点名专家角色，或要调研、架构、设计、写作 | `core/skills/role-entry/SKILL.md` |
| `set-kai-mode` | kai-mode 的初始化安装入口（不是日常施工）：先看缺什么、列出推荐清单跟用户确认，再只装缺的。 覆盖：装酒馆冒险团与执行… | 新 agent 接手装配、换宿主、修技能落点、迁旧配置实例、 问「这套东西都住在哪」。不做日常… | `core/skills/set-kai-mode/SKILL.md` |
| `sharpen` | 开工前锐化：把模糊需求收敛成 5 行锐化卡（目标一句话/真正的验收/放开与补上的约束/外部核验点）。 只读；不写代码、不开票、… | /sharpen、「开工前先锐化」「这活到底要什么」 | `core/skills/sharpen/SKILL.md` |
| `staff` | 参谋部：把一句模糊需求收敛成能开工的规划表与拆票草案。由项目团长在需求大、方向未定时调用， 不再是对外入口，也不执行施工 | 项目团长判断需要先规划；用户说「先规划」「别急着做」「想清楚再做」 | `core/skills/staff/SKILL.md` |
| `upgrade-kai-mode` | 把已装配的 kai-mode 从旧版升到新版：先读装机回执与漂移表出升级清单，用户拍板后备份、 升源仓、回写技能、迁移配置实例… | `/upgrade-kai-mode`、升级 kai-mode、已装的 kai-mode 怎么… | `core/skills/upgrade-kai-mode/SKILL.md` |
| `why` | 只读溯源：回答一段代码或一个决策为什么长这样，七类证据源逐类盘点后给置信度。 不改 issue/PR、不写文件、不自动写记忆 | /why、「为什么这样」「当时为什么选它」「这阈值哪来的」「回归/复盘根因」 | `core/skills/why/SKILL.md` |

## board · 看板（1）

| 技能 | 干什么 | 触发 | 正本 |
|---|---|---|---|
| `board` | 看板展示形态（Board）：一块板 = 一个 SQLite 库 ＋ 一份板配置 ＋ 两个产物。 采集… | /看板、刷新任务看板、看现在在施工什么、给这个仓装一块板 | `board/skills/board/SKILL.md` |

## intake · 想法池（1）

| 技能 | 干什么 | 触发 | 正本 |
|---|---|---|---|
| `kai-boom-idea-log` | 收想法：全文落项目配置 paths.ideas_dir 下的一天一份文件，想法池汇总票只贴简述（不回堆长文）。 只收不开票、不… | 康娜分流到想法；用户说「记个想法／丢进想法池」 | `intake/skills/kai-boom-idea-log/SKILL.md` |

## ops · 事故与运维（2）

| 技能 | 干什么 | 触发 | 正本 |
|---|---|---|---|
| `incident-response` | 事故处置：先分级与止损，再记录时间线，最后出复盘与后续票；不在事故中改产品代码。 不做：不接监控就不编造指标，不猜根因，不把「… | 说「出事了」「线上挂了」「告警」「事故复盘」「postmortem」 | `ops/skills/incident-response/SKILL.md` |
| `runbook` | 运维手册：把一件会重复做的操作写成可照着跑的步骤，每步带预期结果与失败分支。 不做：不写没有验证办法的步骤，不把破坏性动作藏在… | 说「写个 runbook」「运维手册」「这个操作怎么重复做」「上线步骤」「回滚步骤」 | `ops/skills/runbook/SKILL.md` |

## studio · 武器集（13）

| 技能 | 干什么 | 触发 | 正本 |
|---|---|---|---|
| `accessibility-audit` | 武器｜无障碍审计：按 WCAG 2.2 逐条带证据审页面，出严重度与修法，不出合规声明 | `/a11y`，或说「无障碍审计」「WCAG 审查」「键盘走一遍」 | `studio/skills/accessibility-audit/SKILL.md` |
| `alt-text` | 武器｜替代文本：按图片用途写可直接复制的 alt 文本，含装饰图与图表规则 | `/alt`，或说「替代文本」「alt 怎么写」「图片描述」 | `studio/skills/alt-text/SKILL.md` |
| `astryx-ui` | 只在「新建 React 19+ 界面／原型／内部工具」或「项目已依赖 @astryxdesign/*」时使用本地 Astryx… | 新建 React 页面、React 原型、内部工具页面、Astryx 组件库、astryx 设… | `studio/skills/astryx-ui/SKILL.md` |
| `design-critique` | 武器｜设计评审：按任务给界面排出优先级的可执行改法，只出清单不动文件 | `/critique`，或说「评审这个界面」「先改哪里」「设计评审」 | `studio/skills/design-critique/SKILL.md` |
| `design-handoff` | 武器｜交付规格：把设计稿写成开发不用猜就能建的规格，并列出偏离设计系统的数值 | `/handoff`，或说「交接规格」「开发照着建」「出交付规格」 | `studio/skills/design-handoff/SKILL.md` |
| `director` | 武器｜分镜成片：分镜、动态分镜、节奏、声音、成片。 归 岸边露伴（造境艺术家）调用；用户点名时直接调用。 产出＝分镜表 ＋ 动… | `/director`，或说「分镜」「剪辑」「成片」「配音」「节奏」 | `studio/skills/director/SKILL.md` |
| `final-review` | 武器｜交付终审：独立验收，逐条对委托与清单核证据，出 verdict=accept|return|defer。 由 fresh… | `/review`，或说「终审」「审片」「验收」「过一遍」 | `studio/skills/final-review/SKILL.md` |
| `lead-artist` | 武器｜视觉成稿：风格板、角色、色彩、版面、成稿。 归 岸边露伴（造境艺术家）调用；用户点名时直接调用。 产出＝风格板 ＋ 色脚… | `/artist`，或说「画」「风格板」「角色设定」「排版」「配色」 | `studio/skills/lead-artist/SKILL.md` |
| `lead-writer` | 武器｜剧本文案：故事骨架、剧本、台词、文案、字幕。 归 岸边露伴（造境艺术家）在创作任务中调用；用户点名时直接调用。 产出＝稿… | `/writer`，或说「写稿」「改文案」「剧本」「台词」 | `studio/skills/lead-writer/SKILL.md` |
| `marketing` | 武器｜物料投放：把作品包装成能到达受众的物料，排渠道与投放节奏，回收数据。 归 岸边露伴（造境艺术家）在创作任务中调用；用户点… | `/marketing`，或说「宣发」「投放」「物料」「渠道」「推一下」 | `studio/skills/marketing/SKILL.md` |
| `producer` | 武器｜立项排期：把一件创作类委托拆成可交付的阶段、排期与验收标准。 归 岸边露伴（造境艺术家）用于创作委托；康娜可转派。 产出… | `/producer`，或说「立项」「排期」「开个创作项目」「这活怎么拆」 | `studio/skills/producer/SKILL.md` |
| `prototype-demo` | 武器｜可点原型：把想法做成 2–5 屏可点击静态原型，附点击路径证据与发布门槛 | `/proto`，或说「做个能点的原型」「点击演示」「先走一遍流程」 | `studio/skills/prototype-demo/SKILL.md` |
| `security-review-desk` | 武器｜安全审查：从入口与信任边界找具体风险，按影响排序，每条给代码证据与最小修法 | `/security`，或说「安全审查」「安全审计」「威胁建模」 | `studio/skills/security-review-desk/SKILL.md` |

## engine · 执行内核（2）

| 技能 | 干什么 | 触发 | 正本 |
|---|---|---|---|
| `fleet` | 执行内核（由项目团长调度）：一张票一个 run，主会话规划与验收，宿主自己的子代理执行； 一个 run 集合的并发上限是 ru… | — | `engine/skills/fleet/SKILL.md` |
| `pk` | 通用对比分析 PK：对项目/图像/文章等多对象做维度化对比，输出图表与结论。 不做：不改代码、不开票、不走施工流水线、不做单对… | `/pk`、`/PK`、`/对比`，或用户说「PK」「对比」「比一比」「PK 一下」 | `engine/skills/pk/SKILL.md` |

## dna · DNA 飞轮（1）

| 技能 | 干什么 | 触发 | 正本 |
|---|---|---|---|
| `dna-flywheel` | DNA 飞轮：视觉 DNA 阅卷的数据工程入口。一个入口七个子命令，v1 只实现 validate（规则校验）／evaluat… | 说「DNA 飞轮」「视觉 DNA 校验」「跑 validate/evaluate/reflux」 | `dna/skills/dna-flywheel/SKILL.md` |

## 校验入口

- `python scripts/plugin-check.py`——清单、目录、版本锁、档位。
- `python scripts/doctor.py --with-tests`——全仓门禁。
- 新增技能按 `docs/skill-layout.md` §7 三步走；加完才算数。
