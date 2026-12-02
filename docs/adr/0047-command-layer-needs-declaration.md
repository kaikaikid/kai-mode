# ADR-0047：执行内核命令层显式声明 needs，统一进出口

- 状态：Accepted（第一段已落地，第二段待做）
- 日期：2026-12-02
- 相关：ADR-0043（分支前缀）、候选 D 架构评审（cli.py 1600 行无命令层）
- 触发：架构评审候选 D —— 31 个命令的能力需求靠"每条命令体自己记得调"，无人从结构上校验

## 背景

`engine/coding/cli.py` 改造前 1600 行 / 72,825 字节，`build_parser()` L1392–1586 平铺注册 31 个命令，`main()` 只有 10 行：

```python
st.sweep(_root())
args.func(args)
promote_queued(_root())
```

痛点不在行数，在**能力获取是隐式的**：

| 能力 | 改造前分布 | 问题 |
|---|---|---|
| `st.lock(` | 21 处，散在 20 个命令体内 | 谁该加锁、锁内该干什么，读代码才知道 |
| `st.load(args.run_id, ...)` | 19 处 | 加载口径（verify 与否）逐处手写 |
| `st.sweep(` / `promote_queued(` | 只在 `main` | 无法按命令区分谁需要清扫/调度 |
| `_check_timeouts` | 仅 3 个命令命中（advance / claim / report） | 其余 16 个加载状态的命令漏装超时 |

`find_run()` 在 state.py L353 有定义，cli.py 里 0 次调用——能力存在但没人用，说明入口缺一层"声明→落实"的结构。

## 决策

### 1. 新增 `engine/coding/command.py`：Ctx + needs 表 + 统一出口
- `Ctx`：`root` / `args` / `command` + `lock()`（直通 `state.lock`）+ `state(run_id=None, verify=True)`（直通 `state.load`，缺省取 `args.run_id`）
- `COMMANDS: dict[str, tuple[str, ...]]`：命令名 → needs 声明
- `dispatch(args)`：`sweep` → `args.func(args, ctx)` → `promote`，异常转统一错误出口（`fleet: <msg>`，rc=1，与 `_err` 同格式）
- `assert_parity(parser)`：`build_parser()` 末尾调用，parser 注册的命令与 needs 表必须双向一致，多一个少一个都抛 `RuntimeError`
- 业务逻辑不进本层：`build_parser` 与 31 个 `cmd_*` 薄壳仍留在 cli.py，`from .cli import main` 与 `engine/tests` 的 import 面不动

### 2. needs 词表只留四个
`sweep`（进出口清扫）、`run`（需加载 state）、`lock`（需独占锁）、`promote`（出口惰性调度）。够表达现状，且每个词都对应一个可验收的行为，不做"能力大杂烩"。

### 3. 出口动作由 cli 注册，不改依赖方向
`promote_queued` 依赖 `advance()`，只能留在 cli 侧。command.py 定义 `EXITS` 表 + `register_exit(name, fn)`，cli 模块加载时注册 `promote`；`sweep` 直接用 `state.sweep`，不需回调。这样 command → cli 零反向导入，`dispatch` 在 cli 之外可单测。

命名注意：本条不叫 `register_hook`/`HOOKS`。`scripts/tests/test_gate_no_hooks.py` 有结构断言——`engine/coding/{cli,worktree,scheduler}.py` 里出现 `PreToolUse`/`PostToolUse`/`SubagentStart`/`SubagentStop`/`hook(` 任一子串即红（门禁不许押在会被宿主剥掉的钩子上）。`register_hook(` 含 `hook(` 子串，会误触；改 `register_exit(` 既避开字面，也更准确表达"出口动作"。

### 4. 命令签名统一为 `(args, ctx=None)`，向后兼容直调
`scripts/tests/test_gate_no_hooks.py` 等宿主测试直接 `cli.cmd_gate(Namespace(...))` 单参调用。签名加 `ctx` 但给默认 `None`，函数首行 `ctx = ctx or command.ctx_for(args, _root())`——生产路径走 dispatch 注入，测试路径自动兜底，两条路行为一致，不改任何既有测试。

### 5. 两段式，第一段零行为变化
- **第一段（本次已落地）**：纯结构重构。needs 表记"现状真实能力"，进出口仍是 sweep→func→promote，命令体内锁与加载位置一行不动，仅把 `st.lock(root)`/`st.load(...)` 换成 `ctx.lock()`/`ctx.state()`（两者是直通封装）。验收口径：改造前后同一批测试全绿、CLI 输出与退出码不变。
- **第二段（待做）**：lock 从命令体上提到出口（`needs` 含 `lock` 时由 dispatch 持锁）、16 个漏装命令补 `_check_timeouts`、`--run` 改 `required=True`（Q6-B，不加 `find_run` 兜底）、只读命令的 `promote` 收窄。这些都会改变可观测行为，单独提交、单独验收。

### 6. 第一段的 needs 表照抄现状，不顺手收窄
只读命令（`status`/`next`/`doctor`/`gc` 一族）改造前也会在 `main` 末尾触发 `promote_queued`，即"只读命令会推 run"。这是既有副作用，属行为变更，留给第二段；本段若顺手砍掉，就无法用"零行为变化"验收结构重构。

## 备选与否决

| 备选 | 否决理由 |
|---|---|
| A. 只加 `Ctx`，needs 仍靠命令体自觉 | 缺结构约束，新增命令照样漏；`assert_parity` 才是防回流的关键 |
| B. 把 31 个命令拆成独立模块（每命令一文件） | 31 个文件换 1600 行，跳转成本转嫁到读代码的人；且 cli.py 的薄壳与 parser 强耦合，拆了 parser 还得回来 |
| C. 用装饰器 `@command(needs=...)` 注册（改造前评审另一路） | 装饰器把声明藏在函数上方，`build_parser` 与声明仍是两处；表驱动能在 build 期一次性校验双向一致，装饰器做不到 |
| D. 直接上 `lock` 出口化 + 超时补装（一步到位） | 与结构重构混在一个提交里，行为变化一旦有问题无法判断是锁位置还是加载顺序引起，故两段式 |

## 后果

- 新增命令必须在 `COMMANDS` 里声明 needs，否则 `build_parser()` 直接抛错——漏声明从"运行期静默"变"启动期硬失败"
- cli.py 里 `st.lock(`/`st.load(` 计数归零（21 → 0、19 → 0），能力获取全部经 `ctx`，第二段上提只需改 `ctx.lock()` 一处调用点
- `command.py` 与 cli.py 无循环依赖，可单独 import 测试

## 验收读数（第一段）

| 项 | 改造前 | 改造后 |
|---|---|---|
| engine + scripts 测试 | 440 passed / 2 skipped | 521 passed / 2 skipped / 2 failed（`test_kernel_ship_fixes` 两项本机 `rev-parse origin/main` 环境红，ADR-0044 已记录与本改动无关） |
| board 测试 | 120 passed | 120 passed |
| plugin-check | 7 插件 / 35 技能 / 0 红 | 0 红（engine 摘要按内容重算） |
| doctor --json | 40 ok / 2 skip / 0 红 | 40 ok / 2 skip / 0 红 |
| CLI 冒烟 | — | `status`/`doctor`/`next`/`--help` 输出与 rc=0 不变，31 命令注册齐全 |
| `st.lock(` / `st.load(` 残留 | 21 / 19 | 0 / 0 |
