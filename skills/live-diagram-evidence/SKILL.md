---
name: live-diagram-evidence
status: active
approved_by: human:kaikaikid
approved: 2026-12-16
sources: []
description: >
  画涉及真实代码结构的图之前，先在证据层落地：冻结 revision、记相对路径与符号行区间、算行区间 sha256（Python、TS/JS、Java、Go、Rust），再把证据映射到 diagram-design 的 54 种图型契约（derived／partial／external 三档，逐型声明所需 data-* 与缺失输入），并按 data-trace 契约把图上每个断言挂回真实源行；写盘前跑漂移校验，按 valid／moved／changed／missing 四态标注，可用 --fail-on 直接把 stale 挂进流水线。
  不做：不做渲染、风格与几何校验（那些是 diagram-design 的活）；不做纯概念示意图与装饰图；不改目标仓库配置。
  触发：按真实代码画图、图上每个框要能指回源码、架构图要可追溯、代码改了图怎么保鲜、证据驱动的图表、requirement traceability、54 种图型映射、外部输入模板、图漂移卡 CI。
version: 1.2.0
updated: 2026-12-16
allowed-tools: Bash, Read, Write
compatibility: Host-agnostic; needs diagram-design for rendering
license: MIT
metadata:
  alias: 活证据图表
dependencies:
  - name: diagram-design
    note: "54 种图型契约、渲染与几何校验"
---

# 活证据图表（live diagram evidence）

图为断言服务：图上每一句"谁依赖谁""谁在第几行"都是对代码事实的声明，必须可回溯到具体源行，并能被重新校验。

Python 3.8+，**零第三方依赖**，不联网、不执行被分析项目的任何代码，只读文件与 `git` 元信息。

本技能只负责**证据层**。渲染、风格、几何校验交给 diagram-design——它提供 54 种图型契约与校验器族，但自身没有任何采集能力（AST、call graph、`git rev-parse` 在其 85 个 references/scripts 文件中 0 命中）。两者不重叠，也不要互相替代。

## 何时使用

- 用户要求"按仓库真实代码"画架构图、模块依赖图、调用链图、需求可追溯表。
- 用户抱怨图与代码脱节、框里的文件名或行号对不上。
- 需要交付"图 + 可复核证据"的组合物，而不只是一张好看的 SVG。

**不适用**：纯概念示意图、流程说明图、与仓库无关的装饰图——直接用 diagram-design，不必采集。

## 目录结构

```
live-diagram-evidence/
├── SKILL.md
├── LICENSE
├── CHANGELOG.md
├── scripts/
│   ├── live_evidence.py       采集 / 漂移校验 / 回溯表，三子命令合一
│   ├── diagram_map.py         证据 → 54 种图型 data-* 映射，三档支持度
│   ├── trace_to_svg.py        把 evidence.json 编译成 diagram-design 合规页
│   └── probe_scenarios.py     四场景自测，跑完自动复原源文件
├── references/
│   ├── evidence-schema.md     字段表、多语言 adapter、四态判据、实测数据
│   ├── diagram-matrix.md      54 图型能力矩阵（与 diagram_map.py 同源生成）
│   ├── integration.md         data-trace 契约、页面骨架、几何红线
│   └── external-inputs.md     32 型模板键位、命中与未命中边界
├── tests/fixtures/
│   └── evidence.sample.json   实测基线（82 节点 / 58 关系），自测夹具，不随装
└── examples/
    ├── drift.sample.json / trace.sample.md / traceability.sample.html   漂移、回溯表、成品页样例
    ├── diagram.sample.*.json  derived 与 partial 两档样例（后者为双证据做差）
    ├── external-inputs/       32 个 external 型的输入模板（<图型名>.json，自描述）
    └── ci/                    github-actions.yml / gitlab-ci.yml 证据保鲜门禁
```

## 三条命令

