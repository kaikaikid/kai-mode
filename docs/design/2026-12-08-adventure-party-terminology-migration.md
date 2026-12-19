# 酒馆冒险团口径 v2 · 迁移任务拆解

> 日期：2026-12-08 ｜ 拆解：莱恩·逐星 ｜ 决策正本：`docs/adr/0054-adventure-party-terminology-v2.md`
> 本文只拆任务与验收，不动代码。**拆完即停，施工换人。**
> 来源：2026-12-08 团长在对话里给出的词汇表与修正；输出契约部分纳入
> `handoff/10-session/2026-12/2026-12-07-openui-local-landing-handoff.md`。

## 零、全局约束

- 不 push 远端；不 `git add -A`；不真删文件，退役件移隔离区或归档。
- 每阶段跑三件：`python scripts/doctor.py`、全量 pytest、`python scripts/plugin-check.py`。
- 历史件（`docs/adr/`、`docs/design/`、`CHANGELOG.md`、`handoff/`）不改口径，只登记。
- 一词多义先分类再改：**禁止全局替换**「团长」「副本」「攻略」。
- 基线读数（2026-12-08）：pytest 670 passed；doctor 49 项｜绿 46｜红 0｜跳过 3｜rc=0；plugin-check 绿。

## 一、词汇表（施工用）

| 概念 | 正名 | 旧名／别名 | 机器键 |
|---|---|---|---|
| 产品／组织（L0） | 酒馆冒险团（团部） | 酒馆冒险公会、冒险公会 | - |
| 人类所有者（席位） | 团长 | 会长 | - |
| 鲨鱼妹对团长的称呼 | 主人 | - | - |
| 项目团队（L1） | 副本攻坚队 | 项目冒险团、项目团 | - |
| 项目线负责人 | 队长 | 项目团长；指挥官（不保留） | `project_lead` |
| 核心能力 | 调度／参谋部 | 作战参谋（不用） | - |
| 单个任务 | 任务／票／issue | 副本（旧义） | `task_id` |
| 长期项目 | 副本 | 项目（同义保留） | - |
| 施工作业 | 刷副本／下副本／刷本 | 施工（通用动词仍可用） | - |
| 项目索引 | 攻略 | - | 文件 `.ai/README.md` |
| 默认入口 | 侍从长 | 主 AI 人格、前台 | `default_entry`＋`top_router` |
| 共享记忆层 | 团队层／团队库 | 冒险公会层／公会库 | `layers.team`（旧 `guild` 读兼容） |

称呼规则：**主人只归鲨鱼妹**；其他角色按性格各自设计称呼，不套用。

## 二、短小精悍复查（改完必须更少，不是更多）

净删清单：

- `role-entry` 已 `status: retired`，却仍在 `manifests/install-profiles.json:10` 的 core 档位里 → 移出档位并归档。
- `project-lead-capability` 已退役仍在盘上（manual install）→ 移入隔离区。
- 14 份宿主 `plugin.json` ＋ 根 `marketplace.json` 是手抄件 → 由 `registry.json` 生成，净减手抄文件。
- `core/protocol/agent-core-protocol.md:61` 与 `roles/output-contract.md:18` 重复的 UI 形态段 → 删一段，留指针。
- 装备层约 25 处「康娜＝主 AI 人格／默认入口」→ 删。
- 中央库旧技能副本与旧投影 → 重装覆盖，不另存。

不新增层：

- 不建 `naming.json` 第二正本：词汇正本用 `GLOSSARY.md`，退役词用 `docs/canon.json`。
- 不建第二套注册表：`registry.json` 唯一。
- 不建第二套团队术语：团队层／团队库沿用现有「团队」词条。

Token 面：

- 核心协议 5,474 字符、输出契约 3,994 字节，都在预算内；删重复段与旧口径直接降低常驻提示成本。
- 脚本只回 JSON 摘要或 ≤10 行读数，不把整页日志塞回对话。

## 三、任务

### T0 基线冻结

- 目标：迁移前留可回退的干净基线。
- 范围：当前 `main`（`68a3745` 之后）；`engine/memory/hindsight/start-memory.ps1.bak-20261207` 移出仓或归档。
- 验收：`git status --short` 干净；三项门禁读数记回执。
- 禁止：在基线里混入重命名改动。

### T1 词汇表正本（GLOSSARY）

