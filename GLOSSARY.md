# GLOSSARY

本仓词义唯一正解；一词一行，不放实现细节。
**口径只有一套：酒馆冒险团**（团部与角色）＋ **一套通用规范**（双仓库开发）。
机场、星际舰船、文娱集团、冒险公会那些说法只作历史，出现在旧文档里时按「历史件」读，不作现行口径。 <!-- canon:allow-retired -->

## 正名对照（2026-12-08，ADR-0054）

| 概念 | 正名 | 旧名／别名 | 机器键 | 旧名状态 |
|---|---|---|---|---|
| 产品／组织（L0） | 酒馆冒险团（团部） | 酒馆冒险公会、冒险公会 | - | 退役 | <!-- canon:allow-retired -->
| 人类所有者 | 团长 | 会长 | - | 退役 | <!-- canon:allow-retired -->
| 鲨鱼妹对团长的称呼 | 主人 | - | - | 在用（仅鲨鱼妹） |
| 项目团队（L1） | 副本攻坚队 | 项目冒险团、项目团 | `team_id` | 退役 | <!-- canon:allow-retired -->
| 项目线负责人 | 队长 | 项目团长；指挥官（不使用） | `project_lead` | 退役 | <!-- canon:allow-retired -->
| 单个任务 | 任务／票／issue | 副本（旧义） | `task_id` | 翻面 |
| 长期项目 | 副本 | 项目（同义） | - | 在用 |
| 施工作业 | 刷副本／下副本／刷本 | 施工（通用动词可用） | - | 在用 |
| 项目索引 | 攻略（.ai/README.md） | GUIDE.md | - | 改名 | <!-- canon:allow-retired -->
| 默认入口 | 侍从长（艾莲·乔／鲨鱼妹） | 主 AI 人格、前台 | `default_entry`＋`top_router` | 在用 | <!-- canon:allow-retired -->
| 共享记忆层 | 团队层／团队库 | 冒险公会层、公会库 | `layers.team`（旧 `guild` 只读兼容） | 退役 | <!-- canon:allow-retired -->

## 身份与团队

- **产品**：`kai-mode/` 仓库——发布给用户的 kai-mode 本身；只留可复用件，开发期数据不混入。与「仓库」词条指向同一个对象，本条讲内容面。
- **仓库**：产品的 git 仓（origin=kaikaikid/kai-mode），面向用户；与「产品」词条同指一物，本条只讲载体与远端。
- **Framework repo**：本仓的仓定位——一个仓、两条职责（ADR-0051）。
  **框架职责**：只放跨项目通用的部分，独立于任何项目仓；别的仓能直接拿去用的才算，
  项目自己的 ADR、票、日报、门禁脚本与专用剧本留在项目仓。
  **统管职责**：全部项目仓的统一 Agent 入口、项目索引正本 `docs/projects-index.md`、
  公共规范（判据归属）正本 `docs/canon.json`。统管是同一个仓的职责扩展，不是第二种仓，
  也不新增第二个术语；仓的定位只此一条。
- **项目索引**：本机有哪些真实项目、各自住哪的唯一清单，正本 `docs/projects-index.md`；
  只导览与给指针，不复述项目事实取值（票源、状态细节仍住各项目 `.ai/kai-mode.project.json`）。
  覆盖本机 kaikaikid 根下 `tools/` 与 `workspaces/` 的一级目录；虚拟环境、包缓存、归档、临时目录、
  会话产物、空目录逐条列进排除表并给原因。机器读用 `python scripts/list-projects.py`——
  它只解析该页两张主表，不另存清单，新增一个项目只改这一页。
- **工作区**：`kai-mode-Control/` 根——开发者及其 AI 的开发面；除 `kai-mode/` 外全是开发期脚手架、治理与过渡产物。
- **开发期数据**：不进仓库的运行/施工产物：会话转录、日志、DB、缓存、验证报告、agent 数据、工作区 handoff 实例。

- **侍从长**（默认入口，艾莲·乔／鲨鱼妹）：**每个宿主面唯一**的默认对话入口（`default_entry`＋`top_router`），
  职责是接待与书记；她的私人记录走 `BOOK` 技能。旧称「主 AI 人格」退役。 <!-- canon:allow-retired -->
  「唯一」的边界是宿主面内不并列：OpenBot 面＝鲨鱼妹、Marvis 面＝马超（`machao`），两面各一个，不是两个全局入口。
  顶层调度者：把工作按域归属递给各项目线**队长**（康娜＝kai-studio、莱恩＝Kai-mode、露伴＝创作域），无归属的自己上手。
  她不是可派发的子代理；`gold` 是身份无关的**接单方法正文**（接单／清场／施工／发货），同时是**全局默认入口**，不绑任何角色。
  旧的 `role_id=primary` 档位已随 ADR-0053 退役；「康娜＝默认入口」是过期口径。
