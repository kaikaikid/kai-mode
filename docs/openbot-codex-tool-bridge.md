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
   宿主才开始监听桥端口（端口文件 `mcp\port`，宿主从 28418 起找空闲口；
   桥脚本每次 serve 时读该文件，不要手写死 automation 端口）。
2. **Codex 配置绑定**：共享 Codex 配置 `workspaces/agent-data/codex/config.toml` 须含
   `[mcp_servers.openbot]`，指向 `resources/cli/openbot-mcp.mjs serve bridge`
   （node 绝对路径 + 脚本绝对路径，`enabled = true`）。
   Codex 会话据此获得 `mcp__openbot__*` 工具（含 `send_message`、`tool_call`），
   与宿主动态工具命名空间同名，互发可达。
3. **provider 默认**：新建助理默认 provider 按团长既定口径（现行全席 `codex` +
   `group/kai-models`）；工具桥不依赖该口径，Claude 席位同样可经桥调用，
   但不得以「换 provider」作为修工具绑定的手段（换模型属红线，须团长批）。

## 发信能力判定标准（新建后必测）

- 新会话（不得只测恢复的旧会话）中原生调用 `send_message`（或桥上
  `mcp__openbot__send_message`）向鲨鱼妹发一封 `expectsReply: true` 测试；
- 鲨鱼妹确认送达并回执，记录 messageId / delivery id；
- 任一席位返回 `unsupported call` 即判定不合格：先查桥授权存在性、端口文件、
  Codex 配置条目，再考虑宿主更新；禁止以 automation 接口代发冒充原生通过
  （automation 接口只作应急兜底，保留不动）。

## 回滚

- 撤销授权：`node resources/cli/openbot-mcp.mjs revoke bridge`；
- 摘配置：删 Codex 配置中的 `[mcp_servers.openbot]` 条目（改前备份 config.toml）；
- 两步后重启 OpenBot 即回退到改前状态（Codex 席位恢复 unsupported，automation 兜底仍在）。

## 例外登记

（暂无）任何席位不建桥、或不按本口径验收，须团长批准后在此登记席位与理由。
