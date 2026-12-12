---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_ba098f7df5f411f195f5525400f8a581
    ReservedCode1: 0sX40tMgw1C5OfhGaPzozOfdoS4OoE6+msKacUMOuFiPADrdmwEdbsOXiZAXfcdFSXMcaJrEaxaY8YPKdkS9O9lt7oS0Z+CkDtdQyaH9sXdT0M/ElWVO46unWkgUWcBISTJ5DuUjEz9AWa3qVHvCd+hFATu6gQMV2ok/ITl29J3GqOZC66gwDDkj7UU=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_ba098f7df5f411f195f5525400f8a581
    ReservedCode2: 0sX40tMgw1C5OfhGaPzozOfdoS4OoE6+msKacUMOuFiPADrdmwEdbsOXiZAXfcdFSXMcaJrEaxaY8YPKdkS9O9lt7oS0Z+CkDtdQyaH9sXdT0M/ElWVO46unWkgUWcBISTJ5DuUjEz9AWa3qVHvCd+hFATu6gQMV2ok/ITl29J3GqOZC66gwDDkj7UU=
---

# 设计领域：只写「这类活怎么干」

> 一条 playbook 对一层。领域层产出 = 一个域壳：流程、判据、门禁、禁止项。谁在干不归这层。

## 产出物清单

| # | 产出 | 落点 | 上限 |
|---|---|---|---|
| 1 | 域壳 | `core/skills/<domain>/SKILL.md` | ≤60 行 |
| 2 | 细则叶 | `core/skills/<domain>/references/<叶>.md` | 单叶 ≤80 行 |
| 3 | 命令入口（有口令才加） | `core/commands/<口令>.md` | ≤60 行 |
| 4 | 注册表条目 | `manifests/capability-registry.json` | 九字段齐 |

## frontmatter 八必填 ＋ 二可选

| 字段 | 规则 |
|---|---|
| `name` | 与目录名逐字一致，短横线小写 |
| `status` | `active` / `draft` / `retired` |
| `approved_by` | `human:<账号>`，机器不许自批 |
| `approved` | `YYYY-MM-DD`，与 approved_by 同批 |
| `sources` | 数组，写上游正本相对路径；无上游写 `[]` |
| `description` | 折叠标量，≤1024 字符；三组触发词（酒馆／通用／行业）＋ 一句「不做」 |
| `version` | semver，正文改了才升 |
| `updated` | `YYYY-MM-DD`，与 version 同批 |
| `allowed-tools`（可选） | 空格分隔的宿主工具名，只加严不放宽 |
| `compatibility`（可选） | 运行前提，一句 |

## 写法四条

1. 只写「输入 → 判据 → 门禁 → 禁止项」；人物口吻、脾气、记忆一律不出现。
2. 每条规则可判真假：「先止血再找因」不合格，「影响面未判前不改产品码」合格。
3. 细则超过 60 行就拆叶，按「什么时候读它」拆，不按主题对称拆。
4. 引用只给相对路径，别处正文一个字不抄（一个语义一个家）。

## 验收命令

```text
python core/skills/make-agent/scripts/check-skill.py core/skills/<domain>
python scripts/check-registry.py
```

`check-skill.py` 查引用指向／叶子体积／表情／绝对路径／占位／带手；`check-registry.py` 查实体与注册表双向无遗漏。两者 rc 全 0 才算交付，另加仓内门禁的规范对齐项（version／description／行数／name 与目录名一致）全绿。

## 三条常见填错

- **把人格写进域壳**：「我是战士，脾气硬」——域壳只写这类活怎么做；人格在 `roles/role-instructions/`。
- **description 只写能力不写触发**：缺口语触发词与「不做」，路由根本命中不了。
- **正文堆细则**：60 行塞满判据表，超限又不拆叶，doctor 与 check-skill 双红。
*（内容由AI生成，仅供参考）*
