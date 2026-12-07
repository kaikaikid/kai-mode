---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_2d24fc60edb311f1a20652540072b1e8
    ReservedCode1: NcUSQUOhFOYLoMZgzqUFrmWcy4sXycs1A6Sxqwu8PhaNO2ptIJBQWmeiRAWYcCgr3usQ2EsGBcL6fP3P7ATroKVE8RXRtRLcvHSWgaLBrH0hFaEckDkxakABS/+bqwQoHU82rAVqhmLQs2TnrasTTFZvcbAnxMddOnQ73xWnQaLbnfUTMK1z8JZlqF8=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_2d24fc60edb311f1a20652540072b1e8
    ReservedCode2: NcUSQUOhFOYLoMZgzqUFrmWcy4sXycs1A6Sxqwu8PhaNO2ptIJBQWmeiRAWYcCgr3usQ2EsGBcL6fP3P7ATroKVE8RXRtRLcvHSWgaLBrH0hFaEckDkxakABS/+bqwQoHU82rAVqhmLQs2TnrasTTFZvcbAnxMddOnQ73xWnQaLbnfUTMK1z8JZlqF8=
---

# 0042 角色架构 v2.4：双轨产品形态与单人格裁剪

> **演变注（2026-12-07，[ADR-0053](0053-role-architecture-v7.md)）**：本文整体被 ADR-0053 取代——职能正本由「`set-kai-mode/agents/` 七份」改为「工服（role key）」，bot/非 bot 双形态由「注册角色＝bot」承载。本文历史决策文字与 Status 保持原样，不再按原文验收架构口径。

## Status

**Accepted** —— 2026-12-02，由会长拍板五条：①项目适配 bot／非 bot 两类；②鲨鱼妹私人记录由 `BOOK` 实现、主对话人格也归她；③职能命名以 `core/skills/set-kai-mode/agents/` 七份为唯一正本；④职位（职业层）只在 bot 类产品用；⑤装机由用户让 AI 自己装，框架只提供确定性入口。

## Context

v2.2／v2.3 把「人格」当成七份产物来设计，等于让每个职能都长一张人脸，产物数翻倍、维护面翻倍，与「非 bot 类项目只需要一个对话面 ＋ 一批准用职能子代理」的实际需求不符。

现役仓在 v2.4 之前的事实是：主 AI 人格被硬编码成 `PRIMARY_ID = "coordinator"`，`roles/canon/coordinator.md` 的 `kind` 同时是 `primary`，`validate()` 硬性禁止第二份主人格；`rolelib.render_all(kind="core")` 依赖 `CORE_IDS`（engineer／reviewer）做分层落盘。这带来三处结构性问题：

1. **语义污染**：`coordinator` 既是「调度职能」又是「唯一对话面」。想把对话面交给鲨鱼妹（艾莲·乔）就必须动 `PRIMARY_ID`，而一动就与「coordinator 在 bot 类里是真实职位」冲突。
2. **产品形态不分**：bot 类（有独立记忆库、需要职业层与具名角色）与非 bot 类（普通项目里的助手）走同一套装载，非 bot 类被迫多装三份没有装机模板、也没人用的职能。
3. **命名三家分立**：`roles/canon/` 七份（coordinator／researcher／architect／engineer／designer／writer／reviewer）、`set-kai-mode/agents/` 七份（implementer／reviewer／adjudicator／researcher／Explore／Plan／general-purpose）、`adapters/role-person-ids.json` 七条人物卡，三者只有 `researcher`／`reviewer` 同名，其余互不对应。

私人记录这件事本身已有正主：`core/skills/BOOK/SKILL.md`（status=active，approved=2026-11-15）明确写着「艾莲·乔（鲨鱼妹）的私人记录技能」，四行回话 ＋ KCard 卡片，可推 GitHub／飞书／Notion。它属于个人技能（`install: manual`），不进中央装机档位。

## Decision

### D1 主机人格与职能解耦：新增 `primary`

