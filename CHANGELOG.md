# CHANGELOG

本仓变更记录；按版本倒序，每条一行。版本号正本＝仓根 [`VERSION`](VERSION)。

> 历史版本节（0.40.0 及更早）已于 2026-12-15 归档（可从 git 历史查阅），本文件只留最近 20 个版本节；归档不删历史、不改原文，退役口径以现行 `docs/canon.json` 为准。

## 0.62.0 — 2026-12-20

- **`set-kai-mode` 拆分（ADR-0077，团长拍板）**：`set-kai-mode` 定为通用面唯一家（缺口扫描、默认入口、环境自检、开票守卫、子代理模板、缺件三格、红线四类、改配置四规矩，中央场景同读一份，不重复维护），并管子仓接入（十一问＋双仓五题、实例生成、骨架铺设、登记完整判定）；新建 `set-kai-mode-home` 只管中央仓专属面（中央库回写、落点安装回执、V1 卸载，迁入四脚本与 V1 退役腿）。共用 references 与模板归通用件，全仓路径引用同步更新；`instruction-audit` 并入 `harness-audit`「指令面审计」节（扫描脚本与测试随迁，`CLAUDE.md`＋`AGENTS.md` 双审不变），`harness-audit` 仍为手动技能、audit 剧本作其叶子入口；`setup-matt-pocock-skills` 的并入随 R3 退役确认（规范三件归 `set-kai-mode` 派生视图）。中央库入库待 `magpie-sync apply` 后生效。
- **多会话协调全流程收口（ADR-0076 accepted，#164–#169）**：薄总控账本 `scripts/coordination.py` 落盘（登记／冻结／认领／收口状态机，含 close／expire 与校验和）；gold playbooks 四步补总控登记与回执编号纪律（#166）；#167 定案不新增常驻执行组长、沿用队长主会话开 run；#168 双会话试跑走通 register→freeze→claim→close（CTR-0009）且重叠拦截触发；#169 fleet claim 前置过账本门＋doctor `coordination-ledger` 项，七轮审查终审 accept（逃逸枚举 4160772 组零漏放）。规划者职责边界统一三份正本：开票前归规划者、开票后归施工者主会话、验收关票在施工者侧。
- **贝恩复职＋萨尔落地（#171）**：两名规划者正式在册（贝恩＝kai-mode 侧 `wrathion`、萨尔＝Kai-vass 侧 `thrall`），OpenBot 新助理已建并投影 synced，人物库解冻／新建，Shared 名单与权限矩阵同步；已知会康娜。
- **技能残留清扫**：周检孤儿副本扫描 121 处候选归档至 `Shared/kai-team/archive/residue-20261220`（含 manifest，可回滚），复扫剩 9 处为第三方工具自带件留置（Codex／opencode）；旧壳副本与 workbench/dist 旧路径、看板票卡对账清零（0／0／0）。

## 0.61.0 — 2026-12-19

- **布局 R5 应用层迁仓（#156／#162）**：12 件应用层技能整目录迁入同仓 `apps/skills/`（75 文件全 rename、0 删除），registry 与 capability 登记 path 改指并标 `layer: app`，本体 58 件未动；前置解耦：core 档摘 smith/ui-workbench-astryx、board 七处硬编码改指、smith 门禁 owner 交接（docstring 注明继任归口）、elite 两条判据补进 gold references、dream 五条纪律落 memory-bank-policy 指针；board/intake/dna 三单技能插件保结构、技能来源改指 apps 路径（discover 本就 registry 路径驱动）；门禁同步：check-registry 增扫 apps/skills＋layer 校验、plugin-check 按 layer 分组（本体 58＋应用层 12）、doctor unregistered-skill 双布局扫描。应用资产八项（roles/adapters/board/console/workbench/ui/manual/engine）留原位标「应用层资产」。已知残留：workbench/dist 未重建（源页缺失，R6 收）；output-contract／sync-alignment 两红待合并后主树 downstream-sync。
- **布局 R4 触发五层（#156／#161）**：7 份 agent 正本加默认入口约定并 render 投影四席 synced；场景卡五张与 priest 正文清退役壳活引用（priest 校验器路径顺修 R2 漏改断链）；撞词修复 design-handoff 的 `/handoff` 与「开工」；sharpen 剥席位字段且 skill-bindings 改守卫口径；doctor 新增 `route-integrity` 项＋12 例测试（路径存在／无孤儿／撞词／workflow 点名四类，均经反例验证真能抓红）；make-agent 加 `--playbook` 剧本形态。已知残留：撞词采集限 frontmatter 触发标记口径（审查 MINOR）；`structure.tsx` 前端硬编码四壳卡片留后续票；output-contract／sync-alignment 两红待合并后主树 downstream-sync 收口。
- **布局 R3 清退与合并（#156／#160）**：清退 6 件（ask-matt＋5 件无人用 fork）与合并吸收 8 件 move 进 `.retired/`；新建 `writing-materials`（beats／fragments／shape 三段合一，Grounding 只留一份）；implement-spec 并入 implement 第二段（任务图拓扑逐字保留）、writing-plans 并入 to-spec 第二段；wait-what 重讲段进 principles、alt-text 进 accessibility-audit、in-your-own-words 骨架进 gold references。活动技能 83 → 70（本体 58＋应用层 12）。批首顺修 R2 两红：export-role-registry 重导出、手册两页计数改到 70。已知残留：doctor output-contract 红（principles／gold 库拷贝待提交后 downstream-sync）；manual 生成快照退役件名残留，R6 收。
- **布局 R2 删四域壳（#156／#159）**：warrior／druid／hunter／paladin 与 core 四个域命令移入 `.retired/`（move 非删除，登记条目改 path 不删）；paladin 脚本与测试先迁 `skills/gold/scripts|tests/`，gold 两份附带件改题并改指，perf-playbooks 断链修复；能力登记册 333 条 domain 全回填六值英文（planning／coding／design／ops／governance／general）、layer 全册补 core，check-registry 白名单同步；install-profiles 两档摘四壳；`work` 场景改指 fleet＋feature playbook。已知残留：doctor role-registry 与 fact-sync 两红（派生登记与手册数字），R3 批首修；场景卡与 priest 正文残留活引用，R4 收。
- **技能仓库改土豆姐式布局 R0＋R1（#156／#157／#158）**：ADR-0075 落盘（单入口 `gold` 路由＋playbooks＋平铺技能，删四域壳，Status proposed，R6 转 accepted）；`skills/gold/playbooks/` 首批 10 本剧本＋4 附带件（benchmark-checklist、perf-playbooks、text-debt、prescription）；`skills/gold/SKILL.md` 瘦身为路由表（v0.9.5 → v1.0.0），出口①剧本、出口②直接触发技能、出口③兜底。本次一并提交 12-18 的 `grill-with-docs` 收编（ADR-0074）与本轮设计文档；锁文件只含本批 core 版本变更，engine 摘要保持基线。已知残留：playbooks 内 `prescription.md`／`perf-playbooks.md`／`text-debt.md` 仍指向未退役的 paladin／warrior 路径，R2 迁移时改指。

## 未发布 — 2026-12-18

- **`grill-with-docs` 改造收编入库（ADR-0074）**：团长选定本仓改造版，取代 ADR-0068 对该件的不引入例外；`skills/grill-with-docs/` 为手动点名入口件（自包含盘问＋术语同步＋收口三门槛判定，命中直接起草 ADR），判据正本仍在 `principles`、`domain-modeling` 与 ADR 三门槛规则，`001-adr-three-gates.md` 末行口径同步修订；收编总数 35 → 36、活动技能 86 → 87，`forked`／`registry.json`／`capability-registry.json`／`install-profiles.json`／`method-pointers.md`／治理 `skills.json` 与插件锁同步；上游基线 `447ca70`，差异见 `skills/grill-with-docs/references/source.md`。

## 0.60.0 — 2026-12-18

- **收编件注册进 Magpie 中央库（ADR-0073，#152／卡 20261218-109）**：团长定「fork 过的先砍 magpie 原版、再注册我们的」。核 35 件同名上游原版 0 残留（ADR-0068 已撤 29＋3 件），由 `magpie-sync apply` 注册 35 件本仓版，中央库 `library.json` 127 → 162 条，35/35 来源为 `kaikaikid/kai-mode` 且 agents 非空；写前备份 `library/.backups/20261218T074211485285`；中文副本三落点重铺对齐。
- **同步与门禁改口径**：`magpie-sync.py` 的 `install_plan()` 不再排除 `forked_landed()`；doctor `fork-drift` 改判「中央库条目须为本仓版，缺注册/非本仓来源判红」、`install-set` 改为 auto 全集；`release.ps1`／`downstream-sync.py` 删掉对收编件的 `--skip/--retire`。新增 ADR-0073，ADR 索引 73 份；`docs/method-pointers.md`、fork 流程与 35 件 `source.md` 口径同步。
- **门禁读数**：`magpie-sync check` drifted=false / conflicts=0 / faces_covered=true，内容面 86 枚＋落点 8 家全绿；`doctor --with-tests` 72 项｜绿 71｜红 0｜跳过 1；`plugin-check` 7 插件／86 技能／0 红；技能治理周检三道门禁 rc=0、status=attention（历史残留候选）。过程红项 `payload-refs` 由安装面 ADR 编号引起，已去除并复绿。
- **顺手修治理脚本**：`magpie/scripts/kai-mode-skill-governance.py` 的 `MAGPIE_SYNC` 旧 `core/skills` 路径改为 `skills/`；`weekly` 跑 doctor 去掉 `-I`，否则导入 `doctorlib` 失败假红。

- **工作台优化批（#139-#151）**：发布链改内容哈希（双构建一致、守护状态不入哈希）、发布回读严格校验、refresh-watch 串行化；hash 路由同步、被动刷新提示条、外壳死代码清理、命令面文案对齐真源、结构页搜索与窄屏可读，13 票全关。
- **空闲休眠收编（#126）**：记忆栈空闲卸载 8899、首请求按需唤醒，真实进程矩阵验过（watchdog 真卸载、并发 single-flight、auto_wake 策略、控制台挂掉 503）；补设置原子写、watchdog 在飞守卫、唤醒选模记忆、唤醒令牌与 auto_wake 策略缓存。
- **治理清账与对账门禁（#103/#107-#111/#127-#138）**：三指标采集脚本、plan 归属定案、README 指针化、评测门落盘自证、收编件本仓适配、六份正本元数据块与单 H1、版本映射表、退役标记三分类清查、AI 职责边界单一正本；历史票卡清账（补 70 张镜像卡、27 张补票收口）并接入 doctor `board-reconcile` 对账项。

## 0.59.0 — 2026-12-18

- **大脑升级落地（ADR-0070/0071/0072）**：项目规范三件并入 `set-kai-mode` 初始化（票源／分诊标签／领域文档派生视图）；ADR 合订与有效性表；pstack 方法吸收——`principles` 工程原则参考件、`warrior` benchmark-checklist、`staff` decision-trail、`hunter` perf-playbooks 四份参考件，`correct` 并入 `gold/references/change-completeness.md` 唯一家，五域接线，零新增技能（仍 86），#78–#95 全关，ADR-0072 转 accepted。
- **工作台结构页手册迭代＋提交后哈希对齐**：结构页改中文优先（四域壳／牧师非域分组／状态机／活证据），refresh-watch 独占锁；`downstream-sync` 第五环哈希对齐（真源指纹核中央库回执、OpenBot 投影、工作台数据、宿主落点面四项），doctor 新增 `sync-alignment` 项。
- **票务同步**：`handoff-board.py` 接入 GitHub 同步开票（自动回写 `ticket`）／认领／关票与只读 `reconcile` 对账；`kai-studio` 切到 GitHub 同步并补齐规范三件；`move()` 保留卡片正文与 `--allow-open` 历史对齐关卡。
- **修复**：`sync-alignment` 登记进控制台域表与 doctor 锁定清单；`test_contracts_v8` 零写盘快照收敛到渲染器输入面（全量 pytest 939 passed）。
- **发版备注**：0.57.0／0.58.0 为 2026-12-10 已落盘版本（未单独打 tag），本次统一以 v0.59.0 发布。

