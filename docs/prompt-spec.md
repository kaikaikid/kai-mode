# 角色提示词分层规范（常驻层 token 预算）

> **已退役（v8，2026-12-07）**：本文描述的分层已并入角色指令 `roles/role-instructions/`，只留历史；现行口径见 `roles/README.md` 与 `core/protocol/agent-core-protocol.md`。

> 开票：2026-11-21 团长拍板。背景：主 AI 常驻层实测 17,317 字符 ≈ 5,111 tok，
> 逐星队长手写卡仅 3,105 字符 ≈ 1,100 tok——差距主要来自 canon 内联复述
> 「唯一家」已管辖的语义（信封规格／总结体例／输出契约三大段）。
> 正本不在本文件：输出契约＝`roles/output-contract.md`、信封＝`roles/envelope-header.md`、总结体例＝`roles/summary-convention.md`＋`roles/summary-slots.json`；本页只管常驻层分层与预算，三处正文一律不复述。

## 1. 分层内联清单

常驻层（指纹行以下的渲染正文）分三层，逐层定内联纪律：

**必须内联**（人格与当场可执行的最小集）：

- `identity`／`personality`（皮肤逐字，人格本体不指针化——`roles/README.md` 已裁决）；
- 职责四块：mission／boundaries／workflow 核心步骤／本角色专有判据表（如拍板权表）；
- 红线与停止条件（一句话级，展开版留指针）；
- 总结槽位词（渲染器从 `roles/summary-slots.json` 前置，角色不手写）；
- 栏头 shorthand：≤3 行的输出约束锚点（如「四段／信封／证据／状态词」）。

**必须外置指针**（细则一个家，常驻层只留名字）：

- 字段表、原因码表、状态机全文 → `docs/schema.md`；
- 信封逐字规格、总结体例红线 → `roles/envelope-header.md`、`roles/summary-convention.md`
  （渲染器逐字前置，正文不得二次展开）；
- 模板全文、样例、历史沿革、ADR 论证 → 对应 docs/adr、模板文件；
- 宿主专有机制（开话题／清场／routine）→ `adapters/`。

**禁止内联**（写了就是违规，验收打回）：

- 复述「唯一家」已管辖的语义——同一句判据在常驻层出现两次即违规，哪怕措辞不同；
- 字段表逐条抄写、原因码逐条罗列、模板整段粘贴；
- 为「以防模型忘了」而加的重复提醒——靠 shorthand 锚点，不靠复读。

渲染器前置块（输入契约／信封／输出契约／总结体例／槽位词）是** sanctioned 内联**，
不计入「复述」违规；canon body 与手写区不得再复述它们的内容。

## 2. 预算档（字符为主口径）

按常驻层每次会话全量进上下文计，验收一律报**字符数**（可复现）；token 换算只作参考。
换算双口径（2026-11-21 实测校准）：**cl100k ≈0.86 tok/char**（康娜落点 7,032 字符＝6,045 tok 实测）；
**kai 模型 ≈0.65 tok/char**。旧稿 0.3 tok/char 系「字节当字符」的错误比率，作废。

| 档 | 适用 | 预算（字符） | cl100k 参考 | kai 参考 | 依据 |
|---|---|---|---|---|---|
| A | 主 AI／团长对话面（每轮常驻，承载调度） | ≤3,500 | ≈3.0k tok | ≈2.3k tok | 团长 2026-11-21 拍板基线；对齐「逐星手写卡 3,105 字符」量级 |
| B | 常驻可派发角色（agent 目录渲染件） | ≤1,800 | ≈1.5k tok | ≈1.2k tok | 同上；现七份渲染件 3.2–4.2k chars 全部超档，差距见下方现况注 |
| C | 声明性层（手写卡、profile 按需层、depth） | ≤600 | ≈0.5k tok | ≈0.4k tok | 逐星 9 卡实测 582–987 chars 贴档；帕克 756 达标 |

### 2.1 现况基线（2026-11-21，诚实挂账）

- 首轮瘦身（coordinator 1.6.0）：落点 7,792→6,968 chars（**−10%**）、canon body 3,681→2,857（**−22%**）。
  开票预期的「省 ~40%」**未达**——剩余大头＝渲染器 sanctioned 前置块（五块约 2.4k chars，
  全角色共享）＋手写区＋body 本体；再往下砍要动渲染器前置块（另票，全角色影响）或手写区（宿主侧）。
- A 档现况：康娜落点 6,968 chars，超 A 档 3,500 约 2 倍；B 档现况 3,246–4,187 chars 全超。
  档位保持目标值不放宽——差距就是后续票的施工量尺。
- 口径教训（2026-11-21 双例）：巡查表初版把 UTF-8 字节当字符（wc -c），Kai-mode 宿主卡被误判
  「超档 2 倍」——莱恩实测 _primary 6,080 字符、指纹 1.6.0 逐字相符零改动。档位判定一律以
  字符数（len）为准，字节读数只用于存储估算；任何 tok 换算必须标注比率与来源。

## 3. 指针格式

指针必须「一个家＋可定位」，三种合法形态：

1. 文件级：`roles/summary-convention.md`；
2. 锚级：`docs/schema.md` 的「BLOCKED 原因码」节（标题锚，不用行号——行号漂移）；
3. 渲染前置：写「渲染器已前置，不复述」（envelope／routing／convention／slots 四块专用）。

禁止：裸文件名不带角色语境、行号锚、相对路径出仓、指向已退役文件。

## 4. 新建角色 checklist

- [ ] canon body ＋皮肤人格 ≤ 所在档字符预算（A 3,500／B 1,800；渲染器前置块与手写区另计）；
- [ ] 四块齐：mission／boundaries／workflow／output_contract（output_contract 只写
      本角色专有约定＋栏头 shorthand，不复述信封/总结/路由）；
- [ ] 皮肤 identity／personality 双皮同步，identity_core 与 guild 逐字一致；
- [ ] summary-slots.json 有本角色槽位词（七键齐）；
- [ ] depth 块（可选）≤8KB，不内联进常驻层；
- [ ] registry 重导出＋doctor 全绿＋落点重渲；
- [ ] grep 自检：canon body 不含 envelope-header.md／summary-convention.md 的标志句
      （如「信封头三行」「三槽固定顺序」）。