- 目标：`GLOSSARY.md` 成为唯一家，其他文件只引用。
- 范围：`GLOSSARY.md` 的「身份与团队」「角色加载与记忆」两节；新增「正名／旧名／机器键／是否退役」对照表。
- 必须修掉的现行矛盾：
  - `GLOSSARY.md:25-29`：默认入口是鲨鱼妹，第 28 行却仍写「gold 是康娜的方法正文」。
  - `GLOSSARY.md:4`：写「酒馆冒险公会」，与 `README.md:1` 的「酒馆冒险团」不一致。
  - `GLOSSARY.md:147`：团长指 AI 角色，与新口径（团长＝人）相反。
  - `GLOSSARY.md:171`：副本＝单次任务，要翻面。
- 验收：`grep` 不到现行口径自相矛盾的句子；doctor 的 `output-contract` 绿。

### T2 AI 侧：团长→队长（先做）

- 目标：所有指 AI 项目负责人的「团长」改「队长」。
- 范围：`roles/role-instructions/*.md`、`adapters/profiles.json`、`adapters/role-person-ids.json`、
  `roles/registry/profile-registry/v1.json`、`roles/memory-bank-policy.md`、`roles/output-override/*`、
  `core/skills/staff/SKILL.md`、`core/skills/kai-persona-deep/resources/depth/coordinator.md`、
  `engine/skills/fleet/SKILL.md`、`adapters/openbot/agents/*.md`。
- 判据：指 AI 负责人的改队长；指用户的一律不动，T3 统一处理。「指挥官」一词不引入。
- 验收：`grep -rn "项目团长"` 活文件为 0；`python -m pytest scripts/tests/test_roles.py` 绿。
- 禁止：顺手改「会长」。

### T3 用户侧：会长→团长，主人归鲨鱼妹

- 目标：用户席位统一「团长」；「主人」只出现在鲨鱼妹的称呼里。
- 范围：活文件全部 md/json/py（排除历史件）；重点 `roles/role-instructions/*.md`、
  `roles/memory-bank-policy.md`、`roles/memory-bindings.json`、`core/skills/BOOK/`、
  `core/skills/gold/`、`adapters/openbot/agents/*.md`、`roles/relationship-card.md`。
- 判据：`主人` 只许出现在 `ellen_joe` 的角色指令、她的输出覆盖层与她的 OpenBot 卡；
  其他角色用自己的称呼，不批量替换成主人。
- 验收：活文件 `grep "会长"` 为 0（`canon:allow-retired`／历史件除外）；
  `grep "主人"` 的文件集合 ⊆ 鲨鱼妹相关文件。
- 依赖：T2。

### T4 公会→团队与 Hindsight 库名

- 目标：共享记忆层改「团队层／团队库」，Hindsight 库显示名同步改。
- 范围：`roles/memory-bank-policy.md`、`roles/memory-bindings.json`、`roles/registry/profile-registry/v1.json`、
  `scripts/doctorlib/checks_contracts.py`（提示文案）、`engine/memory/hindsight/adapt/adapters/wikitrace.py`、
  `scripts/dream.py`、`board/skills/board/SKILL.md`、`core/protocol/agent-core-protocol.md`（「全公会」prose）、
  `scripts/tests/test_memory_bindings.py`、`scripts/tests/test_memory_quality.py`。
- 机器键：新增 `team`；`guild` 保留一版只读兼容并标注。
- 外部件：Hindsight 里 `agent-30bc9422` 的显示名改「团队库」。步骤：先导出库清单留底 →
  经记忆服务 API 改名 → 回读核对；bank id 不变。改名前后的清单进回执。
- 执行记录（2026-12-08）：`agent-30bc9422` 显示名 `Guild Bank｜公会公共记忆库` →
  `Team Bank｜团队公共记忆库`（bank id 不变，`GET /v1/default/banks` 回读确认；其余 12 个库名未动）。
  注意：用 urllib 直发非 ASCII 会写成问号，必须用 UTF-8 文件 + curl 之类的字节级发送。
- 验收：`test_memory_bindings`／`test_memory_quality` 绿；doctor 记忆项绿；
  `grep "公会库"` 活文件为 0（兼容说明除外）；Hindsight 回读显示「团队库」。
- 依赖：T1。

### T5 副本翻面与攻略落 README

- 目标：副本＝长期项目；单次任务＝票；攻略语义保留、文件改 README。
- 范围：
  - `GLOSSARY.md:171/175` 词条。
  - 代码里的「副本＝copy」：`core/skills/set-kai-mode-home/scripts/magpie-sync.py`、
    `scripts/doctorlib/checks_skills.py` 等，改称「拷贝／备份」。
  - `templates/GUIDE-template.md` → `templates/README-template.md`；`docs/guide-landing.md`、
    `docs/spec-ownership.md:93`、`scripts/map-write.py` 示例、`scripts/tests/test_map_check.py:42/57`。
  - `map-write.py --guide` 参数保留（语义是攻略），不破调用方。
