# ADR-0045：临时产物与工作树落点收口

- 状态：Accepted
- 日期：2026-12-02
- 相关：ADR-0043（分支命名单段正本）、ADR-0044（doctor 判据按域分文件）
- 事故现场：2026-12-02 盘根污染（18 个盘根 `kk*` 目录、2001 个系统 TEMP 泄漏目录）

## 背景

2026-12-02 14:44–15:34 一轮测试跑下来，D 盘根出现 18 个 `kkpt*` 目录，系统 TEMP（本机 `D:\Temp`）里堆了：

| 前缀 | 数量 | 体积 | 来源 |
|---|---|---|---|
| `fi-hook-test-*` | 1816 | 22.1 MB | `board/skills/board/tests/test_hooks_and_runtime.py` 的 `make_repo()` |
| `fi-ret-*` | 185 | 5.4 MB | 同文件 `TestRuntimeRetention` |
| `pytest-of-kaikaikid` | 1 | 93.9 MB | pytest basetemp |
| `pt_*` | 8 | 40.3 MB | 手工分批跑测试时的输出目录 |

根因不是"手滑"，是三条口子叠加：

1. **测试自己建临时目录且不回收**：`tempfile.mkdtemp(prefix="fi-hook-test-")` 落在系统 TEMP，用例跑完不删；board tests 每跑一次泄漏 30–40 个。
2. **pytest 临时目录权限问题用错误方式绕**：Windows 上 pytest 复用 `pytest-of-<user>` 会撞 `PermissionError: [WinError 5]`，绕法是手工把 `TEMP`/`TMP`/`PYTEST_DEBUG_TEMPROOT` 指到 `D:\kkptA`、`D:\kkptG` 这种盘根短路径——权限问题确实绕过了，但把垃圾从 `%TEMP%` 搬到了**盘根**。
3. **没有一处统一规定临时区在哪**：全仓没有 `conftest.py`、没有 `pytest.ini`/`pyproject.toml`，所以每个测试文件自己决定临时目录位置。

工作树落点本身没问题：`engine/coding/worktree.py:26` 已经是 `<repo>/.coding/worktrees/<run_id>`，仓内。事故里被误认为"工作树产物"的 `kkpt*` 全是测试临时目录。

## 决策

### 1. 唯一临时区：仓同级 `.kai-mode-tmp/`

