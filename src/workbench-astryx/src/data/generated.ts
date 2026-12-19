// 自动生成：node scripts/gen-data.mjs；不要手改。
// 真源：registry.json（skills 90 / plugins 7）＋ ui/pages.json（13 个导航项）
export const DATA = {
  "sourceHash": "f4ce9c9b8df341e0a00538f37b91bd64346b51d4893fd15e40b328c5ca5b3079",
  "skills": 90,
  "plugins": 7,
  "tierCounts": {
    "core": 67,
    "board": 1,
    "intake": 1,
    "ops": 2,
    "studio": 13,
    "engine": 5,
    "dna": 1
  },
  "pluginsDetail": [
    {
      "name": "core",
      "displayName": "酒馆冒险团与安装",
      "description": "侍从长（鲨鱼妹）与七位可派发角色、装机、升级、交接与原则合集。",
      "version": "1.5.0",
      "count": 67
    },
    {
      "name": "studio",
      "displayName": "武器集",
      "description": "十二把可复用武器：立项排期、剧本文案、视觉成稿、分镜成片、设计评审、交付规格、可点原型、替代文本、无障碍审计、安全审查、交付终审、物料投放；按角色认领，侍从长或用户点名调用。",
      "version": "1.1.0",
      "count": 13
    },
    {
      "name": "engine",
      "displayName": "执行内核",
      "description": "一个 issue 一个 run：主会话规划与验收，宿主原生子代理执行；含自有方法件 pk、活证据图表；通用方法按名用宿主中央库原版。",
      "version": "0.8.0",
      "count": 5
    },
    {
      "name": "ops",
      "displayName": "事故与运维",
      "description": "事故分级、时间线、复盘补票；可重复运维步骤与回滚。",
      "version": "1.0.1",
      "count": 2
    },
    {
      "name": "board",
      "displayName": "看板",
      "description": "Board 看板：SQLite 落库，出 board.json 与 index.html。",
      "version": "1.4.0",
      "count": 1
    },
    {
      "name": "intake",
      "displayName": "想法池",
      "description": "收想法：全文落盘，汇总票只贴简述。",
      "version": "1.0.1",
      "count": 1
    },
    {
      "name": "dna",
      "displayName": "DNA 飞轮",
      "description": "视觉 DNA 阅卷的数据工程入口：一个入口七个子命令，v1 实现 validate／evaluate／reflux；只读文件＋算数＋产提案，不写正本。",
      "version": "0.1.1",
      "count": 1
    }
  ],
  "pages": 13,
  "nav": [
    {
      "group": "上手",
      "items": [
        {
          "id": "what",
          "label": "这是什么",
          "artifact": null,
          "file": "manual/index.html",
          "status": null
        },
        {
          "id": "install",
          "label": "装好它",
          "artifact": null,
          "file": "manual/install.html",
          "status": null
        }
      ]
    },
    {
      "group": "日常",
      "items": [
        {
          "id": "tickets",
          "label": "开票与施工",
          "artifact": null,
          "file": "manual/tickets.html",
          "status": null
        },
        {
          "id": "progress",
          "label": "看进度",
          "artifact": null,
          "file": "manual/progress.html",
          "status": null
        },
        {
          "id": "studio",
          "label": "创作体系",
          "artifact": null,
          "file": "manual/studio.html",
          "status": null
        },
        {
          "id": "others",
          "label": "其他能力",
          "artifact": null,
          "file": "manual/others.html",
          "status": null
        }
      ]
    },
    {
      "group": "卡住了",
      "items": [
        {
          "id": "troubleshoot",
          "label": "遇到问题怎么办",
          "artifact": null,
          "file": "manual/troubleshooting.html",
          "status": null
        }
      ]
    },
    {
      "group": "查细节",
      "items": [
        {
          "id": "skills",
          "label": "技能速查",
          "artifact": null,
          "file": "manual/skills.html",
          "status": null
        },
        {
          "id": "plugins",
          "label": "插件与装配",
          "artifact": null,
          "file": "manual/plugins.html",
          "status": null
        },
        {
          "id": "make-agent-input",
          "label": "造 agent 输入卡（表单）",
          "artifact": null,
          "file": "ui/artifacts/make-agent-input.html",
          "status": null
        }
      ]
    },
    {
      "group": "手册之外",
      "items": [
        {
          "id": "structure",
          "label": "结构快照",
          "artifact": "i5fidc6ilfpvj4ril6q6ogd4wm",
          "file": "ui/dist/structure-entry.html",
          "status": null
        },
        {
          "id": "console",
          "label": "记忆控制台",
          "artifact": "rd5u47nokqchzmnfj2xgxbw7v4",
          "file": "http://127.0.0.1:3425/a/rd5u47nokqchzmnfj2xgxbw7v4/",
          "status": "retired"
        },
        {
          "id": "console-center",
          "label": "中控台",
          "artifact": "gbmaawfxm2sxyp4azf353a6u6u",
          "file": "http://127.0.0.1:3425/a/gbmaawfxm2sxyp4azf353a6u6u/",
          "status": "retired"
        }
      ]
    }
  ],
  "entries": [
    {
      "id": "manual",
      "label": "手册",
      "kind": "local",
      "artifact": null,
      "href": "manual/index.html",
      "note": null,
      "status": null
    },
    {
      "id": "structure",
      "label": "结构快照",
      "kind": "local",
      "artifact": "i5fidc6ilfpvj4ril6q6ogd4wm",
      "href": "ui/dist/structure-entry.html",
      "note": "彻底收口（2026-12-19，ADR-0061 D4c）：唯一活入口是工作台结构页（i5fidc…/#page-structure，原生内容、构建期从真源生成）；旧结构快照 artifact dz7lr27… 已退役跳转。本地生成器 build_kai_mode_map.py 只作离线导出，不再发布独立活页",
      "status": null
    },
    {
      "id": "troubleshoot",
      "label": "排障",
      "kind": "local",
      "artifact": null,
      "href": "manual/troubleshooting.html",
      "note": "artifact fzy2gg4 已于 2026-12-15 退役归档；新版在工作台 src/workbench-astryx 的遇到问题页",
      "status": null
    },
    {
      "id": "console",
      "label": "记忆控制台",
      "kind": "artifact",
      "artifact": "rd5u47nokqchzmnfj2xgxbw7v4",
      "href": "http://127.0.0.1:3425/a/rd5u47nokqchzmnfj2xgxbw7v4/",
      "note": "无静态源：由 engine/memory/hindsight/memory_console.py 运行时出页再快照，不纳入 artifact-fresh 门禁",
      "status": "retired"
    },
    {
      "id": "board",
      "label": "看板",
      "kind": "local",
      "artifact": "v2zdgzxzgs57bqa7z75e6pf7da",
      "href": "boards/kai-mode/index.html",
      "note": "看板快照；实时版由 board_live 服务直出 boards/kai-mode/，源由服务持续重写，故不纳入 artifact-fresh 比对",
      "status": null
    },
    {
      "id": "console-center",
      "label": "中控台",
      "kind": "artifact",
      "artifact": "gbmaawfxm2sxyp4azf353a6u6u",
      "href": "http://127.0.0.1:3425/a/gbmaawfxm2sxyp4azf353a6u6u/",
      "note": "单文件 HTML 快照，源在 console/dist/kai-console.html；改源码须重跑 scripts/build_console.py 并重新发布",
      "status": "retired"
    },
    {
      "id": "make-agent-input",
      "label": "造 agent 输入卡",
      "kind": "local",
      "artifact": null,
      "href": "ui/artifacts/make-agent-input.html",
      "note": "artifact amja6fo 已于 2026-12-15 退役归档；新版在工作台 src/workbench-astryx 的造 agent 页",
      "status": null
    }
  ],
  "skillNames": [
    "BOOK",
    "accessibility-audit",
    "alt-text",
    "ask-matt",
    "astryx-ui",
    "board",
    "card-output",
    "cast-route",
    "chief-of-staff",
    "claude-handoff",
    "code-review",
    "codebase-design",
    "design-critique",
    "design-handoff",
    "diagnosing-bugs",
    "diagram-design",
    "director",
    "dna-flywheel",
    "domain-modeling",
    "dream",
    "druid",
    "elite-team-intake",
    "final-review",
    "fleet",
    "fork-skills",
    "git-guardrails-claude-code",
    "goals",
    "gold",
    "grill-with-docs",
    "grilling",
    "handoff",
    "harness-audit",
    "how",
    "hunter",
    "implement",
    "implement-spec",
    "improve-codebase-architecture",
    "in-your-own-words",
    "incident-response",
    "kai-boom-idea-log",
    "kai-mode-sync",
    "kai-persona-deep",
    "lead-artist",
    "lead-writer",
    "live-diagram-evidence",
    "long-running-setup",
    "loop-me",
    "make-agent",
    "marketing",
    "migrate-to-shoehorn",
    "paladin",
    "pk",
    "pr",
    "priest",
    "principles",
    "producer",
    "prototype",
    "prototype-demo",
    "research",
    "retro",
    "runbook",
    "scaffold-exercises",
    "security-review-desk",
    "set-auto-loop",
    "set-kai-mode",
    "set-kai-mode-home",
    "setup-matt-pocock-skills",
    "setup-pre-commit",
    "setup-ts-deep-modules",
    "sharpen",
    "smith",
    "staff",
    "tdd",
    "to-questionnaire",
    "to-spec",
    "to-tickets",
    "triage",
    "ui-workbench-astryx",
    "upgrade-kai-mode",
    "wait-what",
    "warrior",
    "wayfinder",
    "why",
    "wizard",
    "writing-beats",
    "writing-for-agents",
    "writing-fragments",
    "writing-materials",
    "writing-plans",
    "writing-shape"
  ],
  "skillsByPlugin": {
    "core": [
      {
        "name": "gold",
        "summary": "全局默认入口（不绑角色）：委托板＋通用工程流程。收委托→定域→发首票（warrior／druid／hunter／paladin）→交棒；金币招募冒险者干活即本流程隐喻。"
      },
      {
        "name": "warrior",
        "summary": "战士（编程域壳）：规划、施工、自检、交判词；产物是可跑代码或 diff。"
      },
      {
        "name": "druid",
        "summary": "德鲁伊（设计域壳）：文字、视觉、分镜、原型四种形态；产物是稿或页，不写业务码。"
      },
      {
        "name": "hunter",
        "summary": "猎人（运维域壳）：止损、读数、写手册；产物是恢复、步骤或体检结论，事故中不改产品码。"
      },
      {
        "name": "paladin",
        "summary": "圣骑士（治理域壳）：底账、四档分档、实测证据、评分卡；只出候选不动刀，附 references/text-debt.md 正本。"
      },
      {
        "name": "priest",
        "summary": "牧师：治理执行臂；照签字处方净化，一留样二上手三病历四复查；不产诊断、不签自己的字。"
      },
      {
        "name": "goals",
        "summary": "委托榜：长期目标唯一正本的收口入口；判委托行格式、落一行目标、查 ADR 牵连，做法只给指针不铺正文。"
      },
      {
        "name": "elite-team-intake",
        "summary": "精英团自动接单：用户只说需求时在本人职权内理解、分诊、选工具、执行与回执；越权转接，红线报团长。当前五席口径。"
      },
      {
        "name": "kai-mode-sync",
        "summary": "全面同步（kai-mode／OpenBot 专属）：门禁→提交推送→实装拉起→技能库与宿主拷贝→OpenBot 投影与技能拷贝→文档→回执；只由正本负责人自用。"
      },
      {
        "name": "how",
        "summary": "how"
      },
      {
        "name": "why",
        "summary": "why"
      },
      {
        "name": "sharpen",
        "summary": "sharpen"
      },
      {
        "name": "harness-audit",
        "summary": "harness-audit"
      },
      {
        "name": "long-running-setup",
        "summary": "长会话就绪自检（通用版）：十项清单只读盘点拒绝规则、沙箱、Stop 钩子与 CI，列缺口逐项装逐项验；任意仓可用，装机本体仍归 set-kai-mode。"
      },
      {
        "name": "handoff",
        "summary": "handoff"
      },
      {
        "name": "kai-persona-deep",
        "summary": "kai-persona-deep"
      },
      {
        "name": "principles",
        "summary": "principles"
      },
      {
        "name": "grilling",
        "summary": "盘问：一次一问，用宿主默认选项卡带 2–4 个互斥选项、一个推荐和自由输入口，直到前沿清空；与 grill-me 择一。"
      },
      {
        "name": "grill-with-docs",
        "summary": "盘问落文档（手动点名）：决策树一对一盘问，术语当场澄清，收口逐条判 ADR 三门槛，命中直接起草 ADR 并同步术语表。"
      },
      {
        "name": "set-kai-mode",
        "summary": "set-kai-mode"
      },
      {
        "name": "staff",
        "summary": "staff"
      },
      {
        "name": "upgrade-kai-mode",
        "summary": "upgrade-kai-mode"
      },
      {
        "name": "BOOK",
        "summary": "BOOK（原书记官）：可莉的私人记录技能——整理团长明确要求保存的叙述，按固定四行回话格式与 KCard 交互卡片呈现，可推 GitHub/飞书/Notion。只在团长明确点名时使用，普通闲聊不触发；旧口令「书记官」保留为兼容别名。"
      },
      {
        "name": "dream",
        "summary": "dream：后台记忆整理技能——把任务痕迹整理成记忆候选，批量去重／查冲突／补来源后按追加式写入统一记忆 API；热路径收口轻写归角色 AGENTS 硬门（§17.2），本技能只做后台深度整理。"
      },
      {
        "name": "fork-skills",
        "summary": "技能收编：把上游 skill 按统一规范 fork 成 kai-mode 自有件，留源记录与差异表，check 只报告不自动合并。"
      },
      {
        "name": "card-output",
        "summary": "card-output"
      },
      {
        "name": "make-agent",
        "summary": "make-agent"
      },
      {
        "name": "smith",
        "summary": "铸件流水线：代码分析→结构化数据→门禁校验→可交互交付物。取数、过四道闸、交原生 Viewer，附错误码修法。"
      },
      {
        "name": "ui-workbench-astryx",
        "summary": "工作台 astryx 默认流程：建项目→生成→单文件打包→发布 artifact。"
      },
      {
        "name": "set-auto-loop",
        "summary": "初始化本机自动模式面：飞书取任务 routine、kai.task 直调入口、看板源登记与自检，不装机不升级框架。"
      },
      {
        "name": "ask-matt",
        "summary": "问答路由：按情形推荐用哪件技能或哪条流程；推介前先读被荐件 SKILL.md 再下断言。"
      },
      {
        "name": "code-review",
        "summary": "双轴审查：自固定点起按本仓规范（Standards）与原工单（Spec）并行审查，报告并排输出。"
      },
      {
        "name": "implement",
        "summary": "按 spec 或工单逐件施工：定点跑类型检查与单测、收尾全量测试、提交后自审一轮。"
      },
      {
        "name": "codebase-design",
        "summary": "深模块词汇：讨论模块边界与设计深化时用深模块语言对齐。"
      },
      {
        "name": "diagnosing-bugs",
        "summary": "难缠故障诊断：先造可复现的反馈环，再定位根因。"
      },
      {
        "name": "domain-modeling",
        "summary": "领域建模：术语表与 ADR 的记录格式。"
      },
      {
        "name": "implement-spec",
        "summary": "按 spec 与工单一把跑完：实现并逐条验收。"
      },
      {
        "name": "improve-codebase-architecture",
        "summary": "架构深化巡检：只出候选清单，不直接动手。"
      },
      {
        "name": "pr",
        "summary": "写 PR 正文：按本仓提交口径组织变更说明。"
      },
      {
        "name": "prototype",
        "summary": "一次性原型验证：验完即弃，不进正本。"
      },
      {
        "name": "research",
        "summary": "外部事实查证：只认一手来源的后台查证。"
      },
      {
        "name": "retro",
        "summary": "复盘收尾：把一轮活的教训落成可执行改法。"
      },
      {
        "name": "setup-matt-pocock-skills",
        "summary": "给新宿主接通票源、分诊与领域文档的初始化向导。"
      },
      {
        "name": "tdd",
        "summary": "测试先行开发：测试只落在预先确认的接缝，先红后绿。"
      },
      {
        "name": "to-spec",
        "summary": "把讨论收敛成 spec 文档。"
      },
      {
        "name": "to-tickets",
        "summary": "把已定的 spec 拆成工单草案。"
      },
      {
        "name": "triage",
        "summary": "外部 issue 与 PR 分诊筛查，得出处置结论。"
      },
      {
        "name": "wayfinder",
        "summary": "大块活的决策地图：逐票清除地图上的未定点。"
      },
      {
        "name": "wizard",
        "summary": "只有人能干的步骤的一次性向导：不写任何凭据明文。"
      },
      {
        "name": "writing-plans",
        "summary": "把 spec 或需求写成可执行的分步实施计划。"
      },
      {
        "name": "in-your-own-words",
        "summary": "复述理解：先用自己的话对齐目标与问题再动手。"
      },
      {
        "name": "to-questionnaire",
        "summary": "把自己答不了的决定写成问卷，交给对应人填写。"
      },
      {
        "name": "wait-what",
        "summary": "上一条没落地就重讲：只换说法，不改事实与数字。"
      },
      {
        "name": "writing-for-agents",
        "summary": "写 SKILL / AGENTS 文档的规范件。"
      },
      {
        "name": "chief-of-staff",
        "summary": "单会话内协调子代理追一个长期目标。"
      },
      {
        "name": "claude-handoff",
        "summary": "把当前会话交给新的后台 agent 立即接手。"
      },
      {
        "name": "loop-me",
        "summary": "盘问要建的流程，直到规格清楚。"
      },
      {
        "name": "setup-ts-deep-modules",
        "summary": "给 TypeScript 项目接依赖巡航，守住深模块边界。"
      },
      {
        "name": "writing-beats",
        "summary": "把原始素材编排成节拍序列。"
      },
      {
        "name": "writing-fragments",
        "summary": "从原始碎料里挖可用片段。"
      },
      {
        "name": "writing-shape",
        "summary": "把原始素材塑成成稿形态。"
      },
      {
        "name": "writing-materials",
        "summary": "写作素材三段合一：先挖碎片，再按节拍或逐段塑成文章，概念先落地再被后文倚靠。"
      },
      {
        "name": "git-guardrails-claude-code",
        "summary": "拦危险 git 命令的钩子守卫。"
      },
      {
        "name": "migrate-to-shoehorn",
        "summary": "把 as 断言迁到 shoehorn 类型守卫。"
      },
      {
        "name": "scaffold-exercises",
        "summary": "生成练习脚手架。"
      },
      {
        "name": "setup-pre-commit",
        "summary": "接 lint-staged 提交钩子：格式化、类型检查与测试前移。"
      },
      {
        "name": "set-kai-mode-home",
        "summary": "中央仓与宿主安装（家底）：缺口扫描后只装缺的，技能同步、默认入口、开票守卫、子代理模板；子仓接入归 set-kai-mode。"
      }
    ],
    "board": [
      {
        "name": "board",
        "summary": "看板（board）：一块板 = 一个 SQLite 库 ＋ 一份板配置 ＋ 两个产物；采集各源归一化落库，出 board.json（AI 只读）与 index.html（人读），可接执行内核的 run 状态把 run 显示成任务卡。"
      }
    ],
    "intake": [
      {
        "name": "kai-boom-idea-log",
        "summary": "kai-boom-idea-log"
      }
    ],
    "ops": [
      {
        "name": "incident-response",
        "summary": "incident-response"
      },
      {
        "name": "runbook",
        "summary": "runbook"
      }
    ],
    "studio": [
      {
        "name": "accessibility-audit",
        "summary": "accessibility-audit"
      },
      {
        "name": "alt-text",
        "summary": "alt-text"
      },
      {
        "name": "astryx-ui",
        "summary": "astryx-ui"
      },
      {
        "name": "design-critique",
        "summary": "design-critique"
      },
      {
        "name": "design-handoff",
        "summary": "design-handoff"
      },
      {
        "name": "director",
        "summary": "director"
      },
      {
        "name": "final-review",
        "summary": "final-review"
      },
      {
        "name": "lead-artist",
        "summary": "lead-artist"
      },
      {
        "name": "lead-writer",
        "summary": "lead-writer"
      },
      {
        "name": "marketing",
        "summary": "marketing"
      },
      {
        "name": "producer",
        "summary": "producer"
      },
      {
        "name": "prototype-demo",
        "summary": "prototype-demo"
      },
      {
        "name": "security-review-desk",
        "summary": "security-review-desk"
      }
    ],
    "engine": [
      {
        "name": "fleet",
        "summary": "fleet"
      },
      {
        "name": "cast-route",
        "summary": "按四域（warrior／druid／hunter／paladin）把任务派给本机已装的另一个 AI 助手：票、run、门、判词用本仓口径，本体是中央库 agent-cast，本仓只放成员映射、场景卡与薄封装。"
      },
      {
        "name": "pk",
        "summary": "pk"
      },
      {
        "name": "live-diagram-evidence",
        "summary": "证据层先行：从仓库采集活证据（冻结 revision、符号行区间、行区间 sha256），映射到 diagram-design 54 种图型的三档支持度，按 data-trace 契约挂回源行，写盘前做漂移校验；不做渲染与几何校验。"
      },
      {
        "name": "diagram-design",
        "summary": "按 54 种图型渲染与校验自包含 HTML/SVG/PNG 图；语义角色沿用上游 11 个，值由本仓 profile 绑定；不采集代码证据。"
      }
    ],
    "dna": [
      {
        "name": "dna-flywheel",
        "summary": "dna-flywheel"
      }
    ]
  },
  "pluginNames": [
    "core",
    "board",
    "intake",
    "ops",
    "studio",
    "engine",
    "dna"
  ],
  "installProfiles": {
    "core": 14,
    "full": 65
  }
} as const;
export type NavGroup = (typeof DATA.nav)[number];
export type NavItem = NavGroup['items'][number];
