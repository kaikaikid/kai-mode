#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""kai-mode doctor 的检查包：按域分文件，注册表集中在这一处。

加一项检查＝在对应 `checks_<域>.py` 写函数 + 在下面 CHECKS 里登记一行；
顺序即输出顺序，改动会体现在 doctor 的逐行读数与 --json 里。
"""

from __future__ import annotations

from .checks_registry import (
    chk_registry_file,
    chk_registry_fields,
    chk_plugin_manifest,
    chk_capability_registry,
    chk_unregistered,
    chk_missing_path,
    chk_install_set,
    chk_install_profiles,
    chk_install_receipt,
    chk_skill_bindings,
)
from .checks_skills import (
    chk_frontmatter,
    chk_frontmatter_yaml,
    chk_skill_spec,
    chk_command_surface,
    chk_version_readme,
    chk_skill_tests,
    chk_install_sync,
    chk_fork_drift,
    chk_host_root_links,
    chk_keep_fit_ratchet,
    set_tests_scope,
)
from .checks_paths import (
    chk_machine_path,
    chk_broken_link,
    chk_pointer_targets,
    chk_tracked_cache,
    chk_gitattributes,
    chk_decoupling,
    chk_host_neutral,
)
from .checks_payload import (
    _cfg_leaves,
    _cfg_values,
    chk_package_layout,
    chk_config_instance,
    chk_payload_refs,
    chk_payload_budget,
)
from .checks_roles import (
    chk_dispatch_preset,
    chk_role_boundary,
    chk_role_registry,
    chk_landing_compare,
    chk_openbot_projection,
    chk_slot_binding,
    chk_memory_quality,
)
from .checks_contracts import (
    chk_role_person_candidates,
    chk_profiles,
    chk_core_protocol,
    chk_role_instructions,
    chk_workflows,
    chk_project_aliases,
    chk_spec_shared,
    chk_output_contract,
    chk_summary_derived,
    chk_emoji_derivation,
    chk_canon,
    chk_naming,
    chk_kai_team_align,
    chk_zero_copy,
    chk_adr_index,
)
from .checks_handoff import (
    chk_handoff,
    chk_board_reconcile,
)
from .checks_trails import (
    chk_trails,
)
from .checks_hooks import (
    chk_git_hooks,
    chk_sync_alignment,
)
from .checks_governance import (
    chk_governance_registry,
    chk_goals,
    chk_goals_ledger,
    chk_governance_assets,
    chk_rule_conflict,
    chk_agents_load_audit,
)
from .checks_page import (
    chk_structure_page,
)
from .checks_routes import (
    chk_route_integrity,
)

from .common import canon_scan, load_magpie_sync  # noqa: F401


from .checks_ui import (
    chk_ui_single_source,
    chk_ui_legacy_palette,
    chk_ui_dangling_tokens,
    chk_ui_scale,
    chk_ui_registry,
    chk_board_tokens_sync,
    chk_diagram_contrast,
)

from .checks_coordination import (
    chk_coordination_ledger,
)
from .checks_artifact import (
    chk_fact_sync,
)

CHECKS = (
    ("registry-file", "市场清单/注册表", chk_registry_file),
    ("registry-fields", "注册表字段", chk_registry_fields),
    ("plugin-manifest", "插件清单与版本锁", chk_plugin_manifest),
    ("skill-frontmatter", "frontmatter 与 name 三处一致", chk_frontmatter),
    ("frontmatter-yaml", "frontmatter YAML 形状", chk_frontmatter_yaml),
    ("skill-bindings", "方法技能归属绑定（owner/allowed 角色）", chk_skill_bindings),
    ("unregistered-skill", "盘上技能都登记了", chk_unregistered),
    ("missing-skill-path", "注册条目路径都在", chk_missing_path),
    ("machine-path", "没有机器绝对路径", chk_machine_path),
    ("broken-link", "SKILL.md 相对链接都在", chk_broken_link),
    ("pointer-targets", "正文指针指向的仓内文件都在", chk_pointer_targets),
    ("tracked-cache", "git 跟踪文件无缓存/运行数据/开发流水", chk_tracked_cache),
    ("gitattributes-bat", ".gitattributes 钉住 .bat 行尾", chk_gitattributes),
    ("install-set-match", "装机集合与注册表一致", chk_install_set),
    ("version-in-readme", "VERSION 与 README 口径一致", chk_version_readme),
    ("skill-tests", "各技能 pytest 全绿", chk_skill_tests),
    ("install-sync", "装机同步（库拷贝与来源）", chk_install_sync),
    ("install-profiles", "安装档位清单（core/full）", chk_install_profiles),
    ("install-receipt", "安装回执（档位/技能/哈希）", chk_install_receipt),
    ("package-layout", "三层打包边界（开发件/安装件/骨架）", chk_package_layout),
    ("config-instance", "配置实例零虚构值（实跑 init-project）", chk_config_instance),
    ("payload-refs", "安装面零开发史引用", chk_payload_refs),
    ("decoupling-gate", "解耦门（项目硬路径零残留）", chk_decoupling),
    ("project-aliases", "项目别名桥（专名唯一登记处 / legacy 名与 banks 映射）", chk_project_aliases),
    ("role-person-candidates", "临时工池（on-call：皮＋技能包 一对，池内无在册痕迹）", chk_role_person_candidates),
    ("profiles", "Profile 层（独立运行空间：state_dir 不共用／写权不越界／状态与正本一致）", chk_profiles),
    ("core-protocol", "核心协议（全员一份常驻工作契约：八段齐／状态四词封死／体积上限）", chk_core_protocol),
    ("role-instructions", "角色指令（按人一份：职责权限八段齐／待岗模板自报状态）", chk_role_instructions),
    ("workflows", "工作流（步骤／门点／异常分支／适用／交付物五项齐）", chk_workflows),
    ("route-integrity", "路由完整性（gold 索引／playbook 路径／撞词／workflow 点名）", chk_route_integrity),
    ("host-neutral", "宿主专有 token 不进正本", chk_host_neutral),
    ("dispatch-preset", "dispatch preset 合法（schema/角色/lead/review）", chk_dispatch_preset),
    ("role-boundary", "角色边界对账（coordinator 只调度，产物无 diff）", chk_role_boundary),
    ("role-registry", "registry 与正本一致（profession/role v1）", chk_role_registry),
    ("landing-compare", "落点对照（agent 指纹与现渲一致）", chk_landing_compare),
    ("openbot-projection", "OpenBot AGENTS 投影与正本一致", chk_openbot_projection),
    ("spec-shared", "共享契约一个家（canon 零抄写 / 四块共享块齐全有序）", chk_spec_shared),
    ("output-contract", "输出契约门禁（唯一家／指纹／拷贝／安装一致／路由）", chk_output_contract),
    ("summary-derived", "派生体例（gold／eval-cases 的总结措辞跟唯一家一致）", chk_summary_derived),
    ("slot-binding", "槽位绑定（点名的机器面字段还活着）", chk_slot_binding),
    ("emoji-derived", "表情派生（表情归皮肤：同皮内部自洽，两皮各留各的主题）", chk_emoji_derivation),
    ("memory-quality", "记忆质量（bank↔layer 双射 / canon bank_id 恒 null / 四节口径）", chk_memory_quality),
    ("handoff-slots", "交接文档分类（槽位/命名/归位）", chk_handoff),
    ("board-reconcile", "看板票卡对账（GitHub issue 与本地卡一致；gh 不可达 skip）", chk_board_reconcile),
    ("trails-integrity", "trails 账本结构（列数/日期/符号/`x` 签核）", chk_trails),
    ("coordination-ledger", "协调账本结构（schema/校验和/frozen ac_hash/进行中重叠留痕；真实账本缺失 skip）", chk_coordination_ledger),
    ("git-hooks", "已安装钩子与 scripts/hooks 源一致", chk_git_hooks),
    ("sync-alignment", "提交对齐状态（真源哈希＋下游回执）", chk_sync_alignment),
    ("governance-registry", "G1/G6 Registry 生成物一致（禁手改）", chk_governance_registry),
    ("capability-registry", "能力登记册（ADR-0059 六项校验：path/id/owns/domain/load/双向）", chk_capability_registry),
    ("goals", "目标本门（goals.md 七项判据）", chk_goals),
    ("goals-ledger", "底账口径对齐台账（text-debt goals 同源计数）", chk_goals_ledger),
    ("governance-assets", "治理实物（agent 资产/委派链/例外到期/金样例）", chk_governance_assets),
    ("rule-conflict", "规范冲突静态检查（同 id/同 scope 冲突/过期例外）", chk_rule_conflict),
    ("agents-load-audit", "AGENTS.md 加载审计（短入口/预算/不复写判据）", chk_agents_load_audit),
    ("skill-spec", "技能格式对齐 Agent Skills 1.2", chk_skill_spec),
    ("command-surface", "技能声明的命令在自己工具面里", chk_command_surface),
    ("canon-dup", "判据一个家（退役词/平行正本）", chk_canon),
    ("naming-vocabulary", "命名审计（旧词／AI 称团长／宿主私有化）", chk_naming),
    ("kai-team-align", "Shared 活文档单一源对齐（退役名/未知 agent id/roster 一致）", chk_kai_team_align),
    ("openbot-zero-copy", "技能面零实体拷贝（库技能全 junction）", chk_zero_copy),
    ("payload-budget", "安装面字节预算（分层反膨胀）", chk_payload_budget),
    ("fork-drift", "收编漂移（source.md 四件／收编清单／中央库只认本仓版）", chk_fork_drift),
    ("adr-index", "ADR 索引与目录正文一致", chk_adr_index),
    ("keep-fit-ratchet", "散文棘轮（基线外不新增、基线内不扩散、坏条目判红）", chk_keep_fit_ratchet),
    ("structure-page", "结构页首屏真图（内联 svg／图例／节点数，卡片糊弄判红）", chk_structure_page),
    ("host-root-links", "宿主根入口全软链（防漂移回实体）", chk_host_root_links),
    ("ui-single-source", "UI 单一真源（令牌/组件/注册表三件套，别名层零字面色值）", chk_ui_single_source),
    ("ui-legacy-palette", "退役色值零容忍（全产物零字面色值，令牌文件与注释除外）", chk_ui_legacy_palette),
    ("ui-dangling-tokens", "悬空令牌（var(--x) 必须有定义：tokens.css 或产物内自建）", chk_ui_dangling_tokens),
    ("ui-scale", "字号与尺度（全部 font-size/圆角/间距只认 --fs-*/--r-*/--sp-*）", chk_ui_scale),
    ("ui-registry", "页面注册表自洽（id 唯一／本地目标都存在）", chk_ui_registry),
    ("board-tokens-sync", "看板令牌副本与 ui/tokens.css 零漂移（副本值必须等于正本）", chk_board_tokens_sync),
    ("diagram-contrast", "diagram-design 对比度门禁（style-guide 与 kai-mode profile 双面过线）", chk_diagram_contrast),
    ("fact-sync", "手册事实同步（技能数／插件数／ADR 数／默认入口跟正本）", chk_fact_sync),
)


def run_checks(root: str, with_tests: bool = False, tests_scope: str = "all") -> list:
    # tests_scope 只管 skill-tests 一项的长跑分段（all/skills/repo），别的判据不受影响。
    set_tests_scope(tests_scope)
    ms = load_magpie_sync()
    results = []
    for cid, _title, fn in CHECKS:
        if cid == "skill-tests" and not with_tests:
            results.append({"id": cid, "status": "skip", "detail": "未加 --with-tests/--tests，跳过"})
            continue
        try:
            status, detail = fn(root, ms)
        except PermissionError as exc:  # 权限/安全层拦读：记跳过，不记红（红要能修）
            status, detail = "skip", f"读不到被拦的文件，本项跳过：{(exc.filename or exc)!r}"
        except Exception as exc:  # 校验器自身出错 ⇒ 记红，不吞
            status, detail = "fail", f"检查器异常：{exc!r}"
        results.append({"id": cid, "status": status, "detail": detail})
    return results
