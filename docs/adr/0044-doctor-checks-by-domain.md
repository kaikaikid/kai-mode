---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_9ed06312ee2311f1a20652540072b1e8
    ReservedCode1: Uwk04aznJdnQGPcvNmPqH4EVLj9QD9tmHGf6uJ88+hS354l5oVUxABCBnVgHuyOm8YBgcXsc628b46tRnU7HVDttXuxwsOYzpMUqhVs83ur38f8tvbuHvAabTXFXDO7o+HEg8ZkC6ZEsUVS2iaa7LzrBnMmkIsnUhayBkqdbUuQUfU0gvh6ntlDctIk=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_9ed06312ee2311f1a20652540072b1e8
    ReservedCode2: Uwk04aznJdnQGPcvNmPqH4EVLj9QD9tmHGf6uJ88+hS354l5oVUxABCBnVgHuyOm8YBgcXsc628b46tRnU7HVDttXuxwsOYzpMUqhVs83ur38f8tvbuHvAabTXFXDO7o+HEg8ZkC6ZEsUVS2iaa7LzrBnMmkIsnUhayBkqdbUuQUfU0gvh6ntlDctIk=
---

# 0044 doctor 判据按域分文件：单文件拆成 doctorlib 包

## Status

**Accepted** —— 2026-12-02，由架构评审 B 候选（`D:\Temp\architecture-review-20261202-142853.html`，定性 Strong）切入。改后 `scripts/doctor.py` 只留编排，判据按 7 个域驻 `scripts/doctorlib/`。

## Context

`scripts/doctor.py` 是框架仓唯一的校验入口，改前 3110 行、76 个顶层函数、63 个顶层常量，42 项检查全住这一个 module。评审给的定性是 **Strong**，理由不是「文件太长」这种体感，而是三处可测的成本：

| 症状 | 改前的具体读数 |
|---|---|
| 定位成本 | 42 项检查的注册表在 3009–3052 行，判据实现散在 1–3008 行；改一项要在大文件里跳着找函数与它依赖的 helper |
| 公共件裸奔 | `registry()` 被 15 项共用、`_load_rolelib()` 被 5 项共用，其余 helper 基本一对一——依赖关系只存在于符号引用里，没有任何一处写下来 |
| 死代码沉底 | `_fenced_blocks`／`_fenced_lines`／`_norm_fence_line` 三个函数互相包装、无人调用，在大文件里长期没被发现 |

拆之前先做了依赖摸底，结论是**耦合低、可机械搬迁**：每个 `chk_*` 只依赖常量与至多一两个 helper，检查之间互不调用。唯一需要特殊对待的是 `HERE`／`OWN_ROOT`／`MAGPIE_SYNC` 三个路径常量——它们按「本文件所在目录」推算仓根，文件一挪就会指向 `scripts/doctorlib/`。

## Decision

### D1 结构：一个包，7 个域，一个注册表

```
scripts/doctor.py              编排与汇总（薄壳，75 行）
scripts/doctorlib/
├── common.py                  62 个常量 + 跨域公共件（registry／parse_frontmatter／
│                              canon_scan／load_magpie_sync／_load_rolelib／_safe_rel）
├── checks_registry.py         注册表与装机清单        9 项
├── checks_skills.py           技能面                  7 项
├── checks_paths.py            路径与引用              7 项
├── checks_payload.py          安装面与打包边界        5 项
├── checks_roles.py            角色层                  8 项
├── checks_contracts.py        共享契约与派生          5 项
├── checks_handoff.py          交接文档分类            1 项
└── __init__.py                注册表 CHECKS（42 行）+ run_checks
```

`common.py` 新增 `PKG_DIR`（包目录）与 `SCRIPTS_DIR = os.path.dirname(PKG_DIR)`，`HERE` 作为 `SCRIPTS_DIR` 的别名保留（原有引用不必逐个改名），`OWN_ROOT`／`MAGPIE_SYNC` 沿用原式推算——**语义不变**，仍指向 `scripts/` 与仓根，不因文件下沉而漂。

### D2 住家规则（加一项检查时的唯一动作）

1. 判据函数写进所属域的 `checks_<域>.py`，签名 `(root: str, ms)` 不变；
2. 在 `__init__.py` 的 `CHECKS` 里登记一行 `(id, 标题, 函数)`——顺序即 doctor 的输出顺序；
3. 跨域共用的东西才进 `common.py`，**不许**在域文件里再造第二份。

域文件统一 `from .common import *` 取常量，下划线开头的名字显式导入（`common.py` 的 `__all__` 不含私有名）。

### D3 薄壳约束：判据不许回流

`scripts/doctor.py` 只做三件事：解析参数、调 `run_checks`、按 `--json`／人读两种口径打印。顶层函数**只允许有 `main`**，注册表必须以 `from doctorlib import CHECKS` 取用而不许自抄一份。这条由测试守着（见 D5），不靠自觉。

### D4 搬迁的正确性口径：AST 级逐函数比对

