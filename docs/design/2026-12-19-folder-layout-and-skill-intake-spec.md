# 同仓分文件夹管理规范 ＋ 新技能入库规范（2026-12-19 团长定）

> 团长 2026-12-19 定：本体先按 **58 件**（Q1 删壳扁平＋Q6 两组整合：implement 合并一、to-spec 合并一），后面再看要不要整合某些 skill；**不分仓库**，同仓用文件夹分层管理，但要把规范定死，以后新 skill 入库知道放哪里；子代理按建议（不新增类型，只补任务卡首行纪律）。本件是规范稿，未执行迁移。

## 一、两层两个文件夹

```
D:\kaikaikid\tools\kai-mode\
├─ skills/                 本体方法库（layer=body，58 件，计入本体数）
│   ├─ gold/               唯一入口路由技能；playbooks/ 放步骤剧本
│   ├─ principles/ grilling/ domain-modeling/ tdd/ … 平铺方法技能
│   └─ .retired/           退役归档（move 进来，不硬删）
├─ apps/                   应用层（layer=app，不算本体）
│   └─ skills/             应用层技能 12 件：BOOK、board、smith、dream、astryx-ui、ui-workbench-astryx、
│                          dna-flywheel、set-auto-loop、cast-route、elite-team-intake、kai-persona-deep、kai-boom-idea-log
│                          （各自 SKILL.md ＋ 自己的 references/、scripts/；.retired/ 同理）
├─ docs/                   规范与决策（ADR、design、governance）
├─ scripts/                门禁脚本
└─ manifests/              清单（registry、install-profiles、method-upstream…）
```

- 其它应用层资产（`roles/`、`adapters/`、`board/`、`console/`、`workbench/`、`ui/`、`manual/`、`engine/`、`state/`、`logs/`、`jobs/` 等）本轮先留原位，标为「应用层资产」，后续批次可陆续归入 `apps/`，不在本轮搬家范围。
- 只有两处放技能：本体在 `skills/<name>/SKILL.md`，应用层在 `apps/skills/<name>/SKILL.md`。目录名＝frontmatter `name`，不加前缀。

## 二、新技能入库：先判归属，再登记，再过门禁

### 第 1 步 七问定归属（按顺序判，命中即停）

| # | 问 | 答「是」的去向 |
|---|---|---|
| 1 | 它是「方法卡」吗——拿到别的项目、别的机器、别的人手里照样解决同类问题？ | 否则 → 应用层 `apps/skills/` |
| 2 | 它绑死本机／人格／界面／运行时吗（本机绝对路径、OpenBot、Hindsight、冒险团角色、Astryx 版本、飞书循环）？ | 是 → 应用层 `apps/skills/` |
| 3 | 它的触发词或产物与已有技能重叠吗？ | 是 → 不新建，合并进相邻件 |
| 4 | 是上游收编件吗？通用可复用，或被别件按名依赖？ | 是 → 可进本体；极窄一次性搬运 → 不收（指针或清退） |
| 5 | 它会常驻每次会话吗？常用、需要模型自选？ | 是 → 自动发现档（不写 `disable-model-invocation`）；窄、低频、只由 playbook 按路径调或点名 → 写 `disable-model-invocation: true` 显式档 |
| 6 | 它属于哪个领域？ | 填 `domain`：`planning`／`coding`／`design`／`ops`／`governance`／`general` |
| 7 | 是本轮新增名额吗？ | 本体有冻结线（一进一出）：新增一件须同时合并或清退一件，或经团长点头 |

### 第 2 步 放文件

- 本体：`skills/<name>/SKILL.md`；需要时加 `references/`、`scripts/`。
- 应用层：`apps/skills/<name>/SKILL.md`；结构同上。
- 步骤剧本（把多个技能串成流程的「怎么做」）：不是技能，放 `skills/gold/playbooks/<name>.md`，不进 registry、不计数。
- 退役：本体进 `skills/.retired/`，应用层进 `apps/skills/.retired/`，都走 move 不硬删。

### 第 3 步 登记（`registry.json` 的 `skills[]` 一条）

现有字段照旧：`name`、`path`、`kind`、`scope`、`install`、`summary`、`plugin`、`version`、`since`。本轮新增两个字段：

| 字段 | 取值 | 干什么用 |
|---|---|---|
| `layer` | `body` ／ `app` | 分层计数与门禁分组：本体 58、应用层 12 |
| `domain` | `planning` ／ `coding` ／ `design` ／ `ops` ／ `governance` ／ `general` | 路由与统计用的标签，不是一层，不设壳 |

`path` 如实写新位置：本体 `skills/<name>`，应用层 `apps/skills/<name>`。

### 第 4 步 挂接与门禁

- 路由：gold 的 `SKILL.md` 路由表或某本 playbook 按路径 `skills/<name>/SKILL.md` 或 `apps/skills/<name>/SKILL.md` 引用它。
- 门禁全绿才算入库：`check-registry.py`、`plugin-check.py --bump`、`doctor.py`（必要时 `--with-tests`）、`magpie-sync.py check`。

## 三、门禁配套改动（迁移时同步做）

