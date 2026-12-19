# 技能分类方案（v1 草稿，已被 v2 取代）

> 2026-12-19 独立核查后：本稿被 `docs/design/2026-12-19-skill-classification-proposal-v2.md` 取代。v1 两处硬错已标注：合并 13 件净减应为 12（不是 11）；其中 6 件经审查不应合并（why、codebase-design、implement-spec、claude-handoff、priest、pk），另有 5 件去向调整。以下正文保留原样作对照，请以 v2 为准。

# 技能分类方案（待团长过目，未执行）

> 2026-12-18。按六条留存条件逐件定性：①真实复用证据 ②脱离本机／人格／项目仍成立 ③唯一触发不与别件重叠 ④可执行产物 ⑤收编件须有本仓增量 ⑥触发成本对账。
> 证据缺口先说清：本机无技能调用频次遥测，本表定性以登记册摘要、触发词重叠、可移植性、fork 差异结构为据；「频次未核」处执行阶段须补 OpenBot 工作区白名单与 workflow 引用证据后再终定。
> 计数：现本体 87 件 → 留本体 52 件现名＋合并后继 1 件（writing-materials）＋新增术士 1 件＝54；合并吸收 13 件；收编件退指针 4 件；移应用层 17 件；退役 1 件（ask-matt）。54＋13＋4＋17－1（ask-matt 已计入退役）与 87 对账见文末。

## 一、留本体 active（54 件，含后继与新增各 1）

