# 0058 开发流程回到 ADR 先行：理解→拆解→完成→提交合并推送，并承接本轮五项校准

## Status
**proposed** — 2026-12-12。团长拍板「校准完开发方向得走标注流程先写 ADR」并追问「现在做的任务是不是就该走标准开发流程但没接入」。本 ADR 先立流程为判据（D1），再把本轮五项校准作为该流程的第一个被执行对象登记入册（D2–D7），全部落地后转 accepted。本条 Status 另注：**部分条款由 ADR-0059 取代**（见 D5 段末取代声明）。

## 事实基准（2026-12-12 实测，仓 HEAD 13c60b3）

| 项 | 实测值 |
| --- | --- |
| ADR 存量 | 58 份文件 / 最大编号 0057 / accepted 57 / retired 1（0037） |
| 未推提交 | `origin/main..HEAD` = 3 个 |
| 工作树 | 干净（`git status --porcelain` 0 行） |
| `core/skills/commands/` | 存在但 **0 个文件**，无斜杠命令注册 |
| `roles/scenes/` | **不存在** |
| 四域壳 | `core/skills/{warrior,druid,hunter,paladin}/SKILL.md` 齐备，description 内已写「触发（酒馆）」+「（通用）」两组 |
| 退役标记 | `canon:allow-retired` 命中 **98 行 / 32 文件** |
| magpie artifacts | 4 个：结构页 g2wa…、排障页 fzy2…、make-agent 表单 amja…、记忆控制台 rd5u…。**无任务看板** |
| board 实现 | `board/skills/board/`：`render.py` 65,234 B、数据源 6 个、SQLite schema 4 个、`index.html` 输出 |
| 审查 MCP | `open-code-review` 命名空间下 5 个工具：`ocr_status`、`scan_files`、`review_workspace`、`review_range`、`review_commit` |

**对账补记（#130，2026-12-18 回溯补记，不改上表当时读数）**：上表「未推提交 3 个」即 `d35680c`（2026-12-11，keep-fit 退役收口：棘轮只判散文扩散不再计 frontmatter 结构行）、`1edb4ea`（2026-12-11，keep-fit 判据正本走退役双路径、族级登记计入兜住）、`13c60b3`（2026-12-11，新增 oath-line 族承接口号行，仓 HEAD）。三者同属 keep-fit 收口链，落盘时无对应 ADR 立项（即 P1 所述漏活来源），结论：补记来源与动作，本段为其对账登记。

## 问题

- **P1 流程倒挂**：手上这堆活是「先改文件、改完再解释」，不是「先 ADR、再施工」。证据：`commands/` 空目录、`roles/scenes/` 不存在、3 个提交已落但无对应 ADR 立项。ADR-0057 已于 2026-12-11 裁定页面入口归属，看板本应按 D3 走 A 路，实际没走——**流程缺失直接导致漏活**，不是单纯忘了。
- **P2 看板欠账**：board 有完整实现（采集→归一化→落库→判阶段→出 `board.json` + `index.html`），但只出本地 `index.html`，未发布为 artifact。ADR-0057 D3 明确「改了源码必须重新发布新版本号」，此条未被遵守。
- **P3 术语表失养**：98 行退役标记散在 32 文件，无集中清退对账，过期术语与在用术语混居，查缺补漏无判据。
- **P4 四域触发词窄**：现有通用触发词停在「写代码、修 bug、实现、重构」这类软件开发词，AI 行业通行词（agent、pipeline、prompt、RAG、MCP、workflow、自动化等）缺席，一般 AI 识别不到域归属。
- **P5 空壳职业模板**：`GLOSSARY.md:178–185` 的 L0 职业模板（scholar、shaman、imaginist、artisan、ranger、watchman、leader）在 `core/skills/` 下全无目录，只在术语表有词条——**领域确实就是「没人格的角色工作模板」**，团长判断成立，需按已定方案落地。

## Decision

### D1 开发流程四段强制（本案为总判据）
任何开发任务，按序四段，缺段不许进下一段：

| 段 | 产物 | 门禁 |
| --- | --- | --- |
| ① 理解 | ADR 的「事实基准 + 问题」两节，全部写实测数字 | 无实测数字不许进 ② |
| ② 拆解 | ADR 的「任务表」：编号、动作、验收口径、依赖 | 验收口径不可跑不许进 ③ |
| ③ 完成 | 代码 + 该任务自带的验收通过记录（命令与输出原样入 ADR 或票） | 自检输出缺失视为未完成 |
| ④ 提交合并推送 | 单任务单提交，提交信息引用 ADR 编号；推送后 ADR Status 转 accepted | 未推 = 未交付 |

**存量豁免**：ADR-0058 之前已落的 3 个提交不追溯补 ADR，但须在本 ADR 任务表 T0 里补一次对账登记。

