# v8 破坏性重构执行清单（P4 砍 canon＋双皮 → P5 门禁收敛）

**版本**：v1（2026-12-07 13:40）
**用途**：交给执行者逐步执行与校验。每步都有**命令**、**预期输出**、**失败处置**。
**执行者须知**：本清单按顺序执行，**不得跳步**。每步末尾的「验收」不过关就不要进下一步。
**红线**：①不真删文件，只移到隔离区 ②不用 `rm`／`git rm`（本机安全层会连锁删）③不 `git add -A` ④不 push。

---

## 零、开工前必读

### 0.1 现状（已核实，2026-12-07 13:40）

| 项 | 实测值 |
|---|---|
| 门禁 | **53 项｜绿 49｜红 1｜跳过 3｜rc=1** |
| 唯一红项 | `openbot-projection`（会长指定适配层自做，**全程保留**，不算失败） |
| 测试 | scripts/tests 631 项 + engine/tests 142 项，**全绿** |
| 工作区 | 69 个文件未提交（全是本次 v7→v8 改动） |
| 隔离区 | `C:/tmp/kai-mode-v7-archive/2026-12-07/`（P4 第四刀用） |

### 0.2 已完成阶段（**不要重做**）

| 阶段 | 交付物 | 状态 |
|---|---|---|
| P0 建 L0 | `core/protocol/agent-core-protocol.md` | ✅ 门禁绿 |
| P1 建 L1 | `roles/role-instructions/` 5 份（ellen_joe / kona / reinhardt / koichi_araki / snow） | ✅ 门禁绿 |
| P2 建 Profile | `adapters/profiles.json` 5 个 Profile + doctor `profiles` 门禁 | ✅ 探针实测能报红 |
| P3 补 Workflow | `workflows/` 4 条 + jobs 补 4 字段 + doctor `workflows` 门禁 | ✅ 门禁绿 |
| P4 第 1 刀 | `rolelib.render_v8_prompt()`（Profile×L0×L1 渲染口，与旧口并存） | ✅ 5 个 Profile 可渲染 |
| P4 第 2 刀 | `export-role-registry.build_profile_registry()` + `roles/registry/profile-registry/` | ✅ 导出成功 |
| P4 第 3 刀 | doctor 新增 `core-protocol` / `role-instructions` / `workflows` 三门禁 | ✅ 探针实测能报红 |

### 0.3 本清单要做的事

**P4 第 4 刀**（删文件）＋ **P5**（门禁收敛）＝ 剩下的全部。

### 0.4 受影响资产精确清单（已逐项核实，不是估算）

**依赖 canon 的脚本（8 个）**
```
scripts/rolelib.py              渲染核心（load_canon / CANON_BLOCKS / load_skin / SKINS）
scripts/export-role-registry.py 导出器（生成 profession/role registry）
scripts/render-roles.py         宿主投影入口（cmd_prompt / cmd_bootstrap / cmd_dispatch 等）
scripts/output-contract.py      契约门禁实现（会重渲染 canon 做比对）
scripts/build_kai_mode_map.py   地图生成
scripts/memory_bindings.py      绑定校验（只依赖 SKINS 常量）
scripts/doctorlib/checks_roles.py
scripts/doctorlib/checks_contracts.py
scripts/doctorlib/checks_registry.py
```

**依赖 canon/skin 的门禁函数（11 个，分布在 3 个文件）**
```
checks_roles.py      chk_role_canon        load_canon, SKINS
checks_roles.py      chk_landing_compare   load_canon, load_skin, SKINS
checks_roles.py      chk_persona           load_skin, SKINS
checks_roles.py      chk_role_boundary     roles/canon
checks_roles.py      chk_slot_binding      roles/canon
checks_roles.py      chk_memory_quality    roles/canon
checks_contracts.py  chk_emoji_derivation  roles/canon, roles/skins
checks_contracts.py  chk_spec_shared       roles/canon, SKINS
checks_contracts.py  chk_summary_derived   load_skin
checks_contracts.py  chk_role_person_candidates  roles/canon, roles/skins
checks_registry.py   chk_skill_bindings    roles/canon
```

**钉死 canon/skin 的测试（精确 26 项，全在 `scripts/tests/test_roles.py`）**
```
test_eight_roles_two_skins_six_hosts
test_exactly_one_primary_and_it_is_the_primary_canon
test_kind_splits_primary_and_specialist_seven
test_canon_has_exactly_four_blocks_in_order
test_canon_body_is_host_neutral
test_skin_identity_states_the_name
test_ac08_canon_byte_identical_across_skins_all_hosts
test_ac08_filenames_stable_across_skins
test_fingerprint_is_recomputable
test_canon_fingerprint_ignores_line_endings
test_canon_fingerprint_matches_normalized_git_blob
test_entry_fingerprint_ignores_json_whitespace_and_key_order
test_readonly_roles_get_no_write_tools_on_qoder
test_prompt_equals_body_of_rendered_file
test_coordinator_has_no_retired_people_or_primary_identity
test_bootstrap_card_names_primary_and_all_seven
test_reverse_missing_skin_role_is_red
test_reverse_identity_without_name_is_red
test_mutation_fixture_is_not_a_noop
test_render_fails_closed_without_summary_slots
test_shared_blocks_present_in_order_and_canon_never_copies_them
test_summary_title_carries_the_role_own_emoji
test_slot_binding_gate_is_green_on_real_repo
test_emoji_derived_gate_catches_skin_emoji_change
test_summary_derived_gate_tolerates_gold_short_pointer
test_landing_compare_skips_files_without_fingerprint
```
> 同文件另有 **65 项与 canon 无关**，不要一起删。

**其它测试文件的 canon 依赖**
```
test_contracts.py       15 项（load_canon / CANON_BLOCKS / load_skin / SKINS）
test_output_contract.py 30 项（roles/canon / summary-slots）
test_render_spec.py     14 项（skins / summary-slots）
test_init_roles.py       6 项（load_canon / load_skin）
test_memory_bindings.py 21 项（只依赖 SKINS 常量，改常量即可）
```