机械搬迁最大的风险是「看起来一样，实际改了一行」。因此搬迁过程不靠人眼复核，而是写一次性比对脚本：解析改前快照与拆分后全部模块，**对每个顶层函数与常量做 `ast.dump` 逐字比对**。判定结果：

| 项 | 读数 |
|---|---|
| 顶层函数 | 76 → 72 搬迁（含 `run_checks` 进 `__init__.py`）＋ 3 个死代码删除 ＋ `main` 留在薄壳 |
| 函数体不一致 | 0 |
| 顶层常量 | 63（含 `CHECKS`）→ 62 进 `common.py`，`CHECKS` 进 `__init__.py` |
| 常量不一致 | 仅新增 `PKG_DIR`／`SCRIPTS_DIR` 两行，`HERE` 改为指向 `SCRIPTS_DIR` 的别名，取值与原 `HERE` 相同（按 D1 有意为之，语义等价） |

死代码 `_fenced_blocks`／`_fenced_lines`／`_norm_fence_line` 在搬迁中确认全仓零引用（含 `scripts/tests`），随拆分一并清除，未做保留性搬运。

### D5 护栏：结构由测试钉死，不靠记忆

新增 `scripts/tests/test_doctorlib.py`（16 项）：

- **注册表锁定**：42 个 id 与顺序写成常量、id 唯一、kebab-case、每项有标题；
- **签名契约**：每项都能吃 `(root, ms)` 两个位置参数（`run_checks` 的调用口径）；
- **无孤儿无重名**：域文件里定义的 `chk_*` 集合必须**恰好等于**注册表集合（写了没登记＝白写）；两个域不许定义同名 `chk_*`（后者会静默盖掉前者）；
- **薄壳不回流**：`doctor.py` 顶层函数只许有 `main`、不许出现 `CHECKS = (`；
- **域模块独立可导入**：每个 `checks_*.py` 与 `common` 都能单独 import，彼此不循环。

白盒测试的两处指针同步改指住家：`test_roles.py` 的 `_load_doctor()` 指向 `doctorlib.checks_roles`（`monkeypatch.setattr(doctor, "_landing_dirs", …)` 仍作用于判据所在模块的 globals，打桩语义不变），契约派生面另设 `_load_contracts()` 指向 `doctorlib.checks_contracts`；`test_role_registry.py` 由按文件路径加载 `doctor.py` 改为 `from doctorlib import checks_roles`。

## Consequences

- **加项成本从「在大文件里找位置」降为「写一个函数 + 登记一行」**，新同事不必先读完 3000 行。
- **依赖关系落成目录结构**：`common.py` 是公共面，谁被多处共用一眼可见；`registry()`／`_load_rolelib()` 的复用不再藏在符号引用里。
- **测试首次覆盖 doctor 的结构**（此前只覆盖行为）：漏登记、重名、回流、循环依赖都会先在这里红。
- **负面代价**：doctor 由 1 个文件变 9 个，任何对 `scripts/doctor.py` 的路径式引用（`spec_from_file_location` 直加载）都会失效——本仓只影响 2 个测试文件，已按 D5 改指；`scripts/` 已在 `manifests/package-layout.json` 的 `repo_only` 内，新增 `doctorlib/` 不需要改打包清单（`package-layout` 项改后仍绿）。
- **验收读数**（同日实跑）：`doctor` 42 项 / 绿 40 / 红 0 / 跳过 2 / rc=0，与拆分前逐项一致；`plugin-check --bump` 7 插件 / 35 技能 / 0 红；`scripts/tests` 437 passed / 2 skipped（拆分前基线 421，新增 16 项即本 ADR 的结构护栏）；`board/skills/board/tests` 113 passed；`engine/tests` 81 passed / 2 failed（失败为 `git rev-parse origin/main → rc=128` 的本机 git 缺陷，与本改动无关）。

## Alternatives rejected

| 备选 | 否掉的理由 |
|---|---|
| 保持单文件，只加分区注释 | 不降低定位成本；公共件与域内判据仍是同一命名空间；死代码照样沉底 |
| 一项检查一个文件（42 个） | 碎片化过度：同类判据共享上下文（如同一组常量、同一套解析）被切散，`common` 反而被撑大 |
| 拆成 7 个独立脚本，各自跑 | 失去单进程汇总（`--json` 一次输出 42 项、退出码合一），且公共常量要么复制 7 份、要么再抽一个 shared 模块——等于绕一圈回到本方案 |
| 只搬目录不改测试 | 2 个白盒测试会静默失效（`AttributeError: module 'doctor' has no attribute …`），等于拆掉护栏换整洁 |

## References

- 架构评审报告：`D:\Temp\architecture-review-20261202-142853.html`（B 候选）
- `scripts/doctorlib/`（本 ADR 落地物）、`scripts/doctor.py`（薄壳）
- `scripts/tests/test_doctorlib.py`（结构护栏）、`scripts/tests/test_doctor.py`（行为护栏，子进程跑 CLI）
- `manifests/package-layout.json`（`repo_only` 含 `scripts/`，故新增目录免登记）
*（内容由AI生成，仅供参考）*
