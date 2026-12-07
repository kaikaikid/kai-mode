---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_6ae9fd79f25611f189f7525400f8a581
    ReservedCode1: wYD9N5YBi7HSRg89O0JXdy20c002bEKJurcEcogTlujsvQlXccBm1D6pxJ3V9OEcwFnwMM9CcNUnOrTMr2c0efv34O3vLT6sQahoskVT62tF3KPbCNsSOaxoTmto2Ihkw3TbzJUP5GGkkYqRa5hMLvmIH1ETGooBJjEbx83Jaxp5IcPtM7nztGOGd20=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_6ae9fd79f25611f189f7525400f8a581
    ReservedCode2: wYD9N5YBi7HSRg89O0JXdy20c002bEKJurcEcogTlujsvQlXccBm1D6pxJ3V9OEcwFnwMM9CcNUnOrTMr2c0efv34O3vLT6sQahoskVT62tF3KPbCNsSOaxoTmto2Ihkw3TbzJUP5GGkkYqRa5hMLvmIH1ETGooBJjEbx83Jaxp5IcPtM7nztGOGd20=
---

# Kai-mode v8 收尾交接单（死代码与旧口径清理）

> 交接人：matt　｜　日期：2026-12-07　｜　仓：`D:/kaikaikid/tools/kai-mode`（分支 `main`）
> 上一份交接单：`docs/design/2026-12-07-v8-handoff.md`（Step 0–3 的施工单）。本单接在它后面，
> 讲 **Step 4–5 与本轮死代码清理**，以及现在还剩什么。

---

## 一、先看这三条

1. **仓已可用，别重做。** v8 三层（核心协议 × 角色指令 × Profile）全部落地，`doctor.py` 绿、全量测试绿。
   现在的活是收尾与接口字面，不是结构重构。
2. **绝对不许 `rm` / `git rm`。** 本机删除会连锁（已发生过一次 1195 个文件被误删）。删除一律用
   Python `shutil.move` 移到 `C:/tmp/kai-mode-v7-archive/2026-12-07/<子目录>/`，再从 git 索引移除。
3. **改动后必跑三件**：`python scripts/doctor.py`、全量 pytest、`python scripts/plugin-check.py`。
   三绿才算完，别凭感觉。

---

## 二、目标（这一轮到底要什么）

### 上位目标（v8 重构）

把角色层从三份正本拼装，改成两层常驻 + 一份运行配置：

| | v7（已拆） | v8（现行） |
|---|---|---|
| 结构 | 角色 = 工服（canon）× 皮（skin），8 份正本 + 2 套皮 + 8 份人格层 | 角色 = 核心协议（L0）× 角色指令（L1），Profile 落在 `adapters/profiles.json` |
| 正本位置 | `roles/canon/*.md`、`roles/skins/*`、`roles/persona/*.json` | `core/protocol/agent-core-protocol.md`、`roles/role-instructions/*.md` |
| 装配 | 渲染器拼 canon + skin | `rolelib.render_v8_prompt(root, profile_id)` 一次渲染 |
| 状态 | 正本与派生物对账 | 零同步：改了就是改完了，只记指纹校验 |

### 本轮目标（本单范围，已完成）

把退役层留下的**三类死代码**、**旧口径文案**、**对已删目录的空键探测**一次清干净，
让仓回到「无残留、门禁与测试全绿」的可交接状态。判据只有一条：**跑得通、查不到旧概念、门禁不红。**

---

## 三、进度（分段落，均已落地未提交）

| 阶段 | 做了什么 | 结果 |
|---|---|---|
| Step 1 | 门禁收紧：夹具缺文件从 skip 改判红（`chk_skill_bindings` / `chk_profiles` / `chk_workflows`），修 `test_doctor.py` 夹具 | 门禁不再"因为没文件所以跳过" |
| Step 2 | 删旧渲染链：`rolelib` 的 `render_body` / `render_primary` / `render_all` / `resolve_render_spec` / `RenderSpec` / `dispatchable_for_target`，补 `test_contracts_v8.py`、`test_init_dry_run.py` 覆盖 | `rolelib.py` 1193 → 1088 行 |
| Step 3 | 文档口径同步 16 处；补执行记录段；`plugin-check --bump` | `plugins.lock.json` 对齐 |
| Step 4 | `persona.py` 转退役桩；`build_kai_mode_map.py` 换源到 v8 三层；`test_rename_project` 换样本；结构页重生成并发 magpie artifact | 页面不再读 canon／skin |
| Step 5 | 空目录移回隔离区、`openbot-projection` 同步转绿、`summary-derived` 去词、`workflows/` 补登 `repo_only`、四段提交 | 门禁 49 项全绿 |
| **本轮** | **删失败关闭桩（`load_canon` / `load_skin` / `render_depth`）、`persona.py` 移归档、`role-memory.py` 拆账本模式、生成器空键探测拆除、README 与 docstring 口径修正** | **见第五节读数** |

