// 自动生成：node scripts/gen-data.mjs；不要手改。
// 真源：registry.json（skills 51 / plugins 7）＋ ui/pages.json（13 个导航项）
export const DATA = {
  "generatedAt": "2026-12-17T08:52:13.472Z",
  "skills": 51,
  "plugins": 7,
  "tierCounts": {
    "core": 28,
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
      "count": 28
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
          "artifact": "dz7lr27xqsanj2vpmwoje7g6fi",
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
      "artifact": "dz7lr27xqsanj2vpmwoje7g6fi",
      "href": "ui/dist/structure-entry.html",
      "note": "壳页入库；现场快照由 scripts/build_kai_mode_map.py 生成 kai-mode-structure-flow.html 后重发",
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
    "astryx-ui",
    "board",
    "card-output",
    "cast-route",
    "design-critique",
    "design-handoff",
    "diagram-design",
    "director",
    "dna-flywheel",
    "dream",
    "druid",
    "elite-team-intake",
    "final-review",
    "fleet",
    "fork-skills",
    "goals",
    "gold",
    "grilling",
    "handoff",
    "harness-audit",
    "how",
    "hunter",
    "incident-response",
    "kai-boom-idea-log",
    "kai-mode-sync",
    "kai-persona-deep",
    "lead-artist",
    "lead-writer",
    "live-diagram-evidence",
    "make-agent",
    "marketing",
    "paladin",
    "pk",
    "priest",
    "principles",
    "producer",
    "prototype-demo",
    "runbook",
    "security-review-desk",
    "set-auto-loop",
    "set-kai-mode",
    "sharpen",
    "smith",
    "staff",
    "ui-workbench-astryx",
    "upgrade-kai-mode",
    "warrior",
    "why"
  ],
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
    "core": 19,
    "full": 45
  }
} as const;
export type NavGroup = (typeof DATA.nav)[number];
export type NavItem = NavGroup['items'][number];
