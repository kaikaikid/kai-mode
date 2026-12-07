# 0054 酒馆冒险团口径 v2：团长、队长、副本与宿主私有化边界

## Status

**accepted** —— 2026-12-08。团长给出词汇表与修正，莱恩·逐星整理；同日团长拍定并转 accepted。

已拍定：**队长保留，「指挥官」不再使用**（避免污染词表）；**Hindsight 库显示名一起改**；
**Kai-vass→Kai-studio 由他人接手**，不在本迁移内；**输出规范 `roles/output-contract.md` 作为 kai-mode
全局通用默认规范**。整理时另有一处选择：D1 的 L1 正名取「副本攻坚队」。

## Context

v8 已经把角色层收成「核心协议 × 角色指令」，Profile 落 `adapters/profiles.json`，canon／skins／persona 三层退役。
但装备层与宿主适配层仍留着上一代口径，且组织名有两套：

| 问题 | 证据 |
|---|---|
| 主 AI 人格仍被写成康娜 | `core/PLAYBOOK.md:16`、`core/skills/set-kai-mode/SKILL.md:48`、`core/.claude-plugin/plugin.json`（「康娜（主 AI 人格）与 4 核心 + 4 专家」）、根 `.claude-plugin/marketplace.json:11`、六个宿主适配器「起康娜（主代理）」 |
| 正本自己打架 | `GLOSSARY.md:25` 写默认入口是鲨鱼妹、第 29 行写「康娜＝默认入口」是过期口径，第 28 行却仍写「gold 是康娜的方法正文」 |
| 两级组织混用 | `GLOSSARY.md:4` 写「酒馆冒险公会」，`README.md:1` 与 `set-kai-mode` 标题写「酒馆冒险团」；L0 冒险公会／L1 项目冒险团并存 |
| 「团长」一词两义 | 角色卡写「团长指会长本人」，同时「项目团长」又指康娜／莱恩／露伴（`GLOSSARY.md:147`） |
| 记忆层名与项目名混用 | `roles/memory-bank-policy.md`、`roles/memory-bindings.json` 用「冒险公会层／公会库」；项目库已叫 `kai-studio`，文档仍写 Kai-vass |
| 公共资产住宿主私有目录 | 中性注册表 `registry.json` 已存在，`doctor` 的 `registry-file` 也已优先读它，但 `plugin-check.py:80` 仍以 `.claude-plugin/marketplace.json` 为插件列表、`checks_payload` 取 owner/name 时仍读 marketplace；每个插件另有 `.claude-plugin/plugin.json` 与 `.qoder-plugin/plugin.json` 两份手抄；`magpie-sync.py` 硬编码 `.claude-plugin`；通用 worktree 同时存在于 `.worktrees/` 与 `.claude/worktrees/` |

行业侧没有「GUIDE.md」「.claude-plugin 通用注册表」这类规范：前者是本框架的项目索引约定，后者是 Claude Code 的插件清单格式。中性的是技能内容（Agent Skills）与分发器，不是宿主清单路径。

## Decision

### D1 组织与称呼

| 概念 | 正名 | 说明 |
|---|---|---|
| 产品／组织（L0） | **酒馆冒险团**（团部） | kai-mode 本身；家即团部 |
| 人类所有者 | **团长** | 席位名；「会长」退役 |
| 项目团队（L1） | **副本攻坚队** | 一个长期项目一队；旧「项目冒险团」 |
| 项目线负责人 | **队长** | 字段 `project_lead`；旧「项目团长」；「指挥官」不保留 |
| 核心能力 | **调度／参谋部** | `staff` 是方法件，不新增岗位 |
| 默认入口 | **侍从长** | 艾莲·乔（鲨鱼妹）；职责是前台／书记，BOOK 仍归书记；`default_entry`＋`top_router` |

称呼面与席位面分开：**主人**是鲨鱼妹对团长的专属爱称；其他角色按各自性格设计称呼，不套用「主人」。
「团长」只指人（用户），不再指任何 AI 角色。

### D2 席位与机器键

- 一个项目线一个副本攻坚队，其负责人正名**队长**；「指挥官」不使用，也不设两级。
- `project_lead` 字段保留；`role_type: project_lead` 保留；`top_router`／`default_entry` 不动。
- 记忆层机器键 `guild` 改 `team`，旧键保留一版只读兼容。

### D3 项目、任务与施工

- **副本＝长期项目**（由「项目」认领定义），不再是单次任务。
- **单个任务＝任务／票／issue**；`task_id`、run、验收与证据仍挂在任务上。
- 施工动词：**刷副本／下副本／刷本**。
- **攻略**语义保留，指项目人读说明；文件名由 `.ai/GUIDE.md` 改为 `.ai/README.md`，
  模板改 `templates/README-template.md`。`map-write.py` 的 `--guide` 参数保留（语义是攻略），不破调用方。
