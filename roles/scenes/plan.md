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

归属定案（唯一家，#108）：本场景的 `call: staff` 只管规划表／拆票这一义；warrior 的「出技术方案」不是另一个场景，借兵时借的是本场景卡「定判据与验收口径、定路线」的那部分，成员域由命令行（`cast-route` 的 domain 参数）定，不产规划表。所以 `route.py warrior plan --dry-run` 打出的「call: staff 与本次 warrior 不一致」是预期提示、不是放行错误：场景卡归属（staff）与借兵成员域（warrior）本就不是一回事，两义以本段为准，不再各说各话。

- 要用户拍板的题按 `skills/principles/SKILL.md` §拷问一次一问出选项卡（怎么问、给几个选项、谁标推荐都在那一份）。
- 出的是票与路线，不是代码。
