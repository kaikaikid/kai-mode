# ledger-format —— 仓外账本与本地台账

> 账本记「谁在什么时候签了什么」；台账记「上次审到哪、每个文件的结论与指纹」。
> 两者都在代理数据根目录下（仓外），换了机器只要带上数据根就能查。

## 一、账本（append-only）

位置：代理数据根目录下的 `kai-mode/keep-fit.log`；环境变量缺失时脚本直接报错退出并给修法。

行格式：

```
YYYY-MM-DD | <sym> | <target> | <note>
```

- `<target>`：`<相对路径>:<行号>` 或 `rule:<指纹>`。
- `<note>`：≤96 字符，超长截断，不换行。

符号表（五个，封闭；与其它账本的符号刻意不重叠）：

| sym | 语义 | 必带标签 | 进打分 |
|---|---|---|---|
| `~` | 体检候选（未过人眼） | `box:A`／`box:B`／`box:C` | 否 |
| `=` | B 箱已转门禁 | `check:<门禁 slug>` 或 `rulebook:<行号>` | 否 |
| `>` | 散文已收口（改指针或删除） | `signoff:<who>` 且 `ptr:<相对路径>:<行号>` | 否 |
| `?` | 待决（判据不确定或等签字） | `why:<一句话>` | 否 |
| `!` | 拦截（命中白名单／冲突／拒写） | `rule:<白名单 id>` | 否 |

硬性：`>` 行缺 `signoff:` 或 `ptr:` 即校验失败并拒绝写入；`?` 行不计入任何「已治理」统计。

去重键 `(date, sym, target, note)`：同一键重复写入只保留先出现的一条。
轮转：单文件到 512KB 或 2,000 行先到即轮转，命名 `keep-fit-YYYYMM.log`，与正本同目录。
保留 12 个月，超出由人清理，不自动删。读失败抛错并中止，不静默继续。

样例（三行，覆盖收口、待决、拦截）：

```
2026-12-09 | > | ops/skills/runbook/SKILL.md:132 | signoff:human:kaikaikid ptr:keepfit/skills/keep-fit/references/rulebook.md:41
2026-12-09 | ? | keepfit/skills/keep-fit/SKILL.md:9 | why:零副本判据是否可删论证待定
2026-12-09 | ! | AGENTS.md:31 | rule:W1 红线条款禁自动改
```

## 二、台账（整表原子重写）

位置：与账本同目录的 `keep-fit-state.json`，schema `kai-mode-keep-fit-state/1`。

顶层字段：

| 字段 | 含义 |
|---|---|
| `schema` | 固定 `kai-mode-keep-fit-state/1` |
| `tool_fingerprint` | 判据脚本与规则表、白名单三者归一化摘要的摘要 |
| `rulebook_version` | 规则表里 `version:` 的值 |
| `root_id` | 仓根标识，换仓即失效 |
| `last_checked_commit` | 上次实审时的提交号 |
| `entries[]` | 每文件一条：路径、原始摘要、归一化摘要、字节数、检查时间、上次结论、规则表版本、命中次数 |

写盘：本次运行结束后整表重写（同目录临时文件 + 原子替换），单进程写。

## 三、失效与失败方向

| 触发 | 行为 |
|---|---|
| 判据脚本、规则表或白名单变化 | 整体失效，强制全量 |
| 规则表 `version` 与台账不等 | 整体失效，强制全量 |
| 范围切换（安装面 ↔ 全仓） | 该范围内全量 |
| 台账缺失、不可解析、schema 不符 | 全量，输出里标 `state_rebuilt` |
| 任何读盘或解析异常 | 朝「审」的方向失败，绝不朝「跳过」的方向失败 |