**待处置文件**
```
roles/canon/*.md              8 份工服正本（488 行）
roles/skins/generic.json      通用职业名皮
roles/skins/guild.json        酒馆具名皮
roles/persona/*.json          8 份人格层
roles/workwear-skill-map.json 工服→技能映射表（今天上午建的，v8 失去宿主）
roles/summary-slots.json      槽位表（roles 段 8 键 → 需收敛到 5 人）
roles/presets/*.json          3 份预设（content-small / deep-build / review-only）
roles/registry/profession-registry/  v8 无宿主
roles/registry/role-registry/        16 条（8 工服 × 2 皮）→ v8 归零
roles/registry/profile-registry/     ✅ 保留，这是 v8 的正本
```

### 0.5 基线快照（**第一步必做，出问题靠它对比**）

```bash
cd /d/kaikaikid/tools/kai-mode

# 存门禁基线
python scripts/doctor.py > C:/tmp/v8-baseline-doctor.txt 2>&1
# 存测试基线
"/c/Users/Administrator/AppData/Local/Programs/Python/Python312/python.exe" \
  -m pytest scripts/tests engine/tests -q --tb=line -rf -p no:cacheprovider \
  > C:/tmp/v8-baseline-pytest.txt 2>&1
# 存改动面快照
git status --short > C:/tmp/v8-baseline-gitstatus.txt
git diff > C:/tmp/v8-baseline-full.diff
```

**预期输出**：三个文件都非空；doctor 尾部为「53 项 ｜ 绿 49 ｜ 红 1 ｜ 跳过 3」；pytest 尾部为 `777 passed`。

**失败处置**：若基线本身不绿（除 `openbot-projection` 外有别的红项，或测试有 failed），**立即停手**并报告——说明前序阶段没做干净，不能带着红基线往下改。

---

## 阶段 A：隔离区建立与文件移出（第 4 刀）

### A1. 建隔离区并整体备份

```bash
mkdir -p /c/tmp/kai-mode-v7-archive/2026-12-07
cd /d/kaikaikid/tools/kai-mode
cp -r roles /c/tmp/kai-mode-v7-archive/2026-12-07/roles-full-backup
ls /c/tmp/kai-mode-v7-archive/2026-12-07/roles-full-backup/
```

**预期输出**：列出 `README.md canon input-contract.md memory-bank-policy.md memory-bindings.json persona presets registry skins summary-slots.json workwear-skill-map.json role-instructions` 等条目。

**失败处置**：`cp` 失败就停——没有备份不能动任何文件。

### A2. 移出 canon（8 份工服正本）

```bash
cd /d/kaikaikid/tools/kai-mode
mkdir -p /c/tmp/kai-mode-v7-archive/2026-12-07/canon
python -c "
import shutil, pathlib
src = pathlib.Path('roles/canon'); dst = pathlib.Path('C:/tmp/kai-mode-v7-archive/2026-12-07/canon')
for f in sorted(src.glob('*.md')):
    shutil.move(str(f), str(dst / f.name)); print('moved', f.name)
"
ls roles/canon/ 2>/dev/null || echo "roles/canon 已空"
ls /c/tmp/kai-mode-v7-archive/2026-12-07/canon/
```

**预期输出**：8 行 `moved`，隔离区列出 8 个 `.md`；`roles/canon/` 目录可能还在但已空。

**为什么用 Python `shutil.move`**：本机 `rm` / `git rm` 会被安全层拦截并可能连锁删整个工作树；移动是改名，安全且可恢复。

**失败处置**：若报「文件被占用」，先关掉占用它的编辑器/终端，再重跑。**不要**改用 `rm`。

### A3. 移出双皮（2 份 skin）

```bash
cd /d/kaikaikid/tools/kai-mode
mkdir -p /c/tmp/kai-mode-v7-archive/2026-12-07/skins
python -c "
import shutil, pathlib
src = pathlib.Path('roles/skins'); dst = pathlib.Path('C:/tmp/kai-mode-v7-archive/2026-12-07/skins')
for f in sorted(src.glob('*.json')):
    shutil.move(str(f), str(dst / f.name)); print('moved', f.name)
"
ls /c/tmp/kai-mode-v7-archive/2026-12-07/skins/
```

**预期输出**：2 行 `moved`（`generic.json`、`guild.json`）。

### A4. 移出工服映射表

```bash
cd /d/kaikaikid/tools/kai-mode
python -c "
import shutil
shutil.move('roles/workwear-skill-map.json',
            'C:/tmp/kai-mode-v7-archive/2026-12-07/workwear-skill-map.json')
print('moved workwear-skill-map.json')
"
ls roles/workwear-skill-map.json 2>/dev/null || echo "已移出"
```

### A5. 收敛 persona（8 份 → 5 份）

**先看哪些要留**：在岗 5 人是 `ellen_joe` / `kona` / `reinhardt` / `koichi_araki` / `snow`；现有 persona 是按**工服**命名的（primary / coordinator / researcher / architect / engineer / designer / writer / reviewer），**键名对不上人**。

```bash
cd /d/kaikaikid/tools/kai-mode
echo "=== 现有 persona 内容（判断哪些内容要留） ==="
python -c "
import json, io, pathlib
for f in sorted(pathlib.Path('roles/persona').glob('*.json')):
    d = json.load(io.open(f, encoding='utf-8'))
    core = d.get('identity_core') or {}
    print(f'{f.stem:14s} name={core.get(\"name\")!r:20s} version={core.get(\"version\")}')
"
```

**预期输出**：8 行，显示各 persona 的 name 与 version。

**决策点（执行者按此办）**：
- persona 的内容已全部并入 `roles/role-instructions/*.md`（P1 做过），**persona 层整体移出**，不新建 5 份。
- 理由：v8 的 L1 角色指令已含身份、语气、职责；再留一份 persona 就是第二个可写家，必然漂移。

```bash
cd /d/kaikaikid/tools/kai-mode
mkdir -p /c/tmp/kai-mode-v7-archive/2026-12-07/persona
python -c "
import shutil, pathlib
src = pathlib.Path('roles/persona'); dst = pathlib.Path('C:/tmp/kai-mode-v7-archive/2026-12-07/persona')
for f in sorted(src.glob('*.json')):
    shutil.move(str(f), str(dst / f.name)); print('moved', f.name)
"
ls /c/tmp/kai-mode-v7-archive/2026-12-07/persona/ | wc -l
```

