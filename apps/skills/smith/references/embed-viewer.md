---
AIGC:
    Label: "1"
    ContentProducer: 001191440300708461136T1XGW3
    ProduceID: 945a3962ac84e5fbd987eabff3d5a424_5303bc1df7ac11f191f5525400f8a581
    ReservedCode1: MzFOnt2qgKFn8btpgCu/osi6s7msO31EwKa6Hk0pR5bHcaKVDd9uCsw8Mx8hrd8kptu8Djv2dCtH4YLMw5NXj30oV1uIUckxmV8MuNfPGHhowOA4BZNTymKsMng20OmbI/26M6lrn+iS1tL7KlcPsnSQ5ZygibToSvwSRk0XI+7QeITSVDsW3oaY58U=
    ContentPropagator: 001191440300708461136T1XGW3
    PropagateID: 945a3962ac84e5fbd987eabff3d5a424_5303bc1df7ac11f191f5525400f8a581
    ReservedCode2: MzFOnt2qgKFn8btpgCu/osi6s7msO31EwKa6Hk0pR5bHcaKVDd9uCsw8Mx8hrd8kptu8Djv2dCtH4YLMw5NXj30oV1uIUckxmV8MuNfPGHhowOA4BZNTymKsMng20OmbI/26M6lrn+iS1tL7KlcPsnSQ5ZygibToSvwSRk0XI+7QeITSVDsW3oaY58U=
---

# 把原生 Viewer 接进页面

Viewer 是自成一体的 document：自带样式表、自带脚本、自己管主题与导出。接进宿主页面
有两条路，一条保交互，一条只保首屏。**先选路，再动手**，别在两者之间来回改。

## 一、先量尺寸（每次接入前都量，别凭上次的印象）

拿到 Viewer HTML 后先数这四个数，量完再决定路线：

| 指标 | 本仓实测（`structure.html`） | 判读 |
|---|---|---|
| 整件体积 | 974 181 B | > 300 KB 就不适合逐条改 CSS |
| `<style>` 块 | 4 块（95 / 253 / 3.3 / 3.9 KB） | 含内嵌字体，逐块前缀化代价高 |
| `<script>` 块 | 5 块（1.1 / 21.6 / 2.0 / 24.4 / 488 KB） | 主体逻辑在最后一块，无法拆 |
| `document.getElementById` | 118 次 | >0 就判 Shadow DOM 出局 |
| `document.documentElement` | 40+ 次 | 主题、present、导出状态全挂在这 |
| 元素 id | 211 个（含 `btn-theme` 这类通用名） | 直连宿主页面会撞 id |
| 全局规则 | `:root`、`*{}`、`body{}` 齐备 | 直连会污染整站 |

## 二、两条路

### A 路：保全部交互 —— iframe + `srcdoc`

把 Viewer 原封不动放回它自己的 document 里，宿主只负责摆放。

```html
<iframe class="wb-viewer" title="结构快照交互视图"
        srcdoc="（Viewer 全文，见下方注入法）"></iframe>
```

体积大时不要写进属性，改用懒加载注入：Viewer 全文先存一段 JSON 串，切到该页时再赋
`iframe.srcdoc`。赋值是同步的，无网络请求，仍属单文件交付。

**为什么只能跨 document**：Viewer 的主题切换、present 模式、导出、滚动跟随全部以
`document.documentElement` 为挂载点，还自带 `MutationObserver` 监听该节点上的
`data-embed` / `data-present`。宿主页面只有一个 `<html>`，塞进 `<section>` 或 Shadow
Root 都会让这 40+ 处引用指向宿主根节点——Shadow Root 更是直接让 118 处
`getElementById` 全部落空（Shadow 内部 id 不进 document 索引）。这不是样式问题，
是作用域问题，改样式改不回来。

**三条界面约束靠外层壳保证，不靠 Viewer**：

- 锁左侧导航：侧栏在宿主 DOM 里，iframe 只占内容区，天然不受影响。
- 不跳页：iframe 内一切跳转都发生在框内，宿主 URL 不动。
- 不开新窗：Viewer 自带的导出与分享走 Blob 下载，不触发 `window.open`；如后续版本
  出现，在 iframe 上加 `sandbox` 去掉 `allow-popups` 即可。

**允许的 iframe 只有这一种**：`srcdoc` 自包含、无 `src`、无外链 artifact 地址。禁止
出现指向 `/a/<id>/` 的 iframe——那是套壳，不是内嵌；页与页之间仍然只换 DOM。

### B 路：只要首屏 —— 抽静态 SVG