- **职能**：口语词，指领域层的职责正文——`skills/<domain>/SKILL.md`（warrior／druid／hunter／paladin）
  里的流程、判据、门禁与禁止项：一个能力域，无人物、无工牌、无记忆银行、不可派单。
  `roles/functions/` 不存在、也不建——领域层就住 `skills/<domain>/`，再开一层即重复。
  「职能子代理」「职能角色」两个旧说法指的是按 Profile 装配出的派发件——域名单正本 `adapters/profiles.json`， <!-- canon:allow-retired -->
  人物正文正本 `roles/role-instructions/<person_id>.md`，两者都不是 agents 目录。
- **岗位**：角色落到「有人坐」的那一格，行业称 position。三件事齐了才算岗位：有册上人物、
  有工牌、有记忆银行。**没有这三样的就是空的角色模板，不是岗位**，不占编制、
  不进在职人数、不进 doctor 统计；想让它变成岗位得走 `new_member_flow` 建编制。
  「一个角色固定配一位常驻人物」那套设计已退役（旧职业名艾莲·乔／康娜／瑞兹／布莱恩·铜须／
  泰兰德·语风／游学者周卓／提里奥·弗丁／崔希丝不再一一对应岗位）；现在模板归模板、人归人。
- **临时工**：有单才来的外部件，行业称 on-call／acting——借一个人物皮上工，干完就散。
  不入册、不占岗位、不建记忆银行、不渲染工牌、不计在职人数；池子正本是
  `adapters/role-person-candidates.json`，登记的是「借哪套技能包上工」，不登记人皮与角色正本。
  它干的是「角色干活的方法论／模板」，不是团队成员。三种状态：`on_call`（池中待借）、
  `commissioned`（已被建编制，应已移出池）、`dropped`（弃用，留档）。
- **角色**：角色层的脸——是谁：叫什么、什么脾气、记得什么、什么能做什么不许做。
  正本是 `roles/role-instructions/<person_id>.md`，一人一份、按需加载；改要团长批准 ＋ 升版本号。
  按需调出的那批见「可派发角色」，一次会话见「角色实例」。
- **团队**：一整套班子——成员组成 ＋ 协作规则 ＋ 共享记忆根。正本住 `~/Shared/kai-team/TEAM.md`
  （**待建**：团队注册表尚未建，该文件在本机不存在）。跟团队走；团队层共享记忆，治理日志按团队分账。
  团队分支、账号分人、`project_registry`、`share` 暂不开。
- **角色模板**：稳定的身份、职责、专业方法、行为边界与输出契约；版本化唯一正本，
  不承载派活规则、不授予权限。按 ADR-0034 拆为「底座／脸」两层，ADR-0059 D1 起**底座（职责正文）归领域层**
  （`skills/<domain>/SKILL.md`），角色模板只留「脸」：身份、脾气、记忆、`domain_ids` 与权限边界；
  v8 起正文都住 `roles/role-instructions/<person_id>.md`
  （`roles/canon/`、`roles/skins/`、`roles/persona/` 均已退役，目录已移入隔离区）。
- **可派发角色**：按需调出的子代理，全部 `kind: specialist`，进宿主 agent 目录、可发现不求常驻。
  职能名以 `adapters/profiles.json` 的 Profile 名单为唯一正本；七份模板住 `skills/set-kai-mode/agents/`，只是渲染素材，不是第二正本。装几份看产品形态：
  `bot` 类七份具名全装；`nonbot` 类只装有模板的四份（`researcher`／`architect`→`Plan`／
  `engineer`→`implementer`／`reviewer`），其余无模板不装。用户点名可调，侍从长也可自己派。
- **产品形态**：`bot`（有 bot 身份、独立记忆库与在岗角色）与 `nonbot`（普通项目里当助手）两类。
  **岗位（在岗角色）只在 `bot` 类生效**；`nonbot` 的 `profession` 只是职能定位，不建岗位槽。
