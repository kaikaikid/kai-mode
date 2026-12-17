# 第三方依赖许可告知

> 口径正本：`docs/adr/0064-license-posture-notices-only.md`（D1 不建 LICENSE，D2 本文件承接依赖许可声明，D3 许可值只从 dist-info METADATA 取、不从清单猜，D4 随件许可留原处只做索引式提及）。
> 本仓不声明许可＝默认保留所有权利；本文件只声明「我用了谁的、按什么条款」。
>
> **取值来源**：`engine/memory/hindsight/requirements.txt` 列出的 16 条依赖，逐包读取各自安装环境的 `dist-info/METADATA`（`License` 字段、`Classifier` 中的许可分类、`License-File` 计数），并在 `License` 与分类都为空时读取 `dist-info/licenses/` 下的随包许可文件首段。
> **取数环境**：`D:\kaikaikid\tools\hindsight-venv`（hindsight 记忆服务的实际运行环境，`engine/memory/memory_paths.py` 的 `venv` 默认值）。
> **取数日期**：2026-12-17（版本号与许可值均为当日实测，未使用任何推断或包名猜测）。
> 复审触发条件见 ADR-0064「后果」：依赖新增或版本变更、出现对外分发行为、仓内新增 vendored 第三方件。

## 随件第三方技能（索引式登记，D4）

| 件 | 版本 | 许可标识 | 取值出处 |
|---|---|---|---|
| `diagram-design`（上游 cathrynlavery/diagram-design，收编在 `skills/diagram-design`） | 2.6 | MIT | 上游 `SKILL.md` frontmatter `license: MIT` 与 `metadata.version: "2.6"`；基线 commit `1b8ff2d6461326b3631ee0aae9398c64b15185a2`（2026-12-17 实测）。随件 LICENSE 留上游原处，不搬运、不改写。 |

## 依赖清单（16 条，与 requirements.txt 逐条对齐）

| 包名 | 清单版本 | 实装版本 | License 字段 | Classifier 许可分类 | License-File 计数 |
|---|---|---|---|---|---|
| hindsight-all | 0.10.1 | 0.10.1 | （空） | （无） | 1 |
| hindsight-api-slim | 0.10.1 | 0.10.1 | （空） | （无） | 1 |
| hindsight-client | 1.3.0 | 1.3.0 | （空） | （无） | 1 |
| hindsight-embed | 0.10.1 | 0.10.1 | （空） | （无） | 1 |
| pg0-embedded | 0.18.1 | 0.18.1 | （空） | License :: OSI Approved :: MIT License | 0 |
| psycopg2-binary | 2.9.13 | 2.9.13 | LGPL with exceptions | License :: OSI Approved :: GNU Library or Lesser General Public License (LGPL) | 1 |
| fastapi | 0.165.0 | 0.165.0 | （空） | （无） | 1 |
| uvicorn | 0.54.0 | 0.54.0 | （空） | （无） | 1 |
| fastmcp | 4.2.6 | 4.2.6 | （空） | License :: OSI Approved :: Apache Software License | 1 |
| fastmcp-slim | 4.2.6 | 4.2.6 | （空） | License :: OSI Approved :: Apache Software License | 0 |
| mcp | 2.3.0 | 2.3.0 | MIT | License :: OSI Approved :: MIT License | 1 |
| mcp-types | 2.3.0 | 2.3.0 | MIT | License :: OSI Approved :: MIT License | 1 |
| pydantic | 2.14.4 | 2.14.4 | （空） | （无） | 1 |
| sentence-transformers | 6.3.0 | 6.3.0 | （空） | （无） | 2 |
| torch | 2.11.0 | 2.11.0 | BSD-3-Clause | （无） | 2 |
| numpy | 2.5.5 | 2.5.5 | （空） | （无） | 17 |

「（空）」＝METADATA 的 `License` 字段缺省或不写许可标识，不是「无许可」；这类包的许可条款写在随包许可文件里，见下表。

## 逐包许可标识（含随包许可文件首段实测）

