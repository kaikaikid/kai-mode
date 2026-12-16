# 0067 keep-fit 退役处置：40 项测试去留与导入链修复

## Status

**accepted** — 2026-12-16。仓库主人授权本会话决策并落地。最终结论：保住 `keep-fit-ratchet` 门禁、修复其导入链与扫描面、保留三个 keep-fit 测试（它们测的是仍活着的判据脚本，不是退役插件死代码）、按判据口径重冻基线。详见「拍板结论」节。原两选项表保留为决策过程记录。

## 事实基准（2026-12-16 实测）

| 项 | 实测值 |
| --- | --- |
| 插件退役事实 | keepfit 插件 2026-12-11 退役；`docs/jobs.md:28`、`docs/method-pointers.md:131` 有记载；`docs/adr/` 内无任何 keepfit/keep-fit 命中 |
| 归档正本（齐全） | `skills/.retired/keepfit-20261211-插件退役/skills/keep-fit/` 下有 `SKILL.md`、`scripts/keep_fit_audit.py`、`scripts/keep_fit_ledger.py`、`references/`（3 份）、`tests/test_keep_fit_audit.py`；插件级另有 `.claude-plugin/`、`.qoder-plugin/`、`CONNECTORS.md`、`PLAYBOOK.md` |
| 导入链实际候选 | `scripts/doctorlib/checks_skills.py:660-664` 的 `_keep_fit_module()` 候选路径为 `root/keepfit/skills/keep-fit/scripts/keep_fit_audit.py` 与 `root/core/skills/.retired/keepfit-20261211-插件退役/skills/keep-fit/scripts/keep_fit_audit.py`——两条都不存在 |
| 导入链结果 | 第 665 行 `script = next((p for p in candidates if os.path.isfile(p)), None)` 得 `None` → 第 668-671 行不执行 → 第 745-746 行 `return "skip", "没有 keepfit 插件（旧仓不适用）"` |
| doctor 项现状 | `keep-fit-ratchet` 仍在 `scripts/doctorlib/__init__.py:163` 的 `CHECKS` 注册，但恒 skip；交接件把它列入「跳过 3 项」并称「属设计内跳过」 |
| 方案 P-01 原文 | `docs/design/2026-12-16-个人仓落地版-轻量重构方案.md:242`：建议「连测试一并归档」，备选「改路径继续跑」；依据是退役插件无运行入口、40 项测试属死代码维护成本 |
| 交接件的改写 | `handoff/10-session/2026-12/2026-12-16-structure-optimization-p4-handoff.md:115`：把建议写成「改路径继续跑」、被否写成「连测试归档」，依据换成「`keep_fit_audit.py` 仍被 `_keep_fit_module` 动态导入，删测试等于链路裸奔」——该依据与实测不符 |
| 本轮实际执行 | 三个 keep-fit 测试文件的路径段已改为 `skills/.retired/keepfit-20261211-插件退役`，测试全绿；`test_roles.py:288/297` 两行 `core/skills` 未改 |
| 原始交接件的第三选项 | `handoff/10-session/2026-12/2026-12-16-testnet-migration-debt-handoff.md:57`：keep-fit 三件测试「二选一：改路径常量，或整组标记跳过并写明退役日期与恢复条件」——第三选项本轮未采纳、也未记录理由 |

## 问题

交接件为「改路径继续跑」给出的依据不成立：它说导入链还活着、删测试会让链路裸奔；实测导入链因路径未迁移早已断开，`keep-fit-ratchet` 处于静默 skip。据此得出的「必须保住 40 项测试」论证失去支撑。

同时暴露一个被掩盖的事实：本仓维护的 keep-fit 门禁，其判据脚本能在归档目录里被测试直接加载，却不能被 doctor 的正式入口加载——门禁形同虚设，且交接件把这种失效描述成「设计内跳过」。

40 项测试本身去留是真实权衡：退役插件无运行入口，继续跑只能证明死代码可跑；但 `keep_fit_audit.py` 仍被用作防新增重复的棘轮判据，连测试归档而不处理导入链，会让这条判据彻底消失。本 ADR 不替拍板人决定，只把两条路及各自后果摆清。

## Decision

### D1 40 项测试去留：两选项并列，待人拍板

| 选项 | 做法 | 代价 |
| --- | --- | --- |
| A 改路径继续跑 | 三个 keep-fit 测试文件的路径段指向 `skills/.retired/keepfit-20261211-插件退役`，保留 40 项回归能力 | 为退役插件持续付维护成本；测试只证明死代码可跑 |
| B 连测试一并归档 | 三个测试文件随插件归档，`test_roles.py` 与 `test_install_equivalence.py` 仅改路径保留 | 须同批摘除 doctor 的 `keep-fit-ratchet` 注册行、`EXPECTED_IDS`、domain map 三处，否则 doctor 转红 |

两选项均不预设推荐。原始交接件的第三选项（整组标记跳过并写明退役日期与恢复条件）一并列入候选，若采纳须写清恢复条件。

### 拍板结论（2026-12-16，仓库主人授权本会话决策）

实测推翻了两选项表的前提。三条证据：

