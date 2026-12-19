# 0077 set-kai-mode 拆分：中央安装归 home、子仓接入归本体，指令审计并入 harness-audit

## Status

**accepted** — 2026-12-19。团长在会话中拍板：`setup-matt-pocock-skills` 直接吃掉（基于其个性化设计并入子仓接入面）；拆成 `set-kai-mode-home`（只管中央仓专属面）跟 `set-kai-mode`（通用面：子仓接入＋所有场景共用的流程与判据，避免重复维护）；`instruction-audit` 合并进 `harness-audit`。

## 事实基准（2026-12-19 实测）

| 项 | 实测值 |
|---|---|
| `set-kai-mode` 现状 | 228 行单件混装两摊活：第 0–8 步宿主安装（技能同步、默认入口、开票守卫）＋第 3 节子仓接入（十一问、实例生成、骨架铺设） |
| 实现层分层 | 子仓接入的实现脚本住框架仓 `scripts/init-project.py`（维护侧，不随技能装）；中央安装的 `magpie-sync.py` 等四脚本住技能 `scripts/` 并被全仓 28 个文件按路径引用 |
| `setup-matt-pocock-skills` | R3 已退役至 `skills/.retired/setup-matt-pocock-skills/`（注册表 `status=retired`），`docs/method-pointers.md` 已改指 `set-kai-mode`；其规范三件职责在 `set-kai-mode` setup-qa 中已是 kai 个性化口径（配置实例派生视图、已有不覆盖） |
| `harness-audit` | 注册表手动技能（非 playbook），audit 剧本第 5 步的叶子；playbook 为 `skills/gold/playbooks/` 普通文档（ADR-0075 D2） |
| `instruction-audit` | 本轮新建的手动件，扫描面为入口指令文件双审，与 `harness-audit` 检查清单的触发词／预算／一个家三项重叠 |

## 问题

一件技能同时回答「怎么把框架装到宿主」和「怎么把子仓登记进管理」，触发场景（换宿主装机 vs 新项目接入）、落点（宿主目录 vs 目标仓骨架）、不随装的维护侧脚本边界全都不同。继续单件只会让两摊活的判据互相污染触发词。指令面审计同理：它是语义审计的一个事件触发子集，独立成件的入口发现率低，而 `harness-audit` 已有 audit 剧本叶子位可挂。

## Decision

### D1 拆分：通用面归 `set-kai-mode`，中央专属面归 `set-kai-mode-home`

- `set-kai-mode`（自动档，保留原名）：**通用面唯一家**——缺口扫描、默认入口与人格、环境三项自检、开票守卫、子代理模板、缺件三格、红线四类、改配置四规矩，全部只写这一份；中央场景也读这里，不复制、不转介第二套。另管子仓接入：项目侧缺口核对、十一问＋双仓五题（`setup-qa`）、实例 schema 5（`config-schema`）、骨架铺设与登记完整判定；实现仍指向框架仓 `scripts/init-project.py`（指针不变）。
- `set-kai-mode-home`（自动档，core＋full 档位）：**只装中央仓专属面**——中央库回写、宿主落点安装回执、V1 卸载；迁入 scripts 四件（`magpie-sync.py`、`uninstall-v1.py`、`install-agents.py`、`issue-guard.py`）与 V1 `references/uninstall-v1.md`；命令口 `core/commands/set-kai-mode-home.md`。共用 references 五件（`gap-scan`、`host-install`、`default-entry`、`env-and-gates`）、`agents/` 子代理模板目录归通用件 `set-kai-mode`，中央件只给指针。
- 全仓路径引用随迁更新（含 `scripts/doctorlib/common.py` 的 `MAGPIE_SYNC` 与 `HOST_NEUTRAL_ALLOW`、release/pre-apply 脚本、adapters 说明）；历史 ADR 与设计稿中的路径做机械替换，口径裁决不变。
- `doctor` 的 `HOST_NEUTRAL_ALLOW` 由 `skills/set-kai-mode/` 改指 `skills/set-kai-mode-home/`（安装器点名宿主的职责随本体迁移）。

### D2 `setup-matt-pocock-skills` 并入子仓接入面

R3 退役已落地（退役目录＋注册表 `status=retired`＋方法指针改指），本 ADR 确认其登记语义：项目规范三件（票源、分诊标签、领域文档）的安装与派生职责归 `set-kai-mode` 的 setup-qa 与配置实例派生视图；退役件只作历史档案，不再触发、不装机。

### D3 `instruction-audit` 并入 `harness-audit`

扫描脚本与测试迁入 `harness-audit/scripts/`，正文新增「指令面审计（事件触发）」节（换模型／换宿主／装机后触发，`CLAUDE.md`＋`AGENTS.md` 双审，官方 `/doctor prompt-audit` 单面审的 kai 扩面）；独立技能、命令口与注册条目删除。`harness-audit` 仍为手动件，audit 剧本继续作其叶子入口。
取舍明示：失去独立触发名，换模型时须经审计件进入；换得的是单一审计入口与剧本挂载位，不再多一件低发现率技能。

### D4 `long-running-setup` 维持独立

长会话十项自检是装机类工具而非审计类，与 `set-kai-mode-home` 同族不同件：前者只读盘点任意仓的就绪面，后者负责把框架装到宿主。指针互指，不合并。

## 后果

- 技能净数：新增 `set-kai-mode-home`，删除 `instruction-audit`，活动技能数不变；`setup-matt-pocock-skills` 已以 retired 计入注册表总数不计活动数。
- 中央库与宿主落点需 `magpie-sync apply`（新件入库、`set-kai-mode` 与 `gold` 内容更新、指令审计落点删除）才生效，未跑前 `magpie-sync check` 对本批如实报漂移。
- 后续再有「装」的活，先判归属：装到宿主进 home，登记子仓进本体，审计类进 `harness-audit`。