| 包名 | 许可标识 | 取值出处 |
|---|---|---|
| hindsight-all | MIT License | `dist-info/licenses/LICENSE` 首段「MIT License / Copyright (c) 2025 Vectorize AI, Inc.」 |
| hindsight-api-slim | MIT License | `dist-info/licenses/LICENSE` 首段同上（Vectorize AI, Inc.） |
| hindsight-client | MIT License | `dist-info/licenses/LICENSE` 首段同上（Vectorize AI, Inc.） |
| hindsight-embed | MIT License | `dist-info/licenses/LICENSE` 首段同上（Vectorize AI, Inc.） |
| pg0-embedded | MIT License | METADATA `Classifier` |
| psycopg2-binary | LGPL with exceptions | METADATA `License` 字段 |
| fastapi | MIT License | `dist-info/licenses/LICENSE` 首段「The MIT License (MIT) / Copyright (c) 2018 Sebastián Ramírez」 |
| uvicorn | BSD 三条款形态（未取到标准标识） | `dist-info/licenses/LICENSE.md` 首段「Copyright © 2017-present, Encode OSS Ltd」＋三条款再分发条件；文件内无标准许可名 |
| fastmcp | Apache-2.0 | METADATA `Classifier` ＋ `dist-info/licenses/LICENSE` 首段「Apache License, Version 2.0」 |
| fastmcp-slim | Apache-2.0 | METADATA `Classifier`（无随包许可文件） |
| mcp | MIT | METADATA `License` 字段 ＋ `dist-info/licenses/LICENSE` 首段「MIT License / Copyright (c) 2024 Anthropic, PBC」 |
| mcp-types | MIT | METADATA `License` 字段 ＋ `dist-info/licenses/LICENSE` 首段同上 |
| pydantic | MIT License | `dist-info/licenses/LICENSE` 首段「The MIT License (MIT) / Copyright (c) 2017 to present Pydantic Services Inc.」 |
| sentence-transformers | Apache-2.0 | `dist-info/licenses/LICENSE` 首段「Apache License, Version 2.0, January 2004」；另带 `NOTICE.txt` |
| torch | BSD-3-Clause | METADATA `License` 字段；`LICENSE` 与 `NOTICE` 两个随包文件，NOTICE 声明第三方子模块各自许可 |
| numpy | BSD 三条款形态（主许可，未取到标准标识）＋ 17 个随包许可文件 | `dist-info/licenses/LICENSE.txt` 首段「Copyright (c) 2005-2025, NumPy Developers」＋三条款再分发条件 |

### numpy 的多许可组合（按 `License-File` 逐项核对，不简化为单一标识）

`numpy` 的 `License-File` 计数为 17，除主许可外还包含以下随包许可文件（路径取自 METADATA `License-File` 字段，首段为实测读取）：

- `LICENSE.txt` — 主许可，NumPy Developers，BSD 三条款形态
- `numpy/_core/include/numpy/libdivide/LICENSE.txt` — zlib License
- `numpy/_core/src/common/pythoncapi-compat/COPYING` — BSD Zero Clause License
- `numpy/_core/src/highway/LICENSE` — Apache-2.0 或 BSD-3-Clause 双许可（另含 CC0 1.0 片段）
- `numpy/_core/src/multiarray/dragon4_LICENSE.txt` — MIT 形态（Ryan Juckett）
- `numpy/_core/src/npysort/x86-simd-sort/LICENSE.md` — BSD 3-Clause（Intel）
- `numpy/_core/src/umath/svml/LICENSE` — NumPy Developers 版权
- `numpy/fft/pocketfft/LICENSE.md` — Max-Planck-Society
- `numpy/linalg/lapack_lite/LICENSE.txt` — University of Tennessee / UC Berkeley / UC Denver
- `numpy/ma/LICENSE` — University of Georgia 与 Pierre G.F. Gerard-Marchant
- `numpy/random/LICENSE.md` — NCSA 与 BSD-3-Clause 双许可
- `numpy/random/src/distributions/LICENSE.md`、`mt19937`、`pcg64`、`philox`、`sfc64`、`splitmix64` 六个文件 — 各自声明（MIT、BSD、CC0 等）

`LICENSE.txt` 另记该二进制分发打包的三项软件：OpenBLAS（BSD-3-Clause）、LAPACK（BSD-3-Clause-Open-MPI）、GCC runtime library（GPL-3.0-or-later WITH GCC-exception-3.1）。

### 未取到标准许可标识的包（如实登记）

- `uvicorn`：METADATA 的 `License` 与 `Classifier` 均为空，随包 `LICENSE.md` 为 Encode OSS Ltd 版权加三条款再分发条件，但文件内未出现标准许可名（如 BSD-3-Clause 字样）。本文件按随包文本形态记为「BSD 三条款形态」，**未取到标准标识**。
- `numpy`：主许可文件同样未出现标准许可名；按随包文本形态记为 BSD 三条款形态，**未取到标准标识**。
- 其余 14 条均有 METADATA 字段、分类或随包文件首段的明确许可名。

## 随件许可索引（D4：只提及，不搬运、不合并、不改写）

仓内既有 vendored 件自带的许可文件留在原处，本文件不复制其正文：

- `skills/live-diagram-evidence/LICENSE` — MIT License（首段「Copyright (c) 2026 live-diagram-evidence contributors」），原处保留。
- ADR-0064 事实基准提到的 `security-audit` MIT 随件许可：按 ADR-0008 D7 与 ADR-0026 D5 记述入库；**2026-12-17 实测 `git ls-files` 未在仓内找到该文件的现存副本**，本条按 ADR 记述索引，未取到现存路径，如实登记。

## 本文件不做什么

- 不声明本仓自身许可（ADR-0064 D1：不建 LICENSE，不声明即保留所有权利）。
- 不搬运、不合并、不改写任何随件许可原文（D4）。
- 不从包名或清单推断许可值（D3）；表中每一格都对应一次实测读取。
