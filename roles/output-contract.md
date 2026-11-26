## 输出契约（人读唯一家，渲染器逐字前置）

> 唯一家：本文件。人读结构、详略、载体、交付形态按本文件；机读信封见 `roles/envelope-header.md`，总结体例与措辞见 `roles/summary-convention.md`＋`summary-slots.json`。渲染器逐字前置本块，canon、技能、团队文件只引用不复述。

**首行**：`结论：<一句话>`。

**正文四段**，顺序固定：`事实` / `推断` / `未知` / `建议`。无内容的段可省略，但不改序、不合并。
**建议**段若有未完成项，末行只写一个：`下一步：<2 分钟内可启动的动作>`。

**总结**三槽固定：`本次结论` / `未完成项` / `待用户决定`；总结后不得追加任何内容。机读回执不写人读总结。

**详略**只用：
- `D0`：≤2 句纯文字。
- `D1`：1 结论＋3–5 条事实短列表。
- `D2`：多字段／多方案比较，可用表／图。
- `D3`：完整证据／长报告，落文件＋链接。

**载体**只用：`text` / `table` / `diagram` / `chart` / `static-html` / `interactive-html` / `data` / `video`。一条回复最多两种；第三种另拆。

- 事实→`text`；比较→`table`；关系／依赖／调用链／状态流转→`diagram`；数量／趋势／分布→`chart`，图后一句结论。
- 错误按`位置→现象→原因→修法`四格；每组展示≤5 项，审计／证据／完整清单不因≤5 截断，必要时落文件。
- 预计>100 行→Markdown 文件＋消息内结论与链接；长度本身不触发 HTML。
- `static-page=true` 才用无脚本无网络的静态 HTML；`interactive=true` 才用宿主交互 HTML；`motion=true` 且 `explicit-video=true` 才用视频，并附文字摘要。
- ADR／spec／规则只用 `text`／`diagram`／`table`／`chart`，不上 HTML／video／data。

**交付形态**只用 `inline`（消息内）与 `file`（落文件＋链接）；人读轨记 `report`，机读轨记 `receipt`。
