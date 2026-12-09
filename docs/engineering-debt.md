---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_3718bce4f38411f1829952540072b1e8
    ReservedCode1: XqH4ADp/Cs6j8qY9o5+Tw8vI/3plmQ1k3dXOreu5aBm6eb1rAgE4ONYy8TpNI4BlcoeaRLDgR8QwSMDZ6RZJXNfImALX3KDv95A32hJc0aabOV5B9FOwpx9qlrcNwS0LDVyBFWEP20GfN4ZRMjoY1PGejOB5jZF1h2j7Ruxa9IAwyITdXbT8QOyNmTo=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_3718bce4f38411f1829952540072b1e8
    ReservedCode2: XqH4ADp/Cs6j8qY9o5+Tw8vI/3plmQ1k3dXOreu5aBm6eb1rAgE4ONYy8TpNI4BlcoeaRLDgR8QwSMDZ6RZJXNfImALX3KDv95A32hJc0aabOV5B9FOwpx9qlrcNwS0LDVyBFWEP20GfN4ZRMjoY1PGejOB5jZF1h2j7Ruxa9IAwyITdXbT8QOyNmTo=
---

# 工程债务登记

> 字段与规则出处：`docs/engineering-standard.md` §10。
> 数据来源：`python scripts/code-quality-audit.py`（每次整改后重跑，数值以脚本输出为准）。
> 首次登记：2026-12-09，基线为 v1 规范生效时的实测快照。

## 总表

