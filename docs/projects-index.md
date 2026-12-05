---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_9f9d71f8f05b11f1a20652540072b1e8
    ReservedCode1: LNKSqKb7u0i3ugsXcoGX42m5Achs+I7fa9paFzuuxCRKrIng8nrGsX93B8McJDChBkMrZd8GbFfFIgWZePB49YvU+MrGjj64plTvjd3Kgw/oODxQNb9qbKW1zRNTQ51MVPAXlVNv5WcZz6Hg8ip2vRXJxbveTD7kk9Af2lYh5XUdbAGJkVBsKQA5llM=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_9f9d71f8f05b11f1a20652540072b1e8
    ReservedCode2: LNKSqKb7u0i3ugsXcoGX42m5Achs+I7fa9paFzuuxCRKrIng8nrGsX93B8McJDChBkMrZd8GbFfFIgWZePB49YvU+MrGjj64plTvjd3Kgw/oODxQNb9qbKW1zRNTQ51MVPAXlVNv5WcZz6Hg8ip2vRXJxbveTD7kk9Af2lYh5XUdbAGJkVBsKQA5llM=
---

# 项目索引（人读）

> 本页只做导览与指针，不承载判据，也不复述任何项目事实的取值。某一层该归框架仓还是归项目仓，判定口径唯一家是 ADR-0016 的 D1，本页不复述它；本页只回答「本机有哪些真实项目、各自住哪、是不是版本仓」。

## 口径

- 覆盖范围：本机 kaikaikid 根下 tools/ 与 workspaces/ 的一级目录（不含子目录里的嵌套件，mcp 例外——其下只有一个服务目录，按容器登记）。
- 相对路径：相对 kaikaikid 根，用正斜杠书写，不带盘符。表中路径列刻意不加代码标记，避免被当成仓内文件指针。
- 是否 git 仓：该目录下 .git 存在（目录或文件）即为是；worktree 与手工拷贝的槽位也按此判。
- 票源：本页不复述票平台、平台仓标识、汇总票号等取值——它们是项目事实，唯一家是该项目的 .ai/kai-mode.project.json 的 issue 段。本列只记「已装并登记」或「未装」，据此知道该去哪儿查。
- 状态取值：在用／参考镜像／空壳（仅初始化过版本仓，无工作树内容）／工具目录（无版本仓的本地脚本与服务）／工作区（多仓协作面）／数据目录（运行时数据根，不是项目）／派生副本（工作副本槽位，不是独立项目）。
- 排除口径：虚拟环境、包缓存、归档、临时目录、会话产物（按日期命名的批处理目录）、空目录、以及根下散落的脚本与日志。排除项在文末逐条列出，便于复核。

## tools/

| 名称 | 相对路径 | 是否 git 仓 | 用途（一句话） | 票源 | 状态 |
|---|---|---|---|---|---|
| agent-account-pool | tools/agent-account-pool | 否 | 账号池与其托盘入口（池数据在 pool/ 下） | 未装 | 工具目录 |
| astryx | tools/astryx | 是 | 设计系统与前端组件库源码，自带 adapter 说明 | 未装 | 在用 |
| disk-keeper | tools/disk-keeper | 否 | 磁盘守护脚本、安装件与运行日志 | 未装 | 工具目录 |
| hindsight | tools/hindsight | 否 | 记忆桥本地服务：嵌入服务、UI 服务与启动件 | 未装 | 工具目录 |
| kai-mode | tools/kai-mode | 是 | 本仓：执行内核、技能、角色、协议与唯一门禁正本 | 本仓自身不装实例 | 在用 |
| kai-studio | tools/kai-studio | 是 | 仅完成版本仓初始化，工作树为空 | 未装 | 空壳 |
| kwp-reference | tools/kwp-reference | 是 | Knowledge Work Plugins 上游参考镜像，按领域分目录 | 未装 | 参考镜像 |
| magpie | tools/magpie | 否 | 上游技能与网关相关的工作目录（插件源、导出件、探测留档） | 未装 | 工具目录 |
| mcp | tools/mcp | 否 | MCP 服务容器，当前仅 notion-mcp-server 一个服务 | 未装 | 工具目录 |
| openui | tools/openui | 否 | 本地 OpenUI 渲染与 doctor 看板演示件 | 未装 | 工具目录 |
| pstack | tools/pstack | 是 | 上游 pstack 独立镜像（agents、skills、automations） | 未装 | 参考镜像 |
| rss | tools/rss | 否 | 自托管订阅服务栈：FreshRSS、RSSHub、桥接件与运行期依赖 | 未装 | 工具目录 |
| skills-upstream | tools/skills-upstream | 是 | 上游技能集镜像，技能正文与打包件在此 | 未装 | 参考镜像 |
| speech-to-speech | tools/speech-to-speech | 否 | 本地实时语音对话控制台（配置、控制台与服务脚本） | 未装 | 工具目录 |