**预期输出**：8 行 `moved`，隔离区 persona 目录计 8 个文件。

### A6. 移出旧 registry（profession / role）

```bash
cd /d/kaikaikid/tools/kai-mode
mkdir -p /c/tmp/kai-mode-v7-archive/2026-12-07/registry
python -c "
import shutil, pathlib
for name in ('profession-registry', 'role-registry'):
    src = pathlib.Path('roles/registry') / name
    if src.is_dir():
        shutil.move(str(src), str(pathlib.Path('C:/tmp/kai-mode-v7-archive/2026-12-07/registry') / name))
        print('moved', name)
"
ls roles/registry/
```

**预期输出**：`moved profession-registry` / `moved role-registry`；`roles/registry/` 只剩 `profile-registry`。

**验收 A 阶段**：
```bash
cd /d/kaikaikid/tools/kai-mode
echo "=== 源码树应已无 canon/skin/persona ==="
ls roles/canon roles/skins roles/persona 2>&1 | head -5
echo "=== 隔离区应齐全 ==="
ls /c/tmp/kai-mode-v7-archive/2026-12-07/
echo "=== v8 三层仍在 ==="
ls core/protocol/ roles/role-instructions/ roles/registry/profile-registry/
```

**预期输出**：前两项报「No such file or directory」或空目录；隔离区列出 `canon skins persona registry workwear-skill-map.json roles-full-backup`；v8 三层文件齐全。

**失败处置**：若 v8 三层缺文件，说明前面阶段没做完整，停手报告。

---

## 阶段 B：让代码不再引用已删文件（不改行为，只断引用）

> 原则：**先让代码「容忍文件不存在」，不要一上来就删门禁**。这样每步只红该红的那几项，能定位。

### B1. 跑一次 doctor，拿到「移出文件后」的红项清单

```bash
cd /d/kaikaikid/tools/kai-mode
python scripts/doctor.py 2>&1 | grep -E "^\[红\]" > C:/tmp/v8-after-move-red.txt
cat C:/tmp/v8-after-move-red.txt
echo "=== 红项数 ==="
wc -l < C:/tmp/v8-after-move-red.txt
```

**预期输出**：红项**明显多于 1**（预计 8–12 项）。这是**正常的**——阶段 B 的任务就是把它们逐个消掉。

**记录**：把这个清单存下来，它是阶段 B 的工作表。**不要**因为红项变多就回滚——文件已在隔离区，安全。

### B2. 改 `rolelib.py`：canon/skin 相关函数改为「缺失即明确报错」，不再静默

**改什么**：`load_canon()` / `load_skin()` 在文件不存在时应抛 `RoleError` 且信息里写清「v8 已移除 canon 层，请用 render_v8_prompt」——**不要**让它返回空字符串或 None（那会让下游门禁拿到空数据却判绿）。

```bash
cd /d/kaikaikid/tools/kai-mode
grep -n "def load_canon" -A 14 scripts/rolelib.py
grep -n "def load_skin" -A 14 scripts/rolelib.py
```

**预期输出**：两段函数体，能看到它们现在怎么读文件。

**改法**（执行者按此改，保持失败关闭）：
```python
def load_canon(root: Path, role_id: str) -> str:
    """v8 已移除 canon 层。保留函数只为让旧调用点给出明确错误，不静默返回空。"""
    raise RoleError(
        f"v8 已移除 canon 层（roles/canon/ 不存在）：role={role_id!r}。"
        f"请改用 render_v8_prompt(root, profile_id)。"
        f"归档见 C:/tmp/kai-mode-v7-archive/2026-12-07/canon/"
    )
```
`load_skin()` 同理。

**验收**：
```bash
cd /d/kaikaikid/tools/kai-mode
python -c "
import sys; sys.path.insert(0,'scripts')
import rolelib as rl
from pathlib import Path
try:
    rl.load_canon(Path('.'), 'coordinator')
    print('FAIL: 没抛错')
except rl.RoleError as e:
    print('OK 抛错:', str(e)[:80])
"
```

**预期输出**：`OK 抛错: v8 已移除 canon 层（roles/canon/ 不存在）：role='coordinator'…`

### B3. 改 `rolelib.validate()`：不再校验 canon×skin 矩阵

**改什么**：`validate()` 原本强校验「canon 集合 == ROLE_IDS」「两皮皮肤集合 == ROLE_IDS」「frontmatter 六键序」「块标题逐字」等。canon 没了，这些判据失去宿主。

```bash
cd /d/kaikaikid/tools/kai-mode
grep -n "def validate" -A 6 scripts/rolelib.py | head -12
grep -n "ROLE_IDS\|KIND_BY_ROLE\|CANON_BLOCKS\|META_KEYS\|SKINS" scripts/rolelib.py | head -25
```

**改法**：`validate()` 改为只校验 v8 三层（核心协议在位、角色指令在位、Profile 自洽），**删掉** canon/skin 相关断言。`ROLE_IDS` / `CANON_BLOCKS` / `SKINS` / `KIND_BY_ROLE` / `META_KEYS` 常量**保留但标退役注释**——因为 `memory_bindings.py`、`checks_registry.py` 还引用 `SKINS`，全删会连带炸。

**验收**：
```bash
cd /d/kaikaikid/tools/kai-mode
python -c "
import sys; sys.path.insert(0,'scripts')
import rolelib as rl
from pathlib import Path
print('validate:', rl.validate(Path('.')) or 'OK 无问题')
"
```

**预期输出**：`validate: OK 无问题`（或列出与 canon 无关的真实问题）。

### B4. 改 `export-role-registry.py`：只导出 profile registry

**改什么**：`build_role_doc()` / `build_profession_doc()` 依赖 canon，删掉；`main()` 只保留 `profile-registry/v1.json`。

```bash
cd /d/kaikaikid/tools/kai-mode
grep -n "def build_role_doc\|def build_profession_doc\|def main\|profession-registry\|role-registry" scripts/export-role-registry.py | head
```

**改法**：删两个 build 函数；`main()` 的返回 dict 只留 `"profile-registry/v1.json": build_profile_registry(root, memory)`。

