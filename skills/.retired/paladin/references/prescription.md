# 圣骑士处方 JSON（治理执行单）

> 归 `paladin`（圣骑士 · 治理域壳）。只出候选与处方，不自己动刀；处方须经团长签字，牧师才接诊。
> 判据脚本：`skills/paladin/scripts/check-prescription.py`（缺字段、缺签字一律 rc=1）。

## 字段

| 字段 | 中文 | 形状 | 要求 |
|---|---|---|---|
| `schema` | 版本 | 字符串 | 固定 `kai-mode-prescription/1` |
| `goal` | 目标 | 字符串 | 非空，一句话说清治什么 |
| `actions` | 动作 | 数组 | 非空；每项含 `target`（目标路径）与 `action`（做什么） |
| `basis` | 依据 | 字符串数组 | 非空；诊断清单、门禁读数、ADR 等 |
| `rollback` | 回滚 | 字符串 | 非空；回滚命令或步骤 |
| `forbidden` | 禁改 | 字符串数组 | 非空；处方外不许碰的范围 |
| `approved_by` | 团长签字 | 字符串 | 形如 `human:<名>` |
| `approved` | 签字日期 | 字符串 | `YYYY-MM-DD` |

## 用法

```bash
python skills/paladin/scripts/check-prescription.py <处方.json>
```

rc=0 才可交给 `priest`；`preflight.py --prescription <处方.json>` 会再消费一次，缺件或校验失败即 rc=1。