1. `keep-fit-ratchet` 不是插件私有的门禁。它的判据 `keep_fit_audit.py` 的 `_scope_paths()` 扫描 `*/skills/*/SKILL.md` 与 references，检查的是**全仓技能文档里的规则文字扩散**（空话词表、同指纹重复、可测性）——保护的是现存 51 个技能，与 keepfit 插件是否退役无关。
2. 判据脚本与基线都完好：`_tool_fingerprint()` 与基线 `tool_fingerprint` 冻结时一致；三条测试测的是这条判据的正确性，不是退役插件本身。因此「40 项测试是死代码」的判断不成立——它们是活门禁的回归保障。
3. 门禁失效有**双重根因**：①`checks_skills.py:662` 的导入候选路径指向不存在的 `core/skills/...`；②`_scope_paths()` 的 glob `*/skills/*/` 与个人仓扁平布局 `skills/<name>/` 不匹配，即使修好导入也会扫成空集、让棘轮空跑。

据此定案：

- **保门禁**：`keep-fit-ratchet` 保留在 `CHECKS`，不摘注册行／`EXPECTED_IDS`／domain map。
- **保测试**：三个 keep-fit 测试保留，路径已在上一轮指向真实归档脚本；它们是活判据的回归保障。
- **修根因**：①`checks_skills.py` 导入路径改为 `skills/.retired/...`；②`keep_fit_audit.py` 的 `_scope_paths()` 同时收扁平与插件层两种布局（set 去重、向后兼容）。
- **重冻基线**：修扫描面后实测「安装面 88 件／规则 490 条／重复指纹 4 条，基线内 4、基线外 0」——**没有新增扩散**。按判据口径刷新 `tool_fingerprint`／`rulebook_version`／`totals`，allow 保持原 4 条。`keep-fit-ledger.py` 的 `baseline` 子命令口径（含 frontmatter 全量 666/8）与判据口径（W6 剔除后 490/4）不同，本次按判据口径手工维护基线，未改 ledger 的 `_audit_rules`（它有测试依赖 frontmatter 行可见）。

**落地取证**：`keep-fit-ratchet` 由 `skip` 转 `ok`（实跑）；三个测试 42 passed；判据无"基线需重新冻结"提示。

### D2 导入链修复：与 D1 无关，必须先做

无论 D1 选哪条，`scripts/doctorlib/checks_skills.py:662` 的 `core/skills` 路径段都要改为真实归档路径 `skills/.retired/keepfit-20261211-插件退役/...`。否则 `_keep_fit_module()` 恒返回 `None`、doctor 项恒 skip，任何「门禁在册」的说法都不成立。修复后须重跑 doctor 取证：若判据真正加载后出现红项，如实记录，**不得为了让读数好看再删判据**（参见 ADR-0065 与 #53 的教训）。

### D3 doctor 项语义正名

`keep-fit-ratchet` 当前不是「设计内跳过」，而是「路径未迁移导致的静默失效」。交接件中所有把它归入「设计内跳过 3 项」的表述需勘误。判据脚本是否存在、能否加载，须以 `_keep_fit_module()` 实际返回为准，不以 `CHECKS` 注册表为准。

### D4 归档选项的连带处置

若 D1 选 B（连测试归档），须同批完成三处同步：`scripts/doctorlib/__init__.py` 的 `CHECKS` 注册行、`scripts/tests/test_doctorlib.py` 的 `EXPECTED_IDS`、`engine/console/sources.py` 的 `DOMAIN_OF`。缺一即 doctor 红。若选 A，则三处保留不动。

## Alternatives

| 备选 | 放弃理由 |
| --- | --- |
| 保留现状（导入链断开、称「设计内跳过」） | 门禁在册却读不到判据，属静默失效；把它说成设计内跳过会让下一轮继续误判 |
| 把 `keep_fit_audit.py` 复制一份到 `skills/` 供 doctor 加载 | 造成判据两处正本，违反一条规则一个家；本仓原口径就是「判据只有一份实现，doctor 只 import 不复制」（`checks_skills.py:654` 注释） |
| 恢复 keepfit 插件目录让旧路径重新有效 | 插件已退役，恢复等于撤销退役决策；且两套路径并存会重新引入漂移 |

## 后果

- 正面：导入链修复后，`keep-fit-ratchet` 从「名义在册」变为「实际可执行」；D1 的两条路与各自代价摆在同一张表上，拍板人可据此决策。
- 代价：D2 修复后 doctor 读数必然变化，可能新增红项或解除 skip；须重跑取证、如实记录，不能声称「全绿」。
- 代价：交接件 P-01 的依据与「设计内跳过」定性被推翻，需勘误；#49/#53 建立的「不可拆门禁守绿」原则在此再次适用。
- 复审触发：①D1 拍板后；②`keep_fit_audit.py` 内容变更；③归档目录结构变动；④doctor 的 keep-fit-ratchet 项由 skip 转为实跑并出现红项。

## 关联

- 决策落点票：#59（40 项测试处置落地，依赖 D1 拍板）。
- 导入链修复票：#55（修 6 处 `core/skills` 生产死链，含 `checks_skills.py:662`）。
- 相关文件：`scripts/doctorlib/checks_skills.py:653-671`（`_keep_fit_module`）、`scripts/doctorlib/__init__.py:163`（注册行）、`scripts/tests/test_doctorlib.py`（`EXPECTED_IDS`）、`engine/console/sources.py`（`DOMAIN_OF`）。
- 相关 ADR：ADR-0065（不可拆门禁守绿）、ADR-0066（迁移与退役目录命名）。

---
*（内容由AI生成，仅供参考）*
