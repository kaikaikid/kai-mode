# 外部输入模板（external 型）

`examples/external-inputs/<图型名>.json` 覆盖全部 32 个 external 型。本文件是 SKILL.md 的下沉细则：模板每个键的用途、命中与未命中的行为边界、字段补齐流程。

`examples/external-inputs/<图型名>.json` 覆盖全部 32 个 external 型，每份都是**自描述的 JSON**（纯标准库解析，不需要 PyYAML 之类的依赖）：

| 键 | 用途 |
|---|---|
| `schema_version` | 固定 `external-input-1`；`--check-inputs` 会校验，出图时读到别的值按缺口处理并追加 `external-input-schema-mismatch` |
| `diagram` / `cn` / `support` | 该型标识，`diagram` 必须与文件名、`--diagram` 参数一致 |
| `needs` | 该型缺的外部输入清单（与矩阵表「缺失输入」同源） |
| `fields` | 每个字段的 `name` / `type` / `meaning` / `required`，说明**该填什么、什么类型** |
| `sample` | 可直接出图的最小示例数据（通用业务场景，非某台机器/某个仓库的私有结构） |

流程：

1. 复制模板到自己的工作目录（**不要**直接改技能内的模板，升级会被覆盖）；
2. 把 `sample` 换成本项目的真实数据，`fields` / `needs` 保留；
3. `python scripts/diagram_map.py --evidence evidence.json --out out/types --diagram <type> --inputs <目录>`；
4. 看产物 `external_input.provided`：`true` 表示 data 来自你的外部输入；`unknowns` 为空才代表该型数据齐全。

```json
{ "schema_version": "external-input-1", "diagram": "gantt", ...
  "sample": { "time_unit": "day",
              "tasks": [{"id": "T1", "name": "需求评审", "start": "2026-01-05", "end": "2026-01-09"}],
              "dependencies": [{"from": "T1", "to": "T2", "type": "finish-to-start", "lag": 0}] } }
```

命中与未命中的行为边界（不会静默造假）：

- 传了 `--inputs DIR` 且 `DIR/<type>.json` 存在 → 用其中 `sample` 作为该型 `data`，并标注外部输入来源；
- 传了 `--inputs` 但该型无模板、或压根没传 `--inputs` → 仍只返回 `needs-evidence-outside-code` 缺口，`data` 为 `null`；
- 模板字段能覆盖该型契约 `data-*` 时 `unknowns` 为空；模板没覆盖到的属性会以 `template-attr-gap` 显式列出，提示你补字段。

模板文件名即图型名（`state.json` → `--diagram state`），目录可任意摆放；想确认一套模板是否齐备且覆盖契约，跑 `--check-inputs <目录>`，报告里 `ok` / `problems` 直接给结论。