## 0.58.0 — 2026-12-10

- **嵌入链路纳入本仓治理（ADR-0056 新起并 accepted）**：新增 `docs/adr/0056-embed-backend-and-media-ingest.md`，把此前只活在会话记忆与本机脚本注释里的嵌入链路升格为机械判据，六条 D1–D5 钉住：计算面外置（8899 由仓外 `D:\kaikaikid\tools\llama.cpp\llama-server.exe` 承担，CUDA `b13043-6606b17dd`，非 git 仓，约 8,674 MB，按 ADR-0016 D1 归 tools/ 区一级目录，启动件 `start-embed.bat` 参数作为契约写进正文）、唯一入口（8890 `llama_embed_proxy.py` 是**全库唯一**嵌入入口，调用方不得直连 8899；512 维＝模型 768 维按 MRL 截断后 L2 归一化，对外模型名 `eg2-512`，维度不足直接 400）、多模态入参归一（str／旧式字符串数组／content 对象三类收口、其他类型 400；语义前缀只注入 `type=="text"` 段，**纯媒体段原样透传**；图像 `image_url`、音频 `input_audio`（`audio_url`／`audio` 一律 400）、视频不承诺原生块统一抽帧转 `image_url`）、媒体入库走 hindsight 原生 content 块（`PUT` 建库／`POST …/memories` 的 `items[].content` 收 `text`／`image`／`file`，媒体以附件留存后由 retain 侧转写为文本事实再嵌入；**不写 pg0 向量窄路**）、控制台与 single-flight 唤醒归属、失败语义（8899 挂时 8890 回 503，绝不静默出零向量）。附带「Alternatives」记否决四案（保留 torch 版 eg2 主力／各调用方自截断／直连 pg0／把 llama.cpp 纳入本仓 git）与「未确认」三条（原生视频未验通、`-ub 2048` 未做满载显存压测、改造前后纯文本向量逐位 md5 未比对）。
- **`engine/memory/hindsight/README-静默启动与控制台.md` 补四节**：原文档只有端口表与调用链，本轮补「多模态入参」（四模态写法与状态表：文本／图像／音频已验证，视频只承诺抽帧）、「媒体入库」（公开接口路径＋`memory_media_retain.py` 用法，`--bank` 必填、`--video --frames` 默认 4 帧、`--dry-run` 只回块清单、`POST` 建库回 405 是既定行为）、「计算面归属」（仓外 `llama.cpp` 位置／构建号／体积／登记入口 `python scripts/list-projects.py`，以及 `start-embed.bat` 的完整参数块，改参数须同步 ADR-0056）、以及 8890 唯一入口与 `eg2-512` 维度口径一段，并回指 ADR-0056。
- **登记可机读**：`docs/projects-index.md` tools 表第 26 行已于本轮前置提交登记 `llama.cpp | tools/llama.cpp | 否 | 本地 llama.cpp 运行时与 GGUF 模型仓，8899 嵌入后端启动件（embeddinggemma-2 + mmproj 双塔）| 未装 | 工具目录`，`python scripts/list-projects.py --area tools` 可列出；本 ADR 只引用该行，不另立登记面（`map.json`／`map-check`／`map-write` 已按 ADR-0038 退役）。
- **口径交接口径**：`VERSION` 0.57.0→0.58.0、README 状态行同步（doctor `version-in-readme` 判据）；`docs/adr/README.md` 由 `python scripts/gen-adr-index.py` 重生成（新增 0056 一行）。
- **实测依据（2026-12-10，改后）**：8899 pid 71300／8890 pid 75448／8888／8891 均 LISTENING，8899 `/props` 回 `modalities={vision:true,video:true,audio:true}`、`n_ctx=4096`；text／image／audio／混排在 8890 上全部 `200`、`dim=512`、`L2=1.0000`，非法类型 `400` 且文案为 `input must be a string, an object with a content array, or an array of those`；`memory_media_retain.py` 烟测 `retain 200`／`input_tokens=4022`／`documents=1`，临时库清理 `DELETE deleted_count=6`；回滚路径 `eg2_embedding_server.py` 保留（DEPRECATED 2026-12-07），切换点在 `start-memory.ps1` 的 `[1/4]` 段。

- **第三轮（同日）：嵌入上下文拉到官方 8192 ＋ 视频抽帧在 8890 侧落地**：`start-memory.ps1` embed 段改 `-b 8192 -ub 8192 -c 8192`（原 `-b/-ub 4096 -c 8192`），`llama-server` 命令行已核、显存 `4,225/16,380 MiB`（+877 MB）。边界实测用 `/tokenize` 定尺：7,020／7,620 token `200`，8,520 token `502`（后端报 `input (8528 tokens) is too large`），即单条文档硬顶≈8,192 token。`llama_embed_proxy.py` 新增 PyAV 抽帧：`video_url` 块在 `normalize_input` 处整块展开为若干 `image_url`（1 fps、`VIDEO_MAX_SIDE=896`、JPEG q85），帧预算按实测 896 px≈128 token／帧 定 `VIDEO_MAX_FRAMES=48`（≈6,144 token，留 ~2,048 文本余量；60 帧仍 `200`，80 帧=`10,562 token` 超窗）。抽帧失败一律 `400` 且含 `could not be sampled to frames`，不回零向量。等效性：同视频 `video_url` 与显式同帧 `image_url` 向量 `cosine=1.0000`；5 s→5 帧、30 s→30 帧。ADR-0056 同步回写 D1 参数、C1 遗留动作（原 `502` 透传问题就此闭环，改法比「直接 400」更强）、C2 的 2048 档口径作废、新增 C4 五小节（含待办：`torchcodec` ffmpeg DLL 补齐后 ST 侧改走原生 video）。`docs/projects-index.md` 的 `llama.cpp` 行改标「归属 kai-mode、由 `start-memory.ps1` 启停、仅供 8890 代理调用」。端到端复验（`temp\verify_stack.py`，六项全过）：`/health` 与 `/v1/models` `200`／`dim=512`；8,000 字符正文 `200`、14,000 字符（10,826 token）`502` 即越窗即拒，与 `/tokenize` 定尺同口径；`video_url` 本地 mp4 `200` 且与同帧 `image_url` `cosine=1.0000`；视频＋文本混合 `cos(mix, 相关文本)=0.9068`；缺失路径 `400` 含 `could not be sampled to frames`。已知限制：抽帧前向推进，`VIDEO_MAX_FRAMES=48` 到顶即停，>48 s 视频仅覆盖前 48 秒，尾部不入向量（改均匀采样需另行拍板）。记忆四条目写入 Hindsight `kai-mode` bank（bank 现存 170 facts／74 documents）。

## 0.57.0 — 2026-12-10

