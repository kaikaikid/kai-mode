---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_364c4eb3f38411f1829952540072b1e8
    ReservedCode1: x2KIXH+rkpZSy7b47z8NA/mgTdxEW1oi/71ealtdddNxwu7610O7XeKzk1sLuVmSVipU/EUlYwkTdknWD52IgUjouJXQADCg1fhWQ8KqL31zQWffZXLqKeCrD19tq5ZpSaqh5Tw7qd5J+xUbOlNSLbSdDrwtaR+Yh2C4vBI7tKyQALLbQLvA/POfufM=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_364c4eb3f38411f1829952540072b1e8
    ReservedCode2: x2KIXH+rkpZSy7b47z8NA/mgTdxEW1oi/71ealtdddNxwu7610O7XeKzk1sLuVmSVipU/EUlYwkTdknWD52IgUjouJXQADCg1fhWQ8KqL31zQWffZXLqKeCrD19tq5ZpSaqh5Tw7qd5J+xUbOlNSLbSdDrwtaR+Yh2C4vBI7tKyQALLbQLvA/POfufM=
---

# 工程规范（代码与质量面）

> 本文件是**代码形状、可观测性、测试工程、静态检查、依赖、门禁治理、提交纪律**这七类规则的唯一家。
> 与本文件无关的约束不在这里重复，只给指针（见 §12）。新规则若已有家，写进那个家，不写这里。
>
> - 版本：v1（2026-12-09）
> - 强制力分级：**MUST** = 可机械判定，违反即门禁红；**SHOULD** = 评审判定，累积偏差进季度复评；**MAY** = 可选做法
> - 基线数据与实测口径：`scripts/code-quality-audit.py`（只读体检，输出违规清单）
> - 存量豁免原则见 §10：本节所有阈值对**已存在的**违规只登记、不追溯，新代码自本文件生效起适用

## 0. 适用范围

| 范围 | 是否适用 |
|---|---|
| `scripts/`、`engine/`、`board/`、`core/`、`dna/` 下 Python 代码 | 全部适用 |
| 技能内置脚本（`*/skills/*/scripts/`） | §1–§5、§8 适用；包布局（§2）按技能自包含豁免 |
| 文档、清单、模板 | 仅 §8 提交纪律适用 |
| 宿主运行时机制（重试、超时、预算） | 不在这里定，属宿主 |

## 1. 代码形状（MUST）

| 项 | 阈值 | 判定 |
|---|---|---|
| 单文件行数 | ≤ 800 | 超限须在文件头 `# debt:shape <原因>` 登记，并进 §10 债务表 |
| 单函数行数 | ≤ 100 | 同上 |
| 嵌套深度（含 if/for/try） | ≤ 4 | 超出改早返回或提函数 |
| 位置参数个数 | ≤ 6 | 超出改关键字或数据类 |
| 模块顶层副作用 | 0（读环境、建目录、跑子进程都属于副作用） | 仅 `if __name__ == "__main__":` 内允许 |
| 魔法数字 | 0（除 0/1/-1、协议常量） | 起名常量 |

现状背景（`scripts/code-quality-audit.py` 实测，195 个 Python 文件）：文件超 800 行 11 个、函数超 100 行 34 个、嵌套超 4 层 40 处；均按 §10 存量处理，新代码不得新增。

## 2. 导入与包布局（MUST）

1. **禁止新增 `sys.path` 注入**（`sys.path.insert/append`）。存量 56 个文件登记为债务，改包布局后逐个消除；技能脚本按 §0 豁免但不得新增。
2. **新增可复用模块**必须落在包布局内（有 `__init__.py` 的目录），用相对/绝对包导入，不靠脚本所在目录隐式可导入。
3. **跨区依赖单向**：允许 `scripts → engine`；禁止 `engine/board/core → scripts`，反向依赖先改模块归属再写代码。
4. 测试文件允许注入路径以便独立运行的前提是：仓库根存在 `pyproject.toml` 且 `pytest` 裸跑零收集错误（§4.1）；在此之前不得用注入掩盖可导入性问题。

## 3. 可观测性（MUST）

| 项 | 规则 |
|---|---|
| 裸 `except:` | 0 容忍 |
| `except Exception: pass` | 0 容忍。必须三选一：记日志并继续、转译后上抛、降级返回并回传原因 |
| 宽异常捕获 | 允许 `except Exception` 但**分支内必须有日志或计数**，不得只吞 |
| 日志层 | 库/引擎代码用 `logging`（模块级 `logger = logging.getLogger(__name__)`）；CLI 面向用户的输出保留 `print` |
| 退出码语义 | `0` 成功 / `1` 判定失败（红）/ `2` 用法错误 / `3` 前置条件不满足（跳过）；不得用 `0` 表示跳过 |
| 静默失败 | 禁止。失败要么红、要么写日志、要么计入统计输出 |