### 本轮改动清单

- `scripts/rolelib.py`：删三段失败关闭桩（约 105 行），只剩 v8 渲染路径。
- 原 persona 退役桩（`scripts/` 下那个 40 行的 `persona.py`）整文件移入 `C:/tmp/kai-mode-v7-archive/2026-12-07/deadcode/`，git 记为 `D`。
- `scripts/role-memory.py`：434 → 274 行。删 SQLite 账本模式（`ledger_*`、`--db`、`import/from-jsonl`），
  只留 `--log` 一条路。改动前副本在 `deadcode/role-memory.py.before-cleanup`。
- `scripts/build_kai_mode_map.py`：删 `D["canon"]` / `D["skins"]` / `D["persona"]` 三个空键与 `os.path.isdir(gone)` 探测循环，
  `v8["retired"]` 改为静态写死；撤掉勘误表里「8 角色齐全的 skins」一条。
- `scripts/render-roles.py`、`roles/README.md`、`docs/persona-layer.md`、`docs/jobs.md`、`scripts/doctorlib/checks_roles.py`：口径改述，去掉对已删文件与已删门禁的指针。
- `scripts/tests/test_contracts_v8.py`：删两条钉住"桩抛错"的用例（合计减 2 条，故测试总数 671 → 669）。

---

## 四、遇到的问题（每个都踩过一次，照这份避坑）

### 问题 1：失败关闭桩没人删，因为测试在钉它

v8 的演进策略是「先删正本目录，代码留桩：调用即抛 `RoleError`」，避免旧调用点瞬间 `AttributeError`。
代价是桩永远没人删——它已经不再装任何逻辑，唯一的"调用方"是两条断言它会抛错的测试
（`test_canon_loader_raises_after_v8_removal`、`test_skin_loader_raises_after_v8_removal`）。

**处置**：连桩带测试一起删。判断是否死桩的标准不是"有没有人调用"，而是**它执行的语句里还有没有真实逻辑**。

### 问题 2：`role-memory.py` 删分支只删主调度，4 个 `cmd_*` 各引一次

先删了 `--db` 的主调度段，结果 `cmd_append` / `cmd_rollback` / `cmd_check` / `cmd_show` 里各有一句
`if a.db: return ledger_xxx(a)`，而 argparse 已不再提供 `db` 属性 → `AttributeError: Namespace object has no attribute 'db'`，
**15 条测试同时红**。

**处置**：`grep` 到底，把 argparse 定义、四个 `cmd_*` 分支、docstring、help 文本里的 `--db` 全清；改完立刻单跑该模块测试。
**教训**：删一个参数，要清的是"定义 + 所有读取点 + 文档"，少一处就是运行期炸。

### 问题 3：拆空键探测，牵出两处连锁红灯

删掉 `D["canon"] = []` 后单独跑生成器是好的，但 `doctor.py` 立刻多出两个红：

- `pointer-targets`：`docs/jobs.md`、`docs/persona-layer.md` 正文里还写着 `scripts/persona.py` ——文件已归档，指针断。
- `output-contract`：`roles/README.md:24` 我改写时用了「L0／L1」，被判据的退役词 `\bL[1-4]\b` 命中。

**处置**：指针改成不带仓内路径的叙述（"已归档"/"已随层删除"）；README 改成「核心协议／角色指令／Profile」。
**教训**：门禁判据是按字面正则扫的，写文案时不能顺手用旧层级符号。

### 问题 4：生成器去磁盘探已删目录，会让"重建空目录"看起来像复活

原逻辑：`for gone in (canon, skins, persona): if not isdir(gone): v8["retired"].append(...)`。
问题有二：一是对已删目录做无意义 `stat`；二是**有人随手 `mkdir roles/canon` 就会让页面显示"该层还在"**；
三是渲染层会拖出「未读取到」的假条目。