```bash
# 1) 采集事实层：冻结 revision、解析 import、抽符号行区间、算行区间 sha256
python scripts/live_evidence.py capture <repo> --out evidence.json

# 2) 漂移校验：对当前工作树逐个比对行区间摘要，输出四态
#    --fail-on none（默认，永远 0）/ stale（非 fresh 退出 3）/ missing（有缺失退出 4）
python scripts/live_evidence.py check <repo> --evidence evidence.json --out drift.json --fail-on stale

# 3) 导出回溯表（Markdown，含 Source / Requirement / Satisfied by / Verified by / Digest）
python scripts/live_evidence.py trace --evidence evidence.json --out trace.md --top 6

# 4) 可选：编译成可直接过 diagram-design 校验器的追溯页
python scripts/trace_to_svg.py --evidence evidence.json --out traceability.html --top 5 \
       --verifier <diagram-design>/scripts/verify-requirement-traceability.py

# 5) 映射到 diagram-design 全部 54 种图型（每型一个 <type>.json + _matrix.json）
python scripts/diagram_map.py --evidence evidence.json --out out/types --diagram all --repo .
python scripts/diagram_map.py --matrix            # 只看能力矩阵，不产出文件
#    瀑布图要两份证据做差，必须给 --baseline
python scripts/diagram_map.py --evidence new.json --baseline old.json --out out/types --diagram waterfall
#    external 型：给它外部输入模板目录（按 <图型名>.json 匹配），命中即出图
python scripts/diagram_map.py --evidence evidence.json --out out/types --diagram state,gantt,db-schema \
       --inputs examples/external-inputs
#    自检 32 份模板是否齐全、sample 是否覆盖该型契约属性（ok=false 时退出码 1）
python scripts/diagram_map.py --check-inputs
python scripts/diagram_map.py --check-inputs path/to/my-templates   # 也可自检自有目录
```

自测（会短暂改动源文件并在每步复原，跑完校验工作树脏行数应为 0）：

```bash
python scripts/probe_scenarios.py --repo <repo>
```

## 四条硬规则

1. **先采集后画图**。涉及代码结构的图，画之前必须先 `capture` 产出 `evidence.json`。图上出现的文件名、模块名、符号名、行号，只能来自该文件；凭记忆或从别处抄来的名字一律不许上图。
2. **写盘前必须 check**。四态分别处置：`valid` 正常标注；`moved` 只更新行号、断言不变；`changed` 在图上加可见警示（内容已变，结论待复核）；`missing` 写 `No verification`，**禁止**保留原断言。
3. **摘要比行号可靠**。行号随增删漂移，行区间 sha256 不会。判断证据是否失效看摘要；代码整体挪位置不算失效。
4. **回溯表最多 6 行**。requirement-traceability 型硬上限 6 行；节点超 30 个先按目录聚簇（`clusters` 已聚好）再下钻，不要把全部节点塞一张图。

补充：默认**冻结 revision 出图**。图是"某一时刻的事实声明"，不是实时镜像；代码变动由 `check` 的漂移结果表达。要更新就重新采集，不要在图里追着改行号。

## 接进 diagram-design

断言属性落点：`data-trace-row` / `data-trace-source` / `data-trace-kind` / `data-trace-id` / `data-trace-rel` / `data-trace-from` / `data-trace-to` / `data-trace-missing`。

- 节点写成 `REQ-*` 行，源行写成 `SRC-*` 单元，`satisfied by` 写设计实现，`verified by` 写校验方式
- 一键成品：`trace_to_svg.py` 产出的 HTML 可直接过 `verify-requirement-traceability.py`（实测 `OK`、退出码 0）

几何红线（来自 diagram-design 校验器，不可违抗）：`viewBox="0 0 1200 H"` 且 368 ≤ H ≤ 1248；字号 8–32；`stroke-width` ≤ 4；不透明度 ≥ 0.4；字体仅 `geist,sans-serif` 与 `geist mono,monospace`；标签 start 锚点且落在自身单元格内；页面骨架与 `<style>` 必须与校验器模板逐字一致。

细节见 `references/evidence-schema.md`（字段与四态）、`references/integration.md`（页面骨架、列位置、四条实测坑）。

## 54 图型映射

`diagram_map.py` 把 evidence 折算成 diagram-design 各型需要的 `data-*` 数据块，**按证据能力分三档，不许越档硬造**：

