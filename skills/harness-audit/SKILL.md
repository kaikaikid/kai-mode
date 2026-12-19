---
name: harness-audit
status: active
approved_by: human:kaikaikid
approved: 2026-10-24
sources:
  - resource: "scripts/scan_instructions.py"
    note: "指令面审计的机械预扫：旧措辞、失效路径、双家复述、过长的确定性检出住脚本"
description: >
  语义审计：盘技能、插件、ADR、协议的质量、重叠与过期引用，出 Keep/Improve/Update/Retire/Merge 判词；
  含事件触发的指令面审计（CLAUDE.md＋AGENTS.md 双审）。
  不做 doctor 硬门（语义判断必须由模型做）；不修代码、不改票面。
  触发：发版前、月度体检、发现同一判据有两个家、doctor 全绿但怀疑正本已漂、换模型或换宿主后审指令文件。
version: 0.3.0
updated: 2026-12-19
allowed-tools: Read Grep Bash Write
compatibility: Requires python3
metadata:
  alias: 体检
---

# harness-audit —— 语义审计

> doctor 管「形状」（字段、链接、路径、枚举）；本技能管「意思」（重叠、过期、自相矛盾、触发词失真）。
> 两者不互相替代：doctor 绿不等于审计过。

## 什么时候跑

- 发版前、每月一次。
- doctor 全绿但你觉得不对劲：同一数值有两套、技能指向已删目录、触发词与正文不一致。
- 新增/删除技能、改技能契约后。
- **指令面审计（事件触发）**：换模型档位、换宿主后，或装机完成后——旧模型时代的强调措辞
  （全大写 `IMPORTANT`／`MUST`、仪式句）在这时最容易帮倒忙；同一规矩在 `CLAUDE.md` 与
  `AGENTS.md` 里各写一遍、或怀疑已漂时也跑。做法见下节，不必等月度体检。

## 输入

只读盘点：

```bash
python skills/harness-audit/scripts/inventory.py --root <仓根> --summary
```

Quick Scan 只看上次审计后 mtime 变过的件；Full Stocktake 审全部。mtime 只是线索，
不是 git 事实；上次审计记录在 `handoff/40-review/`。

## 检查清单

对每个技能/ADR 至少过这七项：

1. **重叠**：与另一个技能、AGENTS.md、README、ADR 是否讲同一件事？
2. **过期引用**：路径、脚本、模板、宿主 token 是否还存在？**必需件是否真的在 git 里**（`git ls-files`；
   本地绿、clone 缺件是常见假绿）。
3. **触发词**：`description` 的触发条件与正文实际动作是否一致？
4. **可执行性**：命令、AC、验证步骤是否真的能跑？
5. **时效**：工具名、flag、API、版本号是否还成立（需要时查一手来源）？
6. **预算**：正文行数、回执行数、上下文入口是否超界？
7. **一个家**：同一个数值/判据是否在第二处被复述或反着写？

## 判词

| 判词 | 含义 |
|---|---|
| `Keep` | 有用且当前 |
| `Improve` | 值得留，但要点名改哪一节 |
| `Update` | 引用的技术/路径/版本过期，需更新 |
| `Retire` | 低质、过期或成本大于收益 |
| `Merge into X` | 与 X 实质重叠，点名并入哪一节 |

判词必须自足：`Retire` 要写清「缺陷是什么、谁覆盖了它」；`Merge` 要写清目标与并入内容；
`Improve` 要写清具体章节与改法。禁止只写「过期」「重叠」。

## 指令面审计（事件触发）

> 官方有 `/doctor prompt-audit`（v2.1.283 以上版本），但只审单个宿主的入口文件一面；
> 本仓的生效面是 `CLAUDE.md` ＋ `AGENTS.md` 双入口且内容互指，单审一份会漏掉双家复述与口径打架。
> 故指令面审计在本技能内做：先机械预扫，后读正文裁决，默认只报告不自动改文件。

1. **机械预扫（只读）**：

   ```bash
   python scripts/scan_instructions.py --root <仓根>
   ```

   检出四类候选：旧措辞（全大写强调词与仪式句）、失效路径与链接、
   双家复述（长行在两份入口文件里逐字重复）、文件过长（>200 行软上限）。
   候选 ≠ 判词，脚本不下删改结论。
2. **读正文裁决**：留代码里读不出来的隐性知识（遗留服务仍在被谁调用、部署顺序、红线指针）；
   删目录结构复述、工具可确定性强制的规则、模型默认就会做的仪式句；
   双家复述只留正本一份家，另一份改成指针。
3. **交付**：按上节判词表输出并附建议 diff；用户点头才逐条改，改完重跑预扫确认新候选归零。
   红线四类条款只许归一家、不许删弱——审的是复述与旧措辞，不是安全边界本身。

## 轻量评测门

- 先预注册断言：评什么、通过长什么样、判定命令，跑之前写清，不跑后改口径。
- 先跑可机检事实（存在性、计数、退出码、diff 对账）；可机检结果能判的，不请模型裁判。
- 需要主观评分时才请独立裁判，且只判预注册的断言；默认不做三臂三重复、同题反复盲跑。
- 重型评测仅团长点名或大改时开，上限一次轻量评测；跑完留命令、原始读数与限制因素。
- 同类错误第二次转门禁的唯一家见 `../gold/references/change-completeness.md`「退回一次，就把这一类拦住」，本技能只留指针。

## 输出

落 `handoff/40-review/<YYYY-MM>/<YYYY-MM-DD>-harness-audit-<类型>.md`，frontmatter 六字段照 handoff 规范，
正文先放一张判词表：

```markdown
| 件 | 判词 | 字段 | 证据 | 建议 |
|---|---|---|---|---|
| skills/foo/SKILL.md | Improve | — | 第 N 行仍写已删路径 | 改指 ... |
```

跑过轻量评测门时，表后加落盘小节，四项固定位置、不许事后补记：

```markdown
## 轻量评测门落盘

| 项 | 内容 |
|---|---|
| 断言原文 | 跑前预注册的断言，逐条照抄，不改口径 |
| 判定命令 | 每条断言对应的可机检命令原文 |
| 原始读数 | 命令原始输出关键行（计数、退出码、警告行），不写「全绿」 |
| 限制因素 | 抽查范围、不可得项、非 git 事实的线索，写明没量到什么 |
```

首次自证记录同样按此结构落盘：预注册断言先写、读数照抄、判词进表。

审计结果不进 doctor、不自动改文件；项目问题由队长决定开票或就地修，框架问题与记忆问题都由莱恩（莱恩·逐星）处理。

## 首次自证（硬）

拿当前仓跑一次，**必须**至少报出已知的过期/矛盾项；如果它说「全绿」，先修审计本身，不要相信结论。
拿一个已知坏件做负向样例：把一条退役路径塞进临时拷贝，审计必须报 `Update`/`Retire`。

## 验证命令

```bash
python skills/harness-audit/scripts/inventory.py --root <仓根> --summary
python skills/harness-audit/scripts/scan_instructions.py --root <仓根>
python scripts/doctor.py --with-tests
```
