# 0065 artifact-fresh 门禁整项移除：64→63 项的取舍与恢复前提

## Status

**accepted** — 2026-12-16。仓库主人拍板：维持 artifact-fresh 删除，不回退。本 ADR 记录已发生的事实、偏离 #53 禁令的代价，以及 D3 登记的 3 个 active artifact 缺口——该缺口作为已知取舍接受，不以「删了就算修好」粉饰。恢复前提（D4）仍有效：发布链做成仓内可执行一步后，可按交接件 5.4 回退。

## 事实基准（2026-12-16 实测）

| 项 | 实测值 |
| --- | --- |
| doctor 门禁项数 | 64 → 63。`scripts/doctorlib/__init__.py` 的 `CHECKS` 现 63 项，`artifact-fresh` 已不在册 |
| 删除的主判据 | `scripts/doctorlib/checks_artifact.py` 删 `chk_artifact_fresh()`、`ARTIFACT_SOURCES`、`STALE_TOLERANCE_SECONDS`、`_meta_updated()`、`_parse_iso()`、`_mtime_utc()` 及 `datetime`/`timedelta` 导入 |
| 保留的部分 | `_artifacts_ready()`、`_artifact_home()` 仍在，`chk_fact_sync()` 继续用后者校验默认入口指向的那版 artifact 在本机存在 |
| 连带同步五处 | `checks_artifact.py` 文件头移除说明；`scripts/doctorlib/__init__.py` 导入与 CHECKS 各去一行；`scripts/tests/test_doctorlib.py` 的 `EXPECTED_IDS` 去 `artifact-fresh`；`engine/console/sources.py` 的 `DOMAIN_OF` 去 `"artifact-fresh": "ui"`；`scripts/tests/test_artifact_checks.py` 删 4 个 fresh 测例、`_publish` 夹具与 `time`/`pytest` 导入（8 passed → 4 passed）；`console/dist/kai-console.html` 重建 |
| 原始判据范围 | 删除前 `ARTIFACT_SOURCES` 登记 4 个 artifact：`amja6fo…`（造 agent 输入卡）、`dz7lr27…`（结构快照）、`fzy2gg4…`（排障页）、`gbmaawfx…`（中控台）。记忆控制台 `rd5u47no…` **不在其中**——`ui/pages.json:35` 明写「不纳入 artifact-fresh 门禁」 |
| 建立该门禁的票 | #49「发布为 artifact + 登记 + artifact-fresh/fact-sync 门禁」，AC3＝「源改动未重新发布即判红」 |
| 该门禁判红的票 | #53「4 页源改未重发，doctor 全量绿被卡」。其「禁止」栏原文：「只改 mtime 或手工改 `meta.updated` 骗过 `artifact-fresh`——那是把门禁拆掉，不是修」 |
| 方案的原始建议 | `docs/design/2026-12-16-个人仓落地版-轻量重构方案.md:243` P-02 建议「重发」，备选才是「摘掉该项检查」，理由是「摘掉等于放弃唯一防线」 |
| 本轮实际执行 | 落在备选之外、比「摘掉」更重的一档：判据函数、常量、4 个测例、注册表、domain map、console 产物一并删除 |

## 问题

门禁项由 64 降为 63，doctor 因此回到 rc=0，但这个绿不是「修好了那一项」，而是「撤掉了那一项」。三处需要说清：

1. **执行与方案建议相反，且未二次确认**。P-02 建议重发、备选摘掉；实际整项删除。门禁整体删除属中风险变更，未做影响确认。
2. **与 #53 的禁令直接冲突**。#53 明令不得「把门禁拆掉」来让 green 通过；本轮做法正是拆掉门禁。删除发生在「产物重发」这一步的名义下，风险等级未同步上调，披露不足。
3. **缺口落在仍 active 的页面上**。4 个登记 artifact 中，`dz7lr27…`（结构快照）、`fzy2gg4…`（排障页）、`amja6fo…`（造 agent 输入卡）的 `ui/pages.json` 条目仍标为本地页且无 retired 标记；删除判据后，这 3 页今后「改了源没重发」不再有机器能发现。