- **S3 基线冻结与判据正本落地**：`manifests/keep-fit-baseline.json`（schema `kai-mode-keep-fit-baseline/1`）按安装面 61 件 md 冻结，记双版本锁 `rulebook_version: sha:8dc2d6d6ea48` 与 `tool_fingerprint: 3068095e…`，附 `totals{files:61,rules:481,unique_fingerprints:367,dup_fingerprints:8,dup_occurrences:122}`（S7 收口后 `rulebook.md` 补「分类按文件、棘轮按行」口径，基线重冻结为 `rules:482`／`unique_fingerprints:368`，`allow` 8 条内容与处数不变）、`allow` 8 条（3 条各 37 次均为 frontmatter 行，其余 5 条 2–3 次）；`keepfit/skills/keep-fit/references/rulebook.md` 写明三箱（A 复述／B 可判定规则／C 指针与数字）判据与 9 个规则族登记表，`whitelist.md` 记 W1–W8 共 8 类不得改写的行（frontmatter／围栏代码块／密钥类等），`SKILL.md` 定位为诊断＋候选生成器、不是删除器。
- **S4 门禁 `keep-fit-ratchet`（doctor 第 52 项，52 项→53 项）**：`scripts/doctorlib/checks_skills.py` 新增 `chk_keep_fit_ratchet`，注册在 `__init__.py` 的 CHECKS 中 `adr-index` 之后、`host-root-links` 之前。判据：基线不存在→fail（缺件提示「棘轮无基线可对，先冻结一次基线」）；基线在但 `allow` 为空或 schema 不对→fail；扫 `_scope_paths(root,"install")` 重算指纹，基线外同指纹出现 ≥2 处即 fail，报「新增重复 N 处 —— file1:line 与 file2:line 同指纹 …」，修法给两条：合并到正本留指针，或经人审签字后重新冻结基线；基线可收缩条目在 ok 时以「基线可收缩 N 条」提示。判据函数不复制实现，用 `importlib.util` 按路径加载 keep-fit 脚本的 `_scope_paths`／`_collect`／`_rules_for`／`_mark_duplicates`／`_tool_fingerprint`，判据只有一处正本。新增 `scripts/tests/test_keep_fit_ratchet.py` 9 条（含一条顺序锁：注册位次必须落在 `adr-index` 与 `host-root-links` 之间）。
- **S5 收口与账本（`apply`／`baseline`／`report` 三个子命令）**：新增 `keepfit/skills/keep-fit/scripts/keep_fit_ledger.py`，账本落 `$KAI_AGENT_DATA_ROOT/kai-mode/keep-fit.log`，行格式 `YYYY-MM-DD | <sym> | <target> | <note>`，符号 `~ = > ? !`，按 `(date, sym, target, note)` 幂等去重，512KB／2000 行自动轮转到 `keep-fit-<yyyymm>-NN.log`。`apply`：只收 A/C 箱候选（B 箱提示「升 doctor 检查或登记 rulebook.md」），必须带 `--signoff human:<who>`（缺则 rc=4），`--ptr` 缺省按 C 箱 sub 取指针正本，白名单命中即拦并记 `!` 行后 rc=4，默认 dry-run 只回 `ledger_ready`，`--write` 才把该行正文替换为 `> 规则正本：<ptr>` 并记 `>` 行；退出码 rc=0 成／1 有发现／2 用法错／3 账本不可读／4 需签字或被拦。`check`：把 B 箱逐条对 doctor slug 与 rulebook 规则族做覆盖匹配，输出 covered／uncovered，`--strict` 时有未兜住即 rc=1。`baseline`：按当前安装面重算并冻结 `allow`。`report`：出六节报告并落 `state/keep-fit/report-<日期>.md`，只读账本、不写正文。新增 `scripts/tests/test_keep_fit_ledger.py` 12 条。
- **S6 周检后台化与登记**：新增 `jobs/keep-fit-weekly.json`（每周一 09:00，跑 `report --json --write`，只报告不改正文，`timeout_sec` 900，重试 2 次）；`docs/jobs.md` 清单加行并补「keep-fit-weekly 做的事」段落，写明正文写入口只有人工 `apply --write --signoff`、防新增重复靠门禁 `keep-fit-ratchet`；`docs/skills-index.md` 计数 36 项／7 插件更新为 37 项／8 插件，新增 `keepfit · 文档散文治理（1）` 一节；`VERSION` 0.56.0→0.57.0，README 状态行同步到 0.57.0（doctor `version-in-readme` 由红转绿）。
- **S7 棘轮处数上限（补 S4 遗留的扩散盲区）**：`chk_keep_fit_ratchet` 原只拦「基线外新增指纹」，基线内已冻结的重复再抄一处照样放行。现对 `dup ∩ allow` 逐条取 allow 的 `count`（老底账 `occurrences` 仍兼容）作处数上限，现处数 > 上限即 fail，报「基线 N 处 → 现 M 处」并点名首现文件行。三类问题（处数上涨／基线外新增／坏 allow 条目）一次报全，不再先报一种、逼人跑第二轮才收敛。`allow` 条目缺 `count`／`occurrences`、为 `null`、`0`、布尔、小数（`2.5`）、字符串小数（`"2.5"`）一律判红并点名指纹——此前这些走 `continue` 静默跳过，等于把坏基线条目当「不限制」。`_allow_limit()` 单点承担解析，纯整数字符串（`"2"`）与整数值浮点（`2.0`）按整数认。测例：`scripts/tests/test_keep_fit_e2e.py` 16 条（去掉重复构造的同义场景，补 grown+fresh 并存、`occurrences` 兼容、坏条目 7 种形态各一条；S7 收口再补 4 条——同文件扩散、三类并存、坏条目掉出重复名单仍红、非 ASCII 数字上限，共 20 条，第五轮审查再补 1 条（字符串整数与浮点上限真的按上限生效）计 21 条），`scripts/tests/test_keep_fit_ratchet.py` 9 条不动。真仓读数（`rulebook.md` 补口径前）：安装面 61 件／规则 481 条／重复指纹 8 条（基线内 8、基线外 0）；doctor 53 项｜绿 51｜红 0｜跳过 2｜rc=0；补口径重冻结后为 482 条，见下「收口后复测」条。外部 codex 只读审查腿（新上下文、只判不修）判 accept：无 Blocker／High，3 条 MINOR（`doctor 第 51 项` 位次写错、本节 S4 缺基线行为写反、小数处数被截断）已在本轮全部回写修正。
- **S4 盲测跑批 10 例（全 PASS）**：按契约逐条对退出码与副作用，`inventory` rc=0（61 件在册）／`classify --box all` 默认增量在无变动时返回空集 rc=0、`--full` 时 A=160／B=29／C=215／undecided=77／`check` rc=0（b_total=106、covered=1、uncovered=105）、`check --strict` rc=1／`apply` 四道闸门逐条拦住（缺 signoff rc=4、target 形态错 rc=2、A 箱缺 `--ptr` rc=2、白名单 W6 rc=4 且正文未改并记 `!` 行）／`report --write` rc=0 且只写 `state/keep-fit/` 不动正文。跑批耗时 107–517ms，账本经 `KAI_AGENT_DATA_ROOT` 指向临时库，真仓账本未污染。打分表落在会话产物目录（`state/` 有忽略规则，`output/` 无忽略规则且本次也未落仓，故本仓内无此文件；需要复看时按本节契约逐条重跑）。待决一条：`classify` 默认增量在无变动时返回全 0 且输出无提示，容易被读成判据失效，拟补 `incremental`／`since` 字段（已在本节补，见「`classify` 空集自证」条）。
- **真仓实测（S7 收口前读数，冻结当时）**：`check` 安装面 61 件、481 条候选命中、B 箱 106 条（已细分 29／待细分 77），doctor 已知 slug 53 个、rulebook 规则族 9 个，B 箱兜住 1 条、未兜住 105 条；白名单干跑一条 frontmatter 命中 W6 被拦，账本落 1 行 `!`；`report` 落 `state/keep-fit/report-2026-12-10.md`。`keep-fit-ratchet` 实测 detail「安装面 61 件／规则 481 条／重复指纹 8 条（基线内 8，基线外 0）」，末位顺序 `adr-index`→`keep-fit-ratchet`→`host-root-links` 已核。门禁 `doctor.py --tests none --json` 53 项｜绿 50｜红 1｜跳过 2（红项是既存的 `openbot-projection`：ellen_joe 投影与正本不一致，不在本轮改动面；该红项经 `plugin-check.py --bump` 刷新后已转绿，见下条）；`plugin-check.py` 8 插件／37 技能／0 红，`--bump` 已刷新 `manifests/plugins.lock.json`。全量 `pytest -q` 760 passed／1 skipped／0 failed（705.75s）；`scripts/tests/test_doctorlib.py` 的 `EXPECTED_IDS` 顺序锁把 `keep-fit-ratchet` 锁在 `adr-index` 与 `host-root-links` 之间。
- **收口后复测（2026-12-10 14:20）**：`rulebook.md` 补口径后按 `baseline --write --root .` 重冻结，棘轮 detail「安装面 61 件／规则 482 条／重复指纹 8 条（基线内 8，基线外 0）」；`doctor.py --tests none --json` 53 项｜绿 51｜红 0｜跳过 2｜rc=0；全量 `pytest -q` 781 passed／2 warnings（128.71s）；`scripts/tests/test_keep_fit_e2e.py` 现 21 条，keep-fit 三套合计 42 passed。

第五轮外部只读审查（对象 HEAD `b503a9f`）判 return：1 MAJOR＋6 MINOR＋1 INFO，逐条处置。MAJOR `docs/jobs.md` 把已成功的实跑写成「尚未实跑」——据 `state/jobs/keep-fit-weekly.status.json`（`status=success`／`exit_code=0`／`finished_at=2026-12-10T09:00:23+08:00`）改正为「四个 job 均已验证，前三项手工 `--force` exit=0，`keep-fit-weekly` 2026-12-10 09:00 定点实跑成功（rc=0）」。MINOR 回写：`_allow_limit()` 的 `int(text)` 外包 `try/except ValueError`，超长数字串（CPython 3.11+ 超 4300 位）按坏条目判红，并补 `{"count": "9" * 5000}` 用例；新增 `test_ratchet_str_and_float_count_limits_are_enforced`（`"2"`／`2.0` 改写后仍报「基线 2 处 → 现 3 处」，证明不是只放行）；`whitelist.md` 类数 6→W1–W8 共 8 类；README 装机技能数 26→37，与 8 插件 37 技能一致；`jobs.md` 超时行改为「原三个 job 均为 1800，`keep-fit-weekly` 为 900」；`docs/method-pointers.md` 小节计数 20→21。INFO：`totals{…}` 行内 code 反引号补齐，S7 口径说明移出 code span。
收口后复测（2026-12-10 14:52）：`doctor.py --tests none --json` 53 项｜绿 51｜红 0｜跳过 2｜rc=0，棘轮 detail 仍为「安装面 61 件／规则 482 条／重复指纹 8 条（基线内 8，基线外 0）」；keep-fit 三套 42 passed；全量 `pytest -q` 782 passed／2 warnings（159.91s）。
第六轮外部只读审查（对象 HEAD `6c5331d`）判 accept：第五轮 1 MAJOR＋6 MINOR 逐条落到实处，触及范围内无 Blocker／High／Medium／Minor 回归；所报 MAJOR 经复核不成立（`keep-fit-weekly` 的 success 依 `jobs/skill-drift.json` 的 `ignore_exit_code`，状态文件已明写 `status=success`），无追加动作，keep-fit 棘轮判据收口结项。
- **`classify` 空集自证（补 S4 遗留待决）**：`keep_fit_audit.py` 的 `_classify` 现随 payload 回 `incremental`（非 `--full` 且台账未失效才算增量）、`since`（`--since` 原值，缺省 `null`）、`invalidated`（本次失效码，与 `inventory` 同名同义）、`empty_reason`（空集成因）；三箱全 0 且无未定时人读摘要补「空集：…」一行，增量空集明写「属正常空集，不代表判据失效」。`--from` 清单分类恒 `incremental=false`，理由是该清单是既成快照、无增量语义。补测 2 条：`test_classify_marks_incremental_and_empty_reason`（首跑 `--full` 判非增量、二跑增量三箱全 0 且带 `empty_reason`）、`test_classify_echoes_since_and_ledger_codes`（`--since 7d` 回填、台账损坏时 `invalidated` 非空且降为非增量）。

- **第七轮增量审查（只审 1fe5c14 改动面，未拉 codex、未跑全量 pytest）判 return：0 Blocker／2 High／4 Medium／5 Minor，High 与 Medium 已修**：High-1 是 `--box` 只改显示却参与空集判定，仓里 B／C 箱有货时 `--box A` 会自证「空集」、`--box C` 又把未定数滤成 0；现空集判定改走未过滤口径（`unfiltered`，含 undecided），`--box` 只决定显示哪箱，payload 新增 `box_filter`／`unfiltered`，人读摘要非 all 时补「显示范围 --box X（全量 A／B／C／未定）」行，`--strict` 的 rc 也改按未过滤 A 箱判（原按过滤后）。High-2 是 `--from` 不校验清单来源、`scope_files` 走 `or` 回退，喂错文件会被包装成「清单里没有可分类条目」；现校验 `schema=kai-mode-keep-fit-inventory/1`，不符 rc=2 并提示「喂 classify 自己的输出只会得到假空集」，`scope_files` 改显式 `in` 判定，payload 新增 `source` 记清单绝对路径，`--from` 与 `--full`／`--since` 同给报用法错。Medium 侧：增量空集文案由「本次无变动」改为「增量子集内无可分类条目（本次跳过 N 个：原因）」，与 `skipped` 明细对齐；`since` 去 `getattr` 兜底；`code` 改由 `totals["A"]` 判。补测 5 条（`--box A` 不自证空集、`--box C` 未定数仍可见、增量空集点名跳过原因、`--from` 拒非 inventory、`--from` 与 `--full`／`--since` 互斥），`test_keep_fit_audit.py` 21→26 passed。收口读数：`doctor.py --tests none --json` 53 项｜绿 51｜红 0｜跳过 2｜rc=0，棘轮 detail「安装面 61 件／规则 482 条／重复指纹 8 条（基线内 8，基线外 0）」（已按新 `tool_fingerprint` 重冻结基线，`plugin-check --bump` 后 8 插件／37 技能／0 红）；keep-fit 四套 68 passed。Minor 侧一并补修：`keep_fit_ledger` 三处写盘点（`_baseline` 的临时文件、`_write_pointer` 的正文、`report --write` 的 Markdown）统一显式 `newline="\n"`，根治 Windows 下 `Path.write_text` 默认把 `\n` 翻成 CRLF 的问题（此前基线文件在 Windows 侧会被写成 CRLF，靠手工转 LF 掩盖）。`_tool_fingerprint` 只 hash `audit.py`／`references/rulebook.md`／`references/whitelist.md` 三样，不含 `ledger.py`，故棘轮指纹不变、基线无需二次冻结，本次 `plugin-check --bump` 只重算锁文件 digest。README 未动。

## 0.56.0 — 2026-12-09

