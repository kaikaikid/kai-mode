# autoloop 瘦身迁移方案（草案）

> 日期：2026-12-17。状态：已定版（2026-12-17 团长同意），未施工部分见 handoff/60-board 任务卡。
> 命名定版（待团长确认）：本节主题改称 **agents-mode**（agent 的分发与交互），内含两种运行模式不变：
> 对话模式（人发起）、自动模式（auto-loop，routine 或事件触发）。
> 与框架既有轴的区别：`rolelib.py` 的 bot / 非 bot 是产品形态（装机形态），agents-mode 是运行交互模式，两轴正交。

## 一、目标

砍掉旧 autoloop 的 TS 中台本体（`~/.agent-autoloop/app/`），只保留本机实际在用的两件事，
并留一个初始化入口 skill `/set-auto-loop`，之后需要自动模式时按它重建最小面。

## 二、能力取舍（尽量砍，待团长勾选）

| 能力 | 现状（本机是否在用） | 建议 | 理由 |
|---|---|---|---|
| 飞书取任务 cron（每 2 分钟） | 在用 | 保留，换调度器 | 唯一活件；脚本迁 kai-mode，调度换 OpenBot routine |
| kai.task 按 region 分发 | 在用（仅 1 条真任务） | 保留逻辑，换触发器 | `dispatch.py` / `regions.json` 本就是 kai-mode 件 |
| 卡片审批（ask 发卡、回答后接续） | 未启用 | 只留模式，不留实现 | 模式写进 agents-mode 规则；实现用 OpenBot 的 ask 卡 |
| 规则干跑预演（check / explain / emit --dry-run） | 未用 | 留概念，不留实现 | dispatch 加 `--dry-run` 一行即可等效 |
| pause / resume / replay | 未用 | 砍 | OpenBot routine 启停替代；replay 语义写进规则一句 |
| why 时间线 / spend 统计 | 未用 | 砍实体，留字段口径 | fleet 信封已覆盖回执；spend 口径并入 006 |
| 事实日志加投影内核 | 空转中 | 砍 | 与 fleet 状态机重复，两套调度打架 |
| 插件体系（agent / channel / source 适配） | 未用 | 砍 | 直接调 CLI 即可 |
| delivery PR 流水线 | 未启用 | 砍，留档 | 好点子（不检出 PR、不执行其代码、SHA 锁定）抄一句进审查规则 |
| sim 模拟测试 | 未用 | 砍 | 方法留档，代码不吞 |
| MCP 服务器 | 未用 | 砍 | OpenBot 自带工具面 |
| 多电脑 worker / webhook 通道 | 未用 | 砍 | 单机场景不需要 |

## 三、迁移步骤

1. 留底：`app/` 打包（含 LICENSE，MIT）存 `Shared/backups/autoloop-20261217/`；备份 `rules.json`、`config.json`、feishu-poller 状态文件。
2. 迁飞书脚本：`poll_feishu_openbot.py` 原样搬进 kai-mode `scripts/`，水位线 `state-openbot.json` 一起搬；建 OpenBot routine 每 2 分钟调用它，与旧 cron 行为逐字一致。
3. 并行验证：新旧各跑一轮，比对 seen_ids 与 last_time，只进不重发；验证通过后再停旧 cron。
4. 切 dispatch 触发器：`gen-rules.py` 停写 autoloop 规则；新增 kai-mode 入口命令直调 `dispatch.py`（纯函数，无调度器），产出 `kai.task.<region>` 任务包交 fleet 或 OpenBot routine。
5. 停旧中台：停 daemon（up.pid 进程）、卸计划任务、删除 rules.json 中 kai-* 生成段；`try` 规则一并清理。
6. 门禁：跑 doctor（`canon-dup`、`openbot-projection`、`governance-assets`）确认无引用残留；仓内 `rg agent-autoloop` 清零或只留历史记录。

## 四、/set-auto-loop 初始化入口

落点：kai-mode `skills/set-auto-loop/SKILL.md`，只做最小面初始化，约六步：

1. 检查前置：Python、regions.json 存在且合法（调现有校验，不重写）。
2. 初始化本机配置：生成 dispatch 运行目录与日志位，密钥不进仓。
3. 注册飞书取任务 routine（每 2 分钟），脚本路径指向 kai-mode `scripts/`。
4. 干跑一条：`dispatch.py --dry-run` 预演 region 命中，不真派活。
5. 写一行初始化记录：版本、时间、region 清单，落本机状态位。
6. 自检：doctor 相关门全绿才报完成；没装 OpenBot 时如实报缺件，不假装已具备。

不做的：不装 TS 引擎、不生成规则文件、不注册任何执行会话（执行面归 fleet / OpenBot routine）。

## 五、验收

- [ ] 飞书真消息一条，经新链路到达 OpenBot 且只达一次。
- [ ] dispatch 干跑一条，region 命中正确。
- [ ] 旧 daemon 已停，计划任务已卸，仓内无 autoloop 活引用。
- [ ] doctor 全绿；`VERSION` 与口径不变（本迁移不升版）。

## 六、待团长拍板

1. 命名层级：agents-mode 作总称、内含对话／自动两模式，认不认。
2. 保留清单：上表「保留」两项是否再砍（region 分发只用过 1 次，可连根砍，只留 /set-auto-loop 空壳）。
3. 飞书脚本落点：kai-mode `scripts/`（上表默认）还是 OpenBot 侧 routine 目录。

## 七、定版记录（2026-12-17，团长全部同意）

- 命名：agents-mode 为总称，内含对话模式／自动模式（auto-loop）两模式，定版。
- 保留：飞书取任务与 kai.task region 分发两项保留；其余按第二节砍法。
- 统一入口：auto-loop 全部配置（含飞书）只经 `/set-auto-loop` 设置，不再手改 rules.json 之类的散件。
- 任务看板：纳入。现成件为 kai-mode `boards/kai-mode/`（`board_live.py` 生成，git hooks 自动刷新，数据源为 handoff 卡片、fleet runs、worktrees、ship queue、tower token、GitHub issues）。
  `/set-auto-loop` 增加一步：按 regions 登记看板源并验生成；看板只是展示层，数据正本不搬。
- 飞书脚本落点：随 `/set-auto-loop` 统一管理，脚本本体迁 kai-mode `scripts/`，初始化时注册 routine。

