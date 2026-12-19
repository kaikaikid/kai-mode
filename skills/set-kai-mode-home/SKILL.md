---
name: set-kai-mode-home
status: active
approved_by: human:kaikaikid
approved: 2026-12-19
sources:
  - resource: "../set-kai-mode/SKILL.md"
    note: "通用流程与共用判据的唯一家：缺口扫描、环境自检、默认入口、开票守卫、子代理模板都归它"
  - resource: "scripts/magpie-sync.py"
    note: "中央库回写口：技能正本 → 中央库 → 各家宿主链接，只有本件装它"
  - resource: "scripts/uninstall-v1.py"
    note: "V1 卸载机械腿：只有本件装它"
description: >
  中央仓专属面：管中央库与宿主落点的同步、装机回执、V1 卸载。
  通用流程（缺口扫描、默认入口、环境自检、开票守卫、子代理模板）一律以 set-kai-mode 为唯一家，本件只引用不复制。
  触发：把框架装到宿主、修技能落点、中央库漂移、卸载 V1。子仓登记与通用配置归 set-kai-mode。
version: 1.1.0
updated: 2026-12-19
allowed-tools: Bash(python:*) Bash(git:*) Read Write Edit
compatibility: Requires python3, git
---

# Set Kai Mode Home —— 中央仓专属面

> 分家口径（团长 2026-12-19 定）：`set-kai-mode` 是**通用面**，管所有场景共用的流程与判据
> （缺口扫描、默认入口、环境自检、开票守卫、子代理模板，也覆盖中央仓场景）；
> 本件只装中央仓**专属**的那一段：中央库回写、宿主落点安装回执、V1 卸载。
> 一件判据只许一个家：本文件对通用部分**只给指针，不复制正文**；两边重复的地方以 `set-kai-mode` 为准。

## 什么时候进这里

- 把框架装到宿主（中央仓场景）：技能正本 → 中央库 → 各家宿主链接。
- 技能改了却没在别家生效（正本与库不一致），或中央库漂移。
- 卸载 V1 残留（`uninstall-v1.py`，纯中央场景）。
- 通用缺口扫描、默认入口设置、环境自检、开票守卫、子代理模板 ⇒ **直接走 `set-kai-mode`**，不要在本件重跑一套。

## 三步（中央专属）

| # | 做什么 | 验收（能判才算完） |
|---|---|---|
| 0 | **缺口扫描**：按 `set-kai-mode` 的第 0 步执行（共用，不复制判据） | 缺口清单落手，已就位标跳过，需处理项附原因 |
| 1 | **中央库回写**：正本 → 库 → 各家宿主链接 | `magpie-sync check` 无红；写前整包备份与哈希基线 |
| 2 | **安装回执与 V1 卸载**：落点核对、缺件三格、V1 残留按退役腿处理 | 回执含宿主落点核对；V1 七件全为「—」或列待人工项 |

### 0. 缺口扫描（共用）

十项探法与「已就位／需处理」判据唯一家在
[`../set-kai-mode/references/gap-scan.md`](../set-kai-mode/references/gap-scan.md)。
本件不另写探法：**先跑那一套**；宿主侧项命中要处理时，才进入下面的中央施工腿。
能只读判定的，绝不做写操作。

### 1. 中央库回写

仓库里的 SKILL.md 是**正本**；宿主真正加载的往往是另一份拷贝，**改了正本不回写，只有当下这一家生效**。

```bash
S=skills/set-kai-mode-home/scripts/magpie-sync.py
python $S --selftest                          # 先证这把尺会响
python $S check                               # 只读漂移表
python $S apply --dry-run --profile core      # 看将写哪些字节
python $S apply --profile core                # 正本 → 库 → 各家链接；写前自动备份
```

档位、安装回执、来源标签、加技能三步、库位反查、三条硬规矩见
[`../set-kai-mode/references/host-install.md`](../set-kai-mode/references/host-install.md)（通用件，随 `set-kai-mode` 安装）。

手动件（如 `harness-audit`）不在档位里，缺省不覆盖；确需入库走
`python $S apply --include-manual`，动手前先 `--dry-run` 看清将写面。

### 2. 安装回执与 V1 卸载

回执模板与宿主落点核对（① `gold` 与 `fleet` 在宿主技能目录；② 新上下文口可用；③ 旧 V1 链接已摘或已列清单）
在 `set-kai-mode` 正文「缺件登记与安装回执」节；本件只把它填成中央场景的读数，不复述判据。
V1 卸载探 → 退 → 核 → 回执四步见 [`references/uninstall-v1.md`](references/uninstall-v1.md)（只属于中央场景）。

## 共用判据的指针（不是本件的第二份）

- 缺件三格、红线四类、付费档授权、改配置四条规矩：`../set-kai-mode/SKILL.md`「通用装机面」与「改配置的规矩」「红线与冻结面」节
- 默认入口与人格（鲨鱼妹）：`../set-kai-mode/references/default-entry.md`
- worktree 环境三项自检与开票归属守卫：`../set-kai-mode/references/env-and-gates.md`
- 环境自检、开票守卫、子代理模板：`../set-kai-mode/SKILL.md`「通用装机面」节；细则 `../set-kai-mode/references/env-and-gates.md`、`../set-kai-mode/agents/`
- 改配置四条规矩：`../set-kai-mode/SKILL.md`「改配置的规矩」节（中央场景也读这一份，本件不另设同名节）
- 子仓接入（项目实例与规范骨架）：`../set-kai-mode/SKILL.md`

## 硬规则（只写中央专属）

- 写中央库前必须整包备份 ＋ 哈希基线；库内凭据只报字段名与位置，严禁抄值。
- 中央库漂移先 `check` 再 `apply`，`apply` 前必须 `--dry-run` 看清将写面；不静默吞错。
- 通用判据不在本件复述；撞见两份说法不一样，以 `set-kai-mode` 为准并报维护者改一家。

## 验证

```text
维护侧体检（不随技能安装）：plugin-check ＋ 仓级 doctor
```

## 正本

- `../set-kai-mode/SKILL.md` —— 通用面唯一家（含中央仓场景的共用判据）
- `scripts/magpie-sync.py` —— 中央库回写唯一口
- `scripts/uninstall-v1.py` —— V1 卸载唯一口