现状背景（实测）：裸 `except` 已为 0；`except Exception` 中 pass-only 30 处；`print` 522 处、195 个 Python 文件里含 `logging` 的为 0 个。

## 4. 测试工程（MUST）

| 编号 | 规则 | 判定方式 |
|---|---|---|
| 4.1 | 仓库根 `pytest --collect-only` 零收集错误 | 机械：CI 一步 |
| 4.2 | 断言不锁文案全串：只允许断言状态码/结构/语义关键词 | 评审 |
| 4.3 | 新增模块必须有对应测试；修改行为必须有测试变更同批提交 | 机械：提交比对 |
| 4.4 | 产品代码 : 测试代码 ≤ 3 : 1 | 机械：行数比 |
| 4.5 | 每段测试单次运行 ≤ 120 秒 | 机械：门禁计时 |
| 4.6 | 覆盖当前门禁的全部测试目录（含 `engine/tests`），注释声称的目录必须真跑 | 机械：runner 参数比对 |
| 4.7 | 测试必须跑在**自带 `pytest` 的解释器**下：按 `KAI_MODE_PYTHON` → `sys.executable` → PATH `python3`/`python` → 系统安装位（`%LOCALAPPDATA%\Programs\Python\Python3*`，高版本优先）取第一个能 `import pytest` 的；全不中才退回 `sys.executable` 并显式报缺 `pytest` | 机械：`scripts/doctorlib/checks_skills.py::_pick_python_with_pytest()` |

4.7 的解释器口径（本机实测，2026-12-09）：

| 事实 | 证据 |
|---|---|
| 宿主 runtime 解释器无 `pytest` | `...\MarvisAgent\<ver>\runtime\python311\python.exe`（3.11.8）→ `No module named pytest` |
| agent 侧装不上 | `pip install pytest` 走豆瓣源／清华源均 `ConnectTimeoutError`，无外网，不得指望现场装包 |
| 正本解释器 | `%LOCALAPPDATA%\Programs\Python\Python312\python.exe`（3.12.9，pytest 9.0.2）→ `python -m pytest` 可用 |

因此仓内一律**不得裸写 `python -m pytest`**：在 Marvis 会话里 `python` 会解析到宿主私有 runtime，
测试直接 ImportError。要么显式给 `KAI_MODE_PYTHON`，要么用上面 `_pick_python_with_pytest()` 的选取结果。
本条与 §6.4「禁止在代码里探测并静默降级到私有运行时」同源：私有 runtime 带版本号，宿主一升级即失效。


## 5. 静态检查（MUST）

| 层 | 工具 | 规则 | 放开顺序 |
|---|---|---|---|
| 格式与错误 | `ruff` | `F`（未定义名/未使用）、`E9`（语法）、`B`（bugbear） | 第一周即全量 |
| 导入排序 | `ruff` | `I` | 第二批 |
| 现代化 | `ruff` | `UP` | 第三批 |
| 复杂度过载 | `ruff` | `C901 --max-complexity 15` | 第三批 |
| 类型 | `mypy` | `--ignore-missing-imports`，仅新增/改动文件 | 渐进，不追溯存量 |

落地要求：规则配置住 `pyproject.toml`（唯一家），CI 与本地同一份；白名单只允许 `# noqa: <code>  # debt:lint <原因>` 形式，且进 §10 债务表。

## 6. 依赖治理（MUST）

1. **单一声明源**：新建 `pyproject.toml` 作为仓库依赖唯一家；`requirements.txt` 仅在需要独立运行环境时保留，且必须与 `pyproject.toml` 一致。
2. CI 安装必须**限定版本**（上下界），不得裸 `pip install <pkg>`。
3. 新增依赖须在提交信息里写明理由与替代方案；能用标准库则不引入。
4. 禁止在代码里探测并静默降级到私有运行时（解释器红线见 `AGENTS.md`）。

## 7. 门禁治理（MUST）

| 项 | 规则 |
|---|---|
| 新增检查准入 | 三条同时满足：① 能机械判定、② 失败信息给修法、③ 全量运行增量 ≤ 5 秒。否则先做旁路脚本 |
| 红项 SLA | 红项 ≤ 7 天必须清除或转 §10 债务；连续两周期未处理即视为门禁失效，需在下一次复评说明 |
| 单次时长 | 全量门禁（不含测试）≤ 180 秒；含测试分段执行，任一段 ≤ 120 秒 |
| 分段约定 | 保留 `--tests none|repo|skills|all` 分段能力，CI 默认全量 |
| 失败可读 | 红项输出必须包含：哪一项、什么值、阈值、修法命令 |
| 门禁诚实 | 检查项的注释/文档声称覆盖的范围，必须与代码实际跑的范围一致；不一致按红项处理 |

