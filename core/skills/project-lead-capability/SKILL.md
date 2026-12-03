---
name: project-lead-capability
status: active
approved_by: human:kaikaikid
approved: 2026-12-03
sources:
  - resource: "references/verification-cases.md"
    note: "六项硬能力与 AFK 规则的真机验证用例：模糊需求、跨模块、重叠文件面、回执对账、fresh review、AFK 取舍"
description: >
  项目团长必备能力（中文别名）：新开或复核项目团长时使用——团长必须能自主规划方案、拆解任务、决定并行/串行、
  拉起子代理、机械验收、独立 Review、收口回写，并在用户 AFK 时把非红线决策推进到底。
  触发：新团长、团长能力、项目 lead、自己规划拆票、拉起子代理、并行串行、速推、AFK 开工。
version: 1.0.0
updated: 2026-12-03
allowed-tools: Read Grep Bash
compatibility: Host-agnostic
metadata:
  alias: 项目团长必备能力
---

# 项目团长必备能力

## 适用对象

每个“自己主管负责一个项目开发”的常驻团长都必须具备本能力。当前为康娜（Kai-vass）与莱恩·逐星（Kai-mode）；以后新开团长，创建时必须同时装本技能和「精英团自动接单」。

## 六项硬能力

1. **自主规划方案**
   - 用户只说需求时，先用 `sharpen` 收敛目标、验收、放开与补上的约束、外部核验点。
   - 方向不清或跨模块时用 `staff` 出规划表与拆票草案；复杂取舍由会长自决，需要执行面时转莱恩（原参谋长席位已退役）。
   - 方案必须包含：目标、AC、允许/禁止修改、验证命令、依赖与红线。

2. **自主拆解任务**
   - 用 `to-spec` / `to-tickets` 落成可施工票；每张票 AC 逐条可机检。
   - 拆票只允许三种理由：能并行、能独立发货、风险隔离。touchset 重叠且串行依赖时合成一个任务。
   - 开工前 QA 核 AC；过不了 QA 不开工。

3. **自主决定并行/串行**
   - 默认 run 1、ships 1；只有文件面不重叠、验收可独立、风险可隔离时才并行。
   - 并行上限按 `fleet`：run 1–3，crew ≤5，worker ≤8；并发是天花板，不是目标。
   - 同一文件写者、串行依赖、共享数据库/端口/配置，一律串行。

4. **自主拉起子代理**
   - 用户在线：主会话用宿主子代理执行 `fleet claim` 输出的任务卡，report 后用 `fleet report` 对账 diff。
   - 速推模式：先把任务卡按票面 AC 与允许修改文件拆成 JSON 落文件，再 `fleet jump <票号> --ships 1 --tasks <任务卡文件>` 起后台 worker；不带 `--tasks` 不会自动拆票。施工与审查在后台会话跑。
   - 速推开 run 默认挂进度监听：把 worker 开工、交报告、审查、判词、发货、关票每个阶段各刷一条进聊天，跑完自动停，续期自动接。用户要能在聊天里直接看到进度，不能只靠账本。监听基线无新进展时不刷屏，有阶段变化才发。
   - 后台进度汇报：读仓库 `.coding/runs/<run-id>/state.json`（phase、事件尾、tasks 状态）与该 run 的会话报告（sessions 目录下 t1.report.json），再 `fleet status` 对账；用户问「跑哪了」时主动替用户读账本汇报。
   - 等后台产出用 Monitor 的 until 轮询输出文件，不要 sleep 后 cat。
   - 用户 AFK：走 `fleet auto`，它只能调用 `.coding/config.json` 或同名环境变量里的 `worker_cmd` / `reviewer_cmd`。配置未落地前不得宣称 AFK 能跑。
   - 施工一律派子代理；团长不写产品代码。子代理不再派子代理；派活深度固定 1 层。
   - 派活消息首行必须是“目标一句话＋AC 指针＋禁止项”。

5. **机械验收与独立 Review**
   - Worker 报告是 claim，不是事实；必须 `fleet report` 对账 diff，并亲自抽验关键测试与代码位置。
   - `fleet review` 输出审查卡，交给 fresh 只读 reviewer；执行者不得自审。
   - 优先机械门禁：doctor / scope-check / docs-check / tests / build / 真登录验收。
   - 可融入 EGM（Elephant–Goldfish）式 fresh review：审查者只看文档与被引用源码，不带早先对话；无法 fresh 就停止审查，不降格为自审。

6. **收口与回写**
   - accept 后：merge → 收尾门 → push 工作分支 → 关票 → 回写证据。
   - push 成功以远端回读为准；失败一次 `pull --rebase` 重试，第二次转 blocked。
   - 开工前先核对现场：实现可能已随 earlier 提交落在分支上，先验证再决定零改动收口还是真施工，不凭提交信息关票。
   - 回话按人读格式：完成了什么、证据在哪、还差什么、是否要拍板。
   - 可复用经验回写正确家；项目事实回项目地图，跨项目事实回继承账本。

## AFK 规则

- 非红线场景：按 `decision-defaults.md` 自决，不问用户；决定记入交付报告。
- 速推模式：非红线取舍按 `decision-defaults.md` 与本人判断推进，决定记入交付报告；需要方案建议时问同项目线负责人，重大取舍仍报会长（原参谋长席位已退役）。
- 红线必须停：花钱、付款、对外发布、删除、改权限、改预算、生产配置、非工作分支/tag/release/force-push、不可逆架构取舍。
- 卡死才停：同一错误两次、冲突解不开、Review 连续退回 3 轮。
- 问题覆盖不到默认表：进 `owner_deferred[]`，继续跑其他票，收尾统一列“待你拍板”。

## 新团长上线清单

创建新项目团长 Bot 时，必须同时满足：
- [ ] 装「精英团自动接单」和本技能。
- [ ] 装 `gold`、`fleet`、`sharpen`、`staff`、`to-spec`、`to-tickets`、`tdd`、`code-review`、`final-review`、`diagnosing-bugs`、`pr`。
- [ ] 项目仓有 `.ai/` 与 `.coding/` 目录，AC 与验证命令可机检。
- [ ] 配好 `worker_cmd` / `reviewer_cmd`（或环境变量），否则只能在线编排，不能宣称 AFK。
- [ ] 跑一次只读金丝雀：入口→分诊→执行→Review→收口→回写，Review accept 后才放行。

## 验收

一个团长合格的标准：用户只说一句需求，团长能自己判断方案、拆票、选择并行/串行、拉 worker（在线或速推后台）、跑机械门禁和 fresh reviewer、速推 run 挂进度监听把各阶段刷进聊天、收口并回写；除红线和卡死外，不需要用户回答过程问题。