| id | 规则 | 范围 | 数量 | 到期日 | 处置 |
|---|---|---|---|---|---|
| D-01 | §4.1 测试可独立收集 | 仓根 `pytest --collect-only` 存在收集错误（`engine/tests` 未按包布局组织、`engine/memory` 相对导入失败） | 2 类 | 2026-12-23 | 补 `pyproject.toml` + 包布局，消除注入式可导入。**状态：已关闭（2026-12-09，8ba7f61）**——`testpaths`+`pythonpath` 定入口，仓根 collect 15 errors → 0 error、694 例全收集；存档目录不再被收 |
| D-02 | §4.6 门禁诚实 | 门禁测试 runner 声明覆盖的目录与实际跑的目录不一致 | 1 处 | 2026-12-23 | 改 runner 参数或改注释，二者取一。**状态：已关闭（2026-12-09，8ba7f61）**——改为按 `KAI_MODE_PYTHON`→`sys.executable`→PATH→Windows 安装位挑带 pytest 的解释器，实测真跑 694 例、324s，绿项提示披露解释器名 |
| D-03 | §3.2 静默吞异常 | `except Exception: pass` | 30 处 / 27 文件 | 2026-12-23 | 逐处改为记日志/上抛/降级并回传原因 |
| D-04 | §1 BOM | 文件带 UTF-8 BOM | 3 个 | 2026-12-23 | 去 BOM 后重跑门禁。**状态：已关闭（2026-12-09，8ba7f61）**——三处已去 BOM，门禁复跑无 BOM 命中 |
| D-05 | §2.1 路径注入 | `sys.path.insert/append` | 56 文件 | 2027-01-09 | 下降 ≥50%，其余转包布局 |
| D-06 | §5 静态检查 | 无 ruff / mypy / 格式配置，CI 无 lint 步骤 | 0 配置 | 2027-01-09 | 建 `pyproject.toml`，`F/E9/B` 先全量接入。**状态：已关闭（2026-12-09，8ba7f61）**——配置已落且 CI 有 lint 步骤；阻断项收在 E9/F821/F541（现 0 命中），F405 星号导入 573 处属存量风格，转 D-15 单列 |
| D-07 | §6 依赖治理 | 无 `pyproject.toml`；CI 裸 `pip install pytest jsonschema` 无版本约束 | 2 处 | 2027-01-09 | 单一依赖家 + 版本上下界 |
| D-08 | §1 文件行数 | 单文件 > 800 行 | 11 个 | 2027-03-09 | 降到 ≤ 6，其余按模块拆分 |
| D-09 | §1 函数行数 | 单函数 > 100 行 | 34 处 / 26 文件 | 2027-03-09 | 优先拆 `scripts/build_kai_mode_map.py`、`scripts/doctorlib/checks_contracts.py` |
| D-10 | §1 嵌套深度 | 嵌套 > 4 层 | 40 处 / 28 文件 | 2027-03-09 | 早返回 + 提函数 |
| D-11 | §3.4 日志层 | `print` 522 处；含 `logging` 的文件 0 个 | 全仓 | 2027-03-09 | 库/引擎代码接 `logging`，CLI 输出保留 `print` |
| D-12 | AGENTS.md 路径红线 | 代码内含盘符绝对路径 | 10 处 / 10 文件 | 2027-01-09 | 改仓库根相对或环境变量解析 |
| D-13 | §8.4 分支寿命 | 残留 `wip/*` 分支 | 3 个 | 2027-01-09 | 转 issue 后删除。**状态：已关闭（2026-12-09，d69288a）**——本地 `wip/*` 已清零，仅剩 main；远端孤悬分支已打 `archive/claude-infallible-885e0d` 保底 |
| D-14 | §8.6 工作区滞留 | 未提交改动长期挂起 | 1 批 | 2027-01-09 | 转 handoff 或分批提交。**状态：已关闭（2026-12-09，2519958/8ba7f61/d69288a）**——滞留批分三次入仓，工作区与工作树均干净 |
| D-15 | §5 静态检查存量 | `from x import *` 致 F405 未定义名告警 | 573 处 | 2027-03-09 | 逐文件改显式导入；阻断项已排除该规则，不设倒计时压力 |
| D-16 | §技能面 判据复述 | 「验收／拍板／门禁」类判据在 11 个技能里各写一遍。红线四类已收敛（2026-12-09）：正本归 `core/skills/principles/SKILL.md`①-④，`gold`(2)／`staff`／`set-kai-mode`／`upgrade-kai-mode` 共 5 处改为编号指针；措辞漂移（「不可逆」vs「不可回滚或改写历史 git」）已消除 | 残留 7 技能 | 2027-03-09 | 按 `gold` 既有指针范式逐处收敛：技能内只留本技能特有判据 ＋ 指回 principles，不复述通用措辞 |
| D-17 | §技能面 权限面 | `allowed-tools` 用裸 `Bash`（等同不限子命令），与「必须备份／不静默覆盖」铁律冲突。`Bash(*)` 2 处已收窄为 `Bash(python:*) Bash(git:*)`（2026-12-09：`set-kai-mode`／`upgrade-kai-mode`） | 裸 `Bash` 8 处：`elite-team-intake`／`gold`／`harness-audit`／`how`／`kai-mode-sync`／`astryx-ui`／`prototype-demo`／`set-kai-mode/templates/verification-skill` | 2027-01-09 | 逐技能按实际命令面收窄到显式子命令；确需全量的补齐「备份先行」前置动作 |
| D-18 | §技能面 数据字典内嵌 | 字段／参数／模板直接写在 SKILL.md 正文，无 references 外置 | `board` 12102 字符零 references、`fleet` 并发参数、`intake` 模板内联 | 2027-03-09 | 外置到技能内 references 子目录（字段表、并发参数表、模板各一件），正文只留判据与指针 |
| D-19 | §技能面 薄件与机制复述 | 薄技能只有标题无判据；同一机制两处各写一遍 | `studio` 5 件（`producer` 831／`director` 792／`lead-artist` 792／`lead-writer` 759／`marketing` 746 字符）；`set-kai-mode`＋`upgrade-kai-mode` 机制复述合计 13.2k；`runbook` 1902 字符、0 强制词、0 references | 2027-03-09 | 薄件补可判判据或并入邻近件；机制留一处、另一处留指针 |
| D-20 | §流程 口头欠账 | 复核（2026-12-09）：原登记 3 项中 2 项已失效——`scripts/trails.py`（20,286 B，自测 27/27）与 `docs/design/2026-12-09-trails-routing-ledger.md`（10,517 B）均已在仓，"原型未取件""方案未入仓"不成立。真实缺口更细：`scripts/trails.py` 全仓无调用方（py/ps1 对 trails 的引用仅其自身）、doctorlib 下 checks_trails 检查模块尚未创建（2026-12-09 补已落：`scripts/doctorlib/checks_trails.py`，doctor 52 项；同日补 CLI 薄壳与 apply 守卫第 4 项——默认只报不拦，`-EnforceTrailGate` 才拦；第 4/5 层与 4 周基线观察仍在票 2026-12-09-01 内）、`scripts/pre-apply-check.ps1` 原无 trails/gate 命中（2026-12-09 补已接第 4 项）、`trails.log` 两个落点均不存在；B3-2、B3-3 在仓内 grep 零命中属实 | 2 项失效 / 3 项属实 | 2027-01-09 | 处置（2026-12-09）：B2 → 立票 `2026-12-09-01`（票号指代，不写死槽位路径：票随认领/关闭在 open→claimed→done 间流转，写死一处必断一处；本条曾被正文指针门判红即此故）（TIMEBOX 4 周基线观察，挂 I1/I4 证据前置，无降幅即删文件回滚；I1/I4 定义与基线读数见 `docs/adr/0055-trails-routing-ledger.md`，观察起点 2026-12-09，核账 2027-01-06）；B3-2 → 立票 `2026-12-09-02-task.md`（短票，TIMEBOX 2 周出提案）；B3-3 → 本表注销，理由：平铺 40 个 `.py` 不构成实际问题，强行分层只换来断链，收益不足。状态：已关闭（2026-12-09，commit 9fdaadf，同日补正 234bc7d） |

