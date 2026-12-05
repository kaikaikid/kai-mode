---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_96d00f96f05f11f1961f525400f8a581
    ReservedCode1: l7wF/ZJzA8dSQEbrI+xY7/awYvd8TmBkUKdjlC3SZoKS51qoJS53JlWwoxsrJt0yTcwhZu73LAk6fUvhnJFpMBqcvHj2VaVsRcXPKcM7W/M0rGalTXlWLtUYJMs+ivdN9d/ycZspgRwhGfrunO8eXgPktd+O68Zbjj+EGu+G9KVG33WJROjhpsMSwvw=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_96d00f96f05f11f1961f525400f8a581
    ReservedCode2: l7wF/ZJzA8dSQEbrI+xY7/awYvd8TmBkUKdjlC3SZoKS51qoJS53JlWwoxsrJt0yTcwhZu73LAk6fUvhnJFpMBqcvHj2VaVsRcXPKcM7W/M0rGalTXlWLtUYJMs+ivdN9d/ycZspgRwhGfrunO8eXgPktd+O68Zbjj+EGu+G9KVG33WJROjhpsMSwvw=
---

# 0051 Framework repo 升格为统管：一个仓、两条职责

## Status

**accepted** —— 2026-12-05 用户拍板「Framework repo 定位直接升格为统管角色」后落地；同日改完词义正本与首段定位。
本条不改仓的物理形态，只把已经成立的事实（本仓已是全部项目仓的统一 Agent 入口与索引正本）写进词义正本。

验收读数（2026-12-05）：`python scripts/gen-adr-index.py --check` 索引与目录一致；`python scripts/doctor.py` 48 项｜绿 45｜红 0｜跳过 3｜rc=0。

## Context

本仓的仓定位此前只有一条：独立于任何项目仓，只放跨项目通用的部分。这条写在两处——`README.md` 的「仓定位」段，与 `AGENTS.md` 首段一句英文。

实际用法早已多出一条，但一直没有成文：

| 面 | 现状 |
|---|---|
| 入口 | 别的仓的 Agent 进来先读本仓首段，这层入口没有词条 |
| 项目索引 | 本机有哪些真实项目、各自住哪，此前只活在人的记忆里；2026-12-05 新建 `docs/projects-index.md` 才第一次成文 |
| 判据归属 | 判据归属散在正文里；同轮把 `docs/canon.json` 的 `canon_keys` 从 2 条扩到 3 条（新增 `layer-ownership`） |

缺口是三件事：**词义**（「Framework repo」只在 `AGENTS.md` 首段出现过一次，词义正本 `GLOSSARY.md` 里没有它）、**归属**（独立于项目仓与统管全部项目仓，两条职责并列却没一处正式登记）、**可指认**（统管到底管哪几件、边界在哪，没有清单）。

## Decision

### D1 一个词条、两条职责，落 `GLOSSARY.md`

`GLOSSARY.md` 增一条 **Framework repo**，同一词条内并列两条职责：

- **框架职责**：只放跨项目通用的部分，独立于任何项目仓；项目自己的 ADR、票、日报、门禁脚本与专用剧本留在项目仓；
- **统管职责**：全部项目仓的统一 Agent 入口、项目索引正本 `docs/projects-index.md`、公共规范（判据归属）正本 `docs/canon.json`。

词条正文只写职责与正本位置，不写实现细节——与 `GLOSSARY.md` 开篇「一词一行，不放实现细节」的口径一致。

### D2 不引入第二个术语

不设 Home Repo、总仓、母仓一类别名，也不把「统管」升成一个仓种。检索口径只有 **Framework repo** 一个；要表达「本仓管所有项目仓」时说它的统管职责，不另造名字。

理由：一词两名的代价是别名解析与判据分裂，本仓为旧口径付过一次账（退役词表现有 38 项）。仓只有一个，名字也只留一个。

### D3 旧定位不作废，降为下位职责

「独立于任何项目仓」仍是硬线，不因升格松动：本仓不复制项目正文、不接项目票、不存项目运行数据。按 `docs/adr/0016-convergence-design-and-byte-budget.md` 的分层判据，独立与通用属框架侧的既有约束，统管是新增职责，两者不冲突——统管管的是**入口与索引**，不是项目内容。

`README.md`「仓定位」段原文保留，按框架职责读；本轮不改它（见 Consequences 遗留）。

### D4 统管职责只含三件可指认的东西

1. 统一 Agent 入口：`AGENTS.md` 首段一句定位，任何项目仓的 Agent 从这句进来；
2. 项目索引正本：`docs/projects-index.md`——只导览与给指针，不复述项目事实取值，项目事实仍在各项目 `.ai/kai-mode.project.json`；
3. 公共规范正本：`docs/canon.json`——判据归属与退役词口径的唯一正本。

清单之外的不进统管：项目票源、项目状态、项目 ADR、项目门禁脚本、项目专用剧本，一律留在项目仓。

### D5 首段出指针，词义出正文

`AGENTS.md` 首段只留一句定位，改后原文：`Framework repo, independent of any project repo; also the central entry and project index for all of them.` —— 首段不复述两条职责的正文，职责正文唯一家在 `GLOSSARY.md` 该词条。

这是 ADR-0016「一条规则一个家」在本条上的落地方式：首段是入口，词条是正本，两者不是平行正本。

## Consequences

- 好的一面：仓定位从「只写在首段一句话」变成「词义正本里一条可引用的词条」；统管范围被压成三件可指认的东西，要扩张得先改本条。
- 代价：多一条词条要维护；`docs/projects-index.md` 是人工跟的派生视图，机器不保证它与磁盘一致（`package-layout` 类判据只管文件是否存在与结构，不管索引内容是否过期）。
- 遗留：`README.md` 的「仓定位」段仍是旧表述（只说独立与通用），本轮未同步；日后若收口，把它改成指向 `GLOSSARY.md` 该词条的一行指针，不要在 `README.md` 里再写一遍职责正文。
- 边界：若将来出现第二个需要与「Framework repo」并列的定位（例如独立的产品仓或镜像仓），必须另立 ADR 并先在 `GLOSSARY.md` 登记，不在本条上追加。
*（内容由AI生成，仅供参考）*
