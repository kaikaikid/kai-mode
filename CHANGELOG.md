# CHANGELOG

本仓变更记录；按版本倒序，每条一行。版本号正本＝仓根 [`VERSION`](VERSION)。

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
- **宿主私有化**：根 `registry.json` 的 `plugins[]` 成为唯一插件源；`.claude-plugin/marketplace.json` 与各插件 `plugin.json` 由 `scripts/gen-host-manifests.py` 生成；宿主路径表移入 `adapters/host-paths.json`；`.claude/worktrees` 合并进 `.worktrees/`；`role-entry`、`project-lead-capability` 移入 `core/skills/.retired/` 并退出安装档位；`.github/workflows/` 登记为宿主强制路径例外。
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
- **安装回执门禁修复**：`core/skills/set-kai-mode/scripts/magpie-sync.py` 的 `backup_library` 调 `copytree` 时未开 `symlinks`，中央库含符号链接子项（`flight-info` 4 项）即抛 WinError 1921，导致 `apply` 在写库前失败、回执长期不重建；改开后 `apply --root .` rc=0，回执重建、内容面 33 枚与落点面 7 家全绿。`.gitattributes` 补 `*.sql`／`*.vbs` 的 `text eol=lf`。

## 0.48.0 — 2026-12-03

- **「精英团自动接单」收进仓内正本**：新增 `core/skills/elite-team-intake`（frontmatter 别名「精英团自动接单」），登记 `registry.json` 为 `kind: framework`／`install: manual`／`scope: global`。此前它只存在于 OpenBot 本地技能库（副本），仓里没有正本、换机不带走；本版起仓为唯一家，OpenBot 侧由中央库铺装后本地旧件退役。技能正文按 2026-12-03 五席口径重写（原七席、含已退役的参谋长与记忆治理者转接全部撤下，记忆治理改指莱恩，重大取舍改由会长自决）。
- **「项目团长必备能力」同样收进仓**：`core/skills/project-lead-capability`（含 `references/verification-cases.md`），与上一条同批处理——两条团队级技能原先只有 OpenBot 本地副本，仓内无正本。验证用例里的参谋长口径改为「同项目线负责人／会长自决」。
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
- **中央库回写与 BOOK 口径对齐（2026-12-03）**：`magpie-sync.py apply --include-manual` 后内容面 35 枚、落点面 6 家全绿（此前 board 缺册、dream/set-kai-mode 漂移）；`core/skills/BOOK/SKILL.md` 的「BOOK 与 dream 分家」回写为库版新口径「BOOK 与 Hindsight 记忆桥分家」，恢复单仓正本一致。

## 未发布 — 2026-11-18