## workspaces/

| 名称 | 相对路径 | 是否 git 仓 | 用途（一句话） | 票源 | 状态 |
|---|---|---|---|---|---|
| Agents-Control | workspaces/Agents-Control | 否 | 代理编排工作区：网关接口、计划、提示词与会话记录 | 未装 | 工作区 |
| Global-Control | workspaces/Global-Control | 否 | 全局架构规范主文档与工作区配置 | 未装 | 工作区 |
| Kai-vass-Control | workspaces/Kai-vass-Control | 是 | 受本仓方法治理的项目仓，含自己的门与记录面 | 已装并登记 | 在用 |
| agent-data | workspaces/agent-data | 否 | 各宿主与框架的全局数据根，按宿主分目录 | 未装 | 数据目录 |
| ai-governance-skillset | workspaces/ai-governance-skillset | 是 | AI 治理技能集：角色说明与技能正文 | 未装 | 在用 |
| kai-mode-Control | workspaces/kai-mode-Control | 是 | 项目差异层实例工作区，旧实例已归档在其子目录 | 已装并登记 | 在用 |
| wt-s11-dock | workspaces/wt-s11-dock | 否 | 某项目的工作副本槽位，随主仓走动，不是独立项目 | 未装 | 派生副本 |

## 已排除（不入表）

| 名称 | 相对路径 | 排除原因 |
|---|---|---|
| .kai-mode-tmp | tools/.kai-mode-tmp | 临时目录，内容全是 board 测试批次目录 |
| hindsight-fts | tools/hindsight-fts | 记忆桥的编译附属件，只有字节码缓存，无正文 |
| hindsight-venv | tools/hindsight-venv | 虚拟环境 |
| pip-cache | tools/pip-cache | 包缓存（http、wheels、自检） |
| tools 根散件 | tools/ | 顶层散落的日志、一次性脚本与一份说明页，不构成目录级项目 |
| .attic-20260908 | workspaces/.attic-20260908 | 归档（git 管理、主树、槽位、抢救件） |
| attic | workspaces/attic | 归档，内容为某项目仓的历史副本 |
| .codex | workspaces/.codex | 工作副本容器，只有槽位目录 |
| .hermes agent | workspaces/.hermes agent | 空目录 |
| .qoder-tmp | workspaces/.qoder-tmp | 临时目录，内容为一次合并产物 |
| CC | workspaces/CC | 空目录 |
| openpencil | workspaces/openpencil | 空目录 |
| Codex | workspaces/Codex | 会话产物，按日期命名的批处理目录 |
| WorkBuddy | workspaces/WorkBuddy | 会话产物，按时间戳命名的批处理目录 |
| WorkBuddy AI | workspaces/WorkBuddy AI | 会话产物，按时间戳命名的批处理目录 |
| _tmp_1990_basetemp | workspaces/_tmp_1990_basetemp | 测试临时目录，内容为测试用例命名的工作目录 |
| kai-backups | workspaces/kai-backups | 备份仓，按时间戳全量快照 |
| workspaces 根散件 | workspaces/ | 顶层散落的切换脚本与日志，不构成目录级项目 |

## 维护

机器读：`python scripts/list-projects.py`（按本页两张主表输出；`--area tools|workspaces`、`--status 在用`、`--md`、`--tsv` 可选）。脚本只解析本页，不另存清单，新增项目也不需要在别处同步。

新增、改名、迁移或退役一个项目时改本表；判据（谁归框架层、谁归项目层）不写在这里，只按 ADR-0016 的 D1 判定并回到它唯一的家去登记。
*（内容由AI生成，仅供参考）*