- 新增 `roles/canon/primary.md`（`kind: primary`）与 `roles/persona/primary.json`，`PRIMARY_ID` 改为 `"primary"`。
- `roles/canon/` 七份职能正本全部降为 `kind: specialist`，`KIND_BY_ROLE` 里不再有 `core`。
- `primary` 不绑人物姓名，人物由皮肤给：`skins/guild.json` 的 `primary` 段是艾莲·乔（鲨鱼妹），`skins/generic.json` 的 `primary` 段是「私人书记官」。
- 私人记录不进 `primary.md` 正文的细节：正文只写「会长明确要求保存的叙述，交 `BOOK` 技能落条目」的定位与红线，格式、脚本、推送一律以 `BOOK` 为唯一家。
- `render_primary()` 仍只渲染 `PRIMARY_ID`；`render_contract_prompt()` 仍拒绝 `PRIMARY_ID`（主 AI 不出无人格投影）。

### D2 产品形态双轨：`bot` 与 `nonbot`

新增三个常量与两个函数，作为唯一形态判据：

| 形态 | 皮肤 | 子代理人格 | 装几份职能 |
|---|---|---|---|
| `bot` | `guild` | 保留完整人格 | 七份具名全装 |
| `nonbot` | `generic` | 无人格契约投影（`contract_only`） | 只装有装机模板的四份 |

- `TARGETS = ("bot", "nonbot")`、`TARGET_SKIN`、`TARGET_CONTRACT_ONLY` 定死皮肤与投影方式；`resolve_target(target) -> (skin, contract_only)` 是唯一入口。
- `HOST_AGENT_BY_ROLE` 记职能 ↔ `set-kai-mode/agents/` 模板的对应：`researcher`→`researcher`、`architect`→`Plan`、`engineer`→`implementer`、`reviewer`→`reviewer`；`coordinator`／`designer`／`writer` 无模板，映射为 `None`。
- `dispatchable_for_target("nonbot")` 只返回映射非空的四个职能；`bot` 返回全部七个。
- `render_all(..., target=None)` 的 `target` 优先级高于 `skin`／`contract_only` 入参：形态一给，皮肤与投影方式不再单独指定。
- `bootstrap` 与 `render` 的落点简化为两处：职能子代理 → 宿主 `dest_dir`；主 AI → 会话级 `_primary.md`（不进 agent 目录）。原「核心 → dest_dir／专家 → profiles_dir」的三层投影取消，`CORE_IDS` 恒空。

### D3 职能命名以 `set-kai-mode/agents/` 为唯一正本

- 七份职能的命名、模型、权限、轮次上限只住 `core/skills/set-kai-mode/agents/`，`roles/canon/` 的职能正本与之对齐，不另造名字、不复述判据。
- `roles/canon/` 保留自身四块契约正文（mission／boundaries／workflow／output_contract），命名与模板对齐，但模板不因之增加契约内容。

### D4 职业层只在 `bot` 类生效

- 职位（职业槽）由 `roles/registry/role-registry/v1.json` 的 `memory.agents` ＋ 皮肤决定，只在 `bot` 类产品里建。
- `nonbot` 类不建职位槽，`identity_core.profession` 只当职能定位读，不承载职业层语义。
- `primary.json` 的 `identity_core.note` 显式写明这一条，避免下游误建职位。

### D5 装机不内置流程

- 框架只提供确定性入口（`render-roles.py bootstrap --target` ＋ `.ai/BOOTSTRAP.md` 说明卡），装机这一步交给用户在项目里让 AI 读卡自己装。
- 不新增装机脚本、不写跨项目状态、不在框架仓内记「哪台装过」。

## Consequences