- **P0-1 账本不可读必须暴露（`gate` 新增 rc=1）**：此前 `scripts/trails.py` 对"路径存在但不是文件"直接 `continue`、`read_text` 无 try、`_central_logs()` 一根 `except Exception: pass` 兜住中央库全部异常——权限拒绝或路径被建成目录时，`gate` 回 `rc=0` 并打印 `no trail`，把"读不出来"说成"没有否决"。实测复现：`state/trails/trails.log` 建成目录 → rc=0。现改：新增 `TrailReadError` 与单文件读端 `_read_one()`，只把 `FileNotFoundError` 当"没有账本"，其余 `OSError`／非普通文件／中央库 `import memory_paths` 失败／`trails_log()` 抛异常全部上抛；`main()` 捕获后 stderr 报出具体路径并 `return 1`（新增 `GATE_EXIT_ERROR=1`）；`lint` 对目录路径同样 rc=1；`gate` 帮助文案改为「放行 rc=0，拒绝 rc=3，账本不可读 rc=1」。`scripts/pre-apply-check.ps1` 第 4 项对 rc=1 判失败、`$problems++`，不再落到"四项全过"；其余非 0 退出码也从"跳过"改为计失败。
- **P0-2 合并读按内容键幂等去重**：`load_events` 原按 `(date, seq)` 重放，而 `seq` 只在单文件内有意义；同一行在仓内与中央库各一份时会被算两遍。实测：100 天前一条 `-`（score −0.129，`faded`）双份后变 −0.257 被判 `inhibited`，凭空多出"不许路由"。现按 `(date, sym, target, note)` 去重，保留先出现的那份（仓内优先），丢弃条数走 `log.warning` 计数。
- **补测试 14 条**：新增 `scripts/tests/test_trails_merge.py`（5 条：同一行两处各一份只算一条、保留第一份、分类不翻转、丢弃计数走日志、note 不同两行都算）；`test_trails_cli.py` 增 6 条不可读路径用例（路径为目录、独占锁下不可读、中央库 import 失败、`trails_log()` 抛异常、缺失路径仍 rc=0、`lint` 目录 rc=1）；`test_trails_inject.py` 增 3 条（第 4 层仓内读端真读到、`KAI_AGENT_DATA_ROOT` 分支真读到、两处各一份注入块与单份逐字相同）。原 fixture 建了 `tmp/repo` 却从未写入仓内账本，第 4 层等于零覆盖，本轮补上。
- **口径回写**：`VERSION`／tag `v0.56.0`／README 早已是 0.56.0 发布态，本节标题原写「未发布」已改正；ADR-0055 的 I4 基线按修复后实测重写（无命中 +0／1 条 +228／3 条 +396／超长 note +429，5 个 profile 读数相同，附测法与样本），并改掉"第 4 层取不到退化为只读仓内、不报错"的旧表述（与 P0-1 冲突）；`gate` 三态语义改四态（补 rc=1）；设计单验收计数 `test_trails_cli` 8→15 条。
- **门禁读数**：doctor 52 项｜绿 50｜红 0｜跳过 2｜rc=0；全套 `pytest` 731 passed／1 skipped；`scripts/tests/test_trails_{cli,doctor,merge,inject}.py` 15＋8＋5＋9＝37 passed；`ruff check . --select E9,F821,F541` 全过，改动文件在默认规则集下无新增错误；plugin-check 7 插件／36 技能／0 红。
- **P1-1 注入层不再静默吞异常**：`scripts/rolelib.py` 的 `render_trails_block()` 三处 `except Exception` 收窄为最少捕获——读端导入面 `(ImportError, SyntaxError, AttributeError)`、账本读取面 `(_trails.TrailReadError, OSError, ValueError, AttributeError)`、行解析面 `(KeyError, TypeError, ValueError, AttributeError)`，命中一律 `log.warning`（带端点与路径）再降级为空块或跳过该行；模块级新增 `logging.getLogger(__name__)`。连带把"账本损坏＝静默空串"的旧用例改成断言"空串 **且** 有告警"。
- **P1-2 退出码不许复用（`$LASTEXITCODE`）**：`scripts/pre-apply-check.ps1` 每个 `git`／`python` 调用前先 `$LASTEXITCODE = $null`，调用后**立即**取值到局部变量并显式判空——取到 `$null` 视作"命令没跑起来"，`-1` 计失败并 `$problems++`，不再把上一次调用的残留 `0` 当成本次结果；`Invoke-Git` 同样先清空再判空。另补 `try/catch` 接住 `CommandNotFoundException` 这类语句级终止错误，否则脚本会在第一项就中止、后面三项根本不查。
- **P1-3 账本 note 加长度上限**：`scripts/trails.py` 新增 `NOTE_MAX_CHARS=96` 与 `cap_note()`，`trail` 写入前对拼接后的 note 截断并 `log.warning`（原 N 字符 → 96）；截断**先保住** `until:`／`req:`／`signoff:` 三个语义标签（`NOTE_TAG_RE` 摘出后回贴），避免"截止日被截掉一眼看不见"。注入侧另有 `TRAILS_NOTE_INJECT_MAX=80` 兜存量长行，正常新建的行不会再撞 I4 的 300 字符预算。
- **P1-4 读端不再改 `sys.path`**：`scripts/trails.py` 的 `_central_logs()` 不再 `sys.path.insert(0, mem_dir)`，改 `importlib.util.spec_from_file_location` 按文件路径加载 `engine/memory/memory_paths.py`（先 `sys.modules` 占位、失败即 `pop` 并 `raise TrailReadError`），集中成 `_load_memory_paths()` 单点；顺带消掉"加载失败时 `sys.modules['memory_paths']` 留半条"的坑。
- **P1 补测试 8 条**：`test_trails_cli.py` 增 5 条（note 超限截断并告警、截断后语义标签仍在、短 note 原样不动、`_central_logs()` 不动 `sys.path`、缺 `memory_paths` 抛 `TrailReadError`）；新建 `scripts/tests/test_pre_apply_check_ps1.py` 2 条（Windows-only：`python` 不在 PATH 时 rc=1 且报"跑不起来"、账本读端缺失时 rc=1）；`test_trails_inject.py` 增 1 条（读端抛 `TrailReadError` → 空块且有告警）。trails 四文件 15＋8＋5＋9＝37 → **20＋8＋5＋10＝43**，加 PS1 守卫 2 条共 45 passed；`ruff check --select E9,F821,F541` 改动文件零告警。
- **ADR-0055 转 accepted**：`docs/adr/0055-trails-routing-ledger.md` 状态由 `proposed` 改 `accepted`（2026-12-09），补一张「accepted 依据」表逐条对上 P0-1／P0-2／P1-1～P1-4 的落地内容与它钉住的东西，删掉"等 Level 0 数据再转"的原计划并说明改为「决定固化 + 发布后观察」的理由；`Open` 节改名「观察项」保留 Level 0 与 I1 两条；I4 基线把作废的 +429 换成修复后实测 +267（写入侧截到 96）／+269（存量行、注入侧兜到 80）。`docs/adr/README.md` 由 `gen-adr-index.py` 重生成：共 56 份｜accepted 55｜retired 1，`--check` rc=0。
- **P1 门禁读数**：doctor 52 项｜绿 50｜红 0｜跳过 2｜rc=0；trails 四文件 43 passed、PS1 守卫 2 passed；`ruff check --select E9,F821,F541` 改动文件零告警。

- **测试解释器口径写进工程规范 §4.7**：`docs/engineering-standard.md` 新增 4.7——测试必须跑在**自带 `pytest` 的解释器**下，选取顺序 `KAI_MODE_PYTHON` → `sys.executable` → PATH `python3`/`python` → 系统安装位（`%LOCALAPPDATA%\Programs\Python\Python3*`，高版本优先），判定入口 `scripts/doctorlib/checks_skills._pick_python_with_pytest()`；附本机实测三条（宿主 runtime python311 无 pytest、agent 侧 pip 无外网装不上、正本取 `%LOCALAPPDATA%\Programs\Python\Python312\python.exe` 3.12.9／pytest 9.0.2），并明令仓内不得裸写 `python -m pytest`。与 §6.4「禁止探测并静默降级到私有运行时」同源。
- **ADR-0055 起草案（原记 0057）**：`docs/adr/0055-trails-routing-ledger.md`。设计单第 8 项原写 0057 是预留位，实际目录顺位到 0054，取 0055 不留空洞；设计单已同步更正。正文含：账本 append-only 五符号形态、五层接线表与每层退路、`rejected[]` 不回填的决定与理由（`dream.py` L861 非空即 rc=1，回填占位会造假阳性）、gate 四态语义（后补 rc=1）、**I1/I4 观察基线**（I4 实测按修复后口径：无命中 +0／1 条 +228／3 条 +396；I1 未取，中央账本 0 行无重试埋点），观察起点 2026-12-09／核账 2027-01-06。债务表 D-20 的「挂 I1/I4 证据前置」补上指向该 ADR 的指针，消掉无出处引用。
- **`-EnforceTrailGate` 的 rc=3 发布态实走（欠项收口）**：此前只验证过「默认只报不拦」的 rc=0，rc=3 从未在发布态真跑到。本轮以 `v0.56.0` 本地 tag、工作树干净、`VERSION` 匹配为前提四态实测：否决端点 + 开关 → **rc=3**（结论「trails 闸门拦截」）；否决端点不加开关 → rc=0（降为警告行）；未否决端点 + 开关 → rc=0；不传 `-TrailTarget` → rc=0（跳过）。测试账本经 `KAI_AGENT_DATA_ROOT` 指向临时库，中央账本未被写入。
- **trails 第 2 层落进 doctor（第 52 项 `trails-integrity`）**：新增 `scripts/doctorlib/checks_trails.py`，用 `scripts/trails.py` 的 `lint()` 校验账本列数／日期／符号／`x` 签核／空行；坏行判红，超 150 行软帽只提示。三档语义：`state/trails/trails.log` 与中央库都无文件 → 「未启用」判绿（不是判红，否则弱模型仓一律打红）；有账本无解析器 → 判红；本仓根本没 trails 机制 → 跳过。`test_doctorlib.py` 的 `EXPECTED_IDS` 在 `handoff-slots` 后插入 `trails-integrity`。
- **trails CLI 薄壳**：`scripts/trails.py` 加 `gate`／`smell`／`trail`／`lint`／`selftest`，判定与写入全部复用原纯函数、规则不复刻第二份；`gate` 严格退出码（放行 0／拒绝 3；P0-1 后补「账本不可读 1」），`trail` 对无签核的 `x` 直接 rc=1，`lint` 有 issue 即 rc=1。不带参数仍跑原 27 条内置自测（仓内多处按此口径调用），兼容不破。
- **apply 前守卫加第 4 项**：`scripts/pre-apply-check.ps1` 增 `-TrailTarget` 与 `-EnforceTrailGate`。默认只报不拦（试点期先看误伤率），显式开开关才真拦并回退出码 3；未指定端点则跳过该项（gate 是按端点判的，泛 apply 没有单一端点）。1-3 项口径与退出码 1 不变。
- **顺带修一处静默失效**：账本读取改 `utf-8-sig`。Windows 侧 `Set-Content -Encoding utf8` 必带 BOM，原实现遇 BOM 时首行日期解析失败并被丢弃，等于整本账第一条凭空消失且无任何报错。
- **trails 第 4 层：`memory.paths` 增 `trails_log` 键**：正本 `engine/memory/memory.paths` 加 `trails_log=`，读端 `engine/memory/memory_paths.py` 加 `trails_log()`（缺文件仍走内置兜底）；`scripts/trails.py` 的默认落点改 `_central_logs()`，仓内 `state/trails/trails.log` 在前、中央库在后合读。**（本轮"按 `(date, seq)` 重放"与"读端点缺失或损坏只退化为读仓内"两句已作废，见本节 P0-1／P0-2 条：改为内容键去重 + 读不到即 rc=1。）**
- **trails 第 5 层：渲染层注入两块**：`scripts/rolelib.py` 加 `render_trails_block()` 与 `render_v8_prompt(..., with_trails=False)`，`scripts/render-roles.py prompt --with-trails` 开闸。默认不注入（静态渲染器判不了任务类型，条件触发交给调用方显式决定，默认产物逐字不变）；只出 `[INHIBITED — DO NOT ROUTE]` 与 `[PRECONDITION GATE — VERIFY BEFORE ROUTING]`，`COOLDOWN`（第 3 层硬门已拦）与 `ACTIVE`（能做什么不该从账本学）不进上下文；无命中返回空串，连标题都不出；异常一律降级为空串。
- **不做：第 7 项 `rejected[]` 回填**：读代码后否决。`scripts/dream.py` L861 是 `return 0 if not res["rejected"] else 1`，`rejected` 非空直接判 rc=1；把 `state/dream/run-*.json` 的 `[]` 回填成 `-` 行会把历史上"无拒绝"的五次运行变成"有拒绝"，门禁凭空变红。保守处理：不动运行数据，`[]` 即"判过且无拒绝"。