**验收**：
```bash
cd /d/kaikaikid/tools/kai-mode
python scripts/export-role-registry.py 2>&1 | tail -5
ls roles/registry/
python -c "
import json,io
d=json.load(io.open('roles/registry/profile-registry/v1.json',encoding='utf-8'))
print('profiles:', len(d['profiles']), '| core sha:', d['core_protocol']['sha256'][:12])
"
```

**预期输出**：导出无报错；`roles/registry/` 只有 `profile-registry`；`profiles: 5`。

### B5. 改 `memory_bindings.py`：`SKINS` 常量退役

**改什么**：`SKINS` 只用于校验绑定表的 `role_skin` 字段。v8 没有皮了，绑定表若还留 `role_skin` 就是悬空字段。

```bash
cd /d/kaikaikid/tools/kai-mode
grep -n "SKINS\|role_skin" scripts/memory_bindings.py
grep -n "role_skin" roles/memory-bindings.json | head
```

**决策点（执行者按此办）**：
- 绑定表的 `role_skin` 字段**删除**（v8 无皮）。
- 校验器删掉 `role_skin` 合法性判断，但**保留**「绑定表不许有 status」那条（今天上午刚立的规矩，仍有效）。

**改法**：
1. `roles/memory-bindings.json`：删掉每个 agent 条目的 `"role_skin": "..."` 行。
2. `scripts/memory_bindings.py`：删 `skin` 校验段与 `SKINS` 常量。

**验收**：
```bash
cd /d/kaikaikid/tools/kai-mode
python -c "
import sys; sys.path.insert(0,'scripts')
import memory_bindings as mb
from pathlib import Path
p = mb.validate(Path('.'))
print('problems:', len(p))
for x in p: print(' -', x)
"
```

**预期输出**：`problems: 0`。

**失败处置**：若报「role_skin 非法」说明 JSON 没删干净；若报「未知人物」说明删错了行——从 `C:/tmp/v8-baseline-full.diff` 恢复该文件重做。

### B6. 改 `render-roles.py`：子命令改为 v8 语义

**改什么**：`cmd_prompt` / `cmd_render` / `cmd_bootstrap` / `cmd_dispatch` / `cmd_depth` / `cmd_contracts` 都按 `--role` + `--skin` 取 canon。v8 只有 Profile。

```bash
cd /d/kaikaikid/tools/kai-mode
python scripts/render-roles.py --help 2>&1 | head -30
grep -n "add_parser\|add_argument" scripts/render-roles.py | head -30
```

**决策点（执行者按此办）**：
- `prompt` 子命令改为 `--profile <id>`，调 `render_v8_prompt`。
- `render` / `emit-table` / `bootstrap` / `depth` / `dispatch` / `contracts` 这些**依赖 canon 四块或皮肤的子命令全部删除**——它们没有 v8 对应物（v8 的专业能力走 Skill 按需加载，不再有「渲染一份角色正本到宿主」这件事）。
- `validate` 子命令保留（已随 B3 改为校验 v8 三层）。

**验收**：
```bash
cd /d/kaikaikid/tools/kai-mode
python scripts/render-roles.py --help 2>&1 | head -12
echo "=== v8 渲染 ==="
python scripts/render-roles.py prompt --profile shark 2>&1 | head -6
echo "=== 长度 ==="
python scripts/render-roles.py prompt --profile shark 2>&1 | wc -c
```

**预期输出**：help 里只剩 `validate` 与 `prompt`；prompt 输出首行是 `<!-- kai-v8 profile=shark role=ellen_joe …` 指纹行；长度约 7800 字符。

### B7. 改 `output-contract.py`：去掉「重渲染 canon 比对」

**关键**（前面核到的隐患）：这个门禁内部会**重渲染 canon 做比对**（约第 271–289 行），canon 没了它会直接炸或误判。

```bash
cd /d/kaikaikid/tools/kai-mode
sed -n '260,300p' scripts/output-contract.py
sed -n '315,330p' scripts/output-contract.py
```

**改法**：
1. 删掉「重渲染 canon 到临时目录再比对共享块」那段（约 271–295 行）。
2. 第 322 行附近的 `roles/canon/coordinator.md` / `roles/canon/writer.md` 白名单路径删掉。
3. 保留其余判据（退役词黑名单、`canon:allow-retired` 标记等）——它们扫的是全仓文件，不依赖 canon 存在。

**验收**：
```bash
cd /d/kaikaikid/tools/kai-mode
python scripts/doctor.py 2>&1 | grep -E "output-contract|^总结"
```

**预期输出**：`[绿] output-contract …`（或该项被正常跳过），总结行红项比 B1 时少。

### B8. 改 `build_kai_mode_map.py`

```bash
cd /d/kaikaikid/tools/kai-mode
grep -n "load_canon\|load_skin\|ROLE_IDS\|SKINS\|roles/canon\|roles/skins" scripts/build_kai_mode_map.py | head -15
python scripts/build_kai_mode_map.py --help 2>&1 | head -8
```

**改法**：把读 canon/skin 的段改为读 `adapters/profiles.json` + `roles/role-instructions/`；若该脚本只是生成一张导航地图且改动量大，**可先让它在 canon 缺失时明确 skip 并输出说明**（比硬改风险低），留到 P5 再决定是否重写。

**验收**：
```bash
cd /d/kaikaikid/tools/kai-mode
python scripts/build_kai_mode_map.py 2>&1 | tail -5
```

**预期输出**：不抛未捕获异常（明确 skip 也算过）。

### B9. 阶段 B 验收

```bash
cd /d/kaikaikid/tools/kai-mode
python scripts/doctor.py 2>&1 | grep -E "^\[红\]" 
python scripts/doctor.py 2>&1 | tail -1
```

**预期输出**：红项应只剩「依赖 canon 的门禁本身」（`role-canon` / `persona-layer` / `slot-binding` / `emoji-derived` / `spec-shared` / `summary-derived` / `landing-compare` / `role-boundary` / `canon-dup` / `skill-bindings` / `role-registry` / `dispatch-preset` 等），**不应**再有「文件读不出来」「Traceback」这类崩溃型红项。