| 技能 | 干嘛 | 为什么留 |
|---|---|---|
| principles | 沟通与决策判据合集（一次一问、红线、能测别问） | B 组判据正本，多件引用它，唯一家 |
| grilling | 决策树盘问流程，一次一问到前沿清空 | C 组入口行为本体，与 grill-with-docs 分工明确 |
| grill-with-docs | 盘问并随手落 ADR 与术语，手动点名 | ADR-0074 手动入口范本，触发稳定化样本保留 |
| domain-modeling | 术语表与 ADR 格式、记录纪律 | B 组记录正本，`codebase-design` 合并落点 |
| gold | 默认入口：听懂→定域→开票→施工→审查→发货 | C 组总入口，隔壁规范指定的入口行为载体 |
| fleet | 多 agent 派工与并发内核 | C 组执行面，无替代 |
| staff | 规划方法正本（拆解、验收口径） | 术士调用的方法正本，留 |
| handoff | 会话交接文档六字段契约 | C 组交接协议，`claude-handoff` 合并落点 |
| goals | 委托榜长期目标登记 | 轻量正本，gold 收口依赖 |
| how | 只读讲清系统如何运转 | 与 why 合并后唯一只读解释件，触发低频但职责唯一 |
| sharpen | 把任务改深，产物为改写后的提示 | 产物明确，唯一触发 |
| diagnosing-bugs | 难故障先建红反馈环再定位 | 方法硬、产物可验，Matt 件中增量实在 |
| tdd | 测试先行，先红后绿 | 可直接门禁化的纪律，留 |
| code-review | 双轴审查（规范轴＋工单轴） | 本仓审查唯一面，执行走 open-code-review |
| research | 只认一手来源的查证 | 产物可核，触发唯一 |
| retro | 收尾复盘落成可执行改法 | 显式档保留，教训沉淀入口 |
| implement | 按 spec／工单逐件施工并收尾自审 | 施工主件，`implement-spec` 合并落点 |
| to-spec | 把讨论收敛成 spec 文档 | 规划链一环，显式档 |
| to-tickets | 把 spec 拆成工单草案 | 规划链一环，显式档 |
| writing-plans | 把需求写成可执行分步计划 | 与 to-spec 是先后两环，产物不重叠 |
| triage | 外部 issue／PR 分诊结论 | 显式档，来料入口唯一 |
| wayfinder | 大块活的决策地图逐票清除 | 显式档，大任务专用 |
| prototype | 一次性原型验分叉，验完即弃 | 与 prototype-demo（产品演示）产物不同，留 |
| pr | 按本仓口径写 PR 正文 | 短小高频，触发唯一 |
| to-questionnaire | 把答不了的决定写成问卷交人填 | 与在场盘问互补的异步形态 |
| loop-me | 盘问要建的工作流规格直到清楚 | 显式档，产物为工作流规格 |
| chief-of-staff | 单会话内协调子代理追长期目标 | 与 fleet 分界在单会话／跨 agent（执行时复核边界） |
| improve-codebase-architecture | 架构深化机会扫描，只出候选 | 显式档，只读扫描职责唯一 |
| git-guardrails-claude-code | 拦危险 git 命令的钩子 | 确定性门禁类，留但建议降显式档 |
| wizard | 只有人能做的步骤向导 | 显式档，安全边界职责 |
| writing-for-agents | 写 SKILL／AGENTS 的规范件 | 本仓八十余件的写作母版，留 |
| writing-materials（合并后继） | 写作三段合一：采料→编排节拍→塑形 | beats／fragments／shape 同链三环，合并为一件三段（见二） |
| fork-skills | 上游技能收编规程与对账 | E 组机器，manual 档 |
| set-kai-mode | 项目初始化安装器 | E 组装机正本，`setup-pre-commit` 合并落点 |
| upgrade-kai-mode | 框架升级 | E 组，发布链依赖 |
| kai-mode-sync | 正本全面同步固定流程 | manual 档，发布收口机器 |
| harness-audit | 技能／ADR／协议语义审计 | manual 档，治理审计面 |
| cast-route | 按域把任务派给本机另一 AI 助手 | C 组借兵机制，仍有真实使用面 |
| security-review-desk | 安全审查 | 产物与触发唯一，留 |
| card-output | 输出形态选型判据 | 输出契约的载体判据家，留 |
| diagram-design | 54 种图型渲染与校验 | 资产重、复用面大，留 |
| live-diagram-evidence | 从仓库采活证据喂 diagram-design | 与上件成对，证据链唯一 |
| accessibility-audit | 无障碍审计 | `alt-text` 合并落点 |
| design-critique | 界面审查 | 设计域质量件，触发唯一 |
| design-handoff | 设计稿交开发 | 交接产物与上件不同，留 |
| final-review | 独立终审判词 | C 组验收面，施工方不自判的执行者 |
| incident-response | 事故分级止损 | 运维域核心件 |
| runbook | 可照跑的步骤手册 | 运维域核心件 |
| make-agent | 造 agent 规格（骨、面、手） | 通用可复用，脱本机成立 |
| warrior | 编程域入口技能 | gold 定域后的施工入口壳 |
| druid | 设计域入口技能 | 同上 |
| hunter | 运维域入口技能 | 同上 |
| paladin | 治理域诊断（底账、评分卡） | `priest` 合并后治理域唯一件 |
| warlock（新增） | 规划域入口：大活先盘问出规划表 | 与 `ask-matt` 退役一进一出，净数不变 |

## 二、合并入相邻件（13 件吸收；v1 原写净减 11，实为净减 12：写作三件合一净减 2，其余 10 件各减 1）

| 技能 | 干嘛 | 并入哪里，为什么 |
|---|---|---|
| why | 只读追设计动机 | 并入 `how`：同为只读解释，触发词高度重叠，分两件增加选择成本 |
| codebase-design | 深模块讨论词汇 | 并入 `domain-modeling`：它只是术语表的一部分，不产独立产物 |
| implement-spec | 按整份 spec 一把跑完 | 并入 `implement`：同一施工动作，只差批量／逐件模式 |
| in-your-own-words | 开工前用自己的话复述对齐 | 并入 `gold` 校准段：三行习惯，不值得独立触发面 |
| wait-what | 没讲明白时换说法重讲 | 并入 `principles` 沟通段：单条行为判据 |
| claude-handoff | 会话交给新后台 agent 立即接手 | 并入 `handoff`：同一交接契约的宿主模式 |
| setup-pre-commit | 接 lint-staged 提交钩子 | 并入 `set-kai-mode`：安装选项，不是独立工作流 |
| writing-beats | 素材编排成节拍序列 | 三段合一：采料的下游，无独立入口价值 |
| writing-fragments | 从碎料挖可用片段 | 三段合一：管线的第一段 |
| writing-shape | 素材塑成成稿形态 | 三段合一：管线的最后一段 |
| alt-text | 给图片写替代文本 | 并入 `accessibility-audit`：无障碍的子项 |
| priest | 照签字处方执行清理 | 并入 `paladin` 执行段：同域同触发面，诊断与执行是两段不是两件 |
| pk | 多方案对决裁决 | 并入 `fleet`：派工内核的一个选项模式 |

