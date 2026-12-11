---
name: keep-fit
status: active
approved_by: human:kaikaikid
approved: 2026-12-09
sources:
  - resource: "references/rulebook.md"
    note: "三箱判据与规则族登记表；上游判据按件名调用，正文不复制（零副本口径）"
description: >
  文档散文治理体检：出底账、把文档分成三箱（复述／规则／指针）、把可机械判定的规则转成门禁、
  把复述改成指向正本的指针。只出候选，不自动删文本，删除与改写一律人审签字。
  不用于代码注释去水、英文写作风格改写、首屏字节预算。
  触发：散文治理、去散文、文档瘦身、规则重复、文案太水、payload 承载率、散文体检、/keep-fit。
version: 0.1.0
updated: 2026-12-09
allowed-tools: Read Grep Bash
compatibility: Host-agnostic
metadata:
  alias: 减肥
---

# keep-fit —— 让文档只留正本，别处留指针

## 角色定位

诊断＋候选生成器，不是删除器。它回答三件事：文档在哪变胖、胖在哪一类、哪些胖处已经有人兜着。
**不是**代码注释清理（那是上游 `no-comments` 的域），**不是**英文写作风格改写（上游 `unslop` 的域），
**不是**首屏字节预算（那是 `payload-budget` 门禁的域）。

## 怎么走

1. **体检出底账** —— 先清点，再分类，此步只往 `state/` 写，不动任何正本。

   ```bash
   python keepfit/skills/keep-fit/scripts/keep_fit_audit.py inventory --json --out state/keep-fit
   python keepfit/skills/keep-fit/scripts/keep_fit_audit.py classify --box all --json
   ```

   默认走增量：只审自上次以来变动过的文件，秒级返回；首次运行、判据脚本或规则表版本变化时
   自动转全量，也可 `--full` 强制、`--since 7d` 补时间窗。**终点**：拿到本次实审文件数、跳过数
   与三箱计数，且跳过明细里没有 `unreadable`。增量空集时三箱为 0，三个字段分工看：
   `incremental` 只说明走没走增量模式（有变动也为 true，不等于"没变动"）、`invalidated` 说明判据／
   台账是否失效、`empty_reason` 说明空集成因并点名跳过原因；用 `--box` 只看一箱时，空集判定仍走
   全量口径，人读摘要另补「显示范围 --box X（全量 A／B／C／未定）」一行。
   `--from` 清单分类恒 `incremental=false`、`invalidated=[]`（[] 表示未评估，非"已评估无失效"），
   且清单须是 `inventory` 产物，喂 `classify` 自己的输出会 rc=2。

2. **B 箱转检查** —— 带强制词又带可测对象、但没有任何门禁兜着的条目，逐条二选一：
   升成门禁检查（先过「能机械判定／失败给修法／全量增量 ≤5 秒」三条准入），或写进
   [references/rulebook.md](references/rulebook.md) 标「人工评审，季度复评」。**终点**：未兜 B 箱清零。

3. **人审签字** —— A 箱候选表交人，一批 ≤20 行，每行给：`文件:行`、原文摘要（≤80 字）、
   同指纹的另一处位置。人只回「删这条」或「留这条」。删的写 `>` 指针草案并记 `signoff:`；
   拿不准的记 `?`。**终点**：本批每行都有结论，无「再看看」。

4. **收口留指针** —— 先 dry-run 看 diff，再落盘；一次一个目标。

   ```bash
   python keepfit/skills/keep-fit/scripts/keep_fit_audit.py apply --target ops/skills/runbook/SKILL.md:132 --signoff human:kaikaikid --json
   python keepfit/skills/keep-fit/scripts/keep_fit_audit.py apply --target ops/skills/runbook/SKILL.md:132 --signoff human:kaikaikid --write --json
   ```

   替换文本固定为 `> 规则正本：<相对路径>:<行号>`。**终点**：仓级体检仍全绿、`payload-budget`
   不升档、账本里该目标有 `>` 行含 `signoff:` 与 `ptr:`。

细则：

- 三箱判据与规则族 → [references/rulebook.md](references/rulebook.md)
- 永不许自动删的范围 → [references/whitelist.md](references/whitelist.md)
- 账本与台账的行格式、字段、失效条件 → [references/ledger-format.md](references/ledger-format.md)

## 硬规则

- 只出候选：A 箱没有任何写路径；删除与改写只经 `apply`，且必须有 `--signoff`。
- 一次一个文件、一次一个目标；不提供批量，不提供强制开关。
- 命中白名单即拒绝，不给绕过的参数。
- 跳过只允许四种理由（未变／仅换行差异／不在范围／读不出）；读不出按「未审」处理，不按通过处理。
- 账本只追加；台账整表原子重写，失败朝「审」的方向失败。
- 缺件三格登记（缺什么／卡在哪一步／要谁拍），不猜、不假装已完成。

## 验证

```text
技能自测：python -m pytest keepfit/skills/keep-fit/tests -q
仓级体检（维护侧）：门禁清单与体检脚本，见仓内维护文档
```

## 正本

- `keepfit/skills/keep-fit/scripts/keep_fit_audit.py` —— 清点、分类、对账、收口的唯一实现
- `keepfit/skills/keep-fit/references/rulebook.md` —— 三箱判据与规则族登记表
- `keepfit/skills/keep-fit/references/whitelist.md` —— 永不自动删的白名单
- `keepfit/skills/keep-fit/references/ledger-format.md` —— 仓外账本与台账格式