**失败处置**：若出现 Traceback，说明还有脚本在硬读已删文件——按 B1 的清单逐个定位（`grep -rn "roles/canon\|roles/skins\|roles/persona" scripts/`）。

---

## 阶段 C：门禁逐项处置（删 / 改 / 留）

> 每项处置后跑一次 doctor，确认只影响这一项。

### C1. 处置表（执行者照表办）

| 门禁 id | 现状依赖 | v8 处置 | 理由 |
|---|---|---|---|
| `role-canon` | canon×skin×host 矩阵 | **删** | 判据主体（canon 四块、皮肤集合、宿主中性）已无宿主 |
| `persona-layer` | persona 与 guild skin 逐字一致 | **删** | persona 层已移出，身份并入 L1 |
| `slot-binding` | summary-slots 点名字段须在 canon 存活 | **改** | 改为「槽位表点名的角色须在 role-instructions 存活」 |
| `emoji-derived` | 表情唯一家在皮肤 | **改** | 改为「表情唯一家在 role-instructions」 |
| `spec-shared` | canon 不许抄共享块 | **改** | 改为「role-instructions 不许抄 L0 核心协议内容」 |
| `summary-derived` | 总结标题由 skin 派生 | **改** | 改为由 role-instructions 派生 |
| `landing-compare` | 投影指纹与重渲染比对 | **改** | 改为比对 v8 渲染（Profile×L0×L1）指纹 |
| `role-boundary` | canon 里的边界句 | **改** | 改为查 role-instructions 的「禁止事项」段 |
| `canon-dup` | 退役词黑名单 + 判据键单点 | **留但改名** | 判据本身仍有效（扫全仓），改名 `dup-guard` 更准 |
| `skill-bindings` | roles/canon 路径存在性 | **改** | 改为查 role-instructions 路径 |
| `role-registry` | 2 份 registry 与 8 正本一致 | **改** | 改为「profile-registry 与 5 份角色指令一致」 |
| `role-projection` | 职能子代理 → 宿主 agent 目录 | **删** | v8 不再渲染角色正本到宿主 |
| `dispatch-preset` | presets 与 role 绑定 | **改** | presets 改为与 Profile 绑定 |
| `role-person-candidates` | 临时工池（皮＋canon 一对） | **改** | 池里的「皮＋canon」改为「技能包」；若无候选池则 skip |
| `memory-quality` | 读 roles/canon | **改** | 去掉 canon 读取段，保留今天上午加的三条写权判据 |
| `depth-publish` | 深度层投影与 persona 逐字一致 | **删** | persona 已移出 |
| `core-protocol` | — | **留** | v8 新门禁 |
| `role-instructions` | — | **留** | v8 新门禁 |
| `workflows` | — | **留** | v8 新门禁 |
| `profiles` | — | **留** | v8 新门禁 |
| `openbot-projection` | — | **留（保持红）** | 会长指定适配层自做 |

**统计**：删 4 项（`role-canon` / `persona-layer` / `role-projection` / `depth-publish`），改 11 项，留 5 项（4 个 v8 新门禁 + `openbot-projection`）。

### C2. 删门禁的做法（逐个来，不批量）

以删 `role-canon` 为例：

```bash
cd /d/kaikaikid/tools/kai-mode
# 1) 看它注册在哪
grep -n "role-canon" scripts/doctorlib/__init__.py
# 2) 删注册行（用 Edit 工具精确删那一行）
# 3) 删 import 里的 chk_role_canon
# 4) 删 checks_roles.py 里的函数体（整段 def 到下一个 def 之前）
# 5) 跑门禁确认只少这一项
python scripts/doctor.py 2>&1 | tail -1
```

**预期输出**：每删一项，总项数减 1（53 → 52 → 51 …），红项不新增。

**失败处置**：若删完出现 NameError / ImportError，说明还有别处引用该函数——`grep -rn "chk_role_canon" scripts/` 找出来一起清。

### C3. 改门禁的做法（以 `slot-binding` 为例）

```bash
cd /d/kaikaikid/tools/kai-mode
grep -n "def chk_slot_binding" -A 40 scripts/doctorlib/checks_roles.py
```

**改法要点**：
1. 把读 `roles/canon/<rid>.md` 改成读 `roles/role-instructions/<person>.md`。
2. 遍历对象从 `rolelib.ROLE_IDS`（8 工服）改成「正本在册人物」（从 `adapters/role-person-ids.json` 读）。
3. 判据语义不变：槽位表点名的字段必须在角色指令里存活。

**验收**：
```bash
cd /d/kaikaikid/tools/kai-mode
python scripts/doctor.py 2>&1 | grep -E "slot-binding"
```

**预期输出**：`[绿] slot-binding …` 或 `[跳过] …`（若判据暂时无对象）。

### C4. `summary-slots.json` 收敛（8 键 → 5 人）

```bash
cd /d/kaikaikid/tools/kai-mode
python -c "
import json,io
d=json.load(io.open('roles/summary-slots.json',encoding='utf-8'))
print('version:', d['version'])
print('roles 键:', list(d['roles'].keys()))
"
```

**改法**：
1. `roles` 段改为 5 键：`ellen_joe` / `kona` / `reinhardt` / `koichi_araki` / `snow`。
2. 键名从**工服**改成**人**——这是 v8 的关键变化（槽位跟人走，不再跟工服走）。
3. `version` 4 → 5。
4. `_note` 里「八角色总结措辞的唯一家」改为「五角色总结措辞的唯一家」。

**风险**：槽位键改名会让 `chk_summary_derived` / `chk_slot_binding` / `render` 相关测试连锁红——这是**预期内**的，C3 与阶段 D 会接住。

**验收**：
```bash
cd /d/kaikaikid/tools/kai-mode
python -c "
import json,io
d=json.load(io.open('roles/summary-slots.json',encoding='utf-8'))
print('version:', d['version'], '| roles:', list(d['roles'].keys()))
"
```

**预期输出**：`version: 5 | roles: ['ellen_joe', 'kona', 'reinhardt', 'koichi_araki', 'snow']`

### C5. `presets/` 处置

