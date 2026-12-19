---
seq: 6
name: govern
display: 治理
default: false
call: gold + skills/gold/playbooks/audit.md
when: 要盘点底账、分档、对账、清退、记技术债时
prefer: [harness-audit, principles]
task: 出候选清单 ＋ 实测证据 ＋ 评分卡；只出候选不动刀
after: 候选交侍从长，动刀另开票走 work 场景
absorbs: shaman（长期记忆整理、去重、冲突、来源、版本与回滚）
---

# govern —— 治理场景

`shaman` 的记忆治理职责并入本场景：去重、冲突、来源、版本与回滚，按证据判，不按印象判。

- 不删正文、不改正本、不自己签字放行。