- `roles/canon/` 由 7 份变 8 份，`validate()` 的合法集同步扩到 8；皮肤层、总结措辞表、`persona.py` 的 `ROLE_IDS` 必须一并补齐 `primary`，否则校验当场红。
- `validate()` 的报错文案从「主 AI 人格只能是 coordinator」变为「只能是 primary」；`coordinator.md` 的 `kind` 由 `primary` 改 `specialist`。
- `engineer`／`reviewer` 不再是「核心」，`CORE_IDS` 恒空，任何仍按 `kind="core"` 渲染的调用会得到空集——这是有意的硬失败面，逼调用方改用 `target`。
- `bot` 类：主人格 ＋ 七份具名子代理；`nonbot` 类：主人格 ＋ 四份契约投影子代理，且投影正文不含「人格」字样、不带 personalities 体例。
- 人物卡映射层（`adapters/role-person-ids.json`）与 `role-registry` 不动：它们是 bot 类的事实源，本轮只改装载口径。
- 旧口径文档（`adapters/codex.md`、`adapters/opencode.md`、`roles/README.md`、`GLOSSARY.md`、`gold/SKILL.md`、`set-kai-mode/SKILL.md` §8）同步改指双轨，历史 ADR（0035／0036）不追改，以本 ADR 为准。

## 不做的事

- 不删 `roles/persona/` 其余七份（那是 bot 类人物的深度人格稿，不是可派发职能的人格）。
- 不给 `nonbot` 类造职业层、不造职位表。
- 不在 `primary.md` 里复述 `BOOK` 的记录格式、脚本参数或推送渠道。
- 不改 `role-registry/v1.json` 的 `memory.agents` 与 `policy.seat_count_lock`。
- 不做装机自动化与安装台账：装机由会长自己让 AI 读 `set-kai-mode` 现装（D5），仓内只交规则与渲染口。

## 实施记录（2026-12-02 落地）

- 新增 `roles/canon/primary.md`（`kind: primary`）与 `roles/persona/primary.json`；`coordinator.md`／`engineer.md`／`reviewer.md` 的 `kind` 降为 `specialist`，`coordinator.md` 里「私人陪伴与日记归可莉」改为指向 `primary.md`。
- `rolelib.py`：`ROLE_IDS` 增 `primary`，`PRIMARY_ID="primary"`，`KIND_BY_ROLE` 仅 `primary` 为 primary、其余七职能全 specialist，`CORE_IDS` 恒空；新增 `TARGETS`／`TARGET_SKIN`／`TARGET_CONTRACT_ONLY`／`HOST_AGENT_BY_ROLE`／`COVER_BUILTIN_AGENTS`／`resolve_target()`／`dispatchable_for_target()`；`render_all()` 增 `target` 入参且优先级高于 `skin`／`contract_only`。
- `render-roles.py`：`render`／`bootstrap`／`prompt`／`contracts` 不再要求 `--skin`、改收 `--target bot|nonbot`；`bootstrap` 按形态拆「职能子代理（进宿主 agent 目录）」与「主 AI 人格（进 `.ai/roles/_primary.md`）」两组落点，`profiles_dir` 不再作为装机落点。
- 皮肤与措辞：`skins/guild.json`／`skins/generic.json`／`summary-slots.json` 补 `primary` 段，统一称呼「会长」。
- `role-entry` 技能退役（`status: retired`，`version: 0.2.0`），正文改指 `bootstrap --target`；`set-kai-mode/SKILL.md` §8 改双轨规则表；`doctor.py`／`init-project.py`／`roles/README.md`／`GLOSSARY.md`／`gold/SKILL.md`／`adapters/codex.md`／`adapters/opencode.md` 同步。
- 实测：`validate` 绿；`bootstrap --target bot` 落 8 份（`_primary.md` ＋ 七职能），`--target nonbot` 落 5 份（`_primary.md` ＋ researcher／architect／engineer／reviewer），nonbot 子代理正文不含「人格」字样。
- 测试：`scripts/tests` 全量 411 项 → 409 passed／1 skipped／1 failed。唯一红为 `test_registry.py::test_retire_legacy_moves_dir_and_unlinks`（`WinError 5`，Windows 符号链接目录删除权限）；该用例在未改动的 `.worktrees/output-contract-docs` 基线上同样复现，属环境限制，与双轨改造无关。
*（内容由AI生成，仅供参考）*