- 代码里作「文件副本」解的「副本」（`magpie-sync.py`、`doctorlib` 等）改称「拷贝／备份」，不参与本口径。

### D4 记忆层

| 层 | 正名 | bank |
|---|---|---|
| 共享层 | **团队层／团队库** | `agent-30bc9422`（id 不变） |
| 项目层 | 项目库 | 项目 id 即 bank_id |
| 人物层 | 人物仓库 | `assistant:*` |
| 用户层 | 用户库 | personal |

Hindsight 里 `agent-30bc9422` 的库显示名一并改为**团队库**；bank id 不变，改名前后留清单可对账。

### D5 宿主私有化边界

**公有资产不得住宿主私有命名空间；宿主私有件只许出现在适配层。**

- 插件注册表唯一源＝根 `registry.json`；`.claude-plugin/marketplace.json` 与各插件的
  `.claude-plugin/plugin.json`、`.qoder-plugin/plugin.json` 改为生成物，由适配层脚本落盘。
- `magpie-sync.py` 的宿主路径表移入 `adapters/<宿主>` 数据，不在通用脚本里硬编码。
- 通用 worktree 统一落 `.worktrees/`，`.claude/worktrees/` 合并后清空。
- 例外只有宿主强制路径（如 `.github/workflows/`），逐条登记理由。
- `adapters/openbot/agents/*`、`adapters/<宿主>.md` 属适配层，允许私有。

### D6 退役与投影

- `primary` 档位、「4 核心 + 4 专家」、旧中央库技能副本与旧投影一律清掉。
- 投影重装优先链接（Windows 实测：目录 junction 可用，符号链接需管理员权限）；链接不可靠时装 git 钩子，在每次 merge 后跑幂等同步脚本。
  钩子不随 clone 走，由安装步骤写入；同步失败只记录、不阻塞合并。

### D7 Kai-vass → Kai-studio

项目改名单独一条迁移线，不和本词汇迁移混做：它牵 OpenBot agent 名与 id、项目路径、region 配置、库绑定。
`memory-bindings.json` 的项目库已经是 `kai-studio`。康娜仍是这条项目线的负责人。
2026-12-08 团长决定：这条迁移由他人接手，本 ADR 只登记边界，不派任务。

### D8 迁移顺序与门禁

固定顺序，反了会两次替换互相撞车：

1. 词汇表定稿（GLOSSARY 唯一家）。
2. **团长→队长**（AI 侧）。
3. **会长→团长**（用户侧）。
4. 公会→团队、副本翻面、攻略落 README。
5. 机器键 `guild`→`team` ＋ 兼容读。
6. 角色层、装备层、记忆层、生成件。
7. 宿主私有化收口。
8. Kai-vass→Kai-studio（他人接手，单独票）。
9. 投影重装；清理完成后把旧词加进 `docs/canon.json` 的 `retired_terms`（历史 ADR／design 豁免）。

每阶段跑三件：`python scripts/doctor.py`、全量 pytest、`python scripts/plugin-check.py`。

### D9 输出规范是全局默认

`roles/output-contract.md` 是 kai-mode 的全局通用默认输出规范：所有角色指令、技能与宿主投影只引用，不复述；宿主只能追加差异，不得另立正本。UI 生成模式只定义渲染器接口（语言／组件白名单／静态降级由渲染器声明），不绑定 OpenUI；OpenUI／OpenBot 看板细节归适配层。

## Consequences

- 一套组织语言：L0 团部、L1 攻坚队、人（团长）与 AI（队长）不再共用一个「团长」。
- 「副本」从任务变成项目，原任务语义由「票」承接；代码里的 copy 同形词必须先改，否则批量替换会误伤。
- 机器键只动记忆层一处，风险小；Hindsight 的库显示名是外部状态，改名要留前后清单。
- 文字量约 400–500 处、60–70 个文件，没有新业务逻辑；最大风险是「团长／副本／攻略」的一词多义，禁止全局替换。
- 可机械化的部分走脚本（命名审计、宿主清单生成、ADR 索引、结构页、手册）；一词多义的分类必须人判。
- 宿主清单改成生成物后，Claude Code 若要求仓内固定路径，需要安装时生成而不是删掉；否则该宿主无法直接从仓安装。

## References

- `GLOSSARY.md`（词义正本）
- `docs/package-layout.md`、`docs/skill-layout.md`（打包与目录契约）
- `adapters/README.md`（宿主落法）
- `roles/memory-bank-policy.md`、`roles/memory-bindings.json`（记忆分层）
- `docs/design/2026-12-08-adventure-party-terminology-migration.md`（任务拆解）
