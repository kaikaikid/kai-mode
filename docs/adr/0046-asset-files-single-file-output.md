---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_9b073c72ee3011f1961f525400f8a581
    ReservedCode1: GYZ5/NB0fWhZhoNF1JUbCOuubyS4lh+xeLf/XfQSIuJCq6Q5+OxGX5kVvi8b+AzMggARq+A9n1Zj6v/+5GHD8SH19PncmOlUCNbx5YwAk5Z793A88Yiqam3OFhtUwe3myG/yCds09pxV542qnZ2ZA1gLleVrMcLI/oO84COIhpdicIoIbmQOs/ytyhw=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_9b073c72ee3011f1961f525400f8a581
    ReservedCode2: GYZ5/NB0fWhZhoNF1JUbCOuubyS4lh+xeLf/XfQSIuJCq6Q5+OxGX5kVvi8b+AzMggARq+A9n1Zj6v/+5GHD8SH19PncmOlUCNbx5YwAk5Z793A88Yiqam3OFhtUwe3myG/yCds09pxV542qnZ2ZA1gLleVrMcLI/oO84COIhpdicIoIbmQOs/ytyhw=
---

# ADR-0046：看板样式/脚本拆成源文件，产物保持单文件自包含

- 状态：Accepted
- 日期：2026-12-02
- 相关：ADR-0045（临时产物落点）、候选 C 架构评审（render.py 1853 行）
- 触发：架构评审候选 C —— `boarddata/render.py` 把 353 行 CSS 与 184 行 JS 当字符串常量内嵌，占全文 29%

## 背景

`board/skills/board/boarddata/render.py` 改造前 1853 行 / 100,643 字节，其中：

- `CSS = r"""..."""` L500–L852，净内容 351 行，占 19.0%
- `JS = r"""..."""` L1489–L1672，净内容 182 行，占 9.9%
- 两处注入点唯一：`render_html()` 的 f-string，L1694 `<style>{CSS}</style>`、L1765 `<script>{JS}</script>`

痛点不是"行数难看"，是改一行 CSS 要在 Python 文件里滚屏、样式无法单独 lint、diff 里样式与逻辑混在一起 review。

约束（评审 Q2 已确认，不可让步）：产物 `index.html` 必须单文件自包含（看板要能拷走、离线双击打开、手机上看），且不得引入 npm/webpack/vite 等构建链——仓内零 `package.json`、零 `node_modules`。

## 决策

### 1. 源文件独立，产物仍单文件：`boarddata/assets/`
- 新增 `board/skills/board/boarddata/assets/render.css`（352 行）与 `render.js`（183 行）
- `render.py` 运行时读入并照旧内联进 `<style>` / `<script>`，注入点一行不改
- 这是 Go `//go:embed`、Rust `include_str!` 的同款取舍：**源码分文件，交付物单件**；Python 侧因为技能是源码目录直跑（不打包 wheel），用 `Path(__file__).parent / "assets"` 直读即可，不必上 `importlib.resources`
- 仓内已有同款先例：`manual/assets/manual.css` + `manual.js`（多页外链引用）；看板不同在于产物要单文件，所以只借"源文件落 assets/"这一层，不外链

### 2. 缺失即硬失败，不做内置兜底
`_asset()` 找不到文件直接 `FileNotFoundError`，消息里带上路径并提示"安装或复制技能时勿漏 assets/"。理由：留一份内置副本就有两份真相，改了一处忘了另一处，看板会静默用旧样式——比直接报错难查得多。

### 3. 逐字节保真，验收用哈希
拆完必须让 `index.html` 与拆前**完全一致**：常量值 = `"\n" + 文件内容`（源文件首行即内容，前导换行由代码补），基准 html `sha256 a54a3bf2…`、`CSS 4092debd…`、`JS f9dcd193…` 改造前后相等。所以本次是纯搬家，零行为变更，不需要回归肉眼比对页面。

### 4. 三条结构判据进测试，防回流
新增 `board/skills/board/tests/test_render_assets.py`（7 条）：

| 判据 | 含义 |
|---|---|
| 单一字符串常量 ≤ 30 行（AST 扫描 `render.py`） | 样式/脚本偷偷回流成常量时先红 |
| 产物含 `<style>` 与 `<script>` 且无 `.css`/`.js`/`<link`/`cdn.` 外链 | 单文件自包含契约 |
| `render.py` ≤ 1400 行 | 拆完 1346 行；再涨就该继续拆渲染函数 |
| assets 存在非空、常量等于文件内容、缺文件抛 `FileNotFoundError` | 读取链路真的通电，不是死文件 |

### 5. 打包面唯一强制动作：重算插件指纹
`manifests/plugins.lock.json` 的 `plugin_digest()` 逐文件 sha256（排除 tests/`__pycache__`/.pyc），新增两个 `.css`/`.js` 必然改变 digest → 必须 `plugin-check --bump`，否则 `plugin-manifest` 检查红。`registry.json`、`install-profiles.json`、`package-layout.json` 都不需要改；`chk_payload_refs` 只扫 `.md/.py/.json/.ps1/.sh/.sql/.yaml/.yml/.txt`，`.css`/`.js` 不进引用扫描，也不在 `chk_tracked_cache` 黑名单。

### 6. 被否决的备选
- **继续内嵌，靠注释分区**：评审候选 C 的原始问题，只解决观感，不解决可编辑性与 lint
- **源文件外链**（`<link href="assets/render.css">`）：产物不再是单文件，拷走即掉样式；`manual/` 能这么干是因为它整目录分发
- **引入构建链**（vite/esbuild 内联插件）：为解决 353 行 CSS 引入 npm 依赖，与"零构建链"红线正面冲突，且技能是纯 Python 分发的
- **构建期生成 `boarddata/_inline.py`（生成物与源文件并存）**：多一层生成步骤与陈旧风险，收益只是省一次运行时读盘（22KB，毫秒级）
- **`importlib.resources` 读取**：为打包分发设计；本技能从源码目录直跑，`Path(__file__).parent` 更直白，少一层抽象

## 落地清单

| 文件 | 变更 |
|---|---|
| `board/skills/board/boarddata/assets/render.css` | 新增，352 行（原 CSS 常量内容） |
| `board/skills/board/boarddata/assets/render.js` | 新增，183 行（原 JS 常量内容） |
| `board/skills/board/boarddata/render.py` | 1853 → 1346 行；新增 `_asset()`；`CSS`/`JS` 改为读文件；`from pathlib import Path` |
| `board/skills/board/tests/test_render_assets.py` | 新增 7 条护栏 |
| `manifests/plugins.lock.json` | `plugin-check --bump` 重算 board digest |

验收读数：`board/skills/board/tests` 120 passed（原 113 + 新增 7）；`plugin-check` 7 插件 / 35 技能 / 0 红；`doctor --json` 42 项 / 红 0；产物 html 与改造前 `sha256` 相同。
*（内容由AI生成，仅供参考）*