- **记忆契约切至 Hindsight + 诺兹多姆职能后台化为三 job（2026-12-03）**：`roles/persona/` 8 份 `memory.adapter` 由已退役的 `shaman` 改为 `hindsight`，`scripts/persona.py` 以白名单 `MEMORY_ADAPTERS = {"hindsight"}` 强校验，`scripts/tests/test_persona.py` 同步断言；`roles/registry/role-registry/v1.json` 重导出后 diff 全部落在 `persona_memory_sha256`（16 条记录，无角色增删）。新增三层 job 体系——定义层 `jobs/*.json`（`dream-nightly`／`memory-audit-weekly`／`skill-drift`）、执行层 `scripts/job_runner.py`（单实例锁、退避重试 10/30/60 分钟、catch-up 去重、`prune_logs`）、实现层 `scripts/dream.py`／`scripts/memory-audit.py`／magpie 仓治理脚本、调度层 `scripts/kai-jobs-schedule.ps1` ＋ Windows 计划任务 `\kai-mode\`（daily 09:00／登录／每 3 小时）。写入权归 `dream-nightly`（只出候选池，`write --auto-write` 才落库，缺证据即拒），各角色 `write_policy=candidate_only`。`core/skills/dream/SKILL.md` 升 0.4.0、降为人工手动入口；`roles/memory-bank-policy.md` 记 shaman 为历史兼容标识。**收口读数**：三 job 手工 `--force` 首跑 exit=0（`dream-nightly` `written=0`、`memory-audit-weekly` `audited=176`）；doctor 42 项 0 红；`persona.py validate` 8 份合规；`test_persona.py` 7 passed。**未验证项（如实登记）**：三个计划任务从未被系统定点触发（`LastTaskResult=0x41303`），仅以 `schtasks /run` 手动拉起验证链路返回 `0x0`；`skill-drift` 报「绿壳红心」（job `exit=0`，内含 `magpie_sync`／`plugin_check`／`doctor`／`residue_scan` 四项 `rc=1` 与 50／33 项漂移清单），判据按 `ignore_exit_code` 口径以报告 status 为准。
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
- **技能改名**：`书记官` → `BOOK`（目录 `core/skills/BOOK`、frontmatter `name: BOOK`、registry 与 plugins.lock 键名同步）；`metadata.alias: 书记官` 保留旧口令，`记一下／写进日记／查日记` 仍可用。外发门禁不放松：GitHub／飞书／Notion 仍旧一次一确认、一次只覆盖一条一处。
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

## 0.40.0 — 2026-11-09

- **入口技能改名 `bridge`→`gold`**：金币是驱动康娜干活的代价（她把 Token 想成金币口粮）。
  旧名 `/bridge`、曾用 `/guild` 作兼容别名；`magpie-sync` 的 LEGACY_ALIASES 收录 `bridge→gold`、`guild→gold`。
  冒险团皮肤名 `guild` 与 ADR-0033 文件名保留不动。
- **7 个酒馆职业名唤醒入口**：`/卓尔游侠` `/符文法师` `/矮人工匠` `/德鲁伊` `/游学者` `/青铜龙` `/圣骑士`；
  角色名（泰兰德·语风等）与英文 `role_id` 作自然语言唤醒词；技能数 19→26。
- **七步委托口径**：接任务→开团→开刷→交任务→验收→任务结束→写入冒险日志，进 GLOSSARY 与图；
  工程字段/API/日志仍用行业英文（冒险者酒馆框架 §2.1 第 10 条）。
- **验收放给AI**：`fleet verdict` 三态 `accept`/`return`/`defer`；`defer` 把要团长拍板的事写进
  `owner_deferred[]`，task 仍 accepted、不阻塞施工，团长唤醒时统一处理；`defer` 必须带 `deferred_items`。
  开工前 QA 定 AC（可机检、有验证命令），过不了不开工。`ship` 加幂等（已合入 base 则跳过 merge/收尾门）。
- **人格层框架**：`roles/persona/<role>.json` ×8（原初内核只读＋版本＋指纹、本我/自我/超我、记忆接口
  `adapter=archivist`／`storage=external`／`candidate_only`／冲突隔离）；`scripts/persona.py`
  提供 validate/fingerprint/list；doctor 新增 `persona-layer` 门；契约见 `docs/persona-layer.md`。
- **子代理纪律**：默认 0 个子代理、派前报数量、机械 ≤1／标准施工 ≤3、深度固定 1 层；`crew` 口径改为
  「上限 5，按 ready 任务数取，不是目标」。
- **验证**：297 测试全绿、doctor 30 项 27 绿 0 红、canon 门 38 词零命中、plugin-check 26 技能全绿。

## 0.39.0 — 2026-11-08

- **口径收口，只留一套**：酒馆冒险团（团队与角色）＋ 通用规范（双仓库）。旧比喻（机场／航班／塔台／地勤／
  机长／二副／王牌／排班／日表／在飞／掌机／车道／舰队／舰船／船员／舰桥／文娱集团）全部退役，逐行清掉
  696 处；`GLOSSARY.md` 补齐执行层词条（执行内核／run／run 集合／队员／任务表／工作树槽位／施工中／负责角色）。
- **口径门从瞎的变成会响的**：`docs/canon.json` 退役词从 11 个扩到 38 个，扫描范围补 `engine`／`studio`／
  `manual`／`scripts`／`handoff`／`GLOSSARY.md`／`.gitignore`，文本面补 `.html`／`.js`／`.sql`；
  新增 `doctor.py --list-retired`，逐条吐出全部命中（以前只报前 6 条）。历史件（ADR／design／CHANGELOG／
  handoff 记录槽）豁免；正当退役声明与必须保留的兼容标识符用行内 `canon:allow-retired` 逐行豁免。
- **技能结构：模块化拆分 ＋ 渐进式加载 ＋ 核心精简**。`bridge` 227→161 行、`fleet` 183→152 行、
  `set-kai-mode` 359 行/24KB→198 行；查表类内容下沉到各自 `references/`（共 13 份），正文只留步骤与
  每步的完成终点。`set-kai-mode` 不再是安装面最大件。
- **技能模板换新**：`templates/skill/SKILL.md` 先教「哪段进正文、哪段下沉」的分层判据，再给骨架；
  新增技能不再长成八段式。
- **控制面正名 `fleet`**：`travel`／`coding` 降为兼容别名（三个 launcher 同一入口）；文档与帮助文本只写 `fleet`。
- **取值域统一**：`owner_role`／`--role` 一律取八个角色 id（`coordinator`／`researcher`／`architect`／
  `engineer`／`designer`／`writer`／`archivist`／`reviewer`）；旧「岗位 × 人格」二分重述为
  主 AI 人格／角色模板／角色实例，字段名不变。
- **修两处真缺陷**：① 看板默认分支前缀只认 `exec/`，抓不到内核实际建的 `travel/<run_id>` ⇒ 改为
  `("travel/", "exec/", "land/")`；② `cli.py` 两处注释写「旧 state 按 cli 显示」，与
  `SESSION_MODES = ("native",)` 矛盾 ⇒ 订正为 native。
- **手册**：静态页全量对齐；`skills-plain.json` 删掉 8 个已不存在技能的条目；`skills-data.js` 重生成
  （19 技能／6 插件，分组名改由 marketplace `displayName` 派生）；`assets/full-map.html` 是旧体系时期的
  出图，加红色历史横幅并登记待重出。

## 0.38.1 — 2026-11-05

- **默认档位收敛（ADR-0032）**：拆 task 只允许「能并行 / 能独立发货 / 风险隔离」；touchset 重叠且串行依赖时合并成一个 task、多 AC。规划表标并行宽度。
- **轻车道放宽**：bridge 小修门槛从「≤2 文件」改为「单模块、无 UI、无迁移/权限/数据变更、一句话可验收」；单模块且需留验收记录走免 staff、免 G0、1 船 1 task。
- **舰队默认 1 船**：`run` / `warp` / `jump` 与 `adopt` 的 `ship_limit`、scheduler 旧状态兜底统一为 1；三处 `--ships` 帮助同步；`--tasks` 仍只规划第一艘，README 明写。
- 同步 `core`/`engine` 插件与技能版本；新增 `engine/tests/test_default_lane.py` 回归默认档位。

## 0.38.0 — 2026-11-05

- **精简收口**：6 个插件 / 20 个技能。砍 `kai-mods`、飞书桥、`harness-audit` 自动安装面；
  七个 `principle-*` 合并为 `principles`；`board`（看板）与 `studio`（创作）保留为可选插件。
- **改名**：`v2/` → `engine/`；`travel` 技能 → `fleet`（舰队）；`kai-mode` 技能 → `staff`（参谋部，
  只作舰桥内部规划方法，不再是入口）。控制面命令仍为 `travel`（`coding` 兼容别名一版）。
- **执行内核只走宿主原生子代理**：删除 CLI `spawn` / `drive` / `serve` / `harness` / `feishu` 路径与
  `adapters/` 的拉起进程说明；`travel claim` 出任务卡、主会话派本宿主子代理、`travel report` 与 diff 对账、
  只读子代理审查、`travel verdict` 写回。新增 `engine/tests/test_purity.py`（内核不认宿主、不发请求、不引第三方）。
- **通用方法不再 fork**：删除 `engine/skills/methods/` 下 8 个上游副本与 `methods/` 插件；TDD、审查、诊断、术语、
  拆票、写作一律按名用宿主中央库原版；本仓只保留自有件 `pk`，以及 [`docs/method-pointers.md`](docs/method-pointers.md)
  的「何时用哪个方法 + 本仓特有约束」。`docs/skill-sources/` 的 `deltas` / 30 天对账退役。
- **默认自循环（无人值守）**：`travel jump` / `travel warp` 不再逐条敲命令，内核按
  claim → 派子会话 → report → 审查 → verdict 自己走完；jump 跑到底并发货，warp 跑完停在 closing。
  `--no-auto` 才退回手动逐条推；新增 `travel auto <run>` 单独驱动已有 run。
  宿主命令从 `TRAVEL_WORKER_CMD` / `TRAVEL_REVIEWER_CMD` 读（argv 列表调用，不拼 shell），
  不设则如实报缺件、退回手动推。任务卡的报告路径改为绝对路径（子代理在 worktree 里，相对路径会写错地方）。
- **无人值守自动接上**：新增 `travel auto <run>`，一条命令跑完 claim → 宿主一次性子会话 →
  report → 只读审查 → verdict，直到终态；`travel jump/warp` 默认进入该循环，`--no-auto` 退回手动。
  宿主命令从 `TRAVEL_WORKER_CMD` / `TRAVEL_REVIEWER_CMD` 读，内核不内置厂商适配器，未配置如实报缺件；
  连续失败 2 次自动转 blocked，不死循环。任务卡的报告路径改为绝对路径（子代理在 worktree 里工作）。
- **闭环自洽**：`/warp` `/jump` 触发词只归舰桥；fleet 不再抢用户口令；舰桥判断表补 `staff` 路由；
  安装档位 `core` / `full` 与市场清单、锁文件、README 口径对齐；doctor 改为扫 `engine/tests`。

## 0.37.0 — 2026-10-31

- **机场体系下线（ADR-0028）**：删除 `airport/` 插件（六岗位、loop 协议、日表、车道、塔台令牌/定时器、
  待发货队列）；`pk` 迁 `engine/skills/methods/pk`；`canon.json` 清退机场判据键；doctor 扫描面同步。
- **舰桥成为唯一入口（ADR-0028）**：新增 `core/skills/bridge`（口令 `/bridge`／`/舰桥`，默认入口）；
  `kai-mode` 降为参谋部（规划与拷问方法）；`/coding` 降为内核控制面，`/jump`、`/PRI-jump` 由舰桥触发；
  `set-kai-mode` 6.0 重写：装舰桥＋内核、写默认入口段、不再装定时器；配置实例升 schema 5
  （删 `ship_mode`/`day_tables*`/`lanes`/`tower_cron`/`verdict_marker`/`loop_dir`/三键门禁，增 `gates.finish_cmd`）。
- **set-kai-mode 6.1 加「卸载 V1」腿**：新增 `scripts/uninstall-v1.py`（探测/退役/复核/回执一条腿，
  复用 magpie-sync 的退役函数；实体目录、宿主定时任务、项目实例退役键只报告不动）；
  技能正文补「卸载 V1」节与缺口扫描第 10 项的机械探法。
- **V2 内核补清场命令**：新增 `coding dirty [--json]`（主树脏件分 record/product）、
  `coding park [-m 理由]`（无关产品改动收进命名 stash，回执落 `.coding/parked/`）、
  `coding unpark [ref]`（apply 放回，不 drop）；`coding` 配置可回落读实例 `gates.finish_cmd`。
- 安装面同步：`core` 1.3.0（14 技能）、`v2` 0.2.0；`marketplace.json` 删 airport；install-profiles core/full 重排；
  手册生成器按新插件分组重出。

## 0.36.0 — 2026-10-30

- **正常车道两固定槽（ADR-0027）**：`main`／`deputy`／`second` 各 `lane-<lane>-a`／`lane-<lane>-b`；
  同车道最多 2 个施工，worker 预算仍 5/道（2 施工＋2 审查＋1 机动），三道合计 15 正好用满。
  槽位是施工硬上限，升预算不加第三槽；施工完、分支已提交即释放槽，审查用 `git diff` 读分支、不占槽；
  旧槽 `lane-<lane>` 视为 `-a`。王牌道仍 `lane-ace` 一棵；塔台 60 分钟唤醒不变。
- 协议 v11 → v12；`pilot` 3.4.0 → 3.5.0；`loop` 6.3.0 → 6.4.0；`worktree.py` 支持 `--slot a|b`，
  `card.py` 支持 `--slot`；`loop`／`pilot` 测试补槽位用例。
- **flight-info 看板皮肤回写（1.5.0 → 1.5.1）**：把库里较新的 `render.py` 回写进仓——
  C3 阶段色族／字形／文字三重编码、焦点可见、减少动效、移动端粘性侧栏、卡片行数截断；
  趋势并入 KPI 卡，`_trend` 保留兼容空壳；测试同步（91 passed）。

## 0.35.0 — 2026-10-30

- **新增原则技能 `principle-output-structure`（输出结构 L1–L4）**：按理解成本挑载体——文字（默认）→ 图示 →
  单文件 HTML（>100 行报告）→ 讲解视频（默认不做）；先结论、去废话、图与网页结论挂来源、事实/推断分开标；
  治理资产（规则条文/ADR/spec）不走 L3/L4。随 `core` 插件安装（`full` 档），部署 kai-mode 的项目与角色会话
  从技能面加载同一份判据，不在各仓再抄一份。
- `full` 档 36 → 38 条（本条新增 `principle-output-structure`；`kai-skills` 随 dev 同期并入）；core 插件 1.1.0 → 1.2.0；
  manual 重新生成（38 个技能）。

## 0.34.0 — 2026-10-29

- **通用方法改 fork（ADR-0026）**：7 个通用方法技能迁入新插件 `methods/`，加 `kai-` 前缀——
  `kai-tdd`／`kai-code-review`／`kai-diagnosing-bugs`／`kai-domain-modeling`／`kai-to-tickets`／
  `kai-writing-for-agents`／`kai-security-audit`。登记为插件技能、随安装走（`full` 档位），**允许微调**，
  改动记 `sources.json` 的 `deltas`；上游按 30 天对账人工吸纳。首次迁移正文保持上游原文（仅换八字段 frontmatter、
  去掉 `agents/openai.yaml`、domain-modeling 目录树示例的 ADR 编号改 `NNNN`）。
- **vendor 机制退役**：删 `vendor/`、`scripts/vendor-sync.py` 与 doctor 的 `vendor-sync` 项（29 → 28 项）；
  上游指纹仍住 `docs/skill-sources/sources.json`，安装面摘要由 `plugins.lock.json` 承接。
- **引用点同步**：`loop`／`loop-protocol`／`dispatch`／`kai-mode`／`set-kai-mode`／`AGENTS.md`／README／
  `docs/skill-layout.md`／`docs/skill-sources/*` 全部改指 `kai-*`；`canon.json` 增退役词 `vendor/skills`。
- 安装档位：`full` 27 → 34 条；`core` 不变（10 条）。manual 重新生成（35 个技能）。
- 遗留：`manual/assets/full-map.html`（设计全景图）仍画着 vendor 节点，待重出图时一并更新。

## 0.33.0 — 2026-10-28

- **新插件 `studio`（文娱集团）**：六个岗位技能——`producer` 企划、`lead-writer` 主笔、`lead-artist` 主美、
  `director` 导演、`final-review` 终审、`marketing` 宣发；共享协议住 `skills/studio/SKILL.md`
  （六道门 G0–G5、记录面 `studio/`、接口卡、主创部门与项目负责人、派活与停点）。
  三坊两台改名落地，`--lead/--make` 模式废止：**make 降为子代理**，lead 独占会话。
- **四个薄子代理模板**：住装机技能 `core/skills/set-kai-mode/templates/agents/`（四自建
  `implementer`（sonnet/high/80）、`reviewer`（opus/max/40）、`adjudicator`（opus/max/20）、
  `researcher`（haiku/low/40）＋三内置覆盖 `Explore`/`Plan`/`general-purpose`），
  只写 model/effort/maxTurns/tools，不写判据（adjudicator 的裁决契约指针化，正本住 loop 的
  adjudication）；模板故意不给 `Agent` 工具，锁死深度 1 层。
- **技能归属定型**：岗位技能（流程＋判据）只给会话；方法技能（手法）给子代理，派工卡点名；
  判据技能走例外通道（裁决必须带 adjudication）。这条写进 `studio` 协议与模板 README。
- **登记**：marketplace 六插件；`full` 档 27 条自动件；`manifests/package-layout.json` 收 `studio/`。
- **子代理改为「4 自建 ＋ 3 预设覆盖」**：新增 `Explore.md`（haiku/low）、`Plan.md`（opus/high，计划卡五段）、
  `general-purpose.md`（sonnet/high，禁 `Agent`），三者用**同名覆盖**盖掉宿主内置并固定档位（官方文档确认：
  项目 `.claude/agents/` 同名定义会覆盖内置且保留自己的 `model`）；删除自建 `planner.md`，策划交给 `Plan`。
  插件里的 agent 带命名空间盖不掉内置 ⇒ 必须由装机拷到项目目录。
- **装机按宿主适配内置子代理**：`set-kai-mode` 5.8.0 把装法改成四步——① 读 `adapters/<宿主>.md`「内置子代理」节
  探名单与档位命名；② 按该宿主档位替换 `model:`（映射不出就三格登记，不瞎填）；③ 有同名内置就做同名覆盖、
  没有就按自建装；④ 宿主无 agent 文件则登记 `no-agent-surface` 并走降级腿。回执记「覆盖了哪些／自建了哪些／跳过了哪些」。
  `adapters/claude.md` 补「内置子代理与同名覆盖」节（含优先级与禁用开关），qoder／codex／opencode 各补一节。
- **装机纳入子代理**：`set-kai-mode` 5.5.0——缺口扫描加第 11 项（项目 `.claude/agents/` 四个薄文件是否在位），
  第 2 步加「拷四个模板 + 在项目指令文件写一行『派活优先用这四个』」；不加那行宿主仍派内置 agent，等于白装。
  同时写明别开 `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` 与 `CLAUDE_CODE_EFFORT_LEVEL`（会压平分档）。

## 0.32.0 — 2026-10-28

- **体检修复（全量体检报告 13 条高危）**：AGENTS.md 死指针与人格局残留清退；协议版本三方统一
  v11；`source-check.py` 退出码按「需处理数」返回；`handoff-board.py` 包装器指向
  `core/skills/kai-handoff/scripts/`；CI 装 pytest 并跑 `--with-tests`（补分支过滤与
  concurrency）；doctor 补「正文指针可解析性」与机器路径扫描面（0 文件即红）；模板退役名额句改指针；
  set-kai-mode 删手抄技能计数；harness-audit 改新布局路径。
- **一件判据一个家**：王牌执行帽数值与扩容条件收口协议 §一，ace／PLAYBOOK／kai-mode／flight-info
  只留指针；canon 新增 `ace-cap` 键。红线计数去数字：principle 两件不再自称「三条」。
- **退役与收编**：`schemas/` 三件零消费者，整体退役（README／打包清单／kai-mode 指针同步清）；
  双 `verification-skill` 模板收编为 `core/skills/set-kai-mode/templates/` 一份（升 schema 4 口径）；
  仓根 `skills/flight-info/scripts/refresh.vbs` 重复副本删除；人格层残留（`chk_agents`、
  `agents-contract` 假覆盖测试、`_agent_personas`）整体清除，ADR-0018 D2/D3 补订正注。
- **第二波（同日续修）**：doctor 硬化——例句豁免改显式标记、真硬编码的盘符反斜杠路径不再被当转义字面量放行、
  框架仓 URL 从 marketplace 派生、handoff 收件箱滞留改提示不判红、payload-refs 单次读盘；
  `host-neutral` 补自然语言宿主词；写盘统一 tmp+replace（init-project／plugin-check／new-skill／vendor-sync）；
  `vendor/manifest.json` 记上游溯源（repo／sha／license），`--check` 无本机镜像时按 manifest 哈希校验。
- **判据收口**：canon 新增 `redline-count`／`polling-rounds`／`lane-labels`，`wake-fence` 补否定句式并把 home
  迁到协议 §一（ADR-0010 留理由）；协议 §七 新增「收工门禁四值契约」；车道标签正本＝地勤「车道分流」；
  pilot／copilot／二副补可死性三件；触发词去重（开工／记想法／派活）。
- **新 ADR**：0025 塔台两把机械判据（ship-queue 派生队列 ＋ wake-gate 门卫）。
- **第三波（结构刀）**：塔台排班算法搬到 `airport/skills/tower/references/scheduling.md`（正文只留「本轮最后一步」＋指针，
  description 六行压三行）；`set-kai-mode` 的宿主 flag（`outputMode`／`executionAuthorization`／CLI 探测名／钩子字段）
  全部下沉 `adapters/<宿主>.md`，正文只留指针。
- **两把新机检**：`pilot/scripts/restore-guard.py`（stale 桶 restore 前验「内容在 dev 历史里逐字存在」，
  四态 clean／safe／not-in-history／missing）与 `ace/scripts/hotfix-lint.py`（分支名／提交标识／日表行三件），
  各带 6 条测试；pilot 3.4.0、ace 1.4.0、tower 2.3.0。
- **ADR 卫生**：0007／0008 补 Status 与取代横幅，0009 数字与扫描面订正，0013 键名，0016 状态，0005 退役注。
- **指针全绿**：docs/skill-sources 与 kai-handoff 的旧布局路径改现行插件路径；adapters 的宿主落点、
  项目仓脚本与已知缺件（`inflight-budget.py`）进显式豁免表，不再靠「扫不到」装绿。

## 0.31.0 — 2026-10-27

- **塔台待发货探测**：新增 `airport/skills/tower/scripts/ship-queue.py`——从 Issue 判词
  （`verdict=pass`＋`ac=n/m`）派生待发货队列，不新增记录面：只拉 `updated_at` 变化的 issue
  与其评论（`since=` 带 60 秒重叠）、写前日志后再推进 cursor、凭「票已关／sha 已进
  `origin/dev`」自动退役；`peek` 零票时塔台只读一行即走轻量轮。探测失败 `rc=3` 明确不等于
  零票，调用方退回全量扫评论。机长等角色不写账本，只有持牌塔台写 `paths.state_dir/ship-queue.json`。
  测试 18 条并入 `skill-tests`。`tower` 2.1.0。
- **worker 预算加档**：每车道子代理限额 3→5（主、副、二副合计 15），用户拍板直接生效、
  不经 7 天升档梯；升档梯基线随之上移（升 6，全断回落一档到 4／3），机检改 `--per-lane 5`。
  P1–P3 触面互斥、可死性三件与王牌保守默认不变，规划权仍在机长；见 ADR-0024。
  `loop` 协议升 v11、`loop` 6.3.0。
- **唤醒门卫（治定时器空跑）**：新增 `airport/skills/tower/scripts/wake-gate.py`——定时任务 prompt
  改成门卫薄壳：上一轮还在跑（令牌心跳新于 `interval+5` 分钟）或零待发货且三张正常日表都在下限以上
  ⇒ `rc=10` 只回一行、**不加载技能正文**；有活才 `rc=0` 放行。探测失败按放行处理（失败不等于零活），
  自身异常也放行（宁可跑一轮，不可漏活）。门卫内部转调 `ship-queue.py peek`，不另写判据。
  **首个适配宿主＝Claude Code**（`adapters/claude.md` §定时唤醒塔台），Qoder 与 `set-kai-mode`
  的薄壳同步改写。测试 10 条并入 `skill-tests`。`tower` 2.2.0、`set-kai-mode` 5.2.0。
- **航班信息板换骨（KWP 皮肤 ＋ 看板列）**：`board/skills/flight-info` 升 1.5.0——
  - 视觉换成 KWP（`anthropics/knowledge-work-plugins`）暖白陶橙皮肤；表体改「列＝阶段、卡＝票」
    的看板，另留「看板／列表」视图切换；旧版信息架构（Bento 读数、紧急任务、三车道排班、
    里程碑、交接、趋势、状态条）全部保留。
  - 新增两个源：`ship-queue`（读塔台待发货队列）与 `tower-token`（持牌人／心跳龄），
    板子上多出「待发货队列」段和状态条塔台灯；运行态落 `runtime_state` 表（只留近 20 轮）。
  - 配置补 P0 正确性缺口：`stale_after` 写进样例、`no_issue → unresolved` 前置、
    `assigned/unresolved` 链外阶段、`view.urgent.max` 字段化、日表备注三条判据补回。
  - 自动更新：钩子扩到三枚（`post-commit`／`post-merge`／`post-checkout`）且认 `core.hooksPath`；
    定时任务默认 30 分钟、全链路 `wscript`（零黑窗、零 token），
    `refresh_if_dirty --max-age` 兜底「GitHub 更新了但没有本地提交」。
  - 页面自刷新：http 下每 60 秒比对 `generated_at` 变了就重载，另有手动刷新按钮与「距今」时间戳。
  - 测试 +11 条（钩子三件套、max-age、无黑窗入口、运行态保留、两个新源），flight-info 共 85 条。
- **初始化同名技能抉择**：`magpie-sync.py check --json` 新增 `conflicts[]`（同名但库/宿主副本与正本
  内容不同），`apply --skip <名,...>` 支持用户选「保留现有的」——不写库、不建链、不进注册档；
  `set-kai-mode` §0 缺口扫描新增第 9 项，冲突必须逐条问用户去留，默认推荐保留，**不再静默覆盖**。
  测试 3 条并入仓级测试。`set-kai-mode` 5.3.0。
- **开票归属守卫（只备不装）**：新增 `core/skills/set-kai-mode/scripts/issue-guard.py`——
  宿主 PreToolUse 钩子里拒掉缺 `--repo`／`-R` 的 `gh issue create`／`gh pr create`，仓库从项目配置
  实例 `issue.repo` 读，读不到仍要求显式 `--repo`；stdin 读 `tool_input.command`，取不到即放行。
  接法与两条验收住 `adapters/claude.md`，安装步骤住 `set-kai-mode` §6（缺口扫描第 10 项），
  **本次只写方法论与脚本、不写任何宿主 settings**。测试 9 条并入仓级测试。


- **二副车道**：新增 `second-officer` 技能与 `/second-officer` 命令（二副／第二副机长）——
  与机长、副机长同权同流程，独立 `-second.md` 日表与 `lane-second`，不新增权限；`loop` 协议升 v10，
  三张正常日表的 worker 预算各 3、合计 9，王牌车道不并入。
- **排班与看板**：塔台排班扩到三张正常日表，显式车道标签优先于亲和与均衡；`flight-info` 默认读
  `*-second.md`，车道顺序 `main`→`deputy`→`second`→`ace`，`role_labels` 增 `second`。
- **Issue 车道标签**：四条排队标签成为规范——`main-queue`／`deputy-queue`／`second-queue`／`ace-queue`；
  `ace-queue` 语义不变，其余三条为显式钉车道。
- 版本：`second-officer` 1.0.0、`pilot` 3.3.0、`copilot` 3.1.0、`ace` 1.3.0、`loop` 6.2.0、
  `tower` 2.0.0、`ground-crew` 1.6.0、`kai-mode` 3.1.0、`set-kai-mode` 5.1.0、`flight-info` 1.4.0、
  `airport` 3.3.0、`board` 1.2.0。

## 0.29.0 — 2026-10-27

- **单票闭环 P1 脚本化**：`pilot/scripts/card.py`（从票面 JSON 生成派工卡五件）、
  `tower/scripts/round.py`（待发货分批计划、轮次回执、门耗时判级）、
  `ground-crew/scripts/ticket-lint.py`（开票前六件套自检）。角色技能改为先跑脚本再读正文。
- **看板适配车道模型**：`tasks-table` 默认读 `*-main.md`／`*-deputy.md`／`*-ace.md`，
  车道默认 `main`／`deputy`／`ace`（原 `copilot` 是旧名，已改）；`git-worktrees` 支持
  `branch_prefixes`（默认 `exec/`、`land/`，`hotfix/` 不在此源）；示例配置补 `role_labels.ace`
  与 `view.urgent`；schema 注释补王牌。flight-info 测试 72 条全绿。
- 版本：`pilot` 3.2.0、`tower` 1.9.0、`ground-crew` 1.5.0、`flight-info` 1.3.0、
  `airport` 3.2.0、`board` 1.1.0；新增脚本测试 7 条并入 `skill-tests`；doctor 28 项全绿。

## 0.28.0 — 2026-10-27

- **单票闭环脚本化（P0）**：`loop` 技能新增三枚脚本，把机械判断从自然语言推理下沉成小 JSON——
  `ticket.py`（窄读票面／开工三件／判词形状与分母／回执字段／续跑指针四件）、
  `protocol.py`（按节取协议，整份 30.8KB → 单节 1.6–4.7KB）、
  `worktree.py`（车道槽／分支／HEAD／脏否只读体检）。
  `pilot` 改为先跑脚本再读正文；`loop` 6.1.0、`pilot` 3.1.0、`airport` 3.1.0。
  读数：pilot＋loop 17.6KB；单节协议 1.6–4.7KB。脚本测试 6 条并入 `skill-tests`，doctor 28 项全绿。

## 0.27.0 — 2026-10-27

- **插件化剧本（KWP 形态）**：仓根改为市场清单 `.claude-plugin/marketplace.json`，五个剧本各是一个插件目录
  （`airport`／`core`／`board`／`intake`／`ops`）；每个插件带两份 `plugin.json`（Claude Code／Qoder）、
  `PLAYBOOK.md`、`CONNECTORS.md`、`commands/` 与 `skills/`。**剧本＝插件，角色＝命令，步骤＝技能**。
  - **人格层退役**：`agents/` 七个人格文件、`agents-contract` 门、实例 `models.agents` 与初始化第 11 问全部移除；
    派活规则迁入协议同目录 `dispatch.md`，裁决形状迁入 `adjudication.md`；审查独立性由「另一段新上下文」保证。
  - **注册表退役**：`registry.json` 删除；安装器从市场清单＋插件目录现场派生技能清单（内存兼容形状，不落第二份文件）。
  - **判据正本随技能安装**：`loops/loop-protocol.md` 迁入 `airport/skills/loop/references/loop-protocol.md`，
    顶层 `loops/` 退役；项目仓若保留镜像，按新路径复制并核对哈希。
  - **协议 v9**：工作树改「一车道一棵」（`lane-main`／`lane-deputy`／`lane-ace`＋登记式推送工位，一票一树废止）；
    王牌车道写清「无对照道」与热修提交标识 `H-<日期>-<序号>`；门的自身成本（超时／全历史普查）不再冒充被审对象的红；
    塔台起手禁止每轮跑全历史普查，推送工位用完即拆。
  - **新增 `ops` 剧本**：`incident-response`（分级／时间线／复盘→补票）与 `runbook`（可重复运维步骤、失败分支、回滚）。
    `tech-debt` 与 `testing-strategy` 不吸收（已有 `harness-audit`／`tdd`／审查门），理由见 ADR-0021。
  - **分发体检**：新增 `scripts/plugin-check.py`（市场↔插件↔版本↔摘要锁↔档位）与 `.github/workflows/plugin-check.yml`；
    `manifests/plugins.lock.json` 钉版本与内容摘要，漂移即红，`--bump` 刷新。
  - **宿主**：Claude Code 与 Qoder 落到「装什么／放哪／叫什么都」；Qoder 技能落 `.qoder/skills/<名>/SKILL.md`，
    插件清单用 `.qoder-plugin/plugin.json`，旧 `qoder_cron` 标注为运行时观测、非公开 API；Codex／OpenCode 留骨架。
  - **顺带清既有两红**：安装面 ADR 引用（`payload-refs`）与项目硬路径（`decoupling-gate`）。
  - 项目仓 `Kai-vass-Control` **零字节改动**；镜像同步与项目侧门禁适配留作下一棒。

## 0.26.1 — 2026-10-27

- **loop v5.6.0 ＋ 协议 v8.1「契约式委托」**：方法技能从「环节硬绑定」（施工＝`tdd`｜审查＝`code-review`｜
  失败＝`diagnosing-bugs`）改「**菜单＋选用判据**」，由子代理按票情自选、派活方不代定——派工卡只给
  契约五件（票号／AC／允许修改面／验证命令／回执格式）。非代码／纯配置／纯文案票不再被迫写测试。
  **环节顺序不可反、轮次可并**：轻量票可把相邻环节并进同一轮，环节不可省、并步留痕。
  - `skills/loop/SKILL.md`：「派活用哪个方法技能」改「派活：契约写死，方法自选」；`dependencies` reasons
    改按选用判据（diagnosing-bugs 标条件触发，平时不预载）。
  - `loops/loop-protocol.md`：§二.3／§三 表／§三 末段同步改自选口径；§四 吸收项目仓「回归切片只跑本批
    touched 脚本（定向，不全库）」修订（原两处各改一份＝镜像漂移，本版收敛回一个家）。
  - **镜像同步**：项目仓镜像按协议自述同步口重落（`cp` ＋ `sha1sum` 一致）。

## 0.26.0 — 2026-10-26

- **loop v7 ＋ 0019「停与等分家」**：治「表里还有活，班却反复停下来」。四处根因当场量出——
  ① 项目仓协议停在 **v5**、框架已是 v6（0017/0018 那些「不停车」判据一条没生效），本仓 `scripts/loop-gate.py:7`
  还写着「v5 唯一正本」；② §八／`agents/dispatch.md` §10 那句「不许以等后台 agent 结束回合」与宿主执行模型
  （后台子代理只能靠通知唤醒）**正面冲突**，等子代理这一步在规范上无解；③ 等待时只列了三样本地活，做完就没事干；
  ④ 停的那一刻不要求留「下一步是什么」。
  - 协议：抬头加**正本身份**条（框架＝唯一正本，项目仓＝同哈希副本，禁止两处各改）；§七 加「停与等分家」＋
    **续跑指针**（≤8 行四件：等什么／下一步第一个动作／在飞面／接手能直接跑的验证命令；预算到顶同样适用）；
    §八 把「轮间干本地活」换成**等待梯六档**（第一档＝名额未满就补位），并把冲突那句改写成**两态收尾**
    （A 态还在干／B 态挂等牌收场），旧「委派完成契约」改为只约束**子代理回执**。
  - 技能：`pilot`／`copilot` 2.7.0——「跃迁窗口」更名「**取舍裁决（默认路径）**」（0019 D5 撤销 0018 D1 的
    会话绑定开窗；口令只剩「跑到日表清空、不逐票请示」），等待节换成梯＋两态＋指针；copilot 不再复读清单，
    只留车道差异「各报各的」。`agents/dispatch.md` §10 同步改写（矛盾正本的源头在这儿）。
  - **缺件登记**：两仓协议**哈希 parity 机检未实装**（该住在 `loop-gate` 或框架 `doctor`），0019 D4。

## 0.25.1 — 2026-10-26

- `flight-info`：补**交接日报索引**源（`handoff-index`）——板子接上纸条层，看得到最近
  `handoff/<槽>/<YYYY-MM>/*.md` 在哪、标题是什么，点开是相对链接直接跳原文件（`file://` 下可跳）。
  只读文件名＋首行标题，**不搬正文**（正文正本在文件里，板只做入口）。
  - 第一个**非航班形态**的源：产出 `handoffs` 键而非 `flights`／`schedules`。
  - 配套四处最小改动：`schema/002-handoff.sql` 建 `handoff_doc` 表、`db.replace_handoffs`／
    `fetch_handoffs`、`collect.run_sources` 汇总并落库（`handoffs` 计入源行数与源健康）、
    `render._handoff_section` 出「交接日报索引」段。
  - `SKILL.md` 的模块地图补上这条口径：航班形态源仍是一文件＋REGISTRY 一行、其他不动；
    非航班形态源要显式按键名汇总（`run_sources` 不自动透传自定义键）。
  - 测例 29→33（缺目录降级、排序与 limit、槽位白名单跳过 `templates/`、落库回读＋链接渲染）。

## 0.25.0 — 2026-10-26

- **机长滚动消费日表，发货与机长节奏解耦**（[0017](docs/adr/0017-captain-drains-day-table.md)，用户令 #6）：
  `pass` 写进待发货当场释放在飞名额（帽只算未完工票）；帽是并发上限不是批次，一张完工即补下一张，
  滚到日表跑空才停；停点收成闭集五类（红线／同错早停／修 1 次仍 fail／BLOCKED 与恢复对不上／表跑空），
  「批收尾」「等塔台收货」不再是停的理由。换手点下沉到单票收尾自检三件齐，塔台只在发现机长停摆时提换手；
  发货批次归塔台按触面与门成本自决。`pilot`／`copilot` 2.6.0、`loop` 5.4.0、`tower` 1.6.0、`kai-mode` 2.6.0。
- **跃迁窗口内自主裁决**（[0018](docs/adr/0018-in-run-adjudication.md)，同一张票）：开窗＝用户对这条会话说
  「跃迁」或明示跑到清空；窗内取舍题派新人格 `adjudicator`（只读、新上下文、`ruling=a|b|defer` ＋ 争点／判据／
  所选／撤销路径与改判条件）照判词执行，**不为取舍向用户提问**；红线仍停该票等人，两份正本互斥与人眼观感题
  转上报不转她；同争点不重派、两次互否停裁。协议 §十一 由四档变五档。
- **第七人格 `agents/adjudicator.md`**：`agents/README.md` §0／§2／§4 与 `dispatch.md` §3 同批登记，
  模板 `models.agents.adjudicator.model=null`（不发明模型 slug，强档由项目实例填）。
- **doctor 新增第 28 项 `command-surface`**：技能正文 ```bash 块声明要跑的命令必须出现在该技能
  `allowed-tools` 里（`Bash(*)`／裸 `Bash` 算全覆盖；先抹引号内文本，`--jq '{...}'` 不算命令）；
  绿话打印覆盖面（17 份／23 条）。首跑量出 5 个技能缺登记：`pilot`／`copilot` 补 `Bash(gh:*) Bash(python:*)`
  （正文自己声明要跑窄读与 preflight，旧白名单只有 git——到会硬拦的宿主上就是一步步弹审批）、
  `loop`／`tower`／`kai-handoff` 补 `Bash(python:*)`、`kai-boom-idea-log` 补 `Bash(git:*)`。测例 +3（红／绿／通配与串接）。
- 项数不再手抄：`AGENTS.md` 与 `docs/package-layout.md` 的「27 项」改成看 doctor 汇总行（手写数会随门漂移）。
- **新上下文审查判 `fail`（3/6）后补修**（同一张票 #6）：① 人格**计数**在三处写死成旧数（`skills/staff`、
  `README.md`、`set-kai-mode` 第 11 问），一律改指针，`agents-contract` 加一条计数守卫（`× 7`、prose
  「一个人格从不排班」不误炸，测例 +1）；② 三条新语义（停点闭集／跃迁开窗判据／裁决四件形状）登记进
  `docs/canon.json`——`loops/` 与 `agents/` 是 repo_only、装到宿主读不到，所以技能留一份可执行副本是**声明过**的，
  第三份才红；`ruling=` 的三值与四件收回人格自己的输出契约，技能只用 marker；③ `command-surface` 修假绿假红：
  带空格的管道分段（`git log | jq` 现在会量到 `jq`）、heredoc 正文跳过、`$( )` 与反引号剥离、行内注释截断、
  大写首词归一、`Bash(git:add:*)` 这类细粒度前缀算覆盖（测例 +1，全套 51 项绿）；④ 两份 ADR 的「全绿」验证行
  补上并行在制件的归属口径。

## 0.24.15 — 2026-10-26

- `flight-info`：人读面（`index.html`）结构重排，板子不再偏薄。
  - **排班表置顶**：原本在航班表之后，现移到最前（航班组当天排了哪些活，第一眼就看到）。
  - 顶部加**「今日收尾 N 张」**读数＋**「卡点 / 挡住」区**（阶段=hold 的票，标掌机与卡点原因，最多 8 张）。
  - 航班表之后加**「里程碑进度」**（按里程碑分组，画 已关/总 进度条；单里程碑则不显示，避免噪声）。
  - 页脚源健康区加**快照时刻**（数据新鲜度一眼可见）；每源仍带 ok/fail 圆点。
  - 全部从既有 `payload` 的 `flights`/`schedules`（含 `milestone`/`stage`/`closed_at`）现算，
    **不扩大数据模型**；手机窄屏下置顶双栏自动叠成单栏。

## 0.24.14 — 2026-10-26

- `flight-info`：加**一键接上自动更新**（`scripts/install_auto.py`，Windows）。
  把三件事按依赖收齐：① git 钩子（写进仓的*有效* `core.hooksPath`，不只是 `.git/hooks`；
  钩子只打脏标记，不同步刷、不阻塞 git）② 定时任务（`schtasks`，当前用户上下文、仅登录时、
  隐藏窗口，**无 token＝不存密码**；消费脏标记、周期调 `refresh_if_dirty`）③ 人工入口
  `refresh.vbs`（复制到板目录，`start "" /min` 隐藏窗口，无黑窗强制重建）。
  - 页面右上角加「刷新」按钮（`location.reload()` 重读磁盘最新页；真正的重生成走钩子/定时/vbs）。
  - `schtasks /Create` 被本机安全策略拒（`Access is denied`）时**降级成告警、不阻断安装**——
    钩子与手动刷新仍可用，周期刷新在能建任务的环境补。
  - 设计一个事实：静态 `file://` 页面不能从按钮直接执行本地 vbs（浏览器会下载而非运行），
    所以按钮只 reload；立刻重建靠双击 `refresh.vbs`。
  - 记一笔：`magpie/data/library` 下的技能副本是单向同步落点，直接改会被宿主复位；
    正本永远是真源仓。

## 0.24.13 — 2026-10-25

- `flight-info`：修两个让板子说假话的源缺陷（真实项目装板时实测）：
  - `tasks-table` **只认列表行**：项目侧五列表格日表被读成「0 张票」还报 `ok`——排班看得见、票全丢，
    失败不点名。现按表头列名（中英两套，精确优先、其次包含）解析表格行；列表行照旧支持，两者可混用，
    表格行另带 `milestone`。
  - `github-issues` 加 `include_closed` / `closed_limit`：只拉 open 票时，残留的 `exec/<票号>-*` 分支
    压不下去，板子把陈旧分支报成「在飞」；顺带拉已关票后按 `state_closed` 归到已收尾。
  - 测试 +5（表格解析、老写法不退化、`queries_for` 三种取值），全套 29 项绿。
  - 记一笔：`magpie/data/library` 下的技能副本是**单向同步的落点**，直接改会被宿主复位；
    正本永远是真源仓 `skills/flight-info`。

## 0.24.12 — 2026-10-25

- `tower` 1.5.3：补轻量轮例外——**排班判据/技能版本变更后，下一轮强制走 §8 全量排班**，不得以
  「无实质变化」走轻量轮；否则新分配规则不会落到现有日表（2026-10-25 实测：规则改完后塔台连走两轮
  轻量轮，日表仍是旧的主 5／副 1）。

## 0.24.11 — 2026-10-25

- `tower` 1.5.2 排班判据补「**先亲和，后均衡**」（用户 2026-10-25 口径：有些任务必须在同一机长下完成才是最佳，
  不能平均分配）：前置/解挡票、同一交付链/ADR/spec/验收上下文、同一文件域优先同车道；
  均衡只在独立项之间按**可动作票数**（不是日表行数；占行/等回执/hold 不算）做；不为凑行数拆散亲和组。
  跨表未在飞的解挡票可从原表挪到被挡车道（只改日表，不关票、不写状态）。

## 0.24.10 — 2026-10-25

- **撤销 0.24.9 的副机长班车例外**（用户 2026-10-25 复述「副机长默认不应该走定时模式」）：
  ADR-0010 D2 恢复「定时器只唤醒塔台」；AGENTS 同步；`copilot` 2.5.4 触发恢复「人工唤醒」。
  项目侧的副机长定时任务已移除；塔台班车保留（标准唤醒方）。

## 0.24.9 — 2026-10-25

- **唤醒围栏放开一条用户明示的口子**（[ADR-0010 D2](docs/adr/0010-role-wake-fence.md) 演变注）：
  定时器默认仍只唤醒塔台；其它角色要开班车须**用户明确指令**并在项目侧登记。首个例外＝某项目的
  副机长班车（每时 :30，与塔台 :00 错开），用于塔台停摆期间继续推进副表。角色之间仍互不唤醒。
- `copilot` 2.5.3：描述里的触发补「用户明确授权的定时班车」；中央库已回写（`install-receipt` 绿）。

## 0.24.8 — 2026-10-25

- **批 5·项目侧的 handoff 迁八槽**（[ADR-0016 D14](docs/adr/0016-convergence-design-and-byte-budget.md)）：
  190 件平铺件按词元分槽、按日期分月移入 `10-session`／`20-plan`／`30-research`／`40-review`；README 与 templates 留根；
  新增 `## 槽位表`（框架技能据此走「有槽位表」路径）、模板补六字段 frontmatter、H1/H5/§7 与三个门脚本同步改
  （naming 三查、cleanup 递归归档 90-archive、governance-health 纸条层递归）。全仓旧指针残留 0。
  迁移中一次自纠：README 被误搬入槽并带偏 6 处指针，当场归位回正。无框架侧代码改动。

## 0.24.7 — 2026-10-25

- **结构对齐审计（两仓逐面对照）＋修 L1 两处失配**（[ADR-0016 D13](docs/adr/0016-convergence-design-and-byte-budget.md)）：
  `kai-handoff` 不再无条件承诺 60-board（项目没有就走它的 Issue／lane 面）、不再无条件要求 frontmatter 六字段
  （无槽位表的仓按其模板写）；版本 0.3.3→0.3.4。审计结论：handoff 是唯一结构不一致的面（布局／格式／命名），
  其余已对齐或属 L1/L2 分工。布局是否统一待用户拍。

## 0.24.6 — 2026-10-25

- **批 4 收口·项目侧审计脚本总表按域拆三份**（[ADR-0016 D12](docs/adr/0016-convergence-design-and-byte-budget.md)）：
  `annex-audit-scripts.md` 71,856B → governance 40.6KB／backend 22.3KB／frontend 9.8KB ＋ 3.9KB 总索引；
  38 行逐行集合相等、无重复，索引每条都能落到分册。该仓 `governance-health` warn 5→4，`annex-*` 全部回到 64KB 内。
  无框架侧代码改动。

## 0.24.5 — 2026-10-25

- **批 4 收尾·AGENTS 机场体系七条 bullet → 三行索引**（[ADR-0016 D11](docs/adr/0016-convergence-design-and-byte-budget.md)）：
  2,143B → 846B，`AGENTS.md` 11,639 → **10,363B**（距 12KB 上限余 1,925B，⚠️ 转 ✅）。
  删前逐条做「事实→家」对照，查出「两条车道各自复查、互不替对方判空」原本只活在 AGENTS、别处无家，
  已先补进 `RULES.md` §3「车道互不代判」。无框架侧代码改动。

## 0.24.4 — 2026-10-25

- **批 4 下半·项目侧的红线收成一个家**（[ADR-0016 D10](docs/adr/0016-convergence-design-and-byte-budget.md)）：新建 `annex-redlines.md`
  （定义／处置／Git 面／与审批边界关系），RULES §6／§4／Git 约定第 4 条与 AGENTS 三处复述全部改指针；
  完整复述点 5→0。`AGENTS.md` 11,778→11,639B（五件清单留在入口，只能省 139B）、`RULES.md` 29,095→28,579B。无框架侧代码改动。

## 0.24.3 — 2026-10-25

- **批 4 上半·项目侧的 RULES 体量治理**（[ADR-0016 D9](docs/adr/0016-convergence-design-and-byte-budget.md)）：五块「查表才看」的正文
  （backend 落点表／§9 验收取数／§10 中立门禁／§11 规则↔执行者／治理产物落点，合计 12,074B）迁附录，
  RULES 只留「标题＋指针」、节号保留作锚；正文一字未改（5/5 逐字校验）。
  `RULES.md` 40,488 → **29,095B**（余量 472B → 11,865B），该仓 `governance-health` 对 RULES 由 ⚠️ 转 ✅。无框架侧代码改动。

## 0.24.2 — 2026-10-25

- **批 3 补记三处冲突的处置**（[ADR-0016 D8](docs/adr/0016-convergence-design-and-byte-budget.md)）：ADR-0142 的「塔台拉继任」停用
  （对齐唤醒围栏，原文加修订注）；handoff 边界写进该仓 README（框架八槽不采用、归档只走清理脚本、存量 37 件待批量搬）；
  轮巡周期读不到真值 ⇒ 登记不改（实例 60 与实测 63–79 分钟间接吻合）。无框架侧代码改动。

## 0.24.1 — 2026-10-25

- **收敛批 3 记账**（[ADR-0016 D7](docs/adr/0016-convergence-design-and-byte-budget.md)）：项目侧 4 件活口治理文档对齐 L1
  （角色表压成正本指针、10 处数字改指针、ADR-0137 令牌条加用户批准修订注）；该仓 `governance-health` 红 4→3
  （剩余 3 条是历史日表超限，存量证据不动）。本版只记读数与三处未动冲突，无框架侧代码改动。

## 0.24.0 — 2026-10-25

收敛设计（[ADR-0016](docs/adr/0016-convergence-design-and-byte-budget.md)）批 2：把「数值判据多处复述」与「sources 死指针」两条收掉。

- **F5 两处可调数值收成单点**（家＝`loops/loop-protocol.md`）：在飞名额（§一）与日表行数区间（§零）的 **10 处复述**
  全部改成指针（kai-mode 路由表、pilot 描述与 CONTINUE 行、tower 描述/来源注/排班步、ceremony 原则、set-kai-mode 迁移表、README 两处）。
  `docs/canon.json` 增 `pilot-wip`／`day-table-rows` 两条判据键，`canon-dup` 扩面到安装面技能；
  **接口字面（如 `verdict=pass`）不登记**——它是审查与适配之间的字面契约，不是可调数值（ADR-0016 F5 的边界）。
  首跑当场咬住我漏改的半句（`tower/SKILL.md` 排班步里的「5–10 行照排」）。
- **F7 `sources[].resource` 有了机械检查**：`broken-link` 扩面——路径型 resource 必须指向随装件
  （本技能自己的文件或 `skills/<名>/…`，支持花括号展开）；含空白的条目视为自然语言出处不判；`install: manual` 豁免。
  首跑量到 **4 处指向框架仓文档的死指针**（`kai-boom-idea-log`、`principle-one-semantics-one-home` ×1、
  `kai-handoff`、`flight-info`），已改成非路径表述；`kai-handoff` 两条指向同一文件的资源合并成一条。
  现读数：17 份 SKILL.md 相对链接全在、**sources 随装件路径 20 条全在**。

## 0.23.0 — 2026-10-25

收敛设计（[ADR-0016](docs/adr/0016-convergence-design-and-byte-budget.md)）批 1：把四处「只有正文、没有尺」的漏洞堵上。

- **F1 塔台令牌有了实现件**：新增 `skills/tower/scripts/tower-token.py`（`acquire`／`heartbeat`／`release`／`who`）——
  落点读实例 `paths.state_dir`、原子写、过期阈值＝`tower_cron.interval_min × 2 + 5`、缺件三格不猜路径；
  退出码三态：0 成／1 退位（他人在飞或不是持牌人）／2 缺件。`tower/SKILL.md` 的令牌正文压成四行命令＋指针，
  文件字节 **−104B**（机制住脚本，正文只留怎么用）。此前 16 处正文、0 个脚本，靠 agent 手工建删 JSON。
- **F2 既有实例有了校验口**：新增 `scripts/check-instance.py --repo <项目仓>`，五条断言（叶子键集与模板逐键相等、
  零占位、零机器绝对路径、登记落点逐个 stat（门值按「脚本＋子命令」解析）、日表 pattern 对得上盘上文件）；
  键口径**直接 import doctor**，不写第二把尺。刚装完还没建的落点只提示不判红。
- **F3 框架猜测不再冒充项目事实**：初始化器落盘前把路径型缺省逐个 stat，不存在 ⇒ `null` 并打印
  （`registry.rules.dir`／`registry.skills.*`／`runtime.*.rel`／`runtime.deps.check_dir_rel`）；
  问答答案型落点（日表／交接／想法／state_dir）保留原值、只提示按需生成。
- **F4 反膨胀有了尺**：doctor 新增第 27 项 `payload-budget`——按层卡字节（`AGENTS.md` ≤12KB／协议正本 ≤40KB／
  适配说明 ≤16KB／安装面 `SKILL.md` ≤40KB／技能内其它 md ≤64KB，与项目仓体量上限同尺），**绿也打印每层最大件与余量**。
  当前：`set-staff/SKILL.md` 31.0KB 最紧（77%），合计 151KB。
- 迁移验收改调 `check-instance`（set-kai-mode 4.8.1→4.9.0），不再让人手工对账键集。

## 0.22.1 — 2026-10-25

- **交接骨架不再无条件铺八槽**：项目 `handoff/README.md` 已在、且没有「槽位表」⇒ 初始化器跳过八槽并打印分歧
  （按缺件登记，不静默）。首例实测撞到的形状：某真项目的手册明写「本目录禁子目录」，其 `handoff-naming-check.py`
  把非 `templates` 的子目录判为 problem 并在 pre-commit **硬拦**，而 TTL 清理脚本用 `iterdir()` 只扫根
  ⇒ 八槽铺进去＝两套存放约定并存＋子目录里的件逃出 TTL＋撞它自己的门。空仓回归照旧铺 8 槽＋`templates`。
- **交接技能同步让位**（`kai-handoff` 0.3.1→0.3.2）：流程第 1 步与失败降级表各加一条——项目 README 无槽位表时
  按该仓自己的存放地／命名／TTL／门禁写，不造子目录；框架的槽位与 frontmatter 六字段只在有槽位表的仓生效。
- **初始化器 ADR 目录那行打印改口径**：已有 ADR 的仓印「不动（不写「从 0001 起编号」占位）」；
  此前印的「只补空目录占位」与 0.22.0 已改的行为不符（会报一个不发生的动作）。

## 0.22.0 — 2026-10-25

- **schema 4 复量再收三键**（[ADR-0015 D5](docs/adr/0015-schema-4-keys-with-consumers.md)）：删顶层 `repo_root` 与
  `runtime.main_tree.{discover,env_fallback}`。读数：安装面 53 份（`skills/`＋`loops/`＋`agents/`＋`adapters/`）里
  `main_tree`／`git_common_dir`／`KAI_MAIN_TREE`／`env_fallback` 命中 0 处；`repo_root` 只作 `skills/flight-info/flightinfo/*.py`
  的形参与 `ctx["repo_root"]`（运行时上下文）出现，无人按配置键读。叶子键 44→**41**、顶层段 11→**10**。
- **键数不再手写**：0.21.0 那条与 ADR-0015 首版一共写了三个数（88→44、段 19→12、Consequences 的 41），两个口径、互不一致。
  ADR-0015 D5 记下可复跑量法（doctor `_cfg_leaves`：不计 `schema`／`_note_*`）与三版读数表 88／17 → 44／11 → **41／10**；
  「段 19→12」量法没写明、复现不出，作废。README 与 0.21.0 那条同步更正。
- **`registry.playbooks[]` 行形状有了按名读者**：入口技能剧本段写出「一行四格」（`name`／`trigger`／`route`／`notes`）。
  此前四字段只活在模板示例里，逐键量具判为零读者（技能 2.5.2→2.5.3）。
- **初始化器两处实测缺陷**（在首个真项目实跑时撞到）：① 计划打印写死清单默认 `docs/adr`，答的是别的目录也照印默认
  ⇒ 改印答出来的目录，并注明是新建还是已存在；② ADR 目录已非空时仍写「从 0001 起编号」占位（在已有 137 号 ADR 的仓里是假话）
  ⇒ 只在目录为空时写占位。
- **初始化器「下一棒」补两条**：`gates` 值可带子命令（读取端按 `python <值>` 插值，例 `scripts/scope-check.py close-gate`）；
  `paths.audit_dir`／`module_cards`／`dashboard` 按本仓实有落点补、没有的留 null。
- **迁移段删除清单补全**（set-kai-mode 4.8.0→4.8.1）：schema 3→4 的「沿用」里去掉 `repo_root`，「删除」里补 `runtime.main_tree` 段与顶层 `repo_root`。
- 首例真项目实例落地：`某项目/.ai/kai-mode.project.json`（41 键与模板逐键相等、零占位、零机器绝对路径；
  14 个登记落点逐个 stat 通过；三门按该仓 AGENTS.md 实测值填；六人格模型全 null＝宿主默认）。

## 0.21.0 — 2026-10-25

- **schema 4：配置实例只留有消费者的键**（[ADR-0015](docs/adr/0015-schema-4-keys-with-consumers.md)）：按 `段.键` 点号形对全部活契约
  （16 个自动技能正文与脚本、`loops/`、`agents/`、`adapters/`、`scripts/`、`schemas/`、AGENTS、README）逐键取证，叶子键 88→44、顶层段 17→11（doctor `config-instance` 口径；发布时手写的「段 19→12」量法不明，0.22.0 作废）。
- 删：`wip`／`limits`／`approval`／`acceptance`／`audit`／`execution` 六段（名额/重试/审查独立/风险闸的家＝单票闭环协议与仓库红线，
  宿主工具契约的家＝`adapters/<宿主>.md`，实例里那份抄本没人读）＋ `gates` 12→3 键、`issue` 去 `ready_label`/`milestone_gating`、
  `tower_cron` 只留 `interval_min`、`runtime.deps` 只留 `check_dir_rel`。
- 更正上一轮的量具偏差：`paths.audit_dir`／`dashboard`／`module_cards`、`issue.verdict_marker` 其实有读者（塔台与协议按名读），本轮保留；
  0014 的「60 个零读者」是裸 token 匹配造成的误报，已在该 ADR 内标注更正。
- 缺省值再收一遍：`paths.audit_dir` → null（本项目没这记录面就如实报缺件）、`paths.state_dir` → `.git/kai-mode`（不再借别仓命名空间）、
  `set-kai-mode` 第 9 问缺省改空、依赖自检的包管理从 `pnpm` 改为按项目锁文件判定。
- 同步：`config-instance` 与解耦门的 models 检查认 schema 3/4；`set-kai-mode` 迁移腿改 2→3→4 并列明删除清单与验收；测试夹具升 schema 4；
  README 的「上限全部进项目配置 `limits`」改指 `loops/loop-protocol.md`。26 项全绿。
- 存量 schema 3 实例不自动改写：迁移由 `set-kai-mode` 走，逐字段 diff、多出来的键列给用户点头才删。

## 0.20.0 — 2026-10-25

- **配置实例零虚构值**（[ADR-0014](docs/adr/0014-config-instance-no-invented-values.md)）：从干净 clone 实跑 `init-project` 对账，
  量出 6 处漂移、本轮修 4 处硬矛盾——7 处 `<占位>` 落盘、`gates` 12 键全是本仓门名（用户项目里 0 个存在）、
  宿主两处（`host.adapter` 与 `execution.preferred`／`fallbacks`）、包管理与前端目录等本仓布局被当缺省塞给用户。
- 模板：没被十一问填到的键一律 `null`；`init-project.py` 加 `drop_placeholders()` 机械保证「占位不落盘」并打印被抹的键；
  第 9 问缺省从 `scripts/captain-preflight.py` 改空（别仓的门名不再自动进用户实例）。
- doctor 新增第 26 项 `config-instance`：实跑初始化器 → 断言叶子键集与模板逐键相等、零占位、零机器绝对路径、
  `gates` 非 null 只能来自问答清单；红绿回归 3 条。25→26 项口径同步 AGENTS／package-layout／domain。
- **量具有偏差**：同轮报的「60 个零读者」按裸 token 匹配，误伤了 4 个确有读者的键（`paths.audit_dir`／`dashboard`／
  `module_cards`、`issue.verdict_marker`——塔台与 loop 协议按名读它们）。ADR-0015 改按 `段.键` 点号形重取证据后再删。

## 0.19.0 — 2026-10-24

- **安装面零开发史**（[ADR-0013](docs/adr/0013-installed-payload-no-dev-history.md)）：新用户装完拿到的不再是我们仓的决策史。
  实测 16 个 `install:auto` 技能的 37 件 payload 里混着 70 条框架仓链接（私有仓＝死链）、27 处 `ADR-NNNN`、
  73 处 `docs/adr` 路径、18 处把维护者门禁 `scripts/doctor.py` 当用户验收步骤——现全部为 0。
- 改法：出处链接去链留文、`## 正本` 列表与「落地 000X」引言删除、frontmatter `sources` 只留随装件（`kai-mode` 空成 `[]`）、
  维护侧件改写成「框架仓 `loops/loop-protocol.md`（不随技能安装）」这种名称＋路径，判据留在技能正文。
- doctor 的 `payload-refs` 从「框架 URL 路径存在性校验」换成五条禁列实量（URL／ADR 文件名／ADR 编号／维护者门禁／装不走的相对链接），
  `install:manual` 件豁免；测试改成红绿各 4 条（含 `env-doctor.py` 合法反例）。项数仍 25。
- 口径回写：`docs/skill-layout.md` 定引用正本，`docs/package-layout.md` 硬规矩 4 与「维护侧引用」节改判据，
  删掉私有仓 404 访问说明；`docs/agents/domain.md` 现行裁决加 0013。
- **历史净化（2026-10-25 执行）**：`git filter-branch` 逐提交抹掉 `skills/**` 历史件里的四类 token（豁免 manual 件）。
  验收：提交数 60 不变、`main^{tree}` 前后同为 `a22d134`（现行内容面一字未动）、215 个历史 blob 版本 token 归零；
  远端 `4104cea → ea3ce62`（`--force-with-lease`）。备份与别的机器要对齐的动作见 ADR-0013 执行记录。

## 0.18.2 — 2026-10-24

- **本仓开发流水出库**：外部用户 clone 到的应是干净的方法论＋安装包。`handoff/` 的 3 份日期目录件
  （评审、重造交接／方案）与 `50-comms/2026-10/.gitkeep` 用 `git rm --cached` 移出索引，盘上证据不删。
- `.gitignore` 屏蔽 `handoff/*/YYYY-MM/` 与 `handoff/60-board/*/*.md`（槽位与看板状态的 `.gitkeep` 保留）。
- doctor 的 `tracked-cache` 加一轴：跟踪文件里出现本仓 handoff 流水 ⇒ 红；规范四件＋槽位占位放行，
  清单不在（用户项目）时该轴不适用。当前仓库 0 命中，新增红／绿各一条回归用例。
- 口径落点：`AGENTS.md` 红线补「this repo's own handoff records」，明细写进 `docs/package-layout.md`
  新「GitHub 上的仓库可见面」一节，`manifests/package-layout.json` 的 `_repo_only_note` 同步。

## 0.18.1 — 2026-10-24

- **开发数据不入库**：AGENTS 红线补「Commit/push development data」；`.gitignore` 扩到
  会话/日志/DB/缓存/验证报告/agent 数据。
- doctor 的 `tracked-cache` 扫面扩到 `.db`／`.sqlite*`／`.log`／`.jsonl`／`.tmp`／`.pid`
  与根级 `agent-data/`、`verify/`、`logs/`、`.cache/`；当前仓库 0 命中。
- `docs/agent-data-layout.md` 补 §7：运行数据不进 git，验证报告留在数据根。

## 0.18.0 — 2026-10-24

- **Claude Code 适配**：新增 `adapters/claude.md`（探测、起角色、项目级 `.claude/agents/` 人格、
  只读权限、模型、付费边界）；`adapters/README.md` 补 Claude 起岗位指针。
- **全局 agent 数据根**（[ADR-0012](docs/adr/0012-global-agent-data-root.md)）：`KAI_AGENT_DATA_ROOT`；
  Claude 用 `CLAUDE_CONFIG_DIR`、Codex 用 `CODEX_HOME`、OpenCode 用仅进程生效的 XDG 启动包装；
  项目数据仍由项目自管。
- 新增 [`docs/agent-data-layout.md`](docs/agent-data-layout.md) 与 `scripts/setup-agent-data.ps1`
  （dry-run／Apply／Migrate／OpenCodeLauncher；备份用户环境；复制不搬家；符号链接用 junction）。
- 本机落地：Claude Code 2.1.310 全局安装；Claude／Codex／OpenCode 配置与认证已复制到新根；
  OpenCode 大 DB 与 Codex 历史保留旧路径；Qoder 应用自管不改，已登记为例外。
- `set-kai-mode` 4.7.0：装机时按 `docs/agent-data-layout.md` 核对全局数据根。
- 适配器实测版本同步：Claude Code 2.1.310、Codex 0.164.0-alpha.11.1、OpenCode 2.1.4。

## 0.17.2 — 2026-10-24

- **引用口径收尾**：`docs/package-layout.md` 注明仓库当前为私有，绝对出处链接需仓库访问权限；
  无权限用户会 404，但技能运行不依赖链接。
- `vendor/README.md` 说明上游文档的 `./src/...` 等示例链接不是本仓文件、不参与 `broken-link`，
  不改 vendor（避免 `vendor-sync --check` 漂移）。
- `payload-refs` 增框架 URL 路径校验：指向 `kaikaikid/kai-mode` 的 `blob|tree/main/<path>`
  必须在本仓真实存在；附「缺失路径红、存在路径绿」用例。

## 0.17.1 — 2026-10-24

- **清理退役看板目录**：删除 `skills/航班信息`、`skills/set-航班信息`（v0.10.0 起由 `flight-info`
  取代；删除前确认无未提交件，git 历史可恢复）。
- doctor 移除 `LEGACY_LOCKED` 兼容分支：`unregistered-skill` 恢复严格「盘面==注册表」；
  `skill-tests` / `host-neutral` 不再按目录名跳过。
- `manifests/package-layout.json` 移除退役目录注记；ADR-0003 演进注改为「已从仓内移除」。
- `docs/canon.json` 移除两个退役目录的豁免项；首次审计记录补「已执行」收尾注。

## 0.17.0 — 2026-10-24

- **解耦收口**：活跃技能 payload 里 77 处指向本仓 `docs/`／`loops/`／`agents/`／`adapters/`／
  `handoff/`／`schemas/` 的相对链接改为 GitHub 绝对出处 URL；安装副本不再依赖本仓目录结构，
  技能内部与兄弟技能相对链接保留。
- doctor 新增第 25 项 `payload-refs`：安装面 Markdown 只能链自身、兄弟技能或 http(s)；
  出现本仓开发件相对路径即红，附回归用例。
- 修正 ADR-0003 活口：塔台表与部署步骤去掉「kai-mode 唤醒」；角色/唤醒器分离注记标明被 0010
  收窄；中文看板目录补退役演进注。
- `manifests/package-layout.json` 补 `.gitattributes`／`.gitignore` 与退役目录注记。
- 相关技能补丁版本：copilot/pilot 2.5.1、ground-crew 1.2.1、kai-mode 2.5.1、loop 5.3.2、
  principle-one-semantics-one-home 0.1.1、set-kai-mode 4.6.1、tower 1.4.1、flight-info 1.1.1。
- 验证：doctor --with-tests 25 项全绿；仓级 `scripts/tests` 66 条 ＋ 技能测试目录 29 条。

## 0.16.0 — 2026-10-24

- **三层打包边界**（[ADR-0011](docs/adr/0011-package-layout-three-layers.md)）：新增
  `manifests/package-layout.json`，把本仓开发件、宿主安装件、项目生成件分开；安装面只装
  `install:auto` 的运行件，项目骨架只从清单生成。
- 技能安装面排除 `tests/`、`__pycache__`、`.pytest_cache`、`*.pyc`；`magpie-sync.py` 的复制／比对／
  回执统一走 `payload_files()`，`apply` 备份后清掉库里残留的开发件。
- `init-project.py` 改读清单（不再硬编码槽位与复制源）；新增 `templates/GLOSSARY.md`；空
  `docs/adr/` 写 `.gitkeep`，结构能被 git 带进用户项目。
- doctor 新增第 24 项 `package-layout`：静态校验 ＋ 临时目录实跑初始化器，生成集合必须与清单
  逐件相等；`install-sync` 同时量库内残留开发件。
- 回归测试：源仓有 `tests/` 允许、安装面含 `tests/` 才红；交接历史作骨架源即红；骨架源缺失即红。
- 看板脚本移入 `kai-handoff/scripts/` 随技能安装（框架仓保留兼容入口）；交接骨架文档去掉本仓专名、
  ADR 链接与框架仓命令，改为项目中立写法。`kai-handoff` 0.3.0。

## 0.15.0 — 2026-10-24

- **角色唤醒围栏**（[ADR-0010](docs/adr/0010-role-wake-fence.md)）：`ground-crew`／`tower`／`pilot`／`copilot`／`kai-mode`
  之间不互相拉起/唤醒；只有**人工**与**定时器（仅塔台）**能唤醒角色。`kai-mode` 只推荐命令，不调用会话创建口。
- 塔台发现机长停摆：只写日表备注/Issue/播报，交人工唤醒继任机长；不自己开新会话。
- 适配器里的宿主启动命令统一标注「仅人工执行」；`set-kai-mode` 的 shell 启动档只用于唤醒塔台，其它角色人工。
- `docs/canon.json` 增 `wake-fence` 判据键，角色技能出现禁止的自动拉起短语即红；AGENTS 增 Wake fence 段。
- 相关技能版本：tower 1.4.0、pilot/copilot 2.5.0、kai-mode 2.5.0、ground-crew 1.2.0、set-kai-mode 4.5.0。
- 相互拉起的正式设计留待后续 ADR；在此之前本围栏是硬约束。

## 0.14.1 — 2026-10-24

- **角色与唤醒器分离**：明确塔台是独立岗位，定时器只是唤醒方之一；60 分钟是默认唤醒间隔，不是塔台定义。
  人工 `/塔台`、kai-mode 入口、定时器三路都只是“唤醒塔台”，无定时口时塔台照常可人工运行。
- 术语收敛：`塔台定时器` → `唤醒定时器`、`塔台任务` → `唤醒任务`、`定时器拉起的塔台` → `定时器唤醒的塔台实例`；
  同步 README、塔台/机长/副机长技能、set-kai-mode、ADR-0003/0004/0006、Qoder/opencode 适配器与配置模板 `tower_cron._note`。
- ADR-0006 增“角色与唤醒器分离”横幅；ADR-0003 增演变注。判据归属不变。

## 0.14.0 — 2026-10-24

- **语义审计入场**：新增 manual 技能 `harness-audit`（盘点器 + Keep/Improve/Update/Retire/Merge 判词，落
  `handoff/40-review/`），补 doctor 的“形状绿、语义盲”；不做硬门（[ADR-0009](docs/adr/0009-harness-audit-install-profiles-and-host-neutrality.md) D1）。
- **安装档位/回执/备份**：`manifests/install-profiles.json` 定 `core`（8 条）/`full`（16 条）；`magpie-sync`
  支持 `--profile`，库根回执记来源根/HEAD/档位/技能清单/哈希；写库前备份到 `<库根>/.backups/`（保留 5 份），
  异常或回写后漂移自动还原（D2）。
- **评审模式与收口**：`reviewer` 增 `silent-failure` 模式（空 catch/吞异常/危险 fallback/丢栈/缺 timeout）；
  `agents/dispatch.md` §10 增委派完成契约（最终消息即交付物、谁派谁收、不许以等后台 agent 结束回合）（D3）。
- **宿主中立与 YAML 形状**：doctor 增 `host-neutral`（宿主专有 token 只许住 `adapters/`）与 `frontmatter-yaml`
  （未加引号 `': '`、`@`/反引号开头）；`set-kai-mode` 的 Qoder 细节改指 `adapters/qoder.md`（D4）。
- **doctor 19 → 23 项**：新增 `frontmatter-yaml`、`install-profiles`、`install-receipt`、`host-neutral`；
  `--with-tests` 现在同时跑技能测试与仓级 `scripts/tests`，测试红＝门红。
- **P0 收敛**：模板 `interval_min` 30→60、playbooks route 改英文目录；`init-project` 写 `issue.platform`/
  `issue.boom_summary_ticket`/`host.adapter`，不再写无消费方的 `tracker.source`/`registry.ideas_pool_issue`；
  40 行回执统一为硬上限；ADR-0003 子代理上限、ADR-0006 过期阈值（125 分钟）对齐；README 与 `set-kai-mode`
  的过期路径/“九个技能”/schema 2 说法清理；补 `GLOSSARY.md` 与 `templates/verification-skill/SKILL.md`。

## 0.13.0 — 2026-10-24

- **六人格去 `kai-` 前缀**（[ADR-0008](docs/adr/0008-persona-model-config-and-host-adaptation.md) D1）：`agents/explorer.md`、
  `librarian.md`、`planner.md`、`worker.md`、`reviewer.md`、`visual-designer.md`，`name` 与文件名同名，正文互指改裸名。
  前缀的动因（中央库同名覆盖、`magpie-sync apply`）只对 `skills/` 成立——人格不经中央库安装，故不存在冲突。
- **术语归位（D2）**：四角色正式称**岗位**（会话身份，管权责），人格＝委派契约；删 `metadata.role`（与六人格 1:1、零信息）。
  `handoff` 的 `owner_role`／`persona` 两字段照旧承载，措辞统一。
- **六档词表退役，模型归用户（D3）**：删 `models.tiers`／`default`／`roles`；改 `models.agents.<人格>.model`（`null`＝宿主默认）。
  `scripts/init-project.py` 由十问扩到**十一问**（回车全默认／填一个模型名六个共用／`n` 逐个填；`--answers` 键 `agent_models`）。
- **人格 frontmatter 只留 `access`（D4）**：`role`／`tier`／`spawn`／`output` 全删（前三个无消费者，第四个与正文重复）；
  正文上限从自造的 35 行改回规范的 500 行，四小节降为建议。
- **宿主落法改为方法论（D5）**：删投影脚本与 per-host json、删无校验器的 `agents.schema.json`；
  新增 [`adapters/README.md`](adapters/README.md)——探测四步／六家落法对照／三级降级／缺件登记／装完自证／边界。
- **`vendor/` 纳入 git 跟踪 ＋ doctor 第 19 项 `vendor-sync`（D6）**：此前 `git ls-files vendor` 为 0，克隆出来缺 6 个技能；
  现在未跟踪即红、本机无镜像则 skip、有镜像比漂移。
- **入库 `security-audit`（D7）**：`vendor/skills/security-audit`（上游 `cloudflare/security-audit-skill`，MIT，`LICENSE` 随件，
  原样不改名不登记）。它是**父级编排**型六阶段漏洞猎取，接在 `reviewer` 的 `security` 模式上，不为它新增人格；
  需要 node 与 OS 沙箱，无沙箱时结论最高 `needs_validation`。
- **doctor 项数 18 → 19**；`agents-contract` 收窄到规范派生规则（顶层键／name==文件名／`metadata` 只许 `access`／正文 <500／
  零外链／零 slug／README 两向一致／`persona` 有家）。

## 0.12.0 — 2026-10-24

- **子代理人格层按行业规范重建**（[ADR-0007](docs/adr/0007-agents-layer-generic-contract.md)）：人格 frontmatter 只留规范顶层字段
  （`name`/`description`/`version`/`license`/`compatibility`/`metadata`），自有语义 `role`/`access`/`tier`/`spawn`/`output`
  全部进 `metadata` —— Agent Skills 规定的唯一合法扩展位。正文固定四小节（我是谁／范围与权限／输出契约／交棒）、≤35 行、零外链。
- **人格收成 6 个**：撤销 `kai-archivist`，能力降为 `kai-explorer` 的 `large-source` 模式（依赖多数宿主没有的 1M 宽窗）；
  确立「模式先于人格」——新增能力先加 `mode`，不加文件。
- **一源多投影**：新增 `adapters/opencode.json`（`tier_models`／`access`→`permission`／`spawn_deny`／`emit_to`）＋
  `scripts/agent-emit.py`（`--host` 生成、`--check` 报漂移）。人格不再写工具名与模型 slug，六家六种权限写法由投影表吸收。
- **doctor 加两项门禁（16 → 18）**：`agents-contract`（顶层键白名单／name==文件名／metadata 枚举／四小节／零外链／
  README 表两向一致／handoff `persona` 有家）、`canon-dup`（退役词黑名单 ＋ 判据键唯一家，`docs/canon.json` 为正本）。
- **清退平行正本**：`skills/staff/playbooks/` 七件按归位表逐节归位后删除（判据进 `loops/loop-protocol.md` §七、
  派发策略进 `agents/dispatch.md`、审批红线进 `AGENTS.md`），`skills/staff/SKILL.md` 的「七件剧本」改为「正本地图」一张表。
- **根因治理**：`AGENTS.md` 增「一类判据一个家」归属表与 Red lines 表；退役词（租约／班次／按铃／Coordinator／合同哈希／
  五角色／Group-A）在 adapters、tower、set-kai-mode 里清零。
- **修两处断句**：`agents/kai-*.md` 与 `loops/loop-protocol.md` 里批量替换留下的 `> ），…` 残句全仓清零。

## 0.11.0 — 2026-10-24

- **看板人读面按 Diagram Design 的 editorial 皮肤重做**（`flightinfo/render.py` 的 `CSS` 常量）：
  纸／墨／次字／赭四色 tokens、标题衬线＋正文无衬线＋票号等宽、发丝线代替阴影、圆角 ≤8px、间距 4 的倍数；
  跟 `prefers-color-scheme` 出整套暗色。**赭色只留两处**（方向句红线、阶段轨焦点数字），
  源失败时才多一个赭点——同一个语义：有活要干。
- **版式改结构**：页头（`RUN <run_id>` 小标 ＋ 衬线大标 ＋ 生成时刻）→ 方向句 → **阶段轨**
  （一条带子＋发丝分隔，链外阶段挂虚线右侧）→ 次级读数 → 航班表 → 排班表 → 源状态。
  原「五张等宽 KPI 卡」取消（等宽卡片是反模式），`view.kpis` 退役，改 `view.focal_stage` /
  `view.font_source` / `view.metrics` / `view.labels` / `view.eyebrow`。
- **字体缺省走本地栈，零网络**（国内 `fonts.googleapis.com` 不可达会拖首屏）；要正版字体设 `view.font_source: "web"`。
- **修三处真 bug**：①链外阶段（可领／挡住）名字掉成「未定」——`collect` 的阶段名表只收了 `stages`；
  ②航班行按 `stage` 字母序排（closed→flying→hold…）——`build_summary` 改按阶段链顺序，同阶段新的在前；
  ③`next_label` 与阶段名相同时界面重复一遍——相等即不显示。
- **KPI 加 `by_stage`**（`{阶段key: 张数}`），自定义阶段也认；`closed` 单独成项。
- **测试** 21 → 24 项（链序、链外阶段名、下一步去重）。

## 0.10.0 — 2026-10-24

- **看板展示层重做为 `flight-info`**（原 `航班信息` 退役，目录被环境锁死待人工删）：
  - **数据落 SQLite**：`schema/001-init.sql` 定义 `flight` / `evidence` / `schedule_row` / `source_run` / `board_run`
    ＋ `v_flight` 视图；一板一库（`board.db`）。只用标准库 `sqlite3`。
  - **模块化解耦**：`db`（唯一碰库）← `stage`（纯判据）← `sources/*`（一源一文件，不连库）← `collect`（编排合并）
    ← `render`（只读库出两个产物）、`config`（加载校验定位）。加源＝加一个模块 ＋ REGISTRY 一行。
  - **渲染不再烘焙进板**：板目录只留 `board.config.json` ＋ `board.db` ＋ 产物；改渲染逻辑一处全生效。
  - **装配合并**：不再单独设装配技能，用 `scripts/init_board.py`。
- **触发层改成「钩子只打标记 ＋ 有脏才刷」**：`install_hook.py` 写 `.git/flight-info-dirty`（退出码恒 0，绝不阻塞 commit），
  `refresh_if_dirty.py` 有脏才刷、刷完清标记。避免 commit 等几十秒联网。
- **中文只作唤醒词**：`name: flight-info`（Flight Information），`metadata.alias: 航班信息`，口令 `/航班信息` 照旧。
- **doctor 两处改进**：`skill-tests` 无 pytest 时退化到标准库 `unittest`、跳过 `LEGACY_LOCKED`；
  `install-sync` 遇源件拦读记 `skip` 并点名。**16 项全绿（0 红 0 跳过）**。
- **测试**：`tests/test_flightinfo.py` 21 项（判据优先级、frontmatter 解析、跨源合并、库幂等、视图只认最新轮、
  配置校验、KPI、摘要裁剪、端到端）。全绿。

## 0.9.1 — 2026-10-24

- **看板确立三层**：数据层 `handoff/60-board/`（卡片，AI 读写）＋ 展示层 `航班信息`（人读 HTML ／机读 `board.json`）
  ＋ 触发层（git 钩子 `post-commit`/`post-merge` ＋ 系统闹钟）。层间**只靠触发层连，不共享文件**；展示层单向只读。
- **`航班信息`／`set-航班信息` 恢复为正式件**：重新登记 registry（`kind: framework`、`install: auto`），
  `LEGACY_LOCKED` 清空。它们不是旧项目遗留，是航空体系看板的展示形态。
- **去「板工坊」旧称**：两份 SKILL.md 一律改称「看板展示形态／装配面」，与 `docs/` 用词对齐。
- **清具体项目痕迹**：板配置样例 `.design/航班信息/HTML` → `boards`；删 `~/.codex/ysk/notes.jsonl` 源与对应视图段；
  去掉 `判据出处：项目仓 ADR-xxxx` 注记；`set-kai-mode` 里写死的 `.design/` 落点改为「板库根＝板配置 `output.root`」。
- **修死引用**：`set-kai-mode` 装机清单里的四角色目录仍是改名前的 `{地勤,塔台,机长,副机长}`，改为 `{ground-crew,tower,pilot,copilot}`。

## 0.9.0 — 2026-10-24

- **只留 kai-mode 自己的东西**：旧项目设计吸收稿、Codex 退役契约（`subagents/`）、迁移档（`MIGRATION.md`）、
  旧项目 ADR 注记与「重述自项目仓」段落、pstack 署名 —— 全部出仓，
  备份在仓外隔离区（未硬删）。技能 17 → 15。
- **塔台轮巡 30 分钟 → 1 小时**：`0003`／`0006`／`tower`／`set-kai-mode`（cron `0 * * * *`）／项目配置模板／`loop-protocol` 同步。
- **通用方法改原样拉取**：`vendor/skills/`（tdd／code-review／diagnosing-bugs／domain-modeling／to-tickets／writing-for-agents）
  ＋ `scripts/vendor-sync.py`（`--check` 校源与副本一致）＋ `vendor/manifest.json` 逐文件 sha256。
  **不改内容、不改名、不登记 registry**，`skills/` 只留本仓设计件。
- **`handoff/` 增 `50-comms`**：角色之间传话（`msg`／`ask`／`answer`／`notice`），配 `templates/COMMS-template.md`；
  与 `60-board`（派活）分工固定：要人干活走看板，只让人知道走这里。
- **新装项目走 QA**：`scripts/init-project.py` 十问 → 生成 `.ai/kai-mode.project.json` 实例，
  并把 `handoff/`（八槽＋规范＋模板）与 `docs/`（`adr/` ＋ `GLOSSARY.md`）作为**组件**一起铺，已存在不覆盖。
- **doctor**：`PermissionError` 记 `skip` 而非红（红要能修）；`handoff-slots` 认 `50-comms` 与四个沟通类型词。

## 0.8.0 — 2026-10-24

- **新增一个技能**：`kai-boom-idea-log`（想法入库）——地勤「分流」步的方法与模板正本。
  这是本批唯一满足特化判据的一份：落点与发布动作由本仓角色分工决定，上游那份写死了单项目票号与目录。
- **确立 fork 判据（写进契约）**：只有「判据由本仓设计 ＋ 有本仓接口 ＋ 不 fork 就没有家」三条全中才特化入库并加 `kai-` 前缀；
  **通用方法一律按上游名引用，不 fork、不改名、不登记**。落在 `docs/skill-sources/workflow-skills.md` §2 与 `docs/skill-layout.md` §1。
- **六个按上游名引用**：`tdd`（施工）、`code-review`（审查）、`diagnosing-bugs`（诊断）、`domain-modeling`（定稿·术语）、
  `to-tickets`（定稿·拆票）、`writing-for-agents`（写文档）。方法住上游，流程仍住 `loops/loop-protocol.md` 与角色技能；
  `loop`／`kai-mode` 的 `dependencies` 改为写上游名。
- **素材库**：`docs/skill-sources/workflow-skills.md`（打包摘要 ＋ 逐源结论 ＋ 对账四步），`sources.json` 13 条：
  2 `adopted`、6 `referenced`、2 `watching`（`prototype`／`pr`）、3 `dropped`（`research`／`implement`／`grilling`）。
- **技能总数 16 → 17。**
- **收工门禁回归单一正本**：门禁脚本归项目仓（配置实例 `gates.captain_preflight`），框架不再自带副本；
  `pilot`／`copilot`／`loop` 三处命令改为读配置门，`null` 即报缺件。同步修正车道口径为 `main|deputy`。
- **补两处闭环缺口**：`tower` 增「验证命令」（发货前核提交、关票门、收尾门各一条）；`kai-handoff` 增「失败降级」（判不出槽、类型词未登记、门禁红、超寿命、票状态五类）。

## 0.7.0 — 2026-10-23

- **提示词真正瘦身**：`机长` 7253→约 3.2k 字节、`副机长` 7170→约 1.4k 字节、
  `loop` 6154→约 1.3k 字节；三份合计约 5.9k 字节，较 0.6.0 降约 71%。
- **围栏 / 负担分层**：硬约束只留不写码、不 push / 合并 / 关票、不写日表、不改 AC / 判词、
  单写手、同文件域不并行、审查新上下文、红线只停该票、收工复查。派几个子代理、拆活方式、
  回执与评论详略、机动子代理都归自决，不再写成「必须 / 禁止」。
- **宿主中立**：预检只依赖 `python + git + gh`，不引用任何宿主专有 API；技能正文只留
  `/机长` / `/副机长` / `/kai-mode` 入口。
- **单一详细源**：流程细节只留在 `loops/loop-protocol.md`；三份技能只写启动、围栏、自决、
  收工复查和断点，不再复制七步闭环与审查细则。
- **与 #1877 对齐**：子代理不设数量硬上限，任务级 WIP 仍是一机长同时最多 2 张 issue。

## 0.6.0 — 2026-10-23

- **去掉子代理编制上限（用户拍板）**：`机长` / `副机长` / `loop` / `loops/loop-protocol.md` / `README.md`
  同步改为「一机长同时最多 2 个 issue；子代理按需展开、不设数量硬上限」。保留每票 1 施工 + 1 审查、
  审查必须新上下文、单写手、同一文件域不并行这四条硬线；机动子代理由固定 2 个改为按需拉起。
- **收工前强制复查**：三份技能与协议正文补「手上票做完后重新读日表与 Issue；有新排班继续跑，
  确认无新任务才停」，堵住「读到旧表就提前收工」。

## 0.5.0 — 2026-10-22

- **航班信息板定时刷新落地（零 token、跨 agent）**：新增 `skills/航班信息/scripts/install_refresh_timer.py`
  —— 走**操作系统闹钟**（Windows 任务计划 / POSIX crontab）直接调该板的刷新壳（纯 Python），
  不经过任何 AI ⇒ 零 token；不依赖宿主定时口 ⇒ 换哪家的 agent 跑、甚至没 agent 在跑都一样刷
- **修掉一条断链**：航班信息原先声明「定时由 set-kai-mode 装」，但塔台技能的 9 段工作流里**一次都没提刷板**，
  塔台定时器只叫醒塔台排班发货 ⇒ 板的数据停在最后一次人工刷新（实测停在 6 小时前）。
  现改为板工坊自己装系统定时器，塔台职责不变；`set-kai-mode` 补一句「两套定时器各管各的，别混」
- 刷新通道写进文档：四条通道只有「系统闹钟」和「人工跑生成器」两条真更新；
  页面「刷新」按钮只是重读磁盘旧文件，页面 60 秒计时只改「几分钟前」文字
- 系统命令调不动（没装 / 被安全策略挡）时**如实报「调不动 / 查不了」，不再崩栈**，也不冒充「未装」
- 新脚本自带回归 `scripts/tests/test_install_refresh_timer.py`（9 条：扫板 / 壳行尾 / 降级 / 状态区分 /
  干跑不写盘 / 协议解析 / 协议干跑不写注册表 / 分发降级）
- **页面「刷新」按钮跟刷新脚本绑上**：`--register-protocol` 注册系统级 `flight-info://` 协议（HKCU，
  用 pythonw 不弹窗），模板改「隐藏 iframe 触发协议 → 4 秒后重载」，没装协议静默降级为重读旧文件；
  机器级小账本 `~/.kai-mode/flight-info-boards.json` 记「板名 → 刷新壳」
- **事件驱动落地**：`--install-hook` 给项目仓挂 `post-commit` ＋ `post-merge`（不碰既有 pre-commit / pre-push），
  首选 `schtasks /Run` 异步叫醒定时任务；带 60 秒去抖；没装定时任务只提示不硬刷
- 实测留档：纯本地源刷一次 ≈2 秒，**联网的机场板一次 ≈55 秒**（73 票 + 69 交接）⇒ 周期别压到 1 分钟，钩子绝不能同步硬刷

## 0.4.0 — 2026-10-22

- 新增装配技能 `set-航班信息`：选配置 → 建板 → 补 `.gitignore` 规则 → 出第一版板 → 出索引 → 回执；默认不动中央库，显式 `--install` 才装
- 板面改软 UI 壳层：**左侧垂直侧边栏**（**壳层几何**取自中央库 soft-design-system §06 当前版）
- **板面配色回退到板子自己的暖纸色系**（`--paper`／`--card`／`--ink`／`--accent`／`--accent-soft` 等；中央库的冷灰＋暖黄色板撤掉；几何仍用中央库实值）
- 板面改造：排班表置顶 ＋ 逐段可折叠
- **装机来源标记**：中央库记住从哪个仓装来的（谁跑都回本仓）
- **doctor 第 13 项 `install-sync`**：库副本与本仓逐字对账 ＋ 核对来源钉没钉死

## 0.3.0 — 2026-10-22

- 技能注册表 `registry.json` 落地：技能清单单一事实源，装机清单从它派生（`install:auto`）
- 仓级校验入口 `scripts/doctor.py`：注册表 / 契约 / 链接 / 绝对路径 / 行尾 / 版本 / 测试，一条命令验全仓
- 技能目录契约 `docs/skill-layout.md` ＋ 骨架模板 `templates/skill/SKILL.md`
- 行尾口径 `.gitattributes`：`.bat`＝crlf（防 cmd 崩）
- 航班信息技能升级为板工坊：板配置 ＋ 模板 ＋ 脚手架 ＋ 板库归档
- `magpie-sync.py` 装机布局档：本仓自身可作正本根
- **doctor 加装机同步检查**（第 13 项 `install-sync`）：中央库副本与本仓逐字对账（逐文件 SHA-256）＋ 库记住的装机来源是不是本仓（`.kai-mode-source.json`）；红了当场给 `apply` 修法 ⇒ 「本仓为准」从口头约定变成可发现
- **宿主装机切到本仓**：`apply --root <本仓>` 实装，8 个宿主（`.claude`／`.cline`／`.codex`／`.cursor`／`.dsh`／`.qoder-cn`／`.workbuddy`／`.workbuddy-ai`）装齐 8 个技能（新增 `航班信息`），`library.json` 追加 11 个平台条目；装机拷贝跳过 `__pycache__`／`*.pyc`