| 门禁 | 现状 | 要改成 |
|---|---|---|
| `scripts/check-registry.py` 的 `entities()` | 只扫 `skills/*/SKILL.md`、`skills/.retired/**`、`skills/*/references/*.md` | 增加 `apps/skills/*/SKILL.md` 与 `apps/skills/.retired/**`、`apps/skills/*/references/*.md`，能力登记册同步补条目 |
| `scripts/plugin-check.py` | 按 registry 的 `path` 发现，全部算一类 | 按 `layer` 分组统计，汇报「本体 58／应用 12」；`path` 变了照样找得到 |
| `doctor` 的 `unregistered-skill` | 只扫 `skills/` 旧布局 | 同步扫 `apps/skills/`，防应用层孤儿 |
| `magpie-sync.py` | 按 registry 的 `path` 定位 | 天然兼容新 path；`install-profiles.json` 的 full 档含应用层条目属正常（应用层照样装机到需要它的 agent） |
| 计数口径 | registry 87 | 对外说本体 58；registry 合计 70（58 本体＋12 应用层） |

## 四、数量对账（执行后）

| 去向 | 件数 | 说明 |
|---|---|---|
| 本体 `skills/` | 58 | 现名留件 57（不含四域壳、不含被合并的 implement-spec 与 writing-plans）＋合并后继 `writing-materials` 1 |
| 应用层 `apps/skills/` | 12 | BOOK、elite-team-intake、dream、kai-persona-deep、kai-boom-idea-log、astryx-ui、ui-workbench-astryx、board、smith、dna-flywheel、set-auto-loop、cast-route |
| 合并吸收 | 8 | in-your-own-words→gold、wait-what→principles、alt-text→accessibility-audit、writing-beats/fragments/shape→writing-materials、implement-spec→implement（两段）、writing-plans→to-spec（两段） |
| 清退 | 10 | ask-matt ＋ 5 件无人用 fork（setup-ts-deep-modules、migrate-to-shoehorn、scaffold-exercises、setup-matt-pocock-skills、chief-of-staff）＋四件域壳（warrior、druid、hunter、paladin） |
| 合计 | 87 | 现有 87 件 ＝ 本体留用 57 ＋ 应用层 12 ＋ 合并吸收 8 ＋ 清退 10（57＋12＋8＋10＝87）；执行后本体 58 ＝ 57 ＋ 新建 1（`writing-materials`），registry 合计 70 |

## 五、一页速查（贴给以后入库的人）

> 新技能先问：是不是通用方法？绑不绑本机？撞不撞已有件？上游来的有没有通用价值？常驻还是显式？哪个 domain？
> 通用方法 → `skills/`，`layer: body`；绑本机／界面／人格／运行时 → `apps/skills/`，`layer: app`；串流程的剧本 → `skills/gold/playbooks/`，不算技能；退役 → 对应层 `.retired/`。
> 登记 `registry.json`（加 `layer`、`domain`），跑 `check-registry`、`plugin-check --bump`、`doctor`、`magpie-sync check` 全绿才入库。

## 六、与 Matt 的 Home Repo 对齐（2026-12-19 核原文 `aihero.dev/the-home-repo-pattern`）

Matt 的 Home Repo 原意：一个仓放「你的 skills、AGENTS.md、共享文档」，从家仓启动 agent，AGENTS.md 里每个其他仓一行指针（本地路径＋远端，缺了就克隆）；项目代码和项目专属知识留在各自仓。他的分桶是四类：shared（跨仓通用，搬进家仓，只留一份最新）、duplicate（多处重复，比对取新）、repo-specific（只关于某一个仓的代码、命令、领域，留在原仓）、installed（从已发布 skills 仓或市场装的，保持安装）。家仓自己也可以放 tooling（连外部服务的 CLI、环境变量）。

对照我们的位置：

| Matt 的桶 | 我们的对应 | 说明 |
|---|---|---|
| shared：跨仓共享的 skills | `skills/` 本体 58 件 | 方法卡，任何项目仓可带走 |
| shared：AGENTS.md、共享文档、标准 | 根 `AGENTS.md`、`docs/`（ADR、治理规则、术语表） | 一个语义一个家 |
| shared：工具 | `scripts/`（doctor、plugin-check、check-registry 等） | 家仓即工具仓 |
| repo-specific：各项目仓独有 | 外部项目仓（Kai-vass 等）的代码、AGENTS.md、项目知识 | 家仓 AGENTS.md 用指针指过去，不搬进来 |
| 家仓自己的 tooling／本部署专属 | `apps/skills/` 12 件（人格、看板、界面、记忆运行时、本机循环） | 放家仓但不计入「共享技能」，Matt 也把 tooling 留家仓 |
| installed：从发布仓或市场装 | Matt 的 39 件 skills 仓属此桶；我们把上游收编进本仓自管 | 这是 ADR-0068 的取舍，与 Home Repo 分层不冲突 |

校准结论：大方向符合（家仓集中共享资产、指针指项目仓、不分仓）；要改的是叫法——`apps/skills/` 那 12 件在 Matt 的框架里不是「skills（跨仓共享）」而是「本部署专属」，`layer: app` 只表示「留在本仓、不算共享方法」，对外仍说「本体 65 件」，别把它们再叫成「应用层技能」混进技能数。