| 档位 | 含义 | 处置 |
|---|---|---|
| `derived` | 证据足够，脚本已产出完整 data 块 | 直接进渲染 |
| `partial` | 主体结构可派生，缺的是证据之外的输入 | 先看 `missing_inputs` 补齐，再渲染 |
| `external` | 核心输入根本不在代码里（人员、工期、业务事件、协议字段） | 不凭空造图：**没给外部输入就写缺口，给了就用它出图** |

硬规则：`external` 型若要出图，必须由用户补齐 `missing_inputs`；拿 import 图硬套流程图、拿目录结构硬套甘特图，属于伪造断言，违反本技能第一条硬规则。`examples/external-inputs/` 已备好 32 份模板，补数据即可出图，见下节。

`partial` 型的补齐路径各不相同，举两个典型：`waterfall` 传 `--baseline old.json` 即出真数据（实测 rust +13 / java +8 / go 0 行，LOC 60→81）；`tree` 只在图结构本身是树（无多父、无环）时出数据，否则按 `not-a-tree` 阻塞——这是正确行为，不是 bug。

### external 型怎么出图（1.2.0 起）

32 个 external 型各有一份自描述模板 `examples/external-inputs/<图型名>.json`（`schema_version=external-input-1`，含 `needs` / `fields` / `sample`）。流程：复制到自己的工作目录（**别改技能内模板**，升级会被覆盖）→ 把 `sample` 换成本项目真实数据 → `diagram_map.py ... --diagram <type> --inputs <目录>`；`unknowns` 为空才算数据齐全。模板键位表与命中/未命中的行为边界见 [`references/external-inputs.md`](references/external-inputs.md)。

## CI 门禁

图与代码的对齐不该靠人记。两步挂进流水线：

1. `capture` 产出本次 evidence；
2. `check --fail-on stale` —— 任一断言不再是 `valid` 就让构建失败，交 PR 作者处理（`moved` 更新行号，`changed` 复核结论，`missing` 改 `No verification`）。

模板见 `examples/ci/github-actions.yml` 与 `examples/ci/gitlab-ci.yml`，纯 stdlib、无需装依赖，`fetch-depth: 0` / `GIT_DEPTH: "0"` 是必须的（拿不到完整历史就没有 rev）。技能只提供模板，**不替用户改目标仓库的流水线配置**。

## 失败处理

- `capture` 出现 `parse_errors` > 0：解析失败文件不许上图，列入未知项。
- `check` 返回 `stale`：先看 `moved`（只改行号），再看 `changed`（结论可能已变，加警示），最后 `missing`（写 `No verification`，不许编）。
- 仓库不是 git 仓库：`revision` 为 `local`，证据只在采集时刻有效，交付必须写明。
- 外部依赖（stdlib / 第三方包）不计入 `unknowns`，进 `external_dependencies`；未知项只留仓库内真实断链。

## 已知边界

| 项 | 现状 |
|---|---|
| 语言覆盖 | Python `py-ast-v1`、TS/JS `ts-source-only-v1`、Java `java-cst-lite-v1`、Go `go-cst-lite-v1`、Rust `rust-cst-lite-v1`；解析到符号级（class / interface / function / impl / method），不做类型推导、不做调用图 |
| 图型覆盖 | 54/54 已逐型声明：`derived` 10、`partial` 12、`external` 32。32 个 external 型均配外部输入模板（`examples/external-inputs/`），传 `--inputs` 即按模板出图，不传仍只声明缺口，详见 `references/diagram-matrix.md` |
| 外部输入 | 模板为纯 JSON（`schema_version=external-input-1`），只含通用业务示例，无任何机器/仓库私有路径；解析与校验全走标准库，不引入 YAML 或第三方依赖 |
| 非 git 仓库 | `rev` 记 `local`，无冻结身份 |
| CI | `check --fail-on stale/missing` 可直接卡流水线；`examples/ci/` 提供 GitHub Actions 与 GitLab CI 模板，技能不改目标仓库配置 |
| 提交图 | 按单轨时间轴输出，不做拓扑分道（`data-lane` 恒为 0） |
