---
seq: 3
name: work
display: 施工
default: false
call: fleet + skills/gold/playbooks/feature.md
when: 有票要落地、要出可跑代码或 diff 时
prefer: [warrior, principles, how, tdd]
task: 看懂再改 → 小步施工 → 自检贴输出 → 交独立终审
after: 判词 accept｜return｜defer 由 final-review 出，施工者不自己判
absorbs: artisan（实现、修复、工具接入、测试、重构与性能优化）
---

# work —— 施工场景

`artisan` 的实现职责并入本场景，四条注意事项不变：只按票面干活、判据来历不明先溯源、
一处语义只留一个家、自检命令与输出原样贴票。

- 不自己验收自己的活；不跳过终审直接说完成。
