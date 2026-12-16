---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_d7cbdda0f92511f1b4df52540072b1e8
    ReservedCode1: /zggmYLtX6p61zfAlyNZ1S+gpBKLlejpo6JNoeJjBiNzgJdI85a+s1LPKyqeD8NPq2DQES7tAo1O2yyfy+f+SkSJugWY1l20L3y/eHglVasZBq2+l3SnQGsiLGXUsFIWU7PbPHIrscynHiEbQXmecdt8P0TAGJMflJqYVimpSOynrwpivoNWv8jL/C0=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_d7cbdda0f92511f1b4df52540072b1e8
    ReservedCode2: /zggmYLtX6p61zfAlyNZ1S+gpBKLlejpo6JNoeJjBiNzgJdI85a+s1LPKyqeD8NPq2DQES7tAo1O2yyfy+f+SkSJugWY1l20L3y/eHglVasZBq2+l3SnQGsiLGXUsFIWU7PbPHIrscynHiEbQXmecdt8P0TAGJMflJqYVimpSOynrwpivoNWv8jL/C0=
---

# 0063 域数服从判据数：维持 9 域，不扩 11 域

## Status

**proposed** — 2026-12-16。待人工校验后改 accepted。

## 事实基准（2026-12-16 实测）

| 项 | 实测值 |
| --- | --- |
| `docs/governance/domains/` 域数 | 9 个：architecture、code-quality、common、data-api、design-ui、documentation、frontend、security、testing |
| `docs/governance/README.md:71` | 已有成文清单「九个域全开：common、design/ui、frontend、architecture、code-quality、testing、security、documentation、data/api」 |
| `docs/governance/registry/rules.json` | 14 条登记；按域分布为 design-ui 5、code-quality 4、security 4、documentation 1，其余 5 域各 0 条 |
| `docs/governance/domains/*/rules/` 正本 | 11 份：code-quality 4、design-ui 6、documentation 1 |
| 空目录 | `examples/` 与 `verify/` 全 9 域均空，共 18 个；`rules/` 空 6 个（architecture、common、data-api、frontend、security、testing）；三列合计空 24 个、非空 3 个 |
| 域判据分布 | 立域 3（code-quality 4/4、design-ui 5/6、documentation 1/1）；观察 1（security 4/0）；reserved 5（architecture、common、data-api、frontend、testing 全为 0/0） |

「登记/正本」两栏并列是有意的：只有两栏同时大于 0，该域才算有判据支撑。

## 问题

完整版《2026-12-16-框架重设计与端到端重构流程.md》按外部知识域体系切出 11 域，拟在现有 9 域之外新增 01 产品与需求工程、05 API 与集成工程、09 运行与可靠性工程、11 Agent 工程四域（06 数据工程对齐既有 data-api，不算新增）。落到本仓，这个方案有两个硬伤：

1. **没有分摊对象**。11 域是组织分工的产物，前提是有人按域分工。本仓是单人维护、`docs/governance/registry/projects.json` 仅 1 条项目记录，服务面只有 1 个实例，域越细只增加维护条目，不增加判断力。
2. **会把空目录从 18 个扩到 26 个**。新增 4 域各自需要 examples 与 verify 两个空目录（4×2＝8），而现有 9 域的判据总数只有 11 份正文、14 条登记，已有 24 个空目录。先扩域等于先造 8 个新的空壳。

问题的实质是：**域的数量该由什么决定**——由外部体系的完整性决定，还是由本仓手里真有几条判据决定。

## Decision

### D1 域数服从判据数

一个域成立的条件固定为两项同时成立：`rules.json` 中该域条目数 > 0，且 `docs/governance/domains/<域>/rules/` 下正文件数 > 0。按此判定，9 域分三档：

| 档 | 域 | 登记/正本 | 处理 |
| --- | --- | --- | --- |
| 立域 | code-quality、design-ui、documentation | 4/4、5/6、1/1 | 判据随正本走，新规则须落正本并登记 |
| 观察 | security | 4/0 | 不补正本、不撤登记、不建新目录（口径见 ADR-0062） |
| reserved | architecture、common、data-api、frontend、testing | 0/0 | 只留 README 一句话占位，不建 rules/examples/verify 空目录 |

### D2 不新增 01、05、09、11 四域

四域整体搁置，等有判据再升。这类内容如确需落纸，以 03 代码与软件工程（现 code-quality）、08 安全（现 security）的子节承载，不新开目录。

### D3 06 数据工程按口径对齐处理，不算新增

既有 `data-api` 即对应 06 数据工程。这是一次命名口径对齐，不产生新域、不改目录名，也不作为扩域理由。

### D4 reserved 档不再增补空目录

现有 18 个 examples/verify 空目录中，属 reserved 5 域的 10 个保持原状，不清空、不重建、不补占位件；其余 8 个分布在有判据的域与观察域。今后新建域的判据未成文前，不预建目录。

## Alternatives

| 备选 | 放弃理由 |
| --- | --- |
| 补齐 11 域，与外部体系对齐 | 外部体系的完整性不等于本仓的可执行力。10 条新增判据没有一条随域而来，补齐只得到 8 个新空目录和清单上更好看的数字 |
| 只留 3 个立域，撤掉观察与 reserved 共 6 域 | 撤域要连带动 `docs/governance/README.md:71` 的九域清单与门禁判定，代价大于收益；且 reserved 域留占位是将来落判据的锚点，撤了要重建 |
| 把 5 个 reserved 域的空目录删掉，让「空目录」归零 | 删掉的是将来落判据的位置，不是欠账。空目录是判据未成文的可视状态，删了以后「哪个域还没判据」就查不到 |
| 域数不动，但把 11 域写进规划文档等以后再说 | 会形成第二处口径：一份 11 域的规划件与一份 9 域的正本并存，下一个人按哪份做？本仓已有这类教训（口径两处并存即需收敛到一处） |

## 后果

- 正面：域数与判据数绑定，「要不要开新域」有可判真假的判据（登记数 > 0 且正本数 > 0），不再靠体系图讨论；18 个空目录从「欠账」变成「无判据期的正常状态」。
- 代价：与外部知识域体系不完全对齐，跨域内容只能塞进 code-quality 与 security 的子节，检索时不如独立域直观。
- 复审触发：①任一 reserved 域出现第一条可落正本的判据，即按 D1 重新定档；②`docs/governance/README.md:71` 的九域清单发生变更；③同时服务的项目实例数超过 3 个，出现真实分摊需求；④立域总数达到 6 个以上，空目录结构开始妨碍检索。

---
*（内容由AI生成，仅供参考）*
*（内容由AI生成，仅供参考）*
