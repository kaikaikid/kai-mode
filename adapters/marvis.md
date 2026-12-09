---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_15288e82f30e11f1837252540072b1e8
    ReservedCode1: jaBVDjBb9DH2mwRxDJRKUev3kZDZuPRwLV8bF4tZaRUCp2UeReeUwdlJ1fSeXYvj7fForKj9tvRg4HNKCls9QSeqwct+LeWfmdxKGrM4Xo864VpDlKAME0u4vHfXcTpWqSNPEX2l4I9OxNl4WV5WGkfUxEfbMBcS8VkfRrC8gfb7bMKZqdVHvovpjl0=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_15288e82f30e11f1837252540072b1e8
    ReservedCode2: jaBVDjBb9DH2mwRxDJRKUev3kZDZuPRwLV8bF4tZaRUCp2UeReeUwdlJ1fSeXYvj7fForKj9tvRg4HNKCls9QSeqwct+LeWfmdxKGrM4Xo864VpDlKAME0u4vHfXcTpWqSNPEX2l4I9OxNl4WV5WGkfUxEfbMBcS8VkfRrC8gfb7bMKZqdVHvovpjl0=
---

# Marvis 适配（桌面端 · 主人格 + 内置子代理）
> 本文件是 `adapters/README.md` §1 四步探测在 Marvis 上的实测读数与落法。
> 只写与其它宿主不同的地方；通用规则见 README。

## 0. 一句话
Marvis 是**单主人格 + 内置子代理**的宿主：一个常驻主 Agent 面向用户，施工通过 `dispatch_task`
派给宿主内置的专业子代理（file-agent / computer-agent / app-agent / browser），子代理返回后由主
Agent 收口。它没有「角色间消息」——不存在 agent 之间互相发消息的通道。

## 1. 四步探测（2026-12-08 实测）

| 步骤 | 读数 |
|---|---|
| ① 入口 | 桌面端 Marvis；工作目录 `%APPDATA%\Tencent\Marvis\User\<openid>\workspace\conv_<id>\`，下含 `temp\`（中间产物）与 `output\`（结果产物） |
| ② 新上下文口 | **有**：每次会话一个 `conv_<id>` 独立上下文；`dispatch_task` 派生的子代理各有独立上下文，同名子代理跨轮复用同一套上下文 |
| ③ 权限口 | **无 per-tool 白名单**；靠三层收口：工具原生确认卡（`delete` 勾选、`ask_user` 垂询）＋ 风险分级（高中低）＋ Skill `always_on` 常驻指令 |
| ④ 定时口 | `create_scheduled_task`：`timeout` / `cron` / `interval`（interval 最小 30 分钟）；`modify_scheduled_task` 改期改频 |

## 2. 会话语义（与一次性进程宿主的关键差异）

- **上下文是连续的**：同一 `conv_<id>` 内多轮共享上下文，不存在「每次运行独立会话」这种切段。
  需要干净上下文时开新会话，不能靠命令清空。
- **子代理上下文无历史读取权**：子代理看不到主 Agent 的对话历史，派发时必须把对象、路径、
  已确认条件随 `current_task` / `memory_ids` / `attachments` 一并交出去。
- **同名子代理复用上下文**：重复派给同一个 `agent_name` 时，它能看见自己上一次的工作内容。

## 3. 派活落法

| kai-mode 语义 | Marvis 落法 |
|---|---|
| 派给注册角色 | `dispatch_task(agent_name=...)`，`agent_name` 只能是宿主内置子代理名 |
| 任务包（目标／范围／验收／权限／交付位／停条件） | 压进 `current_task`；背景走 `memory_ids`；文件走 `attachments` |
| 回执 / 收口 | `dispatch_task` 返回正文即回执；完整结果用 `present_result(agent_id=...)` 原样呈现 |
| 角色间互相发消息 | **不存在**，也不允许模拟 |

## 4. MCP 能力落法

宿主通过 `invoke_mcp_tool(server="magpie", tool_name="<server>__<tool>", arguments={...})` 调 MCP，
调用前须 `list_mcp_tools(server="magpie")` 取 schema。当前已实测在册：

- `open-code-review__*`：`ocr_status` / `review_workspace` / `review_commit` / `review_range` / `scan_files`
  （ocr.exe v1.14.9，provider=magpie，model=group/kai-review）
- `hindsight__*`（43 个）与 `hindsight-fts__*`（4 个）：记忆读写

## 5. 边界与缺件

- **不臆造读数**：没有项目实例（缺 `.ai/kai-mode.project.json`）或不在受管仓库内时，轮首状态卡按
  缺件三格登记（缺什么／卡在哪一步／要谁拍补），不二次推断。
- **不做角色间编排**：Marvis 上没有角色消息通道，凡「给某某角色发消息」的任务在本宿主无法成立，
  记录下来交用户换宿主，不假装已发。
- **正本唯一**：`magpie-skills\.skills\` 是同步器管的副本，手改前先改生成器正本再重生成。
*（内容由AI生成，仅供参考）*