## 8. 提交与评审纪律

| 编号 | 规则 | 级别 |
|---|---|---|
| 8.1 | 提交信息用 Conventional Commits（`feat/fix/refactor/docs/chore/test`），前缀缺失率 ≤ 5% | MUST |
| 8.2 | 单提交变更文件 ≤ 30；超限必须拆分，或在不拆时正文说明为何不可分 | SHOULD |
| 8.3 | 生成物/锁文件（清单、注册表投影）不随功能提交混提，单独 `chore` 提交 | SHOULD |
| 8.4 | `wip/*` 分支寿命 ≤ 14 天；超期转 issue 并删除 | SHOULD |
| 8.5 | 高风险改动（门禁本身、钩子、同步链、解释器解析）需第二人复核或独立复核报告 | MUST |
| 8.6 | 工作区不得长期滞留未提交改动；跨会话未完成改动转 handoff 文档 | SHOULD |

## 9. 度量与复评（SHOULD）

八个维度固定，权重与判定口径住本文件，数据由 `scripts/code-quality-audit.py` 与 `scripts/doctor.py` 提供。

| 维度 | 权重 | 主要数据源 |
|---|---|---|
| 架构与分层 | 15% | 跨区导入边、函数长度分布 |
| 文档与知识沉淀 | 15% | ADR 数、门禁项、预算水位 |
| 测试与质量保障 | 20% | 收集错误数、通过率、prod:test |
| 自动化门禁与 CI | 20% | 项数、绿红比、全量耗时 |
| 代码健壮性 | 10% | 宽异常/pass-only、退出码语义 |
| 可维护性与可移植性 | 10% | 路径注入、BOM、日志层、重复块 |
| 环境执行契约 | 10% | 红线覆盖清单、文档示例一致性 |
| 变更纪律 | 10% | 前缀规范率、粒度、作者分布、分支寿命 |

复评周期：每季度一次；版本发布前必评一次。评分下降超过 0.3 必须在 CHANGELOG 记录原因。

## 10. 例外与债务登记（MUST）

1. 存量违规一律进 `docs/engineering-debt.md`（新建时按本节字段），**不得**用白名单永久豁免。
2. 债务条目字段：`id | 规则编号 | 位置 | 数量 | 到期日 | 处置方式（消除/重构/降级）`。
3. 到期日上限 90 天；延期须写理由与新的到期日，同一债务最多延期两次。
4. 债务总量作为 §9「可维护性」维度的扣分依据；总量上升即视为质量回退。

## 11. 落地批次

| 批次 | 内容 | 验收判据 |
|---|---|---|
| P0（两周内） | §4.1 测试可独立收集；§3 pass-only 清零；§7 门禁诚实（测试目录覆盖与注释一致） | `pytest --collect-only` 0 error；audit 输出 pass-only=0；门禁 runner 覆盖所有声明的测试目录 |
| P1（一个月内） | §2.1 包布局与路径注入收敛；§5 ruff 第一批接入 CI；§6 pyproject 建立 | audit 注入数下降 ≥ 50%；CI 含 lint 步骤；依赖唯一声明源 |
| P2（季度内） | §1 文件/函数债务下降；§3 日志层覆盖引擎与脚本；§9 首次季度复评 | 超长文件 ≤ 6、pass-only 归零且 logging 覆盖 ≥ 80% 的库代码；复评报告入 handoff 评审槽 |

## 12. 已有家（本文件不重复）

| 主题 | 只去这里 |
|---|---|
| 红线（花钱/外发/不可逆/私有运行时/删除未提交） | `AGENTS.md` |
| 文档写作体例、frontmatter、路径相对化 | `AGENTS.md` + `docs/skill-layout.md` |
| 输出契约（深度 D0–D3、载体与硬规则） | `roles/output-contract.md` |
| 方法与探索、评审流程 | 宿主中央库上游原版，索引见 `docs/method-pointers.md` |
| 分发与运行协议（槽位、失败重试、回执） | `engine/skills/fleet/SKILL.md` |
| 打包边界与安装面预算 | `docs/package-layout.md` + `manifests/package-layout.json` |
| Agent 全局数据根与项目边界 | `docs/agent-data-layout.md` |
| 解释器解析实现 | `AGENTS.md`（覆盖清单）+ `engine/bin/_host-python.{sh,cmd}` |
| 判据正本与退役词 | `docs/canon.json` |
*（内容由AI生成，仅供参考）*