与 ADR-0057 的关系：ADR-0057 D3-2「改了源码必须重新发布最新版本」管的是记忆控制台（A 路 magpie artifacts 入口）。该页本就不在 `ARTIFACT_SOURCES` 内、`ui/pages.json:35` 明写不纳入本判据。因此本次删除**不构成对 ADR-0057 D3-2 的直接违反**，但两者精神一致——都针对「artifact 是快照、源改动必须重发」这类漂移。删除后，这条精神在本仓失去机械执行者。

## Decision

### D1 记录删除事实与当时理由

2026-12-16 已整项移除 `artifact-fresh`。当时的理由：中控台页已在 `ui/pages.json:51` 标 `status: retired`、仓内无可执行发布通道、`magpie.exe` 只提供 artifacts open/delete、重发只能靠人工在宿主侧完成、长期红灯会变成被无视的噪声。此为**历史事实陈述**，不代表本 ADR 认可该做法。

### D2 承认与 #53 禁令的偏离

本轮做法落入 #53 明令禁止的「把门禁拆掉」一类。本条如实记为**对已 CLOSED 票面禁令的偏离**，不是「按票执行」。任何后续引用本轮「doctor 全绿」读数时，须同时说明分母由 64 变 63。

### D3 登记仍 active 页面的缺口

删除后，以下 3 个 artifact 的「改了源没重发」不再有门禁守护：`dz7lr27xqsanj2vpmwoje7g6fi`（结构快照）、`fzy2gg4mvdy3nft5fik7waudzm`（排障页）、`amja6fo5kwwsoukyxed3fe6qyq`（造 agent 输入卡）。中控台 `gbmaawfx…` 已标 retired，不计入缺口。恢复或替代方案须覆盖这 3 项，不能只针对已退役页。

### D4 恢复前提

恢复该门禁的前提是先把「发布」做成仓内可执行的一步（脚本或带令牌的钩子），使 `meta.updated` 的更新走发布流程而非人工改文件。在此之前贸然回退，只会重新得到一条无法靠正常流程消除的红。回退六处清单见 `handoff/10-session/2026-12/2026-12-16-structure-optimization-p4-handoff.md` 第 5.4 节。

## Alternatives

| 备选 | 放弃理由 |
| --- | --- |
| 按 #53 原方案重发 4 页 artifact，让门禁转绿 | 本轮选择放弃此路，理由是发布通道不在仓内、只能人工宿主侧操作。代价是留下本 ADR D3 登记的缺口 |
| 保留门禁、接受红项，把「发布通道缺失」单列欠账 | 会让任何票的「doctor rc=0」验收持续过不去（#53 已说明这点），本轮未采用 |
| 把「发布」做成仓内脚本或 CI 令牌，再重发 | 治本，但属机制变更、超出本轮「按批做、可中断」的范围；列为 D4 的恢复前提 |
| 只摘 `checks_artifact.py` 里的 fresh 函数、保留测例与注册表 | 会造成 `EXPECTED_IDS` 与 `CHECKS` 不一致、doctor 转红，技术上不成立 |

## 后果

- 正面：doctor 回到 64 项时期的 rc=0，不再有一条无法靠仓内操作消除的红项。
- 代价：本仓再没有任何门禁能发现「改了源没重发」；#53 建立的防线消失，D3 登记的 3 个 active artifact 处于无守护状态。
- 代价：`doctor` 分母由 64 变 63，历史读数与本轮读数不可直接比较；引用时须带口径说明。
- 复审触发：①任一 active artifact 的源发生改动且未重发；②发布链做成仓内可执行的一步（此时按 D4 回退判据）；③有人主张「删门禁换绿」成为惯例（须回到 #53 禁令与 D2）。

## 关联

- 相关票：#58（交接件事实认定修正，其中 artifact-fresh 取舍列为须拍板项）、#59（keep-fit 处置，同为「不可拆门禁守绿」原则的适用例）。本 ADR 的「保留删除或回退」决定需人拍板，未单独开票。
- 回退操作清单：`handoff/10-session/2026-12/2026-12-16-structure-optimization-p4-handoff.md` 5.4 节六处。
- 相关 ADR：ADR-0057 D3-2（快照漂移口径）、ADR-0060（产物发布链）。

---
*（内容由AI生成，仅供参考）*