```bash
cd /d/kaikaikid/tools/kai-mode
python -c "
import json,io,pathlib
for f in sorted(pathlib.Path('roles/presets').glob('*.json')):
    d=json.load(io.open(f,encoding='utf-8'))
    print(f.stem, '->', list(d.keys()))
"
grep -rn "presets" scripts/*.py scripts/doctorlib/*.py | head -8
```

**决策点（执行者按此办）**：
- presets 是「模型档位＋工具白名单」的组合，v8 里对应 `adapters/profiles.json` 的 `model` / `sandbox` / `skills` 字段。
- **做法**：保留 presets 文件（它们是可选组合，不是架构层），但把 `dispatch-preset` 门禁的绑定对象从 role 改成 profile。**不要**为了「彻底」而删 presets——Profile 已能表达，presets 只是便捷预设。

### C6. 阶段 C 验收

```bash
cd /d/kaikaikid/tools/kai-mode
python scripts/doctor.py 2>&1 | grep -E "^\[红\]"
python scripts/doctor.py 2>&1 | tail -1
```

**预期输出**：红项只剩 `openbot-projection`（**1 项**）；总项数约 49（53 − 4 删）；绿 45 左右；跳过若干。

**失败处置**：若还有别的红项，按 C1 表逐项对——**不要**为了让门禁变绿而放宽判据；判据该改的是「宿主从 canon 换成 role-instructions」，不是「把检查关掉」。

---

## 阶段 D：测试重写

### D1. 先拿「移出文件后」的测试基线

```bash
cd /d/kaikaikid/tools/kai-mode
"/c/Users/Administrator/AppData/Local/Programs/Python/Python312/python.exe" \
  -m pytest scripts/tests engine/tests -q --tb=no -rf -p no:cacheprovider \
  > C:/tmp/v8-after-move-pytest.txt 2>&1
grep -E "^FAILED|^ERROR " C:/tmp/v8-after-move-pytest.txt | head -40
grep -E "passed|failed|error" C:/tmp/v8-after-move-pytest.txt | tail -3
```

**预期输出**：一批 FAILED（预计 40–90 项），集中在 `test_roles.py` / `test_contracts.py` / `test_output_contract.py` / `test_render_spec.py` / `test_init_roles.py`。

### D2. `test_roles.py`：删 26 项钉 canon/skin 的用例

**精确清单**（见 0.4 节）——逐个删 `def test_xxx` 整段。

**做法**（避免手抄长文本出错，用脚本）：
```bash
cd /d/kaikaikid/tools/kai-mode
python - <<'EOF'
import io, re
p = "scripts/tests/test_roles.py"
s = io.open(p, encoding="utf-8").read()
TARGETS = [
 "test_eight_roles_two_skins_six_hosts",
 "test_exactly_one_primary_and_it_is_the_primary_canon",
 "test_kind_splits_primary_and_specialist_seven",
 "test_canon_has_exactly_four_blocks_in_order",
 "test_canon_body_is_host_neutral",
 "test_skin_identity_states_the_name",
 "test_ac08_canon_byte_identical_across_skins_all_hosts",
 "test_ac08_filenames_stable_across_skins",
 "test_fingerprint_is_recomputable",
 "test_canon_fingerprint_ignores_line_endings",
 "test_canon_fingerprint_matches_normalized_git_blob",
 "test_entry_fingerprint_ignores_json_whitespace_and_key_order",
 "test_readonly_roles_get_no_write_tools_on_qoder",
 "test_prompt_equals_body_of_rendered_file",
 "test_coordinator_has_no_retired_people_or_primary_identity",
 "test_bootstrap_card_names_primary_and_all_seven",
 "test_reverse_missing_skin_role_is_red",
 "test_reverse_identity_without_name_is_red",
 "test_mutation_fixture_is_not_a_noop",
 "test_render_fails_closed_without_summary_slots",
 "test_shared_blocks_present_in_order_and_canon_never_copies_them",
 "test_summary_title_carries_the_role_own_emoji",
 "test_slot_binding_gate_is_green_on_real_repo",
 "test_emoji_derived_gate_catches_skin_emoji_change",
 "test_summary_derived_gate_tolerates_gold_short_pointer",
 "test_landing_compare_skips_files_without_fingerprint",
]
blocks = re.split(r'\n(?=def test_)', s)
kept, removed = [], []
for b in blocks:
    m = re.match(r'def (test_\w+)', b)
    if m and m.group(1) in TARGETS:
        removed.append(m.group(1)); continue
    kept.append(b)
assert len(removed) == len(TARGETS), f"只删到 {len(removed)}/{len(TARGETS)}"
io.open(p, "w", encoding="utf-8", newline="").write("\n".join(kept))
print("removed", len(removed), "tests; file now", len("\n".join(kept)), "chars")
EOF
```

**预期输出**：`removed 26 tests; file now … chars`（断言通过说明 26 项全找到）。

**失败处置**：若断言失败（只删到 N/26），说明清单里有名字对不上——`grep -n "^def test_" scripts/tests/test_roles.py` 核对实际名字，**不要**跳过断言。

### D3. `test_roles.py`：补 v8 新用例（至少 6 项）

**必须补的用例**（每项都要能报红，不是摆设）：

| 用例 | 验什么 |
|---|---|
| `test_v8_prompt_contains_core_protocol_and_role_instruction` | `render_v8_prompt` 输出含 L0 全文与 L1 全文 |
| `test_v8_prompt_missing_profile_fails_closed` | 不存在的 profile_id 抛 `RoleError`，不返回空 |
| `test_v8_prompt_missing_core_protocol_fails_closed` | 核心协议缺失时抛错，不静默降级 |
| `test_v8_prompt_missing_role_instruction_fails_closed` | 角色指令缺失时抛错 |
| `test_v8_authorization_surface_declared` | 输出含可加载技能／可读库／可写库／权限档位四行 |
| `test_canon_loader_raises_after_v8_removal` | `load_canon` 抛 `RoleError` 且信息指向 v8 口 |

**验收**：
```bash
cd /d/kaikaikid/tools/kai-mode
"/c/Users/Administrator/AppData/Local/Programs/Python/Python312/python.exe" \
  -m pytest scripts/tests/test_roles.py -q --tb=short -p no:cacheprovider 2>&1 | tail -12
```

**预期输出**：全部 passed，无 error。

