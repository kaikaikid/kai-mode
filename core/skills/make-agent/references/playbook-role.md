---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_b96239cef5f411f1b65e52540072b1e8
    ReservedCode1: ZdW0stUL8EHGqzsJkUM7FRNDT6mM2vtUyIp6p+9k1fM42ZUBkX1Ztfy55KA5Jh+FSi1CuipLPOeaaHUfu/CuKIVaPK0EkWLV+mpyr47U2At5hF1TY4+dWRXoH5EjdRkTZDr1MY/Vrxpzc3C4XsoWWicvIW0Wc/54rdKIgY+3bhoKtizy52FgAHYTxII=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_b96239cef5f411f1b65e52540072b1e8
    ReservedCode2: ZdW0stUL8EHGqzsJkUM7FRNDT6mM2vtUyIp6p+9k1fM42ZUBkX1Ztfy55KA5Jh+FSi1CuipLPOeaaHUfu/CuKIVaPK0EkWLV+mpyr47U2At5hF1TY4+dWRXoH5EjdRkTZDr1MY/Vrxpzc3C4XsoWWicvIW0Wc/54rdKIgY+3bhoKtizy52FgAHYTxII=
---

# 设计角色：只写「谁」，不写「怎么干」

> 一条 playbook 对一层。角色层产出只有人格卡与引用，职责正文归领域层。

## 产出物清单

| # | 产出 | 落点 | 谁写 |
|---|---|---|---|
| 1 | 角色指令 | `roles/role-instructions/<role>.md` | 手写 |
| 2 | Profile（纯引用，零正文拷贝） | `adapters/profiles.json` | 手写 |
| 3 | 指纹 | `roles/registry/profile-registry/v1.json` | 脚本生成，禁手改 |

## 七字段（frontmatter 必填，缺一即红）

| 字段 | 取值 | 判据 |
|---|---|---|
| `person_role_id` | 与文件名同 stem | 不同即红；并在 `adapters/role-person-ids.json` 在册 |
| `role_instruction_version` | `x.y.z` | 正文语义变了才升；改错字不升 |
| `tier` | `T0` / `T1` / `T2` / `T3` | 一人一档，不按活儿临时调 |
| `role_type` | `top_router` / `project_lead` / `specialist` | 队长是 `project_lead` 字段，不是职业层 | <!-- canon:allow-retired -->
| `status` | `active` / `retired` | `retired` 不派活、只留档 |
| `model_tier` | `fast` / `standard` / `strong` / `inherit` | 见 `scripts/rolelib.py` 的 `TIERS` |
| `effort` | `low` / `medium` / `high` / `xhigh` / `max` | 见 `scripts/rolelib.py` 的 `EFFORTS` |

四可选：`project_lead`（项目线 id，只有队长写）、`default_entry`、`top_router`、`summary_emoji`（表情唯一家，正文零字面量）。

## 职责正文不进角色层：三步判定

1. 主语是「我」→ 留角色层；主语是「这类活」→ 搬领域层。
2. 同一句能在 `core/skills/<domain>/SKILL.md` 找到 → 角色层删，改写指针。
3. 命中共享块禁抄清单（`schema_version`、`idempotency_key`、状态词表、红线句）→ 一个字都不许有。

## 验收命令

```text
python scripts/export-role-registry.py
```

重导出后重跑仓内门禁，规范对齐项全绿才算交付。角色卡不是技能包，不走 `check-skill.py`。

指纹重导出后 `git diff` 只应出现该角色指令与 `profile-registry` 两处；仓内门禁的角色层各项零红。

## 三条常见填错

- **抄职责正文**：把「怎么审 diff」写进角色指令。判定法：删掉这段，领域层照样干得完 → 该删。
- **`domain_ids` 当正文写**：D1 要的是 id 数组，不是域说明。实测五份尚未带该键，新增角色时一并补。
- **手改指纹**：`profile-registry` 由脚本写；手改必与正文 sha 对不上，doctor 直接红。
*（内容由AI生成，仅供参考）*