**处置**：退役是既定事实，直接 `v8["retired"] = ["canon", "skins", "persona"]`，不碰磁盘。

### 问题 5：文件被外部改写，编辑会被静默回退

本轮有一次 `edit_file` 报「文件自上次读取后已被外部修改」，重读后再编辑"成功"，但复查发现**该处修改其实没落地**。
凡是同一个文件在同一轮被多处编辑，或你离开过该文件，**改完必须 `grep` 复核**，别信"成功"回执。

### 问题 6：退役概念没有机械门禁

`docs/canon.json` 的 `retired_terms` 共 38 条，全是旧机场／舰队／五角色词，**不含 `canon`、`skin`、`persona`、`工服`、`人格层`**。
所以这轮退役没有任何门禁自动拦截，B 类残留只能人工扫、人工清。
是否把 `canon`/`skin`/`persona` 加进 `retired_terms` 是个待决问题——加了会连带命中设计史文档，需先界定豁免范围。

---

## 五、当前真实状态（2026-12-07 实测）

| 项 | 读数 |
|---|---|
| `python scripts/doctor.py` | 49 项｜绿 46｜红 0｜跳过 3｜结论绿（rc=0） |
| 全量测试 | 669 passed｜1 skipped｜0 failed（约 7.5 分钟） |
| `python scripts/plugin-check.py` | 7 个插件／37 个技能／0 项红 |
| 结构页 | `kai-mode-structure-flow.html`，92,302 字符、20 份源文件，「未读取到」条目 0 |
| 工作区 | 64 项未提交；已提交未推 4 个 commit（`HEAD 9361401`） |
| 隔离区 | `C:/tmp/kai-mode-v7-archive/2026-12-07/`：`canon/`（8 份）、`skins/`、`persona/`（8 份）、`deadcode/`（2 份） |

---

## 六、剩下的活

1. **OpenBot 适配层**：`openbot-projection` 门禁已转绿，但适配层内容本身会长自做，别去动。
2. **C 类接口字面**（改了会牵动调用方，需单独决策）：
   - `handoff` 六字段里仍含 `persona`；
   - `memory_bindings.py` 的命名仍按"canon 职业"；
   - `checks_paths.py` 的参数名仍是 `personas`；
   - `export-role-registry.py` 两个无引用旧 schema 常量。
3. **断链引用**：全仓 31 文件 / 101 条，真断链集中在 OpenBot 代理卡（`roles/canon/reviewer.md` 等）、
   `adapters/role-person-candidates.json`、`roles/memory-bindings.json:5`、`CHANGELOG.md` 16 处。
4. **历史文档**：`docs/design/` 下 v7 设计史保留原样（有意为之），不算残留。
5. **提交**：本轮改动全在工作区，建议按「rolelib 死代码」「role-memory 账本拆除」「生成器空键」「文档口径」四段提交，
   **不 `git add -A`、不 push**。

---

## 七、验收命令

```bash
cd /d/kaikaikid/tools/kai-mode

# 1. 门禁：期望 总结：49 项 ｜ 绿 46 ｜ 红 0 ｜ 跳过 3 ｜ 结论：绿
python scripts/doctor.py

# 2. 测试：期望 669 passed, 1 skipped
python -m pytest scripts/tests engine/tests -q --tb=line -rf -p no:cacheprovider

# 3. 插件锁
python scripts/plugin-check.py

# 4. 零残留：源码树不该再有旧层符号
grep -rn "load_canon\|load_skin\|render_depth\|canon_dir\|skin_path\|role_frontmatter" scripts/ roles/ --include=*.py --include=*.md
# 期望：无输出（`.claude/worktrees/` 与 `.worktrees/` 内的旧分支不算）

# 5. 结构页重生成后自检
python scripts/build_kai_mode_map.py
grep -c "未读取到" kai-mode-structure-flow.html   # 期望 0
```

---

## 八、红线

- 不真删文件（`rm` / `git rm` / `git add -A` 一律不用），只用 `shutil.move` 移隔离区。
- 不 push 远端。
- 不在 `C:\Windows`、`C:\Program Files`、`C:\ProgramData` 落任何东西。
- `roles/role-instructions/<person_id>.md` 是角色身份唯一家；`adapters/profiles.json` 是 Profile 唯一家。
  别新建 `roles/canon/`、`roles/skins/`、`roles/persona/`——建了就是给已退役的层续命。
*（内容由AI生成，仅供参考）*
