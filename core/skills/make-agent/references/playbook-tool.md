---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_bb45f24af5f411f195f5525400f8a581
    ReservedCode1: Yxz/kekSBED5OtIEofZt522Xsp0m2kB1XQWZ4bavLtyItbhZvRs1dXW+w3JiKLfW3dUa1SlE9cY2OA5+2YpVlHJTB5GAr6bMSPchqOrbTDHKC6kPsRNLuN6SHiZHNdoWICx7vbruTBEWoqyT1c50L0kAdgS7FM3eD3paPb1DD85wI/FkQoK5VK3YCFo=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_bb45f24af5f411f195f5525400f8a581
    ReservedCode2: Yxz/kekSBED5OtIEofZt522Xsp0m2kB1XQWZ4bavLtyItbhZvRs1dXW+w3JiKLfW3dUa1SlE9cY2OA5+2YpVlHJTB5GAr6bMSPchqOrbTDHKC6kPsRNLuN6SHiZHNdoWICx7vbruTBEWoqyT1c50L0kAdgS7FM3eD3paPb1DD85wI/FkQoK5VK3YCFo=
---

# 设计工具：只写「可跑可检的那一件」

> 一条 playbook 对一层。工具层产出 = 技能／命令／脚本本体 ＋ 注册表条目，两样缺一不算交付。

## 产出物清单

| # | 产出 | 落点 | 上限 |
|---|---|---|---|
| 1 | 技能壳 | `core/skills/<tool>/SKILL.md` | ≤60 行 |
| 2 | 手（可跑脚本） | `core/skills/<tool>/scripts/*.py` | 必修，能跑出 rc |
| 3 | 细则叶 | `core/skills/<tool>/references/<叶>.md` | 单叶 ≤80 行 |
| 4 | 命令入口 | `core/commands/<口令>.md` | 一个口令一份 |
| 5 | 独立脚本 | `scripts/<tool>.py` | 文件头 docstring 首句即 job |
| 6 | 注册表条目 | `manifests/capability-registry.json` | 九字段齐 |

## 九字段（注册表一条一件，缺一即红）

| 字段 | 取值 | 判据 |
|---|---|---|
| `id` | `skill.<名>` / `cmd.<名>` / `ref.<技能>.<文件>` / `script.<名>` | 前缀四类保证全册唯一 |
| `kind` | `skill` / `command` / `script` / `playbook` / `hook` | 决定加载方式 |
| `path` | 仓内相对路径 | 文件必须存在 |
| `job` | 一句话，可判真假 | 禁形容词，取文件自述职责 |
| `domain` | `warrior` / `druid` / `hunter` / `paladin` / `null` | `null` = 通用件 |
| `scene` | 七场景子集或 `[]` | 与 `roles/scenes/` 卡名一致 |
| `load` | `resident` / `on-demand` / `reference` | ≤60 行 resident，61–120 on-demand，references 一律 reference |
| `owns` | 数组 | 全册唯一，重复即门禁红 |
| `not_owns` | 数组 | 写清不碰什么，防越界 |

## 写法三条

1. 一条教训编成脚本，不编成更多文字；`scripts/` 空目录等于未完工。
2. `owns` 与别的件冲突时，只保留最该占的那一件，其余在 `not_owns` 写明「不碰」。
3. 工具层不抄上层文案：角色脾气、领域判据都只给路径。

## 验收命令

```text
python core/skills/make-agent/scripts/check-skill.py core/skills/<tool>
python scripts/check-registry.py
```

`check-skill.py` 查引用存在／叶子上限／表情／机器绝对路径／未替换占位／带手；`check-registry.py` 查 path 存在、id 唯一、owns 无重复、domain 合法、load 合法、实体与注册表双向无遗漏。两条 rc 必须同时为 0。

## 三条常见填错

- **只有文字没有手**：写满规矩却没脚本，`check-skill.py` 的「带手」项直接红，不算交付。
- **`owns` 抄别人的活**：与既有件重复，`check-registry.py` 报冲突；该让就让，写进 `not_owns`。
- **注册表漏登记或 path 写错**：双向遗漏一报就是红，新增件必须同批入册。
*（内容由AI生成，仅供参考）*
