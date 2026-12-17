---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_d87061a8f92511f191f5525400f8a581
    ReservedCode1: fcIjIms4QeXwrtpfkXEfJIa3KOTJZCUl5ML1SGM1ed62ZqDsGJdKB8tbk5kIoabe5wVO9NRBrJpuqvBXz703IiQmOSlDO+CDGK3xjwtIclYQERq6M15XPENq29LrPejdQKt7R0qpXOrGRW3R/M0dRA/DAixZLPdvlW5o8GmiuKAKYsmYmH9ydXttdDA=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_d87061a8f92511f191f5525400f8a581
    ReservedCode2: fcIjIms4QeXwrtpfkXEfJIa3KOTJZCUl5ML1SGM1ed62ZqDsGJdKB8tbk5kIoabe5wVO9NRBrJpuqvBXz703IiQmOSlDO+CDGK3xjwtIclYQERq6M15XPENq29LrPejdQKt7R0qpXOrGRW3R/M0dRA/DAixZLPdvlW5o8GmiuKAKYsmYmH9ydXttdDA=
---

# 0064 不做许可声明，只做依赖许可声明：不建 LICENSE，建 THIRD-PARTY-NOTICES.md

## Status

**accepted** — 2026-12-16 提出，2026-12-17 团长拍板。

## 事实基准（2026-12-16 实测）

| 项 | 实测值 |
| --- | --- |
| 仓根许可类文件 | `LICENSE`、`LICENSE.md`、`LICENSE.txt`、`NOTICE`、`THIRD-PARTY-NOTICES.md` 均不存在（仓根按 `LICEN`／`NOTICE`／`THIRD` 匹配文件名，无任何命中） |
| `pyproject.toml` | 50 行，无 `[project]`、无 `[build-system]`；文件头注释原文「本仓是**工具与插件仓**，不是要发布到 PyPI 的库：没有 [project] / [build-system]，不走 pip install 分发」 |
| 依赖清单 | 两处：`engine/memory/hindsight/requirements.txt`、仓根 `pyproject.toml`（后者只放 pytest／ruff 配置，无运行时依赖声明） |
| `requirements.txt` 内容 | 16 条 `name==version`，无任何许可字段；关键六条实测为 `psycopg2-binary==2.9.13`、`fastmcp==4.2.6`、`sentence-transformers==6.3.0`、`torch==2.11.0`、`uvicorn==0.54.0`、`numpy==2.5.5` |
| 许可事实来源 | 本机默认解释器 `importlib.metadata` 实测六个包全部 `PackageNotFoundError`，即许可信息不随仓内文件携带，只能从包运行的 dist-info `METADATA` 取 |
| 既有随件许可 | ADR-0008 D7、ADR-0026 D5 记明 `security-audit` 以 MIT `LICENSE` 随件入库、原样保留在技能目录内 |
| 既有不分发表述 | ADR-0037 `:19` 有「只自用，暂不对外分发」一句，但该 ADR 议题是记忆账本，未就许可作决策 |

## 问题

方案初稿把 LICENSE 挂在「专有 / Apache-2.0 / MIT 三选一」上作为待拍板项。这个提问方式本身有问题：它默认「必须有一个 LICENSE」，而在这个仓里，LICENSE 要解决的那个问题并不存在。

本仓不发布到 PyPI、不对外分发、没有 `[project]` 声明（`pyproject.toml` 文件头即为明证）。法律上不声明即默认保留所有权利，这正是想要的状态；三选一无论选哪个都不改变实际权利状态，只增加一处需长期维护的文件。

真正缺的是另一件：仓内有 16 条第三方依赖，其中 `psycopg2-binary` 为 LGPL with exceptions，`numpy` 的许可不是单一 BSD（其 `License-File` 达 17 个）。这些依赖的许可告知义务是真实存在的，而仓内没有任何地方承接。**缺的不是「我的许可」，是「我用了谁的、按什么条款」。**

## Decision

### D1 不建 LICENSE

不新建任何仓级 LICENSE 文件。不声明即保留所有权利；等到真要对外分发（发布、私有仓共享、交付客户）时再立，届时的选型取决于分发形态，现在选等于替未来的场景拍板。

### D2 建 THIRD-PARTY-NOTICES.md 承接依赖许可声明

在仓根建 `THIRD-PARTY-NOTICES.md`，逐包记明：包名、版本、许可标识、来源（`engine/memory/hindsight/requirements.txt`）。覆盖范围为该清单内全部 16 条依赖，不只列六条重点包。

### D3 许可值只从 dist-info METADATA 取，不从清单猜

`requirements.txt` 只写 `name==version`，无许可字段；包名与许可之间没有可推导关系。取值来源固定为各包安装后的 `dist-info/METADATA`（`License` 字段、`Classifier` 中的许可分类、`License-File` 计数），并在 notices 中标明取值来源与取数日期。本机默认解释器实测六包均不可导入，故取数须在 hindsight 的实际运行环境内完成。

### D4 随件许可保留原处，不被 notices 取代

既有 vendored 件自带的 `LICENSE`（如 `security-audit` 的 MIT 件）继续留在其技能目录内，notices 只做索引式提及，不搬运、不合并、不改写原文。

## Alternatives

| 备选 | 放弃理由 |
| --- | --- |
| 立专有 LICENSE（保留所有权利） | 与不声明在法律效果上相同，却多一份要解释、要随仓演进的文件；声明「保留所有权利」等于把一个默认状态写死成需要维护的条款 |
| 立 Apache-2.0 | 该许可的价值在专利授权与再分发条款，前提是有再分发。本仓无分发行为，采用它等于对外承诺了不打算履行的开放性 |
| 立 MIT | 与 Apache-2.0 同类问题，且 MIT 最常被理解为「欢迎使用」，与本仓实际意图相反 |
| 什么都不做，许可信息靠包自身携带 | 依赖方的 `dist-info` 在别人的环境里，本仓使用者看不到；`psycopg2-binary` 的 LGPL with exceptions 与 `numpy` 的多许可组合尤其需要显式告知，靠「装上就有」不成立 |
| 只写一句「依赖许可见各包」，不逐包列 | 等于没承接。告知义务的对象是具体条款，不是指路牌 |

## 后果

- 正面：许可相关只维护一处（`THIRD-PARTY-NOTICES.md`），且这一处对应真实义务；不再有「LICENSE 选哪个」的悬空议题。
- 代价：对外分发前必须补 LICENSE 并重审 notices；`numpy` 这类多许可包需要按 `License-File` 逐项核对，不能简化为单一标识。
- 复审触发：①出现任何对外分发行为（PyPI 发布、公开仓、交付客户）；②`requirements.txt` 新增依赖或版本变更导致许可变化；③`pyproject.toml` 出现 `[project]` 或 `[build-system]` 段；④仓内新增 vendored 第三方件且其许可非 MIT／Apache-2.0 类宽松条款。

---
*（内容由AI生成，仅供参考）*
*（内容由AI生成，仅供参考）*
