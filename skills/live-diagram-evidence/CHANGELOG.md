# Changelog

## 1.2.0 — 2026-12-16

补上 external 档的最后一环：32 型各有一份外部输入模板，`--inputs` 命中即出图，未命中仍如实报缺口。

**外部输入模板（examples/external-inputs/）**
- 新增 32 份 `<图型名>.json`，与 32 个 `support="external"` 型一一对应：architecture-delta、axonometric-plan、db-schema、deployment、dp-integration、dp-security-matrix、er、event-modeling、exploded、fishbone、flowchart、gantt、it-state、journey、kanban、loop、medallion、org-chart、packet-structure、procedure-chart、pyramid、requirement-traceability、sankey、sbgn、schedule-network、service-blueprint、state、story-map、swimlane、unit-grid、venn、wardley。
- 每份自描述：`schema_version=external-input-1`、`diagram` / `cn` / `support` / `needs`、`fields`（字段名 + 含义 + 类型 + 是否必填，共 140 条）、`sample`（可直接出图的最小示例）。字段覆盖该型核心外部输入：人员与汇报关系（org-chart）、工期与依赖（gantt / schedule-network）、业务事件流（event-modeling）、协议字段与位宽（packet-structure）、DDL 与建表（db-schema / er）、状态与迁移条件（state / it-state）、流量数值（sankey）、集合成员与交集（venn）等。
- 格式选 JSON 而非 YAML：`diagram_map.py` 用标准库 `json` 解析，不引入 PyYAML；示例数据全用通用业务场景（订单、审批、发布），模板内无任何机器路径、用户名、本机环境，模板引用一律相对技能根目录。

**diagram_map.py**
- 新增 `--inputs DIR`：按 `<图型名>.json` 匹配模板，命中则用 `sample` 作为该型 `data`，并在产物写 `external_input={provided:true, source:"user-supplied-external-input", template:<相对路径>}`；未命中或未传 `--inputs` 时保持原行为，返回 `unknowns[].reason=needs-evidence-outside-code`、`data=null`。
- 新增 `--check-inputs [DIR]`（默认 `examples/external-inputs`）：自检 32 份模板是否齐全、`sample` 是否覆盖该型契约 `data-*`，输出 `ok` / `external_types` / `templates` / `attrs_covered` / `fields_total` / `problems`，不 ok 退出 1。
- 模板覆盖不足时以 `template-attr-gap` 显式列出未覆盖的契约属性，不静默通过；`schema_version` 不是 `external-input-1` 时按缺口处理并追加 `external-input-schema-mismatch`，不拿未知格式出图；非 JSON、`diagram` 与文件名不符、缺 `sample` 直接抛错（这些是填错，不是版本差异）。
- 新增 `EXTERNAL_INPUT_SCHEMA`、`SKILL_ROOT`（由脚本位置推导，不写死绝对路径）、`EXTERNAL_TEMPLATE_REL`、`load_external_input` / `template_problems` / `template_coverage` / `check_inputs`；`map_one` 仅新增可选 `inputs_dir` 参数，`DERIVERS` 12 个派生器与既有 CLI 行为未改动。
- `map_one` 的 JSON 汇总新增 `external_input_used` 计数，`--matrix` 与 `_matrix.json` 的 54 型输出保持不变。

**文档同步**
- `references/diagram-matrix.md` 重生成：全表新增「外部输入模板」列，external 行填 `examples/external-inputs/<type>.json`；新增「external 型怎么出图」段落与 `--check-inputs` 自检命令。
- `SKILL.md` 升级到 1.2.0：目录结构补 `examples/external-inputs/`，命令区补 `--inputs` / `--check-inputs`，新增「external 型怎么出图」小节（模板键位、复制改 `sample` 的流程、命中/未命中边界），已知边界表补「外部输入」行。

**实跑验证（Python 3.11，纯标准库）**
- 无模板：`python scripts/diagram_map.py --evidence tests/fixtures/evidence.sample.json --diagram state,gantt,db-schema --out <tmp>` → `with_data: 0`，三型 `external_input.provided=false`、`unknowns=["needs-evidence-outside-code"]`、`data=null`。
- 有模板：同上加 `--inputs examples/external-inputs` → `with_data: 3`、`external_input_used: 3`，三型 `provided=true`、`unknowns=[]`（state / gantt / db-schema 均出 data）。
- 全量回归：`--diagram all` 带模板 `with_data: 50 / 54`、`external_input_used: 32`；不带模板 `with_data: 18 / 54`、`external_input_used: 0`。两种情况退出码均 0，`derived 10 / partial 12 / external 32` 分档不变。
- 自检：`--check-inputs` → `ok: true`、`templates: 32`、`attrs_covered: 146/146`、`fields_total: 140`、`problems: []`，退出码 0。

**已知边界**
- 模板给的是示例骨架，真实项目须替换 `sample`；技能只保证「有输入就出图、覆盖不足就报 `template-attr-gap`」，不对用户数据的业务正确性背书。
- `requirement-traceability` 的成品页仍由 `trace_to_svg.py` 渲染，模板只解决 `diagram_map.py` 一侧的 data 缺口。