- 验收：`.ai/GUIDE.md` 引用为 0；`test_map_check` 绿；GLOSSARY 里副本＝项目、票＝单次任务。

### T6 装备层旧人格口径清理

- 目标：装备层不再出现「康娜＝主 AI 人格／默认入口」。
- 范围（已逐条核过）：
  - `.claude-plugin/marketplace.json:11`；`core/.claude-plugin/plugin.json` 与 `core/.qoder-plugin/plugin.json`
    （「康娜（主 AI 人格）与 4 核心 + 4 专家」）。
  - `manifests/install-profiles.json:7`（「康娜入口」）。
  - `core/PLAYBOOK.md:16`；`core/skills/set-kai-mode/SKILL.md:10/48/65`；
    `references/default-entry.md:83`（验收「按康娜回报」，而同文 20 行已写鲨鱼妹）；
    `references/setup-qa.md:51`；`references/host-install.md:19`；`core/skills/upgrade-kai-mode/SKILL.md:38`；
    `core/skills/principles/SKILL.md:72`；`core/skills/gold/references/change-completeness.md:3`、
    `commands.md:3/24`；`core/skills/BOOK/references/协议.md:19/69`；
    `core/skills/kai-persona-deep/resources/depth/reviewer.md:42`。
  - `adapters/claude.md:42/44/60`、`codex.md:3/9/32/54/60`、`copilot.md:3/44/81`、`cursor.md:3/40/78`、
    `opencode.md:3/7/8/31/50/57`、`qoder.md:49/63/122/136/163`、`adapters/README.md:45`。
  - `roles/registry/profile-registry/v1.json:93`（「鲨鱼妹＝primary」，primary 已退役）。
- 保留：康娜作为 Kai-studio 项目线负责人、她自己的 agent 卡与库归属。
- 验收：`grep -rn "康娜（主 AI 人格）\|默认入口＝康娜\|起康娜（主代理）\|gold（康娜的方法）\|主 AI 人格（康娜）"`
  活文件为 0；`python scripts/plugin-check.py` 绿。
- 依赖：T2、T3。

### T7 输出契约泛用化（纳入 OpenUI 交接）

- 背景：`handoff/10-session/2026-12/2026-12-07-openui-local-landing-handoff.md` 把 OpenUI 落成输出契约
  「生成」模式的本地渲染层，但现在契约与校验器都带着 OpenUI／OpenBot 的专属假设。
- 问题点（逐条核过）：
  - `roles/output-contract.md:18` 的「UI 形态」直接写「用 OpenUI Lang 与组件白名单」——渲染器绑死。
  - `core/protocol/agent-core-protocol.md:61` 原样复制同一段——同一语义两个家。
  - `scripts/output-contract.py:468-473` 的 `--shared-root`／`--agent-root`／`--library-root` 是 OpenBot
    投影专用参数，通用校验器带宿主私有路径。
  - OpenUI 渲染器本体在 `../openui/`（仓外、非 git），MCP `openui-local` 注册在 Magpie，OpenBot 经 `magpie-hub` 取用。
- 目标：契约只定义「轻量／生成两模式＋能力声明＋降级」，不点名渲染器；宿主投影与 MCP 细节留适配层。
- 定位：`roles/output-contract.md` 是 kai-mode 全局通用默认输出规范；宿主投影只许追加差异，不许另立正本。
- 范围：
  - 改 `roles/output-contract.md`：生成模式＝渲染器插件；渲染器须声明语言／组件白名单／静态降级；证据槽与红线不变。
  - 删 `core/protocol/agent-core-protocol.md:61` 的重复段，改指针。
  - 改 `scripts/output-contract.py`：用通用 `--projection <path>`（可多次）或从适配层清单读投影；
    `--shared-root/--agent-root/--library-root` 降为弃用别名，保留一版。
  - OpenUI／OpenBot 看板 MCP 的细节写进 `adapters/openbot.md`（或 `docs/output-renderers.md` 作渲染器接口说明，OpenUI 只作示例）。
  - 交接文档标 `superseded-by`，不重写历史。
- 验收：`grep -rn "OpenUI" roles/ core/ scripts/` 为 0（`docs/`、`adapters/` 可留）；
  `python scripts/output-contract.py check --repo .` 不带宿主参数能跑；doctor 的 `output-contract` 绿。
- 依赖：T1。

