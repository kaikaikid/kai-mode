# OpenBot 新建助理默认配置口径：Codex 会话工具桥（2026-12-21）

> 适用：经 OpenBot 新建的助理在本机（单机正本部署）的默认 provider / 工具绑定。
> 例外须团长批准并在本文件登记。

## 背景（实测根因，2026-12-21）

- Codex 席位（莱恩、萨尔等）调 `openbot.*` 一律返回 `unsupported call: …`；
  同文案在 Codex CLI 本体（`provider-runtimes/codex/win32-x64/0.179.0/bin/codex.exe`）
  二进制中命中，OpenBot 主包与日志中均无此文案：是 Codex 在会话未注册该动态工具时的拒绝。
- 宿主侧：Codex 线程启动/恢复参数对 codex provider 不传 `dynamicTools`
  （`app.asar` 中 `client.provider === "codex" ? {} : { dynamicTools: … }`），
  只在配置里设 `features.code_mode.direct_only_tool_namespaces`；
  恢复的旧会话因此没有注册 `openbot` 动态工具命名空间。
- 3426 工具过滤代理只摘 `request_environment_input` 一个工具
  （`magpie/scripts/kai-tool-filter-proxy.py`，`proxy.log` 实证），与本故障无关。
- Claude 会话有宿主原生工具桥（`tool_call` 可达），Codex 会话没有等价执行路径。

## 默认口径（新建助理照此建）

1. **工具桥授权**：本机须存在 MCP 桥授权（`%APPDATA%\OpenBot\mcp\clients\bridge` +
   `grants\<tokenhash>.json`，agentIds 覆盖全体常驻席位）。首次新建授权后重启 OpenBot 一次，
   宿主才开始监听桥端口。端口文件 `mcp\port` 只在建 grant 时以 `wx` 写默认口 28418，
   宿主启动时按该文件读口（savedPort），**文件缺失不会自动重写，禁止删除**；
   缺失时须确认 28418 空闲后按 grant 默认口径补写并留痕，再重启宿主。
   桥脚本每次 serve 时读该文件，不要手写死 automation 端口。
2. **Codex 配置绑定**：共享 Codex 配置 `workspaces/agent-data/codex/config.toml` 须含
   `[mcp_servers.openbot]`，指向 `resources/cli/openbot-mcp.mjs serve bridge`
   （node 绝对路径 + 脚本绝对路径，`enabled = true`）。
   该条目只对 standalone Codex CLI 生效；宿主托管的 Codex 线程下发时会把
   用户配置中的全部 `mcp_servers` 置为 disabled 并剥除 transport
   （`codexThreadMcpServers`），只对宿主登记的服务器置 enabled=true。
   因此托管会话要获得桥工具，须另把桥以非保留名 `bridge` 登记为宿主
   MCP 服务器（走宿主 save/UI，禁止直改 `projection_mcp_servers` 事件投影表；
   名字禁用 `openbot`，其为保留名）。登记后新会话工具名为
   `mcp__openbot_bridge__*`。
3. **桥工具与发信映射（实测，2026-12-21）**：桥面共 10 件任务工具
   （`list_agents`、`start_task`、`send_task_message`、`list_tasks`、
   `get_usage`、`get_task_result`、`wait_for_task`、`stop_task`、
   `close_task`、`reopen_task`），**没有 `send_message`/`tool_call`**。
   发信映射为：首发用 `start_task(agentId, text, requestId)`，凭返回的
   receipt 用 `wait_for_task`/`get_task_result` 收回复；续话用
   `send_task_message(taskRef=receipt, text, 新 requestId)`。
   grant.actions 含 `publish` 时另有 `ask_<席位>` 工具，其本质仍是
   按席位包装的 start_task。宿主侧发送人是连接级成员 `MCP · bridge`
   （senderId=`mcp:<sha256(token)>`），grant 的 agentIds 是可投目标名单，
   不是发送席位身份；桥验收只证明连接级可达，不得冒充席位身份级原生发信。
4. **provider 默认**：新建助理默认 provider 按团长既定口径（现行全席 `codex` +
   `group/kai-models`）；工具桥不依赖该口径，Claude 席位同样可经桥调用，
   但不得以「换 provider」作为修工具绑定的手段（换模型属红线，须团长批）。

## 发信能力判定标准（新建后必测）

- 新会话（不得只测恢复的旧会话）中经桥 `start_task` 向鲨鱼妹发一封测试，
  凭 receipt 用 `wait_for_task` 收到她的回复，记录 receipt 与回复原文；
  续话能力再以 `send_task_message` 同一 taskRef 补测一轮；
- 若宿主尚未登记桥服务器（新会话工具表无 `mcp__openbot_bridge__*`），
  只能在自己工作区以桥脚本实测连接级闭环（serve bridge 的 tools/call），
  回执须注明身份为连接级 `MCP · bridge`、非席位身份级，不得报逐席通过；
- 鲨鱼妹确认送达并回执，记录 messageId / delivery id；
- 任一席位返回 `unsupported call` 即判定不合格：先查桥授权存在性、端口文件、
  宿主服务器登记与 Codex 配置条目，再考虑宿主更新；禁止以 automation 接口代发冒充原生通过
  （automation 接口只作应急兜底，保留不动）。

## 回滚

- 撤销授权：`node resources/cli/openbot-mcp.mjs revoke bridge`；
- 摘配置：删 Codex 配置中的 `[mcp_servers.openbot]` 条目（改前备份 config.toml）；
- 摘登记：宿主中删除名为 `bridge` 的 MCP 服务器条目（若有）；
- 全部摘除后重启 OpenBot 即回退到改前状态（Codex 席位恢复 unsupported，automation 兜底仍在）。

## 例外登记

（暂无）任何席位不建桥、或不按本口径验收，须团长批准后在此登记席位与理由。
