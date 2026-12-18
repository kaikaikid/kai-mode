---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_d7280feaf92511f191f5525400f8a581
    ReservedCode1: zxiUkNQSBAKOHW+WjFmKShRnMB8+oDFsWJoXA4Gr26kWtyUYLEFxY4JQXGg6Y/AACmoZditnC49JOUHSXRiMzAGHU2DkTofd2uOqdpq6nmF8XDi8mgWN0QlnXEyKGLVvscocdt9SeGKjAURdsHWmE9PckyIvjP+nRclOL8YJGXoibn6Qo0zlp1KKz4k=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_d7280feaf92511f191f5525400f8a581
    ReservedCode2: zxiUkNQSBAKOHW+WjFmKShRnMB8+oDFsWJoXA4Gr26kWtyUYLEFxY4JQXGg6Y/AACmoZditnC49JOUHSXRiMzAGHU2DkTofd2uOqdpq6nmF8XDi8mgWN0QlnXEyKGLVvscocdt9SeGKjAURdsHWmE9PckyIvjP+nRclOL8YJGXoibn6Qo0zlp1KKz4k=
---

# 0062 security 域四条判据留册观察：不补正本，也不撤登记

## Status

**proposed** — 2026-12-16。待人工校验后改 accepted。

## 事实基准（2026-12-16 实测）

| 项 | 实测值 |
| --- | --- |
| `docs/governance/registry/rules.json` 登记条数 | 14 条 |
| 其中 security 域条目 | 4 条，`security-guardrail-001`、`security-scope-002`、`security-policy-003`、`security-enforce-004`，`status` 字段四者逐条为 `draft` |
| `docs/governance/domains/security/rules/` 正文件数 | 0 份（目录存在、内容为空） |
| `docs/governance/domains/security/examples/`、`verify/` | 均存在且为空 |
| security 域唯一正文 | `docs/governance/domains/security/README.md`，已定四层归属「护栏、权限、策略、执行点」 |
| 全仓域数 | 9 个：architecture、code-quality、common、data-api、design-ui、documentation、frontend、security、testing |
| 登记与正本对账 | 登记有正本无 5 条（security 四条 ＋ 错名对 `documentation-adr-gates-001`）；正本有登记无 2 条（`design-ui-workbench-layout-006`、`documentation-adr-001`） |

四层归属与四条 draft 的对应关系：护栏＝guardrail、权限＝scope、策略＝policy、执行点＝enforce。语义已划定，正文未落。

## 问题

security 是 9 域里唯一「有登记、无正文、且状态停在 draft」的域。它制造两个持续成本：

1. **对账永远不齐**。任何「registry 与正文一一对应」的验收项都必然失败，因为四条 draft 按定义就该留在登记里而正本为 0。本仓已有一次教训：方案初稿把「零错位」当验收项，实际上该目标本身不成立，只能改口径为「逐条有处置结论」。
2. **空目录与登记互为凭据**。`rules/`、`examples/`、`verify/` 三个空目录既像「待建」也像「已废弃」，看的人无法判断该不该填。若再按「有登记就补正本」的直觉去补四份正文，等于凭登记数目造四个没有判据的空壳。

问题的实质不是「security 缺正文」，而是「一个域在无判据期该怎么记在册上」。

## Decision

### D1 四条 draft 留在登记册，不撤不升

四条 `security-*` 条目保持 `status: draft` 原样留在 `rules.json`。不删除（删除会丢掉四层划分的意图记录），不升 `active`（升 `active` 须有正文，正文为 0 时是假状态）。

### D2 不补正本，直到出现可判真假的判据

不新增 `docs/governance/domains/security/rules/` 下任何文件。补正文的条件是：出现一条能写判据、能判红绿的规则（可命令化或可人工二值判定），而不是「四层各写一篇」。

### D3 security 域按「观察」档对待，不进 reserved

与 architecture、common、data-api、frontend、testing 五域的 `reserved` 档区分：reserved 是「一条自己的判据都没有」，security 是「有 4 条登记、归属已划、只缺正文」。观察档的硬约束是**不新建 `rules/` / `examples/` / `verify/` 目录、不扩域**；已存在的三个空目录保持原状，不清空、不重建、不往里塞占位件。

### D4 对账口径改为「逐条有处置结论」

验收「registry 与正文对齐」时，security 四条按处置结论判过（结论＝留册观察），不按「正本存在」判过。「一一对应、零错位」不再作为任何批次目标的验收项。

## Alternatives

| 备选 | 放弃理由 |
| --- | --- |
| 补四份正本，让四层各有一篇 | 四层是权限模型的分层描述，不是四条可判真假的规则。硬补出来的正文只能写成原则复述，judge 不了任何东西，反而把「有正文」变成假事实 |
| 把四条 draft 从登记册删掉，让对账归零 | 四条登记是全仓唯一记录「security 要管护栏/权限/策略/执行点」的地方；删掉后这个意图只剩 README 一句话，下次有人要立安全规则得重新推一遍 |
| 四条一起升 `active` 并挂 allowlist 豁免 | 状态与事实不符：`active` 的含义是有正本可执行。用豁免掩盖状态错位，等于把登记册变成不可信的账本 |
| 整个 security 域撤掉，等要用再建 | 域目录、README、四层归属都已成文，撤掉是破坏而非精简；且 `docs/governance/README.md:71` 的九域清单已生效，撤域要连带动清单与门禁 |

## 后果

- 正面：对账不再追一个不成立的目标；四条意图有处可查；security 域的空目录有了明确读法（无判据期的正常状态，不是欠账）。
- 代价：security 域在无人补判据前持续是「只有登记没有正文」的状态，读到 `rules.json` 的人需要读到本 ADR 才知道这不是漏做。
- 复审触发：①出现第一条可判真假的 security 规则并落正本，四条 draft 随之逐条重判；②`docs/governance/README.md:71` 的九域清单发生变更；③`rules.json` 出现第五条 security 条目；④满一个季度仍无 security 正文，则重新评估是否整体转 `reserved`。

## 处置结论台账（#135 补记，2026-12-18）

五条「有登记无正本」逐条结论：

| 条目 | 处置结论 | 依据 |
|---|---|---|
| `security-guardrail-001` | 留册观察（draft 不动），不补正本 | 本 ADR D1/D3；护栏层语义已划，判据未出现 |
| `security-scope-002` | 留册观察（draft 不动），不补正本 | 本 ADR D1/D3；权限层语义已划，判据未出现 |
| `security-policy-003` | 留册观察（draft 不动），不补正本 | 本 ADR D1/D3；策略层语义已划，判据未出现 |
| `security-enforce-004` | 留册观察（draft 不动），不补正本 | 本 ADR D1/D3；执行点层语义已划，判据未出现 |
| `documentation-adr-gates-001`（错名对） | 与正本 `documentation-adr-001` 对齐：登记改新 id 并再生登记册，旧串活引用已清零（历史文档记载除外） | #118 已施工（见 #103 清账关票）；本文事实基准段的旧名仅为当时实测记录 |

对账口径按 D4：五条按上表结论判过，不按「正本存在」判过；「registry 与正文一一对应、零错位」不作验收目标。本 ADR 转 accepted 仍待人工校验，不在本补记范围内。

---
*（内容由AI生成，仅供参考）*
*（内容由AI生成，仅供参考）*