### T8 宿主私有化与退役件收口

- 目标：公共资产不住宿主私有命名空间；退役件不再占安装面。
- 范围与判据：
  - 根 `registry.json` 作唯一插件注册表；`.claude-plugin/marketplace.json` 改为生成物。
  - 各插件 `.claude-plugin/plugin.json`、`.qoder-plugin/plugin.json` 改为生成物（源在适配层）。
  - `core/skills/set-kai-mode-home/scripts/magpie-sync.py` 的宿主路径表移入 `adapters/<宿主>` 数据。
  - `.claude/worktrees/` 合并进 `.worktrees/`（先查该工作树有无未提交内容）。
  - `role-entry` 移出 core 档位并归档；`project-lead-capability` 归档。
  - `.github/workflows/` 登记为宿主强制路径例外。
- 验收：doctor 的 `registry-file`／`host-payload`／`package-layout` 绿；`git status` 不再出现宿主目录下的公共资产；
  `install-profiles.json` 不再含 retired 技能。
- 禁止：为了目录洁癖破坏 Claude Code 从仓内直接安装；若它要求固定路径，就生成而不是删除。

### T9 机械化审计与门禁

- 目标：把能机检的口径交给脚本，人只做一词多义的分类。
- 范围：
  - 新增 `scripts/naming-audit.py`：读 `GLOSSARY.md` 的对照表＋`docs/canon.json` 的退役词，
    扫活面并输出 JSON（机器）＋≤10 行文本（人读）。判三类：旧词命中、AI 角色被称「团长」、
    公共资产出现在宿主私有目录。
  - 退役词直接进 `docs/canon.json` 的 `retired_terms`，复用现有 `canon-dup` 门禁，不另造门。
  - 新增 `scripts/gen-host-manifests.py`：从 `registry.json`＋适配层清单生成 marketplace 与各插件 `plugin.json`。
  - 复用现有生成器：`gen-adr-index.py`、`build_kai_mode_map.py`、`plugin-check.py --bump`、`output-contract.py`。
- 必上脚本：计数、diff 对照、宿主清单生成、ADR 索引、结构页、手册、插件锁。
- 必须人判：团长／副本／攻略的逐处归类、称呼设计、ADR 取舍。
- 验收：`naming-audit.py` 在清理后零违规；doctor 增一项 `naming-vocabulary` 或并入 `canon-dup`；
  脚本单测覆盖正反例。

### T10 投影重装与发布门禁

- 目标：仓里改完，跑着的投影也换掉；旧词不再回潮。
- 范围：
  - Magpie 中央库与 OpenBot／OpenCode 投影重装；优先链接（Windows 实测：目录 junction 可用，符号链接需管理员权限），不可靠就装 `post-merge` 钩子跑幂等同步脚本。
  - 本机全局 `AGENTS.md` 的「一律按康娜执行」改掉。
  - `CHANGELOG.md` 与 `VERSION` 升版。
- 验收：新会话默认入口读数为「侍从长（鲨鱼妹）＋gold」；旧词零命中（豁免除外）；
  doctor 全绿、全量 pytest 全绿、plugin-check 全绿。
- 依赖：T1–T9。

### X Kai-vass→Kai-studio（外部接手，不在本批）

- 2026-12-08 团长决定由他人接手；本计划只登记边界，不派任务。
- 已知：`memory-bindings.json` 的项目库已经是 `kai-studio`；文档仍写 Kai-vass（活面 63 行／16 文件）；
  牵 OpenBot agent 名与 id、region 配置、项目路径、库绑定。

## 四、批次

| 批 | 任务 | 产出 |
|---|---|---|
| A | T0、T1 | 基线＋词汇表正本 |
| B | T2、T3、T4、T5 | 角色／称呼／记忆／副本翻面 |
| C | T6、T7 | 装备层旧口径＋输出契约泛用化 |
| D | T8、T9、T10 | 私有化收口＋脚本门禁＋投影发布 |
| X | Kai-vass→Kai-studio | 他人接手，另票 |

## 五、已拍定（2026-12-08）

1. 队长保留，「指挥官」不保留。
2. Hindsight 的 `agent-30bc9422` 显示名随「团队库」一起改。
3. Kai-vass→Kai-studio 由他人接手。
4. `roles/output-contract.md` 作为 kai-mode 全局通用默认输出规范；宿主只追加差异，不另立正本。

## 六、回执格式

每个任务交四件：改了哪些文件（路径）、门禁读数（doctor／pytest／plugin-check）、
AC 逐条证据、没做完或没验到的项。只写「全绿」不算回执。