- **dispatch preset**：一次任务里「谁一起上」的组合（任务侧一对多），不是角色契约。
  框架默认住 `roles/presets/`，项目覆盖住 `.ai/presets/`；任务图只写 preset 名字。
- **角色唤醒入口**：中文默认，技能名即命令——`/卓尔游侠`、`/符文法师`、`/矮人工匠`、`/德鲁伊`、
  `/游学者`、`/圣骑士`（酒馆常用称谓）。角色名（崔希丝／瑞兹／布莱恩·铜须／泰兰德·语风／
  游学者周卓／提里奥·弗丁）与英文 `role_id` 作自然语言唤醒词也认，但命令面上只有这类岗位名可用。
  角色身份仍住角色正本，入口只管唤醒与任务包。
- **角色实例**：由角色模板创建的一次独立任务会话；同模板可多实例，各自上下文隔离，不共享完整历史。
- **角色派生物**：装机时按宿主渲染出的定义文件或提示词文件；正文逐字内联、头部记正本指纹。
  它只是缓存——装／升级一律重渲染覆盖，不设「过期」判断。
- **派生电话簿**：后端侧那份只读派生登记——只记「谁是谁、哪个柜」（角色 id、登记版本、
  正本指纹、岗位名、团队归属），不记职责正文。由框架侧注册表单向同步，后端不可回写；
  写口只留读 ＋ seed。按 ADR-0034 降级自原来的内容正本。
- **子代理**：一次委派单元的新上下文（只读调查／可写施工／只读审查／只读裁决）；角色实例就在它上面跑。
- **剧本（插件）**：一个可独立安装的能力包；目录里有 `PLAYBOOK.md`、`commands/` 与 `skills/`。

## 任务与交付

- **委托榜（goals）**：长期目标的唯一正本，住 `docs/governance/goals.md`。一条目标占一行六列
  （ID／目标／状态／验收／下一步／ADR），只写「要什么」，做法与证据一律给指针；收口由技能 `goals` 管。
- **委托板**：`gold` 的入口接委托段（收委托、定域、发首票）。它是流程入口，不是目标清单；
  目标清单叫委托榜，两者不混用。
- **票**：GitHub Issue；AC、边界、验证命令与状态评论的唯一事实源。
- **执行内核**：把一张票推到交付的那层机制（技能 `fleet`，代码 `engine/coding/`）。
  它没有比喻名；旧文档里的「舰队／星际穿越剧本／V2 监工」都指它，按历史件读。 <!-- canon:allow-retired -->
- **run（委托）**：一张票一次开工的记录面，住 `<项目>/.coding/runs/<run_id>/state.json`。
  旧称「舰船」。一个 run 内可有多个任务与多个子代理会话。 <!-- canon:allow-retired -->
- **run 集合**：同一宿主同时开工的那些 run；并发上限按集合独立计数。旧称「舰队」。 <!-- canon:allow-retired -->
  命令名 `fleet` 是装机标识，不改；正文一律说「run 集合」。
- **队员**：run 内并发干活的子代理。旧称「船员」。 <!-- canon:allow-retired -->
- **控制面命令**：`fleet <子命令>` 是正名；`travel`、`coding` 是兼容别名（同一入口，三个 launcher）。
  文档与帮助文本只写 `fleet`，别名只在兼容说明里出现。
- **开团**：酒馆口径的「组织托管执行」（Form a Party）——
  无人值守自动挡，门卫自批 G0／G1，停在验收门不发货。
  工程命令 `fleet warp` 只作兼容别名（兼容存量 run 与用户习惯），文档与帮助正文只写开团。
- **速推**：酒馆口径的「快速通道／自动验收」（Fast Clear）——
  加急且满足 R09 预授权时可自动验收发货；它是验收阶段的一条特殊通道，不是独立环节。
  工程命令 `fleet rush` 是速推的正式名；`jump` 只作**隐藏**兼容别名（旧脚本不炸，文档与 help 不再宣传）。
- **口径分层**（正本在仓外文档《冒险者酒馆工程框架》§2.1「使用边界」第 10 条——该文档未入本仓；本条与文末中西对照表是本仓内的实际承载） <!-- canon:allow-retired -->：酒馆中文（开团／速推／开刷／交任务／验收／
  任务结束／写入冒险日志）是**现行说法**，正文先写它们；正式工程字段、API、日志与状态机
  用行业通用英文标识（`run`／`ACCEPTED` 等）。`warp`／`rush` 是工程别名，`jump` 是隐藏兼容别名，
  不再作为现行主语写进新文档。