## 三、收编件退回指针调用（4 件，摘本体登记，中央库留档按名取）

| 技能 | 干嘛 | 为什么 |
|---|---|---|
| setup-ts-deep-modules | 给 TS 项目接依赖巡航守深模块边界 | 极窄场景纯搬运，本仓无增量证据，指针足够 |
| migrate-to-shoehorn | as 断言迁到 shoehorn 类型守卫 | 单一迁移一次性任务，不配常驻本体 |
| scaffold-exercises | 生成练习脚手架 | 练习场景，与单人方法库定位无关的上游练习件 |
| setup-matt-pocock-skills | 给目标仓接通 Matt 工作流的向导 | 宿主是上游工作流本身，本仓装机走 `set-kai-mode`，留指针即可 |

## 四、移出本体到应用层（17 件，个人部署仓承接）

| 技能 | 干嘛 | 为什么 |
|---|---|---|
| BOOK | 私人记录官，四行回话加跨平台推送 | 个人件，本已 manual 且只给本人 |
| elite-team-intake | 冒险团自动接单分诊 | 团队应用行为，通用入口是 `gold` |
| dream | 后台记忆整理触发 | 绑本机 Hindsight 运行时，方法面留指针 |
| kai-persona-deep | 角色人设定制深挖 | 人格层，与单人方法库定位冲突 |
| kai-boom-idea-log | 未成形想法登记池 | 个人想法池应用 |
| astryx-ui | 工作台 React 界面施工 | 产品界面实现，非通用方法 |
| ui-workbench-astryx | 工作台建项目到发布 artifact 流程 | 同上，应用产品面 |
| board | 看板数据库与产物生成 | 产品面工具，方法库不需要自带看板 |
| smith | 代码结构转交互交付物流水线 | 绑本仓 Viewer 交付形态，应用层 |
| director | 分镜与成片创作 | 创作团队角色线 |
| lead-artist | 视觉产物创作 | 同上 |
| lead-writer | 文字产物创作 | 同上 |
| producer | 创作类委托立项排期 | 创作团队流程 |
| marketing | 宣发文案 | 创作／业务应用 |
| prototype-demo | 2–5 屏可点原型演示 | 产品演示形态，与 `prototype` 的验证目的不同 |
| dna-flywheel | DNA 校验与知识回流 | 绑本机 DNA 机制，运行时面 |
| set-auto-loop | 本机飞书取任务自动循环初始化 | 本机部署件，已 manual，移出合理 |

## 五、退役（1 件）

| 技能 | 干嘛 | 为什么 |
|---|---|---|
| ask-matt | 按情形推荐技能或流程的路由 | 已定退役，骨架迁入领域规范，自身条目多处悬空 |

## 六、对账

现名去向：留本体现名 52 ＋合并吸收 13 ＋退指针 4 ＋移应用面 17 ＋退役 1 ＝ 87。
执行后本体：52 现名留件中 `writing-beats/fragments/shape` 不单列（已含在吸收 13 内），留件实数以执行时 registry 为准；加上后继 `writing-materials` 与新增 `warlock`，目标 54 件。

## 七、未核项（执行前须补）

- 调用频次：无遥测，留件中 `cast-route`、`chief-of-staff`、`git-guardrails-claude-code`、`design-handoff` 等边界件的去留须以 OpenBot 工作区白名单与 workflow 引用补证。
- fork 增量：退指针 4 件的判定基于场景窄与定位外，未逐件比对本仓差异表行数，执行时以各自 `references/source.md` 复核，零改动的才退。
- 四域壳（warrior／druid／hunter／paladin）去留是本表最大保留项：若团长选 ≤45 档，这四件连同 gold 的定域逻辑要一起重评（域入口改由登记册 `domain` 字段直接路由，壳子可退）。
