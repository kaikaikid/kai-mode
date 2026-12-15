# 项目索引、地区与攻略：落点与投射规则

一句话：**索引住框架仓、地区住项目仓、攻略只链接不复述**；模板、章节契约与渲染器住框架仓。
裁决来源：ADR-0038（`map.json` ＋ `map-check`／`map-write` 退役，项目索引成为唯一正本）、ADR-0037 D3（`project:<region-id>`）。术语见 [GLOSSARY](../GLOSSARY.md)。

## 0. 各类东西，各自的唯一家

| 东西 | 落点 | 性质 | 谁写 |
|---|---|---|---|
| 项目索引（人读正本） | `docs/projects-index.md` | tracked；本机项目清单唯一正本 | 增删项目时改这一页 |
| 索引机器读 | `python scripts/list-projects.py` | tracked 脚本；只解析该页两张主表 | 框架维护 |
| 地区 | 一个项目仓（region-id 是它的身份） | — | — |
| 地区机器契约 | `<repo>/.ai/kai-mode.project.json` | tracked；机器字段唯一家 | `scripts/init-project.py` |
| 攻略 | `<repo>/.ai/README.md` | tracked；人读 | 项目开工时按模板填 |
| 攻略章节契约 | `schemas/guide.schema.json` | tracked | 框架维护 |
| 地区技能 | `<repo>/.ai/skills/project-skills/` | tracked；项目专属技能正本 | 项目自己 |

数据根口径见 [agent-data-layout.md](agent-data-layout.md)。tracked 仓里不许出现盘符绝对路径；
机器的真实项目路径只写进项目索引的相对路径列（相对 kaikaikid 根，不带盘符）。

> 已按 ADR-0038 退役，不得再作为现行机制引用：`<KAI_AGENT_DATA_ROOT>/kai-mode/map.json`、
> `scripts/map-check.py`、`map-write`，以及 `schemas/map.schema.json`（文件留档，不再有消费者）。 <!-- canon:allow-retired -->
> 任何文档都不许再要求跑 `map-check`，也不许另存第二份项目地图——索引只有 `docs/projects-index.md` 一份。

## 1. 项目索引的形状

正本 `docs/projects-index.md`，两张主表：`## tools/` 与 `## workspaces/`，列固定。

| 列 | 含义 |
|---|---|
| 名称 | 项目名（人读短名） |
| 相对路径 | 相对 kaikaikid 根、正斜杠、不带盘符；刻意不加代码标记，免得被当成仓内文件指针 |
| 是否 git 仓 | 该目录下 `.git` 存在即为是（worktree 与手工拷贝槽位同判） |
| 用途（一句话） | 只导览，不写取值 |
| 票源 | 只记「已装并登记」／「未装」，不复述票平台与票号 |
| 状态 | 在用／参考镜像／空壳／工具目录／工作区／数据目录／派生拷贝 |

- 覆盖范围：本机 kaikaikid 根下 `tools/` 与 `workspaces/` 的一级目录。
- 排除表在文末逐条给原因：虚拟环境、包缓存、归档、临时目录、会话产物、空目录、根下散落脚本与日志。
- **只导览与给指针**：票源、平台仓标识、汇总票号等是项目事实，唯一家是该项目的
  `.ai/kai-mode.project.json` 的 `issue` 段。
- 新增一个项目＝改这一页（对应区的表，必要时补排除表），不新增清单文件、不写第二份地图。

## 2. 机器读：list-projects.py

```bash
python scripts/list-projects.py                 # 全量
python scripts/list-projects.py --area tools    # 只看某一区：tools / workspaces
python scripts/list-projects.py --status 在用    # 只看某一状态
python scripts/list-projects.py --md            # Markdown 表格
python scripts/list-projects.py --tsv           # 制表符分隔
```

- 只解析 `docs/projects-index.md` 的两张主表，不另存清单、不缓存；新增项目只改那一页。
- 解析不出东西就是那一页格式坏了：修页面，不引第三份数据源，也不回退到找 map.json。
- `--root` 只用于在别的仓根跑（默认＝脚本上溯一级），不是第二正本。

## 3. region-id 规则

- 形如仓库名 slug：`^[a-z][a-z0-9-]*$`。
- 本机内**唯一、不可变**；改名或原仓库名不是 slug 时，只在索引备注里写旧名，不改 id。
- 记忆命名空间 `project:<region-id>` 直接取这个值（ADR-0037 D3）；region-id 变了等于换了命名空间。

## 4. 攻略（README.md）

- 落点 `<repo>/.ai/README.md`，tracked、人读；模板 `templates/README-template.md`。
  （2026-12-08 起该文件名为 `README.md`，语义仍是「攻略」；更早的旧文件名已退役。） <!-- canon:allow-retired -->
- 章节：目标与边界、目录地图、命令、角色与技能、红线、交付、坑、链接。
- **只链接，不复制**：命令、路径、票平台、发布形态等机器字段仍只住 `.ai/kai-mode.project.json`；
  攻略重复一条机器事实即视为漂移。
- 章节契约住 `schemas/guide.schema.json` 的 `x-guide-sections`；缺节只提示（模板迁移是渐进的），不判红。

## 5. 投射规则（Q19）

| 东西 | 怎么投 | 关键约束 |
|---|---|---|
| 项目技能 `.ai/skills/project-skills/*` | 宿主 skills 目录优先 **junction** 指向正本；失败才 **copy** | junction 只对项目 skills；copy 出来的拷贝必须标 `generated cache` |
| 专家 profile `.ai/roles/profiles/*.md` | `render-roles.py` 渲染 | 是**渲染缓存**，不是链接；标 `generated cache`，项目 `.gitignore` 排除，升级重渲染 |
| 框架内容 | 不投进项目仓 | 不许把框架 skill/角色 junction 进项目；按名从宿主中央库调用 |
| 主树 `node_modules` | 不软链、不 junction | 依赖在各自 worktree 离线装 |

为什么区分三种：正本要 tracked 可审计；链接要能一眼看出指向；缓存要能随时重建、绝不手改。
`copy` 兜底只在 junction 不可用（权限、跨盘、宿主限制）时用，所以必须留下 `generated cache`
标记，升级时才敢覆盖。

## 6. 一个事实只有一个家

| 事实 | 唯一家 | 别处 |
|---|---|---|
| 本机有哪些真实项目、各自住哪 | `docs/projects-index.md` | `list-projects.py` 只解析它；别的文档只链接 |
| 机器路径、命令、票平台、发布形态 | 项目 `.ai/kai-mode.project.json` | 攻略只链接；索引只存相对路径与「是否 git 仓」 |
| 地区身份 | region-id（仓库名 slug） | 记忆命名空间引用它，不复述规则 |
| 人读说明 | 项目 `<repo>/.ai/README.md` | 框架只留模板与章节契约 |
| 数据根布局 | `docs/agent-data-layout.md` | 本文件只指向 |
