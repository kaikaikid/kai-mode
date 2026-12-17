---
seq: 2
name: plan
display: 规划
default: false
call: staff
when: 方向未定、改动跨 3 文件以上、或要先出拆票草案时
prefer: [staff, why, to-spec, to-tickets, writing-plans]
task: 拷问定稿 → 拆票草案 → 规划表；定判据与验收口径，不写实现
after: 规划表交侍从长，由侍从长开票并决定是否开 run
absorbs: 大法师（深度分析、根因推演、技术比较、架构权衡与实施路线）
---

# plan —— 规划场景

`大法师` 的分析与路线职责并入本场景。判据要么可跑、要么写清缺口，不写「应该没问题」。

- 要用户拍板的题按 `skills/principles/SKILL.md` §拷问一次一问出选项卡（怎么问、给几个选项、谁标推荐都在那一份）。
- 出的是票与路线，不是代码。