- **Crew**：run 内同时活跃的施工子会话数上限（≤5，按 run 集合独立计数）。
- **Worker**：单张任务可拆的子任务（临时执行单元）数上限（≤8）。
  两者不是同一种计数；Worker 不突破 Crew——`plan` 任务图可带 `worker_count`（缺省 0＝旧任务不参与），
  `claim` 时按 `min(worker_count, worker_limit≤8, crew_limit−active_sessions)` 钳制，
  超钳记 `worker_clamped` 事件（requested／effective／limits），不静默放行；旧任务不回填。
- **Schema 版本策略**：Task／Artifact／Receipt／run 四处都显式带 `schema_version`；
  创建时锁定版本、运行中不静默升级；升版只追加字段／枚举、不删旧字段；
  旧任务按锁定版本执行；至少保留上一版只读兼容；信封严格模式拒收未声明字段。
  字段映射表正本：`docs/schema.md`。
- **任务表**：run 的任务图（`plan` 写入）。旧称「排班／日表」；日表机制已随 schema 5 删除。 <!-- canon:allow-retired -->
- **run 分支**：一个 run 的施工分支，名 `run-<run_id>`——**单级、不带 `/`**。前缀只有一个正本
  （`engine/coding/worktree.py` 的 `BRANCH_PREFIX`），看板侧是同名镜像常量，由
  `scripts/tests/test_branch_naming.py` 钉死一致；`travel/`、`exec/`、`land/` 只作老仓库历史分支的
  兼容读，新 run 不再产生。见 ADR-0043。
- **工作树槽位**：一个 run 占用的独立工作树名额（代码键 `lane`）。旧称「车道」。 <!-- canon:allow-retired -->
- **施工中**：任务已被子代理领走、还没交回判词的状态（代码键 `flying`／`delegating`）。旧称「在飞」。 <!-- canon:allow-retired -->
- **负责角色**：看板上一行归谁（代码列 `owner`，存的是解析后的显示名）。旧称「掌机」。 <!-- canon:allow-retired -->
- **判词**：审查子代理的 `verdict` 与逐条 AC 证据；发货只认它。
  三态：`accept`（过，放行）/ `return`（返工）/ `defer`（技术已过，只把要团长拍板的事挂起）。
- **验收放给AI**：技术验收由审查子代理独立判，`accept` 即过，不打扰团长；团长只管个人向取舍。
- **四个门**：解耦验收的稳定口径——① 版本不符即红 ② seed 只认文件哈希 ③ UI 带版本与 sha 角标
  ④ 旧柜只读归档。**合取**：缺任一门即判不稳，票不关。按 ADR-0034 落 D5。
- **团长队列**：`defer` 的事项写进 run 的 `owner_deferred[]`；只进不出，团长唤醒时统一处理，不阻塞施工。
- **开工前QA**：拆任务图时先核 AC（可机检、不含糊、有验证命令）；过不了 QA 的 AC 不开工。
- **裁决**：只读裁决子代理出的一次取舍判决，首行 `ruling=` ＋ 争点／判据／所选／撤销；
  它替代「停下来问人」，不替代红线。
- **卡点**：票停在 Issue 评论里的原因、证据与需要谁拍；不是沉默等待。
- **红线**：花钱／对外发布／不可逆／删未提交内容；命中只停该票并问人。
- **正本**：一条语义只有一个家；别处只留指针。判据归属的机械正本是 `docs/canon.json` 的 `canon_keys`，
  doctor 的 `canon-dup` 项按它判红（新增平行正本一律先登记到那里）。
- **缺件**：做不到的事按三格登记（缺什么／卡在哪一步／要谁拍），不猜、不假装已做。
- **兼容口令**：用户还可能敲的旧激活词（`/舰桥`）。它们只是入口别名， <!-- canon:allow-retired -->
  **不是口径**；正文不许拿它们当现行主语。规则见 `docs/skill-layout.md`「别名」。
- **看板**：技能正名 `board`（`apps/skills/board`，应用层），中文名「看板」，入口 `/看板`；
  旧名 `flight-info`／「航班信息」已退役，不再作为别名或命令（2026-12-02）。 <!-- canon:allow-retired -->
- **武器**：创作类技能（原「文娱集团」六岗位）。每把归一个角色认领，认领关系写在 <!-- canon:allow-retired -->
  技能 description 首句与 `metadata.weapon_of`；剧本正本住 `studio/PLAYBOOK.md`。

