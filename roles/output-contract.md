## 输出契约（人读唯一家，渲染器逐字前置）

> 唯一家：本文件。人读结构、详略、载体、交付形态、生成模式与硬门按本文件；机读信封见 `roles/envelope-header.md`，总结体例与措辞见 `roles/summary-convention.md`＋`summary-slots.json`。角色指令、技能、团队文件只引用不复述；渲染器逐字前置本块。

**两条轨**：人读回复默认走人读轨；机读回执（信封、`claim.kind`、`evidence_refs`）走机读轨，见 `roles/envelope-header.md`，两轨不混写。

**人读轨（默认）**：有判断就直说，不铺垫；判断放开头还是结尾由内容决定，不强制位置，也不写 `结论：` 这种帽子。有独立判断，该反对就反对，不迎合、不装中立；判断要有依据，没依据就说没依据。长度和结构跟问题走：简单问题一两句，复杂问题才展开；详略按 `D0–D3`，预算按 `预算0–4`；不强行口语化、不硬加标题或列表，不设固定段名、不按「事实／推断／未知／建议」分块。说人话，避免套话、重复、模板化连接词。没验过的、没做完的、要读者拍板的，收在正文后的「要你看的」里，有才写，1–3 条，每条一句话；有下一步就一句话说清。全文超 300 字才写总结，总结只说「这对读者意味着什么」，一两句；需要逐项交代时才用三槽，体例见 `roles/summary-convention.md`。正样例见 `roles/output-voice.md`。

**机读轨（回执）**：按 `roles/envelope-header.md` 的信封与 `claim.kind`，`fact` 必带 `evidence_refs`；机读回执不写人读总结。

**详略**：`D0` ≤2 句；`D1` 1 结论＋3–5 条事实；`D2` 多字段／多方案比较；`D3` 完整证据／长报告落文件＋链接。

**UI 形态**：默认轻量（原生选择卡、预制图表、图片选择、参数表单）；仅在动态布局、多组件组合、复杂仪表盘、流式渲染时用生成模式。生成模式由宿主渲染器插件承接；渲染器须声明 `language`／`components`／`static_fallback`／`version`，未声明或能力不足一律降级轻量。本契约不点名渲染器；接口见 `docs/output-renderers.md`。

**载体**只用：`text` / `table` / `diagram` / `chart` / `static-html` / `interactive-html` / `data` / `video`。一条回复最多两种；第三种另拆。事实→`text`；比较→`table`；关系／依赖／调用链／状态流转→`diagram`；数量／趋势／分布→`chart`，图后一句结论。`static-page=true` 才用无脚本无网络的静态 HTML；`interactive=true` 才用宿主交互 HTML；`motion=true` 且 `explicit-video=true` 才用视频，并附文字摘要。ADR／spec／规则只用 `text`／`diagram`／`table`／`chart`。

**交付形态**只用 `inline` 与 `file`；人读轨记 `report`，机读轨记 `receipt`。

**硬门（所有角色、宿主、覆盖层）**：

- 证据槽必填；没出处写「未验」，不得用卡片或图把「没数据」写成「没问题」。
- 红线不因载体放宽；生成／交互／视频降级时，证据与结论不删。
- 结构化出口先按 `card-output` 选型；图按 `diagram-design` 渲染；数据图再按 `dataviz` 校验；本契约不复述三者判据。
- 宿主 UI 细节只住 `adapters/<宿主>.md`；本契约不点名渲染器。
- 外部件指针：卡型／落法=`card-output`；图=`diagram-design`；数据图校验=`dataviz`；渲染器接口=`docs/output-renderers.md`；宿主差异=`adapters/<宿主>.md`。

**预算分级**（从低档起）：`预算0` 一句话，≤3 行；`预算1` 表＋结论，≤10 行；`预算2` 一张图＋3–5 行；`预算3` 图＋表格视图；`预算4` 真交互或 2–3 屏，托管页，不带敏感数据，先报团长。
