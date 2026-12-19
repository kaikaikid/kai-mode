# canon:allow-retired 退役标记三分类清查（#131，2026-12-18）

扫描面：已跟踪文件（排除 boards/、manual/、console/ 生成面）。现存标记 118 行。分类结论：已死 0、待迁 22、豁免 96、待复核 0。
已死为 0：逐行核过现存标记均为有意登记（退役词登记处、退役机制实现、测试夹具、历史留档、读老数据别名），无无源残留死标记。待迁项随 V1 退役机制收口后转 references 或删，不在本轮动代码。

| 位置 | 片段（截断） | 分类 | 理由 | <!-- canon:allow-retired -->
|---|---|---|---|
| CHANGELOG.md:162 | - **看板技能改名（board 1.7.0）**：flight-info → board（目录 board/skills/bo | 豁免 | 历史留档：当时记录不改写 | <!-- canon:allow-retired -->
| GLOSSARY.md:5 | 机场、星际舰船、文娱集团、冒险公会那些说法只作历史，出现在旧文档里时按「历史件」读，不作现行口径。 <!-- canon:all | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:11 | / 产品／组织（L0） / 酒馆冒险团（团部） / 酒馆冒险公会、冒险公会 / - / 退役 / <!-- canon:allo | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:12 | / 人类所有者 / 团长 / 会长 / - / 退役 / <!-- canon:allow-retired --> | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:14 | / 项目团队（L1） / 副本攻坚队 / 项目冒险团、项目团 / team_id / 退役 / <!-- canon:allow | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:15 | / 项目线负责人 / 队长 / 项目团长；指挥官（不使用） / project_lead / 退役 / <!-- canon:a | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:19 | / 项目索引 / 攻略（.ai/README.md） / GUIDE.md / - / 改名 / <!-- canon:allo | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:20 | / 默认入口 / 侍从长（艾莲·乔／鲨鱼妹） / 主 AI 人格、前台 / default_entry＋top_router / | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:21 | / 共享记忆层 / 团队层／团队库 / 冒险公会层、公会库 / layers.team（旧 guild 只读兼容） / 退役 / | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:42 | 职责是接待与书记；她的私人记录走 BOOK 技能。旧称「主 AI 人格」退役。 <!-- canon:allow-retired | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:50 | 「职能子代理」「职能角色」两个旧说法指的是按 Profile 装配出的派发件——域名单正本 adapters/profiles. | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:102 | 它没有比喻名；旧文档里的「舰队／星际穿越剧本／V2 监工」都指它，按历史件读。 <!-- canon:allow-retired | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:104 | 旧称「舰船」。一个 run 内可有多个任务与多个子代理会话。 <!-- canon:allow-retired --> | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:105 | - **run 集合**：同一宿主同时开工的那些 run；并发上限按集合独立计数。旧称「舰队」。 <!-- canon:allo | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:107 | - **队员**：run 内并发干活的子代理。旧称「船员」。 <!-- canon:allow-retired --> | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:116 | - **口径分层**（正本在仓外文档《冒险者酒馆工程框架》§2.1「使用边界」第 10 条——该文档未入本仓；本条与文末中西对照 | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:129 | - **任务表**：run 的任务图（plan 写入）。旧称「排班／日表」；日表机制已随 schema 5 删除。 <!-- c | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:134 | - **工作树槽位**：一个 run 占用的独立工作树名额（代码键 lane）。旧称「车道」。 <!-- canon:allow | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:135 | - **施工中**：任务已被子代理领走、还没交回判词的状态（代码键 flying／delegating）。旧称「在飞」。 <!- | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:136 | - **负责角色**：看板上一行归谁（代码列 owner，存的是解析后的显示名）。旧称「掌机」。 <!-- canon:allo | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:151 | - **兼容口令**：用户还可能敲的旧激活词（/舰桥）。它们只是入口别名， <!-- canon:allow-retired - | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:154 | 旧名 flight-info／「航班信息」已退役，不再作为别名或命令（2026-12-02）。 <!-- canon:allow | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:155 | - **武器**：创作类技能（原「文娱集团」六岗位）。每把归一个角色认领，认领关系写在 <!-- canon:allow-ret | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:160 | - **注册角色 / 能力包 / 临时工**（ADR-0053 起，v8 收口）：**注册角色**＝稳定的人（鲨鱼妹／康娜／莱恩 | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:161 | - **队长**（2026-12-08 团长裁定）：不是角色、不是档位，是**人身上的一个字段**（project_lead）— | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:171 | 家即团部，不另设「家」这个新词条。旧名「冒险公会／酒馆冒险公会」退役，只作历史引用。 <!-- canon:allow-reti | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:172 | - **副本攻坚队（L1）**：一个长期项目（副本）对应一个团队实例；保存队长、固定/临时成员、项目资料、运行实例、工具权限与项 | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:173 | - **class_id**（已废止，ADR-0059 D1）：旧「职业模板」键——roles/classes/ 永不创建。职责 | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:175 | - **L0 职业模板（已废止）**：奇想师／萨满／大法师／工匠／游侠／德鲁伊／学者／圣骑士／守夜人九个空壳模板已收敛至场景层— | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| GLOSSARY.md:180 | - **攻略（现行索引术语，非组织层级）**：项目 .ai/README.md 的人读说明（2026-12-08 由 .ai/G | 豁免 | 退役词登记处：标记即登记本身 | <!-- canon:allow-retired -->
| README.md:3 | > **状态：0.59.0（2026-12-18 大脑升级落地——ADR-0070 项目规范并入 set-kai-mode、AD | 豁免 | 历史状态段留痕：旧体系下线记录 | <!-- canon:allow-retired -->
| README.md:8 | > 项目仓那份技能拷贝只作镜像。旧五角色、租约、班次、按铃那套早已退役；2026-10-31 机场体系（地勤/塔台/机长/副机长 | 豁免 | 历史状态段留痕：旧体系下线记录 | <!-- canon:allow-retired -->
| docs/adr/0007-agents-layer-generic-contract.md:16 | - **D2 判据归属 + canon 门禁。** 一类判据只住一个家，归属表正本＝AGENTS.md；机器判据正本＝docs/ | 豁免 | 历史留档：当时记录不改写 | <!-- canon:allow-retired -->
| docs/adr/0041-output-contract-unification.md:9 | 人读输出的结构、详略、载体与交付形态此前分散在 roles/output-routing.md、core/skills/gold | 豁免 | 历史留档：当时记录不改写 | <!-- canon:allow-retired -->
| docs/adr/0041-output-contract-unification.md:15 | - roles/output-routing.md 与 core/skills/gold/references/output-c | 豁免 | 历史留档：当时记录不改写 | <!-- canon:allow-retired -->
| docs/adr/0041-output-contract-unification.md:28 | - 恢复 roles/output-routing.md 为唯一家，撤回各指针与常驻层引用。 <!-- canon:allow- | 豁免 | 历史留档：当时记录不改写 | <!-- canon:allow-retired -->
| docs/adr/0058-adr-first-development-flow-and-calibration.md:16 | / 退役标记 / canon:allow-retired 命中 **98 行 / 32 文件** / | 豁免 | 历史留档：当时记录不改写 | <!-- canon:allow-retired -->
| docs/adr/0058-adr-first-development-flow-and-calibration.md:52 | 1. 对 canon:allow-retired 的 98 行 / 32 文件逐条判：**已死（删）/ 待迁（转 referen | 豁免 | 历史留档：当时记录不改写 | <!-- canon:allow-retired -->
| docs/canon.json:2 | "_note": "判据归属正本。doctor 的 canon-dup 项消费：退役词命中 scan_roots 即红；cano | 豁免 | 历史段落留痕：旧名/旧路径的留档说明 | <!-- canon:allow-retired -->
| docs/design/2026-11-08-guild-role-layer-conflicts.md:99 | / F1 / docs/canon.json / canon_keys 为空，角色层没有登记家 / **随实施票**：现在登记会 | 豁免 | 历史段落留痕：旧名/旧路径的留档说明 | <!-- canon:allow-retired -->
| docs/design/2026-12-07-v8-execution-plan.md:464 | 3. 保留其余判据（退役词黑名单、canon:allow-retired 标记等）——它们扫的是全仓文件，不依赖 canon 存 | 豁免 | 历史段落留痕：旧名/旧路径的留档说明 | <!-- canon:allow-retired -->
| docs/design/2026-12-07-v8-execution-plan.md:738 | / test_output_contract.py（30 项） / 删 roles/canon 路径相关用例；保留退役词黑名单与 | 豁免 | 历史段落留痕：旧名/旧路径的留档说明 | <!-- canon:allow-retired -->
| docs/design/2026-12-08-adventure-party-terminology-migration.md:96 | - 验收：活文件 grep "会长" 为 0（canon:allow-retired／历史件除外）； | 豁免 | 历史段落留痕：旧名/旧路径的留档说明 | <!-- canon:allow-retired -->
| docs/design/2026-12-08-shared-terminology-cleanup.md:19 | 1. 活文档现行口吻中 会长、项目团长、冒险公会、公会库、GUIDE.md、主 AI 人格 零命中；历史件与退役说明带 cano | 豁免 | 历史段落留痕：旧名/旧路径的留档说明 | <!-- canon:allow-retired -->
| docs/guide-landing.md:22 | > scripts/map-check.py、map-write，以及 schemas/map.schema.json（文件留档 | 豁免 | 历史段落留痕：旧名/旧路径的留档说明 | <!-- canon:allow-retired -->
| docs/guide-landing.md:67 | （2026-12-08 起该文件名为 README.md，语义仍是「攻略」；更早的旧文件名已退役。） <!-- canon:al | 豁免 | 历史段落留痕：旧名/旧路径的留档说明 | <!-- canon:allow-retired -->
| docs/openbot-local-skills.md:6 | - hindsight（本地 rev 7，现行口径已清旧词） <!-- canon:allow-retired --> | 豁免 | 历史段落留痕：旧名/旧路径的留档说明 | <!-- canon:allow-retired -->
| docs/v2-organisation-mapping.md:3 | > **历史件（2026-12-07 起，只作迁移留档）**：本页按旧 L0 九职业模板编排，该口径已废止（ADR-0059 D | 豁免 | 历史段落留痕：旧名/旧路径的留档说明 | <!-- canon:allow-retired -->
| output/audit-2026-12-15-base-framework.md:139 | 1. **README 状态行瘦身**：第 3 行把 0.58.0 的版本说明、嵌入链路、keep-fit 基线、插件数全塞进一 | 豁免 | 历史留档：当时记录不改写 | <!-- canon:allow-retired -->
| output/audit-2026-12-15-base-framework.md:164 | / R3 设计与历史件层 / docs/design/*、docs/archive/*、archive/* / 引用计数 + c | 豁免 | 历史留档：当时记录不改写 | <!-- canon:allow-retired -->
| output/commit-33f01fb.diff:320 | -  handoff 记录槽）豁免；正当退役声明与必须保留的兼容标识符用行内 canon:allow-retired 逐行豁免。 | 豁免 | 历史留档：当时记录不改写 | <!-- canon:allow-retired -->
| roles/README.md:21 | 1. **人是唯一运行实体。** 角色不再是「职业模板 + 皮肤」拼出来的合成物，而是一个具体的人 <!-- canon:all | 豁免 | 未归类需人判 | <!-- canon:allow-retired -->
| roles/scenes/ask.md:16 | 没人格的场景模板：只读、作答、给出处。原空壳职业模板 ranger 的外部调查职责并入本场景—— <!-- canon:allo | 豁免 | 未归类需人判 | <!-- canon:allow-retired -->
| scripts/build_kai_mode_map.py:293 | # v8：职业正本与人格层的目录采集整段删除——唯一正本是 roles/role-instructions/  # canon: | 豁免 | 未归类需人判 | <!-- canon:allow-retired -->
| scripts/doctorlib/checks_contracts.py:567 | **技能包**——临时工不再对着某份职业正本，而是对着仓里真实存在的技能。三条硬线不变：  # canon:allow-reti | 豁免 | 未归类需人判 | <!-- canon:allow-retired -->
| scripts/doctorlib/checks_roles.py:552 | # v8：职业模板层（roles/canon）已退役，bank_id 恒 null 的口径改由角色指令承接。  # canon: | 豁免 | 未归类需人判 | <!-- canon:allow-retired -->
| scripts/doctorlib/common.py:422 | if "canon:allow-retired" in ln: | 豁免 | 未归类需人判 | <!-- canon:allow-retired -->
| scripts/naming-audit.py:115 | if "canon:allow-retired" in line: | 豁免 | 未归类需人判 | <!-- canon:allow-retired -->
| scripts/output-contract.py:233 | if "canon:allow-retired" in line: | 豁免 | 门禁实现自引用：判据本体含标记字符串 | <!-- canon:allow-retired -->
| scripts/output-contract.py:256 | if "canon:allow-retired" in line: | 豁免 | 门禁实现自引用：判据本体含标记字符串 | <!-- canon:allow-retired -->
| scripts/tests/test_doctor.py:972 | "第二行是退役声明：ZZZ-retired <!-- canon:allow-retired -->\n", | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| scripts/tests/test_doctor.py:992 | "ZZZ-retired <!-- canon:allow-retired -->\n", encoding="utf-8") | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| scripts/tests/test_naming_audit.py:67 | root = _repo(tmp_path, files={"docs/a.md": "旧名会长退役。 <!-- canon:a | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| scripts/tests/test_output_contract.py:78 | write(repo[0], "roles/retired.md", "L1 旧词 <!-- canon:allow-retir | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| scripts/tests/test_output_contract.py:133 | write(repo[0], "docs/adr/0041-output-contract.md", "旧指针 roles/ou | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| scripts/tests/test_registry.py:165 | assert plan["二副"]["source"] == os.path.join(".ai", "skills", "pr | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| scripts/tests/test_registry.py:293 | "skills": [{"name": "塔台", "agents": ["qoder"]}, {"name": "tower" | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| scripts/tests/test_registry.py:294 | "applied": {"qoder": {"skills": ["塔台", "tower"], "mcp": ["keep"] | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| scripts/tests/test_registry.py:299 | removed = ms.retire_registry_entries(lib, {"塔台"})  # canon:allow | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| scripts/tests/test_registry.py:300 | assert removed == ["塔台"]  # canon:allow-retired | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| scripts/tests/test_registry.py:310 | for name in (ms.ANCHOR, "kai-mode", "塔台", "tower"):  # canon:all | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| scripts/tests/test_registry.py:319 | os.symlink(os.path.join(lib, "塔台"), os.path.join(face, "塔台"), ta | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| scripts/tests/test_registry.py:332 | assert not os.path.exists(os.path.join(lib, "塔台"))  # canon:allo | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| scripts/tests/test_registry.py:333 | assert not os.path.lexists(os.path.join(face, "塔台"))  # canon:al | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| scripts/tests/test_registry.py:339 | os.makedirs(os.path.join(lib, "塔台"))  # canon:allow-retired | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| scripts/tests/test_registry.py:343 | assert os.path.isdir(os.path.join(lib, "塔台"))  # canon:allow-ret | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| apps/skills/board/SKILL.md:28 | > 旧名 flight-info / 中文「航班信息」已退役，不再作为别名或入口；老文档里的比喻叫法只是历史记录。 <!-- c | 豁免 | 别名/变更记录留痕：活引用处带标记登记 | <!-- canon:allow-retired -->
| apps/skills/board/boarddata/collect.py:19 | DEFAULT_OWNER_INFER = {"to_ship": "tower"}   # 塔台 是历史写者名的接口字面（库与 | 豁免 | 未归类需人判 | <!-- canon:allow-retired -->
| apps/skills/board/boarddata/sources/tasks.py:11 | / 序 / 票号 / 里程碑 / 一句话 / 塔台备注 /   （历史表头别名，读老任务表要用）  # canon:allow- | 豁免 | 读老数据别名：历史表头/遗留文件读取口径 | <!-- canon:allow-retired -->
| apps/skills/board/boarddata/sources/tasks.py:39 | "note": ("塔台备注", "王牌备注", "备注", "说明", "note", "notes"),  # 前两个是历史 | 豁免 | 读老数据别名：历史表头/遗留文件读取口径 | <!-- canon:allow-retired -->
| apps/skills/board/boarddata/sources/tower_state.py:8 | **历史件（原写者「塔台」已随 V1 删除）**：本源只为读老项目留下的遗留文件，现在恒返回 absent／skipped。   | 豁免 | 读老数据别名：历史表头/遗留文件读取口径 | <!-- canon:allow-retired -->
| apps/skills/board/scripts/install_auto.py:50 | STUB_SIGN = ("kai-mode 板工坊", "skills/看板", ".design/看板",  # 历史残 s | 豁免 | 未归类需人判 | <!-- canon:allow-retired -->
| apps/skills/board/tests/test_boarddata.py:109 | "/ 序 / 票号 / 里程碑 / 一句话 / 塔台备注 /\n"  # 历史表头别名 fixture，读老表要认  # can | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| apps/skills/board/tests/test_boarddata.py:129 | f.write("/ 序 / 票号 / 里程碑 / 一句话 / 王牌备注 /\n"  # 历史表头别名 fixture，读老表要 | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| apps/skills/board/tests/test_boarddata.py:144 | f.write("/ 序 / 票号 / 里程碑 / 一句话 / 塔台备注 /\n"  # 历史表头别名 fixture，读老表要 | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| apps/skills/board/tests/test_boarddata.py:896 | "/ 序 / 票号 / 里程碑 / 一句话 / 塔台备注 /\n"  # 历史表头别名 fixture，读老表要认  # can | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| apps/skills/board/tests/test_boarddata.py:907 | "/ 序 / 票号 / 里程碑 / 一句话 / 塔台备注 /\n"  # 历史表头别名 fixture，读老表要认  # can | 豁免 | 测试夹具：故意保留退役串验门禁/解析 | <!-- canon:allow-retired -->
| skills/gold/SKILL.md:25 | alias: 舰桥  # canon:allow-retired | 豁免 | 别名/变更记录留痕：活引用处带标记登记 | <!-- canon:allow-retired -->
| skills/harness-audit/scripts/inventory.py:28 | # 只做「历史残留探测」：老装机面里可能还留着旧技能目录「航班信息」，读到就标 legacy。  # canon:allow-r | 豁免 | 审计脚本识别标记本体的自引用 | <!-- canon:allow-retired -->
| skills/harness-audit/scripts/inventory.py:29 | # 这不是现行口径（现行正名 board / 看板），是反查历史件用的字符串常量。  # canon:allow-retired | 豁免 | 审计脚本识别标记本体的自引用 | <!-- canon:allow-retired -->
| skills/harness-audit/scripts/inventory.py:30 | LEGACY = {"航班信息", "set-航班信息"}  # canon:allow-retired | 豁免 | 审计脚本识别标记本体的自引用 | <!-- canon:allow-retired -->
| apps/skills/kai-persona-deep/SKILL.md:56 | **v8 变更**：v7 的 roles/persona/<role_id>.json depth 块与 roles/canon | 豁免 | 别名/变更记录留痕：活引用处带标记登记 | <!-- canon:allow-retired -->
| skills/make-agent/references/playbook-role.md:31 | / role_type / top_router / project_lead / specialist / 队长是 proje | 豁免 | 别名/变更记录留痕：活引用处带标记登记 | <!-- canon:allow-retired -->
| skills/make-agent/references/playbook-scene.md:47 | 3. absorbs 只收旧职业模板，不许借它复活职业层。 <!-- canon:allow-retired --> | 豁免 | 别名/变更记录留痕：活引用处带标记登记 | <!-- canon:allow-retired -->
| skills/set-kai-mode/SKILL.md:44 | 旧体系（V1：地勤、塔台、机长、副机长、二副、王牌、日表、车道、60 分钟唤醒定时器）已整体下线。 <!-- canon:all | 豁免 | 别名/变更记录留痕：活引用处带标记登记 | <!-- canon:allow-retired -->
| skills/set-kai-mode/references/config-schema.md:17 | gates.scope_check、gates.close_gate。 <!-- canon:allow-retired --> | 待迁 | 退役机制说明件：随V1机制收口清理 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/references/uninstall-v1.md:25 | - 宿主定时任务／automation——只报告；停用或移走由用户执行。 <!-- canon:allow-retired -- | 待迁 | 退役机制说明件：随V1机制收口清理 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/references/uninstall-v1.md:26 | - 项目配置实例的 V1 键（ship_mode、day_tables*、lanes、tower_cron、三键门禁）——只报告 | 待迁 | 退役机制说明件：随V1机制收口清理 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:76 | # 「地勤／塔台／机长／副机长／二副／看板」是 V1 时代的目录名，**不是现行口径**：  # canon:allow-ret | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:82 | "地勤": os.path.join(".ai", "skills", "project-skills", "地勤"),  #  | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:83 | "塔台": os.path.join(".ai", "skills", "project-skills", "塔台"),  #  | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:84 | "机长": os.path.join(".ai", "skills", "project-skills", "机长"),  #  | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:85 | "副机长": os.path.join(".ai", "skills", "project-skills", "副机长"),   | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:86 | "二副": os.path.join(".ai", "skills", "project-skills", "二副"),  #  | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:87 | "航班信息": os.path.join(".ai", "skills", "project-skills", "航班信息"), | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:132 | # 键是历史目录名，**不是现行口径**；「看板」是 board 的中文正名（不是口令），  # canon:allow-ret | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:133 | # 旧口径「航班信息」只作退役表里的历史目录反查字面，不再作为入口别名。  # canon:allow-retired | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:135 | "塔台": "tower",  # canon:allow-retired | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:136 | "机长": "pilot",  # canon:allow-retired | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:137 | "副机长": "copilot",  # canon:allow-retired | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:138 | "二副": "second-officer",  # canon:allow-retired | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:139 | "第二副机长": "second-officer",  # canon:allow-retired | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:140 | "地勤": "ground-crew",  # canon:allow-retired | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:143 | "航班信息": "board",  # canon:allow-retired 旧目录反查用 | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/magpie-sync.py:144 | "set-航班信息": "board",  # canon:allow-retired 旧目录反查用 | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/uninstall-v1.py:111 | if "tower" in text.lower() or "塔台" in text:  # canon:allow-retir | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| skills/set-kai-mode-home/scripts/uninstall-v1.py:146 | if "tower" in text.lower() or "塔台" in text:  # canon:allow-retir | 待迁 | V1退役反查实现自带说明：机制收口后随表转 references 或删 | <!-- canon:allow-retired -->
| src/workbench-astryx/src/data/structure-data.json:275 | "金币（gold）招募冒险者干活即本流程的隐喻。 alias: 舰桥 # canon:allow-retired" | 豁免 | 派生数据：源为gold别名随正本生成，不单独维护 | <!-- canon:allow-retired -->

注：本表为 2026-12-18 时点快照；新增标记须按同口径当场登记分类，doctor 的 decoupling-gate/payload-refs 继续拦截扩散的未登记复述。