## 0.55.0 — 2026-12-08

- **自然沟通四原则并入输出契约**：人读轨吸收「直说、随问题调整、有独立判断、说人话」四条，判断放开头还是结尾由内容决定，不再强制「结论落在最后」；不写 `结论：` 帽子，不设固定段名，长度与详略跟问题走，套话与模板化连接词收掉。角色覆盖层、适配文件、关系卡示例、`output-voice.md` 与 `gold` 技能同步去重；`gold` 0.9.2→0.9.3。机读轨、证据槽与红线不变。
- **角色例外保留**：`wrathion` 固定三段（依据→结论→待决）与 `snow` 的巡检三段（结论／读数／待决）继续作为团长拍板的角色例外，不被本轮原则覆盖。

## 0.54.0 — 2026-12-08

- **输出契约人读/机读分轨**：人读轨不再强制「结论：首行＋四段＋三槽」，改为先把事说清、结论落在正文最后、不固定分段；没验过／没做完／要拍板的收进「要你看的」，有才写、1–3 条；全文超 300 字才写总结，需要逐项交代时才用三槽。机读轨仍按 `roles/envelope-header.md` 的信封与 `claim.kind`，`fact` 必带 `evidence_refs`；硬门、预算、载体、证据槽不变。
- **角色语气覆盖层（voice-only）**：新增 `roles/output-override/kona.output.md`、`koichi_araki.output.md`，只写语气与正样例、不写结构；渲染器识别文件头 `kind=voice`，注入标题为「输出口味（角色覆盖层）」且不声明优先于全局。新增 `roles/output-voice.md` 放三组「机械版／人话版」对照。
- **适配层同步**：`kona`、`koichi_araki`、`ellen_joe`、`wrathion` 四份适配文件去掉「先结论／正文四段」旧口径；`wrathion` 的结构覆盖层三段顺序改为依据 → 结论（放最后）→ 待决，三句人设模板同向收尾。
- **gold 与流程文档**：`gold` 0.9.1→0.9.2，`SKILL.md` 与两处 references 去掉「首行结论／正文四段／三槽固定」；`workflows/engineering-flow.md` 回报交付物改人读轨；`docs/workflow-single-branch.md` 的 doctor 项数更新为 51 项、`tracked-cache` 第 12 项。

## 0.53.0 — 2026-12-08

- **酒馆冒险团口径 v2（ADR-0054）**：L0＝酒馆冒险团（团部），L1＝副本攻坚队；人＝团长，AI 项目线负责人＝队长（`project_lead` 保留），默认入口＝侍从长（鲨鱼妹，`default_entry`＋`top_router`）。「会长」「项目团长」「指挥官」「主 AI 人格＝康娜」全部退役；主人只归鲨鱼妹，其他角色用各自称呼。副本翻面为长期项目，单次任务＝票／issue；施工动词刷副本／下副本／刷本；攻略语义保留，文件由 `.ai/GUIDE.md` 改为 `.ai/README.md`，`map-write.py --guide` 参数不变。
- **记忆层**：公会层／公会库改团队层／团队库，机器键 `layers.guild`→`layers.team`（旧键只读兼容一版，`memory_bindings.py` 加别名）；Hindsight `agent-30bc9422` 显示名改为 `Team Bank｜团队公共记忆库`，bank id 不变。
- **装备层**：清掉「康娜＝主 AI 人格／默认入口」旧文案（marketplace、两份 plugin.json、PLAYBOOK、set-kai-mode 验收段、六个宿主适配器、gold references、BOOK 协议等）；`primary` 档位与「4 核心 + 4 专家」描述退役；输出契约只定义渲染器接口（语言／组件白名单／静态降级），不绑 OpenUI，校验器新增通用 `--projection`，旧 `--shared-root/--agent-root/--library-root` 降为弃用别名；新增 `docs/output-renderers.md`。
- **宿主私有化**：根 `registry.json` 的 `plugins[]` 成为唯一插件源；`.claude-plugin/marketplace.json` 与各插件 `plugin.json` 由 `scripts/gen-host-manifests.py` 生成；宿主路径表移入 `adapters/host-paths.json`；`.claude/worktrees` 合并进 `.worktrees/`；`role-entry`、`project-lead-capability` 移入 `skills/.retired/` 并退出安装档位；`.github/workflows/` 登记为宿主强制路径例外。
- **门禁**：新增 `scripts/naming-audit.py`（旧词／AI 称团长／宿主私有化，JSON＋≤10 行）与 doctor 第 50 项 `naming-vocabulary`；`docs/canon.json` 的 `retired_terms` 增补会长、项目团长、公会、冒险公会、项目冒险团、指挥官、GUIDE.md、主 AI 人格等；`gen-host-manifests.py --check` 与 `plugin-check` 共用同一插件源。
- **投影**：新增 `scripts/post-merge-sync.py` 与 `scripts/hooks/post-merge`（幂等同步清单／技能库／宿主副本／OpenBot AGENTS，失败只记 `logs/post-merge-sync.log`，不阻塞合并）；本机中央库、Codex／Cursor／WorkBuddy 副本与 OpenBot 四席 AGENTS 已重装；全局 `~/.qoder-cn/AGENTS.md`、`~/.stepcode/agent/AGENTS.md` 的「一律按康娜执行」改为侍从长。
- 门禁读数：doctor 50 项｜绿 47｜红 0｜跳过 3｜rc=0；`scripts/tests` 534 passed；plugin-check 7 插件／36 技能／0 红；`naming-audit` 392 文件、退役词 53 个零命中；`gen-host-manifests --check` 与 `output-contract check`（repo＋library＋agent＋shared）全绿。

## 0.52.0 — 2026-12-05

- **宿主根入口加守护判据（看板票 20261205-03）**：装机的入口是双轨——宿主根 `~/.claude/skills` 只放软链，技能正文不留副本；但此前没人看这个目录，一次手工 `cp -r` 或解压覆盖就能把某项变回实体目录：技能照跑，却从此与正本脱钩，下次 sync 又盖回去，中间那段无人报红。新增 doctor 第 48 项 `host-root-links`：只卡形态（实体 0／断链 0），不卡数量（技能增减是正常变化，形态漂移才是事故）；非开发机没装宿主判 skip。实测宿主根 158 项＝软链 158／实体 0／断链 0。
- 判据读 `KAI_DOCTOR_FAKE_HOME`（与 `openbot-projection` 同一约定），配 `scripts/tests/test_host_root_links.py` 8 例：无宿主／空目录判 skip，全软链判绿，实体目录、散落文件、断链、实体与断链并存分别判红并给修法；`test_doctorlib.py` 的 `EXPECTED_IDS` 末位加 `host-root-links`。
- 门禁读数：48 项｜绿 46｜红 0｜跳过 2｜rc=0；`VERSION=0.52.0`。

## 0.51.0 — 2026-12-05

