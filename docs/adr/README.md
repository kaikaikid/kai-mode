# ADR 索引

> 本文件由 `python scripts/gen-adr-index.py` 生成，**不要手改**——单一真相是各 ADR 正文，
> 索引只是派生视图。改完 ADR 的 Status 或新增 ADR 后跑一次生成器，`--check` 不一致即 rc=1。

共 77 份 ｜ accepted 59 ｜ proposed 6 ｜ retired 12

| 编号 | 标题 | 状态 | 文件 |
| --- | --- | --- | --- |
| 0001 | kai-mode 是独立仓，自有 ADR 系列 | accepted | [0001-repo-independence.md](0001-repo-independence.md) |
| 0002 | 0002 单句入口、拷问定稿一次拍板与双轨换轨 | accepted | [0002-single-entry-and-dual-lane.md](0002-single-entry-and-dual-lane.md) |
| 0003 | 0003 机场体系重做：地勤／塔台／机长／副机长四角色与默认 60 分钟唤醒 | retired | [0003-airport-rebuild-four-roles.md](0003-airport-rebuild-four-roles.md) |
| 0004 | 0004 项目配置面 schema 3：项目差异层唯一事实源 | accepted | [0004-project-config-schema.md](0004-project-config-schema.md) |
| 0005 | 0005 等待与止损纪律：wait 轮询、活性探测、播报与增量提交 | accepted | [0005-wait-and-loss-cut-discipline.md](0005-wait-and-loss-cut-discipline.md) |
| 0006 | 0006 塔台令牌：跨进程互斥与唤醒权限收紧 | retired | [0006-tower-token.md](0006-tower-token.md) |
| 0007 | 子代理人格层：一源多投影 + 判据归属门禁 | accepted | [0007-agents-layer-generic-contract.md](0007-agents-layer-generic-contract.md) |
| 0008 | 人格层收口：去前缀、模型归用户、宿主落法转方法论 | accepted | [0008-persona-model-config-and-host-adaptation.md](0008-persona-model-config-and-host-adaptation.md) |
| 0009 | 0009 评估与安装治理：语义审计、安装档位/回执、评审模式与宿主中立 | accepted | [0009-harness-audit-install-profiles-and-host-neutrality.md](0009-harness-audit-install-profiles-and-host-neutrality.md) |
| 0010 | 0010 角色唤醒围栏：角色之间不互相拉起 | accepted | [0010-role-wake-fence.md](0010-role-wake-fence.md) |
| 0011 | 0011 三层打包边界：开发件 / 安装件 / 项目骨架 | accepted | [0011-package-layout-three-layers.md](0011-package-layout-three-layers.md) |
| 0012 | 0012 全局 agent 数据根：非项目数据集中，项目数据自管 | accepted | [0012-global-agent-data-root.md](0012-global-agent-data-root.md) |
| 0013 | 0013 安装面零开发史：技能不携带框架仓的决策与门禁 | accepted | [0013-installed-payload-no-dev-history.md](0013-installed-payload-no-dev-history.md) |
| 0014 | 0014 配置实例零虚构值：没被问答过的字段一律 null | accepted | [0014-config-instance-no-invented-values.md](0014-config-instance-no-invented-values.md) |
| 0015 | 0015 schema 4：配置实例只留有消费者的键 | accepted | [0015-schema-4-keys-with-consumers.md](0015-schema-4-keys-with-consumers.md) |
| 0016 | 0016 收敛设计与反膨胀预算：机制住框架、事实住项目、判据要么可跑 | accepted | [0016-convergence-design-and-byte-budget.md](0016-convergence-design-and-byte-budget.md) |
| 0017 | 0017 机长滚动消费日表：待发货不占帽，发货批次归塔台 | accepted | [0017-captain-drains-day-table.md](0017-captain-drains-day-table.md) |
| 0018 | 0018 跃迁窗口内的自主裁决：取舍题改派裁决子代理，不向用户提问 | accepted | [0018-in-run-adjudication.md](0018-in-run-adjudication.md) |
| 0019 | 0019 「停」与「等」分家：等待梯、续跑指针、裁决档改默认 | accepted | [0019-stop-versus-wait.md](0019-stop-versus-wait.md) |
| 0020 | 0020 王牌飞行员：用户直连的加急通道（第五岗位） | retired | [0020-ace-pilot-expedited-lane.md](0020-ace-pilot-expedited-lane.md) |
| 0021 | 0021 插件化剧本：用 KWP 结构承载机场体系，人格层退役 | accepted | [0021-plugin-playbooks-and-persona-retirement.md](0021-plugin-playbooks-and-persona-retirement.md) |
| 0022 | 0022 在飞容量按「触面互斥」并行：P1–P3 齐件、共享状态黑名单、执法门补齐 | accepted | [0022-touchset-based-inflight-cap.md](0022-touchset-based-inflight-cap.md) |
| 0023 | 0023 二副（第二副机长）车道：第四位机长，同权同流程 | retired | [0023-second-officer-fourth-pilot-lane.md](0023-second-officer-fourth-pilot-lane.md) |
| 0024 | 0024 worker 预算加档：每车道 3→5，规划权留给机长 | retired | [0024-worker-budget-five-per-lane.md](0024-worker-budget-five-per-lane.md) |
| 0025 | 0025 塔台两把机械判据：待发货队列（ship-queue）与唤醒门卫（wake-gate） | retired | [0025-tower-mechanical-criteria.md](0025-tower-mechanical-criteria.md) |
| 0026 | 0026 通用方法技能改 fork：`kai-` 前缀、随插件安装、上游手动吸纳 | retired | [0026-fork-generic-methods-with-kai-prefix.md](0026-fork-generic-methods-with-kai-prefix.md) |
| 0027 | 0027 一车道两固定工作树槽：三道 × 2 槽用满 15 worker 预算 | retired | [0027-lane-two-fixed-worktree-slots.md](0027-lane-two-fixed-worktree-slots.md) |
| 0028 | 0028 舰桥成为唯一入口，机场体系整体下线 | accepted | [0028-bridge-entry-and-airport-retirement.md](0028-bridge-entry-and-airport-retirement.md) |
| 0029 | 0029 V2 监工面：看板优先，服务按需 | accepted | [0029-v2-supervisor-surface.md](0029-v2-supervisor-surface.md) |
| 0030 | 0030 宿主适配器自举：契约进技能，代码进外置目录 | accepted | [0030-host-adapter-self-bootstrap.md](0030-host-adapter-self-bootstrap.md) |
| 0031 | 0031 飞书桥：用 CLI 长连接做远端收发面，不用公网回调 | retired | [0031-feishu-bridge.md](0031-feishu-bridge.md) |
| 0032 | 0032 默认档位收敛：任务合并规则、轻车道放宽、舰队默认 1 船 | accepted | [0032-default-lane-and-task-merge-rule.md](0032-default-lane-and-task-merge-rule.md) |
| 0033 | 0033 角色层重建：酒馆冒险团体系 | accepted | [0033-guild-role-layer.md](0033-guild-role-layer.md) |
| 0034 | 0034 职业/角色/团队三层分家 + 派生电话簿 + 四门验收口径 | accepted | [0034-role-layer-three-homes-and-four-gates.md](0034-role-layer-three-homes-and-four-gates.md) |
| 0035 | 0035 普适角色投影：一份内核，两种角色驻留形态 | accepted | [0035-universal-role-projection.md](0035-universal-role-projection.md) |
| 0036 | 0036 角色层 4+4：primary / core / specialist 与 dispatch preset | accepted | [0036-role-core-specialist-and-preset.md](0036-role-core-specialist-and-preset.md) |
| 0037 | 0037 记忆地基：账本、引擎适配与 daemon | retired | [0037-memory-ledger-and-engine.md](0037-memory-ledger-and-engine.md) |
| 0038 | 0038 团长模板、职业/角色分层与项目冒险团 | accepted | [0038-leader-class-and-guild-team-model.md](0038-leader-class-and-guild-team-model.md) |
| 0039 | 0039 经批准的具名施工引擎：Hermes 调 CC CLI | accepted | [0039-approved-cross-host-build-engine.md](0039-approved-cross-host-build-engine.md) |
| 0040 | 0040 本地优先发布门禁 | accepted | [0040-local-first-release-gate.md](0040-local-first-release-gate.md) |
| 0041 | 0041 输出契约唯一化 | accepted | [0041-output-contract-unification.md](0041-output-contract-unification.md) |
| 0042 | 0042 角色架构 v2.4：双轨产品形态与单人格裁剪 | retired | [0042-role-architecture-v2-4-dual-track.md](0042-role-architecture-v2-4-dual-track.md) |
| 0043 | 0043 run 分支命名：单级前缀与唯一正本 | accepted | [0043-run-branch-naming-single-segment.md](0043-run-branch-naming-single-segment.md) |
| 0044 | 0044 doctor 判据按域分文件：单文件拆成 doctorlib 包 | accepted | [0044-doctor-checks-by-domain.md](0044-doctor-checks-by-domain.md) |
| 0045 | ADR-0045：临时产物与工作树落点收口 | accepted | [0045-tmp-artifacts-in-repo.md](0045-tmp-artifacts-in-repo.md) |
| 0046 | ADR-0046：看板样式/脚本拆成源文件，产物保持单文件自包含 | accepted | [0046-asset-files-single-file-output.md](0046-asset-files-single-file-output.md) |
| 0047 | ADR-0047：执行内核命令层显式声明 needs，统一进出口 | accepted | [0047-command-layer-needs-declaration.md](0047-command-layer-needs-declaration.md) |
| 0048 | wikitrace-asset-provenance | accepted | [0048-wikitrace-asset-provenance.md](0048-wikitrace-asset-provenance.md) |
| 0049 | 0049 结构解耦落地：术语归位、preset 升 /2、装备准入与记忆窄口 | accepted | [0049-structure-decoupling-and-preset-v2.md](0049-structure-decoupling-and-preset-v2.md) |
| 0050 | 0050 方法指针式接入：零副本、清单可校验、死指针对账 | retired | [0050-method-pointers-zero-copy.md](0050-method-pointers-zero-copy.md) |
| 0051 | 0051 Framework repo 升格为统管：一个仓、两条职责 | accepted | [0051-framework-repo-as-home-entry.md](0051-framework-repo-as-home-entry.md) |
| 0052 | 0052 无外部票源：票状态正本归于看板卡片 id | accepted | [0052-no-external-ticket-source.md](0052-no-external-ticket-source.md) |
| 0053 | 0053 角色架构 v7：注册角色 × 工服 × 顶层调度 | accepted | [0053-role-architecture-v7.md](0053-role-architecture-v7.md) |
| 0054 | 0054 酒馆冒险团口径 v2：团长、队长、副本与宿主私有化边界 | accepted | [0054-adventure-party-terminology-v2.md](0054-adventure-party-terminology-v2.md) |
| 0055 | 0055 trails 路由账本接线：五层落地与 rejected[] 不回填 | accepted | [0055-trails-routing-ledger.md](0055-trails-routing-ledger.md) |
| 0056 | 0056 嵌入后端外置与媒体入库：llama.cpp 计算面、8890 唯一入口、附件走原生 content 块 | accepted | [0056-embed-backend-and-media-ingest.md](0056-embed-backend-and-media-ingest.md) |
| 0057 | 0057 控制台页面入口归属：只许 magpie artifacts 托管或 kai-studio 前端承载，禁第三种裸端口自建页 | accepted | [0057-console-entry-ownership-and-artifact-hosting.md](0057-console-entry-ownership-and-artifact-hosting.md) |
| 0058 | 0058 开发流程回到 ADR 先行：理解→拆解→完成→提交合并推送，并承接本轮五项校准 | proposed | [0058-adr-first-development-flow-and-calibration.md](0058-adr-first-development-flow-and-calibration.md) |
| 0059 | 0059 四层架构定案与工具层标签登记册 | proposed | [0059-four-layer-architecture-and-capability-registry.md](0059-four-layer-architecture-and-capability-registry.md) |
| 0060 | 0060 round-exchange 契约归属与版本约定：正本随插件分发，两侧测试各守一半 | accepted | [0060-round-exchange-contract-home-and-versioning.md](0060-round-exchange-contract-home-and-versioning.md) |
| 0061 | 0061 工作台统一框架：单一外壳、原生内容、现场页分级 | accepted | [0061-workbench-unified-shell-and-content-model.md](0061-workbench-unified-shell-and-content-model.md) |
| 0062 | 0062 security 域四条判据留册观察：不补正本，也不撤登记 | proposed | [0062-security-four-drafts-held-as-observation.md](0062-security-four-drafts-held-as-observation.md) |
| 0063 | 0063 域数服从判据数：维持 9 域，不扩 11 域 | proposed | [0063-domain-count-follows-rule-count.md](0063-domain-count-follows-rule-count.md) |
| 0064 | 0064 不做许可声明，只做依赖许可声明：不建 LICENSE，建 THIRD-PARTY-NOTICES.md | accepted | [0064-license-posture-notices-only.md](0064-license-posture-notices-only.md) |
| 0065 | 0065 artifact-fresh 门禁整项移除：64→63 项的取舍与恢复前提 | accepted | [0065-artifact-fresh-gate-removed.md](0065-artifact-fresh-gate-removed.md) |
| 0066 | 0066 布局迁移收口：正本住 skills/，core/ 只留协议与命令 | proposed | [0066-layout-migration-core-skills-to-skills.md](0066-layout-migration-core-skills-to-skills.md) |
| 0067 | 0067 keep-fit 退役处置：40 项测试去留与导入链修复 | accepted | [0067-keepfit-retirement-and-import-chain.md](0067-keepfit-retirement-and-import-chain.md) |
| 0068 | 0068 全量收编外部技能：取代零副本指针口径 | accepted | [0068-full-fork-external-skills.md](0068-full-fork-external-skills.md) |
| 0069 | 0069 diagram-design 收编与令牌绑定：先绑令牌，收编待三处冲突裁决 | accepted | [0069-diagram-design-fork-and-token-binding.md](0069-diagram-design-fork-and-token-binding.md) |
| 0070 | 0070 项目规范并入 set-kai-mode：docs/agents 三件由实例派生 | accepted | [0070-project-norms-into-set-kai-mode.md](0070-project-norms-into-set-kai-mode.md) |
| 0071 | 0071 ADR 有效性合订：退役清单、部分取代索引与合并读法 | accepted | [0071-adr-validity-consolidation.md](0071-adr-validity-consolidation.md) |
| 0072 | 0072 大脑升级：pstack 方法吸收与提示词收缩 | accepted | [0072-brain-upgrade-pstack-method-absorption.md](0072-brain-upgrade-pstack-method-absorption.md) |
| 0073 | 0073 收编件进中央库：撤上游原版，只注册本仓版 | accepted | [0073-forked-skills-into-central-library.md](0073-forked-skills-into-central-library.md) |
| 0074 | 0074 grill-with-docs 改造收编：手动入口件，取代 ADR-0068 的不引入例外 | proposed | [0074-grill-with-docs-manual-entry-fork.md](0074-grill-with-docs-manual-entry-fork.md) |
| 0075 | 0075 单人方法库布局：单入口 gold 路由＋playbooks＋平铺技能，删四域壳 | accepted | [0075-single-entry-router-playbooks-layout.md](0075-single-entry-router-playbooks-layout.md) |
| 0076 | 0076 多会话协调：薄总控账本＋脚本物理锁，规划组长分项目 | accepted | [0076-multi-session-ledger-and-physical-locks.md](0076-multi-session-ledger-and-physical-locks.md) |
| 0077 | 0077 set-kai-mode 拆分：中央安装归 home、子仓接入归本体，指令审计并入 harness-audit | accepted | [0077-set-kai-mode-split-home-and-project.md](0077-set-kai-mode-split-home-and-project.md) |