## 1.1.0 — 2026-12-16

补全三处缺口：语言适配、54 图型映射、CI 门禁。

**语言适配（Java / Go / Rust）**
- `live_evidence.py` 新增 `go-cst-lite-v1`、`rust-cst-lite-v1`、`java-cst-lite-v1` 三个 adapter，`ADAPTER_BY_LANGUAGE` 统一分派；Python 与 TS/JS 走原有管线不变。
- 抽取器解析到符号级：Go（func / type / struct / interface / method 带 receiver）、Rust（fn / struct / enum / trait / impl / mod）、Java（class / interface / enum / method）。
- 导入解析新增 `go-package-dir`、`go-package-dir-ambiguous`、`rust-mod-decl`、`rust-crate-dir`、`rust-crate-module`、`rust-module-path`、`java-fqcn`、`java-package-wildcard` 八种 `confidence`。
- 修复 Rust 模块归属：`_match_module_tail` 按末段名唯一匹配，`src.engine.mod -> src.main_support` 由 unknown 变为 `rust-crate-module`。

**54 图型映射**
- 新增 `diagram_map.py`：逐型声明 `support`（`derived` 10 / `partial` 12 / `external` 32）、契约 `data-*` 属性名、节点上限、缺失输入。
- `derived` 10 型实装派生器：dependency、architecture、layers、high-level、treemap、nested、uml-class、data-flow、heatmap、git-graph。
- `external` 32 型不造图，只输出 `missing_inputs` 与 `unknowns[].reason`（人员、工期、业务事件、协议字段、DDL 等不在代码里）。
- 微仓实测：19 型有 data；真实仓库实测：20 型有 data（含 git-graph）。`tree` 因多父/成环正确返回 `not-a-tree`。
- 新增 `references/diagram-matrix.md`，由规格表同源生成，防止文档与代码漂移。

**CI 门禁**
- `check` 新增 `--fail-on {none,stale,missing}`：`stale` 时退出 3，`missing` 时退出 4，默认 `none` 保持兼容。
- 实测：fresh 0/0/0、changed 0/3/0、missing 0/3/4，恢复后回 fresh 且工作树脏行 0。
- 新增 `examples/ci/github-actions.yml`、`examples/ci/gitlab-ci.yml`，纯 stdlib，要求完整 git 历史。

**已知边界**
- `cst-lite` 不做类型推导、不做调用图；提交图按单轨时间轴输出，`data-lane` 恒为 0。
- `external` 型出图必须由用户补 `missing_inputs`，技能不代为编造。

## 1.0.0 — 2026-12-16

首个完整打包版本。

**采集内核**
- `live_evidence.py` 提供 `capture` / `check` / `trace` 三子命令，零第三方依赖。
- 生成 `evidence.json`：顶部冻结 `repository.url` / `rev` / `working_tree_dirty_lines` / `captured_at`，纳入与排除文件清单、节点、关系、聚簇、外部依赖、环、未知项、总计。
- 每个符号记录 `{path, start_line, end_line, sha256}`，文件级来源记录 `{path, kind:"file", sha256}`。
- 四态校验：`valid` / `moved` / `changed` / `missing`，汇总 `verdict` 全 valid 为 `fresh` 否则 `stale`，`stale` 时非 0 退出。

**渲染对接**
- 新增 `trace_to_svg.py`：把 `evidence.json` 编译成符合 diagram-design 页面骨架与几何红线的 requirement-traceability 页。
- 修复首版三处校验失败：移除 `letter-spacing`（不在 SVG_ATTRIBUTES 白名单）；`FONTS_HREF` 补全 8 个字体族、状态栏 CSS 补齐完整 `.cards` 段；连线端点收进列间隙，`verifies` 链改用 `<title>` 承载语义不落几何。

**自测**
- `probe_scenarios.py` 由硬编码样例路径改为 `--repo` 必填，新增 `--evidence`、`--keep`。
- 四场景：A 基线 fresh；B 头部插两行 → 节点 changed 1、符号 moved 20；C 改一行内容 → 符号 changed 1；D 删文件 → 节点 missing 1、关系 missing 3。每步复原源文件。

**文档与样例**
- `SKILL.md` 补全规范 frontmatter（`name` / `description` / `version` / `license` / `allowed-tools`）。
- `references/evidence-schema.md`、`references/integration.md` 补齐字段表与接入契约。
- 新增 `examples/`：实测证据、漂移输出、回溯表、过校验成品页各一份。
- 新增 `LICENSE`、`CHANGELOG.md`。

**实测基线**
- 仓库 `cathrynlavery/diagram-design`（rev `f2013f5`）：847 文件、纳入 82 个 Python 文件、排除 65、82 节点 / 58 关系 / 未知项 0 / 环 0 / 解析错误 0，stdlib 导入 600、第三方导入 10。
- 采集耗时 1.2–2.3s，证据 577KB，校验覆盖 1800 个符号行区间。

**已知边界**
- 语言适配：Python、TS/JS；Java / Go / Rust 未适配。
- 图型：已打通需求可追溯图，其余图型需各自 data-* 映射。
- 未绑定 CI 流水线。