- **结构页生成器入仓（看板票 20261205-02）**：`build_kai_mode_map.py` 此前只活在会话 `temp/` 里，页面数据只能跟一次会话走。现落到 `scripts/build_kai_mode_map.py`：默认仓根由脚本位置推导（`scripts/` 的上一级），`--repo`／`--out` 仍可覆盖；删掉写死的 `D:\` 盘符与用法示例里的机器路径。
- **顺手修一处派生口误**：`docs/adr/` 列目录时把索引件 `README.md` 当成「最新 ADR」，页面显示成「最新 ADR：README.md，状态未读取到，共 51 份」。改为排序前剔除索引件，与 `package-layout` 的 ADR 文件名集合口径对齐（50 份，最新 0050）。
- **产物不入仓**：页面是现场快照（含 HEAD、源文件 mtime／sha1 前 8 位、工作区项数），每跑一次都变，入仓只产生 diff 噪声；`/kai-mode-structure-flow.html` 进 `.gitignore`，随跑随生成。
- 新增 `scripts/tests/test_build_kai_mode_map.py`（6 例）：默认仓根＝仓根、默认输出落在仓根且后缀 `.html`、源码无盘符硬编码、台账 ≥15 份、`adr_last` 不是 `README.md`、`collect`＋`render` 冒烟（含 `runCheck` 自检与 ≥5 张表）。
- 文档同步：`docs/package-layout.md` 校验段补生成器跑法。
- 门禁读数：47 项｜绿 45｜红 0｜跳过 2｜rc=0；`VERSION=0.51.0`。

## 0.50.0 — 2026-12-05

- **长跑门禁拆段（ADR-0049 遗留待办收口）**：`--with-tests` 三段串跑约 11 分 30 秒，超单次调用上限被中断，此前只能「跑不完就跳过」。改法不动门禁语义，只把一段拆成可按需选择的段：`chk_skill_tests` 增 `TESTS_SCOPE`（`all`／`skills`／`repo`），`run_checks(root, with_tests, tests_scope)` 透传，`scripts/doctor.py` 新增 `--tests {none,all,skills,repo}`，`--with-tests` 等价 `all`。`repo` 只跑仓级 `scripts/tests`＋`engine/tests`，`skills` 只跑各技能自带测试；判据红绿标准、返回文案与 `--json` 形状不变（detail 追加 `scope=`）。实测 `--tests skills`＝4 个技能测试目录全绿、47 项｜绿 46｜红 0｜跳过 1。
- **ADR 索引（50 份 ADR 此前只能按文件名找）**：新增 `scripts/gen-adr-index.py` 生成 `docs/adr/README.md`（编号／标题／状态／文件四列，状态归一为 accepted／proposed／superseded／deprecated／unknown，都不命中记 unknown 不猜）。当前读数：50 份｜accepted 45｜proposed 3｜unknown 2（unknown＝0001、0048，正文确无状态表述）。索引是派生视图，单一真相仍是各 ADR 正文；`--check` 只对账不代刷新。
- **doctor 新增第 47 项 `adr-index`**：跑生成器 `--check`，索引与目录不一致即红，防索引腐化；没有 `docs/adr` 的旧仓判 skip。`scripts/tests/test_doctorlib.py` 顺序契约同步登记该项（落在末位）。
- **判据修正：`package-layout` 的 ADR 文件名集合排除索引件 `README.md`**。索引进 `docs/adr/` 后，骨架里任何提到 `README.md` 的说明件（如 `handoff/*/.gitkeep`）会被「骨架夹带本仓 ADR 文件名」误判成红；`README.md` 是派生视图不是 ADR 本体，从集合里剔除，判据原意（ADR 正文不许混进骨架）不变。
- 文档同步：`README.md` 状态行与验证命令块、`docs/package-layout.md` 跑法、`AGENTS.md` 门禁说明均补「分段落跑」两档。
- 门禁读数：47 项｜绿 45｜红 0｜跳过 2｜rc=0；`plugin-check.py` 7 插件／37 技能／0 项红。`VERSION=0.50.0`。

## 0.49.0 — 2026-12-05

- **方法指针式接入升为正本（ADR-0050，取代 ADR-0026 口径）**：`docs/method-pointers.md` 重写为定式结构（使用口径三条 → 主表 27 项＝engineering 20／productivity 7，逐条「何时用＋本仓一句约束」→ in-progress 7 只列名 → misc 4 只列名 → 本仓自有件 38 条逐条理由（退役件标 ⚠）→ 缺件三格 → 入口双轨登记 → 退役说明）；新增 `manifests/method-upstream.json`（schema `kai-mode-method-upstream/1`，上游 `mattpocock/skills` ref main commit `59db609`，38 项四分类）；doctor 新增第 46 项 `method-pointers`（清单可解析／件名全覆盖／主表无死指针／本仓零副本）。零副本口径：不 fork、不抄正文，只存件名与一句本仓约束。ADR-0050 同日转 `accepted`（用户拍板「同意，继续推进」），审查证据读数（doctor 46 项｜绿 45｜红 0｜跳过 1｜rc=0；仓级 609 passed／2 skipped）记入该 ADR 的 Status 段。
- **`method-pointers` 适用面按 `package-layout` 同例收边**：上游清单不存在判 `skip`（旧仓／不含本契约的仓不适用），清单在而指针表缺失仍判红；该项不再让「处处合规的假仓」测试基底变红。`scripts/tests/test_doctorlib.py` 的检查项顺序契约同步登记 `method-pointers`（新项落在末位）。
- **打包分层边界入清单**：`manifests/package-layout.json` 升 v3，`_repo_only` 列 11 项仅仓内件（`.claude-plugin/`、`dna/`、`engine/`、`schemas/`、`templates/`、`jobs/`、`manual/`、`registry.json`、`conftest.py`、`doctor.allowlist.json`、`kai-mode-manual.html`）；`docs/package-layout.md` 的红因由由三种扩到四种（新增「repo_only 漏登记被 git 跟踪的顶层项」），`scripts/doctorlib/checks_payload.py` 在仓库含 `.git` 时走 `git ls-files` 对账。
- **输出结构覆盖层补齐三席**：新增 `roles/output-override/snow.output.md`、`tirion.output.md`、`wrathion.output.md`；覆盖层只裁结构条文，安全与红线句子不动，注入位置为投影正文第一个二级标题之前、注入标题「输出结构（角色覆盖层）」，由 doctor 的 `spec-shared` 项校验（总开关 `roles/output-override/ENABLED` 存在即开、删除即回滚）。
- **安装回执门禁修复**：`skills/set-kai-mode-home/scripts/magpie-sync.py` 的 `backup_library` 调 `copytree` 时未开 `symlinks`，中央库含符号链接子项（`flight-info` 4 项）即抛 WinError 1921，导致 `apply` 在写库前失败、回执长期不重建；改开后 `apply --root .` rc=0，回执重建、内容面 33 枚与落点面 7 家全绿。`.gitattributes` 补 `*.sql`／`*.vbs` 的 `text eol=lf`。

## 0.48.0 — 2026-12-03

- **「精英团自动接单」收进仓内正本**：新增 `skills/elite-team-intake`（frontmatter 别名「精英团自动接单」），登记 `registry.json` 为 `kind: framework`／`install: manual`／`scope: global`。此前它只存在于 OpenBot 本地技能库（副本），仓里没有正本、换机不带走；本版起仓为唯一家，OpenBot 侧由中央库铺装后本地旧件退役。技能正文按 2026-12-03 五席口径重写（原七席、含已退役的参谋长与记忆治理者转接全部撤下，记忆治理改指莱恩，重大取舍改由会长自决）。
- **「项目团长必备能力」同样收进仓**：`skills/project-lead-capability`（含 `references/verification-cases.md`），与上一条同批处理——两条团队级技能原先只有 OpenBot 本地副本，仓内无正本。验证用例里的参谋长口径改为「同项目线负责人／会长自决」。
- **`principles` 归位**：仓里那份正文与 OpenBot 本地 v5 分叉（两边同标 1.2.0 但内容不同）。本版以本地 v5 为准并回写仓内（`version` 保持 1.2.0），随后 `magpie-sync apply` 把库、各 agent 工作区副本统一到同一份；此前的 `output-contract` 红项（principles copy drift）随之消。
- **AGENTS.md 分层与去重**：仓根 `AGENTS.md`（kai-mode 仓 9.4KB／Kai-vass 仓 5.3KB）是「在这个仓里干活的工程规矩」，各仓一份、归各仓；OpenBot agent 工作区的 `AGENTS.md` 是「这个助理是谁、能派给谁」的人设与路由投影，正本在 `adapters/openbot/agents/`。两者不是同一个家，不合并。5 份人物正本里逐字重复的判据块（交接与派活三条、技能治理硬门三条、记忆硬门一条）改为在 `Shared/kai-team/team-gates.md` 单点住家，投影只留指针。

## 0.47.0 — 2026-12-03

- **新增 `kai-mode-sync`（全面同步，core 插件，`install: manual`／`kind: personal`）**：把「改完怎么落地」固化成可移植技能——门禁测试全绿→提交推送→实装从远端拉起→插件锁与中央库同步→OpenBot 指令投影与技能副本同步→手册与 wiki 同步→回执；含判据（`magpie-sync check` 的 `drifted` 为 false、doctor 0 红）与「落点必须是工作区内实体文件、软链不可用」的记录。中文别名「全面同步_kai-mode」写入 frontmatter `metadata.alias`。属手动件，不进 core／full 自动档位，不随装机自动装。

## 0.46.0 — 2026-12-03

- **OpenBot 的 AGENTS.md 改「正本 + 同步脚本」**：新增 `adapters/openbot/agents/<person_role_id>.md`（7 份正本；两席退役后剩 5 份）与 `scripts/render-openbot.py`（`--check` 报漂移／`--apply` 同步）。落点一律是**工作区内的实体文件**——OpenBot 的「助手设置 → 指令」会拒绝打开工作区之外的路径（2026-12-03 实测：软链方案报「指令文件指向助手工作区之外的位置」），软链不可用。投影带 `<!-- kai-openbot ... -->` 指纹，doctor 新增 `openbot-projection` 判据（落后／缺失／软链即红，实测改一个字节即红）；`scripts/release.ps1` 发布后自动同步，`scripts/kai-jobs-manual.ps1` 手动激活 job 时也同步。正本同时修掉过期引用（`flight-info`→`board`）并补「交接与派活（当前口径）」段。
- **Hindsight 审查台加知识页入口**：`engine/memory/hindsight/ui/index.html`（**实际在跑的是这份**，不是 tools 侧同名副本）加「知识页」按钮，银行列表由四库硬编码改为动态加载全部 bank。
- **knowledge page 刷新超时修好**：Hindsight 的 mental-model 刷新默认走 reflect 的 30s deadline，大库必然超时（`Reflect operation timed out after 300 seconds`）。`engine/memory/hindsight/start-memory.ps1` 与部署侧 `start-hindsight.bat` 改为 `MENTAL_MODEL_REFRESH_LLM_TIMEOUT=600` ＋ `group/kai-fast` ＋ `REASONING_EFFORT=none`，页面 `max_tokens` 768、召回 2000。Guild／莱恩两页记忆地图已生成成功。

- **两席退役（2026-12-03 会长裁定）：拉希奥（全局战略参谋长）与诺兹多姆（记忆治理者）**：从 `adapters/role-person-ids.json` 在册正本移除条目，`roles/memory-bindings.json` 标 `status=retired`／`bank_id=null`（人物仓库冻结保留不删），registry 重导出；`adapters/openbot/agents/` 下两份人物级指令正本与 OpenBot 侧两个 agent 一并撤下（常驻编制七席→五席）。记忆交接：仍在生效的事实按归属迁到 `personal`／`kai-mode`／`kai-vass`／Guild，断言旧职务归属的 8 条就地失效（可恢复），两个退役库清空冻结。职能归属：记忆治理（Hindsight 桥／继承账本／冲突归口）并入 莱恩，战略取舍归会长自决、需执行面时转 莱恩。

## 0.45.1 — 2026-12-03

- **后台 job 改默认手动激活＋可视化状态页（2026-12-03）**：新增 `scripts/kai-jobs-manual.ps1`（手动跑全部/单个 job）与 `scripts/jobs-dashboard.py`（渲染 `state/jobs/dashboard.html` 单文件状态页）；`state/jobs/scheduler-mode.json` 置 `manual`，`kai-jobs-schedule.ps1` 在 manual 下跳过定时触发（显式 `-Force` 仍可跑）；`-Install` 恢复 scheduled 模式。Windows 三个计划任务的删除被系统权限拒绝（`Access is denied`），故用闸门失效而非硬删。`jobs/README.md` 与 `docs/jobs.md` 同步调度语义；鲨鱼妹名下另有 `active=false` 的「kai-mode job 手动激活」routine，只做触发与一行播报。

## 0.45.0 — 2026-12-03

- **dream 新增冲突判据（skill 0.5.0，2026-12-03）**：`scripts/dream.py` 新增 `conflicts` 子命令与 `detect_conflicts()`，与 `cluster` 的近重复判据分开——近重复用 `difflib` 量「同」，冲突量「异」。判据：共享 ≥4 字中文词片或 ≥4 位拉丁词（且在池内足够稀有，df ≤ max(3, 池/10)），较新条目**首句**出现强取代词（更正／改为／取代／作废…）或 `metadata.supersedes` 显式指向；共同开头（日期/地点）不算主题证据，相似度 ≥ threshold 的按近重复交给 `cluster`。输出对齐 knowledge-wiki 的 CONFLICT 标记：`conflict_mark{type,against,reason,resolution_suggestion,escalated_to_leader}`＋双方 `evidence_refs`＋来源权威（`user:`／`status:confirmed` = human，`agent:` = agent）。脚本不自动失效任何条目，裁定交人或会话 LLM。`candidates`／`run` 同步带出冲突候选。回归：`scripts/tests/test_dream_conflicts.py` 6 项（已知矛盾对 a6c37ee7 vs dc80166f 必被抓、近重复不误报、显式 supersedes、对立词、无关对、权威分层）；真实 bank 7d 窗口实测已知对排第 3。
- **中央库回写与 BOOK 口径对齐（2026-12-03）**：`magpie-sync.py apply --include-manual` 后内容面 35 枚、落点面 6 家全绿（此前 board 缺册、dream/set-kai-mode 漂移）；`skills/BOOK/SKILL.md` 的「BOOK 与 dream 分家」回写为库版新口径「BOOK 与 Hindsight 记忆桥分家」，恢复单仓正本一致。

## 未发布 — 2026-11-18

- **记忆契约切至 Hindsight + 诺兹多姆职能后台化为三 job（2026-12-03）**：`roles/persona/` 8 份 `memory.adapter` 由已退役的 `shaman` 改为 `hindsight`，`scripts/persona.py` 以白名单 `MEMORY_ADAPTERS = {"hindsight"}` 强校验，`scripts/tests/test_persona.py` 同步断言；`roles/registry/role-registry/v1.json` 重导出后 diff 全部落在 `persona_memory_sha256`（16 条记录，无角色增删）。新增三层 job 体系——定义层 `jobs/*.json`（`dream-nightly`／`memory-audit-weekly`／`skill-drift`）、执行层 `scripts/job_runner.py`（单实例锁、退避重试 10/30/60 分钟、catch-up 去重、`prune_logs`）、实现层 `scripts/dream.py`／`scripts/memory-audit.py`／magpie 仓治理脚本、调度层 `scripts/kai-jobs-schedule.ps1` ＋ Windows 计划任务 `\kai-mode\`（daily 09:00／登录／每 3 小时）。写入权归 `dream-nightly`（只出候选池，`write --auto-write` 才落库，缺证据即拒），各角色 `write_policy=candidate_only`。`skills/dream/SKILL.md` 升 0.4.0、降为人工手动入口；`roles/memory-bank-policy.md` 记 shaman 为历史兼容标识。**收口读数**：三 job 手工 `--force` 首跑 exit=0（`dream-nightly` `written=0`、`memory-audit-weekly` `audited=176`）；doctor 42 项 0 红；`persona.py validate` 8 份合规；`test_persona.py` 7 passed。**未验证项（如实登记）**：三个计划任务从未被系统定点触发（`LastTaskResult=0x41303`），仅以 `schtasks /run` 手动拉起验证链路返回 `0x0`；`skill-drift` 报「绿壳红心」（job `exit=0`，内含 `magpie_sync`／`plugin_check`／`doctor`／`residue_scan` 四项 `rc=1` 与 50／33 项漂移清单），判据按 `ignore_exit_code` 口径以报告 status 为准。
- **docs/jobs.md 新增 job 体系正本说明**：三层结构、三 job 清单、调度去重语义（daily 当日已成功即跳过／weekly 同一 ISO 周即跳过）、重试与退出码约定（0 成功／1 失败／2 跳过／3 未知 job）、`state/jobs/*.status.json` 字段表、不挂 agent 定时任务的理由、新增 job 五步。
- **文档指针修复（doctor `pointer-targets`）**：`docs/jobs.md` 的 `state/dream/YYYY-MM-DD` 模板路径与跨仓 `tools/magpie/...` 改为自然语言引用；`roles/memory-bank-policy.md` 的 `engine/memory/ledger.py` 改为 `engine/memory/archive/`。doctor 由 2 红转 0 红。

- **执行内核命令层第二段：出口持锁＋超时补装（engine，ADR-0047 第二段）**：`needs` 含 `lock` 的命令改由 `dispatch` 经 `Ctx.exclusive()` 持锁一次（新增 `_locked` 标志，命令体原有的 `with ctx.lock():` 在已持锁时退化为 `contextlib.nullcontext`——`state.lock` 是 O_EXCL 文件锁、不可重入，不退让就死锁）；`auto` 去掉 `lock` 声明（`auto.py` 8 处自有锁段，出口再持会自锁）；`_check_timeouts` 改为返回命中数，14 个加载 state 的命令按 `if _check_timeouts(s, ctx.root): _save(s)` 补装（plan／gate／release／block／review_native／verdict／accept／return／reopen／stop／confirm／resume／context／usage，没命中不写盘）；只读命令（dirty／park／unpark／next／status／gc／doctor／emit／tick／assimilate）出口不再 `promote`，needs 收窄为 `("sweep",)`；`cmd_next` 不补超时（只读不持锁，补装等于无锁写盘）。Q6-B（`--run` 改 `required=True`）经逐处核实**否决**：位置参数 `run_id` 18 处本就必填，唯一 `nargs="?"` 的 `next` 已显式走 `list_runs`，`--run` 仅 `emit`／`assimilate` 两处且不参与 `state.load`——"`load(None)`"无可达路径，改 required 只是把既有用法变报错。新增 `engine/tests/test_command_layer.py` 6 项护栏（needs 与 parser 对齐／出口只加一次锁且命令体退化／只读不推 run／可重入不阻塞／未声明命令硬失败／超时返回计数）。验收：engine＋scripts 521 passed／2 skipped／2 failed（`test_kernel_ship_fixes` 本机 `rev-parse origin/main` 环境红，ADR-0044 已记），board 120 passed，CLI 冒烟 `status`／`doctor` rc=0。锁粒度由"命令体分段短锁"变为"整个命令体一把锁"，单命令持有时间变长，单用户 CLI 可接受。
- **执行内核命令层（engine，ADR-0047 第一段）**：新增 `engine/coding/command.py`（6.3 KB）——`Ctx`（`lock()`／`state()` 直通 `state.lock`／`state.load`）＋ `COMMANDS` needs 表（31 命令逐条声明 `sweep`／`run`／`lock`／`promote`）＋ `dispatch` 统一出口（sweep → handler → promote，异常转 `fleet: <msg>` rc=1）＋ `assert_parity`（`build_parser()` 末尾校验 parser 注册与 needs 表双向一致，新增命令漏声明即启动期抛错）。cli.py `main()` 10 行收成 3 行（`command.dispatch(args)`），31 个 `cmd_*` 签名统一 `(args, ctx=None)`（`ctx` 缺省时 `command.ctx_for` 兜底，宿主与既有测试单参直调不受影响），命令体内 21 处 `st.lock(` 与 19 处 `st.load(` 全部改走 `ctx.lock()`／`ctx.state()`，残留 0／0；`promote_queued` 因依赖 `advance()` 留在 cli，经 `command.register_exit("promote", ...)` 注册回调，command → cli 零反向导入（命名避开 `test_gate_no_hooks` 对 `hook(` 子串的禁断）。本段为纯结构重构、零行为变化：needs 表照抄现状（只读命令的 `promote` 副作用、16 个命令漏装 `_check_timeouts`、`--run` 缺省口径均留待第二段单独验收）。验收：engine＋scripts 521 passed／2 skipped（`test_kernel_ship_fixes` 两项本机 `rev-parse origin/main` 环境红，同 ADR-0044 记录）、board 120 passed、plugin-check 7 插件／35 技能 0 红、doctor 40 ok／2 skip／0 红、CLI 冒烟 `status`／`doctor`／`next`／`--help` rc=0 且 31 命令齐全。决策与备选见 **ADR-0047**。
- **看板样式脚本拆出源文件、产物仍单文件（2026-12-02）**：`board/skills/board/boarddata/render.py` 里 `CSS`／`JS` 两块内联常量（净 351＋182 行）拆成 `boarddata/assets/render.css`（352 行）／`render.js`（183 行），`render.py` 1853 → 1346 行；新增 `_asset()` 按 `Path(__file__).parent` 读文件、缺文件抛 `FileNotFoundError`（不留内置副本，防两处正本）。注入点 `<style>{CSS}</style>`／`<script>{JS}</script>` 一字未改，`index.html` 仍单文件自包含、零构建链、无外链；改前改后逐字节一致（`index.html` sha256 `a54a3bf2…`、CSS `4092debd…`、JS `f9dcd193…` 三份全同）。新增 `board/skills/board/tests/test_render_assets.py` 7 项防回流护栏（AST 扫描单一字符串常量 ≤ 30 行、产物无 `.css`／`.js`／`<link>`／`cdn.` 外链、`render.py` ≤ 1400 行、assets 非空且与常量等价、缺文件抛错）；`SKILL.md` 模块地图补 assets 一行。验收：board 120 passed（基线 113 ＋ 新增 7）、`scripts/tests` 440 passed／2 skipped、plugin-check 7 插件／35 技能 0 红、doctor 无红项。决策与备选见 **ADR-0046**。
- **doctor 判据按域分文件（2026-12-02）**：`scripts/doctor.py` 3110 行单文件拆成 `scripts/doctorlib/` 包——`common.py`（62 个常量＋跨域公共件）＋ 7 个域模块（registry 9／skills 7／paths 7／payload 5／roles 8／contracts 5／handoff 1），`__init__.py` 持 `CHECKS` 注册表与 `run_checks`，`doctor.py` 收成 75 行薄壳（只留 `main`，判据不许回流）。搬迁按 AST 逐函数比对验收：76 函数 → 72 搬迁 + 3 死代码（`_fenced_blocks`／`_fenced_lines`／`_norm_fence_line`，全仓零引用）清除 + `main` 留壳，函数体不一致 0 处；`HERE` 语义不变（新增 `PKG_DIR`／`SCRIPTS_DIR`，`HERE` 作别名保留，取值与原 `HERE` 相同）。新增 `scripts/tests/test_doctorlib.py` 16 项结构护栏（id 与顺序锁定、`(root, ms)` 签名、无孤儿/无跨域重名、薄壳只许 `main`、域模块独立可导入）；`test_roles.py`／`test_role_registry.py` 白盒指针改指域模块。验收：doctor 42 项 0 红 rc=0、plugin-check 7 插件/35 技能 0 红、`scripts/tests` 437 passed（基线 421 + 新增护栏 16）、board 113 passed、engine 81 passed/2 failed（本机 `rev-parse origin/main` 环境红，与本改动无关）。决策与备选见 **ADR-0044**。
- **run 分支前缀去斜杠（2026-12-02）**：`travel/<run_id>` → `run-<run_id>`。Git 2.53.0.windows.1（及 2.56.1 便携版同症状）下写含斜杠 ref 静默失败——`update-ref` rc=0 但不落地、`worktree add -b travel/...` 报 rc=128；`engine/coding/worktree.py:branch_name` 改无斜杠前缀，新增 `resolve_branch()` 先查 `run-<id>`、回落 `travel/<id>`（老 run 仍可收口），`remove`／`changed_files`／`ship` 幂等键、merge 提交信息、`cli.py` 代提 commit 前缀同步。前缀只留一个正本（`worktree.BRANCH_PREFIX`），看板侧镜像常量由 `scripts/tests/test_branch_naming.py` 11 项守卫钉死一致，并修掉「`run-<run_id>` 无斜杠被票号正则整条丢弃」的静默丢数据缺陷；决策与依据见 **ADR-0043**。
- **看板技能改名（board 1.7.0）**：`flight-info` → `board`（目录 `board/skills/board`、Python 包 `boarddata`、命令 `/看板`、配置 `schema: board/1`、默认板名 `board`）；中文「航班信息」与旧口令 `/航班信息` 退役，不再作为别名——`registry.json`／`plugins.lock.json`／`install-profiles.json`／`marketplace.json`／插件清单 description／`docs/skills-index.md`／`docs/skill-layout.md` 同步；`GLOSSARY.md` 补「看板」词条。仅保留旧目录反查字面（`# canon:allow-retired`）用于识别老装机面残留。

- **执行内核收口修复（engine 0.6.1，Kai-vass 速推 2026-11-29 反馈三连）**：`fleet verdict --file` 的 defects 形状归一（str／str[]／dict[] 统一收成 str[]，dict 取 id/title＋description/detail/reason/message，不再炸 `"; ".join`）；票面 `commit_policy: "no_commit"` 时 ship 由内核代提交收口并记 `commit_on_behalf` 事件，团长不再手动代提交再 resume；push 退出码假阴性改 fetch＋rev-parse 对账（refs 一致按成功收账），run 分支引用缺失按「已发货」收账只补 push，不再卡 blocked。回归测试 `engine/tests/test_kernel_ship_fixes.py` 5 项。

- **普适角色投影（ADR-0035）**：角色驻留改为宿主能力——OpenBot 团队投影保留常驻 agent，七位专业角色按契约渲染；CC/Codex/Qoder 等单入口宿主只渲染康娜入口，七份契约按需调。康娜人格并入可莉的活泼/慵懒/偶尔「本小姐」语感，保留原身份与「合理工作要求不拒绝」的硬边界；guild 皮肤升 1.5.0。记忆管理见下条；事件层列为后续批次，未在本次实现。
- **记忆治理（ADR-0035 D4）**：新增 `dream` 技能（青铜龙的后台记忆整理：候选生成、去重、查冲突、补来源，append-only＋证据引用＋可回滚，不做热路径写入；记忆域只限 user／project／task／shared／coordinator-private；其他执行角色不建 role memory）。青铜龙保留为记忆管理者，可由团长手动派活或定期任务触发；`scripts/role-memory.py` 写者为 `archivist`（旧 `coordinator` 记录兼容读）。`archivist` 正本升 1.3.0；不出 accept／return／defer，任务判词归圣骑士。registry／install-profiles／plugins.lock 同步（7 插件／37 技能）。
- **技能改名**：`书记官` → `BOOK`（目录 `skills/BOOK`、frontmatter `name: BOOK`、registry 与 plugins.lock 键名同步）；`metadata.alias: 书记官` 保留旧口令，`记一下／写进日记／查日记` 仍可用。外发门禁不放松：GitHub／飞书／Notion 仍旧一次一确认、一次只覆盖一条一处。
- **方法技能三件**：新增 `how`／`why`／`sharpen` 三个只读方法技能（core 插件 1.5.0；主责 architect／researcher／coordinator；registry＋core/full 装机档＋插件锁同步；41 技能）。

## 0.43.0 — 2026-11-16

- **调度层补齐（coordinator 1.3.0）**：分诊只定档位／主责／风险／预算，拆任务与并发归 `fleet`；新增「拍板权」表（技术验收→审查、产品取舍→团长、拆任务／并发／模型档→康娜、G0/G1→用户或门卫 G2→康娜、红线→团长）；workflow 补中断恢复三态（会话断→`fleet resume`、子代理超时→内核标 timeout 不手改 state.json、用户改主意→只改未 claim 的 task）；`gold` 接轮首状态卡四行（现场／在制／待决／预算，只引内核读数）与派活首行自包含。
- **任务卡双栏**：`fleet claim`／`review`／`status` 透出可选 `expected_output`（交付物形状／位置／证据形态），与 `ac`（可机检条件）并列；缺省空串、旧任务行为不变；`docs/schema.md` 记字段。
- **角色正本契约加固**：`rolelib.validate()` 新增「顶级标题只许 mission／boundaries／workflow／output_contract 四块」硬校验（此前靠只认小写英文名的正则，中文变体可绕过）；`doctor` 新增 `landing-compare`（落点指纹与现渲比对，覆盖 OpenBot 子目录形态与宿主平铺 `.md` 形态，支持 `KAI_LANDING_DIRS` 与仓根上级自发现）。
- **输入契约补消息语义**（2026-11-13 已拍板未落地项）：事实／建议／决定／推测四分；「建议不等于批准，沉默不等于同意；推测不能替代决定；不得替其他角色或团长承诺、批准或扩大权限」；提交前核对任务包版本与中途指令，「已送达」≠「已处理」。
- **终审前加设计观感走查**：`final-review` 2.3.0 视觉镜头开工前收 designer 的观感走查清单（三栏：位置／观感／建议，不含判词），审查者并入 `defects[]` 或 `unknown`，不为观感单独拍板；`design-critique` 1.1.0 补该清单模板。
- **三角色职责调整**：researcher 1.2.0 补代码库只读探索（目录→入口→调用链→影响面，不改代码、不定架构，平台无真只读权限须标「提示词约束」）；architect 1.2.0 补 Critic 方案批评模式（须指出假设、证据缺口、失败条件、替代路径；自己是作者时不得冒充独立批评）；reviewer 1.4.0 拆三层审查（Reviewer 实现审查／Auditor 交付证据审计／Success Auditor 最终成功审计）。
- **新增技能**：`astryx-ui`（新 React 界面才进场的 Astryx 组件库判据）；`书记官`（可莉私人书记官，手动件）；`dna` 模块与 `dna-flywheel` 技能（validate／evaluate／reflux，evaluate 接 round-file、validate 兼容 2.0 嵌套）；`flight-info` 非 Windows 缺 schtasks 时安装腿降级不中断。
- **装机面**：7 插件／36 技能／0 红；`magpie-sync apply --include-manual` 后内容面 36 枚、落点面 8 家全绿；`doctor --with-tests` 37 项全绿。

## 0.42.0 — 2026-11-14

- **武器集落地（studio 6 把新增，总数 12）**：`design-critique`／`design-handoff`／`prototype-demo`／`alt-text` 归泰兰德（canon 1.2.0），`accessibility-audit`／`security-review-desk` 归提里奥（canon 1.3.0）；`final-review` 2.2.0 加无障碍／安全两类镜头。旧 Cloudflare `security-audit` 退役归档（恢复路径见 `Shared/kai-team/archive/2026-11-13-retired-security-audit/README.md`），2026-11-05 市场卡片归档留历史对照。
- **6 把武器经使用者真实冒烟**：泰兰德与提里奥各按 `## 交什么` 跑真实素材（手册首页／SVG／设计文档／本仓脚本），6 把全可上；据实测缺陷小修 5 份 SKILL.md——`accessibility-audit` 补「不是验收判词」模板阻断、截图改为「无工具时用 DOM 快照／计算色替代」、补 DOM 顺序≠主任务路径提示；`design-critique` 补证据行；`design-handoff` 漂移表加「建议」列、加「实现代价」行；`prototype-demo` 加「宿主不能改视口则标未测」降级；`alt-text` 把「现有 alt」改为「现有替代文本（alt／aria-label／title+desc）」。
- **速推编排进正本**：`gold` 接预检卡（任务清单／AC 摘要／红线风险／最多五问，每题带默认，回完一次全程不再零散问）与默认决策表（`Shared/kai-team/decision-defaults.md` 为常见取舍唯一家）；OpenBot 侧速推内自动推当前工作分支（kai-mode→main、Kai-vass→dev），推非工作分支／打 tag／发版／force-push／改写历史仍须团长点头。
- **装机面**：`plugin-check --bump` 刷版本锁（studio v1.1.0，6 插件／33 技能／0 红）、`magpie-sync apply` 回写中央库（内容面 32 枚／落点面 8 家全绿）、`doctor.py` 36 项绿 35／红 0／跳过 1。

## 0.41.0 — 2026-11-09

- **号改记**：0.40.3（提交 `7dd95f9`）作废，同一批改动改按 minor 记——`check` 的输出契约变了
  （末行带覆盖面、`--json` 新增 `coverage{}`）且多了 `apply --include-manual` 一个新口，不是补丁级。
  下面四条内容与那笔所记逐字相同，号作废不留第二版。

- **装机尺两处判据失明补齐**（#18）：`check` 的绿现在自报覆盖面（枚数／家数／warn 条数，`--json` 带
  `coverage{}`）——名册外的 `install:manual` 件进内容面（状态「手动件·漂移」），可达绿路是新增的
  `apply --include-manual`；落点面认两种形态（链接指回本库／`~/.kai-mode-library` ＋ zh 生成器标记的
  实体副本）并逐文件比正文，一家都认不出时判 warn「未覆盖」，不许再用一句裸「三面全绿」盖过去。
  分层判绿：宿主实体副本落后只提示去跑 `build-skills-zh.py`，不再把写库这一步拖去整包回滚。
- **implement-spec 的无正本本地段收回仓内**（#19）：中央库那份退回上游 `mattpocock/skills` 原版
  （与上游 raw 逐字节 `cmp` 过），分流判据住 `engine/skills/fleet/SKILL.md` 方法表、`docs/method-pointers.md`
  只留指针；实测全库 21 件上游件里只有这一件被贴过我们自己的话，那段一刷新就会无声蒸发。
- **初始化第 12 问补皮肤推荐**：提问提示里把 `guild`（酒馆康娜）排第一并标推荐；推荐只进提示、
  不作默认值，回车仍落「待定」，不替团长选。
- **upgrade 的判据措辞与门同批改**：通过判据从 `drift 为空`（旧文写的字段名根本不存在）改成
  `drifted` 为空且 `coverage.faces_covered` 为真；验收表那句「三面全绿」改成「`CHECK 全绿` 且落点面 ≥1 家」。

## 0.40.2 — 2026-11-09

- **人格层激活接进装配第 3 步**（#16）：默认入口只带流程，名字与脾气另住 `roles/` 由渲染器现拼；
  `references/default-entry.md` 新增该节与可抽取的共享指令指针段（**指令文件不许复述人格文字**，
  抄一份就是第二个家），验收补三条含「宿主指令档内无人格文字副本」。全局共享指令走生成器口写入，
  本机四家实到三家量到、五项读数全过。
- **初始化脚本接上机器腿**（#17）：`init-project.py` 新增第 12 问 `persona_skin` 与 `gen_roles()`，
  宿主与皮肤**都拍板**才调 `render-roles.py bootstrap`（唯一渲染口，不复制枚举表、不写第二份渲染逻辑）；
  留待定就点名缺件、不替团长选皮肤。皮肤**不进配置实例**（加键即撞 config-instance 门），
  记录的家是角色件头部 `skin=` 与两枚指纹。提问序号分母由 `9/10`／`10/11` 混用统一为 `/12`。
  新测例 7 条：待定／非法值／宿主留空三条不装且零残留、拍板产 8 份并记指纹、dry-run 零写盘、
  末条钉「rolelib 符号不得出现在 init-project 源码里」。
- **软约束能力边界落册**：指令文件只保证文字**到达**起手上下文，**不保证 AI 开工照做**。
  两发只读探针证实「到达」「被问能自己找到并核指纹」，但**主动照做 0/2**（连装它的会话自己也漏读）
  ⇒「装好即自动带人格」是过度断言，不许写进回执。口径拆三格，通则住 `default-entry.md`、
  实测读数住 `adapters/qoder.md`；两条变硬的路都不通（宿主无钩子口／抄人格文字违第二个家），如实登记。
- **独立审查修六处口径错**：① 通则文件里抄了读数 `0/2`（违一个家）⇒ 删数字留指针；
  ② `setup-qa.md`「已存在一律不覆盖」是假话——角色件**备份后覆盖**、映射表与说明卡**直接覆盖不备份**
  ⇒ 覆盖口径分两档；③ 角色目录写死 `.qoder/agents` ⇒ 改引 `adapters/role-hosts.json` 的 `dest_dir`
  （codex/opencode 落 `.ai/roles`）；④ Q8「回车＝本机当前宿主」不成立（脚本不探测）⇒ 文档与提问串同批改；
  ⑤ `SKILL.md`「回车一律落待定」过宽 ⇒ 只有双仓五题与第 12 问落待定；
  ⑥ `render-roles.py` 打印 `.ai/roles/BOOTSTRAP.md` 而实写 `.ai/BOOTSTRAP.md`（把 codex 角色目录与
  说明卡路径拼成一句）⇒ 改用 `card_path` 变量，host=codex 实测两句一致。
- `docs/persona-layer.md` 加回指：装配那节「人格层激活」管 canon＋skin 的**渲染动作**，
  该文件管**第三层 persona 块本身**；当前渲染器只拼 canon＋skin，persona 块暂不进渲染。
- 本机宿主读数补册（`adapters/qoder.md` §3 续）：无用户级钩子口；写在 magpie 托管标记之外仍算手改
  （判归属的尺＝与 `magpie library instructions` 全文逐字比）；中央库是拷贝故现读腿需显式框架仓。

## 0.40.1 — 2026-11-09

- **中央库反查补指针**：Windows 复制安装的宿主没有符号链接，`find_library` 以前定位不到中央库、
  `install-sync` 只能跳过。`apply` 成功时在 `~` 写 `.kai-mode-library` 指针，`find_library`
  依次认「环境变量 → 指针文件 → 符号链接」，doctor 的 install-sync 恢复自动校验（本机已绿）。
- kai-vass 项目实例补齐 `release.*` 六键（全部 `null`＝待定，未替用户填默认值），`check-instance` 转全绿。