放弃交互，只把矢量图取出来内联进宿主页。适合放在概览页、邮件、打印稿。

必须做且一步不能少的四件事（漏一件就是页面崩）：

1. 剥掉 `<?xml?>` 与 `<!DOCTYPE>`；
2. 删掉固定的 `width` / `height`，只留 `viewBox`，否则缩放失真；
3. 给 `<svg>` 补 `data-theme="dark"`，否则 `[data-theme="dark"]` 下的配色全部丢失；
4. 把 Viewer `:root` 上的 CSS 变量重挂到 `svg[data-node-ui]` 作用域，不能留在 `:root`
   污染宿主。

做完还有一串正则补丁要对齐（图例文案、图例组 y、viewBox 高度）。**这条路每补一处都在
给自己攒下一次崩**，只建议用于一次性静态导出，不要当作页面主路径。

## 三、选路判据

| 场景 | 选路 |
|---|---|
| 工作台／中控台里的常驻页 | A 路 |
| 要能缩放、切主题、导出图片 | A 路 |
| 概览页一张图、不求交互 | B 路 |
| 交付物要能离线打印 | B 路 |
| 宿主不允许 iframe（有硬性洁癖门禁） | 先改门禁，别改 Viewer |

## 四、接入后必验五项

1. 首屏不塌：切到该页，SVG／画布高度正常，无横向滚动条。
2. 主题可切：点主题按钮，配色整块切换（证明 `data-theme` 挂在 Viewer 自己的根上）。
3. 缩放不糊：滚轮缩放后文字与连线清晰（证明矢量未被位图截断）。
4. 导航不动：在 Viewer 里跳转／切换视图，宿主侧栏选中态与 URL 都不变。
5. 不新窗：导出、分享、外部链接点击，当前窗口页数不增加。

五项里有任何一项不通过，回退到另一条路，不要在中间状态打补丁。

## 五、本仓两处落地记录（2026-12-14）

工作台 `workbench/dist/index.html` 里两个原生页都走了 A 路，手法相同，参数不同：

| 页 | 源 | 内嵌后 srcdoc 长度 | 验收入 |
|---|---|---|---|
| 结构快照 | `ui/dist/structure-viewer.html` | 971 284 B | 主题 dark↔light 可切、SVG 1 张、脚本 5 段、`window.getElementById` 为 function |
| 记忆控制台 | `ui/dist/memory-console.html` | 299 251 B | 7 张 card 全渲染、入口条 0、`window.open` 被锁成 `null` |

落地时踩到四个坑，后续接入照抄：

1. **承载用 `<template>`，不用 JSON 串**。`<template>` 里的内容不进 DOM、不执行脚本、
   不会被解析器当成正文渲染，`tpl.innerHTML` 取出来就是原文。体积大时比转义成 JSON
   干净得多（JSON 要处理引号、换行、`</script>`）。构建期必须把 `</template>` 当毒丸：
   源文件里若出现就直接 `SystemExit`，否则会把宿主页提前闭合。
2. **首次切入才赋值**。`fr.srcdoc = tpl.innerHTML` 后立刻置 `data-loaded="1"`，按
   `data-loaded !== "1"` 判重入。否则每次切页都重赋，Viewer 会被反复重建。
3. **`sandbox` 用白名单，不带 `allow-popups`**。`allow-scripts allow-same-origin
   allow-downloads` 三项够用：脚本要跑、主题要读 localStorage、导出要能下载。
   `allow-same-origin` 与 `allow-scripts` 同给会削弱沙箱隔离，但这里内嵌的是自家产物、
   且需要 localStorage 存主题，取舍如此。
4. **时序：页级脚本 flush 早于路由激活会漏初始化**。工作台先 `paintTheme()` 再
   `go()`，若页级脚本注册完 `WB_INIT` 时路由已经激活过该页，`inited[id]` 已置 true，
   钩子永不执行。修法二选一：激活时按 `hooks.length && !inited[id]` 判定，或在壳脚本
   尾部挂 `window.__wbFlush`，索引页 init 末尾回调一次。

另有一条**门禁口径**要一起改，否则假红刷屏：内嵌文档活在自己的 document 里，样式在
自己作用域生效，既不吃本站 `--fs-*` 令牌，也不该受本站退役色值约束。量色值与字号之前，
先用 `<template\b[^>]*>.*?</template>` 把内嵌段剔掉，只量本站自己写的部分（色值扫描、
字号棘轮、以及对应的两条单测都要同步这个口径）。

*（内容由AI生成，仅供参考）*