## 分组明细（按文件，取高频）

- D-03 静默吞异常：`engine/memory/hindsight/memory_console.py`（3）、`engine/memory/hindsight/llama_embed_proxy.py`（2），其余 25 个文件各 1 处。
- D-09 函数超长：`scripts/doctorlib/checks_contracts.py`（4）、`scripts/build_kai_mode_map.py`（`collect` 287 行、`render` 408 行）、`scripts/dream.py`、`scripts/output-contract.py`、`core/skills/set-kai-mode/scripts/magpie-sync.py`、`engine/coding/cli.py` 各 2 处。
- D-10 嵌套超深：`scripts/output-contract.py`（3）、`scripts/doctorlib/{checks_contracts,checks_paths,checks_roles}.py` 各 3 处。
- D-12 盘符路径：`.coding/dispatch.py`、`.coding/gen-rules.py`、`scripts/downstream-sync.py`、`scripts/render-openbot.py`、`engine/memory/memory_paths.py`、`engine/memory/hindsight/{eg2_embedding_server,memory_console}.py`、`scripts/doctorlib/checks_paths.py`、`scripts/tests/{test_hostguard,test_roles}.py`。

## 已达成（无需整改，留档）

| 项 | 实测 |
|---|---|
| 裸 `except:` | 0 |
| `eval/exec/os.system` | 0 |
| TODO/FIXME/HACK 标记 | 0 |
| 语法错误文件 | 0 |
| 产品 : 测试行数比 | 2.61 : 1（阈值 3:1） |
| 仓根 `pytest --collect-only` 收集错误 | 0（694 例全收） |
| ruff 阻断项 E9/F821/F541 | 0 |
| 本地 `wip/*` 分支 | 0 |

## 延期与关闭

- 延期须在本文件补「延期理由 + 新到期日」，同一债务最多延期两次。
- 关闭后不删行，在结尾追加 `状态：已关闭（YYYY-MM-DD，commit）`，供下次复评核对。
*（内容由AI生成，仅供参考）*