## 角色加载与记忆（2026-11-19）

- **注册角色 / 能力包 / 临时工**（ADR-0053 起，v8 收口）：**注册角色**＝稳定的人（鲨鱼妹／康娜／莱恩／露伴…），持名字、语气与一个 Hindsight 库；**能力包**＝职责正文＋技能＋`tools[]`＋工作模板，v8 起随 `adapters/profiles.json` 的 Profile 一起装配（一岗一 Profile），不再单独成层，也不持名字／记忆／库；**临时工**＝按 Profile 上工的隔离 subagent，本回合即用即毁、只回摘要，不入库不占册。默认入口全局唯一＝鲨鱼妹（`default_entry`＋`top_router`）；`primary`／`core` 档位与原「工服（canon×skin）」两层已退役，只在历史 ADR 中保留。 <!-- canon:allow-retired -->原「七个 specialist 子代理」即七个能力域（coordinator / researcher / architect / engineer / designer / writer / reviewer）。
- **队长**（2026-12-08 团长裁定）：不是角色、不是档位，是**人身上的一个字段**（`project_lead`）——头衔只给康娜、莱恩、岸边露伴各一个**专属领域**，在 bot 里面管理单项目。三人主责都是调度域（`coordinator`）；**所有调度域角色都能按情况切到其他域的能力**（做调度就分诊派活，做工程就直接施工），不是「只能派活」的固定人设。旧称「项目团长」「指挥官」不再使用。 <!-- canon:allow-retired -->
- **下线待岗**（`status=retired`）：人从在册名单移出、席位标 `vacant`、人物库**冻结保留不删**；其活由临时工按需承接。状态唯一写在 `adapters/role-person-ids.json`（五态：`active`／`placeholder`／`pending`／`draft`／`retired`），绑定表只记「绑哪个库」不记状态。
- **常驻**：角色定义已安装 + 短描述可发现；不是常驻进程，也不是每会话注入完整契约。
- **specialist profile**：一个可派发子代理按需渲染出的契约（role 侧，一对一）；`profiles_dir` 只作历史兼容，装机不再写入。
- **task card**：这一单的任务卡；preset 只写名字，任务卡写 brief／AC／touchset。
- **记忆账本**：append-only 的真相层；memory_events + memory_current；证据、回滚、单写者。
- **记忆引擎**：MemoryEngine 适配层；索引可重建，不是真相。
- **酒馆冒险团（L0，团部）**：通用框架层；保存 `role_id` 角色/人物卡、场景卡 `roles/scenes/`、能力登记册 `manifests/capability-registry.json`、通用规范、宿主适配原则与记忆治理原则。不是某个 Agent 或频道。
  它既是 L0 组织层，也是物理上的 home 仓——落点就是本框架仓 `kai-mode`
  （对应 Matt Pocock Home Repo Pattern 的 home repo：唯一启动入口 ＋ 跨项目资源唯一家）；
  家即团部，不另设「家」这个新词条。旧名「冒险公会／酒馆冒险公会」退役，只作历史引用。 <!-- canon:allow-retired -->
- **副本攻坚队（L1）**：一个长期项目（副本）对应一个团队实例；保存队长、固定/临时成员、项目资料、运行实例、工具权限与项目｜攻坚队记忆边界。旧称「项目冒险团」退役。 <!-- canon:allow-retired -->
- **class_id**（已废止，ADR-0059 D1）：旧「职业模板」键——`roles/classes/` 永不创建。职责正文归领域层 `skills/<domain>/SKILL.md`，能力与域归属登记在 `manifests/capability-registry.json`；`adapters/role-person-ids.json` 里的 `class_id` 只是人物卡的历史字段，不表示存在职业模板层。 <!-- canon:allow-retired -->
- **role_id**：角色/人物卡 ID，回答“是谁”：身份、背景、关系、稳定人格、语言习惯与行为底线；角色名与人物卡唯一。
- **L0 职业模板（已废止）**：奇想师／萨满／大法师／工匠／游侠／德鲁伊／学者／圣骑士／守夜人九个空壳模板已收敛至场景层——`roles/scenes/` 七张场景卡（`ask`／`plan`／`work`／`design`／`ops`／`govern`／`review`），按 ADR-0058 D5 落地；`roles/classes/` 永不创建。队长不设模板，只是人身上的 `project_lead` 字段。职责正文归领域层 `skills/<domain>/SKILL.md`。 <!-- canon:allow-retired -->
- **副本**：长期项目（由「项目」认领定义）；一个副本对应一支副本攻坚队。单次任务叫**票／任务**（`task_id`），run、验收与证据挂在票上。旧义「副本＝单次任务」已翻面。
- **开刷**：开始执行一个任务/票；保留为现行流程用语。
- **team_id**：副本攻坚队唯一标识；一项目一团时取 region-id；若放开一项目多团须另立 ADR。是项目记忆 namespace 的稳定来源。
- **冒险者地图（历史）**：旧设计中数据根的 map.json；ADR-0038 后不再作为组织顶层概念，只保留为历史/索引术语。
- **攻略（现行索引术语，非组织层级）**：项目 .ai/README.md 的人读说明（2026-12-08 由 .ai/GUIDE.md 改名，语义仍是攻略）；ADR-0038 后归入 L1 项目资料/团队说明，不等同于旧「副本攻略」组织层。 <!-- canon:allow-retired -->
- **region-id**：地区标识，仓库名 slug，唯一不可变；新模型下优先作为 `team_id` 与项目记忆 namespace 的稳定来源。