测试临时区固定为 `<仓父目录>/.kai-mode-tmp/<用途>-<pid>/`，即本机 `D:\kaikaikid\tools\.kai-mode-tmp\`。禁止：

- 往盘根建目录（`D:\kk*`、`C:\tmp*` 之类）；
- 往系统 TEMP 直接落业务临时文件；
- 把 `TEMP`/`TMP`/`PYTEST_DEBUG_TEMPROOT` 改为盘根短路径。

**为什么不放仓内 `.tmp/`**：测试会在临时区里造"假项目"，而仓库根解析（`resolve_root`）靠祖先链上的 `.git`／库标记定位。临时区一旦落在仓内，假项目的祖先链先撞上真仓库，根解析被误判为仓根——`test_registry.py::test_issue2_library_marker_wins_when_library_is_off_the_ancestor_chain` 会直接红。放仓同级可同时满足三条：隔离祖先链、同盘（重命名快）、位置固定可整目录清理。

### 2. 测试进程的 TEMP 由仓根 `conftest.py` 统一钉住

新增仓根 `conftest.py`，加载即把 `TEMP`/`TMP`/`TMPDIR` 指向上述槽位的 `pytest-<pid>`，`pytest_configure` 里把 `--basetemp` 也钉到该目录下，`pytest_sessionfinish` + `atexit` 双保险回收整目录。

效果：`tmp_path` fixture、`tempfile.mkdtemp()`、`tempfile.TemporaryDirectory()` 全部自动落到槽位，跑完消失，不再碰系统 TEMP；也不需要为权限问题改环境变量（pid 目录天然无复用冲突）。

### 3. 测试里的 `mkdtemp` 必须显式 `dir=` 且配对回收

三条并存即可：显式 `dir=`、同函数内有回收（`rmtree` / `addCleanup` / `atexit` / `TemporaryDirectory`）、或直接调用 `board/skills/board/tests/_tmpdir.py` 的 `mktmp()`（内部落在槽位并按进程回收）。

### 4. 工作树落点唯一

`<repo>/.coding/worktrees/<run_id>`，由 `engine/coding/worktree.py:worktree_path()` 决定，调用方不得自选路径。`run-<run_id>` 分支（ADR-0043）与工作树目录必须同源同 run_id，不做二次推导。

### 5. 护栏与验收

- `scripts/tests/test_tmp_hygiene.py`：三条结构护栏（仓根 conftest 存在并把 TEMP 钉到仓外槽位、`mkdtemp` 必带 `dir=`、`mkdtemp` 必配对回收），扫描全仓 `test_*.py`，跳过 `.git`/`.tmp`/`.coding`/`.claude`/`.worktrees`。
- 跑完任何测试后人工可验：系统 TEMP 与盘根不得有新目录；`.kai-mode-tmp/` 应被整目录回收。

### 6. 手工跑检查的输出不许落在仓根

`doctor --json`、pytest 日志之类一律重定向到仓内 `.tmp/`（已被 `.gitignore` 忽略），禁止直接写仓根——本次清理现场就有一个 2026-12-01 遗留的仓根 `doctor_tmp.json`，一直挂在 `git status` 的未跟踪列表里。

## 被否决的备选

| 备选 | 否决理由 |
|---|---|
| 继续用系统 TEMP，只是"用完记得删" | 已经证明记不住：单轮 2001 个目录。靠自觉的清理纪律不算规范 |
| 每个测试文件自己 `mkdtemp` + `addCleanup` | 1816 个泄漏目录正向证明该模式无法强制；新增测试不会照做，除非有护栏 |
| 只用 pytest `tmp_path` fixture | board 测试是 `unittest` 风格、脚本还能 `python xxx.py` 直跑，fixture 覆盖不到这些路径，且 conftest 级钉 TEMP 一次覆盖全部 |
| 权限问题继续用盘根短路径绕 | 用"换到盘根"解决"TEMP 权限冲突"是把工程债转成磁盘污染；`pid` 目录隔离即可根治 |
| 把 pytest basetemp 设到 `%TEMP%` 子目录 | 仍在系统 TEMP 内，与本机 TEMP 落在 D 盘根的现状叠加，无法与用户数据分离 |
| 临时区放仓内 `.tmp/` | 实测红：假项目落在仓内后，`resolve_root` 的祖先链先撞真仓库，`test_issue2_library_marker_wins_when_library_is_off_the_ancestor_chain` 判定失败。临时区必须在被测仓的祖先链之外 |

## 落地清单

| 文件 | 变更 |
|---|---|
| `conftest.py` | 新增，钉 TEMP/TMP/TMPDIR + basetemp 到仓同级 `.kai-mode-tmp/pytest-<pid>/`，双路回收 |
| `board/skills/board/tests/_tmpdir.py` | 新增，`mktmp()` / `cleanup_all()`，落仓同级 `.kai-mode-tmp/board-tests-<pid>/` |
| `board/skills/board/tests/test_hooks_and_runtime.py` | `make_repo()` 与 `TestRuntimeRetention` 改用 `mktmp()`，`tearDownModule` 回收 |
| `board/skills/board/tests/test_boarddata.py` | `_repo()` 改用 `mktmp()` |
| `scripts/tests/test_tmp_hygiene.py` | 新增三条护栏 |

历史残留已按本 ADR 清理：D 盘根 18 个 `kkpt*` 目录、系统 TEMP 中 `fi-hook-test-*`/`fi-ret-*`/`pt_*`/`pytest-of-*` 全部移除（移入回收站）。