### D2 看板走 magpie artifacts（A 路），照 ADR-0057 D3 执行
1. 板源仍是 `board/skills/board/`，产物 `board.db` / `board.json` / `index.html` 落板目录不变。
2. `index.html` 发布为 artifact，得 `http://127.0.0.1:3425/a/<id>/`；改源码即发新版本，**不覆盖旧版**。
3. 页面内 API 一律绝对地址；3425 只托管外壳，不演变成反向代理。
4. 看板为「活体」：`board.json` 供 AI 只读（≤25KB），`index.html` 供人读（未收尾全量不截断），两本账不混。

### D3 术语表审查：清退有据、缺口有票
1. 对 `canon:allow-retired` 的 98 行 / 32 文件逐条判：**已死（删）/ 待迁（转 references）/ 合法豁免（留标记并写理由）**。
2. 清退结论写进 `GLOSSARY.md` 与对应 ADR，不散落在代码注释。
3. 查缺补漏产出「缺词清单」——仓内在用但术语表无定义的词，逐条补定义或补 ADR。

### D4 四域补 AI 行业通用触发词
四个 `SKILL.md` 的 description 各加第三组「（行业）」触发词，覆盖 AI 行业通行表述（agent、coding agent、pipeline、workflow、自动化、prompt、RAG、MCP、评测、上线等），按域分工，不与「（通用）」组重复堆叠。上限仍受 SKILL 60 行约束。

### D5 空壳职业模板按方案落地
建 `roles/scenes/` 共 7 个场景：`ask` / `plan` / `work` / `design` / `ops` / `govern` / `review`，吃掉 7 个空壳模板；`leader` 不设场景，定义为 `project_lead` 字段。场景字段对齐全 `khazix-skills` 的 agent-cast/scenes 形态：`no` / `name` / `default` / `call` / `when` / `prefer` / `task` / `after`。字段名 `no` 已由 ADR-0059 D5.1 改为 `seq`（YAML 1.1 布尔解析）。

**取代声明（ADR-0059 D1，2026-12-12）**：本案 D5 作废 ADR-0038 的 `leader` 职业模板部分——**`roles/classes/` 永不创建**；`leader` 不是职业模板，只是人身上的 `project_lead` 字段，职责正文自此归领域层 `core/skills/<domain>/SKILL.md`。ADR-0053 D8 关于 0038 的保留声明同步失效。

### D6 代码审查只走专用 MCP
审查不再是「口头过一遍」，一律调用 `open-code-review`：按范围选 `review_workspace` / `review_range` / `review_commit`，全量扫描用 `scan_files`，前置健康检查用 `ocr_status`。审查域不单设，作为跨域工作模式挂 paladin 名下（沿用前次裁定）。

### D7 四域命令入口补齐
`core/skills/commands/` 注册 `/战士` `/德鲁伊` `/猎人` `/圣骑士`，英文别名 `/warrior` `/druid` `/hunter` `/paladin`。同时消除命令面自相矛盾：`GLOSSARY.md:63` 与 `adapters/openbot/agents/kona.md:34` 两处口径必须一改。

## 任务表

| 编号 | 动作 | 验收口径 | 依赖 |
| --- | --- | --- | --- |
| T0 | 对账登记：3 个已落提交补记来源与结论 | ADR 内出现 3 条提交号与对应动作 | — |
| T1 | 看板发布为 artifact | `list_artifacts` 出现看板条目且 URL 200；`board.json` ≤25KB；改版后 version 递增 | — |
| T2 | 术语表清退 | 98 行逐条给出「已死/待迁/豁免」三分类结论；`GLOSSARY.md` 更新；缺词清单成文 | — |
| T3 | 四域补行业触发词 | 4 个 description 含三组触发词；`doctor` 全绿；单文件 ≤60 行 | — |
| T4 | 7 场景落地 | `roles/scenes/*.md` 7 个文件齐、字段 8 项齐；7 个空壳模板在术语表标注已收敛 | — |
| T5 | 审查接 MCP | 一次真实 `open-code-review` 调用记录（命令与判词）入 ADR 或票 | T1–T4 完成后对全量改动复审 |
| T6 | 命令入口注册 | 4 个命令文件存在；`GLOSSARY.md:63` 与 `kona.md:34` 口径一致 | — |
| T7 | 索引与收口 | `python scripts/gen-adr-index.py` 通过且 `--check` rc=0；本 ADR 转 accepted；推送 | T0–T6 全绿 |

## 未决（等团长拍板）
1. **动态发布方式**：A 打开即实时读仓 / B 每次提交自动重建 / C 页面带 `source_commit` 加新鲜度角标。默认按 **B+C** 执行，团长未否决即照此办。
2. **旧 URL 下线**：`fzy2gg4mvdy3nft5fik7waudzm`（排障页）与 `g2waojswxffq4m5nlcxnqlqueq`（结构页）是否本轮一并下线只留新入口——涉及删已有 artifact，属不可逆操作，须团长明确授权后执行。
3. **场景名语言**：7 场景用英文标识（`ask`/`plan`/…）已定，中文显示名是否同时给（如 询问／规划／施工／设计／运维／治理／审查），待团长定。