### D4. 其余测试文件处置

| 文件 | 做法 |
|---|---|
| `test_contracts.py`（15 项） | 删依赖 canon/skin 的用例；补「核心协议八段齐」「角色指令八段齐」「workflow 五项齐」的反例用例（每条门禁至少一个反例） |
| `test_output_contract.py`（30 项） | 删 `roles/canon` 路径相关用例；保留退役词黑名单与 `canon:allow-retired` 相关用例（仍有效） |
| `test_render_spec.py`（14 项） | 删 skin 相关；改 summary-slots 键名为 5 人 |
| `test_init_roles.py`（6 项） | 删（该文件测的是「初始化 canon 目录」，v8 无此动作） |
| `test_memory_bindings.py`（21 项） | 删 `role_skin` 相关断言与 `SKINS` 引用；**保留**今天上午加的「绑定表不许有 status」「双向对账」用例 |
| `test_doctorlib.py` | **必须改**：`EXPECTED_IDS` 锁的是**检查项 id 与顺序**（第 31–59 行，`assert ids == EXPECTED_IDS`）。删 4 项门禁后要同步删这 4 个 id，**且顺序必须与 `scripts/doctorlib/__init__.py` 的实际注册顺序完全一致**——今天上午踩过这个坑（新增 `role-person-candidates` 没同步，15 项测试红） |
| `test_doctor.py` | 假仓 `make_repo()` 若造 canon/skin 目录，改为造 v8 三层 |

**`test_doctorlib.py` 特别提醒**（今天上午踩过这个坑）：
```bash
cd /d/kaikaikid/tools/kai-mode
sed -n '31,60p' scripts/tests/test_doctorlib.py
```
它锁的是**检查项 id 与顺序**（`assert ids == EXPECTED_IDS`）。删门禁后必须同步删对应 id，**且顺序与 `scripts/doctorlib/__init__.py` 的注册顺序逐字一致**。

**做法**（删完 C 阶段门禁后再改，避免顺序对不上）：
```bash
cd /d/kaikaikid/tools/kai-mode
python - <<'EOF'
import io, re
# 从实际注册顺序生成，贴回 EXPECTED_IDS
s = io.open("scripts/doctorlib/__init__.py", encoding="utf-8").read()
ids = re.findall(r'\("([a-z0-9-]+)",\s*"[^"]*",\s*\w+\)', s)
print("实际注册顺序（共", len(ids), "项）：")
print(ids)
EOF
```
把打印出的清单**按顺序**替换 `test_doctorlib.py` 里的 `EXPECTED_IDS` 数组。

**预期输出**：清单长度 = 53 − 4（删的门禁）= 49；`pytest scripts/tests/test_doctorlib.py` 全绿。

### D5. 阶段 D 验收

```bash
cd /d/kaikaikid/tools/kai-mode
"/c/Users/Administrator/AppData/Local/Programs/Python/Python312/python.exe" \
  -m pytest scripts/tests engine/tests -q --tb=line -rf -p no:cacheprovider \
  > C:/tmp/v8-final-pytest.txt 2>&1
echo "EXIT=$?"
grep -E "^FAILED|^ERROR " C:/tmp/v8-final-pytest.txt | head -20
grep -E "passed|failed|error" C:/tmp/v8-final-pytest.txt | tail -3
```

**预期输出**：`EXIT=0`；无 FAILED；尾部形如 `N passed`（N 会比 777 少，因为删了约 60 项旧用例、补了约 15 项新用例）。

**失败处置**：逐个看 FAILED 的原因。**常见三类**：①还有脚本硬读已删文件（回 B 阶段补）②槽位表键名没同步（回 C4）③`test_doctorlib.py` 的 EXPECTED_IDS 没改（回 D4）。

---

## 阶段 E：最终整体验收

### E1. 全量门禁

```bash
cd /d/kaikaikid/tools/kai-mode
python scripts/doctor.py 2>&1 | tail -3
python scripts/doctor.py 2>&1 | grep "^\[红\]"
```

**预期输出**：
```
总结：49 项 ｜ 绿 45 ｜ 红 1 ｜ 跳过 3 ｜ 结论：红（rc=1）
[红] openbot-projection …
```
> 红 1 是会长指定的适配层，**不是失败**。

### E2. 零残留检查

```bash
cd /d/kaikaikid/tools/kai-mode
echo "=== 源码树不应再有 canon/skin/persona 引用（历史 ADR 除外） ==="
grep -rn "roles/canon\|roles/skins\|roles/persona\|load_canon\|load_skin\|workwear-skill-map" \
  --include=*.py --include=*.json --include=*.md . 2>/dev/null \
  | grep -v "^\./\.worktrees/" | grep -v "^\./\.claude/" | grep -v "^\./handoff/" \
  | grep -v "^\./docs/adr/" | grep -v "^\./docs/design/" | grep -v "^\./\.workbuddy/memory/"
echo "=== 上面若无输出 = 干净 ==="
echo ""
echo "=== v8 三层齐全 ==="
ls core/protocol/ roles/role-instructions/ workflows/ roles/registry/profile-registry/
echo ""
echo "=== 五个 Profile 仍可渲染 ==="
python -c "
import sys; sys.path.insert(0,'scripts')
import rolelib as rl
from pathlib import Path
for pid in ('shark','kona','reinhardt','araki','snow'):
    print(f'  {pid:11s} {len(rl.render_v8_prompt(Path(\".\"), pid)):6d} 字符')
"
```

**预期输出**：第一段无输出；v8 三层文件齐全；五个 Profile 各约 7800 字符。

### E3. 隔离区完整性

```bash
ls -R /c/tmp/kai-mode-v7-archive/2026-12-07/ | head -40
echo "=== 文件计数 ==="
find /c/tmp/kai-mode-v7-archive/2026-12-07 -type f | wc -l
```

**预期输出**：canon 8 份 + skins 2 份 + persona 8 份 + workwear 1 份 + registry 2 目录 + roles 全量备份，文件数 ≥ 40。

### E4. 文档同步（**不要漏**）