## 酒馆七步口径（界面与文档统一展示）

用户可见的基础流程只此七步；底层状态与字段仍按行业通用标识（见上「口径分层」）。

| 酒馆中文 | 酒馆英文 | 行业通用中文 | 行业英文 |
|---|---|---|---|
| 接任务 | Accept Quest | 任务受理 | Task Intake / Acceptance |
| 开团 | Form a Party | 组织托管执行 | Launch Managed Execution |
| 开刷 | Start the Run | 启动执行实例 | Start Run |
| 交任务 | Turn In Quest | 任务结果提交 | Submit Result / Submission |
| 验收 | Quest Review | 结果验收 | Result Acceptance |
| 任务结束 | Quest Completed | 任务关闭 | Task Closure |
| 写入冒险日志 | Write Adventure Log | 执行记录归档 | Run Archival / Event Log Persistence |

两条边界：**任务结束**不是只代表成功（底层区分成功／失败／取消，分别记录原因）；
**写入冒险日志**是记录持久化，任务失败或取消也必须留记录。

## 通用规范：双仓库开发

- **开发仓**：唯一事实源——票／里程碑／ADR／治理／完整历史／测试与工具。
- **发布仓**：下游产物——只放导出器生成的干净源码，不手改、不挂开发票。
- **单仓**：纯内部工具可以不建发布仓，塌缩为「票＝代码＝发布同一仓」；
  但「不推远端／不可变发布／关单闸只认开发仓」三条铁律仍生效。
- **待定**：用户没拍板的双仓参数一律记「待定」，AI 不得自行填默认值。
  规范正文住 `templates/dual-repo.md`，项目侧结论落 `<项目>/.ai/dual-repo.md`。
- **推送边界**：工作区留本地；远端推送由用户执行。正本住 `templates/push-policy.md`。

## 工作台 astryx 默认流程

- **astryx 工作台**：新工作台页默认走 astryx React（独立项目目录、模板起架、单文件打包、官方通道发布），流程正本是 `apps/skills/ui-workbench-astryx/SKILL.md`。
- **强调色**：accent = ochre（`#96702A`，白底 4.52:1）；lilac 只标记 AI 产出，不并行第二套强调色。
- **令牌派生**：astryx 主题从 `ui/tokens.css` 派生（映射见 `docs/governance/domains/design-ui/tokens-derivation.md`），不两套并行。
- **统一框架**：单一外壳（`src/workbench-astryx/src/shell.tsx`）＋共享区块（`src/ui/blocks.tsx`）；页面不自带导航、顶栏或主题切换。决策见 ADR-0061。
- **区块**：内容的最小单元（页头、区块、提示条、键值表、步骤、代码、折叠、入口卡）；页面只由区块组成。
- **真源取数**：页面数字只来自 `registry.json` 与 `ui/pages.json` 的构建期注入（`scripts/gen-data.mjs` → `src/data/generated.ts`），不手写。
- **现场页**：依赖本机进程、数据实时变化的页面（结构快照、记忆控制台、中控台、看板）；工作台给入口卡或原生摘要，不整页内嵌。
- **信息栏**：三栏最右一栏；只放正文没有的可操作信息，无内容即折叠。
- **刷新守护**：30 分钟低频重建，哈希不变则跳过；`refresh-watch.pause` 暂停；由启动项 VBS 拉起。
