# grilling 上游记录与差异

## 上游

- repo: `mattpocock/skills`
- path: `skills/productivity/grilling`
- 基线 commit: `1fffdf0c54d934d4cde43044cdf7477ec5284dfd`
- 基线 hash: `8ff635bf4b371d9dc663738bcc936e9e145aff913295e04064828db77d788ae2`

## 差异表

| 上游 | 本仓 fork |
|---|---|
| “宿主对应”表写具体宿主与工具专名及参数 | 删掉专名表；统一改成“系统默认弹窗 / 宿主默认选项卡”，不钉宿主工具名 |
| 硬规则把一轮一问、2–4 互斥选项、一个推荐排首位、自由输入口、事实自查、前沿为空才收工写在自身正文 | 正文只留流程位；行为判据只指 `skills/principles/SKILL.md` §拷问一次一问，本目录不做第二正本 |
| 带上游自检脚本校验选项卡形状 | 不带脚本；自检改指判据正本，避免重复实现 |
| 上游 `grill-me` 与 `grilling` 并列 | 保留“与 `grill-me` 择一、不连用两轮”，只作流程边界，不复制 `gold` 的校准判据 |

## 对账命令

```bash
python skills/fork-skills/scripts/check_upstream_drift.py --repo . --skill grilling --report-only
```

脚本只读出报告：上游当前 commit 与基线是否相同、差异条目数、建议选项卡；不自动合并。Magpie 同名上游条目已由 `magpie.exe library skill rm grilling` 撤除，不再跟中央库同步。