```bash
cd /d/kaikaikid/tools/kai-mode
echo "=== 需要更新口径的文档 ==="
grep -rn "八份正本\|8 份正本\|七份正本\|7 份正本\|八角色\|两套皮肤\|双皮\|canon 层\|工服" \
  README.md GLOSSARY.md AGENTS.md roles/README.md docs/skills-index.md 2>/dev/null | head -25
```

**必须改的**：
1. `roles/README.md`：删 canon/skins/persona 章节说明，改为「L0 核心协议 + L1 角色指令 + Profile」三层说明。
2. `GLOSSARY.md`：删「工服」词条（或标注已退役），补「Profile」「Agent Core Protocol」「Role Instructions」词条。
3. `README.md` / `AGENTS.md`：架构图与目录说明同步。
4. `docs/skills-index.md`：删「工服技能映射」相关段。
5. `docs/design/2026-12-07-v8-canon-removal.md`：末尾补「实际执行记录」段，写清最终门禁读数与测试数。

**验收**：
```bash
cd /d/kaikaikid/tools/kai-mode
python scripts/doctor.py 2>&1 | grep -E "^\[红\]"
python scripts/doctor.py 2>&1 | tail -1
```

**预期输出**：仍是唯一红项 `openbot-projection`（文档改动不该撞红；`payload-refs` 若红，跑 `python scripts/plugin-check.py --bump`）。

### E5. 提交（**需会长授权，不自动执行**）

```bash
cd /d/kaikaikid/tools/kai-mode
git status --short
# 确认改动面后，按议题分组提交；禁止 git add -A
# 例：
#   git add core/protocol roles/role-instructions adapters/profiles.json workflows
#   git commit -m "feat(v8): 建 L0 核心协议 + L1 角色指令 + Profile 层 + workflow 层"
#   git add scripts roles/canon roles/skins roles/persona
#   git commit -m "refactor(v8): 砍 canon 与双皮，门禁收敛"
```

**红线提醒**：
- **禁止 `git add -A`**（必须 pathspec）
- **禁止 `git rm`**（文件已移出，git 会看到删除——用 `git add -A <具体路径>` 之外的写法需谨慎；建议 `git add -u roles/` 只暂存已跟踪文件的删除）
- **禁止 push**（等会长授权）
- **禁止 force push**

---

## 附：回滚预案

### 情况一：某个阶段做不下去，想回到「v8 新层 + v7 canon 并存」

```bash
cd /d/kaikaikid/tools/kai-mode
python -c "
import shutil, pathlib
A = pathlib.Path('C:/tmp/kai-mode-v7-archive/2026-12-07')
R = pathlib.Path('roles')
for sub, dst in [('canon', R/'canon'), ('skins', R/'skins'), ('persona', R/'persona'),
                 ('registry/profession-registry', R/'registry'/'profession-registry'),
                 ('registry/role-registry', R/'registry'/'role-registry')]:
    if (A/sub).exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(A/sub), str(dst)); print('restored', sub)
shutil.move(str(A/'workwear-skill-map.json'), str(R/'workwear-skill-map.json'))
"
# 再用基线 diff 恢复被改的脚本
git checkout -- scripts/ roles/summary-slots.json roles/memory-bindings.json
python scripts/doctor.py 2>&1 | tail -1
```

**预期输出**：门禁回到「53 项｜绿 49｜红 1」。

### 情况二：完全回到本次开工前

```bash
cd /d/kaikaikid/tools/kai-mode
git stash list   # 若开工前没 stash，则靠下面的 diff
# 用基线 diff 反向恢复脚本改动
python -c "
import io
d = io.open('C:/tmp/v8-baseline-full.diff', encoding='utf-8').read()
io.open('C:/tmp/v8-revert.patch','w',encoding='utf-8').write(d)
"
git apply -R C:/tmp/v8-revert.patch
python scripts/doctor.py 2>&1 | tail -1
```

**预期输出**：门禁回到 53 项基线。

**注意**：本机 `git checkout --` / `git apply -R` 涉及文件覆盖，若安全层拦截则改用 Python 逐文件写回。

---

## 附：每阶段验收一览（执行者打勾用）

| 阶段 | 验收命令 | 预期 | 过了？ |
|---|---|---|---|
| 0 基线 | `python scripts/doctor.py \| tail -1` | 53 项｜绿 49｜红 1 | ☐ |
| A 移出 | `ls roles/canon roles/skins roles/persona` | 均不存在/空 | ☐ |
| A 隔离区 | `find /c/tmp/kai-mode-v7-archive/2026-12-07 -type f \| wc -l` | ≥ 40 | ☐ |
| B 断引用 | `python scripts/doctor.py \| grep 崩溃型红项` | 无 Traceback | ☐ |
| B validate | `python -c "import rolelib; rolelib.validate(Path('.'))"` | OK | ☐ |
| B 绑定表 | `memory_bindings.validate()` | problems: 0 | ☐ |
| B 渲染口 | `python scripts/render-roles.py prompt --profile shark` | 指纹行 + ~7800 字符 | ☐ |
| C 门禁 | `python scripts/doctor.py \| grep "^\[红\]"` | 只剩 openbot-projection | ☐ |
| C 槽位表 | `summary-slots.json` roles 键 | 5 人 | ☐ |
| D 测试 | `pytest scripts/tests engine/tests -q` | EXIT=0，无 FAILED | ☐ |
| D doctorlib | `grep EXPECTED_IDS test_doctorlib.py` | 已删 4 项 | ☐ |
| E 零残留 | `grep -rn "roles/canon\|load_canon" …` | 无输出 | ☐ |
| E 门禁 | `python scripts/doctor.py \| tail -1` | 49 项｜绿 45｜红 1 | ☐ |
| E 文档 | `roles/README.md GLOSSARY.md` 口径 | 已同步 | ☐ |
| E 提交 | `git status --short` | 按议题分组，未 push | ☐ |

---

## 附：三条不要做的事

1. **不要为了让门禁变绿而放宽判据。** 该改的是「宿主从 canon 换成 role-instructions」，不是把检查关掉。
2. **不要真删文件。** 隔离区里的东西在 v8 跑顺之前一律保留——移动可恢复，删除不可。
3. **不要跳阶段。** 阶段 B 没做完就进 C，会面对一堆红项猜哪改错了；每阶段的验收就是为此设的。
