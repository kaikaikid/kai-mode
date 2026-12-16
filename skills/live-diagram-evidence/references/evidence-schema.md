# evidence.json 结构与四态语义

`live_evidence.py capture` 的产物，schema 版本 `live-evidence-1`。零第三方依赖，只读代码，不执行被分析项目任何代码。

## 顶层字段

| 字段 | 含义 | 实测值（diagram-design 仓库） |
|---|---|---|
| `schema_version` | 固定 `live-evidence-1` | — |
| `repository` | 仓库身份，见下表 | — |
| `scope` | 纳入/排除/不支持文件数、语言列表 | 纳入 82、排除 65 |
| `nodes` | 模块级节点 | 82 |
| `relationships` | 模块间关系 | 58 |
| `clusters` | 按目录聚簇（下钻用） | 2 簇（scripts 70 模块 / 48461 行） |
| `external_dependencies` | stdlib / 第三方，**不计入 unknowns** | stdlib 600 次、第三方 10 次（PIL、playwright） |
| `cycles` | 文件级 import 环 | 0 |
| `unknowns` | 仓库内真实断链，显式声明 | 0 |
| `totals` | 上述计数汇总 + `parse_errors` | 82 / 58 / 0，解析错误 0 |

## repository

| 字段 | 说明 |
|---|---|
| `url` | `git remote get-url origin`，凭证已剥离 |
| `rev` | `git rev-parse HEAD`，**冻结出图的身份** |
| `working_tree_dirty_lines` | 采集时工作树脏行数 |
| `captured_at` | 采集时间（含时区） |
| `link_mode` | `public` / `local` |

非 git 仓库时 `rev` 为 `local`，证据仅采集时刻有效，交付必须说明。

## 支持语言与 adapter

| 语言 | `adapter` | 文件后缀 | 解析粒度 | 导入解析 | 标准库判定 |
|---|---|---|---|---|---|
| Python | `py-ast-v1` | `.py` / `.pyw` | 符号级（def / class，含装饰器） | `ast` 导入 + 同目录 / 包内 basename 匹配 | `sys.stdlib_module_names` |
| TypeScript / JavaScript | `ts-source-only-v1` | `.ts` / `.tsx` / `.js` / `.jsx` / `.mjs` / `.cjs` | 符号级（class / function / const 声明） | 相对路径 + TS_BUILTIN 排除 | `TS_BUILTIN` 集合 |
| Go | `go-cst-lite-v1` | `.go` | 符号级（func / type / struct / interface / method，含 receiver） | `go-package-dir` / `go-package-dir-ambiguous` | `GO_STDLIB` 集合 |
| Rust | `rust-cst-lite-v1` | `.rs` | 符号级（fn / struct / enum / trait / impl / mod） | `rust-mod-decl` / `rust-crate-dir` / `rust-crate-module` / `rust-module-path` | `RUST_STDLIB` = std / core / alloc / proc_macro / test |
| Java | `java-cst-lite-v1` | `.java` | 符号级（class / interface / enum / method） | `java-fqcn` / `java-package-wildcard` | `java.` / `javax.` / `jdk.` / `sun.` / `com.sun.` 前缀 |

`cst-lite` 的边界写清楚：只做**花括号配平 + 条目正则**，不做完整语法树，不做类型推导，不做跨语言桥接。函数体内的嵌套定义可能被漏记；文件解析异常时 `parse_error` 置真，该节点断言必须降级为 `No verification`。

导入解析按 `confidence` 标注可信度，多值语义如下：

| `confidence` | 含义 |
|---|---|
| `sibling-module` | 同目录 basename 唯一匹配 |
| `go-package-dir` | Go 包路径落到同目录 |
| `go-package-dir-ambiguous` | 多个候选目录，取字典序首个，需人工确认 |
| `rust-mod-decl` | `mod x;` 声明命中同名文件 |
| `rust-crate-dir` | crate 路径首段映射到同名目录 |
| `rust-crate-module` | 模块末段名唯一匹配 |
| `java-fqcn` | 全限定名精确命中 |
| `java-package-wildcard` | 通配导入，按包内唯一类型匹配 |

## nodes[*]

| 字段 | 说明 |
|---|---|
| `id` | 模块 ID，如 `scripts.axonometry` |
| `kind` / `language` / `adapter` | `module` / `python` / `py-ast-v1` |
| `label` | 图上可显示名 |
| `cluster` | 所属目录簇 |
| `loc` | 行数（排序依据） |
| `symbol_count` | 符号数 |
| `symbols[]` | `{name, kind, start_line, end_line, sha256, decorated}`，**每一行区间的 sha256** |
| `sources[]` | `{path, start_line, end_line, sha256}` 或 `{path, kind: "file", sha256}` |
| `parse_error` | 解析失败标记；为真时该节点断言必须写成 `No verification` |

## relationships[*]

```json
{"from": "scripts.build-axonometric-plan-examples", "to": "scripts.axonometry",
 "kind": "imports", "confidence": "sibling-module",
 "sources": [{"path": "scripts/build-axonometric-plan-examples.py",
              "start_line": 25, "end_line": 25, "sha256": "64c4f5ad..."}],
 "occurrences": 1}
```

`confidence` 取值含 `sibling-module`（扁平脚本按 basename 唯一匹配，无 `__init__.py` 时唯一可行解）。匹配不唯一或落在仓库外的，进 `external_dependencies`，不进 `unknowns`。

## 四态（`check` 输出 drift.json）

| 态 | 判据 | 图上怎么标 |
|---|---|---|
| `valid` | 行区间 sha256 与采集时一致 | 正常标注，可写"已验证" |
| `moved` | 内容仍在，只是行号变了 | **只更新行号，断言不变** |
| `changed` | 该行区间内容变了 | 加可见警示：结论待复核 |
| `missing` | 文件消失或符号不存在 | 写 `No verification`，**禁止保留原断言** |

汇总 `verdict`：全 `valid` 为 `fresh`，否则 `stale`。

## 实测四场景（probe_scenarios.py 自动跑）

| 场景 | 操作 | 结果 |
|---|---|---|
| A 基线 | 不动 | `fresh`，82 节点 / 58 关系 / 1800 符号区间全 valid |
| B 顶部插两行 | 在两个文件头部各加 1 行 | `stale`：节点 changed 1、符号 moved 20、changed 0 |
| C 改函数体一行 | 改 `verify_steps` 内一行 | `stale`：符号 changed 1，命中 `scripts.verify-steps` |
| D 删文件 | 删一个被依赖模块 | `stale`：节点 missing 1、关系 missing 3 |

跑完自动复原工作树，脏行数归零。B 场景证明：**整体下移只产生 moved、不产生 changed**，这是摘要优于行号的直接证据。

## 退出码

| 命令 | 退出码 |
|---|---|
| `capture` / `trace` | 成功 0；参数或读写错误非 0 |
| `check --fail-on none`（默认） | 恒 0，只产出 drift.json |
| `check --fail-on stale` | `verdict != fresh` 时 **3**，可直接卡 CI |
| `check --fail-on missing` | 出现 `missing` 时 **4**（比 stale 更严，只挡真丢失） |

脚本不修改被分析仓库。CI 模板见 `examples/ci/`。

## 采集性能

847 个文件（.html 256 / .py 147 / .md 130 / .png 119 / .svg 88）的仓库：采集 1.2–2.3s，产出 577KB，校验 1800 个符号行区间。规模再大时按 `cluster` 分片采集，不要一次全量上图。
